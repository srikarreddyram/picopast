"""WP5.1: cloud selection bias in post-storm chlorophyll.

Rules: ``docs/cloud_bias_preregistration.md`` (committed 2026-12-22 before any value here was computed).
Q1 measures who loses a usable bloom to cloud; Q2 reruns final-test T1 with a relaxed window (pre searched back up to
3 periods, post = mean of valid values among the first 3 periods). The final verdict stands by its own rule.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import final_test, storms
from picopast.config import Config, load_config
from picopast.storms_analysis import storm_draws

N_BOOT = 2000
SEED = 0
MAX_BACK = 3
N_POST = 3
OUT = Path("data/interim/stress")


# ---------------------------------------------------------------- windows

def windows(starts: pd.DatetimeIndex, ends: pd.DatetimeIndex, d0: pd.Timestamp, max_back: int = MAX_BACK,
            n_post: int = N_POST) -> tuple[list[int], list[int]]:
    """Candidate pre periods (latest first, ending on or before D0 - 2, at most max_back) and the first n_post
    periods starting on or after D0 + 1."""
    pre = np.flatnonzero(ends <= d0 - pd.Timedelta(days=2))[::-1][:max_back]
    post = np.flatnonzero(starts >= d0 + pd.Timedelta(days=1))[:n_post]
    return [int(k) for k in pre], [int(k) for k in post]


def combine(pre_vals: list[float], post_vals: list[float]) -> float:
    """Bloom from candidate values: the first valid pre value, the mean of the valid post values."""
    pre = next((v for v in pre_vals if np.isfinite(v)), np.nan)
    good = [v for v in post_vals if np.isfinite(v)]
    return float(np.mean(good) - pre) if good and np.isfinite(pre) else np.nan


def relaxed_bloom(cfg: Config, pts: pd.DataFrame, product: str, max_back: int = MAX_BACK,
                  n_post: int = N_POST) -> pd.Series:
    """Relaxed-window bloom (150 km, log10 anomaly) per row of ``pts``, indexed like ``pts``."""
    lat, lon, offshore = storms.analysis_grid(cfg, product)
    periods = storms.chl_periods(cfg, product)
    clim = storms.chl_climatology(cfg, periods, offshore, "chl_slot_climatology.nc" if product == "viirs_snpp_chl"
                                  else f"chl_slot_climatology_{product}.nc")
    starts, ends = pd.DatetimeIndex(periods["start"]), pd.DatetimeIndex(periods["end"])
    pts = pts.assign(_row=np.arange(len(pts)))
    keyed = pts.assign(point=pts["_row"])
    idx = storms._disc_flat(lat, lon, keyed, offshore, (storms.R_KM,))
    needs: dict = {}
    plan = {}
    for p in keyed.itertuples():
        pre, post = windows(starts, ends, p.d0, max_back, n_post)
        plan[p.point] = (pre, post)
        for k in pre + post:
            needs.setdefault(k, []).append((p.point, storms.R_KM, k))

    def fields():
        for k in sorted(needs):
            row = periods.iloc[k]
            with xr.open_dataset(row.path) as ds:
                x = ds["chlor_a"].values.astype(np.float32)
            with np.errstate(divide="ignore", invalid="ignore"):
                yield k, np.where((x > 0) & offshore, np.log10(x) - clim[storms.slot(row.start)], np.nan)

    vals = storms._period_values(fields(), needs, idx)
    out = []
    for p in keyed.itertuples():
        pre, post = plan[p.point]
        out.append(combine([vals.get((p.point, storms.R_KM, k), np.nan) for k in pre],
                           [vals.get((p.point, storms.R_KM, k), np.nan) for k in post]))
    return pd.Series(out, index=pts.index, name="bloom_relaxed")


# ---------------------------------------------------------------- tables

def tables(cfg_n: Config, cfg_s: Config) -> list[tuple[Config, pd.DataFrame, dict]]:
    """(config, table, {era or None: product}) for the three storm tables of the final test."""
    n = cfg_n.path("interim") / "storms"
    s = cfg_s.path("interim") / "storms" / "storm_table_all.parquet"
    return [(cfg_n, pd.read_parquet(n / "storm_table.parquet"), {None: "viirs_snpp_chl"}),
            (cfg_n, pd.read_parquet(n / "storm_table_2002.parquet"), {None: "modis_aqua_chl"}),
            (cfg_s, pd.read_parquet(s), {"modis": "modis_aqua_chl", "viirs": "viirs_snpp_chl"})]


def add_relaxed(cfg: Config, table: pd.DataFrame, eras: dict, max_back: int = MAX_BACK,
                n_post: int = N_POST) -> pd.DataFrame:
    table = table.copy()
    table["bloom_relaxed"] = np.nan
    for era, product in eras.items():
        sel = table.index if era is None else table.index[table["era"] == era]
        sub = table.loc[sel]
        sub = sub[sub["primary"]]
        if len(sub):
            table.loc[sub.index, "bloom_relaxed"] = relaxed_bloom(cfg, sub, product, max_back, n_post)
    return table


def pooled(parts: list[pd.DataFrame]) -> pd.DataFrame:
    """The final test's pooled table (``final_test.pooled_table`` logic) from already-loaded parts."""
    main, rep, south = parts
    main, rep = main.assign(era="viirs"), rep.assign(era="modis")
    return final_test.pooled_from([main, rep, south])


