"""What goes into the regressions: the study cells, the calendar, and for every ocean its colour, heatwaves and passages.

    python -m picopast.two_extremes.stage            # after heat.py, with the ocean colour on disk; a few minutes
    python -m picopast.two_extremes.stage aqua       # beside it the chlorophyll of one satellite sensor, for one of the checks
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.config import Config, load_config
from picopast.two_extremes import fetch, passages, world

FIRST, LAST, SLOTS = 1998, 2025, 46
YEARS = LAST - FIRST + 1
DEEP_M = 200.0
MIN_NORMAL = 15                                     # values a cell needs for a normal, out of up to 84
MAX_LAT = 35.0                                      # the main analysis; cells up to 40 degrees are kept for one of the variations
SOUTH_CUT = 23                                      # the southern year starts with the slot of 4 July


# ---------------------------------------------------------------- the calendar

def calendar() -> pd.DatetimeIndex:
    """First day of each of the 1,288 periods: 46 a year, the last one of five or six days."""
    return pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(FIRST, LAST + 1) for k in range(SLOTS)])


def lengths() -> np.ndarray:
    c = calendar()
    return np.diff(np.append(c.values, np.datetime64(f"{LAST + 1}-01-01"))).astype("timedelta64[D]").astype(int)


def period_of(time) -> np.ndarray:
    """Index of the period of every day, -1 outside 1998-2025."""
    t = pd.DatetimeIndex(time)
    p = (t.year.to_numpy() - FIRST) * SLOTS + np.minimum((t.day_of_year.to_numpy() - 1) // 8, SLOTS - 1)
    return np.where((t.year >= FIRST) & (t.year <= LAST), p, -1)


def blocks(south: bool) -> np.ndarray:
    """The year of every period, 0 to 27. In the south years run from July to June, and the two half years at the ends make one."""
    year, slot = np.repeat(np.arange(YEARS), SLOTS), np.tile(np.arange(SLOTS), YEARS)
    return (year - (slot < SOUTH_CUT)) % YEARS if south else year


# ---------------------------------------------------------------- the cells

def depth(cfg: Config) -> np.ndarray:
    """Height of the ground on the grid (m, negative below the sea): the median of nine points of ETOPO1 in each cell."""
    with xr.open_dataset(world.depth_file(cfg)) as ds:
        z = ds["altitude"].load()
    y, x = np.floor((z["latitude"].values + 40) / 0.25).astype(int), np.floor(z["longitude"].values / 0.25).astype(int)
    full = np.full((3 * world.LAT.size, 3 * world.LON.size), np.nan)
    if not (np.array_equal(y, np.arange(y.size) // 3) and np.array_equal(x, np.arange(x.size) // 3)):
        raise ValueError("the depths are not three by three in each cell")
    full[:y.size, :x.size] = z.values                                         # the last row and column have two points instead of three
    return np.nanmedian(full.reshape(world.LAT.size, 3, world.LON.size, 3), axis=(1, 3))


def study(cfg: Config) -> dict[str, np.ndarray]:
    """Cells of the study: in one of the six oceans, 5 to 40 degrees from the equator, deeper than 200 m, within 300 km of a storm of
    1998-2025. ``column`` is their place in the downloaded files, ``cell`` their place on the grid. The analysis uses 5 to 35 degrees."""
    f = world.OUT / "study.npz"
    if f.exists():
        return dict(np.load(f))
    cell = np.flatnonzero(world.kept(cfg))
    lat, lon = world.LAT[cell // world.LON.size], world.LON[cell % world.LON.size]
    ocean, p = world.basin_of(lat, lon), passages.load(cfg)
    first, last = ((pd.Timestamp(t) - pd.Timestamp("1970-01-01")).days for t in (f"{FIRST}-01-01", f"{LAST}-12-31"))
    stormy = np.zeros(world.LAT.size * world.LON.size, bool)
    stormy[p["cell"][(p["km"] <= world.NEAR_KM) & (p["day"] >= first) & (p["day"] <= last)]] = True
    sea = np.ones(cell.size, bool)
    for y in (1991, FIRST, LAST):
        sea &= (np.load(fetch.sst_path(cfg, y))["sst"] != fetch.MISSING).all(axis=0)
    use = np.flatnonzero((ocean >= 0) & (depth(cfg).ravel()[cell] < -DEEP_M) & stormy[cell] & sea)
    area = (np.radians(0.25) * world.EARTH_KM) ** 2 * np.cos(np.radians(lat))
    out = {"column": use, "cell": cell[use], "lat": lat[use], "lon": lon[use], "ocean": ocean[use], "area": area[use]}
    np.savez(f, **out)
    return out


# ---------------------------------------------------------------- pieces of an ocean

def folder(ocean: str) -> Path:
    return world.OUT / ocean.lower().replace(" ", "_")


def colour_file(cfg: Config, start: pd.Timestamp) -> Path | None:
    """Six labels of 1997 to 1999 name the first day with data, not the first day of the period."""
    last = min(start + pd.Timedelta(days=7), pd.Timestamp(start.year, 12, 31))
    return next((p for t in pd.date_range(start, last) if (p := fetch.colour_path(cfg, t)).exists()), None)


def nearest(p: dict, cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per period and cell the nearest approach of any storm (km, infinite for none within 500 km) and its wind then (kt)."""
    T = YEARS * SLOTS
    where = np.full(world.LAT.size * world.LON.size, -1)
    where[cells] = np.arange(cells.size)
    t = period_of(pd.Timestamp("1970-01-01") + pd.to_timedelta(p["day"], unit="D"))
    use = np.flatnonzero((t >= 0) & (where[p["cell"]] >= 0))
    use = use[np.argsort(-p["km"][use], kind="stable")]                       # the nearest comes last and stays
    at = (t[use], where[p["cell"][use]])
    near, wind = np.full((T, cells.size), np.inf, np.float32), np.zeros((T, cells.size), np.uint8)
    near[at] = p["km"][use]
    wind[at] = np.minimum(np.round(p["wind"][use]), 255).astype(np.uint8)
    return near, wind


