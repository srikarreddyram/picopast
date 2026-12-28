"""Reports for the accuracy questions of 28 December 2026: more satellites, other seas, model settings.

Rules: ``docs/accuracy_preregistration.md``, Parts B, C and E. A sentence that states a result is chosen here from the
result files, so a rerun with other results cannot leave an old sentence behind.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import model_settings as S
from picopast import new_inputs as N
from picopast import other_seas as C
from picopast import second_record as B
from picopast.config import Config
from picopast.confusion import OUT
from picopast.confusion_report import ci, pct
from picopast.habitat_report import GIVE, GREY, TAKE, _bare, _plt, _ramp, _save, minus

DOCS = Path("docs/reports")
NEW_INPUTS, OTHER_SEAS, SETTINGS = DOCS / "new_inputs.md", DOCS / "other_seas.md", DOCS / "model_settings.md"
LABEL = {"peuk": "Picoeukaryotes", "syn": "*Synechococcus* (exploratory)", "pro": "*Prochlorococcus* (exploratory)"}
TESTS = ("places", "times")


def _head(title: str, command: str, part: str, extra: str = "") -> list[str]:
    return [f"# {title}", "", f"Generated {date.today().isoformat()} by `picopast {command}`. Rules: `docs/accuracy_preregistration.md`, "
            f"Part {part}, committed before any of these comparisons was run.{extra}", ""]


def signed(x: dict, digits: int = 1, scale: float = 100, unit: str = "%") -> str:
    """A change with its interval: '+1.6% [+1.4, +1.9]'."""
    return minus(f"{scale * x['estimate']:+.{digits}f}{unit} [{scale * x['lo']:+.{digits}f}, {scale * x['hi']:+.{digits}f}]")


def less(x: dict) -> str:
    """How much lower an error is, in words: '1.8% [1.6, 2.0] lower' (or higher, if it is)."""
    if x["estimate"] >= 0:
        return minus(f"{100 * x['estimate']:.1f}% [{100 * x['lo']:.1f}, {100 * x['hi']:.1f}] lower")
    return minus(f"{-100 * x['estimate']:.1f}% [{-100 * x['hi']:.1f}, {-100 * x['lo']:.1f}] higher")


def plain(x: dict, digits: int = 2) -> str:
    return minus(f"{x['estimate']:.{digits}f} [{x['lo']:.{digits}f}, {x['hi']:.{digits}f}]")


def _list(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


# ---------------------------------------------------------------- Part B: more satellites

def plot_new_inputs(res: dict) -> Path:
    """How much lower the error is with each added input, on places and on times the model never saw."""
    from matplotlib.lines import Line2D

    plt = _plt()
    names = [c for c in N.CANDIDATES if c in res["candidates"]]
    fig, ax = plt.subplots(figsize=(9.6, 1.6 + 0.62 * len(names)))
    fig.subplots_adjust(0.235, 0.62 / (1.6 + 0.62 * len(names)), 0.985, 1 - 0.42 / (1.6 + 0.62 * len(names)))
    ends = [100 * res["candidates"][c][t]["error_cut"][k] for c in names for t in TESTS for k in ("lo", "hi")]
    lo, hi = min(-1.0, min(ends) - 0.6), max(6.0, max(ends) + 1.0)
    ax.axvspan(100 * N.PASS, hi, color="#eef4fc", zorder=0)
    ax.axvline(100 * N.PASS, color=GIVE, lw=1.2, ls=(0, (5, 3)))
    ax.axvline(0, color="black", lw=0.9)
    for y, c in enumerate(names):
        r = res["candidates"][c]
        colour = GREY if c in N.INFORMATION_ONLY else GIVE if r["passes"] else TAKE
        for t, dy, fill in (("places", -0.14, colour), ("times", 0.14, "white")):
            x = {k: 100 * v for k, v in r[t]["error_cut"].items()}
            ax.plot([x["lo"], x["hi"]], [y + dy] * 2, color=colour, lw=2.2, solid_capstyle="butt")
            ax.plot(x["estimate"], y + dy, "o" if t == "places" else "s", ms=8.5, color=fill, mec=colour, mew=1.8)
    ax.set(xlim=(lo, hi), ylim=(len(names) - 0.45, -0.72), yticks=range(len(names)))
    ax.set_yticklabels([N.NAMES[c] + ("\n(information only)" if c in N.INFORMATION_ONLY else "") for c in names], fontsize=12)
    ax.xaxis.set_major_formatter(lambda v, _: minus(f"{v:g}%"))
    ax.tick_params(axis="x", labelsize=12)
    ax.set_xlabel("how much lower the error is than the present model's, 95% interval", fontsize=12)
    ax.text(100 * N.PASS + 0.08, -0.52, "both must lie here to pass", fontsize=11, va="center")
    _bare(ax, "x")
    ax.spines["left"].set_visible(False)
    fig.legend(handles=[Line2D([], [], ls="none", marker="o", ms=8, color="black", label="places it never saw"),
                        Line2D([], [], ls="none", marker="s", ms=8, color="white", mec="black", mew=1.6, label="times it never saw")],
               loc="upper right", bbox_to_anchor=(0.985, 1.0), ncol=2, frameon=False, fontsize=12, handletextpad=0.2)
    return _save(fig, "new_inputs.png")


def candidate_rows(res: dict) -> list[str]:
    L = ["| Model | Error on new places | lower by [95%] | Error on new times | lower by [95%] | Right side of the middle, places | times | "
         "Reading |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c, r in res["candidates"].items():
        if c == "present":
            cut, word = ("–", "–"), "in use"
        else:
            cut = tuple(signed(r[t]["error_cut"]) for t in TESTS)
            word = "information only" if c in N.INFORMATION_ONLY else "**passes**" if r["passes"] else "fails"
        L.append(f"| {N.NAMES[c]} | {r['places']['rmse']:.4f} | {cut[0]} | {r['times']['rmse']:.4f} | {cut[1]} | {pct(r['places']['right'], 1)} | "
                 f"{pct(r['times']['right'], 1)} | {word} |")
    return L


def why_failed(r: dict) -> str:
    """Which part of the rule a candidate misses."""
    cut = {t: r[t]["error_cut"] for t in TESTS}
    worse = [f"{less(c)} on {t}" for t, c in cut.items() if c["estimate"] < 0]
    short = [f"{100 * c['estimate']:.1f}% on {t}" for t, c in cut.items() if 0 <= c["estimate"] < N.PASS]
    unclear = [t for t, c in cut.items() if c["estimate"] >= 0 and c["lo"] <= 0]
    return "; ".join(([f"its error is {_list(worse)}"] if worse else []) + ([f"less than 3% lower: {_list(short)}"] if short else [])
                     + ([f"the interval reaches 0 on {_list(unclear)}"] if unclear else []))


def new_inputs_lines(res: dict) -> list[str]:
    """The summary: what passed, what did not, and what it would mean for the index."""
    can = {c: r for c, r in res["candidates"].items() if c in N.CANDIDATES and c not in N.INFORMATION_ONLY}
    base = res["candidates"]["present"]
    L, ok = [], [c for c in can if can[c]["passes"]]
    if ok:
        named = {"occci": "OC-CCI, ESA's record of all colour satellites together", "all": "all three additions at once"}
        L.append(f"- **{'Yes' if len(ok) == 1 else 'Yes, with ' + str(len(ok)) + ' of the ' + str(len(can)) + ' candidates'}.** " + " ".join(
            f"With {named.get(c, N.NAMES[c].lstrip('+ '))}, the error is {less(can[c]['places']['error_cut'])} on places and "
            f"{less(can[c]['times']['error_cut'])} on times the model never saw." for c in ok))
    elif can:
        best = max(can, key=lambda c: min(can[c][t]["error_cut"]["estimate"] for t in TESTS))
        r = can[best]
        L += [f"- **None of the {len(can)} candidates tested passes,** so the record stays as it is." if not res["missing"] else
              f"- **None of the {len(can)} candidates tested so far passes.** Still to come: "
              + _list([N.NAMES[c].lstrip("+ ") for c in res["missing"]]) + ".",
              f"- **The nearest is {N.NAMES[best].lstrip('+ ')}:** its error is {less(r['places']['error_cut'])} on places and "
              f"{less(r['times']['error_cut'])} on times. The rule asks for at least 3% in both."]
    if can:
        top = max(can, key=lambda c: can[c]["places"]["right"]["estimate"] + can[c]["times"]["right"]["estimate"])
        L.append(f"- **In plain terms:** the present model puts {pct(base['places']['right'], 1)} (places) and {pct(base['times']['right'], 1)} (times) of the "
                 f"pixels on the right side of the middle value. The best candidate gets {pct(can[top]['places']['right'], 1)} and "
                 f"{pct(can[top]['times']['right'], 1)}. The season alone gets {pct(base['places']['right_season'], 1)} and "
                 f"{pct(base['times']['right_season'], 1)}.")
    if "noaa20" in res["candidates"]:
        r = res["candidates"]["noaa20"]
        L.append(f"- **A second VIIRS (NOAA-20) would help:** its error is {less(r['places']['error_cut'])} and {less(r['times']['error_cut'])}. It started in 2018, "
                 "so it cannot serve a record from 2012. This was fixed beforehand; it is shown as information.")
    return L


# ---------------------------------------------------------------- Part B: the second record

QUESTIONS = {"Q1": "Heatwave water against normal water", "Q2": "After a cyclone, over normal water", "Q3": "After a cyclone, over heatwave water"}


def short_name(c: str) -> str:
    return "Suomi NPP " + N.NAMES[c].replace("+ all three", "+ OC-CCI + MODIS-Aqua + neighbouring pixels")


def plot_second_record(res: dict) -> Path:
    """The yearly mean of new minus present in each sea. A step outside the band could pass for a climate signal."""
    from matplotlib.lines import Line2D

    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.9), sharey=True)
    fig.subplots_adjust(0.075, 0.11, 0.99, 0.80, wspace=0.06)
    look = dict(zip(res["candidates"], ((TAKE, "s"), (GIVE, "o"))))
    top = max(0.15, 1.25 * max(r[s]["largest"] for r in res["candidates"].values() for s in B.SEAS))
    for ax, sea in zip(axes, B.SEAS):
        ax.axhspan(-B.LIMIT, B.LIMIT, color="#eef4fc", zorder=0)
        ax.axhline(0, color="black", lw=0.9)
        for c, r in res["candidates"].items():
            y = sorted((int(k), v) for k, v in r[sea]["distance"].items())
            ax.plot(*zip(*y), color=look[c][0], lw=2.0, marker=look[c][1], ms=7, mec="white", mew=1.2)
        ax.set(xlim=(2011.5, 2026.5), ylim=(-top, top), xticks=range(2012, 2027, 2))
        ax.yaxis.set_major_formatter(lambda v, _: minus(f"{v:+.2f}") if abs(v) > 1e-9 else "0")
        ax.tick_params(labelsize=12)
        _bare(ax, "y")
        ax.set_title(sea, loc="left", fontsize=13, fontweight="bold")
    axes[0].set_ylabel("step against the mean\nof all years (SD)", fontsize=12)
    axes[0].text(2011.7, -B.LIMIT + 0.004, "steady means inside the band", fontsize=11, va="bottom")
    fig.legend(handles=[Line2D([], [], color=look[c][0], lw=2, marker=look[c][1], ms=7, mec="white", label=short_name(c)) for c in res["candidates"]],
               loc="upper left", bbox_to_anchor=(0.065, 1.0), ncol=2, frameon=False, fontsize=12)
    return _save(fig, "second_record.png")


def points(x: dict) -> str:
    """A change in the share of hospitable water, in points of area."""
    return signed(x, 0, 100, "")


def same_answers(tests: dict) -> bool:
    """Do the story's four tests read the same on both records?"""
    return all(tests["present"]["verdicts"][q]["reading"] == tests["second"]["verdicts"][q]["reading"] for q in ("Q1", "Q2", "Q3", "Q4"))


