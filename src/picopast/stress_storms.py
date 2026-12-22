"""WP3: storms, marine heatwaves and the energy stress index (North Indian Ocean, 2012-2026).

Rules: ``docs/stress_index_preregistration.md`` section 4 (committed 2026-12-22 before any value here was computed).
Confirmatory (Holm, Q10 = 2): H1-S pre-storm supply lower over heatwaves; H2a storm-minus-control change in the
squeeze < 0; H2b that change more negative over heatwaves; H3 relief still present at the second post period in
more than half of relieved points. H4 (groups) and transitions are exploratory/descriptive.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import storms, stress
from picopast.config import Config, load_config
from picopast.final_test import holm, pvalue
from picopast.storms_analysis import storm_draws

N_BOOT = 2000
SEED = 0
N_POST = 8
NOSTORM_KM = 500.0
VARS = ("sst", "chl", "poc", "kd", "par")
OUT = stress.OUT
GROUPS = {"peuk": "picoeukaryotes (relative index)", "syn": "Synechococcus (EXPLORATORY)",
          "pro": "Prochlorococcus (EXPLORATORY)"}


# ---------------------------------------------------------------- windows and per-period values

def windows(starts: pd.DatetimeIndex, ends: pd.DatetimeIndex, d0: pd.Timestamp, n_post: int = N_POST):
    """(pre index or -1, list of the first n_post post indices) by the storm table's rule."""
    pre = np.flatnonzero(ends <= d0 - pd.Timedelta(days=2))
    post = np.flatnonzero(starts >= d0 + pd.Timedelta(days=1))[:n_post]
    return (int(pre[-1]) if pre.size else -1), [int(k) for k in post]


def state(sst_a: float, chl_a: float, poc_a: float, q10: float) -> dict:
    """Index values of one disc and period; Q valid only when demand and supply both are."""
    ld = float(stress.ln_demand(sst_a, q10))
    ls = float(stress.ln_supply(chl_a, poc_a))
    q = ld - ls if np.isfinite(ld) and np.isfinite(ls) else np.nan
    return {"lnD": ld if np.isfinite(q) else np.nan, "lnS": ls if np.isfinite(q) else np.nan, "Q": q,
            "sst": sst_a if np.isfinite(q) else np.nan, "s": float(stress.supply_anom(chl_a, poc_a))
            if np.isfinite(q) else np.nan}


def post_mean(states: list[dict]) -> dict:
    """Mean over the valid states (those with a finite Q); the components use the same periods."""
    good = [s for s in states if np.isfinite(s["Q"])]
    if not good:
        return {k: np.nan for k in ("lnD", "lnS", "Q", "sst", "s")}
    return {k: float(np.mean([s[k] for s in good])) for k in ("lnD", "lnS", "Q", "sst", "s")}


def _state_at(dm: dict, k: int, j: int, q10: float) -> dict:
    return state(dm["sst"][k, j], dm["chl"][k, j], dm["poc"][k, j], q10)


def change(pre: dict, post: dict) -> dict:
    return {f"d{k}": post[k] - pre[k] for k in ("lnD", "lnS", "Q")}


# ---------------------------------------------------------------- build

def storm_points(cfg: Config) -> pd.DataFrame:
    t = pd.read_parquet(cfg.path("interim") / "storms" / "storm_table.parquet")
    return t[t["primary"]].reset_index(drop=True)


