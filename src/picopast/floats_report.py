"""Figure and page for ``picopast floats`` (rules: ``docs/accuracy_preregistration.md``, Part I)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from picopast import coast
from picopast import habitat as H
from picopast.config import Config
from picopast.confusion_report import ci, pct
from picopast.floats import MEASURES, MIN_PROFILES, OUT
from picopast.habitat_report import GIVE, GREY, TAKE, _bare, _plt, _save, minus

REPORT = Path("docs/reports/floats.md")
FIGURE = "floats.png"
ROWS = {"chl20": "chlorophyll, 0–20 m\n(the test)", "chl100": "chlorophyll, 0–100 m", "bbp20": "light scatter by\nparticles, 0–20 m",
        "sat_chl": "satellite chlorophyll,\nsame place and week"}
SOURCE = "https://doi.org/10.17882/42182"


def load() -> dict:
    return json.loads((OUT / "floats.json").read_text())


def percent(x: float) -> float:
    """A change in log10 as a change in percent."""
    return 100 * (10 ** x - 1)


def pc(s: dict, interval: bool = True) -> str:
    """'−34% [−38, −27]' from an effect in log10."""
    v = [f"{percent(s[k]):+.0f}" for k in ("estimate", "lo", "hi")]
    return minus(f"{v[0]}% [{v[1]}, {v[2]}]" if interval else f"{v[0]}%")


def size(s: dict) -> str:
    """The same without a sign, for a sentence that says "less" or "more": '34% [27–38%]'."""
    v = [abs(percent(s[k])) for k in ("estimate", "lo", "hi")]
    if s["lo"] * s["hi"] < 0:                                    # the interval holds zero: the sign matters
        return pc(s)
    return f"{v[0]:.0f}% [{min(v[1:]):.0f}–{max(v[1:]):.0f}%]"


def plain(s: dict, digits: int = 1) -> str:
    return minus("{:+.{d}f} [{:+.{d}f}, {:+.{d}f}]".format(s["estimate"], s["lo"], s["hi"], d=digits))


def effect(measure: str, s: dict) -> str:
    """Percent for what was measured in log10, metres for the mixed layer, standard deviations for the index."""
    return plain(s, 1) if measure == "mld" else plain(s, 2) if measure == "sat_index" else pc(s)


def pigment(same: dict | None) -> list[str]:
    """Is it other floats that see less change in the light scatter? Both measures on the same profiles."""
    if not same:
        return []
    h, c = same["heatwaves"], same["cyclones"]
    smaller = h["chl20"]["hi"] < h["bbp20"]["lo"] and c["bbp20"]["hi"] < c["chl20"]["lo"]
    return [f"- **Fewer cells, or less chlorophyll in each?** Fewer floats measure light scatter than chlorophyll. On the profiles that have both, chlorophyll changes by {pc(h['chl20'])} in heatwaves and light scatter by "
            f"{pc(h['bbp20'])} ({h['bbp20']['floats']} floats); after cyclones by {pc(c['chl20'])} and {pc(c['bbp20'])} ({c['bbp20']['storms']} storms, {c['bbp20']['floats']} floats). "
            + ("So light scatter changes clearly less, and part of both changes can be pigment and not the number of cells." if smaller else "The two cannot be told apart in both cases.")]


def rank(s: dict) -> str:
    return minus(f"{s['estimate']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]")


# ---------------------------------------------------------------- the figure

def plot(cfg: Config, res: dict) -> Path:
    from matplotlib.lines import Line2D

    plt = _plt()
    d = pd.read_parquet(OUT / "profiles_beside.parquet")
    pairs = pd.read_csv(OUT / "storm_float_pairs.csv", dtype={"wmo": str}, parse_dates=["d0"])
    fig = plt.figure(figsize=(12.8, 4.5))
    ax, bx = fig.add_axes((0.04, 0.185, 0.5, 3.2 / 4.5)), fig.add_axes((0.70, 0.185, 0.225, 3.2 / 4.5))
    coast.draw(ax, land="#e4e2dc", shore="#8b8a83", width=0.5, zorder=1)
    b = cfg.box
    ax.set(xlim=(b.lon_min, b.lon_max), ylim=(b.lat_min, b.lat_max), aspect="equal", anchor="W", xticks=range(50, 101, 10), yticks=range(0, 26, 5))
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}°E")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}°N")
    ax.axvline(77.5, color="#6b6a63", linewidth=0.8, linestyle=(0, (4, 3)))
    hot = d["heat"] == 1
    ax.scatter(d.loc[~hot, "lon"], d.loc[~hot, "lat"], s=2.2, color=GREY, lw=0, zorder=2)
    ax.scatter(d.loc[hot, "lon"], d.loc[hot, "lat"], s=3.4, color=TAKE, lw=0, zorder=3)
    at = [d[(d["wmo"] == r.wmo)].iloc[(d.loc[d["wmo"] == r.wmo, "time"] - r.d0).abs().argmin()] for r in pairs.itertuples()]
    ax.scatter([r["lon"] for r in at], [r["lat"] for r in at], s=34, facecolor="none", edgecolor=GIVE, lw=1.3, zorder=4)
    ax.legend(handles=[Line2D([], [], linestyle="none", marker="o", markersize=4, color=GREY, label="profile"),
                       Line2D([], [], linestyle="none", marker="o", markersize=4, color=TAKE, label="profile in heatwave water"),
                       Line2D([], [], linestyle="none", marker="o", markersize=7, markerfacecolor="none", color=GIVE, markeredgewidth=1.4, label="a cyclone passed within 150 km")],
              loc="upper left", bbox_to_anchor=(-0.02, -0.07), ncol=3, frameon=False, handletextpad=0.2, columnspacing=1.4, fontsize=12)
    ax.set_title(f"{res['floats']} floats, {res['profiles']:,} profiles, {res['first'][:4]} to {res['last'][:4]}", loc="left", fontweight="bold", fontsize=13)
    for y, (m, label) in enumerate(ROWS.items()):
        for off, part, colour in ((-0.15, "heatwaves", TAKE), (0.15, "cyclones", GIVE)):
            s, main = res[part][m], m == "chl20"
            bx.plot([10 ** s["lo"], 10 ** s["hi"]], [y + off] * 2, color=colour, lw=2.6 if main else 1.6, solid_capstyle="butt")
            bx.plot(10 ** s["estimate"], y + off, "o", ms=10 if main else 7, color=colour, mec="white", mew=1.3)
            bx.text(1.25, y + off, pc(s, False), va="center", ha="right", fontsize=12, color="black", fontweight="bold" if main else "normal", transform=bx.get_yaxis_transform())
        bx.text(-0.04, y, label, va="center", ha="right", fontsize=12, fontweight="bold" if m == "chl20" else "normal", transform=bx.get_yaxis_transform())
    bx.axvline(1, color="black", lw=0.9)
    bx.set(xscale="log", xlim=(0.5, 3.0), ylim=(len(ROWS) - 0.5, -0.55), yticks=[])
    bx.set_xticks([0.5, 0.75, 1, 1.5, 2, 3], [minus(t) for t in ("-50%", "-25%", "0", "+50%", "+100%", "+200%")], fontsize=10.5)
    bx.minorticks_off()
    _bare(bx, "x")
    bx.spines["left"].set_visible(False)
    bx.set_title("Heatwaves take, cyclones give", loc="left", fontweight="bold", fontsize=13, x=-0.66)
    fig.legend(handles=[Line2D([], [], color=TAKE, marker="o", ms=7, label="in heatwave water"), Line2D([], [], color=GIVE, marker="o", ms=7, label="after a cyclone")],
               loc="lower left", bbox_to_anchor=(0.60, -0.01), ncol=2, frameon=False, fontsize=12)
    return _save(fig, FIGURE)


# ---------------------------------------------------------------- the page

def write(cfg: Config, res: dict | None = None) -> Path:
    res = res or load()
    plot(cfg, res)
    h, c, r, k = res["heatwaves"], res["cyclones"], res["reading"], res["chance"]
    v, w, sea = res["ranks"]["values"], res["ranks"]["departures"], res["heatwaves_by_sea"]
    west, east = H.SEAS
    L = ["# Do instruments in the water see the same two steps?", "",
         f"Generated {date.today().isoformat()} by `picopast floats`. Rules: `docs/accuracy_preregistration.md`, Part I, committed before any measured value was split by heatwave or storm.", "",
         "Satellites see the surface from above. BGC-Argo floats drift in the Arabian Sea and the Bay of Bengal and measure chlorophyll from the surface down, every 1 to 10 days. "
         "They check the *direction and size* of the two steps of the story in the water itself.", "", "**In short**", "",
         f"- **Heatwaves take: {r['heatwaves']['reading']}.** The same float, in the same sea and month, measures {size(h['chl20'])} less chlorophyll near the surface when it drifts in heatwave water "
         f"({h['chl20']['profiles_heatwave']:,} profiles in heatwaves, {h['chl20']['profiles_normal']:,} in normal water, {h['chl20']['floats']} floats).",
         f"- **Cyclones give: {r['cyclones']['reading']}.** In the 17 days after a cyclone passed within 150 km, chlorophyll near the surface is {size(c['chl20'])} higher than in the 16 days before, "
         f"beyond what the season does ({c['chl20']['storms']} storms, {c['chl20']['floats']} floats).",
         f"- **Not only stirred up.** After a cyclone the whole upper 100 m holds {size(c['chl100'])} more chlorophyll. Stirring inside these 100 m would leave their mean unchanged, "
         f"so the storm did more than mix what was already there. In heatwaves the upper 100 m loses {size(h['chl100'])}: most of the loss is near the surface.",
         "- **What floats cannot say:** they measure chlorophyll, not picoeukaryotes. They support the two steps for phytoplankton as a whole, not for the group.", "",
         f"![Floats](figures/{FIGURE})", "",
         "Left: every profile; the dashed line parts the two seas. Right: the change in each measure, with 95% intervals; the scale is logarithmic, so a halving and a doubling are equally far from 0.", "",
         "## 1. Heatwaves", "",
         "Each float is compared with itself: one regression with the float's own level, the month and sea, and the satellite's usual chlorophyll for that place and time of year. "
         "Only water without a storm within 500 km in the 24 days before counts. Whole years are redrawn for the interval.", "",
         f"| Measure | Change in heatwave water | {west} | {east} | Profiles: heatwave / normal | Floats |", "| --- | --- | --- | --- | --- | --- |"]
    for m, name in MEASURES.items():
        s, each = h[m], [effect(m, sea[m][x]) if m in sea else "" for x in H.SEAS]
        L.append(f"| {'**' + name + '** (the test)' if m == 'chl20' else name} | {effect(m, s)} | {each[0]} | {each[1]} | {s['profiles_heatwave']:,} / {s['profiles_normal']:,} | {s['floats']} |")
    n, y = res["beside"]["night profiles only"], res["beside"]["inside one year only"]["heatwaves"]
    L += ["", f"- Night profiles only, where the sun cannot dim the glow: {pc(n['heatwaves'])}.", f"- Each float compared only with itself inside one year: {pc(y)}.",
          f"- Light scatter falls by only {abs(percent(h['bbp20']['estimate'])):.0f}%. So part of the chlorophyll loss can be **less chlorophyll in each cell** and not fewer cells. Cells in warm, bright, "
          "nutrient-poor water carry less of it.", "",
          "## 2. Cyclones", "",
          "Days 1 to 17 after the storm passed the float, minus the 16 days before, minus the same change around storm-free profiles of the same sea and season. Whole storms are redrawn.", "",
          "| Measure | Change after a cyclone | Storms | Storm–float pairs | Floats |", "| --- | --- | --- | --- | --- |"]
    for m, name in MEASURES.items():
        s = c[m]
        L.append(f"| {'**' + name + '** (the test)' if m == 'chl20' else name} | {effect(m, s)} | {s['storms']} | {s['pairs']} | {s.get('floats', '')} |")
    wide = res["beside"]["storms within 300 km"]["cyclones"]
    L += ["", f"- Night profiles only: {pc(n['cyclones'])} ({n['cyclones']['storms']} storms).", f"- Storms within 300 km of a float: {pc(wide)} ({wide['storms']} storms).", "",
          "## 3. How far can chance move these numbers? (post hoc)", "",
          "Looked at after the verdict, as a check on it.", ""]
    low, mean, high, up = (minus(f"{percent(x):+.0f}%") for x in (k["heatwaves"]["lowest"], k["heatwaves"]["mean"], k["heatwaves"]["highest"], k["cyclones"]["highest"]))
    L += [f"- **Heatwave dates from the wrong year.** Each profile got the heatwave state of its place and day in {k['heatwaves']['years']} other years. That effect should be zero. "
          f"It is {mean} on average, and the single years run from {low} to {high}. The real one, {pc(h['chl20'], False)}, lies outside all of them.",
          f"- **Random storm-free moments in place of the storms**, {k['cyclones']['draws']:,} times: the largest change is {up}. The real one is {pc(c['chl20'], False)}.",
          f"- **The honest interval is wider.** The spread of these runs gives {pc(k['heatwaves']['interval'])} for heatwaves and {pc(k['cyclones']['interval'])} for cyclones. "
          "The direction does not change; the size is less certain than the tables say.",
          *pigment(res.get("same_profiles")), "",
          "## 4. Does our index rank the water as the floats do?", "",
          f"Inside each float with at least {MIN_PROFILES} matched profiles: does the index of that place and week rank the profiles as the float's own chlorophyll does? Satellite chlorophyll is the rival.", "",
          "| What is ranked | Our index, ρ | Satellite chlorophyll, ρ | Difference | Right side of the float's middle value: index | Satellite chlorophyll |", "| --- | --- | --- | --- | --- | --- |"]
    for name, x in (("the values", v), ("the departures from the usual state", w)):
        m = x["matrix"]
        rival = m["rivals"]["satellite chlorophyll"]
        L.append(f"| {name} | {rank(x['index'])} | {rank(x['chl'])} | {plain(x['difference'], 3)} | {ci(m['score']['right'])} | {pct(rival['right'])} |")
    L += ["", f"- {v['profiles']:,} profiles of {v['floats']} floats. The index does **not** rank the floats' chlorophyll better than satellite chlorophyll does. It is not built to: floats measure all chlorophyll, "
          "the index one group.",
          "- The departures are the harder question, because the season is taken out. Both satellites' estimates answer it only in part.", "",
          "## 5. What this check cannot say", "",
          "- Not the group. No float counts picoeukaryotes.",
          "- Not the area. Floats give the change where they are; how much sea was in a heatwave comes from the maps.",
          f"- Not the balance. {c['chl20']['storms']} storms and {h['chl20']['floats']} floats show the direction of both steps, not how much of the loss cyclones give back.",
          "- Chlorophyll near the surface is measured by its glow. Daytime profiles are corrected for the dimming by the sun; night profiles alone say the same.", "",
          "## Data", "",
          f"Merged profile files (Sprof) of the Argo data centre, {res['first']} to {res['last']}, {100 * res['day_share']:.0f}% taken by day. These data were collected and made freely available by the "
          f"International Argo Program and the national programs that contribute to it (Argo, {SOURCE}). `picopast floats --fetch` downloads them again.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