def second_in_short(res: dict) -> list[str]:
    """The second record in one line, for the top of the page."""
    if not res["chosen"]:
        return ["- **No record made with more satellites is steady over the years,** so the present one stays alone."]
    t = res["tests"]
    return [f"- **The story {'holds' if same_answers(t) else 'does not hold in every point'} on a full record made with more satellites:** cyclones give back "
            f"{ci(t['second']['Q4'])} of what heatwaves take, against {ci(t['present']['Q4'])} on the present record."]


def second_record_section(res: dict) -> list[str]:
    """What the second record is, whether it is steady, and whether the story survives on it."""
    L = ["## A second record: does the story hold on it?", "",
         f"Each addition that passes got a full record for 2012 to 2026 ({res['periods']} periods): same settings, same training pixels, same scale, a value "
         "wherever the present record has one. The present record stays the one of the story, the app and the forecasts. The second is a check on it.", "",
         "### Is it steady?", "",
         "Satellites age and come and go. If the new record drifted against the present one, that could pass for a climate signal. So no yearly mean "
         f"of the difference may lie more than {B.LIMIT:.2f} SD from the mean of all years. (Heatwaves shift the index by 0.19 to 0.25 SD.)", "",
         "| Record | Sea | Largest yearly step (SD) | Year | Steady |", "| --- | --- | --- | --- | --- |"]
    for c, r in res["candidates"].items():
        for s in B.SEAS:
            step = minus(f"{r[s]['distance'][str(r[s]['worst'])]:+.3f}")
            L.append(f"| {short_name(c)} | {s} | {step} | {r[s]['worst']} | {'yes' if r[s]['steady'] else '**no**'} |")
    L += ["", "![Yearly steps of the second record](figures/second_record.png)", ""]
    gone = {k: v for k, v in res["missing_inputs"].items() if v}
    if gone:
        L += ["Periods without a file of the added satellite, left to the model: " + ", ".join(
            f"{N.NAMES[k].lstrip('+ ')} {v} of {res['periods']}" for k, v in gone.items()) + ".", ""]
    if not res["chosen"]:
        return L + ["**None is steady, so the present record stays alone.**", ""]
    t, c = res["tests"], res["chosen"]
    a, b = t["present"], t["second"]
    same = same_answers(t)
    L += [f"**Chosen by the rule: {short_name(c)}.**", "", "### The story's four tests on it", "",
          ("**The story holds.** All four tests give the same answer on the second record." if same else
           "**The second record changes an answer:** " + "; ".join(
               f"{q}: \"{a['verdicts'][q]['reading']}\" becomes \"{b['verdicts'][q]['reading']}\"" for q in ("Q1", "Q2", "Q3", "Q4")
               if a["verdicts"][q]["reading"] != b["verdicts"][q]["reading"]) + "."), "",
          "Same waters, storms, circles, normal years and resampling. Changes are in points of area that is hospitable.", "",
          "| Question | Present record | Second record |", "| --- | --- | --- |"]
    L += [f"| {w} | {points(a[q])} | {points(b[q])} |" for q, w in QUESTIONS.items()]
    L += [f"| Share of the heatwave loss that cyclones give back | {ci(a['Q4'])} | {ci(b['Q4'])} |",
          f"| The same, cell by cell | {ci(a['cell_by_cell']['change']['ratio'])} | {ci(b['cell_by_cell']['change']['ratio'])} |", "",
          "- The two records agree on hospitable or not in " + " and ".join(
              f"{100 * v['share']:.0f}% of the {s}" for s, v in t["agreement"].items()) + "."]
    f = res.get("forecast")
    if f:
        L.append("- The forecast, trained and tested again on the second record (information): right "
                 + " and ".join(f"{pct(f[h]['levels']['full model']['right'])} {d} days ahead" for h, d in (("h1", 8), ("h2", 16)))
                 + f"; the season alone {pct(f['h1']['levels']['climatology']['right'])}.")
    return L + [""]


