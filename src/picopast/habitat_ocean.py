"""The water column on the study grid: mixed-layer depth, 100 m temperature and surface salinity, 8-day means.

Source: Copernicus Marine ARMOR3D (observation-based, daily, 0.125 degree), downloaded by
``picopast.ingest.copernicus``. Rules: ``docs/habitat_preregistration.md``, A8. The multi-year version runs to
30 June 2025; from 1 July 2025 the near-real-time version is used, shifted in every cell by its mean difference from
the multi-year version over their overlap.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast.config import Config

ITEMS = {"mld": ("armor3d_mld", "mlotst"), "t100": ("armor3d_t100", "to"), "sss": ("armor3d_sss", "so")}
UNITS = {"mld": "m", "t100": "deg C", "sss": "PSU"}
SWITCH = pd.Timestamp("2025-07-01")
OVERLAP = (pd.Timestamp("2024-09-08"), pd.Timestamp("2025-06-30"))


def to_grid(x: np.ndarray, min_valid: int = 2) -> np.ndarray:
    """(time, 2 ny, 2 nx) at 0.125 degree to (time, ny, nx) at 0.25 degree: mean of the valid cells of each 2 x 2."""
    t, ny, nx = x.shape
    b = x.reshape(t, ny // 2, 2, nx // 2, 2)
    ok = np.isfinite(b)
    n = ok.sum(axis=(2, 4))
    s = np.where(ok, b, 0.0).sum(axis=(2, 4))
    return np.where(n >= min_valid, s / np.maximum(n, 1), np.nan).astype(np.float32)


def files(cfg: Config, item: str, kind: str) -> list[Path]:
    return sorted((cfg.path("raw") / "copernicus" / item).glob(f"{item}_{kind}_*.nc"))


def daily(cfg: Config, name: str, kind: str):
    """Yield (days, values on the 0.25 degree grid) file by file."""
    item, var = ITEMS[name]
    for f in files(cfg, item, kind):
        with xr.open_dataset(f) as ds:
            x = ds[var]
            if "depth" in x.dims:
                x = x.isel(depth=0)
            yield pd.DatetimeIndex(ds["time"].values).normalize(), to_grid(x.values.astype(np.float32))


def combine(my, nrt, starts, ends, shape, switch=SWITCH, overlap=OVERLAP) -> tuple[np.ndarray, np.ndarray, dict]:
    """8-day means from daily (days, values) chunks: multi-year before `switch`, shifted near-real-time after it.
    Returns (periods x grid, the shift per cell, facts)."""
    total = np.zeros((len(starts),) + shape)
    count = np.zeros((len(starts),) + shape)
    ov = {}

    def add(days, vals, keep):
        k = H.period_index(days, starts, ends)
        for i in np.flatnonzero(keep & (k >= 0)):
            ok = np.isfinite(vals[i])
            total[k[i]][ok] += vals[i][ok]
            count[k[i]][ok] += 1

    seen = set()
    for days, vals in my:
        inside = (days >= overlap[0]) & (days <= overlap[1])
        for i in np.flatnonzero(inside):
            ov[days[i]] = vals[i]
        new = np.array([d not in seen for d in days])
        seen.update(days)
        add(days, vals, new & np.asarray(days < switch))
    diff_sum, diff_n, late = np.zeros(shape), np.zeros(shape), {}
    for days, vals in nrt:
        for i, d in enumerate(days):
            if d in ov:
                x = vals[i] - ov.pop(d)
                ok = np.isfinite(x)
                diff_sum[ok] += x[ok]
                diff_n[ok] += 1
            if d >= switch and d not in late:
                late[d] = vals[i]
    shift = np.where(diff_n >= 60, diff_sum / np.maximum(diff_n, 1), np.nan)
    if late:
        ds = pd.DatetimeIndex(sorted(late))
        for d in ds:                                    # one day at a time keeps memory flat
            add(pd.DatetimeIndex([d]), (late[d] - shift)[None], np.array([True]))
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(count > 0, total / count, np.nan).astype(np.float32)
    return out, shift, {"overlap_days": int(diff_n.max()), "near_real_time_days": len(late)}


def build(cfg: Config, refresh: bool = False) -> xr.Dataset:
    """(period, lat, lon) mld, t100 and sss on the study calendar and grid. Cached."""
    out = H.OUT / "ocean_8D.nc"
    if out.exists() and not refresh:
        return xr.open_dataset(out).load()
    starts, ends = H.calendar()
    with xr.open_dataset(cfg.path("interim") / "climate" / "heatwave_cells_8D.nc") as g:
        lat, lon = g["lat"].values, g["lon"].values
    data, attrs = {}, {"source": "Copernicus Marine ARMOR3D (see docs/reports/copernicus_data.md)"}
    for name, (item, _) in ITEMS.items():
        if not files(cfg, item, "my") or not files(cfg, item, "nrt"):
            raise RuntimeError(f"{item} is not downloaded: run `picopast fetch-copernicus` first")
        x, shift, facts = combine(daily(cfg, name, "my"), daily(cfg, name, "nrt"), starts, ends, (lat.size, lon.size))
        data[name] = (("time", "lat", "lon"), x, {"units": UNITS[name]})
        data[f"{name}_nrt_shift"] = (("lat", "lon"), shift.astype(np.float32), {"units": UNITS[name]})
        attrs.update({f"{name}_{k}": v for k, v in facts.items()})
    ds = xr.Dataset(data, coords={"time": starts, "lat": lat, "lon": lon}, attrs=attrs)
    out.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out, encoding={v: {"zlib": True, "complevel": 4} for v in data})
    return ds


def anomaly(x: np.ndarray, starts, base: np.ndarray) -> np.ndarray:
    """Minus the cell's own baseline mean for the same 8-day slot."""
    slot = H.stress.slots(starts)
    return (x - H.stress.climatology(x, slot, base, H.MIN_CLIM)[slot]).astype(np.float32)