# ---------------------------------------------------------------- values against the normal of the cell

def log10_of(whole: np.ndarray, kind: str) -> np.ndarray:
    return np.where(whole == fetch.MISSING, np.nan, whole / np.float32(fetch.SCALE) - np.float32(fetch.SHIFT[kind])).astype(np.float32)


def normal_of(x: np.ndarray) -> np.ndarray:
    """The cell's own normal per slot of the year: mean of the same slot and its two neighbours over all years, from at least 15 values."""
    y = x.reshape(-1, SLOTS, x.shape[1])
    total, n = np.nansum(y, axis=0, dtype=np.float64), np.isfinite(y).sum(axis=0)
    total, n = (a + np.roll(a, 1, axis=0) + np.roll(a, -1, axis=0) for a in (total, n))
    return np.where(n >= MIN_NORMAL, total / np.maximum(n, 1), np.nan).astype(np.float32)


def anomaly(x: np.ndarray, normal: np.ndarray) -> np.ndarray:
    return (x.reshape(-1, SLOTS, x.shape[1]) - normal[None]).reshape(x.shape)


def without_trend(a: np.ndarray) -> np.ndarray:
    """Each cell's own straight line over the years taken out."""
    t = np.arange(a.shape[0], dtype=np.float64)[:, None]
    ok = np.isfinite(a)
    n = np.maximum(ok.sum(axis=0), 1)
    tm, am = (t * ok).sum(axis=0) / n, np.nansum(a, axis=0) / n
    dt = np.where(ok, t - tm, 0.0)
    slope = (dt * np.where(ok, a - am, 0.0)).sum(axis=0) / np.maximum((dt**2).sum(axis=0), 1e-9)
    return (a - am - slope * (t - tm)).astype(np.float32)


# ---------------------------------------------------------------- one folder per ocean, written once