def report_new_inputs(cfg: Config) -> Path:
    res = json.loads((N.OUT / "results_peuk.json").read_text())
    second = B.OUT / "second_record.json"
    again = json.loads(second.read_text()) if second.exists() else None
    plot_new_inputs(res)
    L = _head("More satellites for the picoeukaryote index", "new-inputs", "B")
    L += ["**The question.** The index is learned from one satellite (Suomi NPP: five colours). Would another satellite, or the pixels next door, "
          "bring it closer to PACE's estimate?", "", "**In short**", "", *new_inputs_lines(res), *(second_in_short(again) if again else []), "",
          "![Error with each added input](figures/new_inputs.png)", "",
          "Dots: places the model never saw. Squares: times it never saw. A candidate must lie right of the dashed line in both.", "",
          "## All candidates", "", *candidate_rows(res), "",
          f"- Tested on the same {res['pixels']:,} pixels in {res['periods']} periods of the PACE years. The error is the typical distance from PACE's "
          "estimate in log10.", "- The truth here is PACE's estimate, a model and not a count. A lower error means closer to PACE.",
          "- Sea temperature, storms, heatwaves, nutrients and maps of other weeks were left out on purpose: they would build the effects we "
          "test into the index."]
    fails = {c: r for c, r in res["candidates"].items() if c in N.CANDIDATES and c not in N.INFORMATION_ONLY and not r["passes"]}
    if fails:
        L += ["", "Why the others fail:" if len(fails) < len(res["candidates"]) - 2 else "Why they fail:", ""]
        L += [f"- {N.NAMES[c].lstrip('+ ')}: {why_failed(r)}." for c, r in fails.items()]
    if again:
        plot_second_record(again)
        L += ["", *second_record_section(again)[:-1]]
    L += ["", "## What each addition can see", "", "| Added input | Periods on disk | Pixels with a value |", "| --- | --- | --- |"]
    single = {s: r for c, r in res["candidates"].items() for s, v in r["seen"].items() if c != "all" for r in [v]}
    for s, seen in single.items():
        L.append(f"| {N.NAMES[s].lstrip('+ ')} | {res['coverage'][s]} of {res['periods']} | {100 * seen:.0f}% |")
    if "aqua" in single:
        L += ["", f"MODIS-Aqua: NASA lists no 8-day files after the period that starts on {N.LAST['aqua']:%-d %B %Y}, so "
              f"{res['periods'] - res['exists']['aqua']} periods have no Aqua input. They stay in the test. A record that leans on Aqua would lose it from "
              "June 2026 on."]
    others = [g for g in ("syn", "pro") if (N.OUT / f"results_{g}.json").exists()]
    if others:
        L += ["", "## The two other groups (information)", "", "Both stay exploratory whatever this table shows.", ""]
        for g in others:
            L += [f"**{LABEL[g]}**", "", *candidate_rows(json.loads((N.OUT / f"results_{g}.json").read_text())), ""]
    NEW_INPUTS.write_text("\n".join(L).rstrip() + "\n")
    return NEW_INPUTS


