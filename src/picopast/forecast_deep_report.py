"""The page about the deep networks, built only from the saved scores. Rules: ``docs/accuracy_preregistration.md``, Part L."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import forecast_deep as D
from picopast.habitat_report import GIVE, GREY, LEAD, TAKE, _bare, _plt, _save, minus, num, share

PAGE = Path("docs/reports/forecast_deep.md")
FIGURE = "forecast_deep.png"
KIND = {"small U-Net": "U-Net, 16 filters in the first level", "U-Net": "U-Net, 32 filters", "U-Net, all inputs": "U-Net, 32 filters, with the ocean state and the cyclones",
        "ConvLSTM": "reads the last four periods one after the other", "plain network": "five layers of 3 × 3, no levels"}
WHERE = {"everywhere": "everywhere", "in heatwaves": "in heatwaves", "after cyclones": "up to 32 days after a cyclone, within 300 km"}
MODELS = {"network": "the network", "published": "**published model (boosted trees)**", "both": "the average of the two", "climatology": "the season", "persistence": "no change"}
EXPECTED = 0.03                                                 # L6: no gain in the Brier score above this
READING = {"the map": "most of the gain comes from seeing the map", "not the map": "most of the gain does not need the map", "not settled": "the parts of 2012–2019 disagree, so the control does not settle it",
           "no gain to explain": "there is no gain to explain"}


def cut(ratio: float) -> str:
    """0.98 -> '2.0% lower'."""
    x = 100 * (1 - ratio)
    return f"{abs(x):.1f}% {'lower' if x >= 0 else 'higher'}"


def verdict(f: dict) -> str:
    """L5 and L6 in one paragraph, for whatever came out."""
    v = [f[f"h{h}"]["verdict"] for h in D.F.LEADS]
    s = [f[f"h{h}"]["everywhere"]["network_over"]["published"]["brier_skill"] for h in D.F.LEADS]
    said = {"better": "is **better** than the published model", "worse": "is **worse** than the published model", "no clear difference": "shows **no clear difference** from the published model"}
    each = [f"{said[a]} for {LEAD[h] if h == 2 else 'the ' + LEAD[h]} (Brier skill over it {num(x, 3)})" for h, a, x in zip(D.F.LEADS, v, s)]
    inside = max(x["estimate"] for x in s) <= EXPECTED
    return (f"- **Tested once on 2020–2026.** The average of {len(f['h1']['passes'])} networks {each[0]}, and {each[1]}. "
            f"We had expected no gain above {100 * EXPECTED:.0f}%, and that {'was right' if inside else 'was wrong'}.")


def follows(f: dict) -> str:
    v = [f[f"h{h}"]["verdict"] for h in D.F.LEADS]
    stay = "The published forecast and the live series stay as they are, as the rule says"
    if v == ["better", "better"]:
        return f"- **What follows.** {stay}. The next version of the forecast should use the network."
    if "better" in v:
        return f"- **What follows.** {stay}. The rule asks for a gain at both leads before the next version changes, and there is one at only one of them."
    return (f"- **What follows.** {stay}. Seeing the whole map does not help here: boosted trees on 24 numbers per cell already use what the maps hold about the coming days.")


def of_the_gain(reached: float | None) -> str:
    """0.31 -> '31%'; a control that is no better than the trees reaches nothing of the gain."""
    return "–" if reached is None else "nothing" if reached <= 0 else f"{100 * reached:.0f}%"


def only_just(c: dict) -> str:
    """What stands behind the rule's reading where the control reached about half of the gain."""
    close = [LEAD[h] if h == 2 else f"the {LEAD[h]}" for h in D.F.LEADS if D.near_half(c[f"h{h}"]["reached"])]
    if not close:
        return ""
    return (f" For {' and '.join(close)} this is close to the half at which the rule draws its line: there about half of the gain comes from seeing the map and half from the way networks learn.")


def is_it_the_map(c: dict) -> str:
    """L7 in one paragraph, for whatever came out."""
    one, two = (c[f"h{h}"] for h in D.F.LEADS)
    said = (f"At both leads {READING[one['reading']]}" if one["reading"] == two["reading"] else f"For the {LEAD[1]}, {READING[one['reading']]}; for {LEAD[2]}, {READING[two['reading']]}")
    return (f"- **Is it the map, or the way networks learn?** A control with as many weights per layer that sees only its own cell reaches {of_the_gain(one['reached'])} of the best network's gain over the trees for the {LEAD[1]} "
            f"and {of_the_gain(two['reached'])} for {LEAD[2]}, inside 2012–2019. {said}.{only_just(c)}")


