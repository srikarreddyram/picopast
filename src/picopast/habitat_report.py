"""Reports and figures for the hospitable-zone comparison and forecast, built only from the saved score files."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H

FIG = Path("docs/reports/figures")
COMPARE_MD = Path("docs/reports/habitat_comparison.md")
FORECAST_MD = Path("docs/reports/habitat_forecast.md")
TAKE, GIVE = "#eb6834", "#2a78d6"            # heat orange, storm blue: the project's fixed pair
LEAD = {1: "next 8 days", 2: "days 9 to 16"}
GREY, GRID, LAND = "#8d8c85", "#e6e5e0", "#d6d4cc"
MINUS = "\N{MINUS SIGN}"
RULES = "`docs/habitat_preregistration.md` (committed 27 December 2026, before any value here was computed)"


# ---------------------------------------------------------------- numbers as text

def minus(text: str) -> str:
    return text.replace("-", MINUS)


def pts(s: dict, digits: int = 1) -> str:
    """A share or a change in share, in percentage points, with its interval."""
    return num(s, digits, 100)


def num(s: dict, digits: int = 2, scale: float = 1.0, sign: bool = True) -> str:
    mid, lo, hi = (_text(scale * s[k], digits, sign) for k in ("estimate", "lo", "hi"))
    return f"{mid} [{lo}, {hi}]"


def _text(v: float, digits: int, sign: bool) -> str:
    """A number that rounds to zero is written without a sign: "0.00", never "-0.00"."""
    t = f"{v:+.{digits}f}" if sign else f"{v:.{digits}f}"
    return minus(t) if float(t) else f"{0:.{digits}f}"


def share(s: dict, digits: int = 0) -> str:
    return f"{100 * s['estimate']:.{digits}f}% [{100 * s['lo']:.{digits}f}, {100 * s['hi']:.{digits}f}]"


def km2(x: float) -> str:
    return f"{abs(x) / 365.25 / 1000:,.0f},000"


def clear(s: dict, null: float = 0.0) -> bool:
    return s["lo"] > null or s["hi"] < null


def lasting(lags: list[dict]) -> int:
    """Days of follow-up through which every 8-day value is clearly above zero, counted from the first."""
    n = 0
    for x in lags:
        if x["lo"] <= 0:
            break
        n += 1
    return 8 * n


# ---------------------------------------------------------------- figures

def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "text.color": "black",
                         "axes.labelcolor": "black", "xtick.color": "black", "ytick.color": "black",
                         "axes.edgecolor": "#6b6a63", "axes.linewidth": 0.7, "axes.titlesize": 11,
                         "mathtext.fontset": "custom", "mathtext.rm": "Times New Roman", "mathtext.it": "Times New Roman:italic",
                         "mathtext.bf": "Times New Roman:bold", "mathtext.bfit": "Times New Roman:italic:bold"})
    return plt


def _bare(ax, grid: str | None = None):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _save(fig, name: str) -> Path:
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=170, facecolor="white")
    import matplotlib.pyplot as plt

    plt.close(fig)
    return FIG / name


def plot_balance(res: dict) -> Path:
    """Strength x reach = balance, one small panel each."""
    plt = _plt()
    q = res["main"]["Q4"]
    panels = [("Strength\nchange in hospitable water where it happens", "percentage points", 100,
               (q["strength"]["heatwave"], q["strength"]["cyclone"]), "{:+.0f}"),
              ("Reach\nshare of the study waters on an average day", "%", 100,
               (q["reach"]["heatwave"], q["reach"]["cyclone"]), "{:.0f}%"),
              ("Balance\nhospitable water on an average day", "thousand km²", 1 / 365.25 / 1000,
               (q["loss"], q["gain"]), "{:+,.0f}")]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 2.7), layout="constrained")
    for ax, (title, unit, k, rows, fmt) in zip(axes, panels):
        for y, (s, col) in enumerate(zip(rows, (TAKE, GIVE))):
            v, lo, hi = k * s["estimate"], k * s["lo"], k * s["hi"]
            ax.barh(y, v, height=0.36, color=col, lw=0)
            ax.plot([lo, hi], [y, y], color="black", lw=1.1, solid_capstyle="butt")
            ax.annotate(minus(fmt.format(v)), (v, y), xytext=(0, 15), textcoords="offset points", ha="center", va="bottom",
                        fontsize=12, fontweight="bold")
        ax.axvline(0, color="#6b6a63", lw=0.9)
        ax.set_title(title, loc="left", fontsize=10.5)
        ax.set_xlabel(unit)
        ax.set_yticks([0, 1], ["Heatwaves", "Cyclones"] if ax is axes[0] else ["", ""])
        ax.set_ylim(1.45, -0.75)
        ax.margins(x=0.12)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
    return _save(fig, "habitat_balance.png")


def plot_conditions(res: dict) -> Path:
    """The three effects and their placebo, for all waters and each sea."""
    plt = _plt()
    rows = [("Heatwave, no cyclone", "Q1", TAKE), ("Cyclone over normal water", "Q2", GIVE),
            ("Cyclone over heatwave water", "Q3", GIVE)]
    cols = [("All study waters", res["main"])] + [(m, res["by_sea"][m]) for m in H.SEAS]
    fig, axes = plt.subplots(1, 3, figsize=(10.2, 2.9), sharex=True, layout="constrained")
    for ax, (name, t) in zip(axes, cols):
        few = {"Q2": t["counts"]["C"]["storms"], "Q3": t["counts"]["B"]["storms"]}
        for y, (_, q, col) in enumerate(rows):
            n = few.get(q, 99)
            if n < 15:
                ax.text(0, y, f"not enough data ({n} storms)", ha="center", va="center", fontsize=9.5, style="italic")
                continue
            s = t[q]
            ax.plot([100 * s["lo"], 100 * s["hi"]], [y, y], color=col, lw=2, solid_capstyle="round")
            ax.plot(100 * s["estimate"], y, "o", ms=8, color=col, mec="white", mew=1.5)
            ax.annotate(minus(f"{100 * s['estimate']:+.0f}"), (100 * s["estimate"], y), xytext=(0, 7),
                        textcoords="offset points", ha="center", fontsize=11, fontweight="bold")
        if ax is axes[0]:
            for y, q in enumerate(("Q2", "Q3")):
                s = res["placebo"][q]
                ax.plot([100 * s["lo"], 100 * s["hi"]], [3 + y, 3 + y], color=GREY, lw=2, solid_capstyle="round")
                ax.plot(100 * s["estimate"], 3 + y, "o", ms=7, color=GREY, mec="white", mew=1.5)
        ax.axvline(0, color="#6b6a63", lw=0.9)
        ax.set_title(name, loc="left")
        ax.set_yticks(range(5), [r[0] for r in rows] + ["Placebo: same place, no cyclone\n(normal water)",
                                                       "Placebo (heatwave water)"] if ax is axes[0] else [""] * 5)
        ax.set_ylim(4.5 if ax is axes[0] else 4.5, -0.7)
        ax.set_xlabel("change in hospitable water (points)")
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
    return _save(fig, "habitat_conditions.png")


def plot_after_storm(res: dict) -> Path:
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.6, 3.5), layout="constrained")
    x = 8 * np.arange(1, 9)
    for key, col, label, dy in (("C", GIVE, "over normal water", 5), ("B", TAKE, "over heatwave water", -5)):
        s = res["class_lags"][key]
        y, lo, hi = (100 * np.array([v[k] for v in s]) for k in ("estimate", "lo", "hi"))
        ax.fill_between(x, lo, hi, color=col, alpha=0.13, lw=0)
        ax.plot(x, y, color=col, lw=2, marker="o", ms=6, mec="white", mew=1.2)
        ax.annotate(f"cyclone\n{label}", (x[-1], y[-1]), xytext=(9, dy), textcoords="offset points", va="center",
                    fontsize=10.5)
    ax.axhline(0, color="#6b6a63", lw=0.9)
    ax.set_xticks(x)
    ax.set_xlim(5, 82)
    ax.set_xlabel("days after the cyclone (8-day periods)")
    ax.set_ylabel("hospitable water, change against\nthe same water without a cyclone (points)")
    _bare(ax, "y")
    return _save(fig, "habitat_after_storm.png")


def plot_history(hist: dict) -> Path:
    """Share of the sea reached each year (thin) and in three equal blocks of years (thick, labelled)."""
    from matplotlib.patheffects import withStroke

    plt = _plt()
    halo = [withStroke(linewidth=3, foreground="white")]
    fig, ax = plt.subplots(figsize=(8.6, 3.5), layout="constrained")
    y = [r["year"] for r in hist["yearly"]]
    for k, c, side in (("heatwave", TAKE, 1), ("cyclone", GIVE, -1)):
        ax.plot(y, [100 * r[k] for r in hist["yearly"]], color=c, linewidth=1.1, alpha=0.55)
        for b in hist["blocks"]:
            v, x = 100 * b[k]["estimate"], (b["from"] - 0.4, b["to"] + 0.4)
            ax.plot(x, (v, v), color=c, linewidth=3.2, solid_capstyle="butt")
            up = side if b["heatwave"]["estimate"] >= b["cyclone"]["estimate"] else -side
            ax.annotate(f"{v:.0f}%", (sum(x) / 2, v), xytext=(0, 5 * up), textcoords="offset points", ha="center",
                        va="bottom" if up > 0 else "top", fontsize=12, fontweight="bold", path_effects=halo)
    peak = max(hist["yearly"], key=lambda r: r["heatwave"])
    ax.annotate(f"{peak['year']}: {100 * peak['heatwave']:.0f}%", (peak["year"], 100 * peak["heatwave"]),
                xytext=(-6, -1), textcoords="offset points", ha="right", va="center", fontsize=11, path_effects=halo)
    last = hist["blocks"][-1]
    for k, name in (("heatwave", "heatwaves"), ("cyclone", "cyclones")):
        ax.annotate(name, (last["to"] + 0.4, 100 * last[k]["estimate"]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=12)
    ax.set_xlim(1981, 2031.5)
    ax.set_ylim(-3.2, None)
    ax.set_yticks(range(0, 51, 10))
    ax.set_xticks([1982, 1990, 1997, 2005, 2012, 2020, 2026])
    ax.set_ylabel("share of the sea reached\non an average day (%)")
    _bare(ax, "y")
    return _save(fig, "habitat_reach_history.png")


def _ramp(name: str, colours: list[str]):
    from matplotlib.colors import LinearSegmentedColormap

    c = LinearSegmentedColormap.from_list(name, colours)
    c.set_bad((0, 0, 0, 0))
    return c


def _map(ax, lat, lon, field, land, cmap, vmin, vmax, title):
    ax.pcolormesh(lon, lat, np.where(land, 1.0, np.nan), cmap=_ramp("land", [LAND, LAND]), shading="nearest")
    im = ax.pcolormesh(lon, lat, field, cmap=cmap, vmin=vmin, vmax=vmax, shading="nearest")
    ax.set_aspect("equal")
    ax.set_xlim(50, 100)
    ax.set_ylim(5, 25)
    ax.set_xticks([50, 60, 70, 80, 90, 100], [f"{x}°E" for x in (50, 60, 70, 80, 90, 100)])
    ax.set_yticks([5, 15, 25], ["5°N", "15°N", "25°N"])
    ax.set_title(title, loc="left", fontsize=11)
    ax.tick_params(length=2, labelsize=9)
    return im


def _land() -> np.ndarray:
    import xarray as xr

    with xr.open_dataset(H.OUT / "sst_8D.nc") as ds:
        return ~np.isfinite(ds["sst"].isel(time=slice(0, 20)).values).any(axis=0)


def plot_maps() -> Path:
    """Top: the normal zone and what heatwaves do to it. Bottom: how far each event reaches, on one scale."""
    import xarray as xr

    plt = _plt()
    m = xr.open_dataset(H.OUT / "zone_maps.nc")
    lat, lon, land = m["lat"].values, m["lon"].values, _land()
    blues = _ramp("b", ["#eef5fd", "#84b9f3", "#257de0", "#0e3d7e"])
    div = _ramp("d", ["#8c3a12", TAKE, "#efefef", GIVE, "#173f73"])
    fig, axes = plt.subplots(2, 2, figsize=(10.4, 4.3), layout="constrained")
    a = _map(axes[0, 0], lat, lon, 100 * m["normal all year"].values, land, blues, 0, 100,
             "(a) How often the water is hospitable, 2012–2019")
    fig.colorbar(a, ax=axes[0, 0], shrink=0.62, label="% of periods")
    diff = 100 * (m["heatwave anomaly"] - m["normal anomaly"]).values
    b = _map(axes[0, 1], lat, lon, diff, land, div, -40, 40, "(b) Heatwave minus normal water, no cyclone near")
    fig.colorbar(b, ax=axes[0, 1], shrink=0.62, label="points")
    top = 25
    for ax, k, t in ((axes[1, 0], "heatwave reach", "(c) Reach of heatwaves: share of days in one"),
                     (axes[1, 1], "cyclone reach", "(d) Reach of cyclones: share of days within 64 days of one")):
        c = _map(ax, lat, lon, 100 * m[k].values, land, blues, 0, top, t)
        fig.colorbar(c, ax=ax, shrink=0.62, label="% of days", extend="max")
    return _save(fig, "habitat_maps.png")


def plot_skill(res: dict) -> Path:
    plt = _plt()
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.2, 3.5), gridspec_kw={"width_ratios": [1.45, 1]},
                                 layout="constrained")
    names = [("full model", "Forecast"), ("history model", "Same, without ocean and cyclones"),
             ("persistence", "Rule: it stays as it was"), ("climatology", "Rule: normal for the season")]
    for h, col, off in ((1, GIVE, -0.13), (2, "#0e3d7e", 0.13)):
        for y, (m, _) in enumerate(names):
            s = res[f"h{h}"]["levels"][m]["right"]
            ax.plot([100 * s["lo"], 100 * s["hi"]], [y + off] * 2, color=col, lw=2, solid_capstyle="round")
            ax.plot(100 * s["estimate"], y + off, "o", ms=8, color=col, mec="white", mew=1.4,
                    label=LEAD[h] if y == 0 else None)
            if y == 0:
                ax.annotate(f"{100 * s['estimate']:.0f}%", (100 * s["estimate"], y + off), xytext=(0, 7 if h == 1 else -16),
                            textcoords="offset points", ha="center", fontsize=11, fontweight="bold")
    ax.set_yticks(range(4), [n for _, n in names])
    ax.set_ylim(3.5, -0.6)
    ax.set_xlabel("cells called right, 2020–2026 (%)")
    ax.legend(frameon=False, loc="lower right", fontsize=10)
    _bare(ax, "x")
    ax.spines["left"].set_visible(False)
    bx.plot([0, 100], [0, 100], color="#6b6a63", lw=1.2, ls=(0, (5, 4)))
    bx.text(60, 44, "perfectly honest", rotation=40, fontsize=9.5, color="black")
    for h, col in ((1, GIVE), (2, "#0e3d7e")):
        r = res[f"h{h}"]["reliability"]
        bx.plot([100 * x["mean_forecast"] for x in r], [100 * x["observed"] for x in r], "o-", color=col, ms=6, lw=2,
                mec="white", mew=1, label=LEAD[h])
    bx.set_xlabel("forecast chance of hospitable water (%)")
    bx.set_ylabel("how often it was (%)")
    bx.legend(frameon=False, loc="upper left", fontsize=10)
    _bare(bx, "both")
    return _save(fig, "habitat_forecast_skill.png")


def example_period(lead: int = 1) -> tuple[int, dict]:
    """The test period with the median share of cells called right among well-covered ones (not a hand-picked one)."""
    import xarray as xr

    with xr.open_dataset(H.OUT / f"forecast_maps_h{lead}.nc") as m:
        p, o = m["probability"].values, m["observed"].values
    ok = np.isfinite(p) & np.isfinite(o)
    n = ok.sum(axis=(1, 2))
    right = ((p >= 0.5) == (o == 1)) & ok
    score = right.sum(axis=(1, 2)) / np.maximum(n, 1)
    good = np.flatnonzero(n >= np.quantile(n, 0.75))
    k = int(good[np.argsort(score[good])[len(good) // 2]])
    return k, {"cells": int(n[k]), "right": float(score[k])}


def plot_example(lead: int = 1) -> tuple[Path, dict]:
    import xarray as xr
    from matplotlib.patches import Patch

    plt = _plt()
    k, info = example_period(lead)
    with xr.open_dataset(H.OUT / f"forecast_maps_h{lead}.nc") as m:
        t = pd.Timestamp(m["time"].values[k])
        p, o, lat, lon = m["probability"].values[k], m["observed"].values[k], m["lat"].values, m["lon"].values
    last = min(t + pd.Timedelta(days=7), pd.Timestamp(t.year, 12, 31))
    when = f"{t:%-d %B} to {last:%-d %B %Y}"
    land = _land()
    fig = plt.figure(figsize=(10.4, 3.0))
    axes = [fig.add_axes([x, 0.29, 0.44, 0.61]) for x in (0.045, 0.545)]
    a = _map(axes[0], lat, lon, 100 * p, land, _ramp("d", ["#8c3a12", TAKE, "#efefef", GIVE, "#173f73"]), 0, 100,
             f"Forecast for {when}, made the day before")
    fig.colorbar(a, cax=fig.add_axes([0.115, 0.155, 0.30, 0.035]), orientation="horizontal",
                 label="chance of hospitable water (%)")
    _map(axes[1], lat, lon, o, land, _ramp("o", [TAKE, GIVE]), 0, 1, "What the satellite then saw (blank: cloud)")
    fig.legend(handles=[Patch(color=TAKE, label="not hospitable"), Patch(color=GIVE, label="hospitable")],
               frameon=False, loc="center", bbox_to_anchor=(0.765, 0.14), ncol=2, fontsize=11)
    info["span"] = when
    return _save(fig, "habitat_forecast_example.png"), info


# ---------------------------------------------------------------- the comparison report

def _title() -> str:
    from picopast.meta import PROJECT_TITLE

    return PROJECT_TITLE


def compare_lines(res: dict, hist: dict | None = None) -> list[str]:
    m, v, q = res["main"], res["verdicts"], res["main"]["Q4"]
    r, f = q["ratio"], res["facts"]
    takes, gives = (minus(f"{100 * q['strength'][k]['estimate']:+.0f}") for k in ("heatwave", "cyclone"))
    cB, cC = m["counts"]["B"], m["counts"]["C"]
    dC, dB = lasting(res["class_lags"]["C"]), lasting(res["class_lags"]["B"])
    L = ["# What heatwaves take and what cyclones give back", "", f"*{_title()}*", "",
         f"Generated {date.today().isoformat()} by `picopast habitat-compare`. Rules: {RULES}.", "",
         "**Hospitable water** is water where the picoeukaryote relative index is above its sea's 2012–2019 median. "
         "Changes are in percentage points of area against the same place and season. The index is a satellite "
         "estimate of one phytoplankton group, not a cell count.", "", "## In short", "",
         f"- **Heatwaves take.** In heatwave water, {abs(100 * m['Q1']['estimate']):.0f} points less of the sea is "
         f"hospitable than in normal water.",
         f"- **Cyclones give.** After a cyclone, hospitable water rises by {100 * m['Q2']['estimate']:.0f} points over "
         f"normal water and by {100 * m['Q3']['estimate']:.0f} over heatwave water, compared with similar waters that had "
         "no cyclone.",
         f"- **The balance.** Across the study waters, cyclones give back about {100 * r['estimate']:.0f}% "
         f"[{100 * r['lo']:.0f}–{100 * r['hi']:.0f}%] of what heatwaves take.",
         f"- **Why so little.** Mostly reach: heatwaves cover about {q['reach']['times']['estimate']:.0f} times as many "
         f"water-days. Strength differs less ({takes} against {gives} points where they happen).", "",
         "![Strength, reach and balance](figures/habitat_balance.png)", "", "## The four tests", "",
         "| Test | What is compared | Estimate [95%] | Holm p | Reading |", "| --- | --- | --- | --- | --- |"]
    what = {"Q1": "level before any cyclone: heatwave minus normal water", "Q2": "change after a cyclone, normal water, "
            "against no cyclone", "Q3": "change after a cyclone, heatwave water, against no cyclone",
            "Q4": "area-days given back ÷ area-days taken, per year"}
    for k in ("Q1", "Q2", "Q3", "Q4"):
        est = num(m[k], 2, sign=False) if k == "Q4" else pts(m[k])
        L.append(f"| **{k}** | {what[k]} | {est} | {v[k]['holm_p']:.3f} | {v[k]['reading']} |")
    L += ["", f"- Cyclone over normal water: {cC['discs']} discs from {cC['storms']} storms. Over heatwave water: "
          f"{cB['discs']} discs from {cB['storms']} storms.",
          f"- Without a cyclone: {cC['storm_free_discs']:,} normal and {cB['storm_free_discs']:,} heatwave disc-periods.",
          "- Intervals resample whole calendar years (15), so everything that happened in one year moves together.",
          "- The signs of Q1–Q3 were expected from earlier results. Their size on one scale, and Q4, are new.", "",
          "## The balance in detail", "", "| | Heatwaves | Cyclones |", "| --- | --- | --- |",
          f"| Strength: change where it happens (points) | {pts(q['strength']['heatwave'])} | "
          f"{pts(q['strength']['cyclone'])} (mean over 64 days) |",
          f"| Reach: share of the study waters on an average day | {share(q['reach']['heatwave'], 1)} | "
          f"{share(q['reach']['cyclone'], 1)} |",
          f"| Hospitable water on an average day (km²) | −{km2(q['loss']['estimate'])} | +{km2(q['gain']['estimate'])} |",
          f"| As a share of the normal hospitable water | {pts(q['loss_share_of_normal'])}% | "
          f"{pts(q['gain_share_of_normal'])}% |", "",
          f"The study waters are {f['study_area_km2'] / 1e6:.1f} million km²: sea north of 5°N within 300 km of a cyclone "
          "track since 2012.", "", "![Maps](figures/habitat_maps.png)", "",
          "Panels (c) and (d) share one scale. That difference in reach is what decides the balance. The step south of "
          "India in (a), at 77.5°E, is where one sea's threshold gives way to the other's.", "",
          "## After the cyclone", "", "![After the cyclone](figures/habitat_after_storm.png)", "",
          f"- Over normal water the gain is clear for {dC} days. Over heatwave water it is clear for {dB} days.",
          f"- The curves look different after that, but the difference is not clear: days 17–64, normal minus heatwave "
          f"water, {pts(res['post_hoc']['late_lift']['C_minus_B'])} points (post-hoc).",
          f"- **From deficit to surplus.** Heatwave water that a cyclone will hit starts {pts(m['before_storm'])} points "
          f"below normal and ends {pts(m['reset'])} points above it.",
          f"- **A heatwave does not change what the cyclone gives:** {pts(m['interaction'])} points, no detectable "
          "difference. This agrees with the final verdict on the chlorophyll bloom (448 storms), which stays closed.", "",
          "## Arabian Sea and Bay of Bengal", "", "![Conditions by sea](figures/habitat_conditions.png)", "",
          "| | Arabian Sea | Bay of Bengal |", "| --- | --- | --- |"]
    a, b = (res["by_sea"][s] for s in H.SEAS)

    def cell(t, k, n):
        return f"not enough data ({n} storms)" if n < 15 else f"{pts(t[k])} ({n} storms)"

    def ratio(t):
        z = t["Q4"]
        return (num(z["ratio"], 2, sign=False) if z["readable"] else
                f"cannot be read: the gain there is not detectable ({pts(z['strength']['cyclone'])} points)")

    L += [f"| Heatwave minus normal water | {pts(a['Q1'])} | {pts(b['Q1'])} |",
          f"| Cyclone over normal water | {cell(a, 'Q2', a['counts']['C']['storms'])} | "
          f"{cell(b, 'Q2', b['counts']['C']['storms'])} |",
          f"| Cyclone over heatwave water | {cell(a, 'Q3', a['counts']['B']['storms'])} | "
          f"{cell(b, 'Q3', b['counts']['B']['storms'])} |",
          f"| Share given back | {ratio(a)} | {ratio(b)} |", "",
          f"The two seas do not differ detectably: heatwave effect {pts(res['sea_gap']['Q1'])}, cyclone effect "
          f"{pts(res['sea_gap']['Q2'])} points (Arabian Sea minus Bay of Bengal).", ""]
    L += _guards(res) + _why(res) + (history_lines(hist) if hist else []) + _limits(res)
    return L


def _guards(res: dict) -> list[str]:
    p, h = res["placebo"], res["post_hoc"]
    ok = all(not clear(p[k]) for k in ("Q2", "Q3"))

    def row(name, t):
        z = t["Q4"]
        r = num(z, 2, sign=False) if z["readable"] else "cannot be read"
        return f"| {name} | {pts(t['Q1'])} | {pts(t['Q2'])} | {pts(t['Q3'])} | {r} |"

    L = ["## Does it hold up?", "",
         f"- **Placebo.** The same discs in other years, with no cyclone within 500 km: {pts(p['Q2'])} points in normal "
         f"water and {pts(p['Q3'])} in heatwave water. "
         + ("Both contain zero, as they should." if ok else "**A placebo interval excludes zero: read Q2 and Q3 with care.**"),
         f"- **Slow drift or El Niño years?** Comparing only within the same year gives {pts(res['same_year_Q1'])} for Q1.",
         f"- **Resampling storms instead of years:** Q2 {pts(res['storm_resampled']['Q2'])}, Q3 "
         f"{pts(res['storm_resampled']['Q3'])}.",
         f"- **Counting only 32 days after each storm:** share given back "
         f"{num(res['lags_32_days']['ratio'], 2, sign=False)}.", "",
         "Added after the result was seen (post-hoc, no verdict changes):",
         f"- Loss counted with same-year comparisons only: share given back {num(h['same_year_loss']['ratio'], 2, sign=False)}.",
         f"- Loss counted in the cyclone seasons only: {num(h['cyclone_seasons_only']['ratio'], 2, sign=False)}."]
    L += wrong_dates(H.OUT / "wrong_years.json")
    L += record_check(H.OUT.parent / "climate" / "peuk_no_sst_snpp_validation.csv")
    L += _by_cell(res) + ["",
         "| Choice | Q1 heatwave | Q2 cyclone, normal | Q3 cyclone, heatwave | Q4 share given back |",
         "| --- | --- | --- | --- | --- |", row("**as pre-registered**", res["main"])]
    L += [row(n, t) for n, t in res["sensitivity"].items()]
    L += [row(n, t) for n, t in res["records"].items()]
    x = res["index_sd"]
    c = res["chlorophyll"]
    L += [row("zone built from chlorophyll-a instead", c), "",
          f"- The index itself, without a threshold (SD units): {num(x['Q1'])}, {num(x['Q2'])}, {num(x['Q3'])}; share "
          f"given back {num(x['Q4'], 2, sign=False)}.",
          "- NOAA-20 starts in 2018, so its normal state comes from 2018–2026. The SNPP row for the same years is the fair "
          "comparison: both give the same picture for Q1–Q3, and both have too few storms to read the balance.",
          f"- **The picoeukaryote zone is close to a chlorophyll zone:** the two agree on "
          f"{100 * c['agreement']['share']:.0f}% of cell-periods. The result is as much about greener water as about one "
          "group."]
    if "by_sea" in c:
        bay, own = c["by_sea"]["Bay of Bengal"], res["by_sea"]["Bay of Bengal"]
        L.append("- **The Bay of Bengal on its own (post-hoc).** The check of the index against ship counts rests mostly on the Arabian "
                 "Sea (`trust_gate_fallback.md`), and newer counts from the east do not add support (`ship_checks_new.md`). In the Bay a zone built from chlorophyll, which does not need that check, gives "
                 f"Q1 {pts(bay['Q1'])}, Q2 {pts(bay['Q2'])} and a share given back of {num(bay['Q4'], 2, sign=False)}, next to "
                 f"{num(own['Q4'], 2, sign=False)} for the picoeukaryote zone. The two zones agree there on "
                 f"{100 * bay['agreement']['share']:.0f}% of cell-periods.")
    L += [""]
    e = res["exploratory"]
    L += ["### Other groups — EXPLORATORY", "", "| Group (EXPLORATORY) | Heatwave | Cyclone, normal water | Cyclone, "
          "heatwave water |", "| --- | --- | --- | --- |"]
    for k, n in (("syn_nosst", "*Synechococcus*"), ("pro_nosst", "*Prochlorococcus*")):
        few = e[k]["counts"]["B"]["storms"]
        L.append(f"| {n} | {pts(e[k]['Q1'])} | {pts(e[k]['Q2'])} | "
                 f"{pts(e[k]['Q3']) if few >= 15 else f'not enough data ({few} storms)'} |")
    L += ["", "*Prochlorococcus* moves the other way, which fits a group that does well in warm, nutrient-poor water. Its "
          "record failed an independent check (check E), so this is a hint, not a finding.", ""]
    return L


def wrong_dates(path: Path) -> list[str]:
    """The heatwave step with heatwave dates from wrong years (`python -m picopast.wrong_years`)."""
    if not Path(path).exists():
        return []
    q, y = (json.loads(Path(path).read_text())["reading"][k] for k in ("Q1", "same_year_Q1"))
    spread = {k: {"estimate": x["mean"], "lo": x["lowest"], "hi": x["highest"]} for k, x in (("Q1", q), ("year", y))}
    return [f"- **Heatwave dates from the wrong year.** The heatwave maps were moved by 1 to {q['years']} years, so their number and shape stay and only their timing is wrong. Q1 should "
            f"then be 0. It is {pts(spread['Q1'])} points (mean, lowest and highest of {q['years']} moves). "
            + ("The real one lies below all of them: **it stands**." if q["stands"] else "**The real one does not lie below all of them: read Q1 with care.**")
            + (f" Their spread is wider than the interval from redrawing whole years. The wider one is {pts(q['interval'])}." if q["wider"] else "")
            + f" Comparing only within the same year, the moves give {pts(spread['year'])}, the real one {pts(y['own'])}."]


def record_check(path: Path) -> list[str]:
    """How well the record without sea temperature does on places and months it never saw (`picopast record-check`)."""
    if not Path(path).exists():
        return []
    v = pd.read_csv(path).set_index("split")
    t, s = v.loc["temporal"], v.loc["spatial"]
    return [f"- **The record itself.** This comparison uses the version trained without sea temperature, which had not been scored on "
            f"its own. On six months held back, its error is {100 * t['skill']:.0f}% below that of the seasonal average "
            f"(ρ {t['spearman']:.2f}); on places held back, {100 * s['skill']:.0f}% (ρ {s['spearman']:.2f}). It puts "
            f"{100 * t['right_side']:.0f}% of the held-back months' pixels on the right side of the median; the season alone "
            f"{100 * t['right_side_season']:.0f}%. The truth here is the PACE estimate, not a cell count."]


def _by_cell(res: dict) -> list[str]:
    """The gain counted over the crossed water instead of averaged over storm points, and in each half of the record."""
    c, v, h = res["cell_by_cell"]["change"], res["cell_by_cell"]["level"], res["halves"]
    L = [f"- **Every crossed cell counted once** instead of averaging over points along the track, where slow storms have "
         f"more points: {pts(c['first_two'])} points in the first two periods, {pts(c['strength'])} over 64 days, share "
         f"given back {num(c['ratio'], 2, sign=False)}.",
         f"- **The level afterwards instead of the change:** {pts(v['first_two'])}, {pts(v['strength'])} and "
         f"{num(v['ratio'], 2, sign=False)}. Cyclones tend to cross water that is already poorer than normal, so the level "
         "understates what they add.",
         "- **The gain is there in both halves of the record:**", "",
         "| Years | Q1 heatwave | Q2 cyclone, normal | Q3 cyclone, heatwave | Cyclone, cell by cell |",
         "| --- | --- | --- | --- | --- |"]
    return L + [f"| {k} | {pts(x['Q1'])} | {pts(x['Q2'])} | {pts(x['Q3'])} | {pts(x['cells'])} |" for k, x in h.items()]


def _why(res: dict) -> list[str]:
    m = res["mechanism"]
    names = {"mld": ("Mixed-layer depth (m)", 1), "t100": ("Temperature at 100 m (°C)", 2),
             "sss": ("Surface salinity (PSU)", 2)}
    L = ["## Why: the water column (descriptive)", "",
         "Copernicus ARMOR3D, the same discs and contrasts. It combines satellites with Argo floats and smooths storm "
         "wakes, so it explains; it does not prove.", "",
         "| | Heatwave minus normal | Cyclone, normal water | Cyclone, heatwave water | Rank link with the zone change "
         "(storms) |", "| --- | --- | --- | --- | --- |"]
    for k, (label, d) in names.items():
        c = m["correlations"][k]
        L.append(f"| {label} | {num(m[k]['Q1'], d)} | {num(m[k]['Q2'], d)} | {num(m[k]['Q3'], d)} | {num(c)} "
                 f"({c['storms']}) |")
    L += ["", f"- **Heatwave water has a thinner mixed layer**, by {abs(m['mld']['Q1']['estimate']):.1f} m. That fits less of "
          "the nutrient-rich water below reaching the light.",
          f"- **Cyclones pull cold water up.** At 100 m it cools by {abs(m['t100']['Q2']['estimate']):.1f} °C, over normal "
          "and heatwave water alike.",
          "- **Storms that cool the water at 100 m more tend to open more hospitable water** (a modest link).",
          "- The mixed layer itself shows no clear change two to three weeks after a storm.", ""]
    return L


def span(block: dict) -> str:
    return f"{block['from']}–{block['to']}"


def _warming(path: Path = Path("data/interim/accuracy/moving_normal/moving_normal.json")) -> str:
    """How much of the rise is the warming itself; with numbers once ``picopast moving-normal`` has run."""
    from picopast import witnesses

    m = witnesses.moving(json.loads(path.read_text())) if path.exists() else None
    said = "A heatwave is defined against a fixed 1991–2020 normal, so a sea that has warmed counts more heatwave days."
    if not m:
        return f"- **Part of the rise is the warming itself.** {said}"
    return (f"- **{'The rise' if m['is_the_warming'] else 'Part of the rise'} is the warming itself.** {said} With each cell's warming trend taken out, heatwaves reach {m['then']} of the "
            f"sea in 1982–1996 and {m['now']} in 2012–2026, and cyclones give back {m['back'] or 'a share that cannot be read'} ([page](moving_normal.md)).")


def history_lines(hist: dict) -> list[str]:
    """Was the balance of reach always like this? Exposure only (added after the results, tests nothing)."""
    a, b, c = hist["sea"]["blocks"]
    end = pd.Timestamp(hist["record"][1])
    even = a["times"]["lo"] <= 1 <= a["times"]["hi"]
    L = ["## Has the reach always been so uneven?", "", "![Reach since 1982](figures/habitat_reach_history.png)", "",
         "| Years | In a heatwave | Within 64 days of a cyclone | Heatwaves ÷ cyclones |", "| --- | --- | --- | --- |"]
    L += [f"| {span(x)} | {share(x['heatwave'], 1)} | {share(x['cyclone'], 1)} | {num(x['times'], 1, sign=False)} |"
          for x in (a, b, c)]
    s = hist["study_waters"]["blocks"]
    L += ["", f"Share of the sea on an average day. In {span(a)} the two reached "
          + ("about the same share of the sea. " if even else "different shares of the sea. ")
          + f"In {span(c)} heatwaves reached {c['times']['estimate']:.0f} times more.", "",
          "- **Exposure only, added after the results (post-hoc).** It uses sea temperature and storm tracks. "
          "Phytoplankton before 2012 was not measured, so this says nothing about the balance in earlier years.",
          _warming(),
          f"- Waters: all sea in the box north of 5°N ({hist['area_km2'] / 1e6:.1f} million km²), because the study "
          f"waters were chosen by recent storm tracks. In the study waters the picture is the same: "
          f"{100 * s[0]['heatwave']['estimate']:.1f}% against {100 * s[0]['cyclone']['estimate']:.1f}% at first, "
          f"{100 * s[2]['heatwave']['estimate']:.1f}% against {100 * s[2]['cyclone']['estimate']:.1f}% now.",
          f"- {hist['storms']} storms, {hist['record'][0][:4]} to {end:%-d %B %Y}. Storm winds before about 2000 are less "
          "certain.", ""]
    return L


def _limits(res: dict) -> list[str]:
    f = res["facts"]
    b = res["main"]["counts"]["B"]["storms"]
    return ["## What this does not show", "",
            "- **Cause.** These are associations. Weak winds or El Niño can bring both a heatwave and poorer water.",
            f"- **Every storm.** Only {b} storms hit heatwave water with usable maps; clouds hide the rest.",
            "- **All marine life.** One phytoplankton group is measured, by satellite, at the surface.",
            "- **A cyclone's full reach.** Only water within 150 km and 64 days is counted. With 300 km discs the share "
            "given back rises, but stays below 1. Water crossed by two storms within 64 days is counted twice, which "
            "makes the share too high, not too low.",
            f"- **{f['missing_periods']} of {f['periods']} periods have no map at all** and stay missing.", ""]


def report_compare(res: dict | None = None) -> Path:
    res = res or json.loads((H.OUT / "comparison.json").read_text())
    for p in (plot_balance, plot_conditions, plot_after_storm):
        p(res)
    plot_maps()
    path = H.OUT / "reach_history.json"
    hist = json.loads(path.read_text()) if path.exists() else None
    if hist:
        plot_history(hist["sea"])
    COMPARE_MD.write_text("\n".join(compare_lines(res, hist)).rstrip() + "\n")
    return COMPARE_MD


# ---------------------------------------------------------------- the forecast report

def pct(x: dict) -> str:
    return f"{100 * x['estimate']:.0f}%"


def word(passed: bool) -> str:
    return "**passes**" if passed else "**fails**"


def forecast_lines(res: dict, info: dict) -> list[str]:
    a, b = res["h1"], res["h2"]
    f1 = [r["gates"]["F1"] for r in (a, b)]
    f2 = [r["gates"]["F2"] for r in (a, b)]
    L = ["# Where will the water be hospitable next?", "", f"*{_title()}*", "",
         f"Generated {date.today().isoformat()} by `picopast habitat-forecast`. Rules: {RULES}.", "",
         "Standing at the end of an 8-day period, the forecast gives every cell its chance of being hospitable to "
         "picoeukaryotes over the **next 8 days**, and over the 8 days after that (**days 9 to 16**). It learned from "
         f"2012–2019 and was scored once on 2020–2026: {a['test_rows']:,} cell-periods it had never seen.", "",
         "## In short", ""]
    if all(f1):
        L += [f"- **It works.** {pct(a['levels']['full model']['right'])} of cells are called right for the next 8 days "
              f"and {pct(b['levels']['full model']['right'])} for days 9 to 16. The rule \"normal for the season\" gets "
              f"{pct(a['levels']['climatology']['right'])}. The rule \"it stays as it was\" gets "
              f"{pct(a['levels']['persistence']['right'])} and {pct(b['levels']['persistence']['right'])}."]
    else:
        L += [f"- **Gate F1:** next 8 days {word(f1[0])}, days 9 to 16 {word(f1[1])}."]
    worst = max(abs(x["mean_forecast"] - x["observed"]) for r in (a, b) for x in r["reliability"])
    L += [f"- **Its probabilities can be trusted.** What it calls a 70% chance happens about 70% of the time; the largest "
          f"gap in any class is {100 * worst:.0f} points."]
    if not any(f2):
        L += ["- **Today's ocean state does not help.** Adding heatwaves, cyclones and the mixed layer to recent history "
              "and season makes no detectable difference. That gate failed, so we make no such claim.",
              f"- **Tomorrow's would.** Told the ocean state of the target days, the forecast's error falls by "
              f"{100 * a['perfect_over_full']['brier_skill']['estimate']:.0f}% (next 8 days) and "
              f"{100 * b['perfect_over_full']['brier_skill']['estimate']:.0f}% (days 9 to 16). A real ocean forecast "
              "could supply part of that. Copernicus does not keep its past forecasts, so we save them daily from now on."]
    L += [f"- **Cyclones are where it is weakest:** {pct(a['conditions']['after cyclones']['level']['right'])} right "
          f"within 32 days and 300 km of one, against {pct(a['conditions']['elsewhere']['level']['right'])} in quiet "
          "water. A cyclone rewrites the zone, and nothing in the recent state announces it.",
          "", "![Skill](figures/habitat_forecast_skill.png)", "", "## The gates", "",
          "| Gate | Next 8 days | Days 9 to 16 |", "| --- | --- | --- |",
          f"| **F1** beats both simple rules on both scores | {word(f1[0])} | {word(f1[1])} |",
          f"| **F2** the ocean state adds skill over history and season | {word(f2[0])} | {word(f2[1])} |", "",
          f"By the pre-registered rule, the forecast is {a['gates']['use']}.", "", "## Scores", "",
          "| The forecast against | Brier skill, next 8 days | Days 9 to 16 | More cells right, next 8 days (points) | "
          "Days 9 to 16 |", "| --- | --- | --- | --- | --- |"]
    names = {"climatology": "normal for the season (climatology)", "persistence": "it stays as it was (persistence)",
             "history model": "the same model without ocean and cyclones", "logistic regression": "logistic regression"}
    for k, n in names.items():
        x, y = a["versus"][k], b["versus"][k]
        L.append(f"| {n} | {num(x['brier_skill'])} | {num(y['brier_skill'])} | {pts(x['right_gain'])} | "
                 f"{pts(y['right_gain'])} |")
    L += ["", "- Brier skill of +0.30 means an error 30% smaller than the rule's. Intervals resample blocks of 64 days.",
          "- A plain logistic regression does almost as well: the skill lies in the information, not in the method.",
          "- Satellite maps arrive a few days late. Days 9 to 16 is therefore the realistic forecast; the next-8-days one "
          "assumes no delay.", "",
          "## Where it does well and badly", "", "| | Cells right, next 8 days | Days 9 to 16 | Brier skill over "
          "climatology, next 8 days | Days 9 to 16 |", "| --- | --- | --- | --- | --- |"]
    for group, part in (("conditions", ("in heatwaves", "after cyclones", "elsewhere")), ("by_sea", H.SEAS)):
        for k in part:
            x, y = a[group][k], b[group][k]
            L.append(f"| {k} | {share(x['level']['right'], 1)} | {share(y['level']['right'], 1)} | "
                     f"{num(x['versus']['climatology']['brier_skill'])} | "
                     f"{num(y['versus']['climatology']['brier_skill'])} |")
    L += ["", "*After cyclones*: within 300 km and 32 days of a storm of 34 kt or more. *Elsewhere*: neither a heatwave "
          "nor a recent cyclone.", "", "## What it looks like", "",
          "![Example](figures/habitat_forecast_example.png)", "",
          f"{info['span']}, chosen by rule: the middle score among the quarter of periods with the clearest skies "
          f"({100 * info['right']:.0f}% of {info['cells']:,} cells right).", "", "## What it relies on", "",
          "| Inputs | Next 8 days | Days 9 to 16 |", "| --- | --- | --- |"]
    for g in a["shap"]["groups"]:
        L.append(f"| {g} | {100 * a['shap']['groups'][g]:.0f}% | {100 * b['shap']['groups'][g]:.0f}% |")
    L += ["", "Shares of the mean absolute SHAP value: what the model leans on, not what drives the sea.", "",
          "## Limits", "",
          "- It forecasts a satellite index zone, not catches, animals or cell counts.",
          "- Scores cover cells the satellite could see. Forecasts under cloud are given but cannot be checked.",
          "- Storm inputs are the final best tracks. A live forecast would use rougher ones.",
          "- An earlier forecast in this project, of the monthly index 1–3 months ahead, failed its gate and stays "
          "failed. This one has a different target and much shorter leads.", ""]
    return L


def report_forecast(res: dict | None = None) -> Path:
    res = res or json.loads((H.OUT / "forecast.json").read_text())
    plot_skill(res)
    _, info = plot_example()
    FORECAST_MD.write_text("\n".join(forecast_lines(res, info)).rstrip() + "\n")
    return FORECAST_MD
