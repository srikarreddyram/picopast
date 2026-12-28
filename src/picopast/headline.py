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
from picopast.habitat_report import km2, minus, num, pts, share, span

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
    own = interim / "climate" / "peuk_no_sst_snpp_validation.csv"
    if own.exists():
        v = pd.read_csv(own).set_index("split")
        out.append({"group": "peuk", "route": "Route A without sea temperature, real VIIRS SNPP: the index of the story", "kind": "product",
                    "spatial_skill": v.loc["spatial", "skill"], "temporal_skill": v.loc["temporal", "skill"],
                    "spatial_rho": v.loc["spatial", "spearman"], "temporal_rho": v.loc["temporal", "spearman"],
                    "coverage_spatial": np.nan, "coverage_temporal": np.nan, "tier": TIER_ROUTE_A["peuk"]})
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
    """Check C: Spearman rho against 1993-2005 Indian Ocean ship counts. The newer counts are in ``accuracy_lines``."""
    r = json.loads((cfg.path("interim") / "route_d" / "results.json").read_text())["groups"]
    out = []
    for g in NAMES:
        m, d2 = r[g]["moana_stats"], r[g]["D2"]["stats"]
        out.append({"group": g, "MOANA": f"{m['rho']:.2f} [{m['lo']:.2f}, {m['hi']:.2f}]",
                    "MOANA verdict": r[g]["moana_verdict"],
                    "Route D (D2)": f"{d2['rho']:.2f} [{d2['lo']:.2f}, {d2['hi']:.2f}]",
                    "Route D verdict": r[g]["D2"]["verdict"], "stations (cruises)": f"{d2['n']} ({d2['n_clusters']})"})
    return pd.DataFrame(out)


