"""WP6: the headline results table, built only from the score files the analyses wrote (no number typed by hand).

``picopast headline`` writes ``results/headline_table.md`` and ``results/headline_table.csv``.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config, load_config

NAMES = {"peuk": "picoeukaryotes", "syn": "Synechococcus", "pro": "Prochlorococcus"}
#: Binding tier labels, from the pre-registered trust gate, check C, Route D and check E (see each report).
TIER_ROUTE_A = {"peuk": "relative index", "syn": "EXPLORATORY", "pro": "EXPLORATORY"}
TIER_ROUTE_D = {"syn": "relative index (Route D) *", "pro": "EXPLORATORY (failed check E)"}


def _v(df, group, split, model, col):
    r = df[(df["group"] == group) & (df["split"] == split) & (df["model"] == model)]
    return float(r[col].iloc[0]) if len(r) and np.isfinite(r[col].iloc[0]) else np.nan


def rows(cfg: Config) -> pd.DataFrame:
    interim = cfg.path("interim")
    out = []
    for sensor, label in (("snpp", "SNPP"), ("noaa20", "NOAA-20")):
        v = pd.read_csv(interim / "reconstruct" / f"validation_{sensor}_operational.csv")
        for g in NAMES:
            for model, name in (("clim", "seasonal climatology (baseline)"), ("ridge", "ridge (baseline)"),
                                ("A", "Route A (LightGBM)")):
                if sensor == "noaa20" and model != "A":
                    continue
                out.append({"group": g, "route": f"{name}, real VIIRS {label}", "kind": "product" if model == "A"
                            else "baseline",
                            "spatial_skill": _v(v, g, "spatial", model, "skill"),
                            "temporal_skill": _v(v, g, "temporal", model, "skill"),
                            "spatial_rho": _v(v, g, "spatial", model, "spearman"),
                            "temporal_rho": _v(v, g, "temporal", model, "spearman"),
                            "coverage_spatial": _v(v, g, "spatial", model, "coverage_90"),
                            "coverage_temporal": _v(v, g, "temporal", model, "coverage_90"),
                            "tier": TIER_ROUTE_A[g] if model == "A" else ""})
    h = json.loads((interim / "harmonise" / "results.json").read_text())
    for g in NAMES:
        S = h["groups"][g]["scores"]
        best = max(("V1", "V2", "V3"), key=lambda k: S["spatial"][k]["skill"])
        out.append({"group": g, "route": f"two-stage: harmonised ({'H' + best[1]}) + virtual-band model, real SNPP",
                    "kind": "failed gate (WP1)",
                    "spatial_skill": S["spatial"][best]["skill"], "temporal_skill": S["temporal"][best]["skill"],
                    "spatial_rho": S["spatial"][best]["spearman"], "temporal_rho": S["temporal"][best]["spearman"],
                    "coverage_spatial": S["spatial"][best].get("coverage_90", np.nan),
                    "coverage_temporal": S["temporal"][best].get("coverage_90", np.nan), "tier": "not used"})
    q = pd.read_csv(interim / "rq2" / "scores.csv")
    q = q[q["model"] == "LightGBM"]
    for g in NAMES:
        for inputs, name in (("full PACE spectrum", "ceiling: full PACE spectrum (not a product)"),
                             ("virtual VIIRS (5 bands)", "ceiling: VIIRS bands simulated from PACE (not a product)")):
            r = q[(q["group"] == g) & (q["inputs"] == inputs)].set_index("split")
            out.append({"group": g, "route": name, "kind": "upper bound",
                        "spatial_skill": float(r.loc["spatial", "skill"]), "temporal_skill": float(r.loc["temporal", "skill"]),
                        "spatial_rho": float(r.loc["spatial", "spearman"]),
                        "temporal_rho": float(r.loc["temporal", "spearman"]),
                        "coverage_spatial": np.nan, "coverage_temporal": np.nan, "tier": ""})
    return pd.DataFrame(out)


def ship_rows(cfg: Config) -> pd.DataFrame:
    """Check C: Spearman rho against 1991-2005 Indian Ocean ship counts (the only test against cell counts)."""
    r = json.loads((cfg.path("interim") / "route_d" / "results.json").read_text())["groups"]
    out = []
    for g in NAMES:
        m, d2 = r[g]["moana_stats"], r[g]["D2"]["stats"]
        out.append({"group": g, "MOANA": f"{m['rho']:.2f} [{m['lo']:.2f}, {m['hi']:.2f}]",
                    "MOANA verdict": r[g]["moana_verdict"],
                    "Route D (D2)": f"{d2['rho']:.2f} [{d2['lo']:.2f}, {d2['hi']:.2f}]",
                    "Route D verdict": r[g]["D2"]["verdict"], "stations (cruises)": f"{d2['n']} ({d2['n_clusters']})"})
    return pd.DataFrame(out)


def _f(v, pct=False):
    if v is None or not np.isfinite(v):
        return "–"
    return f"{100 * v:.0f}%" if pct else f"{v:.2f}"


def write(cfg: Config) -> Path:
    t, s = rows(cfg), ship_rows(cfg)
    out = Path("results")
    out.mkdir(exist_ok=True)
    t.to_csv(out / "headline_table.csv", index=False)
    L = ["# PicoPast headline results", "",
         f"Built {date.today()} by `picopast headline` from the analyses' own score files "
         "(`data/interim/reconstruct/validation_*.csv`, `data/interim/harmonise/results.json`, "
         "`data/interim/rq2/scores.csv`, `data/interim/route_d/results.json`). No number here is typed by hand.", "",
         "**What the numbers mean.** Skill = 1 − RMSE_model / RMSE_seasonal climatology on held-out data (0 = no "
         "better than the climatology). Spatial: 2° blocks in 5 folds; temporal: the last 6 months of the PACE era. "
         "ρ = Spearman. 90% coverage: share of held-out values inside the 5–95% interval (target 85–95%). Targets are "
         "MOANA estimates, so these scores say how well MOANA is reproduced, not how true MOANA is.", ""]
    for g, name in NAMES.items():
        L += [f"## {name}", "",
              "| route | kind | spatial skill | temporal skill | ρ (spatial / temporal) | 90% coverage (spatial / "
              "temporal) | tier |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in t[t["group"] == g].itertuples():
            L.append(f"| {r.route} | {r.kind} | {_f(r.spatial_skill)} | {_f(r.temporal_skill)} | "
                     f"{_f(r.spatial_rho)} / {_f(r.temporal_rho)} | {_f(r.coverage_spatial, True)} / "
                     f"{_f(r.coverage_temporal, True)} | {r.tier} |")
        L.append("")
    L += ["## Against real cell counts (check C: 1991–2005 Indian Ocean ship stations, same-month pattern)", "",
          "| group | MOANA ρ [95%] | MOANA verdict | Route D ρ [95%] | Route D verdict | stations (cruises) |",
          "| --- | --- | --- | --- | --- | --- |"]
    for r in s.itertuples(index=False):
        L.append("| " + " | ".join(str(x) for x in (NAMES[r[0]],) + tuple(r[1:])) + " |")
    L += ["", "Tiers come from the pre-registered tests: trust gate, check C, Route D and check E. "
          "* Synechococcus's Route D record holds \"relative index (Route D)\" under the Route D rule "
          "(check E could not score it: zeaxanthin is shared with Prochlorococcus). The team must confirm whether "
          "this label stands; see `docs/open_items.md`.", ""]
    path = out / "headline_table.md"
    path.write_text("\n".join(L))
    return path


def main() -> Path:
    return write(load_config("config/picopast.yaml"))