# ---------------------------------------------------------------- Part C: other seas

ROWS = {"as it is": "The model as it is\n(both Indian seas)", **{f"colour, {s}": f"{s}\nteaches" for s in C.SEAS}}


def _ink(rgba) -> str:
    """Black or white, whichever stands out more on this shade."""
    c = np.where(np.array(rgba[:3]) <= 0.04045, np.array(rgba[:3]) / 12.92, ((np.array(rgba[:3]) + 0.055) / 1.055) ** 2.4)
    return "black" if c @ (0.2126, 0.7152, 0.0722) > 0.18 else "white"


def plot_other_seas(res: dict) -> Path:
    """Who teaches (rows) and where it is tested (columns): rank agreement on the left, share on the right side on the right."""
    from matplotlib.patches import Rectangle

    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.3))
    fig.subplots_adjust(0.135, 0.02, 0.995, 0.80, wspace=0.06)
    for k, (ax, key, title, low, high) in enumerate((
            (axes[0], "rho", "Rank agreement with PACE (0 is none, 1 is perfect)", 0.0, 1.0),
            (axes[1], "balanced", "On the right side of the middle (50% is guessing)", 0.5, 1.0))):
        v = np.array([[res["scores"][m][s][key]["estimate"] for s in C.SEAS] for m in ROWS])
        im = ax.imshow(v, cmap=_ramp("seas", ["#f4f8fd", "#bcd7f7", "#6aa6ec", GIVE, "#0e3d7e"]), vmin=low, vmax=high, aspect="auto")
        for i, m in enumerate(ROWS):
            for j, s in enumerate(C.SEAS):
                x = res["scores"][m][s]
                ink = _ink(im.cmap(im.norm(v[i, j])))
                big = f"{v[i, j]:.2f}" if key == "rho" else f"{100 * v[i, j]:.0f}%"
                small = plain(x[key]).split(" ", 1)[1] if key == "rho" else ci(x[key]).split(" ", 1)[1]
                ax.text(j, i - 0.09, minus(big), ha="center", va="center", fontsize=17, fontweight="bold", color=ink)
                ax.text(j, i + 0.27, small, ha="center", va="center", fontsize=11, color=ink)
                if not x["carries_over"]:                                      # said with a mark, not only with the shade
                    ax.add_patch(Rectangle((j - 0.455, i - 0.40), 0.91, 0.80, fill=False, ec=TAKE, lw=2.6, ls=(0, (4, 2))))
        ax.set_xticks(range(3), C.SEAS, fontsize=13)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(ROWS)), list(ROWS.values()) if not k else [], fontsize=13)
        ax.set_xticks(np.arange(4) - 0.5, minor=True)
        ax.set_yticks(np.arange(len(ROWS) + 1) - 0.5, minor=True)
        ax.grid(which="minor", color="white", linewidth=4)
        ax.axhline(0.5, color="white", lw=9)
        ax.tick_params(which="both", length=0)
        for side in ax.spines.values():
            side.set_visible(False)
        ax.set_title(title, loc="left", fontsize=13, fontweight="bold", pad=10)
    fig.text(0.135, 0.955, "Tested in:", fontsize=13)
    failed = [x for m in ROWS for x in res["scores"][m].values() if not x["carries_over"]]
    fig.text(0.995, 0.955, "dashed frame: does not carry over" if failed else "every one of them carries over", fontsize=13, ha="right")
    return _save(fig, "other_seas.png")


