"""Does the size of a heatwave or a cyclone matter for hospitable water?

Rules: ``docs/accuracy_preregistration.md``, Part N, written before the index was split by any of these measures. Heatwave cell-periods are
split by strength and by age, storms are ranked by wind, speed of travel and sea level. The four tests of the story do not change.

    picopast event-size [--report-only]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config, load_config
from picopast.final_test import holm

OUT = Path("data/interim/accuracy/event_size")
HEAT = ("strength", "age")
STORM = {"wind": "max", "speed_kmh": "mean", "ssha_cm": "mean"}
EXPECTED = {"strength": -1, "age": -1, "wind": 1, "speed_kmh": -1, "ssha_cm": -1}


# ---------------------------------------------------------------- how big a heatwave is

def running_days(hot: np.ndarray) -> np.ndarray:
    """Days the heatwave has lasted so far, 0 outside one (time first)."""
    out = np.zeros(hot.shape, np.int32)
    out[0] = hot[0] > 0
    for i in range(1, hot.shape[0]):
        out[i] = (out[i - 1] + 1) * (hot[i] > 0)
    return out


def strength_of(ssta: np.ndarray, excess: np.ndarray) -> np.ndarray:
    """Mean over the days of (temperature - normal) / (90th percentile - normal); ``excess`` is temperature minus the 90th percentile."""
    gap = ssta - excess
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(gap > 0, ssta / gap, np.nan).mean(axis=0)


def thirds(x: np.ndarray, hot: np.ndarray) -> tuple[np.ndarray, list[float]]:
    """0, 1, 2 for the lower, middle and upper third of the heatwave cell-periods, -1 elsewhere; cut points from ``x`` alone."""
    ok = hot & np.isfinite(x)
    cuts = np.percentile(x[ok], [100 / 3, 200 / 3])
    return np.where(ok, np.searchsorted(cuts, np.nan_to_num(x), side="left"), -1), [float(c) for c in cuts]


def heat_sums(A: np.ndarray, group: np.ndarray, free: np.ndarray, area: np.ndarray, year: np.ndarray, stratum: np.ndarray,
              n_years: int, n_strata: int = 8, n_groups: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """(sums, areas) by year, group and stratum. ``A``, ``group`` and ``stratum`` are period x cell; group -1 is left out."""
    s, w = np.zeros((n_years, n_groups * n_strata)), np.zeros((n_years, n_groups * n_strata))
    for t in range(A.shape[0]):
        m = np.isfinite(A[t]) & free[t] & (group[t] >= 0)
        g = group[t][m] * n_strata + stratum[t][m]
        s[year[t]] += np.bincount(g, (area * A[t])[m], n_groups * n_strata)
        w[year[t]] += np.bincount(g, area[m], n_groups * n_strata)
    return s.reshape(n_years, n_groups, n_strata), w.reshape(n_years, n_groups, n_strata)


def between(s: np.ndarray, w: np.ndarray, W: np.ndarray, a: int, b: int) -> np.ndarray:
    """Group a minus group b within each stratum, averaged with weights a b / (a + b), per draw."""
    sa, sb, wa, wb = W @ s[:, a], W @ s[:, b], W @ w[:, a], W @ w[:, b]
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(wa + wb > 0, wa * wb / (wa + wb), 0.0)
    return C.weighted(C.mean_of(sa, wa) - C.mean_of(sb, wb), k)


# ---------------------------------------------------------------- storms

def per_storm(pts: pd.DataFrame, sid: np.ndarray, usable: np.ndarray, n: int) -> dict:
    """One value per storm of each measure, over the discs the storm's zone change rests on."""
    out = {}
    for name, how in STORM.items():
        g = pd.Series(pts[name].to_numpy(float)[usable]).groupby(sid[usable]).agg(how)
        out[name] = g.reindex(range(n)).to_numpy(float)
    return out


# ---------------------------------------------------------------- the run

