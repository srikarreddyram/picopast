"""Figure and page for ``picopast fresh-lid`` (rules: ``docs/accuracy_preregistration.md``, Part O)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast.fresh_lid import OUT
from picopast.habitat_report import GREY, MINUS, TAKE, _bare, _plt, _save, minus, num, pts

REPORT = Path("docs/reports/fresh_lid.md")
FIGURE = "fresh_lid.png"
THIRDS = ("freshest third", "middle third", "saltiest third")


def plot(res: dict) -> Path:
    """The heatwave step by salinity in both seas, and where in the Bay it happens, with the mean salinity on top."""
    import xarray as xr

    from picopast import coast

    plt = _plt()
    fig = plt.figure(figsize=(12.8, 4.6))
    for j, (name, r) in enumerate((("Bay of Bengal", res["O1"]), ("Arabian Sea", res["beside"]["Arabian Sea"]))):
        ax = fig.add_axes((0.05 + 0.27 * j, 0.13, 0.22, 0.68))
        for x, s in enumerate(r["steps"]):
            ax.plot([x, x], [100 * s["lo"], 100 * s["hi"]], color=TAKE, lw=2.4, solid_capstyle="butt")
            ax.plot(x, 100 * s["estimate"], "o", ms=9, color=TAKE, mec="white", mew=1.2)
            ax.text(x + 0.13, 100 * s["estimate"], f"{MINUS}{abs(100 * s['estimate']):.0f}", va="center", fontsize=12, fontweight="bold")
        ax.axhline(0, color="black", lw=0.9)
        ax.set_xticks(range(3), ["freshest\nthird", "middle\nthird", "saltiest\nthird"], fontsize=11)
        ax.set(xlim=(-0.4, 2.65), ylim=(-25, 2))
        ax.set_title(name, loc="left", fontweight="bold", fontsize=12.5)
        _bare(ax, "y")
    fig.text(0.05, 0.93, "What heatwaves take, by surface salinity (points of hospitable water)", fontsize=12.5)
    ax = fig.add_axes((0.62, 0.08, 0.36, 0.78))
    with xr.open_dataset(H.OUT / "zone_maps.nc") as m, xr.open_dataset(H.OUT / "ocean_8D.nc") as o:
        bay = (m["lon"] >= 77.5) & np.isfinite(m["cyclone reach"])
        step = (100 * (m["heatwave anomaly"] - m["normal anomaly"])).where(bay)
        im = ax.pcolormesh(m["lon"], m["lat"], step, cmap="PuOr", vmin=-40, vmax=40, shading="nearest", rasterized=True)
        sal = o["sss"].median("time").where(bay)
        lines = ax.contour(sal["lon"], sal["lat"], sal, levels=[32, 33, 34], colors="black", linewidths=[1, 1.8, 1])
        ax.clabel(lines, fmt="%g", fontsize=10)
    coast.draw(ax)
    ax.set(xlim=(77.5, 99), ylim=(5, 23), aspect=1.02)
    ax.set_title("Heatwave minus normal water, points; lines: usual salinity", loc="left", fontweight="bold", fontsize=12)
    fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02).outline.set_edgecolor(GREY)
    return _save(fig, FIGURE)


def _change(x: dict) -> str:
    return minus("{:+.0f}% [{:+.0f}, {:+.0f}]".format(*(100 * (10 ** x[k] - 1) for k in ("estimate", "lo", "hi"))))


def floats_section(r: dict) -> list[str]:
    """Part P: the same split for chlorophyll measured in the water."""
    names = {"floats": "**Floats, chlorophyll 0–20 m** (the test)", "satellite": "Satellite chlorophyll at the floats", "scatter": "Floats, light scatter by particles",
             "night": "Floats, night profiles only", "floats minus satellite": "Floats against satellite, profiles with both"}
    m, hot = r["measures"], [c["profiles"] for c in r["counts"] if c["heat"] == 1]
    f = m["floats"]
    L = ["", "## Do floats in the water see it? (Part P)", "",
         f"A satellite can take river water for algae; a float measures chlorophyll in the water itself. **By the rule: {r['reading']}.**", "",
         f"- The floats' steps are {_change(f['steps'][0])} in the freshest third, {_change(f['steps'][1])} in the middle and {_change(f['steps'][2])} in the saltiest. The difference between the first and the last is not {'clear' if f['difference']['lo'] <= 0 else 'open'}.",
         f"- Only {hot[0]}, {hot[1]} and {hot[2]} profiles lie in heatwaves. A difference would have to reach {10 ** r['could_show'] - 1:+.0%} to be seen four times in five; the one measured is {10 ** f['difference']['estimate'] - 1:+.0%}.",
         f"- In the freshest third floats and satellite differ by {_change(m['floats minus satellite']['steps'][0])}: no sign that the satellite hides a loss there, but one of moderate size could be missed.", "",
         "| Measure | " + " | ".join(THIRDS) + " | Freshest against saltiest |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {label} | " + " | ".join(_change(x) for x in m[k]["steps"]) + f" | {_change(m[k]['difference'])} |" for k, label in names.items()]
    return [*L, "", "Change in heatwave water, each float against itself. The interval is the wider of two: whole years redrawn, or the spread over heatwaves of 27 wrong years."]


def early_section(r: dict) -> list[str]:
    """Part Q: the same split in years the finding never touched."""
    e, b = r["early"], r["beside"]
    word = {"holds": "it holds", "cannot tell": "it cannot be told", "contradicts": "it does not hold"}.get(r["reading"], r["reading"])
    L = ["", "## Was it so in 1997 to 2011? (Part Q)", "", f"Other years, satellites, heatwaves and storms. **By the rule: {word}.**", "",
         f"- Freshest minus saltiest third: {pts(e['difference'])} points in 1997–2011, against {pts(r['control']['difference'])} for the same record in 2012–2026"
         + (", which lies inside the interval." if r["later_inside"] else ", which lies outside the interval: the gap was smaller then."),
         f"- **The fresh part is not untouched.** In 1997–2011 it lost {pts(e['steps'][0])} points in heatwaves" + (", which is clear." if e["steps"][0]["hi"] < 0 else ", which is not clear."), "",
         "| Record and years | " + " | ".join(THIRDS) + " | Freshest minus saltiest |", "| --- | --- | --- | --- | --- |"]
    rows = (("The story's record, 2012–2026", r["story"]), ("Control: early record, 2012–2026", r["control"]), ("**Early record, 1997–2011** (the test)", e),
            ("Early record, July 2002 to 2011", b["July 2002 to 2011"]), ("Early record, 1997–2011, hundredths of SD", b["index (SD)"]), ("Arabian Sea, 1997–2011", b["Arabian Sea"]))
    L += [f"| {n} | " + " | ".join(pts(x) for x in v["steps"]) + f" | {pts(v['difference'])} |" for n, v in rows]
    return [*L, "", "Here the water is split by the usual salinity of each place and season (2012–2026), because the project has no salinity maps for the early years. The last column gives the wider of two intervals: whole years redrawn, or heatwaves moved to wrong years."]


def why_section(r: dict) -> list[str]:
    """Part R: a lid that is there anyway, or water below that stays cool."""
    f, m, left = r["floats"], r["maps"], r["left"]
    n = f["layering"]["normal"]
    rows = (("**Layering, floats** (R1; log10 of kg/m³)", f["layering"], 2), ("Barrier layer, floats (m)", f["barrier"], 0),
            ("**Temperature at 100 m** (R2; °C)", m["t100"], 2), ("Mixed-layer depth (m)", m["mld"], 1))
    L = ["", "## Why? (Part R)", "", "Two explanations were put to the test: a lid of fresh water that is there with or without a heatwave, or heatwaves that warm the deeper water of the south and push the nutrients down there. "
         f"**By the rule: {r['reading']}.**", "",
         f"- **The fresh water is more layered, as textbooks say.** In normal water the density step between 10 and 60 m is {10 ** n[0]:.1f} kg/m³ in the freshest third and {10 ** n[2]:.1f} in the saltiest; the barrier layer is {f['barrier']['normal'][0]:.0f} m against {f['barrier']['normal'][2]:.0f} m thick (middle values).",
         "- **But no difference in how heatwaves change the layers can be shown,** in the floats or in the maps. The floats' interval is wide, so a real difference could be missed.",
         f"- **Warmth at 100 m does not explain the shelter.** With it held, {left['temperature at 100 m held']:.0%} of the difference between fresh and salty water stays; with the mixed-layer depth held, {left['mixed-layer depth held']:.0%}.", "",
         "| Change in heatwave water | " + " | ".join(THIRDS) + " | Freshest minus saltiest |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {name} | " + " | ".join(num(x, k) for x in v["steps"]) + f" | {num(v['difference'], k)} |" for name, v, k in rows]
    return [*L, "", "So the shelter is an observation without a shown reason."]


def write(res: dict | None = None, path: Path = REPORT) -> Path:
    res = res or json.loads((OUT / "fresh_lid.json").read_text())
    plot(res)
    a, b, s = res["O1"], res["O2"]["test"], res["beside"]
    own, P = s["salinity against its own normal"]["test"], res["post_hoc"]
    ok = a["test"]["clear"] and a["test"]["as_expected"]
    m = P["moved"]
    p = "< 0.01" if a["test"]["holm_p"] < 0.01 else f"{a['test']['holm_p']:.2f}"
    L = ["# Does the fresh lid of the Bay of Bengal matter?", "",
         f"Generated {date.today()} by `picopast fresh-lid`. Rules: `docs/accuracy_preregistration.md`, Part O, written before the index was split by salinity.", "", "## In short", "",
         f"- **{'Heatwaves take far less where the Bay is fresh.' if ok else 'No clear shelter in fresh water.'}** {pts(a['steps'][0])} points in the freshest third of the Bay, {pts(a['steps'][2])} in the saltiest. "
         f"The difference is {pts(a['test'])} points (corrected p {p}).",
         f"- **It goes with the fresh region, not with a fresh spell.** When each place is compared with its own usual salinity, the difference is {pts(own)}, "
         + ("which is not clear." if own["lo"] <= 0 <= own["hi"] else "which is clear as well."),
         f"- **The Arabian Sea shows no such thing:** {pts(s['Arabian Sea']['test'])}. It has no river-fed lid.",
         f"- **Cyclones: {'no detectable link' if not b['clear'] else 'a clear link'}** between the salinity before a storm and what it adds ({num(b)}, {b['storms']} storms).", "",
         f"![Fresh lid](figures/{FIGURE})", "", "## The steps", "",
         "| Water | " + " | ".join(THIRDS) + " | Freshest minus saltiest |", "| --- | --- | --- | --- | --- |"]
    for name, r in (("**Bay of Bengal** (the test)", a), ("Bay, salinity against its own normal", s["salinity against its own normal"]), ("Arabian Sea", s["Arabian Sea"]),
                    ("Bay, the index in hundredths of SD", s["index (SD)"])):
        L.append(f"| {name} | " + " | ".join(pts(x) for x in r["steps"]) + f" | {pts(r['test'])} |")
    L += ["", "Heatwave minus normal water inside each season, points of area. The thirds are made in each season by itself.", "",
          "## Attempts to break it (post hoc)", "", "Chosen after the result was seen; no verdict changes.", "", "| Check | Freshest minus saltiest (points) |", "| --- | --- |"]
    L += [f"| {k} | {pts(v)} |" for k, v in P["checks"].items()]
    L.append(f"| heatwaves moved to a wrong year (mean, lowest, highest of 14) | {num({'estimate': float(np.mean(m)), 'lo': min(m), 'hi': max(m)}, 1, 100)} |")
    w = P["water"]
    L += ["", f"The freshest third lies further north (middle latitude {w['latitude'][0]:.0f}°N against {w['latitude'][2]:.0f}°N) and nearer to land ({w['distance from land'][0]:.0f} against {w['distance from land'][2]:.0f} km)."]
    more = OUT / "fresh_floats.json"
    if more.exists():
        L += floats_section(json.loads(more.read_text()))
    old = OUT / "fresh_early.json"
    if old.exists():
        L += early_section(json.loads(old.read_text()))
    why = OUT / "fresh_why.json"
    if why.exists():
        L += why_section(json.loads(why.read_text()))
    L += ["", "## What this does not show", "",
          "- **That salt itself is the reason.** Fresh water, the north and the coast go together. Holding each in thirds does not separate them fully, and the test against a place's own usual salinity is not clear.",
          "- **That the algae there are safe.** Rivers also bring dissolved matter that colours the water, and a satellite can take it for algae. The colour could then hide a loss in the fresh north. Chlorophyll from the same satellite has the same weakness, so its agreement does not settle this.",
          "- **That the index is right there.** Ship counts do not support it in the Bay ([page](bay_counts.md)).",
          "- **Cause.** This is an association, and Part R could not show why it is there.", ""]
    path.write_text("\n".join(L))
    return path
