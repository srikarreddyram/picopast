"""MOANA in small windows along a ship's track, for ship counts outside the study box.

A global daily PACE file is 0.8 GB; a day's track needs a window of a few degrees. Each window is read straight from the
archive, run through MOANA with the CMC temperature of the same day, and kept as three groups, flags and an
"at least 25 km from land" mask in ``data/interim/moana/tracks/``.
"""

from __future__ import annotations

import time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.config import Box, Config
from picopast.grid import coast_mask, global_axes, nearest_to_grid

PAD = 0.2                        # degrees around the day's stations: more than the 3 x 3 pixels need
SHORE = 0.6                      # degrees around that, so that land just outside the window is seen
GAP = "file in the archive"      # the end of the message for a day the archive does not have


def windows(stations: pd.DataFrame) -> list[tuple[str, pd.Timestamp, int, Box]]:
    """(cruise, date, part, window): one window per cruise and date, two where the ship crossed the date line."""
    out = []
    for (cruise, day), z in stations.groupby(["cruise", "date"]):
        crosses = z["lon"].max() - z["lon"].min() > 180
        for part, q in enumerate([z[z["lon"] < 0], z[z["lon"] >= 0]] if crosses else [z]):
            out.append((cruise, day, part, Box(q["lat"].min() - PAD, q["lat"].max() + PAD,
                                               max(q["lon"].min() - PAD, -180.0), min(q["lon"].max() + PAD, 180.0))))
    return out


def path(cfg: Config, cruise: str, day: pd.Timestamp, part: int, offset: int) -> Path:
    return cfg.path("interim") / "moana" / "tracks" / f"{cruise}_{day:%Y%m%d}_{part}_{offset:+d}.nc"


@lru_cache(maxsize=1)
def _session():
    import earthaccess

    from picopast.ingest import earthdata

    earthdata.login(interactive=False)
    return earthaccess.get_fsspec_https_session()


def offshore_mask(water: xr.DataArray, lat: np.ndarray, lon: np.ndarray, km: float, resolution_deg: float = 1 / 24) -> np.ndarray:
    """True at (lat, lon) pixels at least `km` from land. `water` must reach SHORE degrees further on every side."""
    all_lat, all_lon = global_axes(resolution_deg)
    big_lat = all_lat[(all_lat >= lat.min() - SHORE) & (all_lat <= lat.max() + SHORE)]
    big_lon = all_lon[(all_lon >= lon.min() - SHORE) & (all_lon <= lon.max() + SHORE)]
    w = nearest_to_grid(water.astype(float), big_lat, big_lon).transpose("lat", "lon").values > 0.5
    far = xr.DataArray(coast_mask(w, big_lat, resolution_deg, km), dims=("lat", "lon"), coords={"lat": big_lat, "lon": big_lon})
    return far.sel(lat=xr.DataArray(lat, dims="lat"), lon=xr.DataArray(lon, dims="lon"), method="nearest").values


def _one(job) -> str:
    """Read one window, run MOANA, write it. Returns "" or what went wrong."""
    cfg, out, box, rrs_url, sst_url, mapping = job
    from picopast.ingest.earthdata import read_box_chunked
    from picopast.moana.grid_run import moana_on_grid

    error = ""
    for attempt in range(4):
        try:
            fs = _session()
            rrs = read_box_chunked(fs, rrs_url, ["Rrs"], box)
            wide = Box(box.lat_min - SHORE - 0.2, box.lat_max + SHORE + 0.2, box.lon_min - SHORE - 0.2, box.lon_max + SHORE + 0.2)
            with fs.open(sst_url, block_size=2**20) as f, xr.open_dataset(f, engine="h5netcdf") as h:
                sea = h[["analysed_sst", "mask"]].isel(time=0).sel(lat=slice(wide.lat_min, wide.lat_max),
                                                                   lon=slice(wide.lon_min, wide.lon_max)).load()
            ds = moana_on_grid(rrs["Rrs"], sea["analysed_sst"] - 273.15, pc_mapping=mapping)
            water = (sea["mask"].fillna(0).astype(int) & 1) > 0
            ds["offshore"] = (("lat", "lon"), offshore_mask(water, ds["lat"].values, ds["lon"].values,
                                                             cfg["grid"]["coast_mask_km"]).astype(np.uint8))
            ds.attrs.update(rrs_file=rrs_url.rsplit("/", 1)[-1], sst_file=sst_url.rsplit("/", 1)[-1])
            part = out.with_suffix(".part")
            ds.to_netcdf(part, encoding={v: {"zlib": True, "complevel": 4} for v in ds.data_vars})
            part.rename(out)
            return ""
        except Exception as e:                                       # the archive drops connections; anything else shows up again
            error = f"{out.name}: {type(e).__name__}: {e}"
            _session.cache_clear()
            time.sleep(5 * (attempt + 1))
    return error


