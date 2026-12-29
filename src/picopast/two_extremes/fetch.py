"""The global downloads: sea temperature since 1982, ocean colour since 1997, NOAA's own heatwave maps. No login needed. All can be
stopped and resumed.

    python -m picopast.two_extremes.fetch sst 1991 2025        # NOAA OISST v2.1, the temperature out of every daily file (0.25 GB a year)
    python -m picopast.two_extremes.fetch colour               # ESA OC-CCI v6.0, 8-day, chlorophyll and backscatter (5 MB a period)
    python -m picopast.two_extremes.fetch noaa 1998 2025       # Coral Reef Watch v1.0.1, daily (0.3 GB a year), for one of the variations
    python -m picopast.two_extremes.fetch aqua                 # NASA MODIS-Aqua, 8-day, one sensor alone (11 GB; the only one with a login)
"""

from __future__ import annotations

import io
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import requests

from picopast.config import Config, load_config
from picopast.two_extremes import world

#: NOAA's own copy of the daily files on Amazon's open data store; the newest weeks carry another ending until they are final
SST_URL = ("https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr/"
           "{d:%Y%m}/oisst-avhrr-v02r01.{d:%Y%m%d}{end}.nc")
NOAA_URL = ("https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/marine_heatwave/v1.0.1/category/nc/{d:%Y}/"
            "noaa-crw_mhw_v1.0.1_category_{d:%Y%m%d}.nc")
#: OC-CCI's 1/24 degree grid: 40N to 40S and every third pixel, so four of the 36 pixels of a 0.25 degree cell, evenly spread
ROWS, COLS, STEP = (1201, 3118), (1, 8638), 3
COLOUR = {"chl": "chlor_a", "bbp": "bbp_443"}
SCALE, SHIFT = 10_000, {"chl": 0.0, "bbp": 2.5}       # log10 values as whole numbers; bbp is moved so that they fit
MISSING = -32768
AQUA_YEARS = (2003, 2021)                             # the full years before the orbit of the satellite Aqua began to drift


# ---------------------------------------------------------------- sea temperature

def sst_path(cfg: Config, year: int) -> Path:
    return world.folder(cfg) / "oisst" / f"{year}.npz"


