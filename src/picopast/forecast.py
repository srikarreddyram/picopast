"""WP3: a gated forecast of the monthly picoeukaryote relative-index anomaly, 1-3 months ahead.

Rules: ``docs/forecast_preregistration.md`` (22 December 2026, committed before any model was fitted).

Ridge (fixed, alpha 1) against climatology, persistence and damped persistence. Everything that is fitted
(monthly climatology, SD, scaler, damping, ridge) uses only target months at or before the origin month t.
Gate: study box, lead 1, the held-out last 12 observed months, skill above 0 against BOTH climatology and
persistence with 95% moving-block bootstrap intervals excluding 0.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config, load_config

LEADS = (1, 2, 3)
PRIMARY_REGION = "study_box"
PRIMARY_LEAD = 1
CV_START = pd.Timestamp("2018-01-01")
HOLDOUT_MONTHS = 12
BLOCK = 3
N_BOOT = 2000
SEED = 0
INDEX_DIR = "indices_20261222"


# ---------------------------------------------------------------- inputs

def monthly_target(path: Path, region: str, group: str = "peuk") -> pd.Series:
    d = pd.read_csv(path, parse_dates=["time"])
    d = d[d["region"] == region]
    s = d.groupby(d["time"].dt.to_period("M"))[group].mean()
    s.index = s.index.to_timestamp()
    full = pd.date_range(s.index.min(), s.index.max(), freq="MS")
    return s.reindex(full)


def ssta_monthly(cfg: Config) -> pd.Series:
    """Study-box mean OISST anomaly (vs 1991-2020) per month, from the heatwave cube."""
    from picopast.heatwave_end import Cube

    c = Cube(cfg, with_ssta=True)
    a = c.ssta[:, c.ocean.ravel()].astype(np.float32)
    a[a == -32768] = np.nan
    daily = pd.Series(np.nanmean(a / 100.0, axis=1), index=c.time)
    m = daily.resample("MS").mean()
    return m


def indices(cfg: Config) -> pd.DataFrame:
    raw = cfg.path("raw") / INDEX_DIR
    dmi = pd.read_csv(raw / "dmi.csv", parse_dates=["date"]).set_index("date")["dmi"]
    oni = pd.read_csv(raw / "oni.csv", parse_dates=["date"]).set_index("date")["oni"]
    return pd.concat({"dmi": dmi, "oni": oni}, axis=1).sort_index()


# ---------------------------------------------------------------- one forecast

def _lag1(a: pd.Series) -> float:
    x = a.to_numpy()
    ok = np.isfinite(x[1:]) & np.isfinite(x[:-1])
    return float(np.corrcoef(x[1:][ok], x[:-1][ok])[0, 1]) if ok.sum() > 3 else 0.0


def anomalies(y: pd.Series, upto: pd.Timestamp) -> tuple[pd.Series, dict]:
    """Anomaly of the whole series using a climatology and SD fitted on months <= upto."""
    tr = y[y.index <= upto].dropna()
    clim = tr.groupby(tr.index.month).mean()
    sd = float(tr.std()) or 1.0
    a = (y - clim.reindex(y.index.month).to_numpy()) / sd
    return a, {"sd": sd}


def predictors(a: pd.Series, t: pd.Timestamp, h: int, idx: pd.DataFrame, ssta: pd.Series,
               use_dmi: bool = True) -> dict:
    """Inputs known at origin t for the target month t + h."""
    def val(s, m):
        return float(s.get(m, np.nan))

    row = {}
    for k in range(3):
        v = val(a, t - pd.DateOffset(months=k))
        row[f"a{k}"] = 0.0 if not np.isfinite(v) else v
        row[f"miss{k}"] = float(not np.isfinite(v))
    prev = t - pd.DateOffset(months=1)
    row["oni"] = val(idx["oni"], prev)
    if use_dmi:
        dmi = idx["dmi"].dropna()
        dmi = dmi[dmi.index <= prev]
        row["dmi"] = float(dmi.iloc[-1]) if len(dmi) else np.nan       # carried forward when not yet published
    row["ssta"] = val(ssta, t)
    target = t + pd.DateOffset(months=h)
    row["sin"], row["cos"] = np.sin(2 * np.pi * target.month / 12), np.cos(2 * np.pi * target.month / 12)
    return row


def forecast_one(y: pd.Series, t: pd.Timestamp, h: int, idx: pd.DataFrame, ssta: pd.Series,
                 use_dmi: bool = True) -> dict | None:
    """Ridge and baseline forecasts of the anomaly at t + h, fitted on targets <= t only."""
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    target = t + pd.DateOffset(months=h)
    a, _ = anomalies(y, t)
    obs = float(a.get(target, np.nan))
    if not np.isfinite(obs):
        return None
    rows, ys = [], []
    for tt in a.index:
        tgt = tt + pd.DateOffset(months=h)
        if tgt > t:
            break
        v = a.get(tgt, np.nan)
        if not np.isfinite(v):
            continue
        r = predictors(a, tt, h, idx, ssta, use_dmi)
        if not all(np.isfinite(list(r.values()))):
            continue
        rows.append(r)
        ys.append(v)
    x0 = predictors(a, t, h, idx, ssta, use_dmi)
    if len(rows) < 24 or not all(np.isfinite(list(x0.values()))):
        return None
    X = pd.DataFrame(rows)
    model = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(X, np.asarray(ys))
    phi = _lag1(a[a.index <= t])
    a_t = x0["a0"]
    return {"origin": t, "target": target, "lead": h, "obs": obs,
            "ridge": float(model.predict(pd.DataFrame([x0]))[0]),
            "clim": 0.0, "pers": a_t, "damped": (phi ** h) * a_t, "phi": phi, "n_train": len(ys)}


# ---------------------------------------------------------------- scoring

def mse_skill(obs, a, b) -> float:
    return float(1 - np.mean((a - obs) ** 2) / np.mean((b - obs) ** 2))


def block_boot(obs, a, b, n_boot: int = N_BOOT, block: int = BLOCK, seed: int = SEED) -> tuple[float, float]:
    """95% moving-block bootstrap interval of mse_skill(obs, a, b) (blocks of consecutive held-out months)."""
    obs, a, b = map(np.asarray, (obs, a, b))
    n = obs.size
    starts = np.arange(n - block + 1)
    k = int(np.ceil(n / block))
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_boot):
        idx = np.concatenate([np.arange(s, s + block) for s in rng.choice(starts, k)])[:n]
        den = np.mean((b[idx] - obs[idx]) ** 2)
        if den > 0:
            draws.append(1 - np.mean((a[idx] - obs[idx]) ** 2) / den)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return float(lo), float(hi)


def gate(held: pd.DataFrame) -> dict:
    o, r = held["obs"].to_numpy(), held["ridge"].to_numpy()
    out = {"n": int(len(held))}
    for base in ("clim", "pers", "damped"):
        b = held[base].to_numpy()
        lo, hi = block_boot(o, r, b)
        out[base] = {"skill": mse_skill(o, r, b), "lo": lo, "hi": hi}
    out["passes"] = bool(all(out[b]["skill"] > 0 and out[b]["lo"] > 0 for b in ("clim", "pers")))
    return out


def run_region(y: pd.Series, idx, ssta, use_dmi: bool = True) -> pd.DataFrame:
    rows = []
    observed = y.dropna().index
    for h in LEADS:
        for t in pd.date_range(CV_START - pd.DateOffset(months=h), observed.max() - pd.DateOffset(months=h),
                               freq="MS"):
            f = forecast_one(y, t, h, idx, ssta, use_dmi)
            if f is not None:
                rows.append(f)
    return pd.DataFrame(rows)


def summarise(f: pd.DataFrame, y: pd.Series) -> dict:
    """Held-out year (last 12 observed target months) and the expanding CV before it, per lead."""
    held_targets = y.dropna().index[-HOLDOUT_MONTHS:]
    out = {"holdout": [str(held_targets.min().date()), str(held_targets.max().date())], "leads": {}}
    for h, g in f.groupby("lead"):
        held = g[g["target"].isin(held_targets)].sort_values("target")
        cv = g[g["target"] < held_targets.min()]
        o = cv["obs"].to_numpy()
        out["leads"][int(h)] = {
            "cv": {"n": int(len(cv)), **{f"vs_{b}": mse_skill(o, cv["ridge"].to_numpy(), cv[b].to_numpy())
                                          for b in ("clim", "pers", "damped")},
                   "damped_vs_clim": mse_skill(o, cv["damped"].to_numpy(), cv["clim"].to_numpy())},
            "holdout": gate(held) if len(held) >= 2 * BLOCK else {"n": int(len(held)), "passes": False}}
    return out


def main() -> Path:
    cfg = load_config("config/picopast.yaml")
    target_path = cfg.path("products") / "reconstruction" / "snpp_8D_regional_means.csv"
    regions = pd.read_csv(target_path, usecols=["region"])["region"].unique().tolist()
    idx, ssta = indices(cfg), ssta_monthly(cfg)
    res: dict = {"generated": str(date.today()), "regions": {}}
    for reg in [PRIMARY_REGION] + [r for r in regions if r != PRIMARY_REGION]:
        y = monthly_target(target_path, reg)
        f = run_region(y, idx, ssta)
        res["regions"][reg] = summarise(f, y)
        res["regions"][reg]["observed_months"] = int(y.notna().sum())
        if reg == PRIMARY_REGION:
            res["no_dmi"] = summarise(run_region(y, idx, ssta, use_dmi=False), y)
            out_dir = cfg.path("interim") / "forecast"
            out_dir.mkdir(parents=True, exist_ok=True)
            f.to_csv(out_dir / "study_box_forecasts.csv", index=False)
    p = res["regions"][PRIMARY_REGION]["leads"][PRIMARY_LEAD]["holdout"]
    res["gate"] = {"passes": bool(p.get("passes", False)),
                   "verdict": "the forecast stage passes" if p.get("passes") else
                   "the forecast stage fails the gate and is dropped"}
    out = cfg.path("interim") / "forecast" / "results.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    from picopast import forecast_report

    return forecast_report.report(json.loads(out.read_text()))
