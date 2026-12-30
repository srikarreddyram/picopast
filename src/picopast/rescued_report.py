"""Map and page for ``picopast rescued`` (rules: ``docs/accuracy_preregistration.md``, Part U)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast.config import Config, load_config
from picopast.habitat_report import GIVE, _bare, _plt, _save, clear, num, pts
from picopast.refuges_report import LAND, NONE, REFUGE, REST, squares_map
from picopast.rescued import OFTEN, OUT

REPORT = Path("docs/reports/rescued.md")
FIGURE = "rescued.png"
REACHED = "#9cc3f0"
MATCHED, POOR, GOOD = "same season, same state before, equally often good", "of these, poor before the storm", "of these, good before the storm"


def load(path: Path = OUT / "rescued.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def plot(res: dict, cfg: Config) -> Path:
    """The three kinds of water, and how much more cyclones add outside the refuges."""
    from matplotlib.patches import Patch

    plt = _plt()
    third, reached = np.array(res["map"]["third"]), np.array(res["map"]["reached"])
    kind = np.where(third == 2, 3, np.where(third < 0, 0, np.where(reached >= OFTEN, 2, 1)))
    fig = plt.figure(figsize=(12.6, 4.1))
    ax = fig.add_axes((0.04, 0.13, 0.57, 0.80))
    squares_map(ax, cfg, np.array(res["map"]["corner"]), kind, [NONE, REST, REACHED, REFUGE])
    ax.set_title("Where the sea holds out, and where cyclones come", loc="left", fontweight="bold", fontsize=13)
    names = ((REFUGE, "refuge"), (REACHED, "cyclones often"), (REST, "cyclones seldom"), (NONE, "seldom good or little data"), (LAND, "land"))
    ax.legend(handles=[Patch(color=c, label=n) for c, n in names], loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=5, frameon=False, fontsize=11, columnspacing=1.2)
    ax = fig.add_axes((0.76, 0.17, 0.23, 0.68))
    P = res["post_hoc"]["U2"]
    rows = (("as planned", res["tests"]["U2"]), ("like with like", P[MATCHED]), ("  poor before", P[POOR]), ("  good before", P[GOOD]))
    for i, (_, s) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([100 * s["lo"], 100 * s["hi"]], [y, y], color=GIVE, lw=2.4, solid_capstyle="butt")
        ax.plot(100 * s["estimate"], y, "o", ms=9, color=GIVE, mec="white", mew=1.2)
        ax.text(100 * s["estimate"], y + 0.17, f"{100 * s['estimate']:+.0f}".replace("-", "−"), ha="center", fontsize=12, fontweight="bold")
    ax.axvline(0, color="black", lw=0.9)
    ax.set_yticks(range(len(rows)), [n for n, _ in rows][::-1], fontsize=11.5)
    ax.set(ylim=(-0.5, len(rows) - 0.4))
    ax.set_xlabel("other good water minus refuges (points)")
    ax.set_title("What cyclones add more\noutside the refuges", loc="left", fontweight="bold", fontsize=12.5)
    _bare(ax, "x")
    return _save(fig, FIGURE)


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def _read(t: dict) -> str:
    return "not clear" if not t["clear"] else "clear, as expected" if t["as_expected"] else "clear, opposite to what was expected"


def write(res: dict | None = None, path: Path = REPORT, cfg: Config | None = None) -> Path:
    res = res or load()
    plot(res, cfg or load_config())
    u1, u2, P, w, one = res["tests"]["U1"], res["tests"]["U2"], res["post_hoc"]["U2"], res["water"], res["post_hoc"]["one_storm_less"]
    a, m, poor, good = res["added"], P[MATCHED], P[POOR], P[GOOD]
    L = ["# Are there places that cyclones bring back?", "",
         f"Generated {date.today()} by `picopast rescued`. Rules: `docs/accuracy_preregistration.md`, Part U, written before what cyclones add was worked out for a single place.", "",
         "*What a cyclone adds* is the hospitable water after it, beyond what storm-free water of the same kind and the same state before would show.", "",
         "## In short", "",
         f"- **Reading by the rule: {res['reading']}.** Two storms of different years over the same square are as good as unrelated: {num(u1)}, over {u1['storms']} storms and {u1['squares_twice']} squares met by at least two years' storms. "
         f"By the interval the tie could be as strong as {u1['hi']:.2f}, which would still be weak.",
         f"- **Refuges gain less from cyclones** ({_read(u2)}): cyclones add {pts(a['refuges'])} points in the refuges of Part T and {pts(a['others'])} in other good water. Within each sea the difference is {pts(u2)}.",
         f"- **But part of that is room.** Refuges are more often good already, so less can be added. With season, state before and usual share held, the difference is {pts(m)}: {'still clear' if clear(m) else 'not clear any more'}. "
         f"What is left lies in the poor water ({pts(poor)}); water that was good before shows no difference ({pts(good)}). This split was chosen after the result and is a lead, not a finding.",
         f"- **Almost half of the good water has neither.** {w['seldom reached']['area']:.0%} of it is no refuge and is met by a cyclone in fewer than one year in three (on average {w['seldom reached']['years_with_storm']:.0%} of the years). "
         f"{w['refuge']['area']:.0%} is refuge, {w['often reached']['area']:.0%} is often reached.", "",
         f"![Three kinds of water](figures/{FIGURE})", "",
         "Right: how many points more cyclones add in other good water than in refuges. *Like with like*: same sea, season, state before and usual share.", "",
         "## The two tests", "", "| Test | Result [95%] | Corrected p | Reading |", "| --- | --- | --- | --- |",
         f"| U1. Same place, another storm (correlation) | {num(u1)} | {_p(u1['holm_p'])} | {_read(u1)} |",
         f"| U2. Added in other good water minus refuges (points) | {pts(u2)} | {_p(u2['holm_p'])} | {_read(u2)} |", "",
         f"- U1 by chance (storms pushed along their own squares): {u1['chance_mean']:+.2f}, from {u1['chance_low']:+.2f} to {u1['could_see']:+.2f}. A tie above {u1['could_see']:.2f} would have stood out from chance.".replace(" -", " −"),
         f"- U2 with storms laid over 14 wrong years: from {num({'estimate': min(u2['moved']), 'lo': 0, 'hi': 0}, 1, 100).split(' ')[0]} to {num({'estimate': max(u2['moved']), 'lo': 0, 'hi': 0}, 1, 100).split(' ')[0]}. The largest of these comes close to the result: U2 is clear, but only just.", "",
         "## Beside it (no verdict)", "", "| | U1 | U2 (points) |", "| --- | --- | --- |"]
    L += [f"| {n} | {num(b['U1'])} | {pts(b['U2']) if 'U2' in b else 'not made'} |" for n, b in res["beside"].items()]
    L += ["", "## Three kinds of water (a description)", "", "| Good water | Share of its area | In the Bay of Bengal | Time in heatwaves | Change in heatwaves (points) | Years with a cyclone within 150 km |", "| --- | --- | --- | --- | --- | --- |"]
    label = {"refuge": "refuge", "often reached": "no refuge, cyclones often", "seldom reached": "no refuge, cyclones seldom"}
    L += [f"| {label[n]} | {x['area']:.0%} | {x['in_bay']:.0%} | {x['in_heatwave']:.0%} | {100 * x['loss']:.1f} | {x['years_with_storm']:.0%} |".replace("| -", "| −") for n, x in w.items()]
    L += ["", "- *Often* means at least a third of the years 2012–2026. The line is a choice. As it cannot be shown that the place matters, the map shows how often cyclones come, not how much good each one does.",
          "- The change in heatwaves is over all years, the years of the map among them, so it flatters the refuges. The fair test is in `refuges.md`.", "",
          "## Attempts to break U2 (post hoc)", "", "Chosen after the result was seen; no verdict changes.", "", "| Other good water minus refuges | Points [95%] | Crossings: refuges, others |", "| --- | --- | --- |"]
    L += [f"| {n} | {pts(t)} | {t['crossings'][0]:,}, {t['crossings'][1]:,} |" for n, t in P.items()]
    L += ["", f"- Leaving out any one storm moves the difference to between {100 * one['lowest']:+.1f} and {100 * one['highest']:+.1f} points: it does not hang on a single storm.",
          "- In the Arabian Sea alone the difference is not clear; it comes mostly from the Bay of Bengal.",
          "- With the storms of 2020–2026 alone the interval is far too wide to say anything.", "",
          "## What this does not show", "", "- **That the place never matters.** It means that 64 storms do not let us see it.",
          "- **Cause.** That refuges both lose less and gain less would fit water that depends little on mixing from below. This page does not test that, and Part R found no such explanation in the Bay.",
          "- **Cells.** The index is a satellite estimate of one group.", ""]
    path.write_text("\n".join(L).replace("that 64 storms", f"that {u1['storms']} storms"))
    return path
