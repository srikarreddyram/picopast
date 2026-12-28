"""WP4: predict the post-storm squeeze from pre-storm conditions and storm traits.

Rules: ``docs/stress_model_preregistration.md`` (committed 2026-12-22 before any value here was computed).
Primary target Q_post (Q10 = 2); primary split: train on 2012-2019 storms, test on 2020-2026 storms. Gate: LightGBM
skill against climatology (Q_post = 0) and persistence (Q_post = Q_pre) both > 0 with 95% storm-resampled intervals
excluding 0 on the temporal test, and leave-one-storm-out point estimates both > 0. No tuning.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.storms_analysis import storm_draws

N_BOOT = 2000
SEED = 0
OUT = Path("data/interim/stress")
LGBM = dict(n_estimators=300, learning_rate=0.03, num_leaves=7, min_child_samples=20, subsample=0.8,
            subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)
FEATURE_GROUPS = {
    "storm": ["wind", "speed_kmh", "lat", "abs_lat", "lon", "bob", "dist2land_km"],
    "season": ["doy_sin", "doy_cos"],
    "pre-storm ocean": ["a_sst_pre", "a_chl_pre", "a_poc_pre", "a_par_pre", "a_kd_pre", "lnD_pre", "lnS_pre",
                        "Q_pre", "E", "ssha_cm"],
    "warm layer": ["h"],
}
MISSING_FLAGS = ["h", "ssha_cm"]
FORBIDDEN = ("cooling", "survival", "rewarm", "chl_post", "bloom", "d_peuk", "d_syn", "d_pro", "rec_", "post")


def features() -> list[str]:
    return [f for g in FEATURE_GROUPS.values() for f in g]


def check_no_leak(cols: list[str]) -> None:
    bad = [c for c in cols if any(b in c for b in FORBIDDEN)]
    if bad:
        raise ValueError(f"post-storm predictors not allowed: {bad}")


# ---------------------------------------------------------------- data

def table(points: pd.DataFrame, depth: pd.DataFrame | None, tag: str = "q2") -> pd.DataFrame:
    """Model table: features (tag-specific index columns renamed to plain names) and targets."""
    d = points.copy()
    d["abs_lat"] = d["lat"].abs()
    d["bob"] = (d["basin"] == "Bay of Bengal").astype(float)
    for c in ("lnD", "lnS", "Q"):
        d[f"{c}_pre"] = d[f"{c}_pre_{tag}"]
        d[f"{c}_post"] = d[f"{c}_post_{tag}"]
    d["h"] = np.nan
    if depth is not None and len(depth):
        h = depth.dropna(subset=["h"]).drop_duplicates(["sid", "time"])[["sid", "time", "h"]]
        d = d.drop(columns="h").merge(h, on=["sid", "time"], how="left")
    d["year"] = pd.DatetimeIndex(d["d0"]).year
    d["bad_post"] = np.where(d["regime_post"] >= 0, d["regime_post"].isin([2, 3]).astype(float), np.nan)
    d["bad_pre"] = np.where(d["regime_pre"] >= 0, d["regime_pre"].isin([2, 3]).astype(float), np.nan)
    return d[d["Q_pre"].notna() & d["Q_post"].notna()].reset_index(drop=True)


# ---------------------------------------------------------------- models

def ridge_matrices(tr: pd.DataFrame, te: pd.DataFrame, cols: list[str]):
    """Training-fold median fill, missing indicators, training-fold standardisation."""
    med = tr[cols].median()
    def prep(x):
        m = x[cols].fillna(med)
        for c in MISSING_FLAGS:
            if c in cols:
                m[f"{c}_missing"] = x[c].isna().astype(float).to_numpy()
        return m
    a, b = prep(tr), prep(te)
    mu, sd = a.mean(), a.std().replace(0, 1).fillna(1)
    return ((a - mu) / sd).to_numpy(float), ((b - mu) / sd).to_numpy(float)


def fit_predict(tr: pd.DataFrame, te: pd.DataFrame, target: str, cols: list[str]) -> dict:
    from lightgbm import LGBMRegressor
    from sklearn.linear_model import Ridge

    check_no_leak(cols)
    g = LGBMRegressor(**LGBM).fit(tr[cols], tr[target])
    Xa, Xb = ridge_matrices(tr, te, cols)
    r = Ridge(alpha=1.0).fit(Xa, tr[target].to_numpy(float))
    return {"lgbm": g.predict(te[cols]), "ridge": r.predict(Xb), "model": g}


def fit_predict_class(tr: pd.DataFrame, te: pd.DataFrame, target: str, cols: list[str]) -> dict:
    from lightgbm import LGBMClassifier
    from sklearn.linear_model import LogisticRegression

    check_no_leak(cols)
    tr = tr.dropna(subset=[target])
    if tr[target].nunique() < 2:
        p = np.full(len(te), float(tr[target].mean()))
        return {"lgbm": p, "logistic": p}
    g = LGBMClassifier(**LGBM).fit(tr[cols], tr[target].astype(int))
    Xa, Xb = ridge_matrices(tr, te, cols)
    lr = LogisticRegression(C=1.0, max_iter=2000).fit(Xa, tr[target].astype(int))
    return {"lgbm": g.predict_proba(te[cols])[:, 1], "logistic": lr.predict_proba(Xb)[:, 1]}


# ---------------------------------------------------------------- scores

def rmse(y, p) -> float:
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


def skill_table(y, preds: dict, sid, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """RMSE of every prediction and skill of lgbm and ridge against climatology and persistence, with paired
    storm-resampled 95% intervals."""
    y = np.asarray(y, float)
    out = {"n_points": int(y.size), "n_storms": int(np.unique(sid).size),
           "rmse": {k: rmse(y, v) for k, v in preds.items()}}
    draws = {f"{m} vs {b}": [] for m in ("lgbm", "ridge") for b in ("climatology", "persistence")}
    for ii in storm_draws(np.asarray(sid), n_boot, seed):
        r = {k: rmse(y[ii], np.asarray(v)[ii]) for k, v in preds.items()}
        for key in draws:
            m, b = key.split(" vs ")
            draws[key].append(1 - r[m] / r[b] if r[b] > 0 else np.nan)
    out["skill"] = {}
    for key, dr in draws.items():
        m, b = key.split(" vs ")
        dr = np.asarray(dr)
        dr = dr[np.isfinite(dr)]
        lo, hi = np.percentile(dr, [2.5, 97.5])
        out["skill"][key] = {"skill": 1 - out["rmse"][m] / out["rmse"][b], "lo": float(lo), "hi": float(hi)}
    return out


def auc(y, p) -> float:
    from sklearn.metrics import roc_auc_score

    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if np.unique(y).size == 2 else float("nan")


def class_table(y, preds: dict, sid, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    from sklearn.metrics import f1_score

    y = np.asarray(y, int)
    out = {"n_points": int(y.size), "base_rate": float(y.mean()),
           "auc": {k: auc(y, v) for k, v in preds.items()},
           "f1": {k: float(f1_score(y, (np.asarray(v) >= 0.5).astype(int), zero_division=0)) for k, v in preds.items()}}
    dr = {k: [] for k in preds}
    for ii in storm_draws(np.asarray(sid), n_boot, seed):
        for k, v in preds.items():
            dr[k].append(auc(y[ii], np.asarray(v)[ii]))
    out["auc_ci"] = {k: [float(x) for x in np.nanpercentile(np.asarray(v, float), [2.5, 97.5])] for k, v in dr.items()}
    return out


# ---------------------------------------------------------------- validation

def temporal(d: pd.DataFrame, target: str, base_pre: str, cols: list[str], n_boot: int = N_BOOT):
    tr, te = d[d["year"] <= 2019], d[d["year"] >= 2020]
    fp = fit_predict(tr, te, target, cols)
    preds = {"lgbm": fp["lgbm"], "ridge": fp["ridge"], "climatology": np.zeros(len(te)),
             "persistence": te[base_pre].to_numpy(float)}
    res = skill_table(te[target], preds, te["sid"].to_numpy(), n_boot)
    res["train_points"], res["train_storms"] = int(len(tr)), int(tr["sid"].nunique())
    return res, fp["model"], te


def grouped(d: pd.DataFrame, target: str, base_pre: str, cols: list[str], by: str, n_boot: int = N_BOOT,
            keep: Path | None = None) -> dict:
    """Leave-one-group-out scores. With ``keep``, also save each held-out point's predictions and its SHAP
    contributions from the model that never saw its group (for the Storm Explorer; no score depends on it)."""
    lg, rg = np.full(len(d), np.nan), np.full(len(d), np.nan)
    contrib = np.full((len(d), len(cols)), np.nan)
    for g in d[by].unique():
        te = d[by] == g
        fp = fit_predict(d[~te], d[te], target, cols)
        lg[te.to_numpy()], rg[te.to_numpy()] = fp["lgbm"], fp["ridge"]
        if keep is not None:
            contrib[te.to_numpy()] = fp["model"].booster_.predict(d.loc[te, cols], pred_contrib=True)[:, :-1]
    preds = {"lgbm": lg, "ridge": rg, "climatology": np.zeros(len(d)), "persistence": d[base_pre].to_numpy(float)}
    if keep is not None:
        out = d[["sid", "point"]].copy()
        out["pred_lgbm"], out["pred_ridge"] = lg, rg
        for j, c in enumerate(cols):
            out[f"shap_{c}"] = contrib[:, j]
        out.to_parquet(keep, index=False)
    return skill_table(d[target], preds, d["sid"].to_numpy(), n_boot)


def gate(temp: dict, loso: dict) -> dict:
    t = temp["skill"]
    conds = {
        "temporal vs climatology > 0, interval excludes 0": t["lgbm vs climatology"]["lo"] > 0,
        "temporal vs persistence > 0, interval excludes 0": t["lgbm vs persistence"]["lo"] > 0,
        "leave-one-storm-out vs climatology > 0": loso["skill"]["lgbm vs climatology"]["skill"] > 0,
        "leave-one-storm-out vs persistence > 0": loso["skill"]["lgbm vs persistence"]["skill"] > 0,
    }
    return {"conditions": conds, "passes": bool(all(conds.values()))}


def shap_importance(model, te: pd.DataFrame, cols: list[str]) -> dict:
    contrib = model.booster_.predict(te[cols], pred_contrib=True)[:, :-1]
    mean_abs = np.abs(contrib).mean(axis=0)
    total = mean_abs.sum()
    by_feat = {c: float(v / total) for c, v in sorted(zip(cols, mean_abs), key=lambda kv: -kv[1])}
    by_group = {g: float(sum(by_feat[c] for c in fs if c in by_feat)) for g, fs in FEATURE_GROUPS.items()}
    return {"by_feature": by_feat, "by_group": by_group}


def run(n_boot: int = N_BOOT) -> dict:
    points = pd.read_parquet(OUT / "points.parquet")
    dp = Path("data/interim/heatwave_depth/points_depth.parquet")
    depth = pd.read_parquet(dp) if dp.exists() else None
    if depth is not None:
        depth = depth[depth["basin"] != "South Indian Ocean"]
    cols = features()
    res: dict = {"features": cols}
    d = table(points, depth, "q2")
    res["counts"] = {"points": int(len(d)), "storms": int(d["sid"].nunique()),
                     "train_storms_2012_2019": int(d.loc[d["year"] <= 2019, "sid"].nunique()),
                     "test_storms_2020_2026": int(d.loc[d["year"] >= 2020, "sid"].nunique()),
                     "with_argo_h": int(d["h"].notna().sum())}
    temp, model, te = temporal(d, "Q_post", "Q_pre", cols, n_boot)
    OUT.mkdir(parents=True, exist_ok=True)
    loso = grouped(d, "Q_post", "Q_pre", cols, "sid", n_boot, keep=OUT / "loso_predictions.parquet")
    loyo = grouped(d, "Q_post", "Q_pre", cols, "year", n_boot)
    res["primary"] = {"temporal": temp, "leave_one_storm_out": loso, "leave_one_year_out": loyo,
                      "gate": gate(temp, loso), "shap": shap_importance(model, te, cols)}
    # secondary: components (post value; baselines 0 and the pre value), Q10 = 3, regime class
    res["secondary"] = {}
    for comp in ("lnD", "lnS"):
        res["secondary"][f"{comp}_post"] = temporal(d, f"{comp}_post", f"{comp}_pre", cols, n_boot)[0]
    d3 = table(points, depth, "q3")
    res["secondary"]["Q_post (Q10 = 3)"] = temporal(d3, "Q_post", "Q_pre", cols, n_boot)[0]
    dc = d.dropna(subset=["bad_post"])
    tr, tc = dc[dc["year"] <= 2019], dc[dc["year"] >= 2020]
    fp = fit_predict_class(tr, tc, "bad_post", cols)
    persist = tc["bad_pre"].fillna(tr["bad_post"].mean()).to_numpy(float)
    res["secondary"]["regime class (temporal)"] = class_table(
        tc["bad_post"].astype(int), {"lgbm": fp["lgbm"], "logistic": fp["logistic"],
                                     "climatology": np.full(len(tc), float(tr["bad_post"].mean())),
                                     "persistence": persist}, tc["sid"].to_numpy(), n_boot)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model_results.json").write_text(json.dumps(res, indent=2, default=float))
    return res


# ---------------------------------------------------------------- report

def _s(x: dict) -> str:
    return f"{x['skill']:+.2f} [{x['lo']:+.2f}, {x['hi']:+.2f}]"


def _skill_rows(name: str, t: dict) -> list[str]:
    s = t["skill"]
    return [f"| {name} | {t['n_points']} / {t['n_storms']} | {t['rmse']['climatology']:.3f} | "
            f"{t['rmse']['persistence']:.3f} | {t['rmse']['ridge']:.3f} | {t['rmse']['lgbm']:.3f} | "
            f"{_s(s['lgbm vs climatology'])} | {_s(s['lgbm vs persistence'])} | {_s(s['ridge vs persistence'])} |"]


def report(res: dict, path: Path = Path("docs/reports/stress_model.md")) -> Path:
    from picopast.meta import PROJECT_TITLE

    p, g, c = res["primary"], res["primary"]["gate"], res["counts"]
    lines = ["# Predicting the post-storm stress state (WP4)", "", f"*{PROJECT_TITLE}*", "",
             f"Generated {date.today().isoformat()} by `picopast stress-model`. Rules: "
             "`docs/stress_model_preregistration.md` (committed before any value here was computed). Settings fixed "
             "in advance; nothing tuned.", "",
             f"**Gate: {'PASSED' if g['passes'] else 'FAILED'}.**", ""]
    for k, v in g["conditions"].items():
        lines.append(f"- {k}: {'yes' if v else 'no'}")
    if not g["passes"]:
        t = p["temporal"]
        beats = t["skill"]["lgbm vs persistence"]["lo"] > 0
        ridge = "worse" if t["rmse"]["ridge"] > t["rmse"]["lgbm"] else "no worse"
        lines += ["", "**Null result.** On storms from 2020-2026 that it never saw, the model is not reliably better "
                  f"than the seasonal climatology (skill {_s(t['skill']['lgbm vs climatology'])}), so the "
                  "pre-registered gate fails and no prediction claim is made. "
                  + ("It does beat persistence, which only says that a storm resets the pre-storm state. " if beats
                     else "It does not clearly beat persistence either. ") +
                  f"Ridge (RMSE {t['rmse']['ridge']:.3f}) is {ridge} than LightGBM ({t['rmse']['lgbm']:.3f}). Per the "
                  "brief's fallback, the headline rests on the storm tests (WP3) and the earlier results. The model is still "
                  "shown in the Storm Explorer as a held-out illustration, labelled as failing its gate."]
    lines += ["", f"Sample: {c['points']} storm points with a valid pre- and post-storm squeeze ({c['storms']} "
              f"storms); temporal split trains on {c['train_storms_2012_2019']} storms (2012-2019) and tests on "
              f"{c['test_storms_2020_2026']} storms (2020-2026). Argo warm-layer depth available for {c['with_argo_h']} "
              "points (missing values left to LightGBM; ridge uses a missing flag).", "",
              "Target: Q_post, the post-storm squeeze (natural log units, Q10 = 2). Climatology predicts 0; "
              "persistence predicts the pre-storm squeeze. Skill = 1 - RMSE_model / RMSE_baseline; 95% intervals "
              "resample storms.", "",
              "| validation | points / storms | RMSE climatology | RMSE persistence | RMSE ridge | RMSE LightGBM | "
              "LightGBM vs climatology | LightGBM vs persistence | ridge vs persistence |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    lines += _skill_rows("temporal (primary)", p["temporal"])
    lines += _skill_rows("leave one storm out", p["leave_one_storm_out"])
    lines += _skill_rows("leave one year out", p["leave_one_year_out"])
    lines += ["", "Leave-one-out rows train on storms from 2012-2019 whose own year is inside the climatology (mild "
              "normalisation leakage), which is why the temporal split is primary.", "",
              "## Where the skill comes from (secondary targets, temporal split)", "",
              "| target | points / storms | RMSE climatology | RMSE persistence | RMSE ridge | RMSE LightGBM | "
              "LightGBM vs climatology | LightGBM vs persistence | ridge vs persistence |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    sec = res["secondary"]
    lines += _skill_rows("demand ln D after the storm", sec["lnD_post"])
    lines += _skill_rows("supply ln S after the storm", sec["lnS_post"])
    lines += _skill_rows("Q_post with Q10 = 3", sec["Q_post (Q10 = 3)"])
    rc = sec["regime class (temporal)"]
    lines += ["", f"Post-storm regime demand-stressed or squeezed (base rate {100 * rc['base_rate']:.0f}%, "
              f"{rc['n_points']} test points): AUC LightGBM {rc['auc']['lgbm']:.2f} "
              f"[{rc['auc_ci']['lgbm'][0]:.2f}, {rc['auc_ci']['lgbm'][1]:.2f}], logistic {rc['auc']['logistic']:.2f}, "
              f"persistence {rc['auc']['persistence']:.2f}; F1 LightGBM {rc['f1']['lgbm']:.2f}, persistence "
              f"{rc['f1']['persistence']:.2f}.", "",
              "## SHAP (temporal model, test points; share of mean |SHAP|)", "",
              "| predictor group | share |", "| --- | --- |"]
    for k, v in p["shap"]["by_group"].items():
        lines.append(f"| {k} | {100 * v:.0f}% |")
    lines += ["", "| predictor | share |", "| --- | --- |"]
    for k, v in list(p["shap"]["by_feature"].items())[:10]:
        lines.append(f"| {k} | {100 * v:.0f}% |")
    lines += ["", "Hypothesised ecosystem energy stress, not a measured effect on animals; SHAP explains the model, "
              "not the ocean."]
    path.write_text("\n".join(lines) + "\n")
    return path


def main(n_boot: int = N_BOOT) -> Path:
    return report(run(n_boot))
