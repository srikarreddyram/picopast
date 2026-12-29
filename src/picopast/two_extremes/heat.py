"""Heatwaves of every ocean: hot days in each 8-day period at the study cells.

    python -m picopast.two_extremes.heat [workers]        # after the sea temperature is on disk; a few minutes
    python -m picopast.two_extremes.heat noaa             # NOAA's own maps, after stage.py
    python -m picopast.two_extremes.heat days [workers]   # every single day in a heatwave since 1982, for ``timeline``

The definition is the one of ``picopast.mhw`` (Hobday et al. 2016): at least five days above the 90th percentile of 1991-2020 for the
day of the year. It is worked out twice: as it is, and after each cell's own warming trend is taken out. Beside them stand the days of
a heatwave that are strong (at least twice as far above normal as the threshold, category 2 and above) and the days in a marine cold
spell (the same rule below the 10th percentile).
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandas as pd

from picopast import mhw
from picopast.config import Config, load_config
from picopast.two_extremes import fetch, stage, world

BASE = ("1991-01-01", "2020-12-31")
TREND = ("1991-01-01", "2025-12-31")
BLOCK = 2500                                        # cells per piece of work: about 0.8 GB each
SST = world.OUT / "sst.npy"
KIND = {"hot": np.uint8, "strong": np.uint8, "cold": np.uint8, "hot_flat": np.uint8, "warm": np.int16, "hot_year": np.uint16, "cold_year": np.uint16}
OUT = {k: world.OUT / f"{k}.npy" for k in KIND}
DAYS = world.OUT / "hot_days.npy"
STRONG = 2.0                                        # category 2: twice the distance from the normal to the threshold
NO_VALUE = -32768


def normals(sst: np.ndarray, time: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Seasonal mean, 90th and 10th percentile, (366, cells), as ``mhw.climatology`` gives them, but quick: whole numbers without gaps."""
    base = np.asarray((time >= BASE[0]) & (time <= BASE[1]))
    x, doy = sst[base], mhw.day_of_year_366(time[base])
    seas, high, low = (np.full((366, x.shape[1]), np.nan) for _ in range(3))
    where = [np.flatnonzero(doy == d) for d in range(1, 367)]
    for d in range(366):
        if d == 59:                                 # 29 February comes from its neighbours
            continue
        rows = np.concatenate([where[(d + o) % 366] for o in range(-5, 6)])
        s = np.ascontiguousarray(x[rows].T)
        seas[d] = s.mean(axis=1)
        at = {q: q * (s.shape[1] - 1) for q in (0.9, 0.1)}
        s.partition([int(v) + o for v in at.values() for o in (0, 1)], axis=1)
        for a, q in ((high, 0.9), (low, 0.1)):
            k = int(at[q])
            a[d] = s[:, k] + (at[q] - k) * (s[:, k + 1] - s[:, k])
    for a in (seas, high, low):
        a[59] = 0.5 * (a[58] + a[60])
    return tuple(mhw._circular_running_mean(a, 31) for a in (seas, high, low))


def per_period(day_flags: np.ndarray, period: np.ndarray, n: int) -> np.ndarray:
    """Sums of daily values over the 8-day periods; days with period -1 are left out."""
    use = np.flatnonzero(period >= 0)
    first = use[np.r_[True, np.diff(period[use]) != 0]]
    total = np.add.reduceat(day_flags[: use[-1] + 1], first, axis=0)
    out = np.zeros((n,) + total.shape[1:], total.dtype)
    out[period[first]] = total
    return out


def block(job) -> tuple[int, dict]:
    """One piece of cells: hot, strong and cold days per period, hot days without the trend, mean warmth per period, hot and cold days per year."""
    start, stop, days = job
    time = pd.DatetimeIndex(days)
    x = np.load(SST, mmap_mode="r")[:, start:stop].astype(np.float32)
    if (x == NO_VALUE).any():
        raise ValueError("a study cell has a day without sea temperature")
    doy, period = mhw.day_of_year_366(time), stage.period_of(time)
    n, years = len(stage.calendar()), time.year.to_numpy()
    seas, high, low = normals(x, time)
    warm = x - seas[doy - 1]
    hot, cold = mhw.event_days(x > high[doy - 1]), mhw.event_days(x < low[doy - 1])
    strong = hot & (warm >= STRONG * (high - seas)[doy - 1])
    out = {k: per_period(v.astype(np.uint8), period, n) for k, v in (("hot", hot), ("strong", strong), ("cold", cold))}
    for k, v in (("hot_year", hot), ("cold_year", cold)):
        out[k] = np.stack([v[years == y].sum(axis=0) for y in np.unique(years)]).astype(np.uint16)
    size = np.bincount(period[period >= 0], minlength=n)
    out["warm"] = np.round(per_period(warm, period, n) / size[:, None]).astype(np.int16)
    # the same without each cell's own linear trend
    inside = np.asarray((time >= TREND[0]) & (time <= TREND[1]))
    t = (time - time[0]).days.to_numpy() / 365.25
    t = t - t[inside].mean()
    slope = (t[inside] @ warm[inside]) / (t[inside] @ t[inside])
    x = x - (t[:, None] * slope).astype(np.float32)
    high = normals(x, time)[1]
    out["hot_flat"] = per_period(mhw.event_days(x > high[doy - 1]).astype(np.uint8), period, n)
    out["slope"] = slope / 100 * 10                  # degrees per decade
    return start, out