def build(cfg: Config | None = None, q10s=stress.Q10S) -> pd.DataFrame:
    """One row per primary storm point: pre/post index values, post2 and recovery, regimes and the control."""
    cfg = cfg or load_config()
    cube = stress.build_cube(cfg)
    anom = stress.anomalies(cube)
    res = json.loads((OUT / "index_results.json").read_text())
    th = res["thresholds"]["90/20"]
    pts = storm_points(cfg)
    lat, lon = cube["lat"].values, cube["lon"].values
    ocean = stress.ocean_cells(cube)
    idx = stress.disc_index(lat, lon, pts["lat"], pts["lon"], ocean)
    dm = {v: stress.disc_means(anom[v].values, idx) for v in VARS}        # (period, point)
    starts = pd.DatetimeIndex(cube["start"].values)
    ends = pd.DatetimeIndex(cube["end"].values)
    by_key = {(s.year, storms.slot(s)): k for k, s in enumerate(starts)}
    region = stress.region_of(pts["lat"], pts["lon"], cfg)
    # control inputs: storm fixes (any strength) and the daily heatwave mask
    fixes = storms.all_fixes(cfg, ("NI",))
    fx_t, fx_la, fx_lo = fixes["time"].to_numpy(), fixes["lat"].to_numpy(), fixes["lon"].to_numpy()
    mhw = xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc")
    hot = mhw["hot"]
    oday = {d: i for i, d in enumerate(pd.DatetimeIndex(mhw["time"].values))}
    olat, olon = mhw["lat"].values, mhw["lon"].values
    is_ocean = np.isfinite(mhw["sst"].isel(time=slice(0, 30)).values).mean(axis=0) > 0.5
    years = sorted({s.year for s in starts})
    rows = []
    for j, p in enumerate(pts.itertuples()):
        k_pre, posts = windows(starts, ends, p.d0)
        row = {"point": p.point, "sid": p.sid, "region": region[j], "pre_start": starts[k_pre] if k_pre >= 0
               else pd.NaT}
        for v in VARS:
            row[f"a_{v}_pre"] = float(dm[v][k_pre, j]) if k_pre >= 0 else np.nan
        for q10 in q10s:
            tag = f"q{int(q10)}"
            pre = _state_at(dm, k_pre, j, q10) if k_pre >= 0 else post_mean([])
            seq = [_state_at(dm, k, j, q10) for k in posts]
            post = post_mean(seq[:2])
            for name, s in (("pre", pre), ("post", post)):
                for c in ("lnD", "lnS", "Q"):
                    row[f"{c}_{name}_{tag}"] = s[c]
            for c, v in change(pre, post).items():
                row[f"{c}_{tag}"] = v
            for i, s in enumerate(seq[:N_POST], start=1):
                row[f"Q_post{i}_{tag}"] = s["Q"]
                row[f"post{i}_day_{tag}"] = (starts[posts[i - 1]] - p.d0).days
            if q10 == 2.0:
                td, ts = th[region[j]]
                row["regime_pre"] = int(stress.classify(pre["sst"], pre["s"], td, ts))
                row["regime_post"] = int(stress.classify(post["sst"], post["s"], td, ts))
                row["a_sst_post"], row["a_s_post"] = post["sst"], post["s"]
        # control (same disc, same calendar periods, other years; no storm within 500 km; same heatwave class)
        ctrl = {f"{c}_{t}": [] for c in ("dlnD", "dlnS", "dQ") for t in (f"q{int(q)}" for q in q10s)}
        ctrl_bad = []
        if np.isfinite(getattr(p, "heatwave", np.nan)) and k_pre >= 0 and len(posts) >= 2:
            cells = storms.disc(olat, olon, p.lat, p.lon, storms.R_KM, is_ocean)
            roles = [k_pre, posts[0], posts[1]]
            for y in years:
                dy = y - p.d0.year
                if dy == 0:
                    continue
                ks = [by_key.get((starts[k].year + dy, storms.slot(starts[k]))) for k in roles]
                if any(k is None for k in ks):
                    continue
                t0, t1 = starts[ks[0]], ends[ks[2]] + pd.Timedelta(days=1)
                near = (fx_t >= np.datetime64(t0)) & (fx_t < np.datetime64(t1))
                if near.any() and (storms.haversine_km(p.lat, p.lon, fx_la[near], fx_lo[near]) <= NOSTORM_KM).any():
                    continue
                ke = oday.get((p.d0 - pd.Timedelta(days=storms.LAG)) + pd.DateOffset(years=dy))
                if ke is None or not cells[0].size:
                    continue
                e = float(hot.isel(time=ke).values[cells].mean())
                cls = 1.0 if e >= storms.HOT else 0.0 if e < storms.NORMAL else np.nan
                if cls != p.heatwave:
                    continue
                for q10 in q10s:
                    tag = f"q{int(q10)}"
                    st = [_state_at(dm, k, j, q10) for k in ks]
                    ch = change(st[0], post_mean(st[1:]))
                    for c, v in ch.items():
                        if np.isfinite(v):
                            ctrl[f"{c}_{tag}"].append(v)
                    if q10 == 2.0 and np.isfinite(ch["dQ"]):
                        po = post_mean(st[1:])
                        td, ts = th[region[j]]
                        ctrl_bad.append(int(stress.classify(po["sst"], po["s"], td, ts)) in (2, 3))
        for c, v in ctrl.items():
            row[f"{c}_control"] = float(np.mean(v)) if v else np.nan
        row["n_control"] = len(ctrl["dQ_q2"])
        row["bad_post_control"] = float(np.mean(ctrl_bad)) if ctrl_bad else np.nan
        rows.append(row)
    out = pts.merge(pd.DataFrame(rows), on=["point", "sid"], how="left")
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT / "points.parquet", index=False)
    return out


