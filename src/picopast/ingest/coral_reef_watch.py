"""NOAA Coral Reef Watch's daily marine heatwave maps, cut to the box (no login): another team's heatwaves.

Version 1.0.1, 5 km, from CoralTemp v3.1 sea temperature and the normal of 1985-2012. Category 0 is no heatwave, 1 to 5 are
heatwaves of growing strength, negative values are land and ice. Only the part of each file that holds the box is read.

    python -m picopast.ingest.coral_reef_watch START END [--workers 6]
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import fsspec
import h5py
import numpy as np
import pandas as pd

from picopast.config import Config, load_config

URL = "https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/marine_heatwave/v1.0.1/category/nc"
FOLDER = "crw_heatwave"
BLOCK = 131_072                  # bytes per request


def path_of(cfg: Config, day: pd.Timestamp) -> Path:
    return cfg.path("raw") / FOLDER / f"{day:%Y}" / f"{day:%Y%m%d}.npz"


def cut(cfg: Config, h: h5py.File) -> np.ndarray:
    """The box of one global file, south to north, as int8: 0 no heatwave, 1 to 5 its category, -1 land or ice.

    Land and ice are negative in the files up to June 2024 and 251 in the later ones, so everything outside 0 to 5 is taken as such."""
    lat, lon, v, b = h["lat"][:], h["lon"][:], h["heatwave_category"], cfg.box
    if float(np.ravel(v.attrs.get("scale_factor", 1))[0]) != 1 or float(np.ravel(v.attrs.get("add_offset", 0))[0]) != 0:
        raise ValueError("the categories are packed: check the file before using it")
    iy = np.flatnonzero((lat >= b.lat_min) & (lat <= b.lat_max))
    ix = np.flatnonzero((lon >= b.lon_min) & (lon <= b.lon_max))
    a = np.asarray(v[0, iy[0]:iy[-1] + 1, ix[0]:ix[-1] + 1]).astype(np.int16)
    a = np.where((a >= 0) & (a <= 5), a, -1).astype(np.int8)
    return a if lat[iy[0]] < lat[iy[-1]] else a[::-1]


def one_day(job) -> str:
    """Fetch one day. A file holds the globe in quarters; only the quarter with the box is read. Returns "" or what went wrong."""
    cfg, day = job
    out, error = path_of(cfg, day), ""
    fs = fsspec.filesystem("http")
    for attempt in range(4):
        try:
            with fs.open(f"{URL}/{day:%Y}/noaa-crw_mhw_v1.0.1_category_{day:%Y%m%d}.nc", block_size=BLOCK, cache_type="blockcache") as f, h5py.File(f, "r") as h:
                a = cut(cfg, h)
            out.parent.mkdir(parents=True, exist_ok=True)
            part = out.with_suffix(".part.npz")
            np.savez_compressed(part, category=a)
            part.rename(out)
            return ""
        except FileNotFoundError:
            return f"{day:%Y-%m-%d}: not on the server"
        except Exception as e:                      # dropped connections come in many kinds; what stays wrong is reported
            error = f"{day:%Y-%m-%d}: {type(e).__name__}"
            time.sleep(5 * (attempt + 1))
    return error


def fetch(cfg: Config, start, end, workers: int = 6) -> list[str]:
    """Every day between the dates that is not on disk yet; returns the days that failed."""
    jobs = [(cfg, d) for d in pd.date_range(start, end) if not path_of(cfg, d).exists()]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        return [e for e in pool.map(one_day, jobs, chunksize=8) if e]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("start")
    p.add_argument("end")
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args(argv)
    failed = fetch(load_config(None), a.start, a.end, a.workers)
    print(f"{len(failed)} days failed", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
