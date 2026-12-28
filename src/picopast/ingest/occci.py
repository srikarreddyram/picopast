"""ESA OC-CCI v6.0 8-day reflectance cut to the box (no login): a candidate extra input for the record.

OC-CCI merges SeaWiFS, MERIS, MODIS-Aqua, VIIRS and OLCI into one bias-corrected record, 1997 to 2026, on the same
1/24 degree grid and the same 8-day calendar as NASA's L3m files, with a 510 nm band that VIIRS does not have.
Read from Plymouth Marine Laboratory's THREDDS server one band and period at a time (2.9 MB each, uncompressed).

    python -m picopast.ingest.occci START END [--config config/picopast_scs.yaml] [--workers 4]
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.config import Config, load_config
from picopast.grid import global_axes
from picopast.ingest.open_data import _dap_array

URL = "https://www.oceancolour.org/thredds/dodsC/CCI_ALL-v6.0-8DAY"
BANDS = (412, 443, 490, 510, 560, 665)
FOLDER = "occci_rrs"
#: what can be read -> (folder, start of the file name, variables on the server); chlorophyll is OC-CCI's own
KINDS = {"rrs": (FOLDER, "occci_v6.0_8D", tuple(f"Rrs_{b}" for b in BANDS)), "chl": ("occci_chl", "occci_v6.0_8D_chl", ("chlor_a",))}
FILL_ABOVE = 1e30  # the server's fill value is 9.97e36


def box_index(cfg: Config) -> tuple[slice, slice, np.ndarray, np.ndarray]:
    """Row and column ranges of the box on the global grid, and the box's pixel centres (north to south)."""
    lat, lon = global_axes(cfg["grid"]["resolution_deg"])
    b = cfg.box
    iy = np.flatnonzero((lat >= b.lat_min) & (lat <= b.lat_max))
    ix = np.flatnonzero((lon >= b.lon_min) & (lon <= b.lon_max))
    return slice(iy[0], iy[-1]), slice(ix[0], ix[-1]), lat[iy], lon[ix]


def calendar() -> pd.DatetimeIndex:
    """Start date of every 8-day period on the server."""
    return pd.Timestamp("1970-01-01") + pd.to_timedelta(_dap_array(URL, "time", ">i4"), unit="D")


def out_path(cfg: Config, start: pd.Timestamp, kind: str = "rrs") -> Path:
    folder, name, _ = KINDS[kind]
    return cfg.path("raw") / folder / f"{name}_{start:%Y%m%d}.nc"


def file_of(cfg: Config, start: pd.Timestamp, kind: str = "rrs") -> Path | None:
    """The file of the 8-day period that starts on ``start``. Six labels of 1997 to 1999 name the first day with data
    instead of the first day of the period, so every day of the period is tried."""
    last = min(start + pd.Timedelta(days=7), pd.Timestamp(start.year, 12, 31))
    return next((p for t in pd.date_range(start, last) if (p := out_path(cfg, t, kind)).exists()), None)


def fetch_period(cfg: Config, index: int, start: pd.Timestamp, kind: str = "rrs") -> Path:
    out = out_path(cfg, start, kind)
    if out.exists():
        return out
    iy, ix, lat, lon = box_index(cfg)
    data = {}
    for b in KINDS[kind][2]:
        v = _dap_array(URL, f"{b}.{b}[{index}][{iy.start}:{iy.stop}][{ix.start}:{ix.stop}]", ">f4")
        if v.size != lat.size * lon.size:
            raise RuntimeError(f"{start:%Y-%m-%d} {b}: {v.size} values, expected {lat.size * lon.size}")
        v = np.where(np.abs(v) > FILL_ABOVE, np.nan, v).reshape(lat.size, lon.size).astype(np.float32)
        data[b] = (("lat", "lon"), v)
    ds = xr.Dataset(data, coords={"lat": lat, "lon": lon},
                    attrs={"source": f"{URL} (ESA OC-CCI v6.0, 8-day)", "period_start": f"{start:%Y-%m-%d}"})
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    ds.to_netcdf(part, encoding={k: {"zlib": True, "complevel": 4, "shuffle": True} for k in ds.data_vars})
    part.rename(out)
    return out


def fetch(cfg: Config, start: str, end: str, workers: int = 4, kind: str = "rrs") -> tuple[list[Path], list[str]]:
    """Every period that starts between the dates; returns the files on disk and the periods that failed."""
    times = calendar()
    jobs = [(i, t) for i, t in enumerate(times) if pd.Timestamp(start) <= t <= pd.Timestamp(end)]
    done, failed = [], []

    def one(job):
        try:
            return fetch_period(cfg, *job, kind), None
        except Exception as e:  # one lost period must not stop the others; the caller sees the list
            return None, f"{job[1]:%Y-%m-%d}: {e}"

    with ThreadPoolExecutor(workers) as pool:
        for path, err in pool.map(one, jobs):
            if err:
                failed.append(err)
            else:
                done.append(path)
    return done, failed


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("start")
    p.add_argument("end")
    p.add_argument("--config")
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args(argv)
    done, failed = fetch(load_config(a.config), a.start, a.end, a.workers)
    print(f"{len(done)} periods on disk, {len(failed)} failed", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
