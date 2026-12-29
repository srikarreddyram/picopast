"""Figure and page for ``picopast moving-normal`` (rules: ``docs/accuracy_preregistration.md``, Part M)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from picopast import habitat as H
from picopast.habitat_report import GIVE, TAKE, _bare, _plt, _save, pts, share
from picopast.moving_normal import OUT, TREND

REPORT = Path("docs/reports/moving_normal.md")
FIGURE = "moving_normal.png"
NAMES = {"fixed": "Fixed normal, 1991–2020 (the story)", "moving": "Moving normal, the 30 years before", "flat": "Warming trend removed"}
READING = {"holds": "only a part comes back", "open": "open", "falls": "falls"}
LOWEST, HIGHEST = 0.07, 0.31                    # the range of the 17 other choices, as written in the rule


def load(root: Path = Path("data/interim")) -> dict | None:
    path = Path(root) / OUT.relative_to("data/interim") / "moving_normal.json"
    return json.loads(path.read_text()) if path.exists() else None


def back(t: dict) -> str:
    """'15% [5, 32]', or the plain words where the gain is not clear."""
    return share(t["Q4"]) if t["Q4"]["readable"] else "cannot be read"


def told(root: Path = Path("data/interim")) -> dict | None:
    """The numbers for the story, the paper and the panel answers; None where the check has not been run."""
    r = load(root)
    if r is None or not r["control"]["tests_same"]:
        return None
    out = {"warming": f"{r['warming']['per_decade']:.2f}"}
    for k, t in r["tests"].items():
        q = t["Q4"]
        out[k] = {"back": f"{100 * q['estimate']:.0f}% [{100 * q['lo']:.0f}–{100 * q['hi']:.0f}%]" if q["readable"] else None, "reading": r["verdict"][k],
                  "q1": pts(t["Q1"]), "q3": pts(t["Q3"]), "reach": f"{100 * q['reach']['heatwave']['estimate']:.0f}%", "strength": f"{abs(100 * q['strength']['heatwave']['estimate']):.0f}",
                  "times": f"{q['reach']['times']['estimate']:.1f}", "hot_storms": t["counts"]["B"]["storms"],
                  "inside": bool(q["readable"] and LOWEST <= round(q["estimate"], 2) <= HIGHEST and q["hi"] < 1),
                  "blocks": [f"{100 * b['heatwave']['estimate']:.1f}%" for b in r["reach"]["sea"][k]["blocks"]]}
    return out


# ---------------------------------------------------------------- figure

def plot(res: dict) -> Path:
    """The reach of heatwaves year by year with and without the warming, and the share given back in each version."""
    plt = _plt()
    fig = plt.figure(figsize=(12.8, 3.9))
    ax, bx = fig.add_axes((0.045, 0.13, 0.5, 0.7)), fig.add_axes((0.745, 0.2, 0.24, 0.63))
    sea = res["reach"]["sea"]
    for k, style, width in (("fixed", "-", 2.2), ("flat", (0, (4, 2)), 2.0)):
        y = sea[k]["yearly"]
        ax.plot([r["year"] for r in y], [100 * r["heatwave"] for r in y], color=TAKE, ls=style, lw=width, label={"fixed": "against the fixed normal", "flat": "with the warming trend removed"}[k])
    ax.set_title("Share of the sea in a heatwave on an average day, %", loc="left", fontweight="bold", fontsize=12.5)
    ax.set_xticks([1982, 1990, 1997, 2005, 2012, 2020, 2026])
    ax.set_ylim(0, None)
    ax.legend(frameon=False, loc="upper left", fontsize=11.5)
    _bare(ax, "y")
    for i, k in enumerate(NAMES):
        q = res["tests"][k]["Q4"]
        if not q["readable"]:
            bx.text(0, i, "cannot be read", va="center", fontsize=11.5)
            continue
        bx.plot([100 * q["lo"], 100 * q["hi"]], [i, i], color=GIVE, lw=2.4, solid_capstyle="butt")
        bx.plot(100 * q["estimate"], i, "o", ms=9, color=GIVE, mec="white", mew=1.2)
        bx.text(100 * q["estimate"], i - 0.17, f"{100 * q['estimate']:.0f}%", ha="center", va="bottom", fontsize=12, fontweight="bold")
    bx.axvline(100, color="black", lw=0.9)
    bx.set_yticks(range(len(NAMES)), ["fixed normal\n(the story)", "the 30 years\nbefore", "warming trend\nremoved"], fontsize=11.5)
    bx.set(ylim=(len(NAMES) - 0.5, -0.6), xlim=(0, max(105, 100 * max(t["Q4"]["hi"] for t in res["tests"].values() if t["Q4"]["readable"]) + 5)))
    bx.set_title("Share given back, % (100 = all of it)", loc="left", fontweight="bold", fontsize=12.5, x=-0.42)
    _bare(bx, "x")
    bx.spines["left"].set_visible(False)
    return _save(fig, FIGURE)


# ---------------------------------------------------------------- the page

def _judged(k: str, res: dict) -> str:
    t, v = res["tests"][k], res["verdict"][k]
    if v == "holds":
        return f"cyclones give back {back(t)}, so the claim that only a part comes back **holds**"
    if v == "falls":
        return f"cyclones give back {back(t)}, so the claim that only a part comes back **falls**"
    return f"cyclones give back {back(t)}, so the claim that only a part comes back is **open**: the data cannot tell the share from all of it" if t["Q4"]["readable"] \
        else "the balance cannot be read, so the claim is **open**"


def in_short(res: dict) -> list[str]:
    t, sea = res["tests"], res["reach"]["sea"]
    first, last = sea["fixed"]["blocks"][0], sea["fixed"]["blocks"][-1]
    f, g = sea["flat"]["blocks"][0], sea["flat"]["blocks"][-1]
    r = {k: x["Q4"]["reach"]["heatwave"] for k, x in t.items()}
    w = {k: x["Q4"]["strength"]["heatwave"] for k, x in t.items()}
    return [f"- **Without the warming trend** heatwaves reach {share(r['flat'])} of the study waters on an average day instead of {share(r['fixed'])}. Where they are they take {abs(100 * w['flat']['estimate']):.0f} points "
            f"instead of {abs(100 * w['fixed']['estimate']):.0f}. Then {_judged('flat', res)}. The story gives {back(t['fixed'])}.",
            f"- **Against the 30 years before each year** the reach is {share(r['moving'])}, and {_judged('moving', res)}.",
            f"- **How much of the growth is the warming?** Against the fixed normal the share of the sea in a heatwave rose from {share(first['heatwave'], 1)} in {first['from']}–{first['to']} to {share(last['heatwave'], 1)} in "
            f"{last['from']}–{last['to']}. With the trend removed it went from {share(f['heatwave'], 1)} to {share(g['heatwave'], 1)}.",
            f"- **Control:** with the fixed normal this code gives {'the story’s own flags on every cell and day' if not res['control']['flags_that_differ'] else str(res['control']['flags_that_differ']) + ' flags that differ from the story’s'} "
            f"({res['control']['flags'] / 1e6:.0f} million), and {'the same four numbers' if res['control']['tests_same'] else 'NOT the same four numbers'}."]


def table(res: dict) -> list[str]:
    L = ["| Version | Heatwave water against normal water (Q1), points | After a cyclone, heatwave water (Q3), points | Storms over heatwave water | Heatwaves take, where they are | Reach of heatwaves | "
         "Times the reach of cyclones | Share given back (Q4) | Only a part comes back? |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, name in NAMES.items():
        t = res["tests"][k]
        q = t["Q4"]
        L.append(f"| {name} | {pts(t['Q1'])} | {pts(t['Q3'])} | {t['counts']['B']['storms']} | {pts(q['strength']['heatwave'])} | {share(q['reach']['heatwave'], 1)} | "
                 f"{q['reach']['times']['estimate']:.1f} [{q['reach']['times']['lo']:.1f}, {q['reach']['times']['hi']:.1f}] | **{back(t)}** | {res['verdict'][k]} |")
    return L


def reach_table(res: dict) -> list[str]:
    sea = res["reach"]["sea"]
    L = ["| Years | Fixed normal | Warming trend removed | Moving normal | Cyclones |", "| --- | --- | --- | --- | --- |"]
    for i, b in enumerate(sea["fixed"]["blocks"]):
        moving = share(sea["moving"]["blocks"][0]["heatwave"], 1) if i == 2 else "needs 30 years before"
        L.append(f"| {b['from']}–{b['to']} | {share(b['heatwave'], 1)} | {share(sea['flat']['blocks'][i]['heatwave'], 1)} | {moving} | {share(b['cyclone'], 1)} |")
    return L


def write(res: dict | None = None) -> Path:
    res = res or load()
    plot(res)
    w, hot, seas = res["warming"], res["still_hot"], res["tests"]["flat"]["by_sea"]
    L = ["# Heatwaves without the warming", "",
         f"Generated {date.today().isoformat()} by `picopast moving-normal`. Rules: `docs/accuracy_preregistration.md`, Part M, committed on 29 December 2026 after the story was known and before any of these flags was made.", "",
         "**Why.** The story counts heatwaves against a fixed normal, 1991–2020. In a warming sea part of the warming then shows up as heatwave days. This page asks what remains of the story when it does not.", "",
         "**In short**", "", *in_short(res), "", f"![Heatwaves without the warming](figures/{FIGURE})", "",
         "## The four tests", "", "Only the heatwave flags change. The record, the waters, the storms, the normal state of the index and the draws are those of the story.", "", *table(res), "",
         "- *Holds:* heatwaves still take, and the interval of the share ends below 100%. *Open:* the interval includes 100%, or the gain is not clear. *Falls:* the interval lies above 100%.",
         f"- **The warming:** the sea north of 5°N warmed by {w['per_decade']:.2f} °C per decade in {TREND[0]}–{TREND[1]} ({w['lowest']:.2f} to {w['highest']:.2f} °C in nine tenths of its cells).",
         f"- Of the story's heatwave days since 2012, {100 * hot['flat']:.0f}% are still heatwave days without the trend, and {100 * hot['moving']:.0f}% against the 30 years before.",
         f"- By sea, without the trend, share given back: {'; '.join(f'{x} {back(seas[x])}' for x in H.SEAS)}.", "",
         "## Reach", "", "Share of the sea north of 5°N in a heatwave, or within 150 km of a cyclone of the past 64 days, on an average day.", "", *reach_table(res), "",
         "- The moving normal looks back 30 years. For 2012 to 2020 these years are older than 1991–2020, so it does not leave the warming out; it is the normal used in practice.", "",
         "## Which number to use", "",
         "The fixed normal stays the main version: it is the usual definition, the tests were planned with it, and algae live in the water as it is, warming included. For the narrower question of what heatwaves take "
         "*as events on top of the warming*, the version without the trend is the better one. Both belong in the paper.", "",
         "- The trend is a straight line per cell. If the sea warmed faster in some years than in others, a part of the warming is still counted as heatwaves.",
         "- Taking out the trend removes everything that grew steadily over 44 years, whatever its cause.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