def map_example(res: dict) -> str:
    """The South China Sea at the satellites' own 4.6 km: PACE, our VIIRS model, and where they disagree."""
    from matplotlib.colors import ListedColormap, Normalize

    from picopast.zone_maps import MARGIN_TICKS, RIGHT, WRONG, Page, margin_colours

    e = res["example"]
    with np.load(OUT / "other_seas_example.npz") as z:
        truth, guess, lat, lon = (z[k] for k in ("truth", "guess", "lat", "lon"))
    a, b = pd.Timestamp(e["start"]), pd.Timestamp(e["end"])
    when = f"{a.day}–{b.day} {b:%B %Y}" if a.month == b.month else f"{a.day} {a:%B} – {b.day} {b:%B %Y}"
    p = Page((105, 121, 0, 23), 1, 3, 3, 13, f"The index in a sea its model never saw: South China Sea, {when}",
             f"Right for {100 * e['right']:.0f}% of the pixels that both satellites saw. One pixel is 4.6 km.", step=5.0)
    cmap, norm = margin_colours()
    p.map(p.axes[0], truth, cmap, norm, "PACE's estimate", None, lat, lon)
    p.map(p.axes[1], guess, cmap, norm, "Our model from VIIRS", None, lat, lon)
    same = np.where(np.isfinite(truth), (truth > 0) == (guess > 0), np.nan)
    p.map(p.axes[2], same, ListedColormap([WRONG, RIGHT]), Normalize(0, 1), "Where they disagree (black)", None, lat, lon)
    ticks, words = MARGIN_TICKS
    p.key(cmap, norm, ticks, [w.replace("threshold", "middle") for w in words], ("low for this sea", "high for this sea"),
          (("box", "white", "no view, near land, or another sea"), ("box", WRONG, "disagree"), ("box", RIGHT, "agree")))
    return p.save("south_china_sea.png", cmap).name


def verdict(x: dict) -> str:
    return "**carries over**" if x["carries_over"] else "does not carry over"


def why_not(x: dict) -> str:
    """Which part of the rule is missed."""
    out = []
    if x["rho"]["estimate"] < C.RHO or x["rho"]["lo"] <= 0:
        out.append(f"ρ is {plain(x['rho'])}, the rule asks for 0.40 with its lower end above 0")
    if x["balanced"]["estimate"] < C.RIGHT or x["balanced"]["lo"] <= 0.5:
        out.append(f"the balanced share right is {ci(x['balanced'])}, the rule asks for 60% with its lower end above 50%")
    return "; ".join(out)


def counted_there() -> str:
    """What the cells counted in the South China Sea say, if ``picopast ship-checks`` has compared them."""
    f = OUT / "ship_checks_new.json"
    south = json.loads(f.read_text()).get("south") if f.exists() else None
    if not south:
        return "Cells counted there are a check of their own (`ship_checks_new.md`)."
    x = south["groups"]["peuk"]
    word = {"consistent": "they agree with the colour rule", "not consistent": "they do not agree with the colour rule",
            "inconclusive": "they cannot settle it"}[x["verdict"]]
    a, b = ({"estimate": x["all"][k]["rho"], "lo": x["all"][k]["lo"], "hi": x["all"][k]["hi"]} for k in ("index", "chl"))
    d = x["deep"]
    deep = f"; where the sea is deeper than 200 m, {d['index']['rho']:.2f} and {d['chl']['rho']:.2f}"
    return (f"Cells were counted there on seven cruises of 2006 to 2012, before PACE: {word} (ρ = {plain(a)}, {x['all']['index']['n']} stations; plain "
            f"chlorophyll {plain(b)}{deep}; `ship_checks_new.md`).")


def other_seas_lines(res: dict) -> list[str]:
    a = res["scores"]["as it is"]
    x, home = a[C.AWAY], res["scores"]["as it is, taught in the South China Sea"][C.AWAY]
    L = []
    if x["carries_over"]:
        L.append(f"- **The index carries over to the South China Sea.** A model that never saw this sea puts {ci(x['right'])} of its pixels on the "
                 f"right side of the middle value and ranks them well (ρ = {plain(x['rho'])}).")
    else:
        L.append(f"- **The index does not carry over to the South China Sea** by the rule fixed beforehand: {why_not(x)}.")
    word = "better than" if x["balanced"]["lo"] > x["season_balanced"] else "worse than" if x["balanced"]["hi"] < x["season_balanced"] else "no clearer than"
    cost = round(100 * (home["right"]["estimate"] - x["right"]["estimate"]))
    L.append(f"- There it is {word} that sea's own season, which gets {100 * x['season_right']:.0f}% right. A model trained in the South China Sea gets "
             f"{ci(home['right'])}, so " + (f"never having seen this sea costs {cost} point{'s' if cost > 1 else ''}." if cost > 0 else
                                            "never having seen this sea costs nothing."))
    L.append("- **At home,** in months it never saw: " + "; ".join(f"{s} {ci(a[s]['right'])}, ρ = {plain(a[s]['rho'])}" for s in C.HOME) + ".")
    pairs = [(t, s) for t in C.SEAS for s in C.SEAS if s != t]
    good = [(t, s) for t, s in pairs if res["scores"][f"colour, {t}"][s]["carries_over"]]
    L.append(f"- **One sea teaches another with colour and light alone:** {len(good)} of the {len(pairs)} pairs carry over"
             + ("." if len(good) == len(pairs) else (": " + "; ".join(f"{t} to {s}" for t, s in good) + "." if good else ".")))
    L.append(f"- **What this does not show.** The yardstick is PACE's estimate, a model and not a count. {counted_there()} In our own box the ship counts of "
             "1993–2005 support the index in the Arabian Sea; those of 2015–2019 in the east do not.")
    return L


