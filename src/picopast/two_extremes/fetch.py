"""The two global downloads: sea temperature since 1982 and ocean colour since 1997. No login needed. Both can be stopped and resumed.

    python -m picopast.two_extremes.fetch sst 1991 2026        # NOAA OISST v2.1, about 0.5 GB a year; only the needed cells are kept
    python -m picopast.two_extremes.fetch colour               # ESA OC-CCI v6.0, 8-day, chlorophyll and backscatter
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.config import Config, load_config
from picopast.two_extremes import world

SST_URL = "https://downloads.psl.noaa.gov/Datasets/noaa.oisst.v2.highres/sst.day.mean.{year}.nc"
#: OC-CCI's 1/24 degree grid: 40N to 40S and every third pixel, so four of the 36 pixels of a 0.25 degree cell, evenly spread
ROWS, COLS, STEP = (1201, 3118), (1, 8638), 3
COLOUR = {"chl": "chlor_a", "bbp": "bbp_443"}
SCALE, SHIFT = 10_000, {"chl": 0.0, "bbp": 2.5}       # log10 values as whole numbers; bbp is moved so that they fit
MISSING = -32768


# ---------------------------------------------------------------- sea temperature

def sst_path(cfg: Config, year: int) -> Path:
    return world.folder(cfg) / "oisst" / f"{year}.npz"


def sst_year(cfg: Config, year: int) -> str:
    """One year of daily temperature at the kept cells, in hundredths of a degree. The global file is deleted after the cut."""
    from picopast.ingest.open_data import _download_resumable

    out = sst_path(cfg, year)
    if out.exists():
        return ""
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_name(f"{year}.global.nc")
    try:
        _download_resumable(SST_URL.format(year=year), raw)
        cells = np.flatnonzero(world.kept(cfg))
        with xr.open_dataset(raw) as ds:
            s = ds["sst"].sel(lat=slice(-40, 40))
            if not (np.allclose(s["lat"], world.LAT) and np.allclose(s["lon"], world.LON)):
                return f"{year}: the grid of the file is not the expected one"
            days = pd.DatetimeIndex(s["time"].values)
            v = np.empty((len(days), cells.size), np.int16)
            for a in range(0, len(days), 31):
                x = s.isel(time=slice(a, a + 31)).values.reshape(-1, world.LAT.size * world.LON.size)[:, cells]
                v[a:a + 31] = np.where(np.isfinite(x), np.round(100 * np.nan_to_num(x)), MISSING)
        part = out.with_name(f"{year}.part.npz")
        np.savez_compressed(part, sst=v, days=days.values.astype("datetime64[D]"))
        part.rename(out)
        return ""
    except Exception as e:                      # one lost year must not stop the others; the caller sees the list
        return f"{year}: {type(e).__name__} {e}"
    finally:
        raw.unlink(missing_ok=True)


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


def colour_period(cfg: Config, index: int, start: pd.Timestamp) -> str:
    from picopast.ingest.occci import URL
    from picopast.ingest.open_data import _dap_array

    out = colour_path(cfg, start)
    if out.exists():
        return ""
    cells, data = np.flatnonzero(world.kept(cfg)), {}
    try:
        for k, name in COLOUR.items():
            v = _dap_array(URL, f"{name}.{name}[{index}][{ROWS[0]}:{STEP}:{ROWS[1]}][{COLS[0]}:{STEP}:{COLS[1]}]", ">f4", pause=0.5)
            shape = ((ROWS[1] - ROWS[0]) // STEP + 1, (COLS[1] - COLS[0]) // STEP + 1)
            if v.size != shape[0] * shape[1]:
                return f"{start:%Y-%m-%d} {k}: {v.size} values, expected {shape[0] * shape[1]}"
            whole, n = to_cells(v.reshape(shape), SHIFT[k])
            data[k], data[f"n_{k}"] = whole.ravel()[cells], n.ravel()[cells]
        out.parent.mkdir(parents=True, exist_ok=True)
        part = out.with_name(out.stem + ".part.npz")
        np.savez_compressed(part, **data)
        part.rename(out)
        return ""
    except Exception as e:
        return f"{start:%Y-%m-%d}: {type(e).__name__} {e}"


def colour(cfg: Config, workers: int = 5) -> list[str]:
    from picopast.ingest.occci import calendar

    world.kept(cfg)
    with ThreadPoolExecutor(workers) as pool:
        return [e for e in pool.map(lambda j: colour_period(cfg, *j), enumerate(calendar())) if e]


def main(argv: list[str]) -> int:
    cfg = load_config(None)
    if argv[0] == "sst":
        world.kept(cfg)
        years = range(int(argv[1]), int(argv[2]) + 1)
        with ThreadPoolExecutor(int(argv[3]) if len(argv) > 3 else 2) as pool:
            failed = [e for e in pool.map(lambda y: sst_year(cfg, y), years) if e]
    else:
        failed = colour(cfg, int(argv[1]) if len(argv) > 1 else 5)
    print(f"{len(failed)} failed", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
