"""Figures and report for ``picopast confusion`` (rules: ``docs/accuracy_preregistration.md``, Part D)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast.confusion import GROUPS, NAMES, OUT, SCORES
from picopast.habitat_report import FIG, _plt, _ramp

REPORT = Path("docs/reports/confusion_matrices.md")
#: matrices of the later parts, in the same form: file -> the keys that lead to them
EXTRA = (("ships_new.json", ("matrices",)), ("other_seas.json", ("matrices",)), ("early_years/early_years.json", ("old_counts", "matrices")),
         ("floats/floats.json", ("ranks", "values", "matrix")), ("floats/floats.json", ("ranks", "departures", "matrix")),
         ("other_products/other_products.json", ("heatwaves", "matrices")))
BLUES = ("#f4f8fd", "#bcd7f7", "#6aa6ec", "#2a78d6", "#0e3d7e")
#: the eight panels of the main figure: matrix name -> panel title
MAIN = {"Forecast, 8 days ahead": "Forecast, 8 days ahead", "Forecast, 16 days ahead": "Forecast, 16 days ahead",
        "Record, picoeukaryotes: six months it never saw": "Record against PACE, unseen months",
        "Record, picoeukaryotes: places it never saw": "Record against PACE, unseen places",
        "Ship counts of 1993–2005, picoeukaryotes": "PACE against old ship counts",
        "Two satellites, 2018–2026": "Two satellites",
        "Index and chlorophyll, both seas": "Index against chlorophyll",
        "Energy-stress model, each storm left out": "Energy-stress model (failed its test)"}
#: genus names in italics, as the figures' font needs them
FIGURE_NAMES = {"peuk": "Picoeukaryotes", "syn": r"$\mathbfit{Synechococcus}$ (exploratory)",
                "pro": r"$\mathbfit{Prochlorococcus}$ (exploratory)"}
SIDES = {"hospitable": ("hospitable", "not"), "above the middle value": ("high", "low"),
         "above the middle station": ("high", "low"), "bad conditions after the storm": ("bad", "not bad"),
         "index above normal": ("above", "below")}


def load() -> dict:
    res = json.loads((OUT / "confusion.json").read_text())
    for f, keys in EXTRA:
        if (OUT / f).exists():
            x = json.loads((OUT / f).read_text())
            for k in keys:
                x = x[k]
            res["matrices"] += x if isinstance(x, list) else [x]
    return res


def pct(x: dict | float, digits: int = 0) -> str:
    v = x["estimate"] if isinstance(x, dict) else x
    return "n/a" if not np.isfinite(v) else f"{100 * v:.{digits}f}%"


def ci(x: dict, digits: int = 0) -> str:
    if not np.isfinite(x["estimate"]):
        return "n/a"
    if not np.isfinite(x["lo"]):
        return pct(x, digits)
    return f"{100 * x['estimate']:.{digits}f}% [{100 * x['lo']:.{digits}f}–{100 * x['hi']:.{digits}f}%]"


# ---------------------------------------------------------------- figures

def draw(ax, rows: np.ndarray, sides: tuple[str, ...], title: str, under: str, size: float = 15) -> None:
    """One matrix. Rows are the truth and add up to 100%; the number below each share is how many cases it stands for."""
    rows = np.asarray(rows, float)
    k = len(rows)
    share = rows / np.maximum(rows.sum(axis=1, keepdims=True), 1)
    ax.imshow(share, cmap=_ramp("cm", list(BLUES)), vmin=0, vmax=1, aspect="equal")
    for i in range(k):
        for j in range(k):
            ink = "white" if share[i, j] > 0.55 else "black"
            ax.text(j, i - 0.08, f"{100 * share[i, j]:.0f}%", ha="center", va="center", fontsize=size, color=ink, fontweight="bold")
            ax.text(j, i + 0.24, f"{rows[i, j]:,.0f}", ha="center", va="center", fontsize=size * 0.6, color=ink)
    ax.set_xticks(range(k), sides)
    ax.set_yticks(range(k), sides, rotation=90, va="center")
    ax.set_xticks(np.arange(k + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(k + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=3)
    ax.tick_params(which="both", length=0, labelsize=size * 0.75)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.annotate(title, (0, 1), (0, size * 1.35), xycoords="axes fraction", textcoords="offset points", fontsize=size * 0.8,
                fontweight="bold", va="bottom")
    ax.annotate(under, (0, 1), (0, size * 0.35), xycoords="axes fraction", textcoords="offset points", fontsize=size * 0.72, va="bottom")


def two_by_two(m: dict) -> np.ndarray:
    tp, fp, fn, tn = m["counts"]
    return np.array([[tp, fn], [fp, tn]])


def plot_main(res: dict) -> Path:
    plt = _plt()
    by = {m["name"]: m for m in res["matrices"]}
    fig, axes = plt.subplots(2, 4, figsize=(13.2, 7.7))
    fig.subplots_adjust(0.045, 0.075, 0.995, 0.92, wspace=0.24, hspace=0.42)
    for ax, (name, title) in zip(axes.ravel(), MAIN.items()):
        m = by[name]
        draw(ax, two_by_two(m), SIDES[m["yes"]], title, f"right: {ci(m['score']['right'])}")
    for ax in axes[:, 0]:
        ax.set_ylabel("true", fontsize=12)
    for ax in axes[1]:
        ax.set_xlabel("guess", fontsize=12)
    return _save(fig, "confusion_main.png")


def plot_thirds(res: dict) -> Path:
    plt = _plt()
    fig, axes = plt.subplots(2, 3, figsize=(12.0, 8.6))
    fig.subplots_adjust(0.055, 0.065, 0.99, 0.93, wspace=0.2, hspace=0.34)
    for r, (kind, words) in enumerate((("months", "unseen months"), ("places", "unseen places"))):
        for c, g in enumerate(GROUPS):
            n = np.array(res["thirds"][g][kind], float)
            same, far = np.trace(n) / n.sum(), (n[0, 2] + n[2, 0]) / n.sum()
            draw(axes[r, c], n, ("low", "middle", "high"), f"{FIGURE_NAMES[g]}, {words}",
                 f"same third: {100 * same:.0f}%   opposite third: {100 * far:.0f}%", 14)
        axes[r, 0].set_ylabel("true (PACE)", fontsize=12)
    for ax in axes[1]:
        ax.set_xlabel("guess (record's model)", fontsize=12)
    return _save(fig, "confusion_thirds.png")


def _save(fig, name: str) -> Path:
    import matplotlib.pyplot as plt

    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=220, facecolor="white")
    plt.close(fig)
    return FIG / name


# ---------------------------------------------------------------- the report

def table(ms: list[dict]) -> list[str]:
    L = ["| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | "
         "Matthews |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m in ms:
        s = m["score"]
        two = [f"{s[k]['estimate']:.2f}" if np.isfinite(s[k]["estimate"]) else "n/a" for k in ("f1", "mcc")]
        L.append(f"| {m['name']} | {sum(m['counts']):,.0f} | {ci(s['right'])} | {ci(s['balanced'])} | {pct(m['constant'])} | "
                 f"{pct(s['hit'])} | {pct(s['no_caught'])} | {pct(s['precision'])} | {two[0]} | {two[1]} |")
    return L


def rivals(ms: list[dict]) -> list[str]:
    """Share right of the simpler guesses, on the same cases."""
    names = [k for k in dict.fromkeys(k for m in ms for k in m["rivals"])]
    L = ["| Result | " + " | ".join(["Ours", *(n[0].upper() + n[1:] for n in names)]) + " |", "| --- |" + " --- |" * (len(names) + 1)]
    for m in ms:
        cells = [pct(m["score"]["right"], 1)] + [pct(m["rivals"][n]["right"], 1) if n in m["rivals"] else "–" for n in names]
        L.append(f"| {m['name']} | " + " | ".join(cells) + " |")
    return L


def other_waters(by: dict[str, dict]) -> list[str]:
    """The colour rule against cells counted outside our seas, never without chlorophyll."""
    found = [(place, by[name]) for place, name in (("in the Pacific", "Tara Pacific, 2016–2018, picoeukaryotes"),
                                                   ("in the South China Sea", "South China Sea, 2006–2012, picoeukaryotes")) if name in by]
    if not found:
        return []
    return ["- Learned in our two seas and tried elsewhere, the colour rule puts " + " and ".join(
        f"{ci(m['score']['right'])} of the stations {place}" for place, m in found) + " on the right side. Plain chlorophyll gets "
        + " and ".join(pct(m["rivals"]["chlorophyll alone"]["right"]) for _, m in found) + "."]


def report(res: dict) -> Path:
    plot_main(res)
    plot_thirds(res)
    by = {m["name"]: m for m in res["matrices"]}
    part: dict[str, list[dict]] = {}
    for m in res["matrices"]:
        part.setdefault(m["part"], []).append(m)
    f8, f16 = by["Forecast, 8 days ahead"], by["Forecast, 16 days ahead"]
    rec = by["Record, picoeukaryotes: six months it never saw"]
    ship = by["Ship counts of 1993–2005, picoeukaryotes"]
    bad = by["Energy-stress model, each storm left out"]
    never = bad["counts"][0] + bad["counts"][1] == 0 or bad["score"]["hit"]["estimate"] < 0.05
    L = ["# Confusion matrices", "",
         f"Generated {date.today().isoformat()} by `picopast confusion`. Rules: `docs/accuracy_preregistration.md`, Part D "
         "(written before any of these was computed). They describe results that already have their own tests; none decides "
         "anything new.", "",
         "**In short**", "",
         f"- The zone forecast is right {ci(f8['score']['right'])} of the time 8 days ahead and {ci(f16['score']['right'])} at "
         f"16 days. It finds hospitable and not hospitable water about equally well ({pct(f8['score']['hit'])} and "
         f"{pct(f8['score']['no_caught'])} at 8 days), so the score does not come from favouring one answer.",
         f"- The record puts {ci(rec['score']['right'])} of pixels on the right side of the middle in six months it never saw.",
         f"- Against cells counted on ships in 1993–2005, most of them in the Arabian Sea, {ci(ship['score']['right'])} of stations fall on the "
         "right side. That is clearly weaker than satellite against satellite."]
    newer = next((m for n, m in by.items() if n.startswith("Record in 2015–2019") and "picoeukaryote" in n), None)
    if newer:
        x = newer["score"]["right"]
        L.append(f"- Against counts of 2015–2019 in the east of our box it is {ci(x)}, "
                 + ("better than guessing." if x["lo"] > 0.5 else "no better than guessing (50%). See `ship_checks_new.md`."))
    L += other_waters(by)
    if never:
        L.append(f"- The energy-stress model looks {pct(bad['score']['right'])} right and is useless: it says \"not bad\" almost "
                 f"every time and finds {pct(bad['score']['hit'])} of the bad cases. This is why a share right is never shown "
                 "alone here. The model had already failed its own test and no claim rests on it.")
    L += ["", "![Main matrices](figures/confusion_main.png)", "",
          "Each row adds up to 100%: of the cases that were truly \"hospitable\", how many were called so? Dark on the diagonal is "
          "good. The small number is how many cases stand behind the share.", "",
          "## How to read the scores", "",
          "| Score | Meaning |", "| --- | --- |",
          "| Share right | right answers out of all |",
          "| Balanced share right | the average of \"yes found\" and \"no found\"; 50% is guessing |",
          "| Commoner answer always | share right if one always gave the more frequent answer; the least a useful guess must beat |",
          "| Yes found, No found | of the true yes (or no) cases, how many were called so (recall, specificity) |",
          "| Yes that was true | of everything called yes, how much really was (precision) |",
          "| F1 | one number for \"yes found\" and \"yes that was true\" together |",
          "| Matthews' correlation | 0 is guessing, 1 is perfect; hard to fool with a frequent answer |", "",
          "Intervals are 95%, from redrawing whole blocks (64-day blocks, 2° squares, cruises, storms), because neighbouring "
          "cells and days are not separate evidence. \"n/a\": the model never gave that answer.", ""]
    sections = (("forecast", "forecast detail", "Forecast of the hospitable zone, 2020–2026",
                 "Truth: what the satellite showed when the time came. The model was trained on 2012–2019 only."),
                ("record", "record detail", "The record against PACE",
                 "Truth: our PACE estimate, which is a model and not a count. \"Yes\" is above the middle of the training data. "
                 "*Synechococcus* and *Prochlorococcus* are exploratory."),
                ("ships", None, "Against cells counted on ships", "The only truth here that is a measurement of the cells themselves."),
                ("floats", None, "The index against floats in the water",
                 "Truth: chlorophyll measured by drifting floats, 0–20 m deep. It checks the direction, not the group. See `floats.md`."),
                ("two measures", None, "Two satellites, and the index against chlorophyll", ""),
                ("heatwaves", None, "Our heatwave flags against NOAA's",
                 "Taken as the truth: the heatwave maps of NOAA's Coral Reef Watch. They are another team's answer, not a measurement. See `other_products.md`."),
                ("seas", "seas detail", "Other seas", "Truth: our PACE estimate in that sea. See `other_seas.md`."),
                ("monthly", None, "Forecast one to three months ahead", ""),
                ("stress", None, "Energy-stress model", ""))
    for key, more, title, text in sections:
        if key not in part:
            continue
        ms = part[key]
        L += [f"## {title}", ""]
        L += [text, ""] if text else []
        L += table(ms) + [""]
        for note in dict.fromkeys(m["note"] for m in ms if m["note"]):
            L += [f"*{note}*", ""]
        with_rivals = [m for m in ms if m["rivals"]]
        if with_rivals:
            L += ["Against simpler guesses on the same cases (share right):", ""] + rivals(with_rivals) + [""]
        if more and more in part:
            L += ["In detail:", ""] + table(part[more]) + [""]
            if any(m["rivals"] for m in part[more]):
                L += rivals([m for m in part[more] if m["rivals"]]) + [""]
        if key == "record":
            L += ["### In thirds: low, middle, high", "", "![Thirds](figures/confusion_thirds.png)", "",
                  "| Group | Test | Same third | One third off | Opposite third |", "| --- | --- | --- | --- | --- |"]
            for g, name in GROUPS.items():
                for kind, words in (("months", "unseen months"), ("places", "unseen places")):
                    n = np.array(res["thirds"][g][kind], float)
                    same, far = np.trace(n) / n.sum(), (n[0, 2] + n[2, 0]) / n.sum()
                    L.append(f"| {name} | {words} | {100 * same:.0f}% | {100 * (1 - same - far):.0f}% | {100 * far:.1f}% |")
            L += ["", "Guessing would give 33% in the same third and 22% in the opposite one.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(L).rstrip() + "\n")
    return REPORT


__all__ = ["NAMES", "SCORES", "draw", "load", "report", "table", "two_by_two"]