def plot(res: dict) -> Path:
    """The choice on the left, the one test on the right."""
    from matplotlib.lines import Line2D

    plt = _plt()
    f, c = res["final"], res["control"]
    rows = [*res["choice"], {"name": "own cell only\n(control)", **{h: {"ratio": c[h]["ratio"]["control"]} for h in ("h1", "h2")}}]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.6, 4.4))
    fig.subplots_adjust(0.125, 0.15, 0.985, 0.83, wspace=0.42)
    for y, r in enumerate(rows):
        for h, fill, dy in zip(D.F.LEADS, (True, False), (-0.14, 0.14)):
            x = 100 * (r[f"h{h}"]["ratio"] - 1)
            colour = GIVE if x < 0 else TAKE
            a.plot(x, y + dy, "o" if fill else "s", ms=8, color=colour if fill else "white", mec=colour, mew=1.7)
    a.set_yticks(range(len(rows)), [r["name"] for r in rows], fontsize=12)
    a.get_yticklabels()[0].set_fontweight("bold")
    a.axhline(len(rows) - 1.5, color=GREY, lw=0.8, ls=(0, (2, 3)))
    a.set_title("The choice, 2012–2019", loc="left", fontweight="bold", fontsize=13)
    a.set_xlabel("Brier score against the published settings (left is better)", fontsize=12)
    wide = 1.25 * max(abs(100 * (r[f"h{h}"]["ratio"] - 1)) for r in rows for h in D.F.LEADS)
    a.set(xlim=(-wide, wide), ylim=(len(rows) - 0.5, -0.5))
    lines = [(WHERE[w].split(",")[0].replace("up to 32 days after a cyclone", "after cyclones"), w, "network_over") for w in WHERE] + [("average of both", "everywhere", "both_over_published")]
    for y, (_, w, what) in enumerate(lines):
        for h, fill, dy in zip(D.F.LEADS, (True, False), (-0.14, 0.14)):
            s = f[f"h{h}"][w][what]
            s = (s["published"] if what == "network_over" else s)["brier_skill"]
            colour = GIVE if s["lo"] > 0 else TAKE if s["hi"] < 0 else GREY
            b.plot([100 * s["lo"], 100 * s["hi"]], [y + dy] * 2, color=colour, lw=2, solid_capstyle="round")
            b.plot(100 * s["estimate"], y + dy, "o" if fill else "s", ms=8, color=colour if fill else "white", mec=colour, mew=1.7)
    b.set_yticks(range(len(lines)), [x[0] for x in lines], fontsize=12)
    b.set_ylim(len(lines) - 0.5, -0.5)
    b.set_title(f"The test, 2020–2026: {f['best']}", loc="left", fontweight="bold", fontsize=13)
    b.set_xlabel("Brier skill over the published model (right is better)", fontsize=12)
    for ax in (a, b):
        ax.axvline(0, color="black", lw=0.9)
        ax.xaxis.set_major_formatter(lambda v, _: minus(f"{v:+g}%") if v else "0")
        ax.tick_params(axis="x", labelsize=12)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
    fig.legend(handles=[Line2D([], [], ls="none", marker=m, ms=7, color="black" if k == 0 else "white", mec="black", mew=1.4, label=LEAD[h]) for k, (m, h) in enumerate(zip("os", D.F.LEADS))],
               loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=12, handletextpad=0.1, columnspacing=1.4)
    return _save(fig, FIGURE)


