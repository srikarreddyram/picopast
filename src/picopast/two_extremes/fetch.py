"""The two global downloads: sea temperature since 1982 and ocean colour since 1997. No login needed. Both can be stopped and resumed.

    python -m picopast.two_extremes.fetch sst 1991 2025        # NOAA OISST v2.1, the temperature out of every daily file (0.25 GB a year)
    python -m picopast.two_extremes.fetch colour               # ESA OC-CCI v6.0, 8-day, chlorophyll and backscatter (5 MB a period)
"""

from __future__ import annotations

import io
import sys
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
#: OC-CCI's 1/24 degree grid: 40N to 40S and every third pixel, so four of the 36 pixels of a 0.25 degree cell, evenly spread
ROWS, COLS, STEP = (1201, 3118), (1, 8638), 3
COLOUR = {"chl": "chlor_a", "bbp": "bbp_443"}
SCALE, SHIFT = 10_000, {"chl": 0.0, "bbp": 2.5}       # log10 values as whole numbers; bbp is moved so that they fit
MISSING = -32768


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


# ---------------------------------------------------------------- ocean colour

def colour_path(cfg: Config, start: pd.Timestamp) -> Path:
    return world.folder(cfg) / "occci" / f"{start:%Y%m%d}.npz"


def to_cells(v: np.ndarray, shift: float) -> tuple[np.ndarray, np.ndarray]:
    """Mean log10 of the (up to four) valid pixels of each cell, south to north and 0 to 360, and how many there were."""
    v = np.asarray(v, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where((v > 0) & (v < 1e30), np.log10(np.where(v > 0, v, 1.0)), np.nan)
    four = x.reshape(world.LAT.size, 2, world.LON.size, 2).transpose(0, 2, 1, 3).reshape(world.SHAPE + (4,))
    n = np.isfinite(four).sum(axis=2)
    mean = np.where(n > 0, np.nansum(four, axis=2) / np.maximum(n, 1), np.nan) + shift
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


def main(argv: list[str]) -> int:
    cfg = load_config(None)
    if argv[0] == "sst":
        cells = np.flatnonzero(world.kept(cfg))
        with ProcessPoolExecutor(int(argv[3]) if len(argv) > 3 else 12, get_context("spawn"), _start, (cells,)) as pool:
            failed = [e for e in (sst_year(cfg, y, pool) for y in range(int(argv[1]), int(argv[2]) + 1)) if e]
    else:
        failed = colour(cfg, int(argv[1]) if len(argv) > 1 else 5)
    print(f"{len(failed)} failed", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