class Pieces(io.RawIOBase):
    """A file on a web server, read piece by piece, so that one variable can be taken without the rest."""

    BLOCK = 1 << 16

    def __init__(self, web: requests.Session, url: str):
        super().__init__()
        self.web, self.url, self.at = web, url, 0
        r = self._get(0, self.BLOCK - 1)
        self.size = int(r.headers["Content-Range"].rsplit("/", 1)[1])
        self.blocks = {0: r.content}

    def _get(self, first: int, last: int) -> requests.Response:
        for attempt in range(5):
            try:
                r = self.web.get(self.url, headers={"Range": f"bytes={first}-{last}"}, timeout=(15, 60))
                if r.status_code in (403, 404):
                    raise FileNotFoundError(self.url)
                r.raise_for_status()
                if r.status_code != 206:
                    raise OSError("the server sent the whole file instead of a piece")
                return r
            except requests.RequestException:
                if attempt == 4:
                    raise
                time.sleep(2 * (attempt + 1))
        raise OSError(self.url)

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.at

    def seek(self, offset: int, whence: int = 0) -> int:
        self.at = offset + {0: 0, 1: self.at, 2: self.size}[whence]
        return self.at

    def readinto(self, buffer) -> int:
        n = max(min(len(buffer), self.size - self.at), 0)
        if n > self.BLOCK:                                                  # the data itself: one request for exactly that piece
            got = self._get(self.at, self.at + n - 1).content
        else:
            got = b""
            for k in range(self.at // self.BLOCK, (self.at + n - 1) // self.BLOCK + 1) if n else ():
                if k not in self.blocks:
                    self.blocks[k] = self._get(k * self.BLOCK, min((k + 1) * self.BLOCK, self.size) - 1).content
                got += self.blocks[k]
            got = got[self.at % self.BLOCK:][:n]
        if len(got) != n:
            raise OSError(f"{len(got)} bytes instead of {n}")
        buffer[:n] = got
        self.at += n
        return n


_mine: dict = {}


def _start(cells: np.ndarray) -> None:
    """Each worker is a process of its own: the HDF5 library lets only one thread of a process read at a time."""
    _mine.update(web=requests.Session(), cells=cells)


def sst_day(d: pd.Timestamp) -> np.ndarray:
    """One day of temperature at the kept cells, in hundredths of a degree."""
    for end in ("", "_preliminary"):
        try:
            with h5py.File(Pieces(_mine["web"], SST_URL.format(d=d, end=end)), "r") as f:
                lat, lon, v = f["lat"][:], f["lon"][:], f["sst"]
                scale, fill = float(v.attrs["scale_factor"][0]), int(v.attrs["_FillValue"][0])
                rows = np.flatnonzero(np.abs(lat) < 40)
                if not (np.allclose(lat[rows], world.LAT) and np.allclose(lon, world.LON) and np.isclose(scale, 0.01)):
                    raise ValueError("the grid of the file is not the expected one")
                x = v[0, 0][rows].ravel()[_mine["cells"]]
                return np.where(x == fill, MISSING, x).astype(np.int16)
        except FileNotFoundError:
            continue
    raise FileNotFoundError(f"{d:%Y-%m-%d}")


def sst_year(cfg: Config, year: int, pool: ProcessPoolExecutor) -> str:
    """One year of daily temperature at the kept cells."""
    out = sst_path(cfg, year)
    if out.exists():
        return ""
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31")
    try:
        v = np.stack(list(pool.map(sst_day, days, chunksize=4)))
    except Exception as e:                      # one lost year must not stop the others; the caller sees the list
        return f"{year}: {type(e).__name__} {e}"
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(f"{year}.part.npz")
    np.savez_compressed(part, sst=v, days=days.values.astype("datetime64[D]"))
    part.rename(out)
    return ""


# ---------------------------------------------------------------- NOAA's own heatwave maps

def noaa_path(cfg: Config, year: int) -> Path:
    return world.folder(cfg) / "crw" / f"{year}.npz"


def in_heatwave(category: np.ndarray) -> np.ndarray:
    """5 km categories as 0.25 degree cells: at least half of the water pixels in category 1 or higher. Land and ice are outside 0 to 5."""
    a = np.asarray(category).astype(np.int16).reshape(category.shape[0] // 5, 5, category.shape[1] // 5, 5)
    water, hot = ((a >= 0) & (a <= 5)).sum(axis=(1, 3)), ((a >= 1) & (a <= 5)).sum(axis=(1, 3))
    return (2 * hot >= water) & (water > 0)


def noaa_day(d: pd.Timestamp) -> np.ndarray | None:
    """The kept cells that NOAA's map shows in a heatwave, one bit each; None if the server has no map of that day."""
    for attempt in range(5):
        try:
            r = _mine["web"].get(NOAA_URL.format(d=d), timeout=(15, 90))
            if r.status_code == 404:
                return None
            r.raise_for_status()
            with h5py.File(io.BytesIO(r.content), "r") as f:
                lat, lon, v = f["lat"][:], f["lon"][:], f["heatwave_category"]
                if float(np.ravel(v.attrs.get("scale_factor", 1))[0]) != 1 or float(np.ravel(v.attrs.get("add_offset", 0))[0]) != 0:
                    raise ValueError("the categories are packed")
                rows = np.flatnonzero(np.abs(lat) < 40)
                a = v[0, rows[0]:rows[-1] + 1]
            a = a if lat[0] < lat[-1] else a[::-1]
            if a.shape != (5 * world.LAT.size, 5 * world.LON.size) or not np.isclose(lon[0], -179.975):
                raise ValueError("the grid of the file is not the expected one")
            return np.packbits(in_heatwave(np.roll(a, a.shape[1] // 2, axis=1)).ravel()[_mine["cells"]])
        except (requests.RequestException, OSError):
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("not reached")


def noaa_year(cfg: Config, year: int, pool: ProcessPoolExecutor) -> str:
    out = noaa_path(cfg, year)
    if out.exists():
        return ""
    try:
        got = list(pool.map(noaa_day, pd.date_range(f"{year}-01-01", f"{year}-12-31"), chunksize=4))
    except Exception as e:
        return f"{year}: {type(e).__name__} {e}"
    have = np.array([g is not None for g in got])
    empty = np.zeros(next(g.size for g in got if g is not None), np.uint8)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(f"{year}.part.npz")
    np.savez_compressed(part, flags=np.stack([empty if g is None else g for g in got]), have=have)
    part.rename(out)
    return ""


# ---------------------------------------------------------------- ocean colour

def colour_path(cfg: Config, start: pd.Timestamp) -> Path:
    return world.folder(cfg) / "occci" / f"{start:%Y%m%d}.npz"


def to_cells(v: np.ndarray, shift: float) -> tuple[np.ndarray, np.ndarray]:
    """Mean log10 of the valid pixels of each cell, of the two by two or three by three that it holds, south to north and 0 to 360, and how
    many there were."""
    v, k = np.asarray(v, float), v.shape[0] // world.LAT.size
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where((v > 0) & (v < 1e30), np.log10(np.where(v > 0, v, 1.0)), np.nan)
    inside = x.reshape(world.LAT.size, k, world.LON.size, k).transpose(0, 2, 1, 3).reshape(world.SHAPE + (k * k,))
    n = np.isfinite(inside).sum(axis=2)
    mean = np.where(n > 0, np.nansum(inside, axis=2) / np.maximum(n, 1), np.nan) + shift
    mean, n = (np.roll(a[::-1], world.LON.size // 2, axis=1) for a in (mean, n))        # north-south and -180..180 to 0..360
    whole = np.where(np.isfinite(mean), np.clip(np.round(np.nan_to_num(mean) * SCALE), -32767, 32767), MISSING)
    return whole.astype(np.int16), n.astype(np.uint8)


def slabs(cfg: Config) -> list[tuple[int, int, int, int]]:
    """The smallest boxes that hold the study oceans north and south of the equator, east and west of Greenwich, in cells of the
    server's grid (north to south, -180 to 180): first and last row, first and last column. The rest of the globe is not read."""
    la, lo = np.meshgrid(world.LAT, world.LON, indexing="ij")
    m = world.kept(cfg) & (world.basin_of(la, lo) >= 0)
    m = np.roll(m[::-1], world.LON.size // 2, axis=1)
    out, (ny, nx) = [], (m.shape[0] // 2, m.shape[1] // 2)
    for y in (0, ny):
        for x in (0, nx):
            q = m[y:y + ny, x:x + nx]
            r, c = np.flatnonzero(q.any(axis=1)), np.flatnonzero(q.any(axis=0))
            if r.size:
                out.append((y + int(r[0]), y + int(r[-1]), x + int(c[0]), x + int(c[-1])))
    return out


def colour_box(start: pd.Timestamp, box: tuple[int, int, int, int]) -> dict[str, np.ndarray]:
    """Every third pixel of one box and one period."""
    from picopast.ingest.occci import subset

    r0, r1, c0, c1 = box
    lat = 90 - (ROWS[0] + 6 * r0 + STEP * np.arange(2 * (r1 - r0 + 1)) + 0.5) / 24
    lon = -180 + (COLS[0] + 6 * c0 + STEP * np.arange(2 * (c1 - c0 + 1)) + 0.5) / 24
    got = subset(start, tuple(COLOUR.values()), lat, lon, STEP)
    return {k: got[name] for k, name in COLOUR.items()}


def colour_period(cfg: Config, start: pd.Timestamp, boxes: list[tuple[int, int, int, int]]) -> str:
    out = colour_path(cfg, start)
    if out.exists():
        return ""
    cells, data = np.flatnonzero(world.kept(cfg)), {}
    full = {k: np.full((2 * world.LAT.size, 2 * world.LON.size), np.nan, np.float32) for k in COLOUR}
    try:
        for r0, r1, c0, c1 in boxes:
            for k, v in colour_box(start, (r0, r1, c0, c1)).items():
                full[k][2 * r0:2 * r1 + 2, 2 * c0:2 * c1 + 2] = v
        for k in COLOUR:
            whole, n = to_cells(full[k], SHIFT[k])
            data[k], data[f"n_{k}"] = whole.ravel()[cells], n.ravel()[cells]
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.stem + ".part.npz")
        np.savez_compressed(part, **data)
        part.rename(out)
        return ""
    except Exception as e:                      # one lost period must not stop the others; the caller sees the list
        return f"{start:%Y-%m-%d}: {type(e).__name__} {e}"


def colour(cfg: Config, workers: int = 5) -> list[str]:
    from picopast.ingest.occci import calendar

    boxes = slabs(cfg)
    with ThreadPoolExecutor(workers) as pool:
        return [e for e in pool.map(lambda t: colour_period(cfg, t, boxes), calendar()) if e]


# ---------------------------------------------------------------- one satellite sensor alone

def aqua_path(cfg: Config, start: pd.Timestamp) -> Path:
    return world.folder(cfg) / "aqua" / f"{start:%Y%m%d}.npz"


def aqua_map(content: bytes) -> np.ndarray:
    """Chlorophyll of one global map of 9 km, 40N to 40S."""
    with h5py.File(io.BytesIO(content), "r") as f:
        lat, lon = f["lat"][:], f["lon"][:]
        rows = np.flatnonzero(np.abs(lat) < 40)
        if rows.size != 3 * world.LAT.size or lat[0] < lat[-1] or not np.allclose(lon, -180 + (np.arange(3 * world.LON.size) + 0.5) / 12, atol=1e-3):
            raise ValueError("the grid of the file is not the expected one")
        return f["chlor_a"][rows[0]:rows[-1] + 1]


def aqua(cfg: Config, workers: int = 6) -> list[str]:
    """MODIS-Aqua chlorophyll of every period of AQUA_YEARS. The maps only pass through the memory; the kept cells stay."""
    import earthaccess

    from picopast.ingest import cmr, earthdata

    earthdata.login(interactive=False)
    first, last = AQUA_YEARS
    found = {pd.Timestamp(g.start[:10]): g.url for g in cmr.granules("MODISA_L3m_CHL", f"{first}-01-01", f"{last}-12-31", "AQUA_MODIS.*.L3m.8D.CHL.chlor_a.9km.nc")}
    cells, mine = np.flatnonzero(world.kept(cfg)), threading.local()

    def one(start: pd.Timestamp) -> str:
        out = aqua_path(cfg, start)
        if out.exists():
            return ""
        try:
            if not hasattr(mine, "web"):
                mine.web = earthaccess.get_requests_https_session()
            for attempt in range(5):
                try:
                    r = mine.web.get(found[start], timeout=(15, 120))
                    r.raise_for_status()
                    break
                except requests.RequestException:
                    if attempt == 4:
                        raise
                    time.sleep(5 * (attempt + 1))
            whole, n = to_cells(aqua_map(r.content), SHIFT["chl"])
            out.parent.mkdir(parents=True, exist_ok=True)
            part = out.with_name(out.stem + ".part.npz")
            np.savez_compressed(part, chl=whole.ravel()[cells], n_chl=n.ravel()[cells])
            part.rename(out)
            return ""
        except Exception as e:                  # one lost period must not stop the others; the caller sees the list
            return f"{start:%Y-%m-%d}: {type(e).__name__} {e}"

    starts = [pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(first, last + 1) for k in range(46)]
    with ThreadPoolExecutor(workers) as pool:
        return [e for e in pool.map(one, starts) if e]


def main(argv: list[str]) -> int:
    cfg = load_config(None)
    if argv[0] in ("sst", "noaa"):
        year = sst_year if argv[0] == "sst" else noaa_year
        cells = np.flatnonzero(world.kept(cfg))
        with ProcessPoolExecutor(int(argv[3]) if len(argv) > 3 else 12, get_context("spawn"), _start, (cells,)) as pool:
            failed = [e for e in (year(cfg, y, pool) for y in range(int(argv[1]), int(argv[2]) + 1)) if e]
    else:
        failed = (aqua if argv[0] == "aqua" else colour)(cfg, int(argv[1]) if len(argv) > 1 else 5)
    print(f"{len(failed)} failed", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
