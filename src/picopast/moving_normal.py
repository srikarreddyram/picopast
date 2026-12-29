"""The story's tests with heatwaves counted against a normal that moves with the climate.

The story counts heatwaves against 1991-2020. In a warming sea such a fixed normal turns part of the warming into heatwave days. Here the
flags are made twice more, against the 30 years before each year and with each cell's own trend taken out, and the four tests run again.
Rules: ``docs/accuracy_preregistration.md``, Part M, written before these flags were made. With the fixed normal the same code must give the
story's own flags and numbers back (the control).

    picopast moving-normal [--report-only]
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import habitat_history, mhw, storms
from picopast.config import Config, load_config

OUT = Path("data/interim/accuracy/moving_normal")
KINDS = ("fixed", "moving", "flat")
FIXED = (1991, 2020)
TREND = (1982, 2025)                                    # whole years only
WINDOW = 30                                             # years in the moving normal
FIRST = 2012                                            # the first year with 30 years of temperatures before it
ROWS = 10


# ---------------------------------------------------------------- normals and flags

def normal(x: np.ndarray, doy: np.ndarray, percentile: float = 90.0) -> tuple[np.ndarray, np.ndarray]:
    """Mean and percentile per day of the year, as ``mhw.climatology`` makes them, for cells without a gap (days x cells)."""
    mean, high = np.full((366, x.shape[1]), np.nan), np.full((366, x.shape[1]), np.nan)
    for d in range(1, 367):
        if d == 60:
            continue                                    # 29 February, filled below
        sample = x[np.isin(doy, (d + np.arange(-5, 6) - 1) % 366 + 1)]
        mean[d - 1], high[d - 1] = sample.mean(axis=0), np.percentile(sample, percentile, axis=0)
    for a in (mean, high):
        a[59] = 0.5 * (a[58] + a[60])
    return mhw._circular_running_mean(mean, 31), mhw._circular_running_mean(high, 31)


def slope_of(x: np.ndarray, years: np.ndarray, t: np.ndarray) -> np.ndarray:
    """The straight-line trend per unit of ``t`` of the departures ``x``, fitted to the years of ``TREND``."""
    inside = (years >= TREND[0]) & (years <= TREND[1])
    c = t[inside] - t[inside].mean()
    return (c @ x[inside]) / (c @ c)


def flags(x: np.ndarray, days: pd.DatetimeIndex) -> dict:
    """Heatwave days three times over, for days x cells without gaps: fixed normal, moving normal (NaN years before ``FIRST`` take that of
    ``FIRST``), and fixed normal after the trend is taken out. With the slope in degrees per decade."""
    doy, years = mhw.day_of_year_366(days), days.year.to_numpy()
    base = (years >= FIXED[0]) & (years <= FIXED[1])
    mean, high = normal(x[base], doy[base])
    out = {"fixed": mhw.event_days(x > high[doy - 1])}
    late = years >= FIRST - 1
    over = np.zeros(x.shape, bool)
    for y in range(FIRST, years.max() + 1):
        before = (years >= y - WINDOW) & (years < y)
        mine = (years == y) | (late & (years < FIRST) if y == FIRST else False)
        over[mine] = x[mine] > normal(x[before], doy[before])[1][doy[mine] - 1]
    out["moving"] = mhw.event_days(over)
    t = (days - days[0]).days.to_numpy() / 3652.5       # decades
    slope = slope_of(x - mean[doy - 1], years, t)
    level = x - (t[:, None] * slope).astype(np.float32)
    out["flat"] = mhw.event_days(level > normal(level[base], doy[base])[1][doy - 1])
    return out | {"slope": slope}


def _piece(job) -> tuple[int, dict]:
    """Ten rows of the box, from the raw files."""
    import xarray as xr

    paths, first = job
    with xr.open_mfdataset(paths, combine="by_coords") as src:
        sst = src["sst"].isel(lat=slice(first, first + ROWS))
        days, x = pd.DatetimeIndex(sst["time"].values).normalize(), sst.values.astype(np.float32)
    x = x.reshape(len(days), -1)
    ever = np.isfinite(x).any(axis=0)
    sea = np.isfinite(x).all(axis=0)
    if (ever != sea).any():
        raise ValueError("a sea cell has a day without temperature")
    got = flags(x[:, sea], days)
    out = {}
    for k in KINDS:
        full = np.zeros(x.shape, np.uint8)
        full[:, sea] = got[k]
        out[k] = np.packbits(full, axis=0)
    out["slope"] = np.full(x.shape[1], np.nan)
    out["slope"][sea] = got["slope"]
    return first, out


def build(cfg: Config, workers: int = 5) -> dict:
    """The three sets of flags for every day from 1982 on, kept packed on disk."""
    from picopast.heatwave_end import cube_dir

    g = np.load(cube_dir(cfg) / "grid.npz")
    days, shape = pd.DatetimeIndex(g["time"].astype("datetime64[ns]")), (len(g["time"]), len(g["lat"]), len(g["lon"]))
    path = OUT / "flags.npz"
    if not path.exists():
        paths = sorted(str(p) for p in (cfg.path("raw") / "oisst").glob("oisst_v2.1_box_*.nc"))
        jobs = [(paths, i) for i in range(0, shape[1], ROWS)]
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            got = dict(pool.map(_piece, jobs))
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, **{k: np.concatenate([got[i][k] for _, i in jobs], axis=-1) for k in (*KINDS, "slope")})
    z = np.load(path)
    hot = {k: np.unpackbits(z[k], axis=0, count=shape[0]).reshape(shape) for k in KINDS}
    return {"days": days, "lat": g["lat"], "lon": g["lon"], "ocean": g["ocean"], "slope": z["slope"].reshape(shape[1:]), **hot}


# ---------------------------------------------------------------- the tests with other flags

def with_flags(d: dict, hot: np.ndarray, days: pd.DatetimeIndex) -> dict:
    """The story's inputs with other heatwave flags on the same days: daily flags, the share of hot days per period, and the share of every
    storm's circle in a heatwave before it came."""
    want = pd.DatetimeIndex(d["hot_days"])
    at = days.get_indexer(want)
    if (at < 0).any():
        raise ValueError("the flags do not cover the days of the story")
    hot = np.ascontiguousarray(hot[at])
    total = np.concatenate([np.zeros((1,) + hot.shape[1:], np.int32), np.cumsum(hot, axis=0, dtype=np.int32)])
    a, b = want.searchsorted(d["starts"]), want.searchsorted(d["ends"] + pd.Timedelta(days=1))
    hw = np.where(np.isfinite(d["hw"]), (total[b] - total[a]) / np.maximum(b - a, 1)[:, None, None], np.nan).astype(np.float32)
    day, e = {t: k for k, t in enumerate(want)}, []
    for q in d["pts"].itertuples():
        iy, ix = storms.disc(d["lat"], d["lon"], q.lat, q.lon, storms.R_KM, d["is_ocean"])
        k = day.get(q.d0 - pd.Timedelta(days=storms.LAG))
        e.append(np.nan if k is None or not iy.size else float(hot[k][iy, ix].mean()))
    return {**d, "hot": hot, "hw": hw, "pts": d["pts"].assign(E=e)}


