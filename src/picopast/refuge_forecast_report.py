"""Page for ``picopast refuge-forecast`` (rules: ``docs/accuracy_preregistration.md``, Part V)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from picopast.habitat_report import clear, num, pts
from picopast.refuge_forecast import DAYS, OUT

REPORT = Path("docs/reports/refuge_forecast.md")
WHAT = {"V1": "model with the map over the model without (Brier skill, %)", "V2": "cells called right in heatwaves, refuges minus other good water (points)",
        "V3": "rule of thumb with the refuge map over one loss per sea (Brier skill, %)"}


def load(path: Path = OUT / "refuge_forecast.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def share(s: dict) -> str:
    return num(s, 1, 100, sign=False)


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def write(res: dict | None = None, path: Path = REPORT) -> Path:
    res = res or load()
    T, one, two, a, b, v3 = res["tests"], res["V1"]["1"], res["V1"]["2"], res["V2"]["1"], res["V2"]["2"], res["V3"]
    n = sum(t["clear"] for t in T.values())
    L = ["# Do the refuges help the forecast?", "",
         f"Generated {date.today()} by `picopast refuge-forecast`. Rules: `docs/accuracy_preregistration.md`, Part V, written before any forecast was scored by refuge or given the map.", "",
         "## In short", "",
         f"- **Reading by the rule: {res['reading']}.** {'None' if not n else n} of the five tests {'is' if n < 2 else 'are'} clear.",
         f"- **Telling the model where the refuges are:** {num(one['skill'], 2, 100)}% less error for days 1–8 and {num(two['skill'], 2, 100)}% for days 9–16. A gain above {100 * one['skill']['hi']:.2f}% and {100 * two['skill']['hi']:.2f}% is ruled out by the intervals. "
         "A likely reason, not tested: the model already knows latitude, longitude and what the water did lately.",
         f"- **In heatwaves the forecast is right in refuges** {share(a['refuges']['right'])}% of the time and elsewhere {share(a['others']['right'])}% (days 1–8). The difference within each sea, {pts(a['right'])} points, is not clear. "
         f"Measured against the rule *normal for the season*, refuges are no easier ({pts(a['skill_difference'])} points of skill).",
         f"- **The rule of thumb gains nothing clear from the map** ({num(v3['skill'], 1, 100)}%). In 2012–2019 the refuges looked almost untouched by heatwaves; in 2020–2026 they lost about 6 points (`refuges.md`). "
         "Picking the best places always makes them look better than they are, which is probably part of the reason; this was not tested.", "",
         "The published forecast, the live series and the deep network are unchanged.", "",
         "## The five tests", "", "| Test | What | Result [95%] | Corrected p | Reading |", "| --- | --- | --- | --- | --- |"]
    for name, t in T.items():
        L.append(f"| {name} | {WHAT[name[:2]]} | {num(t, 2, 100)} | {_p(t['holm_p'])} | {'clear' if t['clear'] else 'not clear'} |")
    L += ["", "- We had expected V1 not clear, which came out, and V2 and V3 above 0, which cannot be shown.",
          "- V1 was compared inside 2012–2019, one year held out at a time, because the later years had been used to score this model before. The map never contained the held-out year.",
          "- V2 and V3 use 2020–2026. The forecasts of V2 are the ones saved with the published model; nothing was trained again for it.", "",
          "## Beside it (no verdict)", "", "| The map in the model | Days 1–8 | Days 9–16 |", "| --- | --- | --- |",
          f"| in heatwave water only (Brier skill, %) | {num(one['in_heatwaves'], 2, 100)} | {num(two['in_heatwaves'], 2, 100)} |",
          f"| years of 8 in which it helps | {one['years_better']} | {two['years_better']} |", ""]
    if clear(two["in_heatwaves"]) and two["in_heatwaves"]["estimate"] < 0:
        L += ["- In heatwave water the map makes the forecast for days 9–16 slightly *worse*. Why was not tested.", ""]
    L += ["| In heatwaves, 2020–2026 | Right, refuges (%) | Right, other good water (%) | Skill over the season, refuges (%) | Other good water (%) |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {DAYS[h]} | {share(r['refuges']['right'])} | {share(r['others']['right'])} | {pts(r['refuges']['skill_over_season'])} | {pts(r['others']['skill_over_season'])} |" for h, r in ((1, a), (2, b))]
    r = v3["right"]
    L += ["", "| Rule without a satellite view, in heatwaves | Cells right | Brier skill over the season (%) |", "| --- | --- | --- |",
          f"| normal for the season | {r['season']:.1%} | |", f"| and one heatwave loss per sea | {r['one loss per sea']:.1%} | {num(v3['sea_over_season'], 1, 100)} |",
          f"| and the refuge map | {r['with the refuge map']:.1%} | {num(v3['over_season'], 1, 100)} |", "",
          "- Knowing that the water is in a heatwave does help a rule that sees nothing else: about "
          f"{v3['sea_over_season']['estimate']:.0%} less error than the season alone. This was not one of the tests, and it needs the temperature of the days that are forecast.", "",
          "## What this does not show", "", "- **That refuges are not real.** They lost less in years the map had not seen (Part T). This page says that the forecast does not need to be told.",
          "- **Anything about the deep network.** Its final test was run once and was not opened again.", ""]
    path.write_text("\n".join(L))
    return path
