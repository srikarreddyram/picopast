"""Which cells will be hospitable to picoeukaryotes next? A gated forecast one and two 8-day periods ahead.

Rules: ``docs/habitat_preregistration.md``, Part B (committed 2026-12-27 before any score here was computed).
Train on target periods of 2012-2019, test once on target periods from 2020 on. Every predictor is known at the end of
period k. For a training row every climatology leaves out that row's own year.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import stress
from picopast.config import Config

LEADS = (1, 2)
TEST_FROM = pd.Timestamp("2020-01-01")
MEMORY = 4               # periods looked back for the last valid value
CAP_DAYS = 64.0
MAX_ROWS = 2_000_000
N_BOOT, BLOCK, SEED = 2000, 8, 0
GROUPS = {
    "history": ["anom_k", "anom_k1", "anom_3x3", "anom_7x7", "last_anom", "last_age"],
    "normal state": ["F_target", "clim_minus_threshold"],
    "place and season": ["lat", "lon", "sea", "season_sin", "season_cos"],
    "ocean state": ["sst_anom", "heatwave_share", "mld", "mld_anom", "t100_anom", "sss_anom"],
    "cyclones": ["wind150_k", "wind300_k", "wind150_k1", "wind300_k1", "days_since_storm"],
}
HISTORY = ("history", "normal state", "place and season")
FULL = tuple(GROUPS)
PERFECT = ["sst_anom", "heatwave_share", "mld", "mld_anom", "t100_anom", "sss_anom", "wind150_k", "wind300_k",
           "days_since_storm"]


def columns(groups=FULL) -> list[str]:
    return [c for g in groups for c in GROUPS[g]]


# ---------------------------------------------------------------- inputs on the study cells

def cyclone_fields(fixes: pd.DataFrame, lat, lon, starts, ends) -> dict:
    """(period, cell) strongest wind within 150 and 300 km, and days from the period's end back to the last fix of
    34 kt or more within 300 km (capped)."""
    from picopast import storms

    f = fixes[(fixes["time"] >= starts[0] - pd.Timedelta(days=70)) & (fixes["time"] < ends[-1] + pd.Timedelta(days=1))]
    f = f.sort_values("time")
    k = H.period_index(f["time"], starts, ends)
    T, C = len(starts), len(lat)
    w150, w300 = np.zeros((T, C), np.float32), np.zeros((T, C), np.float32)
    last = np.full(C, -np.inf)
    since = np.full((T, C), CAP_DAYS, np.float32)
    day = (f["time"].dt.normalize() - starts[0]).dt.days.to_numpy(float)
    end_day = (ends - starts[0]).days.to_numpy(float)
    rows = list(zip(k, day, f["lat"].to_numpy(float), f["lon"].to_numpy(float), f["wind"].to_numpy(float)))
    i = 0
    for t in range(T):
        while i < len(rows) and rows[i][1] <= end_day[t]:
            kk, d, la, lo, w = rows[i]
            i += 1
            if not np.isfinite(w):
                continue
            dist = storms.haversine_km(la, lo, lat, lon)
            if kk == t:
                np.maximum(w150[t], np.where(dist <= 150.0, w, 0.0), out=w150[t])
                np.maximum(w300[t], np.where(dist <= 300.0, w, 0.0), out=w300[t])
            if w >= storms.MIN_WIND_KT:
                last = np.where(dist <= 300.0, d, last)
        since[t] = np.minimum(end_day[t] - last, CAP_DAYS)
    return {"wind150": w150, "wind300": w300, "since": since}


def sst_8d(cfg: Config, starts, ends) -> np.ndarray:
    """OISST 8-day mean on the study calendar (cached)."""
    import xarray as xr

    out = H.OUT / "sst_8D.nc"
    if out.exists():
        with xr.open_dataset(out) as ds:
            return ds["sst"].values
    with xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc") as ds:
        days, daily = pd.DatetimeIndex(ds["time"].values), ds["sst"].values.astype(np.float32)
        x = np.stack([daily[days.searchsorted(a):days.searchsorted(b, side="right")].mean(axis=0)
                      for a, b in zip(starts, ends)])
        out.parent.mkdir(parents=True, exist_ok=True)
        xr.Dataset({"sst": (("time", "lat", "lon"), x, {"units": "deg C"})},
                   coords={"time": starts, "lat": ds["lat"].values, "lon": ds["lon"].values}).to_netcdf(out)
    return x


def load(cfg: Config) -> dict:
    """Every input on (period, study cell) arrays."""
    import xarray as xr

    from picopast import habitat_ocean, storms

    starts, ends = H.calendar()
    values, lat, lon = H.load_record(cfg, "peuk_nosst", starts)
    cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), H.primary_points(cfg))
    base = H.baseline_mask(starts)
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    thr = H.thresholds(values, cells, lon, base)
    ocean = habitat_ocean.build(cfg)
    with xr.open_dataset(cfg.path("interim") / "climate" / "heatwave_cells_8D.nc") as ds:
        hw = H.on_calendar(ds["heatwave_fraction"].values, ds["time"].values, starts)
    cell_lat, cell_lon = la[cells], lo[cells]
    t = np.where(H.sea_of(cell_lon) == H.SEAS[0], thr[H.SEAS[0]], thr[H.SEAS[1]])
    x = values[:, cells]
    return {"starts": starts, "ends": ends, "base": base, "cells": cells, "lat": cell_lat, "lon": cell_lon,
            "grid_lat": lat, "grid_lon": lon, "threshold": t, "index": x,
            "state": np.where(np.isfinite(x), (x > t).astype(np.float32), np.nan).astype(np.float32),
            "sst": sst_8d(cfg, starts, ends)[:, cells], "hw": hw[:, cells],
            **{n: ocean[n].values[:, cells] for n in ("mld", "t100", "sss")},
            **cyclone_fields(storms.all_fixes(cfg, ("NI", "SI")), cell_lat, cell_lon, starts, ends)}


# ---------------------------------------------------------------- predictors

def neighbourhood(a: np.ndarray, cells: np.ndarray, size: int) -> np.ndarray:
    """(n, cell) mean of the valid study cells in the size x size box around each cell."""
    from scipy.ndimage import uniform_filter

    g, n = np.zeros((a.shape[0],) + cells.shape), np.zeros((a.shape[0],) + cells.shape)
    g[:, cells], n[:, cells] = np.nan_to_num(a), np.isfinite(a)
    kw = {"size": (1, size, size), "mode": "constant"}
    total, count = uniform_filter(g, **kw)[:, cells] * size ** 2, uniform_filter(n, **kw)[:, cells] * size ** 2
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0.5, total / count, np.nan).astype(np.float32)


def last_valid(x: np.ndarray, k: np.ndarray, memory: int = MEMORY) -> tuple[np.ndarray, np.ndarray]:
    """(value, age in periods) of the last finite value at k, k - 1, ... within `memory` periods; NaN if none."""
    val = np.full((len(k), x.shape[1]), np.nan, np.float32)
    age = np.full_like(val, np.nan)
    for j in range(memory):
        kk = k - j
        v = np.where((kk >= 0)[:, None], x[np.maximum(kk, 0)], np.nan)
        new = np.isnan(val) & np.isfinite(v)
        val[new], age[new] = v[new], j
    return val, age


def _row(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    return np.where((k >= 0)[:, None], x[np.maximum(k, 0)], np.nan).astype(np.float32)


def rows(d: dict, lead: int, targets: np.ndarray, leave_out: int | None, perfect: bool = False,
         need_truth: bool = True, clim: dict | None = None) -> dict:
    """Predictors, baselines and truth for the given target periods; `leave_out` drops one year from every
    climatology. Rows are the study cells with a valid target and a valid normal state; with `need_truth=False` the
    cloudy cells are kept too (their truth is NaN), for maps. `clim` hands in ready climatologies (``forecast_now``)."""
    slot = stress.slots(d["starts"])
    base = d["base"] & (d["starts"].year != leave_out) if leave_out else d["base"]
    k = np.asarray(targets) - lead
    ts = slot[targets]
    clim = clim or {n: stress.climatology(d[n], slot, base, H.MIN_CLIM) for n in ("index", "state", "sst", "mld", "t100", "sss")}
    need = np.unique(np.concatenate([k - j for j in range(MEMORY)]))
    need = need[need >= 0]
    anom = np.full(d["index"].shape, np.nan, np.float32)
    anom[need] = d["index"][need] - clim["index"][slot[need]]
    now = _row(anom, k)
    last, age = last_valid(anom, k)
    shape = now.shape
    F = clim["state"][ts]

    def dep(name, p):
        ok = p >= 0
        out = np.full(shape, np.nan, np.float32)
        out[ok] = d[name][p[ok]] - clim[name][slot[p[ok]]]
        return out

    col = {"anom_k": now, "anom_k1": _row(anom, k - 1), "anom_3x3": neighbourhood(now, d["cells"], 3),
           "anom_7x7": neighbourhood(now, d["cells"], 7), "last_anom": last, "last_age": age,
           "F_target": F, "clim_minus_threshold": clim["index"][ts] - d["threshold"],
           "lat": np.broadcast_to(d["lat"], shape), "lon": np.broadcast_to(d["lon"], shape),
           "sea": np.broadcast_to(d["lon"] >= H.storms.SPLIT_LON, shape),
           "season_sin": np.broadcast_to(np.sin(2 * np.pi * ts / 46)[:, None], shape),
           "season_cos": np.broadcast_to(np.cos(2 * np.pi * ts / 46)[:, None], shape),
           "sst_anom": dep("sst", k), "heatwave_share": _row(d["hw"], k), "mld": _row(d["mld"], k),
           "mld_anom": dep("mld", k), "t100_anom": dep("t100", k), "sss_anom": dep("sss", k),
           "wind150_k": _row(d["wind150"], k), "wind300_k": _row(d["wind300"], k),
           "wind150_k1": _row(d["wind150"], k - 1), "wind300_k1": _row(d["wind300"], k - 1),
           "days_since_storm": _row(d["since"], k)}
    names = columns()
    if perfect:
        p = np.asarray(targets)
        col.update({"t:sst_anom": dep("sst", p), "t:heatwave_share": _row(d["hw"], p), "t:mld": _row(d["mld"], p),
                    "t:mld_anom": dep("mld", p), "t:t100_anom": dep("t100", p), "t:sss_anom": dep("sss", p),
                    "t:wind150_k": _row(d["wind150"], p), "t:wind300_k": _row(d["wind300"], p),
                    "t:days_since_storm": _row(d["since"], p)})
        names = names + [f"t:{c}" for c in PERFECT]
    state, _ = last_valid(d["state"], k)
    truth = d["state"][targets]
    keep = (np.isfinite(truth) | (not need_truth)) & np.isfinite(F) & (k >= 0)[:, None]
    it, ic = np.nonzero(keep)
    return {"X": np.column_stack([col[n][keep] for n in names]).astype(np.float32), "names": names,
            "y": truth[keep].astype(np.float32), "target": np.asarray(targets)[it], "cell": ic,
            "climatology": F[keep], "persistence": np.where(np.isfinite(state), state, F)[keep]}


def _stack(parts: list[dict]) -> dict:
    return {k: (parts[0][k] if k == "names" else np.concatenate([p[k] for p in parts])) for k in parts[0]}


def training(d: dict, lead: int, perfect: bool = False) -> dict:
    """Training rows, one year at a time, each with climatologies that leave its own year out."""
    year, t = d["starts"].year, np.arange(len(d["starts"]))
    r = _stack([rows(d, lead, t[(year == y) & (t >= lead)], int(y), perfect) for y in np.unique(year[d["base"]])])
    if len(r["y"]) > MAX_ROWS:
        i = np.sort(np.random.default_rng(SEED).choice(len(r["y"]), MAX_ROWS, replace=False))
        r = {k: (v if k == "names" else v[i]) for k, v in r.items()}
    return r


def testing(d: dict, lead: int, perfect: bool = False) -> dict:
    return rows(d, lead, np.flatnonzero(d["starts"] >= TEST_FROM), None, perfect)


# ---------------------------------------------------------------- models and scores

def classifier(jobs: int = 6):
    """Route A's fixed settings, as a classifier."""
    from lightgbm import LGBMClassifier

    return LGBMClassifier(n_estimators=400, learning_rate=0.05, num_leaves=63, min_child_samples=200, subsample=0.8,
                          subsample_freq=1, colsample_bytree=0.8, n_jobs=jobs, verbose=-1, random_state=SEED)