def accuracy_lines(root: Path) -> list[str]:
    """The checks of 28 December 2026: newer ship counts, more satellites, another sea, other settings. A missing file is left out."""
    from picopast import new_inputs as N

    def load(name: str) -> dict | None:
        return json.loads((root / name).read_text()) if (root / name).exists() else None

    def pc(x: dict, digits: int = 0) -> str:
        return minus(f"{100 * x['estimate']:.{digits}f}% [{100 * x['lo']:.{digits}f}, {100 * x['hi']:.{digits}f}]")

    ships, inputs, seas, settings, second = (load(f) for f in ("ship_checks_new.json", "new_inputs/results_peuk.json", "other_seas.json",
                                                               "settings/summary.json", "second_record/second_record.json"))
    L: list[str] = []
    if ships:
        L += ["## Against newer cell counts (2015–2019, in the east of the box; pre-registered)", "",
              "| counted on the ship | estimate beside it | ρ inside cruises [95%] | stations (cruises) | verdict |", "| --- | --- | --- | --- | --- |"]
        for r in ships["record"]["rows"]:
            rho = num({"estimate": r["rho"], "lo": r["lo"], "hi": r["hi"]}, 2, sign=False)
            L.append(f"| {NAMES[r['group']]} | {r['words']} | {rho} | {r['n']} ({r['n_clusters']}) | {r.get('verdict', '')} |")
        L.append("")
        far = [(name, ships[key]["groups"]["peuk"]) for name, key in (("Pacific, 2016–2018 (Tara Pacific)", "tara"), ("South China Sea, 2006–2012", "south"))
               if ships.get(key)]
        if far:
            L += ["## The colour rule against cell counts in other waters (picoeukaryotes, learned in our two seas only; pre-registered)", "",
                  "| counts | ρ, colour rule [95%] | ρ, plain chlorophyll [95%] | stations | verdict on the colour rule |", "| --- | --- | --- | --- | --- |"]
            for name, r in far:
                a, b = (num({"estimate": r["all"][k]["rho"], **r["all"][k]}, 2, sign=False) for k in ("index", "chl"))
                L.append(f"| {name} | {a} | {b} | {r['all']['index']['n']} | {r['verdict']} |")
                if "deep" in r:
                    a, b = (num({"estimate": r["deep"][k]["rho"], **r["deep"][k]}, 2, sign=False) for k in ("index", "chl"))
                    L.append(f"| … of these, where the sea is deeper than 200 m | {a} | {b} | {r['deep']['index']['n']} | not judged on its own |")
            L.append("")
    if inputs:
        L += ["## Would more satellites help? (picoeukaryotes, pre-registered: 3% lower error in both)", "",
              "| added input | error on new places lower by [95%] | error on new times lower by [95%] | reading |", "| --- | --- | --- | --- |"]
        for name, r in inputs["candidates"].items():
            if name != "present":
                cuts = [pc(r[t]["error_cut"], 1) for t in ("places", "times")]
                word = "information only" if name in N.INFORMATION_ONLY else "passes" if r["passes"] else "fails"
                L.append(f"| {N.NAMES[name].lstrip('+ ')} | {cuts[0]} | {cuts[1]} | {word} |")
        L.append("")
    if second and second["chosen"]:
        a, b = second["tests"]["present"], second["tests"]["second"]
        L += ["## Does the story hold on a record made with more satellites? (pre-registered)", "",
              "| question | record of the story [95%] | second record [95%] | same answer |", "| --- | --- | --- | --- |"]
        for q, words in (("Q1", "heatwave water against normal water, points of area"), ("Q2", "after a cyclone, over normal water, points"),
                         ("Q3", "after a cyclone, over heatwave water, points"), ("Q4", "share of the loss that cyclones give back")):
            x, y = (pc(r[q]) if q == "Q4" else pc(r[q]).replace("%", "") for r in (a, b))
            L.append(f"| {words} | {x} | {y} | {'yes' if a['verdicts'][q]['reading'] == b['verdicts'][q]['reading'] else 'no'} |")
        L.append("")
    if seas:
        L += ["## Does the index work in another sea? (against PACE, months it never saw; pre-registered)", "",
              "| sea | ρ [95%] | right side of the middle [95%] | that sea's own season | carries over |", "| --- | --- | --- | --- | --- |"]
        for name, x in seas["scores"]["as it is"].items():
            L.append(f"| {name} | {num(x['rho'], 2, sign=False)} | {pc(x['right'])} | {100 * x['season_right']:.0f}% | {'yes' if x['carries_over'] else 'no'} |")
        L.append("")
    if settings:
        order, final = settings["ranking"], settings["final"]
        best = final["best"]
        L += ["## Are the settings right? (pre-registered)", "",
              f"{len(order) - 1} alternatives to the record's model. Best: {best}, average error {100 * (1 - order[best]):.1f}% lower in the comparison. "
              + ("" if best == "present settings" else "On data kept aside it " + ("passes the rule." if final["replaces"] else
                                                                                   "does not pass the rule, so the settings stay.")), ""]
    return L


def _f(v, pct=False):
    if v is None or not np.isfinite(v):
        return "–"
    return f"{100 * v:.0f}%" if pct else f"{v:.2f}"


STRESS = Path("data/interim/stress")
HYP = {"H1-S": "pre-storm supply ln S, heatwave minus normal (< 0)",
       "H2a": "storm minus no-storm control change in the squeeze Q (< 0)",
       "H2b": "that change, heatwave minus normal (< 0)",
       "H3": "share of relieved points still relieved one period later (> 0.5)"}


def _ci(x: dict, key: str = "effect", d: int = 3) -> str:
    vals = [x.get(k) for k in (key, "lo", "hi")]
    if any(v is None or not np.isfinite(v) for v in vals):
        return "–"
    return minus(f"{vals[0]:+.{d}f} [{vals[1]:+.{d}f}, {vals[2]:+.{d}f}]")