def pair_table(res: dict, kind: str) -> list[str]:
    L = ["| Taught in | " + " | ".join(f"Tested in the {s}" for s in C.SEAS) + " |", "| --- | --- | --- | --- |"]
    for t in C.SEAS:
        cells = []
        for s in C.SEAS:
            x = res["scores"][f"{kind}, {t}"][s]
            text = f"{ci(x['balanced'])}, ρ {plain(x['rho'])}"
            cells.append(f"*{text}*" if s == t else text + ("" if x["carries_over"] else " (does not carry over)"))
        L.append(f"| {t} | " + " | ".join(cells) + " |")
    return L


def report_other_seas(cfg: Config, res: dict | None = None) -> Path:
    res = res or json.loads((OUT / "other_seas.json").read_text())
    plot_other_seas(res)
    pic, a, e = map_example(res), res["scores"]["as it is"], res["example"]
    L = _head("Does the index work in other seas?", "other-seas", "C")
    L += ["**The question.** Our model learned what PACE sees from VIIRS in the Arabian Sea and the Bay of Bengal. Does it still work in a sea it has never "
          "seen, and can one sea teach another?", "", "**In short**", "", *other_seas_lines(res), "", "![Who teaches whom](figures/other_seas.png)", "",
          "Rows: where the model learned. Columns: where it was tested, always in months it never saw. The first row is the model behind the story. The other "
          "rows use colour and light only, because place cannot carry over to another sea.", "",
          f"![South China Sea](figures/hd/{pic})", "",
          f"The period with the most pixels seen by both satellites ({e['start']} to {e['end']}, {e['pixels']:,} pixels), picked by rule. Blue: above the "
          "sea's middle value, orange: below. Each map uses its own middle value, as the hospitable zones do.", "",
          "## The model as it is", "",
          "| Sea | Pixels | ρ [95%] | Share right | Balanced share right | Season alone (share right) | Error against the season | Reading |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s in C.SEAS:
        x = a[s]
        error = {"estimate": -x["skill"]["estimate"], "lo": -x["skill"]["hi"], "hi": -x["skill"]["lo"]}
        L.append(f"| {s}{'' if s in C.HOME else ' (never seen)'} | {x['pixels']:,} | {plain(x['rho'])} | {ci(x['right'])} | {ci(x['balanced'])} | "
                 f"{100 * x['season_right']:.0f}% | {signed(error, 0)} | {verdict(x)} |")
    L += ["", "An index carries over if ρ is at least 0.40 (lower end above 0) and the balanced share right at least 60% (lower end above 50%). Error against the "
          "season: −10% means a typical error one tenth smaller than the season's.", "",
          "## One sea teaches another", "", "Colour and light only (balanced share right, ρ). In italics: tested at home, in other months.", "",
          *pair_table(res, "colour"), "", "With the season added:", "", *pair_table(res, "colour and season"), "",
          "## If the limit is a fixed value", "",
          "Above, high and low are judged against the middle of the model's own estimates in that sea. Judged against PACE's middle value instead, a shift in "
          "level counts as an error too:", "", "| Sea | Own middle | PACE's middle | Average shift (log10) |", "| --- | --- | --- | --- |"]
    for s in C.SEAS:
        L.append(f"| {s} | {ci(a[s]['balanced'])} | {ci(a[s]['fixed_balanced'])} | {minus('{:+.2f}'.format(a[s]['bias']))} |")
    o = res["sst_choice"]
    L += ["", "## How it was done", "",
          f"- {res['periods']} periods of 8 days from {res['first']} to {res['last']} that all three seas share; up to {C.PER_SEA:,} pixels per sea and period, "
          "at least 25 km from land.",
          "- Five time parts, each predicted from the others, one period dropped on each side. Intervals: runs of four periods redrawn.",
          "- South China Sea: 0–23°N, 105–121°E, without the Sulu and Celebes Seas.",
          f"- PACE's estimate needs a sea temperature for one of its three groups. In the South China Sea it is OISST instead of CMC. In our own box this swap "
          f"leaves {100 * o['in_both']:.1f}% of the chosen pixels the same.", ""]
    OTHER_SEAS.write_text("\n".join(L).rstrip() + "\n")
    return OTHER_SEAS


# ---------------------------------------------------------------- Part E: model settings

def _relative(done: dict) -> pd.DataFrame:
    """Error of each alternative against the present settings, in percent (below 0 is better)."""
    p = done[S.PRESENT]
    d = pd.DataFrame({k: {t: 100 * (v[t] / p[t] - 1) for t in TESTS} for k, v in done.items()}).T
    return d.assign(mean=d.mean(axis=1)).sort_values("mean")


def plot_settings(record: dict, forecast: pd.DataFrame) -> Path:
    """Every alternative against the present settings: the record's model on the left, the forecast's on the right."""
    from matplotlib.lines import Line2D

    plt = _plt()
    d = _relative(record)
    f = forecast.assign(change=-100 * forecast["cut"]).pivot(index="name", columns="lead", values="change")
    f = f.assign(mean=f.mean(axis=1)).sort_values("mean")
    n = max(len(d), len(f))
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 1.5 + 0.33 * n))
    fig.subplots_adjust(0.135, 0.13, 0.99, 0.87, wspace=0.42)
    for ax, x, cols, title in ((axes[0], d, TESTS, "The record's model"), (axes[1], f, [c for c in f.columns if c != "mean"], "The forecast's model")):
        wide = float(np.nanmax(np.abs(x[list(cols)].to_numpy())))
        edge = min(1.12 * wide, 12.0)
        ax.axvline(0, color="black", lw=0.9)
        for y, (_, row) in enumerate(x.iterrows()):
            for c, marker, fill in zip(cols, "os", (True, False)):
                v = row[c]
                if abs(v) > edge:                                          # far off the scale: say so instead of squeezing the rest
                    ax.annotate(minus(f"{v:+.0f}%"), (np.sign(v) * edge, y), xytext=(-4, 0), textcoords="offset points", fontsize=11, ha="right",
                                va="center")
                    continue
                colour = GIVE if v < 0 else TAKE if v > 0 else "black"
                ax.plot(v, y, marker, ms=7.5, color=colour if fill else "white", mec=colour, mew=1.6)
        ax.set_yticks(range(len(x)), list(x.index), fontsize=12)
        for label in ax.get_yticklabels():
            label.set_fontweight("bold" if label.get_text() == S.PRESENT else "normal")
        ax.set(xlim=(-edge, edge), ylim=(len(x) - 0.4, -0.6))
        ax.xaxis.set_major_formatter(lambda v, _: minus(f"{v:+g}%") if v else "0")
        ax.tick_params(axis="x", labelsize=12)
        ax.set_title(title, loc="left", fontweight="bold", fontsize=13)
        ax.set_xlabel("error against the present settings (left is better)", fontsize=12)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
    for ax, words in zip(axes, (("new places", "new times"), ("next 8 days", "days 9 to 16"))):
        ax.legend(handles=[Line2D([], [], ls="none", marker=m, ms=7, color="black" if k == 0 else "white", mec="black", mew=1.4, label=w)
                           for k, (m, w) in enumerate(zip("os", words))], loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=2, frameon=False,
                  fontsize=12, handletextpad=0.1, columnspacing=1.0, borderaxespad=0.1)
    return _save(fig, "model_settings.png")


