"""The report for WP3, the gated forecast (``picopast forecast``)."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from picopast.forecast import PRIMARY_LEAD, PRIMARY_REGION


def _f(v, d=2):
    return "n/a" if v is None or not np.isfinite(v) else f"{v:+.{d}f}"


def _ci(e: dict) -> str:
    return f"{_f(e['skill'])} [{_f(e['lo'])}, {_f(e['hi'])}]" if "skill" in e else "n/a"


def report(res: dict) -> Path:
    P = res["regions"][PRIMARY_REGION]
    h = P["leads"][str(PRIMARY_LEAD)]["holdout"]
    L = ["# Forecast of the picoeukaryote relative index (WP3): gated", "",
         f"Generated {res['generated']} by `picopast forecast`. Rules fixed before any model was fitted: "
         "[docs/forecast_preregistration.md](../forecast_preregistration.md) (22 December 2026, with two "
         "pre-run corrections in its change log). Target: the monthly anomaly of the Route A picoeukaryote record "
         "(relative-index tier; a model of MOANA, not cell counts). Candidate: ridge on its own lags, ONI, DMI, "
         "the study-box OISST anomaly and season. Skill = 1 − MSE_ridge / MSE_baseline.", "",
         f"## The answer: {res['gate']['verdict']}", "",
         f"Study box, 1-month lead, held-out months {P['holdout'][0]} to {P['holdout'][1]} ({h.get('n', 0)} "
         "observed months; 95% moving-block bootstrap, 3-month blocks):", "",
         "| against | skill [95%] |", "| --- | --- |",
         f"| climatology | {_ci(h.get('clim', {}))} |", f"| persistence | {_ci(h.get('pers', {}))} |",
         f"| damped persistence | {_ci(h.get('damped', {}))} |", "",
         "The gate needs skill above 0 with the interval excluding 0 against both climatology and persistence.", "",
         "## Every region and lead (descriptive)", "",
         "| region | lead (months) | CV months | CV vs climatology | CV vs persistence | CV vs damped | damped vs "
         "climatology | held-out vs climatology | held-out vs persistence |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for reg, R in res["regions"].items():
        for lead, S in R["leads"].items():
            c, ho = S["cv"], S["holdout"]
            L.append(f"| {reg} | {lead} | {c['n']} | {_f(c['vs_clim'])} | {_f(c['vs_pers'])} | {_f(c['vs_damped'])} | "
                     f"{_f(c['damped_vs_clim'])} | {_ci(ho.get('clim', {}))} | {_ci(ho.get('pers', {}))} |")
    nd = res["no_dmi"]["leads"][str(PRIMARY_LEAD)]["holdout"]
    L += ["", f"Without DMI (study box, lead 1, held out): vs climatology {_ci(nd.get('clim', {}))}, vs persistence "
          f"{_ci(nd.get('pers', {}))}.", "",
          "## Limits", "",
          "- The target is a reconstruction of MOANA, not an observation of cells.",
          "- Monsoon cloud leaves June–September means on few pixels, and some months empty.",
          "- Twelve held-out months give wide intervals; a real but small skill may not pass.",
          "- DMI ends in May 2026; later origins carry the last published value forward (pre-registered).", ""]
    out = Path("docs/reports/forecast.md")
    out.write_text("\n".join(L))
    return out