def stress_lines(stress_dir: Path = STRESS) -> list[str]:
    """Headline rows for the storm and stress results (WP3, WP4, the final bloom test); empty if not run."""
    def load(n):
        p = stress_dir / n
        return json.loads(p.read_text()) if p.exists() else None

    sr, mr, cb = load("storms_results.json"), load("model_results.json"), load("cloud_bias.json")
    L: list[str] = []
    if sr:
        r2, r3 = sr["q2"], sr["q3"]
        est = {"H1-S": r2["h1"]["lnS"], "H2a": r2["h2a"]["dQ"], "H2b": r2["h2b"]["dQ"], "H3": r2["h3"]}
        L += ["## Storms, marine heatwaves and hypothesised ecosystem energy stress (WP3, pre-registered)", "",
              f"{sr['counts']['points']} storm points, {sr['counts']['storms']} storms, North Indian Ocean "
              "2012-2026. 95% intervals resample storms; Holm across the four tests. Natural log units.", "",
              "| test | statistic | estimate [95%] (Q10 = 2) | Holm p | passes (Q10 = 2 / 3) |",
              "| --- | --- | --- | --- | --- |"]
        for h, text in HYP.items():
            c2, c3 = r2["confirmatory"][h], r3["confirmatory"][h]
            L.append(f"| {h} | {text} | {_ci(est[h], d=2 if h == 'H3' else 3)} | {c2['p_holm']:.3f} | "
                     f"{'yes' if c2['passes'] else 'no'} / {'yes' if c3['passes'] else 'no'} |")
        L.append("")
    if mr:
        p = mr["primary"]
        L += [f"## Predicting the post-storm squeeze (WP4): gate {'PASSED' if p['gate']['passes'] else 'FAILED'}",
              "", "Held-out RMSE of Q_post (lower is better) and skill = 1 - RMSE_model / RMSE_baseline.", "",
              "| validation | points / storms | climatology | persistence | ridge | LightGBM | LightGBM vs "
              "climatology | LightGBM vs persistence |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for name, key in (("temporal (primary)", "temporal"), ("leave one storm out", "leave_one_storm_out")):
            t = p[key]
            L.append(f"| {name} | {t['n_points']} / {t['n_storms']} | {t['rmse']['climatology']:.3f} | "
                     f"{t['rmse']['persistence']:.3f} | {t['rmse']['ridge']:.3f} | {t['rmse']['lgbm']:.3f} | "
                     f"{_ci(t['skill']['lgbm vs climatology'], 'skill', 2)} | "
                     f"{_ci(t['skill']['lgbm vs persistence'], 'skill', 2)} |")
        L.append("")
    if cb:
        t1 = cb["q2"]["t1_original"]
        L += ["## Heatwave effect on the post-cyclone bloom (final, pre-registered; not reopened)", "",
              f"Heatwave minus normal storm bloom: {_ci(t1)} log10 chlorophyll-a, {t1['n_storms']} storms: no "
              "meaningful effect.", ""]
    return L


HABITAT, ENDS = Path("data/interim/habitat"), Path("data/interim/heatwave_end")
ZONE_TESTS = {"Q1": "hospitable water before any storm, heatwave minus normal (points)",
              "Q2": "change after a cyclone over normal water, against no cyclone (points)",
              "Q3": "change after a cyclone over heatwave water, against no cyclone (points)",
              "Q4": "share of what heatwaves take that cyclones give back"}


def habitat_lines(habitat: Path = HABITAT, ends: Path = ENDS) -> list[str]:
    """Hospitable water: the four tests, the balance, reach since 1982 and the forecast; empty where not run."""
    def load(p):
        return json.loads(p.read_text()) if p.exists() else None

    zone, fc = load(habitat / "comparison.json"), load(habitat / "forecast.json")
    hist, we = load(habitat / "reach_history.json"), load(ends / "results.json")
    L: list[str] = []
    if zone:
        m, v, q = zone["main"], zone["verdicts"], zone["main"]["Q4"]
        L += ["## Hospitable water: what heatwaves take and cyclones give back (pre-registered)", "",
              "Hospitable: the picoeukaryote relative index is above its sea's 2012–2019 median. Points are percentage "
              "points of area. 95% intervals resample whole years; Holm across the four tests.", "",
              "| test | statistic | estimate [95%] | Holm p | reading |", "| --- | --- | --- | --- | --- |"]
        L += [f"| {k} | {text} | {num(m[k], 2, sign=False) if k == 'Q4' else pts(m[k])} | {v[k]['holm_p']:.3f} | "
              f"{v[k]['reading']} |" for k, text in ZONE_TESTS.items()]
        L += ["", "| the balance | heatwaves | cyclones |", "| --- | --- | --- |",
              f"| strength where it happens (points) | {pts(q['strength']['heatwave'])} | "
              f"{pts(q['strength']['cyclone'])} |",
              f"| reach: share of the study waters on an average day | {share(q['reach']['heatwave'], 1)} | "
              f"{share(q['reach']['cyclone'], 1)} |",
              f"| hospitable water on an average day (km²) | −{km2(q['loss']['estimate'])} | "
              f"+{km2(q['gain']['estimate'])} |", ""]
    if hist:
        L += ["Reach since 1982, all sea in the box north of 5°N (descriptive, post-hoc):", "",
              "| years | in a heatwave | within 64 days of a cyclone | heatwaves ÷ cyclones |", "| --- | --- | --- | --- |"]
        L += [f"| {span(b)} | {share(b['heatwave'], 1)} | {share(b['cyclone'], 1)} | {num(b['times'], 1, sign=False)} |"
              for b in hist["sea"]["blocks"]] + [""]
    if we:
        L += ["## Do storms end heatwaves? 1982–2026 (pre-registered)", "",
              "| region | ending rate under a storm ÷ elsewhere | share of all endings due to storms |",
              "| --- | --- | --- |"]
        for key, name in (("north", "North Indian Ocean"), ("pooled", "whole Indian Ocean")):
            r = {k: {"estimate": x["value"], "lo": x["lo"], "hi": x["hi"]}
                 for k, x in we["W1"]["primary"][key]["all"].items()}
            L.append(f"| {name} | {num(r['hr'], 1, sign=False)} | {share(r['share'], 1)} |")
        L.append("")
    if fc:
        L += ["## Forecast of hospitable water (pre-registered gates)", "",
              f"Trained on 2012–2019, scored once on 2020–2026: {fc['h1']['test_rows']:,} cell-periods. Brier skill: 0 = no "
              "better than the rule.", "",
              "| forecast for | cells right | season alone | stays as it was | skill over season | skill over stays | "
              "F1: usable | F2: ocean state helps |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for k, name in (("h1", "next 8 days"), ("h2", "days 9 to 16")):
            r = fc[k]
            right = [f"{100 * r['levels'][n]['right']['estimate']:.1f}%" for n in ("full model", "climatology", "persistence")]
            L.append(f"| {name} | {' | '.join(right)} | {num(r['versus']['climatology']['brier_skill'])} | "
                     f"{num(r['versus']['persistence']['brier_skill'])} | {'passes' if r['gates']['F1'] else 'fails'} | "
                     f"{'passes' if r['gates']['F2'] else 'fails'} |")
        L.append("")
    return L


def write(cfg: Config) -> Path:
    t, s = rows(cfg), ship_rows(cfg)
    out = Path("results")
    out.mkdir(exist_ok=True)
    t.to_csv(out / "headline_table.csv", index=False)
    L = ["# PicoPast headline results", "",
         f"Built {date.today()} by `picopast headline` from the analyses' own score files "
         "(`data/interim/reconstruct/validation_*.csv`, `data/interim/harmonise/results.json`, "
         "`data/interim/rq2/scores.csv`, `data/interim/route_d/results.json`, `data/interim/stress/*.json`, "
         "`data/interim/habitat/*.json`, `data/interim/heatwave_end/results.json`, `data/interim/accuracy/**/*.json`). No number here is typed by hand. The "
         "story they tell: `docs/storyline.md`.", ""]
    L += habitat_lines() + stress_lines()
    L += ["## The picophytoplankton records behind it (Review 0 work)", "",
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
    L += ["## Against real cell counts (check C: 1993–2005 Indian Ocean ship stations, same-month pattern)", "",
          "| group | MOANA ρ [95%] | MOANA verdict | Route D ρ [95%] | Route D verdict | stations (cruises) |",
          "| --- | --- | --- | --- | --- | --- |"]
    for r in s.itertuples(index=False):
        L.append("| " + " | ".join(str(x) for x in (NAMES[r[0]],) + tuple(r[1:])) + " |")
    L += ["", "Tiers come from the pre-registered tests: trust gate, check C, Route D and check E. "
          "* Synechococcus's Route D record holds \"relative index (Route D)\" under the Route D rule "
          "(check E could not score it: zeaxanthin is shared with Prochlorococcus). The team must confirm whether "
          "this label stands; see `docs/open_items.md`.", ""]
    L += accuracy_lines(cfg.path("interim") / "accuracy")
    path = out / "headline_table.md"
    path.write_text("\n".join(L))
    return path


def main() -> Path:
    return write(load_config("config/picopast.yaml"))