def _words(p: dict) -> str:
    """LightGBM settings as a reader's list."""
    out = [f"{p['n_estimators']} trees", f"rate {p['learning_rate']:g}", f"{p['num_leaves']} leaves", f"at least {p['min_child_samples']} rows per leaf"]
    if p.get("subsample", 1) < 1:
        out.append(f"{100 * p['subsample']:.0f}% of the rows")
    if p.get("colsample_bytree", 1) < 1:
        out.append(f"{100 * p['colsample_bytree']:.0f}% of the inputs per tree")
    return ", ".join(out)


def configurations(interim: Path = Path("data/interim")) -> list[str]:
    """Every fitted model in the project with the settings the code uses, read from the code."""
    from picopast import reconstruct, route_d, storms_analysis, stress_model
    from picopast.habitat_forecast import classifier

    d = json.loads((interim / "route_d" / "results.json").read_text())
    storms = json.loads((interim / "stress" / "model_results.json").read_text())["counts"]["storms"]
    rows = [("Record (picoeukaryote index)", "LightGBM", _words(reconstruct._lgbm().get_params()), "compared below"),
            ("Zone forecast", "LightGBM classifier", _words(classifier().get_params()), "compared below"),
            ("Route D (ship-trained map)", "LightGBM", _words(route_d.LGBM), f"not tuned: {d['n_train_complete']:,} stations, none in the Indian Ocean"),
            ("Energy stress after a storm", "LightGBM, and ridge regression (penalty 1)", _words(stress_model.LGBM),
             f"not tuned: only {storms} storms; the model failed its gate"),
            ("Storm responses (cyclone × heatwave)", "LightGBM, and ridge regression (penalty 1)", _words(storms_analysis.LGBM),
             "not tuned; carries no claim"),
            ("Index one to three months ahead", "ridge regression", "penalty 1", "not tuned; failed its gate"),
            ("Route B (spectrum from five bands)", "neural network", "two layers of 64, stops early", "not tuned; not used for the record")]
    return ["| Model | Kind | Settings | Checked |", "| --- | --- | --- | --- |"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]


def settings_lines(res: dict) -> list[str]:
    order, final = pd.Series(res["ranking"]), res["final"]
    best = final["best"]
    L = [f"- **The record's model.** {len(order) - 1} alternatives were compared inside the first 18 months of the PACE years. "
         + ("The present settings came out best." if best == S.PRESENT else
            f"The best was **{best}**, with an average error {100 * (1 - order[best]):.1f}% below that of the present settings.")]
    if best != S.PRESENT:
        a, b = (final[t]["error_cut"] for t in ("places", "months"))
        L.append(f"- **Tested once on data kept aside:** {best} against the present settings: error {less(a)} on new places and {less(b)} on "
                 "the last six months. "
                 + ("It passes the rule (at least 1% in both, intervals clear of 0), so it is used in the second record only." if final["replaces"]
                    else "The rule asks for at least 1% in both with intervals clear of 0, so **the present settings stay**."))
    f = pd.DataFrame(res["forecast"])
    if len(f):
        q = f.groupby("name")["cut"].mean().sort_values(ascending=False)
        top = q.index[0]
        L.append("- **The forecast's model.** "
                 + ("The present settings are the best of those tried." if top == S.PRESENT else
                    f"The best of those tried is **{top}**: its Brier score is {100 * q.iloc[0]:.1f}% lower on average over both leads "
                    "(years inside 2012–2019).")
                 + " The published forecast was scored once on 2020–2026 and is not replaced.")
    return L