# ---------------------------------------------------------------- statistics

def _ci(draws: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    d = draws[np.isfinite(draws)]
    a = (1 - level) / 2 * 100
    return float(np.percentile(d, a)), float(np.percentile(d, 100 - a))


def mean_test(d: pd.DataFrame, col: str, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    d = d.dropna(subset=[col]).reset_index(drop=True)
    y = d[col].to_numpy(float)
    draws = np.array([y[ii].mean() for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    lo, hi = _ci(draws)
    return {"effect": float(y.mean()), "lo": lo, "hi": hi, "p": pvalue(draws), "points": int(len(d)),
            "storms": int(d["sid"].nunique())}


def diff_test(d: pd.DataFrame, col: str, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Mean of col, heatwave minus normal (heatwave class 0 or 1 only)."""
    d = d[d["heatwave"].isin([0, 1])].dropna(subset=[col]).reset_index(drop=True)
    y, h = d[col].to_numpy(float), d["heatwave"].to_numpy(float)

    def f(ii):
        hh, yy = h[ii], y[ii]
        return yy[hh == 1].mean() - yy[hh == 0].mean() if (hh == 1).any() and (hh == 0).any() else np.nan

    draws = np.array([f(ii) for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    lo, hi = _ci(draws)
    return {"effect": float(f(np.arange(len(d)))), "lo": lo, "hi": hi, "p": pvalue(draws[np.isfinite(draws)]),
            "heatwave_mean": float(y[h == 1].mean()) if (h == 1).any() else np.nan,
            "normal_mean": float(y[h == 0].mean()) if (h == 0).any() else np.nan,
            "points": int(len(d)), "storms_heatwave": int(d.loc[h == 1, "sid"].nunique()),
            "storms_normal": int(d.loc[h == 0, "sid"].nunique())}


def adjusted(d: pd.DataFrame, col: str, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Heatwave coefficient from OLS with wind, speed, |lat|, basin and season; storm-resampled interval."""
    d = d[d["heatwave"].isin([0, 1])].copy()
    d["abs_lat"] = d["lat"].abs()
    d["bob"] = (d["basin"] == "Bay of Bengal").astype(float)
    d["pre_m"] = (d["season"] == "pre-monsoon").astype(float)
    d["post_m"] = (d["season"] == "post-monsoon").astype(float)
    cols = ["heatwave", "wind", "speed_kmh", "abs_lat", "bob", "pre_m", "post_m"]
    d = d.dropna(subset=cols + [col]).reset_index(drop=True)
    X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
    y = d[col].to_numpy(float)
    b = np.linalg.lstsq(X, y, rcond=None)[0][1]
    draws = np.array([np.linalg.lstsq(X[ii], y[ii], rcond=None)[0][1]
                      for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    lo, hi = _ci(draws)
    return {"effect": float(b), "lo": lo, "hi": hi, "p": pvalue(draws), "points": int(len(d))}


def share_test(flags: np.ndarray, sid: np.ndarray, null: float = 0.5, n_boot: int = N_BOOT,
               seed: int = SEED) -> dict:
    flags = np.asarray(flags, float)
    draws = np.array([flags[ii].mean() for ii in storm_draws(sid, n_boot, seed)])
    lo, hi = _ci(draws)
    p = 2 * min((draws <= null).mean(), (draws >= null).mean())
    return {"effect": float(flags.mean()), "lo": lo, "hi": hi, "p": float(min(1.0, max(p, 1 / n_boot))),
            "points": int(flags.size), "storms": int(np.unique(sid).size)}


def km_median(times: np.ndarray, events: np.ndarray) -> float:
    """Kaplan-Meier median time (NaN if survival never falls to 0.5)."""
    times, events = np.asarray(times, float), np.asarray(events, bool)
    s = 1.0
    for t in np.unique(times[events]):
        at_risk = (times >= t).sum()
        d = ((times == t) & events).sum()
        s *= 1 - d / at_risk
        if s <= 0.5:
            return float(t)
    return float("nan")


def recovery(d: pd.DataFrame, tag: str = "q2") -> pd.DataFrame:
    """Days from D0 to the first valid post period with Q >= Q_pre, among points relieved at their first valid
    post period; censored at the last post period on record."""
    rows = []
    for r in d.itertuples():
        qpre = getattr(r, f"Q_pre_{tag}")
        if not np.isfinite(qpre):
            continue
        seq = [(getattr(r, f"Q_post{i}_{tag}", np.nan), getattr(r, f"post{i}_day_{tag}", np.nan))
               for i in range(1, N_POST + 1)]
        valid = [(q, t) for q, t in seq if np.isfinite(q)]
        if not valid or valid[0][0] >= qpre:
            continue
        hit = next(((q, t) for q, t in valid[1:] if q >= qpre), None)
        last = max(t for _, t in seq if np.isfinite(t))
        rows.append({"sid": r.sid, "point": getattr(r, "point", None), "heatwave": r.heatwave,
                     "days": hit[1] if hit else last, "event": hit is not None})
    return pd.DataFrame(rows)


def h3(d: pd.DataFrame, tag: str = "q2", n_boot: int = N_BOOT) -> dict:
    e = d[np.isfinite(d[f"Q_pre_{tag}"]) & np.isfinite(d[f"Q_post1_{tag}"]) & np.isfinite(d[f"Q_post2_{tag}"])]
    e = e[e[f"Q_post1_{tag}"] < e[f"Q_pre_{tag}"]]
    still = (e[f"Q_post2_{tag}"] < e[f"Q_pre_{tag}"]).to_numpy(float)
    out = share_test(still, e["sid"].to_numpy(), 0.5, n_boot) if len(e) else {"effect": np.nan}
    rec = recovery(d, tag)
    out["recovery"] = {}
    for name, sub in (("all", rec), ("heatwave", rec[rec["heatwave"] == 1]), ("normal", rec[rec["heatwave"] == 0])):
        out["recovery"][name] = {"points": int(len(sub)), "recovered": int(sub["event"].sum()) if len(sub) else 0,
                                 "km_median_days": km_median(sub["days"], sub["event"]) if len(sub) else np.nan}
    return out


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5:
        return np.nan
    ra, rb = pd.Series(a[ok]).rank().to_numpy(), pd.Series(b[ok]).rank().to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def spearman_test(d: pd.DataFrame, x: str, y: str, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    d = d.dropna(subset=[x, y]).reset_index(drop=True)
    if len(d) < 10:
        return {"rho": np.nan, "points": int(len(d))}
    a, b = d[x].to_numpy(float), d[y].to_numpy(float)
    draws = np.array([spearman(a[ii], b[ii]) for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    lo, hi = _ci(draws)
    return {"rho": spearman(a, b), "lo": lo, "hi": hi, "points": int(len(d)), "storms": int(d["sid"].nunique())}


def transitions(d: pd.DataFrame) -> dict:
    out = {}
    for name, sub in (("heatwave", d[d["heatwave"] == 1]), ("normal", d[d["heatwave"] == 0])):
        sub = sub[(sub["regime_pre"] >= 0) & (sub["regime_post"] >= 0)]
        m = np.zeros((4, 4), int)
        for a, b in zip(sub["regime_pre"], sub["regime_post"]):
            m[a, b] += 1
        out[name] = {"counts": m.tolist(), "points": int(len(sub))}
    return out


# ---------------------------------------------------------------- run

def analyse(d: pd.DataFrame, n_boot: int = N_BOOT) -> dict:
    res: dict = {"counts": {"points": int(len(d)), "storms": int(d["sid"].nunique()),
                            "heatwave_points": int((d["heatwave"] == 1).sum()),
                            "normal_points": int((d["heatwave"] == 0).sum()),
                            "with_Q_pre": int(d["Q_pre_q2"].notna().sum()),
                            "with_dQ": int(d["dQ_q2"].notna().sum()),
                            "with_control": int(d["dQ_q2_control"].notna().sum())}}
    for tag in ("q2", "q3"):
        r: dict = {}
        r["h1"] = {c: diff_test(d, f"{c}_pre_{tag}", n_boot) for c in ("Q", "lnD", "lnS")}
        r["h1_adjusted_lnS"] = adjusted(d, f"lnS_pre_{tag}", n_boot)
        e = d.copy()
        for c in ("dQ", "dlnD", "dlnS"):
            e[f"{c}_excess"] = e[f"{c}_{tag}"] - e[f"{c}_{tag}_control"]
        e = e[e["heatwave"].isin([0, 1])]
        r["storm_change"] = {c: mean_test(e, f"{c}_{tag}", n_boot) for c in ("dQ", "dlnD", "dlnS")}
        r["control_change"] = {c: mean_test(e, f"{c}_{tag}_control", n_boot) for c in ("dQ", "dlnD", "dlnS")}
        r["h2a"] = {c: mean_test(e, f"{c}_excess", n_boot) for c in ("dQ", "dlnD", "dlnS")}
        r["h2b"] = {c: diff_test(e, f"{c}_excess", n_boot) for c in ("dQ", "dlnD", "dlnS")}
        r["h2b_adjusted"] = adjusted(e, "dQ_excess", n_boot)
        r["h3"] = h3(d, tag, n_boot)
        pv = {"H1-S": r["h1"]["lnS"]["p"], "H2a": r["h2a"]["dQ"]["p"], "H2b": r["h2b"]["dQ"]["p"],
              "H3": r["h3"].get("p", 1.0)}
        adj = holm(pv)
        sign_ok = {"H1-S": r["h1"]["lnS"]["hi"] < 0, "H2a": r["h2a"]["dQ"]["hi"] < 0,
                   "H2b": r["h2b"]["dQ"]["hi"] < 0, "H3": r["h3"].get("lo", 0) > 0.5}
        r["confirmatory"] = {k: {"p": pv[k], "p_holm": adj[k], "passes": bool(sign_ok[k] and adj[k] < 0.05)}
                             for k in pv}
        res[tag] = r
    # H4 (exploratory) and transitions, Q10 = 2
    h4 = {}
    for g in GROUPS:
        d[f"rec_change_{g}"] = d[f"rec_{g}_nosst"] - d[f"recpre_{g}_nosst"]
        for y in ("dQ_q2", "dlnS_q2"):
            h4[f"{g} VIIRS record vs {y}"] = spearman_test(d, f"rec_change_{g}", y, n_boot)
            h4[f"{g} PACE MOANA vs {y}"] = spearman_test(d, f"d_{g}", y, n_boot)
    res["h4"] = h4
    res["transitions"] = transitions(d)
    e = d[d["heatwave"].isin([0, 1])].copy()
    e["bad_post"] = np.where(e["regime_post"] >= 0, e["regime_post"].isin([2, 3]).astype(float), np.nan)
    e["bad_excess"] = e["bad_post"] - e["bad_post_control"]
    res["bad_post"] = {"storm": mean_test(e, "bad_post", n_boot), "control": mean_test(e, "bad_post_control", n_boot),
                       "storm_minus_control": mean_test(e, "bad_excess", n_boot),
                       "heatwave_minus_normal": diff_test(e, "bad_excess", n_boot)}
    return res


def run(n_boot: int = N_BOOT, rebuild: bool = True) -> dict:
    cfg = load_config()
    path = OUT / "points.parquet"
    d = build(cfg) if rebuild or not path.exists() else pd.read_parquet(path)
    res = analyse(d, n_boot)
    (OUT / "storms_results.json").write_text(json.dumps(res, indent=2, default=float))
    return res


# ---------------------------------------------------------------- report

def _e(x: dict, d: int = 3, scale: float = 1.0) -> str:
    return f"{scale * x['effect']:+.{d}f} [{scale * x['lo']:+.{d}f}, {scale * x['hi']:+.{d}f}]"


def report(res: dict, path: Path = Path("docs/reports/stress_storms.md")) -> Path:
    from picopast.meta import PROJECT_TITLE

    r, r3, c = res["q2"], res["q3"], res["counts"]
    conf = r["confirmatory"]
    lines = ["# Storms, marine heatwaves and ecosystem energy stress (WP3)", "", f"*{PROJECT_TITLE}*", "",
             f"Generated {date.today().isoformat()} by `picopast stress-storms`. Rules: "
             "`docs/stress_index_preregistration.md`, section 4 (committed before any value here was computed).", "",
             "Hypothesised ecosystem energy stress, not a measured effect on animals. Associations, not causes. "
             "Demand is built from SST and heatwaves are defined from SST, so the demand rows are partly true by "
             "construction; supply and the net change carry the information.", "",
             f"Sample: {c['points']} primary storm points ({c['storms']} storms, North Indian Ocean 2012-2026); "
             f"{c['heatwave_points']} heatwave and {c['normal_points']} normal points. Valid pre-storm squeeze: "
             f"{c['with_Q_pre']}; valid change: {c['with_dQ']}; with a no-storm control: {c['with_control']}. "
             "Intervals: 95%, storms resampled. Units: natural log (Q10 = 2 unless stated).", "",
             "## Confirmatory tests (Holm across four)", "",
             "| test | statistic | estimate [95%] | Holm p | passes (Q10 = 2) | passes (Q10 = 3) |",
             "| --- | --- | --- | --- | --- | --- |",
             f"| H1-S | pre-storm ln S, heatwave minus normal (< 0) | {_e(r['h1']['lnS'])} | "
             f"{conf['H1-S']['p_holm']:.3f} | {'yes' if conf['H1-S']['passes'] else 'no'} | "
             f"{'yes' if r3['confirmatory']['H1-S']['passes'] else 'no'} |",
             f"| H2a | storm minus control change in Q (< 0) | {_e(r['h2a']['dQ'])} | "
             f"{conf['H2a']['p_holm']:.3f} | {'yes' if conf['H2a']['passes'] else 'no'} | "
             f"{'yes' if r3['confirmatory']['H2a']['passes'] else 'no'} |",
             f"| H2b | that change, heatwave minus normal (< 0) | {_e(r['h2b']['dQ'])} | "
             f"{conf['H2b']['p_holm']:.3f} | {'yes' if conf['H2b']['passes'] else 'no'} | "
             f"{'yes' if r3['confirmatory']['H2b']['passes'] else 'no'} |",
             f"| H3 | share of relieved points still relieved at post2 (> 0.5) | {_e(r['h3'], 2)} | "
             f"{conf['H3']['p_holm']:.3f} | {'yes' if conf['H3']['passes'] else 'no'} | "
             f"{'yes' if r3['confirmatory']['H3']['passes'] else 'no'} |", "",
             "## H1: the pre-storm state", "",
             "| | heatwave | normal | heatwave minus normal |", "| --- | --- | --- | --- |"]
    for k, lab in (("Q", "squeeze Q"), ("lnD", "demand ln D (by construction)"), ("lnS", "supply ln S")):
        x = r["h1"][k]
        lines.append(f"| {lab} | {x['heatwave_mean']:+.3f} | {x['normal_mean']:+.3f} | {_e(x)} |")
    a = r["h1_adjusted_lnS"]
    lines += ["", f"Adjusted for wind, speed, |lat|, basin and season, ln S heatwave minus normal: {_e(a)}.", "",
              "## H2: change after the storm (post minus pre)", "",
              "| component | storm | no-storm control | storm minus control (H2a) | heatwave minus normal (H2b) |",
              "| --- | --- | --- | --- | --- |"]
    for k, lab in (("dQ", "squeeze Q"), ("dlnD", "demand ln D"), ("dlnS", "supply ln S")):
        lines.append(f"| {lab} | {_e(r['storm_change'][k])} | {_e(r['control_change'][k])} | {_e(r['h2a'][k])} | "
                     f"{_e(r['h2b'][k])} |")
    lines += ["", f"Adjusted H2b (squeeze): {_e(r['h2b_adjusted'])}. The supply row's chlorophyll half restates the "
              "storm table's bloom; it is not a new test of the final heatwave-bloom verdict, which stands.", "",
              "## H3: how long the relief lasts", ""]
    rec = r["h3"]["recovery"]
    lines += [f"- Relieved at post1 and still relieved at post2: {100 * r['h3']['effect']:.0f}% "
              f"[{100 * r['h3']['lo']:.0f}%, {100 * r['h3']['hi']:.0f}%] of {r['h3']['points']} points.",
              "- Recovery time (days from D0 to the first valid period with Q back to its pre-storm value; "
              "Kaplan-Meier median):"]
    for k in ("all", "heatwave", "normal"):
        v = rec[k]
        med = "not reached" if not np.isfinite(v["km_median_days"]) else f"{v['km_median_days']:.0f} days"
        lines.append(f"  - {k}: {med} ({v['recovered']} of {v['points']} recovered within the window).")
    lines += ["", "Reading (written after the run, not a test): heatwave points start from a raised squeeze, so a "
              "return to that pre-storm level is not expected once the heatwave has ended. The longer recovery over "
              "heatwaves is descriptive only."]
    lines += ["", "## Regime transitions (descriptive, primary thresholds)", ""]
    for name, t in res["transitions"].items():
        lines += [f"**{name}** ({t['points']} points; rows pre-storm, columns post-storm)", "",
                  "| pre \\ post | " + " | ".join(stress.REGIMES) + " |", "| --- " * 5 + "|"]
        for i, row in enumerate(t["counts"]):
            lines.append(f"| {stress.REGIMES[i]} | " + " | ".join(str(x) for x in row) + " |")
        lines.append("")
    b = res["bad_post"]
    lines += [f"Share of points demand-stressed or squeezed after the storm: storm {_e(b['storm'], 2)}, control "
              f"{_e(b['control'], 2)}, storm minus control {_e(b['storm_minus_control'], 2)}; heatwave minus normal "
              f"{_e(b['heatwave_minus_normal'], 2)}.", "",
              "Reading (written after the run, not a test): points selected as squeezed or demand-stressed before "
              "the storm tend to leave those states anyway (regression to the mean, and heatwaves end). The control "
              "column, from the same discs and calendar periods with the same heatwave class, carries part of that; "
              "the transitions are descriptive.", "",
              "## H4 (exploratory): groups", "", "| record | Spearman ρ [95%] | points |", "| --- | --- | --- |"]
    for k, v in res["h4"].items():
        g = k.split()[0]
        label = k.replace(g, GROUPS[g], 1)
        if np.isfinite(v.get("rho", np.nan)):
            lines.append(f"| {label} | {v['rho']:+.2f} [{v['lo']:+.2f}, {v['hi']:+.2f}] | {v['points']} |")
        else:
            lines.append(f"| {label} | too few | {v['points']} |")
    lines += ["", "Tier labels are binding: only picoeukaryotes are a relative index.", "",
              "Reading (written after the run): the VIIRS group records are computed from the same VIIRS reflectances "
              "as chlorophyll-a, so their correlation with the supply change is partly shared input, not independent "
              "evidence. The PACE MOANA rows are independent of VIIRS but cover only the storms since 2024."]
    path.write_text("\n".join(lines) + "\n")
    return path


def main(n_boot: int = N_BOOT) -> Path:
    return report(run(n_boot))
