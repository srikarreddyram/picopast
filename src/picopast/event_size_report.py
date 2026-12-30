"""Figure and page for ``picopast event-size`` (rules: ``docs/accuracy_preregistration.md``, Part N)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast.event_size import OUT
from picopast.habitat_report import GIVE, MINUS, TAKE, _bare, _plt, _save, clear, num, pts

REPORT = Path("docs/reports/event_size.md")
FIGURE = "event_size.png"
WHAT = {"strength": "Strength of the heatwave", "age": "Length so far", "wind": "Strongest wind", "speed_kmh": "Speed of travel", "ssha_cm": "Sea level before the storm"}


def load(path: Path = OUT / "event_size.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def ranges(name: str, cuts: list[float]) -> list[str]:
    a, b = cuts
    if name == "strength":
        return [f"below {a:.2f}", f"{a:.2f} to {b:.2f}", f"above {b:.2f}"]
    return [f"up to {a:.0f} days", f"{a + 1:.0f} to {b:.0f} days", f"over {b:.0f} days"]


def plot(res: dict) -> Path:
    """Loss by third of heatwave strength and length, and the storms' wind against what they add."""
    plt = _plt()
    fig = plt.figure(figsize=(12.8, 4.0))
    for i, name in enumerate(("strength", "age")):
        ax, r = fig.add_axes((0.05 + 0.32 * i, 0.17, 0.26, 0.66)), res["heat"][name]
        for x, s in enumerate(r["against_normal"]):
            ax.plot([x, x], [100 * s["lo"], 100 * s["hi"]], color=TAKE, lw=2.4, solid_capstyle="butt")
            ax.plot(x, 100 * s["estimate"], "o", ms=9, color=TAKE, mec="white", mew=1.2)
            ax.text(x + 0.12, 100 * s["estimate"], f"{MINUS}{abs(100 * s['estimate']):.0f}", va="center", fontsize=12, fontweight="bold")
        ax.axhline(0, color="black", lw=0.9)
        ax.set_xticks(range(3), ranges(name, r["cuts"]), fontsize=11)
        ax.set(xlim=(-0.4, 2.6), ylim=(-23, 1.5))
        ax.set_xlabel("strength (1 = limit of a heatwave)" if name == "strength" else "length so far")
        ax.set_title(("Stronger heatwaves take more" if name == "strength" else "Longer ones too, less clearly") + " (points)", loc="left", fontweight="bold", fontsize=12.5)
        _bare(ax, "y")
    ax = fig.add_axes((0.71, 0.17, 0.27, 0.66))
    ax.plot([s["wind"] for s in res["per_storm"]], [100 * s["change"] for s in res["per_storm"]], "o", ms=6.5, color=GIVE, mec="white", mew=0.8)
    ax.axhline(0, color="black", lw=0.9)
    ax.set_title("Cyclones: no clear link with wind", loc="left", fontweight="bold", fontsize=12.5)
    ax.set_xlabel("strongest wind (knots)")
    ax.set_ylabel("added hospitable water (points)")
    _bare(ax, "y")
    return _save(fig, FIGURE)


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def _verdict(t: dict) -> str:
    if not t["clear"]:
        return "no detectable link"
    return "clear, as expected" if t["as_expected"] else "clear, opposite to what was expected"


def _times(b: dict) -> str:
    return f"{b['estimate']:.1f} [{b['lo']:.1f}, {b['hi']:.1f}]"


