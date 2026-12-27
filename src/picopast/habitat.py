"""Hospitable zones for picoeukaryotes: the pieces shared by the comparison and the forecast.

Rules: ``docs/habitat_preregistration.md`` (committed 2026-12-27 before any value here was computed).

A cell is *hospitable* in an 8-day period when the picoeukaryote relative index (record without sea temperature) is
above its sea's 2012-2019 median. The *zone anomaly* is that 0/1 state minus the cell's own baseline frequency for the
same 8-day slot. Nothing here is a cell count.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import storms, stress
from picopast.config import Config

OUT = Path("data/interim/habitat")
FIRST, LAST = "2012-01-01", "2026-09-22"
SEAS = ("Arabian Sea", "Bay of Bengal")
LAT_MIN = 5.0
NEAR_KM = 300.0      # study cells: this close to at least one primary storm point
FREE_KM = 500.0      # storm-free: no fix of any strength this close
R_KM = storms.R_KM
MIN_SHARE = 0.2      # valid share of a disc
MIN_CLIM = stress.MIN_CLIM
MIN_REF_CELLS = 20
Q_ZONE = 50.0

#: record name -> (file under data/interim, variable). The first is the pre-registered primary record.
RECORDS = {
    "peuk_nosst": ("climate/cells_peuk_no_sst_snpp.nc", "peuk"),
    "peuk_main": ("climate/cells_snpp.nc", "peuk"),
    "peuk_noaa20": ("climate/cells_noaa20.nc", "peuk"),
    "syn_nosst": ("climate/cells_route_d_snpp.nc", "syn_nosst"),
    "pro_nosst": ("climate/cells_route_d_snpp.nc", "pro_nosst"),
    "chl": ("stress/cube.nc", "chl"),
}


# ---------------------------------------------------------------- calendar and records

def calendar(first: str = FIRST, last: str = LAST) -> tuple[pd.DatetimeIndex, pd.DatetimeIndex]:
    """(starts, ends) of every NASA 8-day period from `first` to `last`; the year's last period ends on 31 December."""
    a, b = pd.Timestamp(first), pd.Timestamp(last)
    s = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * i) for y in range(a.year, b.year + 1)
                          for i in range(46)])
    s = s[(s >= a) & (s <= b)]
    e = pd.DatetimeIndex([min(x + pd.Timedelta(days=7), pd.Timestamp(x.year, 12, 31)) for x in s])
    return s, e


def on_calendar(values: np.ndarray, times, starts: pd.DatetimeIndex) -> np.ndarray:
    """Put (time, ...) values on the full calendar; a period without a file is all-NaN, never skipped."""
    out = np.full((len(starts),) + values.shape[1:], np.nan, np.float32)
    where = {t: i for i, t in enumerate(starts)}
    for i, t in enumerate(pd.DatetimeIndex(times)):
        if t in where:
            out[where[t]] = values[i]
    return out


