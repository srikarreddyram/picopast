"""Figure and page for ``picopast early-years`` (rules: ``docs/accuracy_preregistration.md``, Parts G and H)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast.config import Config
from picopast.confusion_report import ci, pct
from picopast.early_years import OUT, TWICE
from picopast.habitat_compare import MIN_STORMS
from picopast.habitat_report import GIVE, TAKE, _bare, _plt, _save, minus, pts, share
from picopast.ship_checks_report import rho

REPORT = Path("docs/reports/early_years.md")
FIGURE = "early_years.png"
ROWS = {"story": "The story, 2012–2026\n(present record)", "control": "Same years,\nearly record", "early": "1997–2011,\nearly record"}
TESTS = {"Q1": "Heatwave water against normal water (Q1)", "Q2": "Cyclone over normal water (Q2)", "Q3": "Cyclone over heatwave water (Q3)"}


def load() -> dict:
    return json.loads((OUT / "early_years.json").read_text())


def one(s: dict, digits: int = 1) -> str:
    return pts(s, digits)


def gap(x: dict) -> str:
    return minus(f"{x['diff']:+.2f} [{x['diff_lo']:+.2f}, {x['diff_hi']:+.2f}]")


# ---------------------------------------------------------------- the figure

def plot(res: dict) -> Path:
    """Three rows (story, control, early years) by four panels: the two strengths, the reach and the share given back."""
    plt = _plt()
    fig, axes = plt.subplots(1, 4, figsize=(12.8, 3.5), sharey=True)
    fig.subplots_adjust(0.135, 0.17, 0.985, 0.80, wspace=0.12)
    titles = ("Heatwave, no cyclone", "Cyclone over normal water", "Reach on an average day", "Given back by cyclones")
    units = ("change in hospitable water, points",) * 2 + ("share of the study waters, %", "share of the heatwave loss, %")

    def mark(ax, y, s, colour, k=100.0, text="{:+.0f}", up=9):
        ax.plot([k * s["lo"], k * s["hi"]], [y, y], color=colour, lw=2.2, solid_capstyle="butt")
        ax.plot(k * s["estimate"], y, "o", ms=9, color=colour, mec="white", mew=1.4)
        ax.annotate(minus(text.format(k * s["estimate"])), (k * s["estimate"], y), xytext=(0, up), textcoords="offset points", ha="center",
                    va="bottom" if up > 0 else "top", fontsize=12, fontweight="bold")

    for y, part in enumerate(ROWS):
        t = res[part]
        mark(axes[0], y, t["Q1"], TAKE)
        mark(axes[1], y, t["Q2"], GIVE)
        mark(axes[2], y, t["Q4"]["reach"]["heatwave"], TAKE, text="{:.0f}%")
        mark(axes[2], y, t["Q4"]["reach"]["cyclone"], GIVE, text="{:.0f}%", up=-9)
        if t["Q4"]["readable"]:
            mark(axes[3], y, t["Q4"], GIVE, text="{:.0f}%")
        else:
            axes[3].text(0.5, y, "cannot be read", ha="center", va="center", fontsize=11.5, style="italic", transform=axes[3].get_yaxis_transform())
    for ax, title, unit in zip(axes, titles, units):
        ax.set_title(title, loc="left", fontweight="bold", fontsize=12.5)
        ax.set_xlabel(unit, fontsize=11)
        ax.axvline(0, color="#6b6a63", lw=0.9)
        ax.set_ylim(2.6, -0.6)
        ax.margins(x=0.14)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
    axes[0].set_yticks(range(3), list(ROWS.values()), fontsize=12)
    from matplotlib.lines import Line2D

    fig.legend(handles=[Line2D([], [], color=c, marker="o", ms=7, lw=2, label=t) for c, t in ((TAKE, "heatwaves"), (GIVE, "cyclones"))],
               loc="upper right", bbox_to_anchor=(0.985, 1.01), ncol=2, frameon=False, fontsize=12)
    return _save(fig, FIGURE)


# ---------------------------------------------------------------- the words

def headline(res: dict) -> list[str]:
    """The control first: without it the early years are shown without a reading."""
    c, e, r, p = res["control"], res["early"], res["reading"], res["prediction"]
    out = [f"- **The instrument, tested first.** In the story's own years the early record gives {one(c['Q1'])} points for heatwaves (story {one(res['story']['Q1'])}) and "
           f"{one(c['Q2'])} for cyclones (story {one(res['story']['Q2'])}). " + ("It sees both steps, so it is **fit to test the story**." if res["fit"] else
           "It does not see both steps, so it is **not fit to test the story**: the years 1997 to 2011 are shown below without a reading.")]
    if not res["fit"]:
        return out
    words = {"holds": "holds", "contradicts the story": "contradicts the story", "cannot tell": "cannot tell"}
    out += [f"- **Heatwaves take, in years the index never saw: {words[r['Q1']['reading']]}.** 1997 to 2011: {one(e['Q1'])} points.",
            f"- **Cyclones give, in years the index never saw: {words[r['Q2']['reading']]}.** 1997 to 2011: {one(e['Q2'])} points, from {e['counts']['C']['storms']} storms.",
            f"- **Cyclones over heatwave water (Q3): {r['Q3']['reading']}.** " + (f"{one(e['Q3'])} points." if r["Q3"]["reading"] != "not enough data" else
            f"Only {e['counts']['B']['storms']} storms met heatwave water then; {MIN_STORMS} are needed.")]
    q = e["Q4"]
    if q["readable"]:
        out.append(f"- **The balance.** Heatwaves reached {share(q['reach']['heatwave'], 1)} of the study waters on an average day, cyclones {share(q['reach']['cyclone'], 1)}. Cyclones gave back "
                   f"**{share(q)}** of the loss; in the story it is {share(res['story']['Q4'])}.")
        out.append(f"- **The prediction written down before** (cyclones gave back at least {TWICE:.0f} times the story's share, about {100 * p['expected']:.0f}% expected): "
                   f"**{'borne out' if p['borne_out'] else 'not borne out'}**.")
    else:
        out.append("- **The balance cannot be read** in these years: the heatwave loss is not clearly above zero in enough draws. The prediction made before "
                   f"(at least {TWICE:.0f} times the story's share) cannot be tested.")
    return out


def tests_table(res: dict) -> list[str]:
    rows = [("**The story, 2012–2026**", res["story"]), ("Control: early record, 2012–2026", res["control"]), ("**Early record, 1997–2011**", res["early"])]
    rows += [(f"1997–2011 {k}" if not k.startswith("with several") else k[0].upper() + k[1:], t) for k, t in res["beside"].items()]
    L = ["| Years and record | Heatwave water (Q1) | Cyclone, normal water (Q2) | Cyclone, heatwave water (Q3) | Given back (Q4) | Storms: normal / heatwave water |", "| --- | --- | --- | --- | --- | --- |"]
    for name, t in rows:
        few = t["counts"]["B"]["storms"] < MIN_STORMS
        L.append(f"| {name} | {one(t['Q1'])} | {one(t['Q2'])} | {one(t['Q3'])}{' (too few storms)' if few else ''} | {share(t['Q4']) if t['Q4']['readable'] else 'cannot be read'} | "
                 f"{t['counts']['C']['storms']} / {t['counts']['B']['storms']} |")
    return L


def write(cfg: Config, res: dict | None = None) -> Path:
    res = res or load()
    plot(res)
    e, c, a, o = res["early"], res["control"], res["accuracy"], res["old_counts"]
    west, east = H.SEAS
    index = o["index"]
    L = ["# The story in years the index has never seen, 1997 to 2011", "",
         f"Generated {date.today().isoformat()} by `picopast early-years`. Rules: `docs/accuracy_preregistration.md`, Parts G and H, committed before any picoeukaryote value of these years existed for our two seas.", "",
         "The story rests on 2012 to 2026, the years of one satellite. ESA's merged record (OC-CCI) starts in September 1997. A model that sees only its colours, the place and the season learned PACE's estimate, "
         "and gives an *early record* from 1997 on. So the story can be tested on 14 more years, with other storms and other heatwaves.", "", "**In short**", "", *headline(res), "",
         f"![Early years](figures/{FIGURE})", "", "Points with 95% intervals; whole years are redrawn. The middle row is the control: the same years as the story, seen by the early record.", "",
         "## 1. The four tests", "", *tests_table(res), ""]
    if res["fit"]:
        L += ["| Test in 1997–2011 | Reading | p after Holm | Does its interval hold the story's value? |", "| --- | --- | --- | --- |"]
        for q, name in TESTS.items():
            r = res["reading"][q]
            L.append(f"| {name} | {r['reading']} | {_p(r.get('holm_p'))} | {'' if 'story_inside' not in r else 'yes' if r['story_inside'] else 'no'} |")
        L.append(f"| Balance (Q4) | {res['reading']['Q4']['reading']} | {_p(res['reading']['Q4'].get('holm_p'))} |  |")
        L.append("")
    L += [f"- *Holds*: the interval lies on the story's side of 0 and p after Holm is below 0.05. *Not enough data*: fewer than {MIN_STORMS} storms.",
          f"- Early years minus the control: {one(res['gap']['Q1'])} points for heatwaves, {one(res['gap']['Q2'])} for cyclones.",
          f"- Comparing water only inside one year, which takes slow changes out: {one(e['same_year_Q1'])} points in 1997–2011, {one(c['same_year_Q1'])} in the control, {one(res['story']['same_year_Q1'])} in the story.",
          "- \"In the story's own waters\" uses the 2012–2026 study waters; \"against the story's normal state\" takes the usual state from 2012–2019. The main row uses the waters, storms and normal state of its own years.", "",
          f"| 1997–2011 by sea | {west} | {east} |", "| --- | --- | --- |"]
    for q, name in TESTS.items():
        cells = []
        for s in H.SEAS:
            t = e["by_sea"][s]
            n = t["counts"]["C" if q == "Q2" else "B"]["storms"] if q != "Q1" else 99
            cells.append(one(t[q]) if n >= MIN_STORMS else f"{one(t[q])} ({n} storms: too few)")
        L.append(f"| {name} | {cells[0]} | {cells[1]} |")
    q4 = e["Q4"]
    L += ["", "| Balance | The story | Control | 1997–2011 |", "| --- | --- | --- | --- |"]
    three = [res["story"]["Q4"], c["Q4"], q4]
    for name, pick in (("Reach of heatwaves, average day", lambda t: share(t["reach"]["heatwave"], 1)), ("Reach of cyclones, average day", lambda t: share(t["reach"]["cyclone"], 1)),
                       ("Heatwave strength, points", lambda t: one(t["strength"]["heatwave"])), ("Cyclone strength, points", lambda t: one(t["strength"]["cyclone"])),
                       ("Share given back", lambda t: share(t) if t["readable"] else "cannot be read")):
        L.append(f"| {name} | {' | '.join(pick(t) for t in three)} |")
    L += ["", "## 2. How good is the early record?", "",
          "It sees six colours and no sunlight; the present record sees five colours and sunlight. Both learned on the same pixels. The error is that against PACE, in log10 units.", "",
          "| Tested on | Error, early record | Error, present record | Early record is worse by | ρ, early / present | Right side of the middle value: early / present / season alone |", "| --- | --- | --- | --- | --- | --- |"]
    for test, name in (("places", "places it never saw"), ("times", "months it never saw")):
        x, y = a[test]["early"], a[test]["present"]
        cut = {k: -x["error_cut"][k] for k in ("estimate", "lo", "hi")}
        worse = minus(f"{100 * cut['estimate']:.1f}% [{100 * cut['hi']:.1f}, {100 * cut['lo']:.1f}]")
        L.append(f"| {name} | {x['rmse']:.3f} | {y['rmse']:.3f} | {worse} | {x['rho']:.2f} / {y['rho']:.2f} | "
                 f"{pct(x['right'])} / {pct(y['right'])} / {pct(x['right_season'])} |")
    seen = res["seen"]
    first = {int(y): v for y, v in seen.items()}
    early = [v for y, v in first.items() if y <= 2011]
    late = [v for y, v in first.items() if y >= 2012]
    L += ["", f"- Share of the study waters with a value per 8-day period: {100 * np.mean([v['cells'] for v in early]):.0f}% in 1997–2011 and {100 * np.mean([v['cells'] for v in late]):.0f}% in 2012–2026. "
          f"The poorest year is {min(first, key=lambda y: first[y]['cells'])} ({100 * min(v['cells'] for v in first.values()):.0f}%).",
          f"- Colours outside the range the model saw in training: {100 * np.mean([v['outside'] for v in early]):.1f}% of the pixels in 1997–2011, {100 * np.mean([v['outside'] for v in late]):.1f}% in 2012–2026.",
          "- Agreement with the present record in 2012–2026: " + "; ".join(f"{s} {100 * x['share']:.0f}%" for s, x in res["agreement"].items()) + " of the cells and periods both see carry the same mark, hospitable or not.", "",
          "## 3. The older ship counts, in their own week", "",
          "Check C compared the counts of 1993–2005 with an average map of their season, because no satellite of ours saw those years. The early record did. These are **not new counts**: what is new is the right week.", "",
          f"- {o['samples']} surface samples of 2000 to 2005 give {o['stations']} stations; {o['matched']} have a satellite value ({', '.join(f'{v} from {_when(k)}' for k, v in sorted(o['periods_used'].items(), key=lambda x: int(x[0])))}).",
          f"- **Early record: ρ = {rho(index)}: {o['verdict'].replace('_', ' ')}.** Ranked inside each month, runs of ten stations redrawn.",
          f"- Chlorophyll alone: ρ = {rho(o['chl'])}. Difference: {gap(o['difference'])}.",
          f"- High or low side of the month's middle station: right for {ci(o['matrices'][0]['score']['right'])} of the stations; chlorophyll {pct(o['matrices'][0]['rivals']['chlorophyll alone']['right'])}; 50% is guessing.", "",
          "| Month of the cruise | Stations | ρ, early record | ρ, chlorophyll | Picoeukaryotes, cells/mL (10th, middle, 90th percentile) |", "| --- | --- | --- | --- | --- |"]
    for m, x in index["each"].items():
        s = o["months"][m]["ship"]
        L.append(f"| {m} | {x['n']} | {_r(x['rho'])} | {_r(o['chl']['each'][m]['rho'])} | {s['p10']:,.0f}, {s['median']:,.0f}, {s['p90']:,.0f} |")
    L += ["", "## 4. What this page cannot say", "",
          "- The early record learned from PACE, as the present one did. Both carry the same rule about colour, so they are two satellites and one idea.",
          "- Storms and heatwaves come from the same track file and temperature product in both eras.",
          "- Before July 2002 one satellite (SeaWiFS) carries most of the merged record; the row \"with several satellites\" shows the years after that alone.",
          "- Fourteen years hold few storms over heatwave water. That is the point of the comparison, and also its limit.", "",
          "Data: OC-CCI version 6.0 (European Space Agency, https://www.oceancolour.org), IBTrACS storm tracks, NOAA OISST; ship counts BCO-DMO 793451. `picopast early-years --fetch` downloads the files again.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT


def _p(p) -> str:
    return "" if p is None else "< 0.001" if p < 0.001 else f"{p:.3f}"


def _r(x: float) -> str:
    return minus(f"{x:+.2f}") if np.isfinite(x) else "n/a"


def _when(k) -> str:
    return {0: "their own 8-day period", 1: "the one before", 2: "the one after"}[int(k)]