def logistic(X: np.ndarray, y: np.ndarray, Xt: np.ndarray) -> np.ndarray:
    """Standardised logistic regression; a missing input counts as its mean."""
    from sklearn.linear_model import LogisticRegression

    m, s = np.nanmean(X, axis=0), np.nanstd(X, axis=0)
    s = np.where(s > 0, s, 1.0)

    def z(a):
        return np.nan_to_num((a - m) / s)

    return LogisticRegression(max_iter=300).fit(z(X), y).predict_proba(z(Xt))[:, 1]


def period_scores(p: np.ndarray, y: np.ndarray, target: np.ndarray, first: int, n: int) -> np.ndarray:
    """(period, 3): squared error, cells called right, cells."""
    t = target - first
    return np.column_stack([np.bincount(t, (p - y) ** 2, n), np.bincount(t, (p >= 0.5) == (y == 1), n),
                            np.bincount(t, minlength=n)]).astype(float)


def block_weights(n_periods: int, n_boot: int = N_BOOT, block: int = BLOCK, seed: int = SEED) -> np.ndarray:
    """(1 + n_boot, periods) multiplicities; row 0 is the data, the rest redraw blocks of consecutive periods."""
    nb = int(np.ceil(n_periods / block))
    rng = np.random.default_rng(seed)
    w = np.array([np.bincount(rng.integers(0, nb, nb), minlength=nb) for _ in range(n_boot)])
    return np.vstack([np.ones(n_periods), np.repeat(w, block, axis=1)[:, :n_periods]]).astype(float)