def heat_measures(cfg: Config, d: dict) -> dict:
    """Strength and age of the heatwave for every period and study cell, from temperatures alone."""
    import xarray as xr

    from picopast.heatwave_end import cube_dir

    cells = d["cells"]
    grid = np.load(cube_dir(cfg) / "grid.npz")
    days = pd.DatetimeIndex(grid["time"].astype("datetime64[ns]"))
    hot = np.asarray(np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")[:, cells])
    if not np.array_equal(hot[days.get_indexer(d["hot_days"])], d["hot"][:, cells]):
        raise ValueError("the long record of heatwave days is not the one of the story")
    age_day = running_days(hot)
    T = len(d["starts"])
    out = {k: np.full((T, int(cells.sum())), np.nan, np.float32) for k in HEAT}
    with xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc") as src:
        when = pd.DatetimeIndex(src["time"].values)
        for t, (a, b) in enumerate(zip(d["starts"], d["ends"])):
            i, j = when.searchsorted(a), when.searchsorted(b + pd.Timedelta(days=1))
            out["strength"][t] = strength_of(src["ssta"][i:j].values[:, cells], src["excess"][i:j].values[:, cells])
            i, j = days.searchsorted(a), days.searchsorted(b + pd.Timedelta(days=1))
            last = hot[i:j].shape[0] - 1 - np.argmax(hot[i:j][::-1] > 0, axis=0)          # the last heatwave day of the period
            out["age"][t] = np.take_along_axis(age_day[i:j], last[None], axis=0)[0]
    return out


def break_even(q4: dict) -> dict:
    """How many times more water-days cyclones would need, from the share given back."""
    r = q4.get("ratio", q4)
    return {"estimate": 1 / r["estimate"], "lo": 1 / r["hi"], "hi": 1 / r["lo"]}


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    cfg = cfg or load_config()
    d = C.inputs(cfg)
    sc = C.scene_for(d)
    W = C.year_weights(len(sc["years"]), n_boot)
    z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
    A, area = z["A"][:, d["cells"]], sc["area"][d["cells"]]
    four = pd.Series(H.four_seasons(d["starts"].month)).map({s: i for i, s in enumerate(C.FOUR)}).to_numpy(int)
    stratum = sc["cell_sea"][None, :] * 4 + four[:, None]
    hot, normal = sc["hw_cells"] >= storms.HOT, sc["hw_cells"] < storms.NORMAL
    res = {"heat": {}, "storm": {}}
    for name, x in heat_measures(cfg, d).items():
        g, cuts = thirds(x, hot)
        g = np.where(normal, 3, g)
        s, w = heat_sums(A, g, sc["cell_free"], area, sc["year_of_period"], stratum, len(sc["years"]))
        res["heat"][name] = {"cuts": cuts, "test": C.summary(between(s, w, W, 2, 0)),
                             "against_normal": [C.summary(between(s, w, W, i, 3)) for i in range(3)],
                             "cell_periods": [int((np.isfinite(A) & sc["cell_free"] & (g == i)).sum()) for i in range(3)],
                             "median": [float(np.nanmedian(x[g == i])) for i in range(3)]}
    v = C.disc_values(z["A"], sc)
    usable = np.isfinite(v["storm"]["change"]) & (v["storm"]["group"] >= 0)
    change = C.storm_changes(v, sc)
    traits = per_storm(sc["pts"], sc["storm"]["sid"], usable, len(sc["storm"]["sids"]))
    for name, x in traits.items():
        ok = np.isfinite(x) & np.isfinite(change)
        res["storm"][name] = {"test": C.spearman(x, change, n_boot), "quartiles": [float(q) for q in np.percentile(x[ok], [25, 50, 75])]}
    res["per_storm"] = [{"sid": str(s), "change": float(c), **{k: float(t[i]) for k, t in traits.items()}}
                        for i, (s, c) in enumerate(zip(sc["storm"]["sids"], change)) if np.isfinite(c)]
    tests = {k: r["test"] for part in ("heat", "storm") for k, r in res[part].items()}
    p = holm({k: (t["p"] if np.isfinite(t["p"]) else 1.0) for k, t in tests.items()})
    for k, t in tests.items():
        t["holm_p"] = p[k]
        t["clear"] = bool(p[k] < 0.05 and (t["lo"] > 0 or t["hi"] < 0))
        t["as_expected"] = bool(np.sign(t["estimate"]) == EXPECTED[k])
    story = json.loads((H.OUT / "comparison.json").read_text())["main"]["Q4"]
    flat = json.loads((OUT.parent / "moving_normal" / "moving_normal.json").read_text())["tests"]["flat"]["Q4"]
    res["break_even"] = {"story": break_even(story), "flat": break_even(flat)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "event_size.json").write_text(json.dumps(res, indent=1, default=float))
    return res