def verdict(t: dict) -> str:
    """The reading of Part M2 for one version."""
    q1, q4 = t["Q1"], t["Q4"]
    if not q4["readable"] or q1["hi"] >= 0 or q4["lo"] <= 1 <= q4["hi"]:
        return "open"
    return "holds" if q4["hi"] < 1 else "falls"


def same_as_story(t: dict, story: dict, tol: float = 1e-9) -> bool:
    """The control: every estimate and interval of the four tests as published."""
    return all(abs(t[q][k] - story[q][k]) <= tol for q in ("Q1", "Q2", "Q3", "Q4") for k in ("estimate", "lo", "hi"))


def _tests(job) -> tuple[str, dict]:
    """One version, in a process of its own."""
    from picopast.early_years import four_tests

    cfg, kind = job
    b = build(cfg)
    t, _ = four_tests(with_flags(C.inputs(cfg), b[kind], b["days"]))
    keep = ("Q1", "Q2", "Q3", "Q4", "counts", "same_year_Q1", "by_sea")
    return kind, {k: t[k] for k in keep}


def reach(b: dict, cells: np.ndarray, yearly: list[dict]) -> dict:
    """The share of the given waters in a heatwave, by blocks of 15 years, for each version; the moving normal has the last block only."""
    w = np.where(cells, H.cell_area_km2(b["lat"], b["lon"]), 0.0)
    n = pd.Series(1, index=b["days"]).groupby(b["days"].year).sum()
    cy = pd.Series({r["year"]: r["cyclone"] for r in yearly})
    out = {}
    for k in KINDS:
        hw = habitat_history.heatwave_reach(b[k], b["days"], w)
        which = habitat_history.BLOCKS if k != "moving" else habitat_history.BLOCKS[-1:]
        out[k] = {"blocks": habitat_history.blocks(hw, cy, n, which), "yearly": [{"year": int(y), "heatwave": float(v)} for y, v in hw.items()
                                                                                 if k != "moving" or y >= FIRST]}
    return out


def run(cfg: Config | None = None, workers: int = 5) -> dict:
    from picopast.heatwave_end import cube_dir

    cfg = cfg or load_config()
    b = build(cfg, workers)
    ours = np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")
    differ = int((np.asarray(ours) != b["fixed"]).sum())
    with ProcessPoolExecutor(3, mp_context=get_context("spawn")) as pool:
        tests = dict(pool.map(_tests, [(cfg, k) for k in KINDS]))
    story = json.loads((H.OUT / "comparison.json").read_text())["main"]
    history = json.loads((H.OUT / "reach_history.json").read_text())
    sea = b["ocean"] & (np.broadcast_to(b["lat"][:, None], b["ocean"].shape) >= H.LAT_MIN)
    waters = C.inputs(cfg)["cells"]
    area = H.cell_area_km2(b["lat"], b["lon"])
    late = b["days"].year >= FIRST
    res = {"control": {"flags_that_differ": differ, "flags": int(b["fixed"].size), "tests_same": same_as_story(tests["fixed"], story)},
           "warming": {"per_decade": float(np.average(b["slope"][sea], weights=area[sea])),
                       "lowest": float(np.nanpercentile(b["slope"][sea], 5)), "highest": float(np.nanpercentile(b["slope"][sea], 95))},
           "still_hot": {k: float(b[k][late][b["fixed"][late] > 0].mean()) for k in ("moving", "flat")},
           "tests": tests, "verdict": {k: verdict(t) for k, t in tests.items()},
           "reach": {"sea": reach(b, sea, history["sea"]["yearly"]), "study_waters": reach(b, waters, history["study_waters"]["yearly"])}}
    (OUT / "moving_normal.json").write_text(json.dumps(res, indent=1, default=float))
    return res