def load_record(cfg: Config, name: str, starts: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(values on the calendar, lat, lon) of one 0.25 degree record."""
    file, var = RECORDS[name]
    with xr.open_dataset(cfg.path("interim") / file) as ds:
        times = ds["time"].values if "time" in ds.coords else ds["start"].values
        return on_calendar(ds[var].values, times, starts), ds["lat"].values, ds["lon"].values


# ---------------------------------------------------------------- waters

def sea_of(lon) -> np.ndarray:
    return np.where(np.asarray(lon, float) < storms.SPLIT_LON, SEAS[0], SEAS[1])


def primary_points(cfg: Config) -> pd.DataFrame:
    """The storm table's primary points, all months and latitudes (discs south of LAT_MIN are left out later)."""
    t = pd.read_parquet(cfg.path("interim") / "storms" / "storm_table.parquet")
    return t[t["primary"]].sort_values("point").reset_index(drop=True)


def near_any(lat, lon, plat, plon, km: float) -> np.ndarray:
    """True where a location is within `km` of at least one of the points."""
    lat, lon = np.asarray(lat, float).ravel(), np.asarray(lon, float).ravel()
    out = np.zeros(lat.size, bool)
    for a, b in zip(np.asarray(plat, float), np.asarray(plon, float)):
        out |= storms.haversine_km(a, b, lat, lon) <= km
    return out


def study_cells(lat, lon, ever: np.ndarray, pts: pd.DataFrame) -> np.ndarray:
    """(lat, lon) mask: cells the record ever sees, at 5 degrees north or higher, within NEAR_KM of a storm point."""
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    return ever & (la >= LAT_MIN) & near_any(la, lo, pts["lat"], pts["lon"], NEAR_KM).reshape(la.shape)


def cell_area_km2(lat, lon) -> np.ndarray:
    la, _ = np.meshgrid(lat, lon, indexing="ij")
    side = np.radians(abs(lat[1] - lat[0])) * storms.EARTH_KM
    return side * np.radians(abs(lon[1] - lon[0])) * storms.EARTH_KM * np.cos(np.radians(la))


# ---------------------------------------------------------------- the zone

def baseline_mask(starts, first: str = stress.BASELINE[0], last: str = stress.BASELINE[1]) -> np.ndarray:
    s = pd.DatetimeIndex(starts)
    return np.asarray((s >= pd.Timestamp(first)) & (s <= pd.Timestamp(last)))


def thresholds(values: np.ndarray, cells: np.ndarray, lon, base: np.ndarray, q: float = Q_ZONE) -> dict:
    """{sea: percentile q of the index over its study cells and baseline periods}."""
    sea = np.broadcast_to(sea_of(lon), cells.shape)
    return {m: float(np.nanpercentile(values[base][:, cells & (sea == m)], q)) for m in SEAS}


def zone(values: np.ndarray, cells: np.ndarray, lon, starts, base: np.ndarray, q: float = Q_ZONE) -> dict:
    """State I (1 hospitable, 0 not, NaN unseen), its baseline frequency F per slot, and the anomaly A = I - F."""
    thr = thresholds(values, cells, lon, base, q)
    tmap = np.where(sea_of(lon) == SEAS[0], thr[SEAS[0]], thr[SEAS[1]])[None, None, :]
    state = np.where(np.isfinite(values) & cells, (values > tmap).astype(np.float32), np.nan).astype(np.float32)
    slot = stress.slots(starts)
    freq = stress.climatology(state, slot, base, MIN_CLIM)
    return {"thresholds": thr, "I": state, "F": freq, "A": (state - freq[slot]).astype(np.float32), "slot": slot}


def index_anomaly(values: np.ndarray, cells: np.ndarray, starts, base: np.ndarray) -> np.ndarray:
    """The index minus its own baseline slot mean (the companion measure without a threshold)."""
    slot = stress.slots(starts)
    v = np.where(cells, values, np.nan).astype(np.float32)
    return (v - stress.climatology(v, slot, base, MIN_CLIM)[slot]).astype(np.float32)


# ---------------------------------------------------------------- storms in space and time

def period_index(times, starts: pd.DatetimeIndex, ends: pd.DatetimeIndex) -> np.ndarray:
    """Index of the 8-day period holding each time; -1 outside the calendar."""
    day = pd.DatetimeIndex(times).normalize()
    i = starts.searchsorted(day, side="right") - 1
    ok = (i >= 0) & (day <= ends[np.maximum(i, 0)])
    return np.where(ok, i, -1)


def nearest_fix_km(lat, lon, fixes: pd.DataFrame, starts, ends) -> np.ndarray:
    """(period, location) distance to the closest storm fix of any strength in that period; inf where there is none."""
    lat, lon = np.asarray(lat, float).ravel(), np.asarray(lon, float).ravel()
    k = period_index(fixes["time"], starts, ends)
    fla, flo = fixes["lat"].to_numpy(float), fixes["lon"].to_numpy(float)
    out = np.full((len(starts), lat.size), np.inf, np.float32)
    for i in np.unique(k[k >= 0]):
        for j in np.flatnonzero(k == i):
            np.minimum(out[i], storms.haversine_km(fla[j], flo[j], lat, lon), out=out[i])
    return out


def free_window(dist: np.ndarray, before: int, after: int, km: float = FREE_KM) -> np.ndarray:
    """(period, location) True where no fix comes within `km` from period k - before to k + after (inclusive);
    False where the window leaves the calendar."""
    T = dist.shape[0]
    far = dist > km
    out = np.zeros_like(far)
    for k in range(before, T - after):
        out[k] = far[k - before:k + after + 1].all(axis=0)
    return out


def reference_discs(lat, lon, cells: np.ndarray, pts: pd.DataFrame, r_km: float = R_KM
                    ) -> tuple[pd.DataFrame, list[np.ndarray]]:
    """1 degree disc centres in the study waters with at least MIN_REF_CELLS study cells, and their cell indices."""
    la, lo = np.meshgrid(np.arange(0.5, 25.0, 1.0), np.arange(50.5, 100.0, 1.0), indexing="ij")
    c = pd.DataFrame({"lat": la.ravel(), "lon": lo.ravel()})
    c = c[(c["lat"] >= LAT_MIN) & near_any(c["lat"], c["lon"], pts["lat"], pts["lon"], NEAR_KM)].reset_index(drop=True)
    idx = stress.disc_index(lat, lon, c["lat"], c["lon"], cells, r_km)
    # the cell minimum is judged on the 150 km disc, so a different radius keeps the same centres
    n = np.array([len(i) for i in (idx if r_km == R_KM else
                                   stress.disc_index(lat, lon, c["lat"], c["lon"], cells, R_KM))])
    keep = n >= MIN_REF_CELLS
    c = c[keep].reset_index(drop=True)
    c["sea"] = sea_of(c["lon"])
    return c, [i for i, k in zip(idx, keep) if k]


def heatwave_class(share) -> np.ndarray:
    """1 heatwave (>= 50% of the disc), 0 normal (< 10%), NaN in between."""
    e = np.asarray(share, float)
    return np.where(e >= storms.HOT, 1.0, np.where(e < storms.NORMAL, 0.0, np.nan))


def cyclone_season(month) -> np.ndarray:
    """The storm table's season name; only pre- and post-monsoon months enter the comparison."""
    return storms.season(month)


def four_seasons(month) -> np.ndarray:
    m = np.asarray(month)
    return np.select([m <= 2, m <= 6, m <= 8], ["winter", "pre-monsoon", "SW monsoon"], "post-monsoon")
