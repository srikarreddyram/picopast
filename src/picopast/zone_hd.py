"""Hospitable zones at the satellite's own 4.6 km: the record behind the high-definition maps.

The index is the picoeukaryote record without sea temperature (``climate.sst_free_maps``), every reliable pixel, every
8-day period of 2012-2026. A pixel is hospitable when its index is above its sea's threshold, the same two numbers the
0.25 degree zones use (``habitat.thresholds``). No test reads this file; it is for looking at.

``picopast zone-hd`` writes ``data/products/zones_4km/zones_peuk_snpp.nc`` (opens in QGIS, Panoply, xarray).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import stress
from picopast.climate_maps import CELL, coarsen
from picopast.config import Config

FOLDER = "zones_4km"
SCALE = 0.001                    # the index is stored as whole thousandths of an SD
SEASONS = {"Winter (January, February)": (1, 2), "Pre-monsoon (March to June)": (3, 4, 5, 6),
           "Monsoon (July, August)": (7, 8), "Post-monsoon (September to December)": (9, 10, 11, 12)}


def path(cfg: Config, group: str = "peuk", sensor: str = "snpp") -> Path:
    return cfg.path("products") / FOLDER / f"zones_{group}_{sensor}.nc"


def sea_thresholds(cfg: Config, record: str = "peuk_nosst") -> dict:
    """The two thresholds of the 0.25 degree zones, in SD of the index."""
    starts, _ = H.calendar()
    values, lat, lon = H.load_record(cfg, record, starts)
    cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), H.primary_points(cfg))
    return H.thresholds(values, cells, lon, H.baseline_mask(starts))


def threshold_row(lon, thr: dict) -> np.ndarray:
    """The threshold that applies at each longitude."""
    return np.where(H.sea_of(lon) == H.SEAS[0], thr[H.SEAS[0]], thr[H.SEAS[1]])


def build(cfg: Config, refresh: bool = False, maps=None, thr: dict | None = None, out: Path | None = None) -> Path:
    """Write the 4.6 km index and zone, one 8-day period at a time (about 1.5 MB of memory each)."""
    import netCDF4

    from picopast.climate import sst_free_maps

    out = out or path(cfg)
    if out.exists() and not refresh:
        return out
    thr = thr or sea_thresholds(cfg)
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    part.unlink(missing_ok=True)
    first = pd.Timestamp(H.FIRST)
    with netCDF4.Dataset(part, "w") as nc:
        for t, (start, z, lat, lon) in enumerate(maps if maps is not None else sst_free_maps(cfg)):
            if t == 0:
                nc.setncatts({
                    "title": "Water hospitable to picoeukaryotes, North Indian Ocean, 8-day periods at 1/24 degree",
                    "summary": "Relative index learned from VIIRS SNPP without sea temperature. It is not a cell count.",
                    "definition": "hospitable = index above its sea's 2012-2019 median (docs/habitat_preregistration.md)",
                    "threshold_arabian_sea_west_of_77.5E": thr[H.SEAS[0]],
                    "threshold_bay_of_bengal_east_of_77.5E": thr[H.SEAS[1]], "Conventions": "CF-1.8"})
                for name, axis, unit in (("lat", lat, "degrees_north"), ("lon", lon, "degrees_east")):
                    nc.createDimension(name, len(axis))
                    v = nc.createVariable(name, "f8", (name,))
                    v[:], v.units = axis, unit
                nc.createDimension("time", None)
                v = nc.createVariable("time", "i4", ("time",))
                v.units, v.long_name = f"days since {first:%Y-%m-%d}", "first day of the 8-day period"
                kw = {"zlib": True, "complevel": 4, "shuffle": True, "chunksizes": (1, len(lat), len(lon))}
                index = nc.createVariable("index", "i2", ("time", "lat", "lon"), fill_value=-32768, **kw)
                index.setncatts({"scale_factor": SCALE, "units": "1", "long_name": "picoeukaryote relative index, in standard deviations"})
                zone = nc.createVariable("hospitable", "i1", ("time", "lat", "lon"), fill_value=-1, **kw)
                zone.setncatts({"flag_values": np.array([0, 1], "i1"), "flag_meanings": "not_hospitable hospitable"})
                index.set_auto_maskandscale(False)
                zone.set_auto_maskandscale(False)
                row = threshold_row(lon, thr)[None, :]
            ok = np.isfinite(z)
            nc["time"][t] = (pd.Timestamp(start) - first).days
            index[t] = np.where(ok, np.clip(np.round(np.nan_to_num(z) / SCALE), -32767, 32767), -32768).astype(np.int16)
            zone[t] = np.where(ok, np.nan_to_num(z) > row, -1).astype(np.int8)
    part.rename(out)
    return out


def open_zones(cfg: Config) -> xr.Dataset:
    return xr.open_dataset(build(cfg))


def thresholds_of(ds: xr.Dataset) -> dict:
    return {H.SEAS[0]: float(ds.attrs["threshold_arabian_sea_west_of_77.5E"]),
            H.SEAS[1]: float(ds.attrs["threshold_bay_of_bengal_east_of_77.5E"])}


def frequency(ds: xr.Dataset, months: tuple[int, ...], years: tuple[int, int] = (2012, 2019)) -> tuple[np.ndarray, np.ndarray]:
    """(share of the seen periods in which each pixel was hospitable, number of periods seen)."""
    t = pd.DatetimeIndex(ds["time"].values)
    yes = np.zeros((ds.sizes["lat"], ds.sizes["lon"]), np.int32)
    seen = np.zeros_like(yes)
    for i in np.flatnonzero(t.month.isin(months) & (t.year >= years[0]) & (t.year <= years[1])):
        z = ds["hospitable"][int(i)].values                                 # 0, 1 or NaN
        yes += z == 1
        seen += np.isfinite(z)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(seen > 0, yes / seen, np.nan), seen


def agreement_with_cells(cfg: Config, ds: xr.Dataset, step: int = 5) -> dict:
    """How well the 4.6 km maps agree with the 0.25 degree zones the results use: every `step`-th period, study cells.
    A cell's 4.6 km answer is the side on which the mean of its pixels lies."""
    starts, _ = H.calendar()
    values, lat, lon = H.load_record(cfg, "peuk_nosst", starts)
    cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), H.primary_points(cfg))
    thr = thresholds_of(ds)
    row = threshold_row(lon, thr)[None, :]
    where = {t: i for i, t in enumerate(starts)}
    same = total = 0
    share = []
    for i in range(0, ds.sizes["time"], step):
        x = ds["index"][i].values
        c = coarsen(np.nan_to_num(x), np.isfinite(x))[::-1]                  # the cells run south to north
        v = values[where[pd.Timestamp(ds["time"].values[i])]]
        ok = np.isfinite(c) & np.isfinite(v) & cells
        same += int(((c > row) == (v > row))[ok].sum())
        total += int(ok.sum())
        big = np.repeat(np.repeat(ok[::-1], CELL, 0), CELL, 1)
        h = ds["hospitable"][i].values[big]
        share.append((np.nanmean(h), float((v > row)[ok].mean()), int(ok.sum())))
    s = np.array(share)
    w = s[:, 2] / s[:, 2].sum()
    return {"cells_same": same / total, "cell_periods": total, "share_4km": float(w @ s[:, 0]),
            "share_cells": float(w @ s[:, 1])}


def slot_frequency(ds: xr.Dataset) -> np.ndarray:
    """(46, lat, lon) baseline share of hospitable periods per 8-day slot at 4.6 km (the slot and its two neighbours)."""
    t = pd.DatetimeIndex(ds["time"].values)
    slot, base = stress.slots(t), H.baseline_mask(t)
    yes = np.zeros((46, ds.sizes["lat"], ds.sizes["lon"]), np.int16)
    seen = np.zeros_like(yes)
    for i in np.flatnonzero(base):
        z = ds["hospitable"][int(i)].values
        yes[slot[i]] += z == 1
        seen[slot[i]] += np.isfinite(z)
    y = sum(np.roll(yes, k, axis=0) for k in (-1, 0, 1))
    n = sum(np.roll(seen, k, axis=0) for k in (-1, 0, 1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= H.MIN_CLIM, y / n, np.nan).astype(np.float32)