def _interval(d: np.ndarray) -> dict:
    lo, hi = np.nanpercentile(d[1:], [2.5, 97.5])
    return {"estimate": float(d[0]), "lo": float(lo), "hi": float(hi)}


def compare(a: np.ndarray, b: np.ndarray, W: np.ndarray) -> dict:
    """Brier skill of a over b, and the gain in the share of cells called right."""
    sa, sb = W @ a, W @ b
    with np.errstate(invalid="ignore", divide="ignore"):
        return {"brier_skill": _interval(1 - sa[:, 0] / sb[:, 0]),
                "right_gain": _interval(sa[:, 1] / sa[:, 2] - sb[:, 1] / sb[:, 2])}


def level(a: np.ndarray, W: np.ndarray) -> dict:
    s = W @ a
    with np.errstate(invalid="ignore", divide="ignore"):
        return {"brier": _interval(s[:, 0] / s[:, 2]), "right": _interval(s[:, 1] / s[:, 2])}


def gates(c: dict) -> dict:
    """F1: beats climatology and persistence on both scores. F2: beats the history model on Brier skill."""
    f1 = all(c[b][s]["lo"] > 0 for b in ("climatology", "persistence") for s in ("brier_skill", "right_gain"))
    f2 = bool(c["history model"]["brier_skill"]["lo"] > 0)
    use = ("no forecast product at this lead" if not f1 else
           "offered as driven by recent state, season and the ocean state" if f2 else
           "offered as recent state plus season")
    return {"F1": bool(f1), "F2": f2, "use": use}