def build(cfg: Config) -> dict:
    """Cut everything into oceans: periods x cells, each variable in its own file, the cells up to 35 degrees first."""
    s, p, starts = study(cfg), passages.load(cfg), calendar()
    files = [colour_file(cfg, t) for t in starts]
    lost = [f"{t:%Y-%m-%d}" for t, f in zip(starts, files) if f is None]
    if lost:
        raise FileNotFoundError(f"ocean colour missing for {len(lost)} periods, the first is {lost[0]}")
    n = s["cell"].size
    colour = {k: np.empty((len(starts), n), np.int16) for k in fetch.COLOUR}
    for i, f in enumerate(files):
        with np.load(f) as z:
            for k in colour:
                colour[k][i] = z[k][s["column"]]
    shares = ("hot", "strong", "cold", "hot_flat")
    heat, days, info = {k: np.load(world.OUT / f"{k}.npy", mmap_mode="r") for k in (*shares, "warm")}, lengths()[:, None], {}
    for i, name in enumerate(world.BASINS):
        idx, out = np.flatnonzero(s["ocean"] == i), folder(name)
        idx = idx[np.argsort(np.abs(s["lat"][idx]) > MAX_LAT, kind="stable")]
        out.mkdir(parents=True, exist_ok=True)
        for k, c in colour.items():
            x = log10_of(c[:, idx], k)
            normal = normal_of(x)
            np.save(out / f"{k}_normal.npy", normal)
            np.save(out / f"{k}.npy", anomaly(x, normal))
        for k in shares:
            np.save(out / f"{k}.npy", (heat[k][:, idx] / days).astype(np.float32))
        np.save(out / "warm.npy", heat["warm"][:, idx] / np.float32(100))
        near, wind = nearest(p, s["cell"][idx])
        np.save(out / "near.npy", near)
        np.save(out / "wind.npy", wind)
        inner = int((np.abs(s["lat"][idx]) <= MAX_LAT).sum())
        np.savez(out / "cells.npz", index=idx, inner=inner, **{k: s[k][idx] for k in ("cell", "lat", "lon", "area")})
        info[name] = {"cells": inner, "area_million_km2": float(s["area"][idx[:inner]].sum() / 1e6), "cells_to_40": int(idx.size)}
    (world.OUT / "stage.json").write_text(json.dumps(info, indent=1))
    return info


def put(path: Path, v: np.ndarray) -> None:
    """The file is written whole or not at all, because other steps may be reading the folder."""
    part = path.with_suffix(".part")
    with open(part, "wb") as f:
        np.save(f, v)
    part.rename(path)


def one_sensor(cfg: Config) -> dict:
    """For the check with one satellite sensor (plan, addendum B): MODIS-Aqua (``aqua``) and OC-CCI (``same``) only where and when both have a
    value, each against its own normal of these years. Returns the part of OC-CCI's values of these years that is left, per ocean."""
    s, starts, (first, last) = study(cfg), calendar(), fetch.AQUA_YEARS
    years, info = (starts.year >= first) & (starts.year <= last), {}
    whole = np.full((len(starts), s["cell"].size), fetch.MISSING, np.int16)
    for i in np.flatnonzero(years):
        with np.load(fetch.aqua_path(cfg, starts[i])) as z:
            whole[i] = z["chl"][s["column"]]
    for name in world.BASINS:
        out = folder(name)
        alone = log10_of(whole[:, np.load(out / "cells.npz")["index"]], "chl")
        merged = anomaly(np.load(out / "chl.npy"), -np.load(out / "chl_normal.npy"))                    # the values themselves again
        both = np.isfinite(alone) & np.isfinite(merged)
        info[name] = float(both[years].sum() / max(np.isfinite(merged[years]).sum(), 1))
        for k, x in (("aqua", alone), ("same", merged)):
            x = np.where(both, x, np.nan)
            normal = normal_of(x)
            put(out / f"{k}_normal.npy", normal)
            put(out / f"{k}.npy", anomaly(x, normal))
    return info


def load(ocean: str) -> dict[str, np.ndarray]:
    """The arrays of one ocean, read from disk only where they are used. ``inner``: how many cells lie within 35 degrees; they come first."""
    out = {f.stem: np.load(f, mmap_mode="r") for f in folder(ocean).glob("*.npy")}
    return out | dict(np.load(folder(ocean) / "cells.npz")) | {"block": blocks(ocean.startswith("South"))}


if __name__ == "__main__":
    for k, v in (one_sensor if sys.argv[1:] == ["aqua"] else build)(load_config(None)).items():
        print(k, v)