# ---------------------------------------------------------------- Q1

def boot_diff(d: pd.DataFrame, col: str, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Mean of col, heatwave minus normal, with a storm-resampled 95% interval."""
    d = d[d["heatwave"].isin([0, 1])].reset_index(drop=True)
    y, h = d[col].to_numpy(float), d["heatwave"].to_numpy(float)

    def diff(ii):
        hh, yy = h[ii], y[ii]
        return yy[hh == 1].mean() - yy[hh == 0].mean() if (hh == 1).any() and (hh == 0).any() else np.nan

    est = diff(np.arange(len(d)))
    draws = np.array([diff(ii) for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    draws = draws[np.isfinite(draws)]
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"effect": float(est), "lo": float(lo), "hi": float(hi), "p": final_test.pvalue(draws),
            "share_heatwave": float(y[h == 1].mean()), "share_normal": float(y[h == 0].mean()),
            "points": int(len(d)), "storms": int(d["sid"].nunique())}


def lpm(d: pd.DataFrame, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Linear probability model of missingness; heatwave coefficient with a storm-resampled 95% interval."""
    d = d[d["heatwave"].isin([0, 1])].copy()
    d["post_monsoon"] = (d["season"] == "post-monsoon").astype(float)
    d["pre_monsoon"] = (d["season"] == "pre-monsoon").astype(float)
    cols = ["heatwave", "wind", "speed_kmh", "abs_lat", "south", "era_modis", "post_monsoon", "pre_monsoon"]
    d = d.dropna(subset=cols + ["missing"]).reset_index(drop=True)
    X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
    y = d["missing"].to_numpy(float)
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    draws = np.array([np.linalg.lstsq(X[ii], y[ii], rcond=None)[0][1]
                      for ii in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return {"heatwave": float(beta[1]), "lo": float(lo), "hi": float(hi), "p": final_test.pvalue(draws),
            "points": int(len(d)), "storms": int(d["sid"].nunique())}


def shares(d: pd.DataFrame) -> dict:
    d = d[d["heatwave"].isin([0, 1])].copy()
    d["wind_band"] = np.where(d["wind"] >= 64, ">= 64 kt", "34-63 kt")
    d["hw"] = np.where(d["heatwave"] == 1, "heatwave", "normal")
    out = {}
    for col in ("hw", "wind_band", "season", "basin", "era"):
        g = d.groupby(col)["missing"].agg(["mean", "size"])
        out[col] = {str(k): {"missing": float(r["mean"]), "points": int(r["size"])} for k, r in g.iterrows()}
    return out


# ---------------------------------------------------------------- run

def t1(d: pd.DataFrame, col: str, n_boot: int) -> dict:
    s = final_test.summary(final_test.fit(d.assign(bloom=d[col]), "bloom", ["heatwave"], n_boot=n_boot),
                           "heatwave", final_test.LEVEL_T1)
    if np.isfinite(s.get("effect", np.nan)):
        s["verdict"] = final_test.t1_verdict(s["lo"], s["hi"])
    return s


def run(n_boot: int = N_BOOT, t1_boot: int = final_test.N_BOOT) -> dict:
    cfg_n, cfg_s = load_config(), load_config(final_test.SOUTH_CONFIG)
    parts, check = [], {}
    for cfg, table, eras in tables(cfg_n, cfg_s):
        parts.append(add_relaxed(cfg, table, eras))
    # Same code with the original windows must reproduce the stored bloom (a self-check, North VIIRS table).
    cfg0, table0, eras0 = tables(cfg_n, cfg_s)[0]
    same = add_relaxed(cfg0, table0, eras0, max_back=1, n_post=2)
    same = same[same["primary"]]                    # relaxed blooms are computed for primary points only
    a, b = same["bloom_relaxed"], same["bloom"]
    both = a.notna() & b.notna()
    check = {"rows_both": int(both.sum()), "rows_only_one": int((a.notna() ^ b.notna()).sum()),
             "max_abs_diff": float((a[both] - b[both]).abs().max()) if both.any() else None}
    d = pooled(parts)
    d = d[d["heatwave"].isin([0, 1])].reset_index(drop=True)
    d["missing"] = d["bloom"].isna().astype(float)
    d["missing_relaxed"] = d["bloom_relaxed"].isna().astype(float)
    res = {"self_check_original_windows": check,
           "q1": {"shares": shares(d), "diff": boot_diff(d, "missing", n_boot),
                  "adjusted": lpm(d, n_boot),
                  "diff_relaxed": boot_diff(d, "missing_relaxed", n_boot)},
           "q2": {"usable_points": {"original": int(d["bloom"].notna().sum()),
                                    "relaxed": int(d["bloom_relaxed"].notna().sum())},
                  "usable_storms": {"original": int(d.loc[d["bloom"].notna(), "sid"].nunique()),
                                    "relaxed": int(d.loc[d["bloom_relaxed"].notna(), "sid"].nunique())},
                  "t1_original": t1(d, "bloom", t1_boot), "t1_relaxed": t1(d, "bloom_relaxed", t1_boot)}}
    north = d[(d["south"] == 0) & (d["era"] == "viirs")]
    res["q2"]["north_viirs"] = {"usable_original": int(north["bloom"].notna().sum()),
                                "usable_relaxed": int(north["bloom_relaxed"].notna().sum()),
                                "t1_relaxed": t1(north, "bloom_relaxed", t1_boot)}
    for k in ("t1_original", "t1_relaxed"):
        res["q2"][k].pop("draws", None)
    res["q2"]["north_viirs"]["t1_relaxed"].pop("draws", None)
    OUT.mkdir(parents=True, exist_ok=True)
    keep = north[["sid", "point", "bloom", "bloom_relaxed"]]
    keep.to_parquet(OUT / "bloom_relaxed_north.parquet", index=False)
    (OUT / "cloud_bias.json").write_text(json.dumps(res, indent=2, default=float))
    return res


def _f(x, d=3):
    return f"{x:+.{d}f}"


def _against_final_test(t: dict, path: Path = Path("data/interim/storms/final_results.json")) -> str:
    """Does the recomputed T1 equal the final test's own?"""
    if not path.exists():
        return "is not compared here with the final test's T1 (no result file)"
    f = json.loads(path.read_text())["t1"]
    same = f["n_points"] == t["n_points"] and all(abs(f[k] - t[k]) < 5e-4 for k in ("effect", "lo", "hi"))
    return "matches the final test's T1" if same else f"differs from the final test's T1 ({_f(f['effect'])} [{_f(f['lo'])}, {_f(f['hi'])}])"


def report(res: dict, path: Path = Path("docs/reports/cloud_bias.md")) -> Path:
    q1, q2 = res["q1"], res["q2"]
    dd, adj = q1["diff"], q1["adjusted"]
    t0, tr, tn = q2["t1_original"], q2["t1_relaxed"], q2["north_viirs"]["t1_relaxed"]
    differs = dd["lo"] > 0 or dd["hi"] < 0
    lines = [
        "# Cloud selection bias in post-storm chlorophyll (WP5.1)", "",
        f"Generated {date.today().isoformat()} by `picopast cloud-bias`. Rules: "
        "`docs/cloud_bias_preregistration.md` (committed before any value here was computed). Robustness check: the "
        "final heatwave-bloom verdict stands by its own rule.", "",
        "## Q1: who loses a usable bloom", "",
        f"Pooled final-test points with heatwave class 0 or 1: {dd['points']} points, {dd['storms']} storms.", "",
        "| split | group | missing share | points |", "| --- | --- | --- | --- |"]
    for col, groups in q1["shares"].items():
        for g, v in groups.items():
            lines.append(f"| {col} | {g} | {100 * v['missing']:.0f}% | {v['points']} |")
    lines += ["",
              f"- **Missing share, heatwave minus normal:** {100 * dd['effect']:+.1f} points "
              f"[{100 * dd['lo']:+.1f}, {100 * dd['hi']:+.1f}] (95%, storms resampled). "
              f"Heatwave {100 * dd['share_heatwave']:.0f}%, normal {100 * dd['share_normal']:.0f}%.",
              f"- **Adjusted** (wind, speed, |lat|, basin, era, season): {100 * adj['heatwave']:+.1f} points "
              f"[{100 * adj['lo']:+.1f}, {100 * adj['hi']:+.1f}].",
              f"- **Reading (pre-registered):** missingness {'differs' if differs else 'does not detectably differ'} "
              "by heatwave class.", "",
              "## Q2: relaxed window (pre searched back up to 24 days; post = first three periods)", "",
              "| | usable points | usable storms | T1 heatwave effect (log10, 99%) | verdict |",
              "| --- | --- | --- | --- | --- |",
              f"| original window | {q2['usable_points']['original']} | {q2['usable_storms']['original']} | "
              f"{_f(t0['effect'])} [{_f(t0['lo'])}, {_f(t0['hi'])}] | {t0.get('verdict', '')} |",
              f"| relaxed window | {q2['usable_points']['relaxed']} | {q2['usable_storms']['relaxed']} | "
              f"{_f(tr['effect'])} [{_f(tr['lo'])}, {_f(tr['hi'])}] | {tr.get('verdict', '')} |",
              f"| relaxed, North Indian Ocean VIIRS only | {q2['north_viirs']['usable_relaxed']} | | "
              f"{_f(tn['effect'])} [{_f(tn['lo'])}, {_f(tn['hi'])}] | {tn.get('verdict', '')} |", "",
              f"- The relaxed window's missing share, heatwave minus normal: "
              f"{100 * q1['diff_relaxed']['effect']:+.1f} points [{100 * q1['diff_relaxed']['lo']:+.1f}, "
              f"{100 * q1['diff_relaxed']['hi']:+.1f}].",
              f"- **Verdict {'unchanged' if t0.get('verdict') == tr.get('verdict') else 'changed'}** under the relaxed "
              "window.",
              f"- The original-window row is recomputed with this script's pooled table and {_against_final_test(t0)}. "
              "Usable points include rows the T1 fit later drops for missing covariates.",
              f"- Self-check: this code with the original windows reproduces the stored bloom on "
              f"{res['self_check_original_windows']['rows_both']} North VIIRS primary points (largest difference "
              f"{res['self_check_original_windows']['max_abs_diff']}; rows valid in only one: "
              f"{res['self_check_original_windows']['rows_only_one']}).", "",
              "Not rerun: T4 (storm minus no-storm control), whose control uses the fixed windows."]
    path.write_text("\n".join(lines) + "\n")
    return path


def main(n_boot: int = N_BOOT) -> Path:
    return report(run(n_boot))
