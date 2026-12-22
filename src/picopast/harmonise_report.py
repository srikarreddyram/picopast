"""The report for WP1 sensor harmonisation (``picopast harmonise``)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config
from picopast.harmonise import BANDS, GATE, HARMONISERS, LEVEL, NAMES

LABEL = {"R": "R: trained on real (comparator a)", "V0": "V0: virtual model on raw real (comparator b)",
         "V1": "V1: H1 linear", "V2": "V2: H2 quantile", "V3": "V3: H3 linear + boosted residual",
         "Vstar": "V*: virtual on virtual (ceiling)", "D3": "D3: virtual + real-sized noise", "ridge": "ridge (real)"}


def _f(v, d=2, sign=False):
    if v is None or not np.isfinite(v):
        return "n/a"
    return f"{v:+.{d}f}" if sign else f"{v:.{d}f}"


def _ci(e: dict) -> str:
    return f"{_f(e['diff'], 3, True)} [{_f(e['lo'], 3, True)}, {_f(e['hi'], 3, True)}]"


def _pct(v):
    return "n/a" if v is None or not np.isfinite(v) else f"{100 * v:.0f}%"


def report(cfg: Config, res: dict) -> Path:
    G = res["groups"]
    lvl = f"{100 * LEVEL:.2f}%"
    L = ["# Sensor harmonisation (WP1): can real VIIRS be mapped onto virtual bands?", "",
         f"Generated {res['generated']} by `picopast harmonise`. Rules fixed before any harmoniser was fitted: "
         "[docs/harmonisation_preregistration.md](../harmonisation_preregistration.md) (22 December 2026). "
         "Targets are MOANA (operational mapping); skill measures how well MOANA is reproduced, not the ocean.", "",
         f"- Matched pairs: {res['rows']:,} pixels in {res['periods']} PACE-era 8-day periods with real SNPP bands "
         f"({res['rows_with_noaa20']:,} also with real NOAA-20).",
         "- Skill = 1 − RMSE_model / RMSE_climatology (seasonal climatology fitted in each training part). "
         "Spatial: 2° blocks in 5 folds, pooled. Temporal: the last 6 months held out.",
         f"- Gate, per group: a harmoniser passes only if, on **both** splits, its skill gain over R is at least "
         f"+{GATE:.2f} and the {lvl} paired interval (Bonferroni over three harmonisers) excludes 0.", "",
         "## The answer", ""]
    for g, R in G.items():
        L.append(f"- **{NAMES[g]}: {R['gate']['verdict']}.**")
    L += ["", "## Gate: skill gain over the model trained on real VIIRS (R)", "",
          f"Paired difference in skill on the same rows, with the {lvl} bootstrap interval (spatial: 2° blocks "
          "resampled; temporal: held-out 8-day periods resampled).", "",
          "| group | harmoniser | spatial Δ | temporal Δ | passes |", "| --- | --- | --- | --- | --- |"]
    for g, R in G.items():
        for k in ("V0",) + HARMONISERS:
            name = "none (V0)" if k == "V0" else k
            passes = "" if k == "V0" else ("yes" if R["gate"][k]["passes"] else "no")
            L.append(f"| {NAMES[g]} | {name} | {_ci(R['diffs']['spatial'][k])} | {_ci(R['diffs']['temporal'][k])} | "
                     f"{passes} |")
    L += ["", "## All models (out of sample)", "",
          "| group | split | model | skill | ρ | 90% coverage |", "| --- | --- | --- | --- | --- | --- |"]
    for g, R in G.items():
        for kind, S in R["scores"].items():
            for m in ("ridge", "R", "V0", "V1", "V2", "V3", "Vstar", "D3"):
                s = S[m]
                L.append(f"| {NAMES[g]} | {kind} | {LABEL[m]} | {_f(s['skill'])} | {_f(s['spearman'])} | "
                         f"{_pct(s.get('coverage_90', np.nan))} |")
    off = cfg.path("interim") / "reconstruct" / "validation_snpp_operational.csv"
    if off.exists():
        v = pd.read_csv(off)
        v = v[v["model"] == "A"]
        L += ["", "For reference (not paired: different pixel sample, OISST and PAR): the published Route A on real "
              "SNPP (`docs/reports/reconstruction.md`).", "",
              "| group | split | skill | ρ | 90% coverage |", "| --- | --- | --- | --- | --- |"]
        for r in v.itertuples():
            L.append(f"| {NAMES[r.group]} | {r.split} | {r.skill:.2f} | {r.spearman:.2f} | {_pct(r.coverage_90)} |")
    L += ["", "## D1: where the skill goes", "",
          "Skill path on the same rows: the ceiling (virtual model on virtual bands), the same model fed raw real "
          "bands, the best harmoniser, and direct training on real bands.", "",
          "| group | split | V* ceiling | V0 raw real | best harmonised | R direct | lost by feeding real bands "
          "(V* − V0) | regained by harmonising | regained by direct training (R − V0) |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for g, R in G.items():
        for kind, S in R["scores"].items():
            best = max(HARMONISERS, key=lambda k: S[f"V{k[1]}"]["skill"])
            vs, v0, vb, r = (S[m]["skill"] for m in ("Vstar", "V0", f"V{best[1]}", "R"))
            L.append(f"| {NAMES[g]} | {kind} | {_f(vs)} | {_f(v0)} | {_f(vb)} ({best}) | {_f(r)} | {_f(vs - v0)} | "
                     f"{_f(vb - v0, 2, True)} | {_f(r - v0, 2, True)} |")
    L += ["", "D3 (noise ceiling): the virtual model applied to virtual bands plus Gaussian noise the size of the "
          "real-minus-harmonised residual. Its skill is in the table above (row D3).", "",
          "## D2: same-day against 8-day band mismatch (virtual − real, SNPP)", "",
          "| band (nm) | daily RMSD / median | daily r | 8-day RMSD / median | 8-day r |",
          "| --- | --- | --- | --- | --- |"]
    for b in BANDS:
        m = res["band_mismatch"][str(b)]
        d, e = m.get("daily", {}), m.get("8-day", {})
        L.append(f"| {b} | {_pct(d.get('rel_rmsd', np.nan))} | {_f(d.get('r', np.nan))} | "
                 f"{_pct(e.get('rel_rmsd', np.nan))} | {_f(e.get('r', np.nan))} |")
    n_daily = res["band_mismatch"][str(BANDS[0])].get("daily", {}).get("n", 0)
    L += ["", f"Daily: January 2025, {n_daily:,} same-day pixel pairs. 8-day: the matched pairs above. Caveat: "
          "the daily pairs cover one winter month only, while the 8-day pairs span every season, so part of the "
          "8-day drop in r may be seasonal range rather than compositing.", "",
          "## NOAA-20: does it transfer?", "",
          "Same rows where real NOAA-20 exists; skill against a climatology fitted on those rows. 'Fitted on NOAA-20' "
          "refits each harmoniser on NOAA-20 pairs (method transfer); 'SNPP map' applies the SNPP-fitted harmoniser "
          f"to NOAA-20 bands (map transfer). Δ is against R trained on NOAA-20 ({lvl} interval). Descriptive only.", "",
          "| group | split | R (NOAA-20) skill | V0 skill | harmoniser | fitted on NOAA-20: Δ | SNPP map: Δ |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for g, R in G.items():
        for kind, N in R["n20"].items():
            for k in HARMONISERS:
                L.append(f"| {NAMES[g]} | {kind} | {_f(N['R_n20']['skill'])} | {_f(N['V0_n20']['skill'])} | {k} | "
                         f"{_ci(N['diffs'][f'V{k[1]}_n20'])} | {_ci(N['diffs'][f'V{k[1]}_n20map'])} |")
    L += ["", "## Limits", "",
          "- Targets are MOANA estimates, not cell counts.",
          "- Virtual bands are simple RSR weighting of the PACE spectrum (`docs/reports/virtual_viirs.md`).",
          "- No PAR in this table, so R differs slightly from the published Route A.",
          "- One pixel sample (the RQ2 table, seed 0).", ""]
    out = Path("docs/reports/harmonisation.md")
    out.write_text("\n".join(L))
    return out
