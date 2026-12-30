"""Figure and page for ``picopast tipping`` (rules: ``docs/accuracy_preregistration.md``, Part S)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast.habitat_report import GIVE, TAKE, _bare, _plt, _save, clear, num, pts
from picopast.tipping import GAIN, LOSE, OUT, TESTS

REPORT = Path("docs/reports/tipping.md")
FIGURE = "tipping.png"
NAMES = {"S1": "Tipped over: good water turns poor in a heatwave", "S2": "Held down: poor water recovers in a heatwave",
         "S3": "Rescue: poor water recovers after a cyclone", "S4": "Protection: good water turns poor after a cyclone"}
GREY = "#a3a29a"


def load(path: Path = OUT / "tipping.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def share(s: dict, digits: int = 0) -> str:
    return num(s, digits, 100, sign=False)


def plot(res: dict) -> Path:
    """The two chances with and without the event, side by side."""
    plt = _plt()
    fig = plt.figure(figsize=(11.6, 4.3))
    panels = (("Heatwaves do both kinds of harm", ("S1", "S2"), TAKE, "in a heatwave", "chance within 8 days (%)", 32),
              ("Cyclones do both kinds of good", ("S4", "S3"), GIVE, "after a cyclone", "chance over 16 to 24 days (%)", 68))
    for i, (title, tests, colour, label, ylabel, top) in enumerate(panels):
        ax = fig.add_axes((0.06 + 0.5 * i, 0.13, 0.42, 0.72))
        for x, n in enumerate(tests):
            for dx, key, c in ((-0.19, "without", GREY), (0.19, "event", colour)):
                s = res["tests"][n][key]
                ax.bar(x + dx, 100 * s["estimate"], 0.35, color=c, label=(label if key == "event" else "without") if x == 0 else None)
                ax.plot([x + dx] * 2, [100 * s["lo"], 100 * s["hi"]], color="black", lw=1.1)
                ax.text(x + dx, 100 * s["hi"] + top * 0.015, f"{100 * s['estimate']:.0f}%", ha="center", fontsize=12, fontweight="bold")
        ax.set_xticks((0, 1), ("good water turns poor", "poor water recovers"), fontsize=12)
        ax.set(xlim=(-0.55, 1.55), ylim=(0, top))
        ax.set_ylabel(ylabel)
        ax.set_title(title, loc="left", fontweight="bold", fontsize=13)
        ax.legend(frameon=False, loc="upper right" if i == 0 else "upper left", fontsize=11)
        _bare(ax, "y")
    return _save(fig, FIGURE)


def _reading(t: dict) -> str:
    if not t["clear"]:
        return "not clear"
    return "clear, as expected" if t["as_expected"] else "clear, opposite to what was expected"


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def write(res: dict | None = None, path: Path = REPORT) -> Path:
    res = res or load()
    plot(res)
    T, long, days = res["tests"], res["long_run"], res["poor_days"]
    more = long["held minus tipped"]
    L = ["# Tipped over or held down?", "",
         f"Generated {date.today()} by `picopast tipping`. Rules: `docs/accuracy_preregistration.md`, Part S, written before any change of state was split by heatwave or cyclone.", "",
         "*Good* water is hospitable water, *poor* water is not. The story counts how much good water there is; this page asks how it is lost and won.", "",
         "## In short", "",
         f"- **Heatwaves, good water turns poor:** {share(T['S1']['event'])}% of it within 8 days, against {share(T['S1']['without'])}% in normal water ({_reading(T['S1']['difference'])}).",
         f"- **Heatwaves, poor water recovers:** {share(T['S2']['event'])}% within 8 days, against {share(T['S2']['without'])}% ({_reading(T['S2']['difference'])}). "
         f"At these rates poor water lasts about {days['heatwave']['estimate']:.0f} days in a heatwave and {days['normal']['estimate']:.0f} without.",
         f"- **Cyclones, poor water recovers:** {share(T['S3']['event'])}% over the storm, against {share(T['S3']['without'])}% where no storm came ({_reading(T['S3']['difference'])}).",
         f"- **Cyclones, good water turns poor:** {share(T['S4']['event'])}% against {share(T['S4']['without'])}% ({_reading(T['S4']['difference'])}).",
         f"- **Which way counts more in a heatwave?** If only the recovery changed, the long-run share of good water would move by {pts(long['held down only'])} points; if only the turning poor changed, by {pts(long['tipped over only'])}. "
         f"The difference is {pts(more)} points: " + ("holding poor water down counts more." if more["hi"] < 0 else "tipping over counts more." if more["lo"] > 0 else "which one counts more cannot be told."),
         "", f"![Both ways](figures/{FIGURE})", "", "## The four tests", "",
         "| Test | With the event (%) | Without (%) | Difference (points) [95%] | Corrected p | Reading | Changes looked at |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for n, r in T.items():
        d = r["difference"]
        L.append(f"| {n}. {NAMES[n]} | {share(r['event'], 1)} | {share(r['without'], 1)} | {pts(d)} | {_p(d['holm_p'])} | {_reading(d)} | {r['cell_periods']:,} |")
    L += ["", "- Compared within sea, season and how often the cell is normally good at that time of year; for cyclones also over the same number of periods. The rates without the event differ between the two "
          "halves of the table because heatwaves are followed over 8 days and cyclones over 16 to 24, and the waters are not the same.",
          "- For the heatwaves the wider of two intervals is given: whole years redrawn, and heatwaves moved to 14 wrong years.", "",
          "## Beside it (no verdict)", "", "| Differences in points | " + " | ".join(TESTS) + " |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {label} | " + " | ".join(pts(b[n]["difference"]) for n in TESTS) + " |" for label, b in res["beside"].items()]
    bad = [f"{n} in the {label}" for label, b in res["beside"].items() for n in TESTS if not clear(b[n]["difference"])]
    L += ["", f"- Not clear on its own: {', '.join(bad)}."] if bad else []
    if "post_hoc" in res:
        P, w = res["post_hoc"], res["post_hoc"]["storms_in_wrong_years"]
        L += ["", "## Attempts to break it (post hoc)", "", "Chosen after the results were seen; no verdict changes. Differences in points.", "",
              "| Heatwaves | Good water turns poor (S1) | Poor water recovers (S2) |", "| --- | --- | --- |"]
        L += [f"| {n} | {pts(r[LOSE]['difference'])} | {pts(r[GAIN]['difference'])} |" for n, r in P["heatwave"].items()]
        L += ["", "| Cyclones | Poor water recovers (S3) | Good water turns poor (S4) |", "| --- | --- | --- |"]
        L += [f"| {n} | {pts(r[GAIN]['difference'])} | {pts(r[LOSE]['difference'])} |" for n, r in P["cyclone"].items()]
        L.append("| storms laid over wrong years (mean, lowest, highest of 14) | " + " | ".join(
            num({"estimate": float(np.mean(w[k])), "lo": min(w[k]), "hi": max(w[k])}, 1, 100) for k in (GAIN, LOSE)) + " |")
    L += ["", "## What this does not show", "",
          "- **Two causes.** Good and poor are two sides of one line. A heatwave that lowers the index everywhere moves both chances at once. The page says how a loss builds up, not that two processes are at work.",
          f"- **True lifetimes.** The {days['heatwave']['estimate']:.0f} and {days['normal']['estimate']:.0f} days follow from the chances alone, as if every 8 days were a new draw. Water close to the line flickers, so these are for comparison, not for a calendar.",
          "- **Clouded water.** A change is counted only where both periods were seen.",
          "- **Cause.** Heatwaves come with weak winds and cyclones with strong ones; these are associations.",
          "- **Cells.** The index is a satellite estimate of one group; part of a change can be paler or darker cells and not fewer or more.", ""]
    path.write_text("\n".join(L))
    return path