def gather(cfg: Config, first_year: int) -> pd.DatetimeIndex:
    """Every year of sea temperature at the study cells in one file on disk: days x cells, hundredths of a degree."""
    s = stage.study(cfg)
    years = range(first_year, stage.LAST + 1)
    days = [np.load(fetch.sst_path(cfg, y))["days"] for y in years]
    n = sum(map(len, days))
    done = world.OUT / "sst.json"
    want = {"first": first_year, "days": n, "cells": int(s["cell"].size)}
    if not (SST.exists() and done.exists() and json.loads(done.read_text()) == want):
        done.unlink(missing_ok=True)
        m, at = np.lib.format.open_memmap(SST, "w+", np.int16, (n, s["cell"].size)), 0
        for y, d in zip(years, days):
            m[at:at + len(d)] = np.load(fetch.sst_path(cfg, y))["sst"][:, s["column"]]
            at += len(d)
        m.flush()
        done.write_text(json.dumps(want))
    return pd.DatetimeIndex(np.concatenate(days).astype("datetime64[ns]"))


def single_days(job) -> tuple[int, np.ndarray]:
    """Every day of one piece of cells, 1 in a heatwave and 0 outside, eight days to a byte."""
    start, stop, days = job
    time = pd.DatetimeIndex(days)
    x = np.load(SST, mmap_mode="r")[:, start:stop].astype(np.float32)
    return start, np.packbits(mhw.event_days(x > normals(x, time)[1][mhw.day_of_year_366(time) - 1]), axis=0)


def write_days(cfg: Config, workers: int = 5) -> dict:
    """The days behind ``hot``, which keeps only their number in each period. In the order of the study cells."""
    n, days = stage.study(cfg)["cell"].size, gather(cfg, json.loads((world.OUT / "heat.json").read_text())["first_year"])
    part = DAYS.with_suffix(".part")
    m = np.lib.format.open_memmap(part, "w+", np.uint8, ((len(days) + 7) // 8, n))
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        for a, got in pool.map(single_days, [(a, min(a + BLOCK, n), days.values) for a in range(0, n, BLOCK)]):
            m[:, a:a + got.shape[1]] = got
    m.flush()
    part.rename(DAYS)
    return {"cells": int(n), "days": len(days)}


def run(cfg: Config, workers: int = 5) -> dict:
    first = next(y for y in range(1982, 1992) if all(fetch.sst_path(cfg, k).exists() for k in range(y, stage.LAST + 1)))
    days = gather(cfg, first)
    if not (np.diff(days.values).astype("timedelta64[D]").astype(int) == 1).all():
        raise ValueError("the sea temperature has missing or double days")
    n, T = stage.study(cfg)["cell"].size, len(stage.calendar())
    res = {k: np.lib.format.open_memmap(f, "w+", KIND[k], (stage.LAST - first + 1 if k.endswith("year") else T, n)) for k, f in OUT.items()}
    slope = np.zeros(n, np.float32)
    jobs = [(a, min(a + BLOCK, n), days.values) for a in range(0, n, BLOCK)]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        for a, got in pool.map(block, jobs):
            b = a + got["hot"].shape[1]
            slope[a:b] = got.pop("slope")
            for k, v in got.items():
                res[k][:, a:b] = v
    for m in res.values():
        m.flush()
    np.save(world.OUT / "warming.npy", slope)
    info = {"first_year": first, "cells": int(n), "days": len(days), "last_day": f"{days[-1]:%Y-%m-%d}"}
    (world.OUT / "heat.json").write_text(json.dumps(info, indent=1))
    return info


def bits(flags: np.ndarray, columns: np.ndarray) -> np.ndarray:
    """Chosen columns out of flags that were packed eight to a byte."""
    return ((flags[:, columns >> 3] >> (7 - (columns & 7)).astype(np.uint8)) & 1).astype(bool)


def noaa(cfg: Config) -> dict:
    """Hot days per period on NOAA's maps, written beside ours in each ocean's folder. Their files leave out the rule of five days in a
    row (``docs/reports/other_products.md``), so it is applied here. Days without a map count for neither side."""
    s = stage.study(cfg)
    z = [np.load(fetch.noaa_path(cfg, y)) for y in range(stage.FIRST, stage.LAST + 1)]
    flags, have = np.concatenate([x["flags"] for x in z]), np.concatenate([x["have"] for x in z])
    time = pd.date_range(f"{stage.FIRST}-01-01", f"{stage.LAST}-12-31")
    period, T = stage.period_of(time), len(stage.calendar())
    size = np.bincount(period[have], minlength=T).astype(np.float32)
    share = np.empty((T, s["cell"].size), np.float32)
    for a in range(0, s["cell"].size, BLOCK):
        hot = mhw.event_days(bits(flags, s["column"][a:a + BLOCK])) & have[:, None]
        with np.errstate(invalid="ignore", divide="ignore"):
            share[:, a:a + BLOCK] = per_period(hot.astype(np.uint8), period, T) / size[:, None]
    for name in world.BASINS:
        d = np.load(stage.folder(name) / "cells.npz")
        stage.put(stage.folder(name) / "hot_noaa.npy", share[:, d["index"]])
    return {"days_without_map": int((~have).sum()), "share_of_days_hot": float(np.nanmean(share))}


if __name__ == "__main__":
    c = load_config(None)
    if sys.argv[1:2] == ["days"]:
        print(write_days(c, *map(int, sys.argv[2:3])))
    else:
        print(noaa(c) if sys.argv[1:] == ["noaa"] else run(c, int(sys.argv[1]) if len(sys.argv) > 1 else 5))
