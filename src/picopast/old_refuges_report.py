"""Figure and page for ``picopast old-refuges`` (rules: ``docs/accuracy_preregistration.md``, Part W)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import refuges_report as F
from picopast.config import Config, load_config
from picopast.habitat_report import TAKE, _bare, _plt, _save, clear, num, pts
from picopast.old_refuges import OUT

REPORT = Path("docs/reports/old_refuges.md")
FIGURE = "old_refuges.png"
ONCE = "#a5dec7"                                 # a refuge in one of the two maps only
SAME = "only within the same year"
WHAT = {"W1": "Loss of a place, 2012–2019 (the map) against 1997–2011 (rank correlation)", "W2": "Refuges minus the others, 1997–2011 (points)",
        "W3": "The same, among places equally often hospitable (points)", "W4": "Refuges, 2020–2026 minus 1997–2011 (points; below 0: they lose more now)"}


def load(path: Path = OUT / "old_refuges.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def kinds(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    """3: refuge in both maps, 2: in one, 1: a candidate of either, 0: neither."""
    return np.where((first == 2) & (second == 2), 3, np.where((first == 2) | (second == 2), 2, np.where((first >= 0) | (second >= 0), 1, 0)))


def plot(res: dict, T: dict, cfg: Config) -> Path:
    from matplotlib.patches import Patch

    plt = _plt()
    fig = plt.figure(figsize=(12.6, 4.1))
    ax = fig.add_axes((0.04, 0.13, 0.57, 0.80))
    kind = kinds(np.array(T["map"]["third"]), np.array(res["remade"]["third"]))
    F.squares_map(ax, cfg, np.array(T["corner"]), kind, [F.NONE, F.REST, ONCE, F.REFUGE])
    ax.set_title("Refuges in a map of 1997–2011 and in a map of 2012–2019", loc="left", fontweight="bold", fontsize=13)
    ax.legend(handles=[Patch(color=F.REFUGE, label="in both"), Patch(color=ONCE, label="in one"), Patch(color=F.REST, label="other good water"), Patch(color=F.NONE, label="seldom good or too little data"),
                       Patch(color=F.LAND, label="land")], loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=5, frameon=False, fontsize=10.5, columnspacing=1.2, handlelength=1.4)
    ax = fig.add_axes((0.69, 0.17, 0.30, 0.73))
    for x, r in enumerate((res["then"], res["control"])):
        for dx, key, c, name in ((-0.19, "refuges", F.REFUGE, "refuges"), (0.19, "others", TAKE, "other good water")):
            s = r[key]
            ax.bar(x + dx, 100 * s["estimate"], 0.35, color=c, label=name if x == 0 else None)
            ax.plot([x + dx] * 2, [100 * s["lo"], 100 * s["hi"]], color="black", lw=1.1)
            ax.text(x + dx, 100 * s["lo"] - 0.6, f"{100 * abs(s['estimate']):.0f}", ha="center", va="top", fontsize=12, fontweight="bold")
    ax.axhline(0, color="black", lw=0.9)
    ax.set_xticks([0, 1], ["1997–2011", "2020–2026"], fontsize=12)
    ax.set(ylim=(-31, 0), xlim=(-0.55, 1.55))
    ax.set_title("Taken by heatwaves (points)", loc="left", fontweight="bold", fontsize=12.5)
    ax.legend(frameon=False, loc="lower left", fontsize=11, ncol=2, columnspacing=1.0, handlelength=1.4)
    _bare(ax, "y")
    return _save(fig, FIGURE)


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def _row(label: str, r: dict) -> str:
    return f"| {label} | {num(r['rank'])} | {pts(r['gap'])} | {pts(r['gap_good'])} | {pts(r['refuges'])} | {pts(r['others'])} |"


def _luck(r: dict, n: int) -> str:
    k = round(r["as_good"] * n)
    return "none" if k == 0 else f"{k:,}"


def write(res: dict | None = None, path: Path = REPORT, cfg: Config | None = None) -> Path:
    res, T = res or load(), F.load()
    plot(res, T, cfg or load_config())
    t, c, main, B, P, since, good, again = (res[n] for n in ("tests", "control", "main", "beside", "post_hoc", "change_since", "still_good", "remade"))
    same, col, luck, wide = B[SAME], P["colour"], P["clumpy"], P["clumps twice as wide"]
    head = ["| | Rank correlation with the map | Refuges minus others (points) | The same, equally good places (points) | Taken from refuges | Taken from the others |", "| --- | --- | --- | --- | --- | --- |"]
    secure = "It is clear as well." if clear(same["gap"]) else "It is not clear, so the result is **not secure**."
    L = ["# Were the refuges there in 1997 to 2011?", "",
         f"Generated {date.today()} by `picopast old-refuges`. Rules: `docs/accuracy_preregistration.md`, Part W, written before any loss of those years was worked out for a single place.", "",
         "The refuge map (`refuges.md`) was made from 2012–2019 and held in 2020–2026. Here the same saved map is held against 1997–2011: earlier years, other satellites, other heatwaves. The map was not changed.", "",
         "## In short", "",
         f"- **Reading by the rule: {res['reading']}.**",
         f"- In 1997–2011 heatwaves went with a change of {pts(main['refuges'])} points of hospitable water in the {res['n_refuges']} refuges and {pts(main['others'])} in the other {res['candidates'] - res['n_refuges']} places: {pts(t['W2'])} between them. "
         f"Compared only within the same year it is {pts(same['gap'])}. {secure}",
         f"- **Do they give less shelter now? By the rule, {res['reading_now']}.** The change in refuges in 2020–2026 minus that in 1997–2011 is {pts(t['W4'])} points (below 0: they lose more now; corrected p = {t['W4']['holm_p']:.2f}). The middle value points to more loss, and the interval ends almost exactly at 0. This is open, not a *no*.",
         f"- A map made from 1997–2011 alone shares {again['same']} of its {again['n_refuges']} refuges with the map of 2012–2019. By luck it would be about {again['by_luck']:.0f}.",
         f"- The same is seen in the plain colour of the water, without any model: {pts(col['1997–2011']['gap'])} points.", "",
         f"![Old refuges](figures/{FIGURE})", "",
         "The bars use one record and one normal state (2012–2019) for both eras.", "",
         "## The control", "",
         f"The early record was made for years without our main satellite. In 2020–2026 it sees the refuges as well: {pts(c['gap'])} points (the main record: {pts(T['tests']['T2'])}). So it is fit for the question.", "",
         "## The four tests", "", "| Test | Result [95%] | Corrected p | Reading |", "| --- | --- | --- | --- |"]
    for n, x in t.items():
        read = ("clear, as expected" if x["as_expected"] else "clear, opposite to what was expected") if x["clear"] else "not clear"
        L.append(f"| {n}. {WHAT[n]} | {num(x) if n == 'W1' else pts(x)} | {_p(x['holm_p'])} | {read} |")
    L += ["", "- For every test the wider of two intervals is given: whole years redrawn, and heatwaves moved to wrong years.",
          "- We had expected W2 and W3 to be smaller than in 2020–2026. They are, but not by an amount we can show"
          f" (the difference between refuges and others changed by {pts(since['difference'])}).", "",
          "## Beside it (no verdict)", "", *head, _row("**1997–2011, main**", main), *[_row(n, r) for n, r in B.items()], _row("2020–2026, the control", c), ""]
    names = {"rank": "the rank correlation", "gap": "the difference", "gap_good": "the difference among equally good places"}
    for n, r in B.items():
        bad = [names[x] for x in names if not clear(r[x])]
        L += [f"- {n}: not clear for {', '.join(bad)}."] if bad else []
    if clear(B["Arabian Sea"]["gap"]) and clear(B["Bay without its freshest third"]["gap"]):
        L += ["- Two weak points of Part T look better here. The Arabian Sea alone, and the Bay without its freshest third alone, both show refuges in 1997–2011. We had expected the Arabian Sea alone not to be clear."]
    L += ["", "| A map made from 1997–2011 alone, tested on 2012–2026 | Result |", "| --- | --- |", f"| rank correlation | {num(again['tests']['T1'])} |",
          f"| its refuges minus the others (points) | {pts(again['tests']['T2'])} |", f"| the same, equally good places (points) | {pts(again['tests']['T3'])} |", "",
          "## Are they wearing out?", "", "| 2020–2026 minus 1997–2011 (points) | |", "| --- | --- |", f"| refuges (W4) | {pts(t['W4'])} |", f"| other good water | {pts(since['others'])} |",
          f"| the shelter: refuges minus others | {pts(since['difference'])} |", f"| refuges, heatwaves of equal strength | {pts(since['equally strong'])} |", "",
          f"- Refuge water was good {good['old']['refuges']['heatwave']:.0%} of the time in heatwaves then and {good['new']['refuges']['heatwave']:.0%} now. Outside heatwaves it was {good['old']['refuges']['normal']:.0%} and {good['new']['refuges']['normal']:.0%}.",
          f"- Heatwaves now cover the study waters {res['hot_share']['new']:.0%} of the time, against {res['hot_share']['old']:.0%} then. So refuges are asked to hold out far more often, whether or not each heatwave takes more.",
          "- None of the four differences in the table is clear. The two eras have few big heatwaves, so the intervals are wide.", "",
          "## Attempts to break it (post hoc)", "", "Chosen after the results were seen; no verdict changes.", "",
          "**1. Is it the model?** Our model is told latitude and longitude, so a place could look like a refuge in every era because of the model alone. "
          "The ratio of blue to green light knows neither place nor season. Its high side stands for greener water, not for picoeukaryotes.", "",
          *head, *[_row(f"colour alone, {n}", r) for n, r in col.items()], "",
          f"**2. Is it luck between two patchy maps?** Refuges come in clumps, and two clumpy maps can agree by chance. {luck['maps']:,} made-up maps, as clumpy as the real one, were put through the same tests. How many do as well as the real map:", "",
          "| | Rank correlation | Refuges minus others | The same, equally good places |", "| --- | --- | --- | --- |"]
    for label, r in (("", luck), (", clumps twice as wide", wide)):
        L += [f"| {era}{label} | " + " | ".join(_luck(r[era][n], r["maps"]) for n in ("rank", "gap", "gap_good")) + " |" for era in ("1997–2011", "2020–2026 (Part T)")]
    L += ["", "## What this does not show", "",
          "- **Two independent instruments.** The early record learned from the same PACE estimate as the main one. The plain colour is independent of the model, but it is colour too.",
          "- **The square of today.** The map is of 1° squares and of 8-day means. It says nothing about a single place on a single day.",
          "- **Why.** The page shows that the same squares held out, not what protects them.",
          "- **That refuges are safe from now on.** They lost water in every era.",
          f"- **A list of proven squares.** The {again['same']} squares in both maps are the best guess for lasting refuges. No years are left on which to test that shorter list.", ""]
    path.write_text("\n".join(L))
    return path