def write(res: dict | None = None, path: Path = REPORT) -> Path:
    res = res or load()
    plot(res)
    heat, storm, b = res["heat"], res["storm"], res["break_even"]
    tests = {k: r["test"] for part in (heat, storm) for k, r in part.items()}
    n = max(t["test"]["storms"] for t in storm.values())
    L = ["# Does the size of the event matter?", "",
         f"Generated {date.today()} by `picopast event-size`. Rules: `docs/accuracy_preregistration.md`, Part N, written before the index was split by any of these measures.", "",
         "## In short", ""]
    for k in heat:
        first, last = (heat[k]["against_normal"][i]["estimate"] for i in (0, 2))
        L.append(f"- **{WHAT[k]}:** {_verdict(tests[k])}. The lowest third goes with {pts(heat[k]['against_normal'][0])} points of hospitable water, the highest with "
                 f"{pts(heat[k]['against_normal'][2])}" + (f", {last / first:.1f} times as much." if tests[k]["clear"] and first < 0 else "."))
    L += [f"- **Cyclones:** {'no detectable link with wind, speed of travel or sea level' if not any(t['test']['clear'] for t in storm.values()) else 'see the table'}, over {n} storms. "
          "With so few storms a weak link would not show, so this is not proof of none.",
          f"- **How far from even?** Cyclones would have to reach {_times(b['story'])} times as much water as now, at the strength they have, to give back all that heatwaves take; "
          f"{_times(b['flat'])} times with the warming trend taken out. This is arithmetic on the share given back, not a forecast.", "",
          f"![Size of the event](figures/{FIGURE})", "", "## The five tests", "",
          "| Measure | Statistic | Result [95%] | Corrected p | Reading |", "| --- | --- | --- | --- | --- |"]
    for k, t in tests.items():
        value = f"{pts(t)} points" if k in heat else num(t)
        L.append(f"| {WHAT[k]} | {'highest minus lowest third' if k in heat else 'rank correlation with what the storm adds'} | {value} | {_p(t['holm_p'])} | {_verdict(t)} |")
    L += ["", "- *Strength* is the temperature above normal divided by the distance from normal to the 90th percentile: 1 is the limit of a heatwave, 2 a strong one. *Length* is counted up to the last heatwave day of the 8 days.",
          "- The comparison is made inside each sea and season. Water within 500 km of a storm in the same or the two earlier periods is left out.", "",
          "| Heatwave water | Third | Cell-periods | Against normal water (points) |", "| --- | --- | --- | --- |"]
    for k, r in heat.items():
        for name, c, s in zip(ranges(k, r["cuts"]), r["cell_periods"], r["against_normal"]):
            L.append(f"| {WHAT[k]} | {name} | {c:,} | {pts(s)} |")
    if "post_hoc" in res:
        P = res["post_hoc"]
        L += ["", "## Attempts to break the heatwave result (post hoc)", "", "Chosen after the result was seen; no verdict changes. Highest minus lowest third, in points.", "",
              "| Check | Strength | Length |", "| --- | --- | --- |"]
        rows = [("as planned", "zone", "test"), ("only within the same year", "zone", "same_year"), *[(s, "zone", s) for s in H.SEAS],
                ("the other measure held within its third", "zone", "other_held"), ("zone built from chlorophyll-a", "chlorophyll zone", "test"),
                ("chlorophyll-a, the other measure held", "chlorophyll zone", "other_held")]
        L += [f"| {label} | {pts(P[f]['strength'][key])} | {pts(P[f]['age'][key])} |" for label, f, key in rows]
        L.append("| heatwaves moved to a wrong year (mean, lowest, highest of 14) | " + " | ".join(
            num({"estimate": float(np.mean(m)), "lo": min(m), "hi": max(m)}, 1, 100) for m in (P["zone"][k]["moved"] for k in heat)) + " |")
        bad = [f"{WHAT[k].lower()} in the {s}" for k in heat for s in H.SEAS if not clear(P["zone"][k][s])]
        L += ["", "- Strong heatwaves are often long ones. With the other measure held, " +
              f"{abs(P['zone']['strength']['other_held']['estimate'] / tests['strength']['estimate']):.0%} of the link with strength stays and {abs(P['zone']['age']['other_held']['estimate'] / tests['age']['estimate']):.0%} of that with length."]
        L += [f"- Not clear on its own: {', '.join(bad)}."] if bad else []
    L += ["", "## What this does not show", "", "- **Cause.** More loss in hotter water fits a stronger lid on the nutrients, but weak winds could bring both.",
          "- **Where the loss would end.** The thirds say more goes with more; they do not say what a heatwave beyond those seen would do.",
          "- **Cells.** The index is a satellite estimate of one group; part of a loss can be paler cells and not fewer.", ""]
    path.write_text("\n".join(L))
    return path