def reliability(p: np.ndarray, y: np.ndarray, bins: int = 10) -> list[dict]:
    b = np.minimum((p * bins).astype(int), bins - 1)
    return [{"bin": f"{i / bins:.1f}-{(i + 1) / bins:.1f}", "mean_forecast": float(p[b == i].mean()),
             "observed": float(y[b == i].mean()), "cells": int((b == i).sum())} for i in range(bins) if (b == i).any()]


def shap_groups(model, X: np.ndarray, names: list[str], n: int = 8000) -> dict:
    """Share of the mean absolute SHAP value per predictor group, on a random sample of test rows."""
    i = np.random.default_rng(SEED).choice(len(X), min(n, len(X)), replace=False)
    c = np.abs(model.booster_.predict(X[i], pred_contrib=True)[:, :-1]).mean(axis=0)
    share = {g: float(sum(c[names.index(x)] for x in cols) / c.sum()) for g, cols in GROUPS.items()}
    return {"groups": share, "predictors": {x: float(v / c.sum()) for x, v in zip(names, c)}, "rows": int(len(i))}


# ---------------------------------------------------------------- the run

def run_lead(cfg: Config, lead: int, jobs: int = 6, d: dict | None = None, out: Path | None = None) -> dict:
    """Train on 2012-2019, score once on 2020 onwards, judge the gates; writes the forecast maps of this lead.

    ``out``: another folder, so that a test on another record leaves the published models alone."""
    d, folder = d or load(cfg), out or H.OUT
    tr, te = training(d, lead), testing(d, lead)
    names, y, yt = tr["names"], tr["y"], te["y"]
    hist = [names.index(c) for c in columns(HISTORY)]
    first = int(np.flatnonzero(d["starts"] >= TEST_FROM)[0])
    n = len(d["starts"]) - first
    full = classifier(jobs).fit(tr["X"], y)
    history = classifier(jobs).fit(tr["X"][:, hist], y)
    p = {"full model": full.predict_proba(te["X"])[:, 1],
         "history model": history.predict_proba(te["X"][:, hist])[:, 1],
         "climatology": te["climatology"], "persistence": te["persistence"],
         "logistic regression": logistic(tr["X"], y, te["X"])}
    shap = shap_groups(full, te["X"], names)
    del tr
    ptr, pte = training(d, lead, True), testing(d, lead, True)
    p["perfect ocean forecast"] = classifier(jobs).fit(ptr["X"], ptr["y"]).predict_proba(pte["X"])[:, 1]
    del ptr, pte

    W = block_weights(n)
    t, c = te["target"], te["cell"]
    s = {m: period_scores(q, yt, t, first, n) for m, q in p.items()}
    others = [m for m in p if m != "full model"]
    versus = {m: compare(s["full model"], s[m], W) for m in others}
    where = {"in heatwaves": d["hw"][t, c] >= H.storms.HOT, "after cyclones": d["since"][t, c] <= 32,
             "elsewhere": (d["hw"][t, c] < H.storms.HOT) & (d["since"][t, c] > 32)}
    cond = {}
    for name, m in where.items():
        q = {k: period_scores(p[k][m], yt[m], t[m], first, n) for k in ("full model", "history model", "climatology",
                                                                       "persistence")}
        cond[name] = {"cells": int(m.sum()), "level": level(q["full model"], W),
                      "versus": {k: compare(q["full model"], q[k], W) for k in q if k != "full model"}}
    by_sea = {}
    for name in H.SEAS:
        m = H.sea_of(d["lon"])[c] == name
        q = {k: period_scores(p[k][m], yt[m], t[m], first, n) for k in ("full model", "climatology", "persistence")}
        by_sea[name] = {"level": level(q["full model"], W),
                        "versus": {k: compare(q["full model"], q[k], W) for k in ("climatology", "persistence")}}
    res = {"lead": lead, "days_ahead": 8 * lead, "train_rows": int(len(y)), "test_rows": int(len(yt)),
           "test_periods": int(np.unique(t).size), "levels": {m: level(s[m], W) for m in p}, "versus": versus,
           "perfect_over_full": compare(s["perfect ocean forecast"], s["full model"], W),
           "gates": gates(versus), "conditions": cond, "by_sea": by_sea,
           "reliability": reliability(p["full model"], yt), "shap": shap,
           "hospitable_share": float(yt.mean())}
    folder.mkdir(parents=True, exist_ok=True)
    full.booster_.save_model(str(folder / f"zone_model_h{lead}.txt"))
    history.booster_.save_model(str(folder / f"zone_history_model_h{lead}.txt"))
    (folder / f"forecast_h{lead}.json").write_text(json.dumps(res, indent=1, default=float))
    del te
    every = rows(d, lead, np.flatnonzero(d["starts"] >= TEST_FROM), None, need_truth=False)
    write_maps(d, lead, full.predict_proba(every["X"])[:, 1], every, first, n, folder)
    return res


