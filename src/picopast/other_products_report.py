"""Figures and page for ``picopast other-products`` (rules: ``docs/accuracy_preregistration.md``, Parts J and K)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast.config import Config
from picopast.confusion_report import ci, draw, pct, two_by_two
from picopast.habitat_report import GIVE, TAKE, _bare, _plt, _save, minus, pts, share
from picopast.other_products import FIRST_DAY, LAST_DAY, OUT, SHORT_RUNS

REPORT = Path("docs/reports/other_products.md")
SHIPS, HEAT = "other_groups.png", "other_heatwaves.png"
NAMES = {"ours": "our index", "GREEN": "Copernicus GREEN", "PICO": "Copernicus PICO"}
MARKS = {"ours": ("black", "o"), "GREEN": ("#6f6e67", "s"), "PICO": ("#a9a8a1", "D")}
PLACE = {"Our two seas, 2015–2019 (four cruises)": "in the east of our own box", "Our two seas, 2000–2005 (own week)": "in our two seas in 2000–2005",
         "South China Sea, 2006–2012": "in the South China Sea", "Tara Pacific, 2016–2018": "in the Pacific"}

LABEL = {"Our two seas, 2015–2019 (four cruises)": "Our two seas, 2015–2019\n(four cruises, east)", "Our two seas, 2000–2005 (own week)": "Our two seas, 2000–2005\n(own week)",
         "South China Sea, 2006–2012": "South China Sea\n2006–2012", "Tara Pacific, 2016–2018": "Tara Pacific\n2016–2018"}


def load() -> dict:
    return json.loads((OUT / "other_products.json").read_text())


def r(s: dict) -> str:
    return minus(f"{s['estimate']:+.2f} [{s['lo']:+.2f}, {s['hi']:+.2f}]")


# ---------------------------------------------------------------- figures

def plot_ships(res: dict) -> Path:
    plt = _plt()
    rows = {k: v for k, v in res["groups"]["checks"].items() if v["n"] >= 10}
    fig, ax = plt.subplots(figsize=(9.6, 0.95 * len(rows) + 1.0), layout="constrained")
    for y, v in enumerate(rows.values()):
        for off, k in zip((-0.24, 0.0, 0.24), NAMES):
            colour, shape = MARKS[k]
            ax.plot([v[k]["lo"], v[k]["hi"]], [y + off] * 2, color=colour, lw=2.4 if k == "ours" else 1.8, solid_capstyle="butt")
            ax.plot(v[k]["estimate"], y + off, shape, ms=9 if k == "ours" else 7, color=colour, mec="white", mew=1.2, label=NAMES[k] if y == 0 else None)
            ax.text(1.09, y + off, minus(f"{v[k]['estimate']:+.2f}"), ha="right", va="center", fontsize=11.5, fontweight="bold" if k == "ours" else "normal", transform=ax.get_yaxis_transform())
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(range(len(rows)), [f"{LABEL[k]}\n{v['n']} stations" for k, v in rows.items()], fontsize=11.5)
    ax.set(xlim=(-0.4, 1.0), ylim=(len(rows) - 0.45, -0.55))
    ax.set_xlabel("rank agreement with the cells counted on ships (ρ, 95% interval)", fontsize=11.5)
    ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:.1f}") if abs(x) > 1e-9 else "0")
    _bare(ax, "x")
    ax.spines["left"].set_visible(False)
    ax.legend(frameon=False, ncol=3, loc="lower left", bbox_to_anchor=(-0.01, 1.0), fontsize=11.5, handletextpad=0.3)
    return _save(fig, SHIPS)


def plot_heat(res: dict) -> Path:
    """The matrix, the share of the sea in a heatwave year by year, and the story's tests with either team's flags."""
    plt = _plt()
    k = res["heatwaves"]
    fig = plt.figure(figsize=(12.8, 3.9))
    ax, bx, cx = fig.add_axes((0.045, 0.15, 0.2, 0.62)), fig.add_axes((0.315, 0.17, 0.29, 0.64)), fig.add_axes((0.735, 0.17, 0.25, 0.64))
    m = k["matrices"][0]
    draw(ax, two_by_two(m), ("heatwave", "none"), "Every sea cell, every day", f"right: {ci(m['score']['right'])}", 15)
    ax.set_ylabel("NOAA's map", fontsize=12)
    ax.set_xlabel("our flag", fontsize=12)
    y = [x["year"] for x in k["yearly"]]
    for key, colour, name in (("noaa", "#6f6e67", "NOAA's map"), ("ours", TAKE, "our flags")):
        bx.plot(y, [100 * x[key] for x in k["yearly"]], color=colour, lw=2, marker="o", ms=4.5, mec="white", mew=0.8, label=name)
    bx.set_title("Share of the sea in a heatwave", loc="left", fontweight="bold", fontsize=12.5)
    bx.set_ylabel("% of cells and days", fontsize=11.5)
    bx.set_xticks([2012, 2016, 2020, 2024])
    bx.set_ylim(0, None)
    bx.legend(frameon=False, loc="upper left", fontsize=11.5)
    _bare(bx, "y")
    for i, (q, colour) in enumerate((("Q1", TAKE), ("Q2", GIVE), ("Q3", GIVE))):
        for off, t, solid in ((-0.16, k["story"][q], True), (0.16, k["tests"][q], False)):
            cx.plot([100 * t["lo"], 100 * t["hi"]], [i + off] * 2, color=colour, lw=2.2 if solid else 1.6, solid_capstyle="butt")
            cx.plot(100 * t["estimate"], i + off, "o", ms=8.5, color=colour if solid else "white", mec=colour if not solid else "white", mew=1.8 if not solid else 1.2)
            cx.text(1.05, i + off, minus(f"{100 * t['estimate']:+.0f}"), ha="right", va="center", fontsize=11.5, fontweight="bold" if solid else "normal", transform=cx.get_yaxis_transform())
    cx.set_yticks(range(3), ["heatwave,\nno cyclone", "cyclone,\nnormal water", "cyclone,\nheatwave water"], fontsize=11.5)
    cx.set_ylim(2.5, -0.55)
    cx.axvline(0, color="black", lw=0.8)
    cx.set_xlabel("change in hospitable water, points", fontsize=11.5)
    cx.set_title("The story: our flags (filled), NOAA's (open)", loc="left", fontweight="bold", fontsize=12.5, x=-0.36)
    _bare(cx, "x")
    cx.spines["left"].set_visible(False)
    return _save(fig, HEAT)


# ---------------------------------------------------------------- the page

def in_short(res: dict) -> list[str]:
    checks, k = {n: v for n, v in res["groups"]["checks"].items() if v["n"] >= 10}, res["heatwaves"]
    by = {w: [PLACE[n] for n, v in checks.items() if v["reading"] == w] for w in ("better", "worse", "no clear difference")}
    said = [f"**{w}** {' and '.join(p)}" if w != "no clear difference" else f"with **no clear difference** {' and '.join(p)}" for w, p in by.items() if p]
    m = k["matrices"][0]
    t, s = k["tests"], k["story"]
    return [f"- **Plankton maps of the Copernicus Marine Service, at the ship stations.** Our index ranks the counted picoeukaryotes {', '.join(said)}.",
            f"- **NOAA's heatwave maps and ours give the same answer for {ci(m['score']['right'], 1)} of all cells and days.** Of NOAA's heatwave days our flags find {ci(m['score']['hit'])}; "
            f"of ours, {ci(m['score']['precision'])} are heatwave days on NOAA's map.",
            f"- **The story with NOAA's heatwaves: the heatwave side {'holds' if k['holds'] else 'does not hold'}.** Heatwaves {pts(t['Q1'])} points (ours {pts(s['Q1'])}); cyclones give back "
            f"{share(t['Q4']) if t['Q4']['readable'] else 'a share that cannot be read'} (ours {share(s['Q4'])}).",
            f"- **Reach:** {share(t['Q4']['reach']['heatwave'], 1)} of the study waters are in a heatwave on an average day by NOAA's maps, {share(s['Q4']['reach']['heatwave'], 1)} by ours."]


def ships_part(res: dict) -> list[str]:
    g = res["groups"]
    L = ["## 1. Plankton maps of the Copernicus Marine Service", "",
         "Copernicus publishes daily maps of plankton groups for all seas from 1997 on, made by another team with another method (Xi et al., 2021). **Why not simply use them?** Two of their maps come close to ours: "
         "GREEN, the chlorophyll in green algae, and PICO, the chlorophyll in all cells below 2 micrometres. At the stations where ships counted cells, all three are ranked against the counts, on the same stations and weeks.", "",
         f"![Ship stations](figures/{SHIPS})", "",
         "| Ship check | Stations | Our index, ρ | GREEN, ρ | PICO, ρ | Ours minus GREEN | Ours minus PICO | Our index is |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, v in g["checks"].items():
        if v["n"] < 10:
            L.append(f"| {name} | {v['n']}: too few |  |  |  |  |  |  |")
            continue
        L.append(f"| {name} | {v['n']} of {v['stations']} | {r(v['ours'])} | {r(v['GREEN'])} | {r(v['PICO'])} | {r(v['minus']['GREEN'])} | {r(v['minus']['PICO'])} | **{v['reading']}** |")
    w = g["why_east"]
    L += ["", "- *Better* needs an interval above 0 against both maps, *worse* one below 0 against either.",
          "- **In the east of our box their maps rank the stations and ours does not.** That is the clear spring water where our index failed its ship check already. Anyone who works on that water should look at their maps first.",
          f"- *Why?* Looked at afterwards, without an answer. Sea temperature, which their method uses, does not rank these stations by itself (ρ = {r(w['temperature'])}). "
          f"An index learned from more satellites, as theirs is, fails like ours (ρ = {r(w['merged'])}, {w['merged']['n']} stations).",
          "- **Why the story does not use their maps:** sea temperature is an input of their method. A heatwave would change the map by construction, so the map cannot tell what the heatwave did to the plankton. "
          "Our index for the story is made without sea temperature.", ""]
    return L


def heat_part(res: dict) -> list[str]:
    k = res["heatwaves"]
    t, s = k["tests"], k["story"]
    rule = (f"{100 * k['short_runs']:.0f}% of the hot runs in their files last under five days, more than the {100 * SHORT_RUNS:.0f}% allowed by the rules, so the files leave out the rule of five days in a row. "
            "The same rule was applied to them as to ours." if k["rule_applied"] else
            f"Only {100 * k['short_runs']:.1f}% of the hot runs in their files last under five days, so the rule of five days in a row is already in them.")
    L = ["## 2. NOAA's heatwave maps", "",
         "Our heatwave flags come from our own code, NOAA's OISST temperatures and the normal of 1991–2020. NOAA's Coral Reef Watch publishes heatwave maps made by another team from another temperature product "
         "(CoralTemp v3.1, 5 km) with the normal of 1985–2012. A cell is hot on their map if at least half of its water pixels are.", "", f"![Heatwaves](figures/{HEAT})", "",
         "| Our flags against NOAA's map | Right | Of NOAA's heatwave days, found | Of our heatwave days, on NOAA's map too | True side of no heatwave, found | Cells and days |", "| --- | --- | --- | --- | --- | --- |"]
    for m in k["matrices"]:
        name = m["name"].split(": ")[1] if ": " in m["name"] else "**Both seas, 2012–2026**"
        L.append(f"| {name} | {ci(m['score']['right'], 1)} | {ci(m['score']['hit'])} | {ci(m['score']['precision'])} | {ci(m['score']['no_caught'])} | {sum(m['counts']):,.0f} |")
    L += ["", f"- {rule}", f"- Days from {FIRST_DAY} to {LAST_DAY}; the matrix counts from 1 January 2012.",
          "- An older normal makes the same water count as hot more often. " + _more(k) + " That was expected and is no failure.", "",
          "### The story's four tests with NOAA's heatwaves", "",
          "Nothing else is changed: the same record, waters, storms and draws.", "",
          "| Test | The story, our flags | With NOAA's flags |", "| --- | --- | --- |",
          f"| Heatwave water against normal water (Q1), points | {pts(s['Q1'])} | {pts(t['Q1'])} |", f"| Cyclone over normal water (Q2), points | {pts(s['Q2'])} | {pts(t['Q2'])} |",
          f"| Cyclone over heatwave water (Q3), points | {pts(s['Q3'])} | {pts(t['Q3'])} |",
          f"| Share of the loss given back (Q4) | {share(s['Q4'])} | {share(t['Q4']) if t['Q4']['readable'] else 'cannot be read'} |",
          f"| Reach of heatwaves, average day | {share(s['Q4']['reach']['heatwave'], 1)} | {share(t['Q4']['reach']['heatwave'], 1)} |",
          f"| Reach of cyclones, average day | {share(s['Q4']['reach']['cyclone'], 1)} | {share(t['Q4']['reach']['cyclone'], 1)} |",
          f"| Storms over normal / heatwave water | {s['counts']['C']['storms']} / {s['counts']['B']['storms']} | {t['counts']['C']['storms']} / {t['counts']['B']['storms']} |", "",
          f"- **The heatwave side {'holds' if k['holds'] else 'does not hold'}:** the rule asks for a loss clear of 0 and a balance clearly below 1.",
          f"- Comparing water only inside one year: {pts(t['same_year_Q1'])} points.",
          "- By sea, heatwave water against normal water: " + "; ".join(f"{x} {pts(t['by_sea'][x]['Q1'])}" for x in H.SEAS) + ".", "",
          "| Year | In a heatwave, our flags | In a heatwave, NOAA's map | Same answer |", "| --- | --- | --- | --- |"]
    L += [f"| {x['year']} | {pct(x['ours'], 1)} | {pct(x['noaa'], 1)} | {pct(x['right'])} |" for x in k["yearly"]]
    return L + [""]


def _more(k: dict) -> str:
    a, b = np.mean([x["noaa"] for x in k["yearly"]]), np.mean([x["ours"] for x in k["yearly"]])
    return f"NOAA's maps show {pct(a, 1)} of all cells and days in a heatwave, ours {pct(b, 1)}."


def write(cfg: Config, res: dict | None = None) -> Path:
    res = res or load()
    plot_ships(res)
    plot_heat(res)
    L = ["# Other teams' maps beside ours", "",
         f"Generated {date.today().isoformat()} by `picopast other-products`. Rules: `docs/accuracy_preregistration.md`, Parts J and K, committed before either was put beside our index.", "",
         "Two other teams publish maps that touch our story: plankton groups, and heatwaves. Both can show us wrong.", "", "**In short**", "", *in_short(res), "", *ships_part(res), *heat_part(res),
         "## Data", "",
         "Copernicus Marine Service, product OCEANCOLOUR_GLO_BGC_L3_MY_009_103 (https://doi.org/10.48670/moi-00280), read with a free account. Method: Xi et al. (2021), Journal of Geophysical Research: Oceans, "
         "https://doi.org/10.1029/2020JC017127. NOAA Coral Reef Watch, marine heatwave maps version 1.0.1 (https://coralreefwatch.noaa.gov/product/marine_heatwave/). `picopast other-products --fetch` downloads both again.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