def run(cfg: Config, stations: pd.DataFrame, offset: int = 0, mapping: str = "operational", workers: int = 2) -> list[str]:
    """Make the windows of the day `offset` days from each station date. Finished ones are kept. Returns the failures."""
    from picopast.ingest import earthdata

    jobs = [(c, d, k, b) for c, d, k, b in windows(stations) if not path(cfg, c, d, k, offset).exists()]
    if not jobs:
        return []
    path(cfg, *jobs[0][:3], offset).parent.mkdir(parents=True, exist_ok=True)
    days = sorted({d + pd.Timedelta(days=offset) for _, d, _, _ in jobs})
    first, last = f"{days[0]:%Y-%m-%d}", f"{days[-1]:%Y-%m-%d}"
    rrs = {g.name.split(".")[1]: g.url for g in earthdata.find(cfg, "pace_rrs", first, last, "DAY") if g.url}
    sst = {g.name[:8]: g.url for g in earthdata.find(cfg, "cmc_sst", first, last) if g.url}
    todo, missing = [], []
    for c, d, k, b in jobs:
        key = f"{d + pd.Timedelta(days=offset):%Y%m%d}"
        if key in rrs and key in sst:
            todo.append((cfg, path(cfg, c, d, k, offset), b, rrs[key], sst[key], mapping))
        else:
            missing.append(f"{c} {key}: no {'PACE' if key not in rrs else 'temperature'} {GAP}")
    with ProcessPoolExecutor(workers) as pool:
        return missing + [e for e in pool.map(_one, todo) if e]


def match_tracks(cfg: Config, stations: pd.DataFrame, group: str, window_px: int = 3, min_valid_px: int = 5,
                 offsets: tuple[int, ...] = (0, -1, 1)) -> pd.DataFrame:
    """``matchup.match`` over the windows: the same day first, then the day before, then the day after."""
    from picopast.matchup import match

    s = stations.assign(sat_value=np.nan, sat_n_valid=0, sat_day_offset=np.nan, offshore=False)
    for cruise, day, part, box in windows(stations):
        rows = s.index[(s["cruise"] == cruise) & (s["date"] == day) & s["lon"].between(box.lon_min, box.lon_max)]
        for off in offsets:
            f = path(cfg, cruise, day, part, off)
            left = rows[s.loc[rows, "sat_value"].isna()]
            if left.empty or not f.exists():
                continue
            with xr.open_dataset(f) as ds:
                ds = ds.load()
            far = ds["offshore"] == 1
            field = ds[group].where((ds["flags"] == 0) & far).expand_dims(time=[day])
            here = s.loc[left]
            iy = np.abs(ds["lat"].values[None, :] - here["lat"].to_numpy()[:, None]).argmin(1)
            ix = np.abs(ds["lon"].values[None, :] - here["lon"].to_numpy()[:, None]).argmin(1)
            s.loc[left, "offshore"] = far.values[iy, ix]
            got = match(here.drop(columns=["sat_value", "sat_n_valid", "sat_day_offset"]).assign(time_utc=day), field, window_px, min_valid_px, (0,))
            ok = got["sat_value"].notna().to_numpy()
            s.loc[left[ok], ["sat_value", "sat_n_valid"]] = got.loc[ok, ["sat_value", "sat_n_valid"]].to_numpy()
            s.loc[left[ok], "sat_day_offset"] = off
    return s
