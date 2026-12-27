"""Save today's Copernicus 10-day ocean forecast for the study box, because the service does not keep old ones.

Run by a small background job (``scripts/archive_job.sh install``). It works on its own: it imports nothing from
picopast and needs only copernicusmarine and the user's own login, which the library reads by itself.

One file per issued forecast, named by the last day it reaches, on the study's 0.25 degree grid (5-25N, 50-100E):
mixed-layer depth, temperature at the surface and at 92 m, surface salinity. An issue already saved is skipped after a
quick look at the calendar, so running it several times a day costs almost nothing. A new issue is about 130 MB of
download and 1 to 2 MB on disk.
"""

from __future__ import annotations

import argparse
import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

BOX = {"minimum_longitude": 50.0, "maximum_longitude": 100.0, "minimum_latitude": 5.0, "maximum_latitude": 25.0}
PRODUCT = "GLOBAL_ANALYSISFORECAST_PHY_001_024"
FIELDS = {  # name: (dataset, variable, depth range, unit)
    "mld": ("cmems_mod_glo_phy_anfc_0.083deg_P1D-m", "mlotst", None, "m"),
    "sst": ("cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m", "thetao", (0.0, 1.0), "degC"),
    "t92": ("cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m", "thetao", (92.0, 93.0), "degC"),
    "sss": ("cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m", "so", (0.0, 1.0), "PSU"),
}
DEFAULT = Path.home() / ".local" / "share" / "picopast" / "copernicus_forecasts"


def to_quarter_degree(x, lat, lon):
    """Mean of the valid 1/12 degree points inside each 0.25 degree cell (centres 5.125..24.875, 50.125..99.875)."""
    import numpy as np

    iy, ix = np.floor((lat - 5.0) / 0.25 + 1e-6).astype(int), np.floor((lon - 50.0) / 0.25 + 1e-6).astype(int)
    ky, kx = np.nonzero((iy >= 0) & (iy < 80))[0], np.nonzero((ix >= 0) & (ix < 200))[0]
    cell = (iy[ky][:, None] * 200 + ix[kx][None, :]).ravel()
    out = np.full((x.shape[0], 80, 200), np.nan, np.float32)
    for t in range(x.shape[0]):
        v = x[t][np.ix_(ky, kx)].ravel()
        ok = np.isfinite(v)
        n = np.bincount(cell[ok], minlength=16000)
        s = np.bincount(cell[ok], v[ok].astype(float), 16000)
        out[t] = np.where(n >= 3, s / np.maximum(n, 1), np.nan).reshape(80, 200)
    return out


def opened(name: str, first=None, last=None):
    import copernicusmarine as cm

    dataset, var, depth, _ = FIELDS[name]
    kw = {} if depth is None else {"minimum_depth": depth[0], "maximum_depth": depth[1]}
    if first is not None:
        kw |= {"start_datetime": first, "end_datetime": last}
    return cm.open_dataset(dataset_id=dataset, variables=[var], service="arco-geo-series", chunk_size_limit=1, **BOX,
                           **kw)[var]


def save(root: Path) -> str:
    import numpy as np
    import pandas as pd
    import xarray as xr

    now = datetime.now(timezone.utc)
    last = pd.Timestamp(opened("mld")["time"].values[-1]).normalize()
    path = root / f"{last:%Y}" / f"forecast_to_{last:%Y%m%d}.nc"
    if path.exists():
        return f"already saved: {path.name}"
    if last <= pd.Timestamp(now.date()):
        return f"nothing to save: the service only reaches {last:%Y-%m-%d}"
    first = pd.Timestamp(now.date()) - timedelta(days=1)

    def one(name):
        x = opened(name, f"{first:%Y-%m-%d}", f"{last:%Y-%m-%d}")
        x = x.isel(depth=0) if "depth" in x.dims else x
        x = x.load()
        return name, pd.DatetimeIndex(x["time"].values), to_quarter_degree(x.values, x["latitude"].values,
                                                                           x["longitude"].values)

    with ThreadPoolExecutor(4) as pool:
        got = {n: (t, v) for n, t, v in pool.map(one, FIELDS)}
    days = got["mld"][0]
    if any(not t.equals(days) for t, _ in got.values()):
        raise RuntimeError("the fields do not cover the same days")
    ds = xr.Dataset({n: (("time", "lat", "lon"), v, {"units": FIELDS[n][3]}) for n, (_, v) in got.items()},
                    coords={"time": days, "lat": np.arange(5.125, 25, 0.25), "lon": np.arange(50.125, 100, 0.25)},
                    attrs={"source": f"Copernicus Marine {PRODUCT}", "saved_at_utc": f"{now:%Y-%m-%dT%H:%M:%SZ}",
                           "last_day": f"{last:%Y-%m-%d}",
                           "note": "0.25 degree means of the 1/12 degree daily fields, as served at the time of saving. "
                                   "The files carry no issue date; the forecast reaches about 9 days past its issue."})
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    ds.to_netcdf(part, engine="h5netcdf", encoding={n: {"zlib": True, "complevel": 4} for n in FIELDS})
    part.replace(path)
    return f"saved {path.name}: {days[0]:%Y-%m-%d} to {last:%Y-%m-%d}, {path.stat().st_size / 1e6:.1f} MB"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=DEFAULT, help=f"where the files go (default {DEFAULT})")
    a = ap.parse_args()
    logging.getLogger("copernicusmarine").setLevel("ERROR")
    stamp = f"{datetime.now():%Y-%m-%d %H:%M}"
    try:
        print(stamp, save(a.root), flush=True)
        return 0
    except Exception as e:  # offline, service down: say so and let the next run try again
        print(stamp, f"not saved, will try again: {type(e).__name__}: {str(e)[:200]}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