def report_settings(cfg: Config, res: dict | None = None) -> Path:
    res = res or json.loads((S.OUT / "summary.json").read_text())
    f = pd.DataFrame(res["forecast"])
    plot_settings(res["record"], f)
    d, final = _relative(res["record"]), res["final"]
    L = _head("Are the model settings right?", "model-settings", "E")
    L += ["**The question.** The settings of our models were set once and never tuned. Would other settings, or another kind of model, do better?", "",
          "**In short**", "", *settings_lines(res), "", "![Settings](figures/model_settings.png)", "",
          "Each row is one alternative. Left of 0 means a lower error than the present settings.", "",
          "## Every model in the project", "", *configurations(), "",
          "All settings were fixed before the first run. A model that failed its gate was not tuned afterwards: tuning on a failed test is how a "
          "failure turns into a false success.", "",
          "## The record's model", "",
          "Compared on 5 March 2024 to 4 September 2025 only, so the last months stay unseen. New places: three folds of 2° blocks. New times: "
          "three parts of these months, each predicted from the others.", "",
          "| Settings | Error on new places | Error on new times | Both, against the present |", "| --- | --- | --- | --- |"]
    for name, row in d.iterrows():
        v = res["record"][name]
        label = f"**{name}**" if name == S.PRESENT else name
        L.append(f"| {label} | {v['places']:.4f} | {v['times']:.4f} | " + ("–" if name == S.PRESENT else minus(f"{row['mean']:+.1f}%")) + " |")
    if final["best"] != S.PRESENT:
        L += ["", f"### {final['best']} against the present settings, tested once", "",
              "| Test | Error lower than the present by [95%] | Right side of the middle: gain [95%] | Skill of the alternative against the season |",
              "| --- | --- | --- | --- |"]
        for t, words in (("places", "new places (five folds of 2° blocks, all months)"), ("months", "the last six months")):
            L.append(f"| {words} | {signed(final[t]['error_cut'])} | {signed(final[t]['right_gain'], unit=' points')} | {plain(final[t]['skill'])} |")
    if len(f):
        L += ["", "## The forecast's model", "",
              "Whole years inside 2012–2019: two years at a time are predicted from the other six. The years 2020–2026, on which the forecast was "
              "published, were not used.", "",
              "| Lead | Settings | Brier score | against the present | better in | Share right |", "| --- | --- | --- | --- | --- | --- |"]
        for lead, g in f.groupby("lead"):
            for _, r in g.sort_values("brier").iterrows():
                here = r["name"] == S.PRESENT
                L.append(f"| {'next 8 days' if lead == 1 else 'days 9 to 16'} | {'**' + r['name'] + '**' if here else r['name']} | {r['brier']:.4f} | "
                         + ("–" if here else minus(f"{-100 * r['cut']:+.1f}%")) + f" | {'–' if here else str(r['parts_better']) + ' of 4 parts'} | "
                         f"{100 * r['right']:.1f}% |")
            season = g.iloc[0]
            L.append(f"| {'next 8 days' if lead == 1 else 'days 9 to 16'} | the season alone | {season['season_brier']:.4f} | | | "
                     f"{100 * season['season_right']:.1f}% |")
    if res.get("nitrate"):
        L += ["", *nitrate_lines(res["nitrate"])]
    SETTINGS.write_text("\n".join(L).rstrip() + "\n")
    return SETTINGS


def nitrate_lines(x: dict) -> list[str]:
    """Route D with nitrate read between the 1-degree cells (post hoc)."""
    drop = {g: v["nearest"]["rho"] - v["between"]["rho"] for g, v in x.items()}
    worst = max(drop, key=drop.get)
    held = [g for g, v in x.items() if v["between"]["verdict"] == v["nearest"]["verdict"]]
    L = ["## Route D and its nitrate map (post hoc)", "",
         "Found while reading the scripts: Route D takes nitrate from the nearest cell of a 1° map, which draws square tiles into its maps. Here nitrate is read "
         "between the cells instead, for training and for the maps, and the model is checked against the same ship counts of 1993–2005.", "",
         "| Group | ρ as published | ρ with smooth nitrate | Verdict now | Step across cell edges, before | after |", "| --- | --- | --- | --- | --- | --- |"]
    for g, v in x.items():
        a, b = v["nearest"], v["between"]
        L.append(f"| {LABEL[g]} | {_rho(a)} | {_rho(b)} | {b['verdict']} | {a['edge']:.1f} × | {b['edge']:.1f} × |")
    L += ["", f"- {'All three groups keep' if len(held) == len(x) else 'Not every group keeps'} their verdict. The agreement falls most for {LABEL[worst]}, "
              f"from {x[worst]['nearest']['rho']:.2f} to {x[worst]['between']['rho']:.2f}: part of it rested on how nitrate was read.",
          "- The step across a cell edge is given as a multiple of the step inside a cell; 1 means no tiles.",
          "- The published Route D maps stay as they are. They are exploratory, and no claim of the story rests on them."]
    return L


def _rho(s: dict) -> str:
    return minus(f"{s['rho']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]")


__all__ = ["report_new_inputs", "report_other_seas", "report_settings"]