def lines(res: dict) -> list[str]:
    rows, f = res["choice"], res["final"]
    best, last = rows[0], rows[-1]
    if best["name"] != f["best"]:
        raise ValueError(f"the test was run with {f['best']}, but the choice says {best['name']}")
    both = [f[f"h{h}"]["everywhere"]["both_over_published"]["brier_skill"] for h in D.F.LEADS]
    L = ["# Would a deep network that sees the whole map forecast better?", "",
         f"Generated {date.today().isoformat()} by `picopast forecast-deep`. Rules: `docs/accuracy_preregistration.md`, Part L, committed before any of these networks was trained.", "",
         "**The question.** The published forecast looks at one cell at a time: boosted trees read 24 numbers per cell. A convolutional network sees the whole map at once "
         "and could learn how patches of good water move and spread. Does that help?", "",
         "**In short**", "",
         f"- **Five networks, compared inside 2012–2019.** The best is the **{best['name']}**, with a Brier score {cut(best['score'])} than that of the published settings; the last is the "
         f"{last['name']} ({cut(last['score'])}).",
         verdict(f), is_it_the_map(res["control"]), follows(f),
         f"- **The average of the network and the trees** has a Brier skill over the trees of {num(both[0], 3)} and {num(both[1], 3)} (without a verdict, as the rule says).", "",
         f"![Networks](figures/{FIGURE})", "", "Lines are 95% intervals. Blue: clearly better than the published model. Orange: clearly worse. Grey: no clear difference.", "",
         "## The choice", "",
         "Two years at a time are predicted from the other six; three networks per part, averaged. The years 2020–2026 were not used.", "",
         "| Network | What it is | Weights | Next 8 days: Brier | against the published settings | better in | Days 9 to 16: Brier | against the published settings | better in |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        cells = [minus(f"{x['brier']:.4f} | {100 * (x['ratio'] - 1):+.1f}% | {x['parts_better']} of {x['parts']} parts") for x in (r["h1"], r["h2"])]
        L.append(f"| {'**' + r['name'] + '**' if r is best else r['name']} | {KIND[r['name']]} | {res['weights'][r['name']]:,} | {' | '.join(cells)} |")
    L.append(f"| published settings | boosted trees, one cell at a time | – | {best['h1']['present_brier']:.4f} | – | – | {best['h2']['present_brier']:.4f} | – | – |")
    c = res["control"]
    L += ["", "## A control: the map, or the way networks learn?", "",
          "Networks do not only see more than the trees, they also learn in another way: several are averaged, and each stops when a year left aside says so. The control learns in the same way and has as many weights per "
          "layer as the plain network, but every cell is treated on its own. It gets what the trees get, the means over 3 × 3 and 7 × 7 cells included. Rule: L7, written before it was trained. It was no candidate.", "",
          "| Model | Next 8 days: Brier | against the published settings | Days 9 to 16: Brier | against the published settings |", "| --- | --- | --- | --- | --- |"]
    for k, name in (("trees", "published settings (trees)"), ("control", "**own cell only**"), ("twin", D.TWIN), ("best", f"{best['name']}, the best")):
        if k != "twin" or best["name"] != D.TWIN:
            L.append(f"| {name} | " + " | ".join(minus(f"{c[h]['brier'][k]:.4f} | " + ("–" if k == "trees" else f"{100 * (c[h]['ratio'][k] - 1):+.1f}%")) for h in ("h1", "h2")) + " |")
    L += ["", f"The control was behind the best network in {c['h1']['behind_in']} and {c['h2']['behind_in']} of {c['h1']['parts']} parts. For the {LEAD[1]}: {READING[c['h1']['reading']]}. For {LEAD[2]}: {READING[c['h2']['reading']]}.{only_just(c)}",
          "", "## The one test, 2020–2026", "", "| Model | Next 8 days: right | Brier | Days 9 to 16: right | Brier |", "| --- | --- | --- | --- | --- |"]
    for k, name in MODELS.items():
        v = [f[f"h{h}"]["everywhere"]["level"][k] for h in D.F.LEADS]
        L.append(f"| {name} | " + " | ".join(f"{share(x['right'], 1)} | {x['brier']['estimate']:.4f}" for x in v) + " |")
    L += ["", f"{f['h1']['cells']:,} cell-periods for the next 8 days, {f['h2']['cells']:,} for days 9 to 16: the same cells as in the published test. Its published scores were found again before anything was compared.",
          "", "| Where | Lead | Cells | Brier skill of the network over the published model | More cells right, points |", "| --- | --- | --- | --- | --- |"]
    for w, name in WHERE.items():
        for h in D.F.LEADS:
            x = f[f"h{h}"][w]
            L.append(f"| {name} | {LEAD[h]} | {x['cells']:,} | {num(x['network_over']['published']['brier_skill'], 3)} | {num(x['network_over']['published']['right_gain'], 2, 100)} |")
    L += years(res["years"], f["best"]) if "years" in res else []
    L += ["", "## How the networks learned", "",
          "- The same numbers as the published model, laid out as maps of 100 × 200 cells. What a cloud hides is 0, and a second map says where that is so.",
          f"- Cross-entropy over the cells that the satellite saw, eight periods per step, at most {D.PASSES} passes. Every network leaves one of its training years aside and keeps the pass "
          "that is best there. In half of the training maps a random rectangle is hidden, as a cloud would hide it.",
          f"- For the test {len(f['h1']['passes'])} networks were averaged; they kept pass {_and(f['h1']['passes'])} for the next 8 days and pass {_and(f['h2']['passes'])} for days 9 to 16."]
    return L


def years(y: dict, best: str) -> list[str]:
    """Year by year, looked at after the result."""
    one, two = y["h1"], y["h2"]
    L = ["", "## Does one year carry the gain?", "",
         f"Looked at after the result; no part of the rules. The {best} has the lower Brier score in {one['better_in']} of {len(one['years'])} years for the {LEAD[1]} and in {two['better_in']} of {len(two['years'])} for {LEAD[2]}. "
         f"With whole years redrawn, the strictest way we have, its Brier skill over the published model is {num(one['whole_years'], 3)} and {num(two['whole_years'], 3)}.", "",
         "| Year | Cells | Next 8 days: published | network | difference | Days 9 to 16: published | network | difference |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for a, b in zip(one["years"], two["years"]):
        L.append(f"| {a['year']} | {a['cells']:,} | " + " | ".join(minus(f"{x['published']:.4f} | {x['network']:.4f} | {100 * (x['network'] / x['published'] - 1):+.1f}%") for x in (a, b)) + " |")
    return L


def _and(v: list[int]) -> str:
    return ", ".join(map(str, v[:-1])) + f" and {v[-1]}" if len(v) > 1 else str(v[0])


def report(res: dict | None = None) -> Path:
    res = res or json.loads((D.OUT / "summary.json").read_text())
    if not np.isfinite([r["score"] for r in res["choice"]]).all():
        raise ValueError("a candidate has no score")
    plot(res)
    PAGE.write_text("\n".join(lines(res)).rstrip() + "\n")
    return PAGE