def write_maps(d: dict, lead: int, prob: np.ndarray, te: dict, first: int, n: int, folder: Path) -> None:
    """Forecast probability (every study cell) and observed state (NaN under cloud) per test period."""
    import xarray as xr

    shape = (n,) + d["cells"].shape
    iy, ix = np.nonzero(d["cells"])
    out = {}
    for name, v in (("probability", prob), ("observed", te["y"])):
        g = np.full(shape, np.nan, np.float32)
        g[te["target"] - first, iy[te["cell"]], ix[te["cell"]]] = v
        out[name] = (("time", "lat", "lon"), g)
    xr.Dataset(out, coords={"time": d["starts"][first:], "lat": d["grid_lat"], "lon": d["grid_lon"]}).to_netcdf(
        folder / f"forecast_maps_h{lead}.nc", encoding={k: {"zlib": True, "complevel": 4} for k in out})


def collect() -> dict:
    """Merge the per-lead files into forecast.json."""
    res = {f"h{h}": json.loads((H.OUT / f"forecast_h{h}.json").read_text()) for h in LEADS}
    (H.OUT / "forecast.json").write_text(json.dumps(res, indent=1))
    return res


def run(cfg: Config) -> dict:
    d = load(cfg)
    for h in LEADS:
        run_lead(cfg, h, d=d)
    return collect()
