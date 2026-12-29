"""The figures of the conference paper, drawn at the size they are printed: 88.9 mm for one column, 181 mm for both.

    python -m picopast.conference.figures FOLDER

Each figure is written twice, as PDF for LaTeX and as PNG (600 dpi) for Word. Every number comes from the saved results; the two
events on the maps were picked by the rule in ``docs/accuracy_preregistration.md``, Part F.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from picopast import coast, storms
from picopast import habitat as H
from picopast import zone_maps as Z
from picopast.config import load_config
from picopast.habitat_report import GIVE, GREY, TAKE, _bare, _plt, minus

ONE, BOTH = 88.9 / 25.4, 181 / 25.4             # inches
SMALL, TEXT = 7.0, 8.0                          # points, as printed
INK, SOFT = "black", "#6b6a63"
PALE = {"heat": "#fbe3d8", "storm": "#dce9f9", "plain": "#f0efeb"}
SHORT = {"January": "Jan", "February": "Feb", "April": "Apr", "August": "Aug", "September": "Sep", "October": "Oct", "November": "Nov", "December": "Dec"}


def plt_():
    plt = _plt()
    plt.rcParams.update({"font.size": TEXT, "axes.titlesize": TEXT, "axes.labelsize": TEXT, "xtick.labelsize": SMALL, "ytick.labelsize": SMALL,
                         "pdf.fonttype": 42, "axes.linewidth": 0.5})
    return plt


def save(fig, folder: Path, name: str) -> Path:
    import matplotlib.pyplot as plt

    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{name}.pdf", dpi=600, facecolor="white", metadata={"CreationDate": None})
    fig.savefig(folder / f"{name}.png", dpi=600, facecolor="white")
    plt.close(fig)
    return folder / f"{name}.pdf"


def results() -> tuple[dict, dict]:
    """The comparison of heatwaves and cyclones, and their reach since 1982."""
    return json.loads((H.OUT / "comparison.json").read_text()), json.loads((H.OUT / "reach_history.json").read_text())["sea"]


# ---------------------------------------------------------------- 1. from colour to forecast

def workflow(folder: Path) -> Path:
    """Boxes and arrows: how the parts of the study follow from one another, and what checks each of them."""
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    from picopast.review1.evidence import facts

    N = facts()
    plt = plt_()
    wide, high, line = BOTH, 1.50, 0.112
    fig = plt.figure(figsize=(wide, high))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, wide)
    ax.set_ylim(0, high)
    ax.set_axis_off()

    def box(x, y, w, h, head, body, check=(), tint="plain"):
        ax.add_patch(FancyBboxPatch((x + 0.03, y + 0.03), w - 0.06, h - 0.06, boxstyle="round,pad=0.03,rounding_size=0.05", fc=PALE[tint], ec=SOFT, lw=0.5))
        ax.text(x + w / 2, y + h - 0.125, head, ha="center", va="center_baseline", fontsize=TEXT, fontweight="bold")
        for k, t in enumerate(body):                                              # line by line: matplotlib's own spacing is uneven
            ax.text(x + w / 2, y + h - 0.262 - k * line, t, ha="center", va="center_baseline", fontsize=SMALL)
        for k, t in enumerate(reversed(check)):
            ax.text(x + w / 2, y + 0.095 + k * line, t, ha="center", va="center_baseline", fontsize=SMALL, style="italic")

    def arrow(a, b):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=7, lw=0.9, color=INK, shrinkA=0, shrinkB=0))

    y, h, w = 0.46, 1.02, 1.24
    at = [0.01, 1.45, 2.89, 4.33]
    box(at[0], y, w, h, "PACE, since 2024", ("MOANA estimates three", "groups of very small", "phytoplankton"), ("check: ship counts of", "1993–2005; one passes"))
    box(at[1], y, w, h, "Boosted trees", ("learn that estimate from", "VIIRS, an older sensor", "with five colours"), ("check: places and months", "they never saw"))
    box(at[2], y, w, h, "Index, 2012–2026", (f"{N['periods']} maps of the", "picoeukaryotes, one", "every 8 days"), ("check: newer ship counts,", "two other seas"))
    box(at[3], y, w, h, "Hospitable water", ("0.25° cells where the", "index is above the 2012–", "2019 median of its sea"), ("check: placebo dates,", f"{len(N['counted']) - 1} other choices"))
    for a, b in zip(at, at[1:]):
        arrow((a + w + 0.01, y + h / 2), (b - 0.01, y + h / 2))
    x, w3, h3 = 5.78, wide - 5.79, 0.47
    out = at[3] + w + 0.01
    for y3, head, body, tint in ((1.01, "Two extremes, one scale", ("heatwaves take,", "cyclones give back"), "heat"), (0.51, "Forecast", ("up to 16 days ahead,", "live since Dec 2026"), "storm"),
                                 (0.01, "Energy stress", ("food supply against", "demand"), "plain")):
        box(x, y3, w3, h3, head, body, tint=tint)
    arrow((out, y + h / 2), (x - 0.01, 1.01 + h3 / 2))
    arrow((out, y + h / 2), (x - 0.01, 0.51 + h3 / 2))
    ax.plot([at[1] + w / 2] * 2, [y, 0.245], color=INK, lw=0.9)
    arrow((at[1] + w / 2 - 0.006, 0.245), (x - 0.01, 0.245))
    ax.text((at[1] + w / 2 + x) / 2, 0.115, "chlorophyll-a and organic carbon from VIIRS, with sea temperature", ha="center", va="center_baseline", fontsize=SMALL)
    return save(fig, folder, "workflow")


# ---------------------------------------------------------------- 2. two events on the map

def brief(span: str) -> str:
    for a, b in SHORT.items():
        span = span.replace(a, b)
    return span.replace(" – ", "–")


def _panel(fig, place, box, z, field, title: str, step: float, left: bool):
    cmap, norm = Z.margin_colours()
    ax = fig.add_axes(place)
    dy, dx = abs(z.lat[1] - z.lat[0]) / 2, abs(z.lon[1] - z.lon[0]) / 2
    ax.imshow(np.ma.masked_invalid(field), cmap=cmap, norm=norm, interpolation="nearest", origin="upper", zorder=1, aspect="auto", rasterized=True,
              extent=(z.lon[0] - dx, z.lon[-1] + dx, z.lat[-1] - dy, z.lat[0] + dy), interpolation_stage="data")
    coast.draw(ax, width=0.35)
    ax.set_xlim(*box[:2])
    ax.set_ylim(*box[2:])
    x, y = (np.arange(np.ceil(a / step) * step, b + 0.01, step) for a, b in (box[:2], box[2:]))
    x = x[(x - box[0] > step / 6) & (box[1] - x > step / 4)]
    ax.set_xticks(x, [f"{v:g}°E" for v in x])
    ax.set_yticks(y, [f"{v:g}°N" for v in y] if left else [])
    ax.tick_params(length=1.5, width=0.4, pad=1.5, color=SOFT)
    for s in ax.spines.values():
        s.set_linewidth(0.5)
        s.set_color(SOFT)
        s.set_zorder(9)
    ax.set_title(title, loc="left", fontsize=TEXT, pad=2.5)
    return ax


def events(folder: Path) -> Path:
    """The same weeks without and with a heatwave (Arabian Sea), and the water before and after Amphan (Bay of Bengal), at 4.6 km."""
    import matplotlib as mpl

    plt, z, r = plt_(), Z.Zones(load_config()), json.loads(Z.FACTS.read_text())
    heat = next(h for h in r["heatwaves"] if h["sea"] == H.SEAS[0])
    storm = next(c for c in r["cyclones"] if c["sea"] == H.SEAS[1])
    pts = z.points[z.points["sid"] == storm["sid"]]
    fixes = storms.all_fixes(z.cfg)
    track = fixes[fixes["sid"] == storm["sid"]].sort_values("time")
    a_box, b_box = (50.0, storms.SPLIT_LON, 5.0, 25.0), (79.0, 97.0, 7.0, 23.5)
    edge, gap, middle = 0.27, 0.05, 0.36                                          # inches: labels, inside a pair, between the pairs
    ratio = [(b[1] - b[0]) / (b[3] - b[2]) for b in (a_box, b_box)]
    high = (BOTH - 2 * edge - 2 * gap - middle + edge - 0.03) / (2 * sum(ratio))
    under, over = 0.51, 0.17
    H_ = under + high + over
    fig = plt.figure(figsize=(BOTH, H_))
    x, axes = edge, []
    for box, k, first, names in ((a_box, ratio[0], heat["calm"], ("(a) No heatwave", "(b) Heatwave")), (b_box, ratio[1], storm["before"], ("(c) Before Amphan", "(d) After Amphan"))):
        second = heat["hot"] if box is a_box else storm["after"]
        for i, (start, name) in enumerate(zip((first, second), names)):
            axes.append(_panel(fig, (x / BOTH, under / H_, k * high / BOTH, high / H_), box, z, z.margin(start), f"{name}, {brief(z.span(start)) if box is a_box else f'{z.ends[z.starts.get_loc(start)]:%B %Y}'}",
                               10 if box is a_box else 5, i == 0))
            x += k * high + (gap if i == 0 else middle)
    near = Z._corridor(z, pts)
    peak = pts.loc[pts["wind"].idxmax()]
    for ax in axes[2:]:
        ax.contour(z.lon, z.lat, near, levels=[0.5], colors=INK, linewidths=0.4, zorder=6)
        ax.plot(track["lon"], track["lat"], color="white", lw=1.9, zorder=7)
        ax.plot(track["lon"], track["lat"], color=INK, lw=1.0, zorder=8)
        ax.plot(peak["lon"], peak["lat"], "o", ms=3.4, mfc="white", mec=INK, mew=0.8, zorder=9)
    cmap, norm = Z.margin_colours()
    cax = fig.add_axes((edge / BOTH + 0.115, 0.17 / H_, 0.30, 0.085 / H_))
    bar = fig.colorbar(mpl.cm.ScalarMappable(norm, cmap), cax=cax, orientation="horizontal")
    bar.set_ticks([-2, -1, 0, 1, 2], labels=["−2", "−1", "threshold", "+1", "+2 SD"])
    bar.outline.set_linewidth(0)
    cax.tick_params(length=1.5, width=0.4, pad=1.5)
    cax.text(-0.03, 0.5, "not hospitable", transform=cax.transAxes, ha="right", va="center")
    cax.text(1.03, 0.5, "hospitable", transform=cax.transAxes, ha="left", va="center")
    key = fig.add_axes((0.565, 0, 0.435, 0.40 / H_))
    key.set_xlim(0, 0.435 * BOTH)
    key.set_ylim(0, 0.40)
    key.set_axis_off()
    y = 0.212
    key.add_patch(mpl.patches.Rectangle((0.02, y - 0.045), 0.18, 0.09, fc="white", ec=SOFT, lw=0.5))
    key.text(0.25, y, "no view", va="center")
    key.plot([0.78, 0.98], [y, y], color=INK, lw=1.0)
    key.plot(0.88, y, "o", ms=3.4, mfc="white", mec=INK, mew=0.8)
    key.text(1.03, y, "track, peak wind", va="center")
    key.plot([2.05, 2.25], [y, y], color=INK, lw=0.4)
    key.text(2.30, y, "150 km from it", va="center")
    return save(fig, folder, "events")


# ---------------------------------------------------------------- 3. take, give, balance

def balance(folder: Path) -> Path:
    """What each event does where it happens, how much water it reaches, and what that adds up to on an average day."""
    from matplotlib.patheffects import withStroke

    plt, (res, _) = plt_(), results()
    q = res["main"]["Q4"]
    halo = [withStroke(linewidth=1.8, foreground="white")]
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(ONE, 2.56), gridspec_kw={"height_ratios": [5, 2, 2]})
    fig.subplots_adjust(left=0.345, right=0.985, top=0.928, bottom=0.072, hspace=0.86)
    rows = [("Heatwave", res["main"]["Q1"], TAKE), ("Cyclone, normal water", res["main"]["Q2"], GIVE), ("Cyclone, heatwave water", res["main"]["Q3"], GIVE),
            ("Placebo, normal water", res["placebo"]["Q2"], GREY), ("Placebo, heatwave water", res["placebo"]["Q3"], GREY)]
    for y, (_, s, col) in enumerate(rows):
        v, lo, hi = (100 * s[k] for k in ("estimate", "lo", "hi"))
        a.plot([lo, hi], [y, y], color=col, lw=1.6, solid_capstyle="round")
        a.plot(v, y, "o", ms=4.6, color=col, mec="white", mew=0.7)
        a.annotate(minus(f"{v:+.0f}") if abs(v) >= 0.5 else "0", (v, y), xytext=(0, 3.4), textcoords="offset points", ha="center", fontsize=TEXT, fontweight="bold",
                   path_effects=halo)
    a.set_yticks(range(5), [r[0] for r in rows], fontsize=TEXT)
    a.set_ylim(4.5, -0.75)
    a.set_title("(a) Change in hospitable water, percentage points", x=-0.52, ha="left")
    for ax, pair, k, fmt, title in ((b, (q["reach"]["heatwave"], q["reach"]["cyclone"]), 100, "{:.0f}%", "(b) Share of the study waters reached on an average day, %"),
                                    (c, (q["loss"], q["gain"]), 1 / 365.25 / 1000, "{:+,.0f}", "(c) Balance on an average day, thousand km²")):
        for y, (s, col) in enumerate(zip(pair, (TAKE, GIVE))):
            v, lo, hi = k * s["estimate"], k * s["lo"], k * s["hi"]
            ax.barh(y, v, height=0.52, color=col, lw=0)
            ax.plot([lo, hi], [y, y], color=INK, lw=0.8, solid_capstyle="butt")
            far = lo if v < 0 else hi
            ax.annotate(minus(fmt.format(v)), (far, y), xytext=(-3 if v < 0 else 3, 0), textcoords="offset points", ha="right" if v < 0 else "left", va="center",
                        fontsize=TEXT, fontweight="bold")
        ax.set_yticks([0, 1], ["Heatwaves", "Cyclones"], fontsize=TEXT)
        ax.set_ylim(1.6, -0.6)
        ax.set_title(title, x=-0.52, ha="left")
    b.set_xlim(0, 28)
    c.set_xlim(-310, 80)
    for ax in (a, b, c):
        ax.axvline(0, color=SOFT, lw=0.6)
        _bare(ax, "x")
        ax.grid(axis="x", lw=0.4)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(pad=1.5)
        ax.set_xticks(ax.get_xticks(), [minus(f"{v:g}") for v in ax.get_xticks()])
    a.set_xlim(-22, 31)
    b.set_xlim(0, 28)
    c.set_xlim(-310, 80)
    return save(fig, folder, "balance")


# ---------------------------------------------------------------- 4. reach since 1982

def reach(folder: Path) -> Path:
    """The share of the sea that heatwaves and cyclones reach, year by year: against the fixed normal, and with the warming trend taken out."""
    from matplotlib.lines import Line2D
    from matplotlib.patheffects import withStroke

    from picopast.moving_normal_report import load

    plt, (_, hist), sea = plt_(), results(), load()["reach"]["sea"]
    halo = [withStroke(linewidth=1.8, foreground="white")]
    fig, axes = plt.subplots(1, 2, figsize=(ONE, 1.45), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.775, bottom=0.125, wspace=0.07)
    cyclones = [(r["year"], 100 * r["cyclone"]) for r in hist["yearly"]]
    for ax, kind, title in zip(axes, ("fixed", "flat"), ("(a) with the warming", "(b) without the warming trend")):
        for col, line in ((TAKE, [(r["year"], 100 * r["heatwave"]) for r in sea[kind]["yearly"]]), (GIVE, cyclones)):
            ax.plot(*zip(*line), color=col, lw=0.7, alpha=0.6)
        for h, c in zip(sea[kind]["blocks"], hist["blocks"]):
            x = (h["from"] - 0.4, h["to"] + 0.4)
            for v, col, up in ((100 * h["heatwave"]["estimate"], TAKE, True), (100 * c["cyclone"]["estimate"], GIVE, False)):
                ax.plot(x, (v, v), color=col, lw=1.9, solid_capstyle="butt")
                ax.annotate(f"{v:.0f}%", (sum(x) / 2, v), xytext=(0, 2.5 if up else -2.5), textcoords="offset points", ha="center", va="bottom" if up else "top",
                            fontsize=TEXT, fontweight="bold", path_effects=halo)
        peak = max(sea[kind]["yearly"], key=lambda r: r["heatwave"])
        if kind == "fixed":
            ax.annotate(f"{peak['year']}: {100 * peak['heatwave']:.0f}%", (peak["year"], 100 * peak["heatwave"]), xytext=(-3, 0), textcoords="offset points", ha="right", va="center", fontsize=SMALL)
        ax.set_xlim(1981, 2027.4)
        ax.set_ylim(-9, 51)
        ax.set_yticks(range(0, 51, 10))
        ax.set_xticks([1982, 1997, 2012, 2026])
        ax.set_title(title, loc="left", pad=3)
        _bare(ax, "y")
        ax.grid(axis="y", lw=0.4)
        ax.tick_params(pad=1.5)
        ax.get_xticklabels()[0].set_horizontalalignment("left")                          # so that the two panels' years do not touch
        ax.get_xticklabels()[-1].set_horizontalalignment("right")
    axes[1].tick_params(labelleft=False, left=False)
    axes[1].spines["left"].set_visible(False)
    fig.text(0.004, 0.985, "Share of the sea reached on an average day, %", ha="left", va="top", fontsize=TEXT)
    fig.legend([Line2D([], [], color=c, lw=1.9) for c in (TAKE, GIVE)], ["heatwaves", "cyclones"], loc="upper right", bbox_to_anchor=(1.005, 1.027), ncol=2, frameon=False, fontsize=TEXT,
               handlelength=0.9, handletextpad=0.35, columnspacing=0.8, borderaxespad=0.2)
    return save(fig, folder, "reach")


# ---------------------------------------------------------------- 5. a forecast and what came

def forecast(folder: Path) -> Path:
    """The forecast of the test period whose score is closest to the average, what the satellite then saw, and where the forecast was wrong."""
    import matplotlib as mpl
    from matplotlib.colors import ListedColormap, Normalize

    plt = plt_()
    i, _, ds = Z.pick_forecast(1)
    lat, lon = ds["lat"].values[::-1], ds["lon"].values
    prob, seen = ds["probability"].values[i][::-1], ds["observed"].values[i][::-1]
    ok = np.where(np.isfinite(prob) & np.isfinite(seen), (prob >= 0.5) == (seen > 0.5), np.nan)
    cmap, norm = Z.share_colours()
    edge, gap, under, over = 0.27, 0.06, 0.50, 0.17
    w = (BOTH - edge - 2 * gap - 0.08) / 3
    h = w * 20 / 50
    H_ = under + h + over
    fig = plt.figure(figsize=(BOTH, H_))
    panels = ((prob, cmap, norm, "(a) Forecast: chance of hospitable water"), (seen, ListedColormap([TAKE, GIVE]), Normalize(0, 1), "(b) What the satellite then saw"),
              (ok, ListedColormap([Z.WRONG, Z.RIGHT]), Normalize(0, 1), "(c) Where the forecast was wrong"))
    for k, (field, colours, scale, title) in enumerate(panels):
        ax = fig.add_axes(((edge + k * (w + gap)) / BOTH, under / H_, w / BOTH, h / H_))
        ax.imshow(np.ma.masked_invalid(field), cmap=colours, norm=scale, interpolation="nearest", origin="upper", zorder=1, aspect="auto", rasterized=True,
                  extent=(lon[0] - 0.125, lon[-1] + 0.125, lat[-1] - 0.125, lat[0] + 0.125), interpolation_stage="data")
        coast.draw(ax, width=0.35)
        ax.plot([storms.SPLIT_LON] * 2, [5, 25], color=SOFT, lw=0.4, zorder=3)
        ax.set_xlim(50, 100)
        ax.set_ylim(5, 25)
        ax.set_xticks([60, 70, 80, 90], [f"{v}°E" for v in (60, 70, 80, 90)])
        ax.set_yticks([10, 20], ["10°N", "20°N"] if k == 0 else [])
        ax.tick_params(length=1.5, width=0.4, pad=1.5, color=SOFT)
        for s in ax.spines.values():
            s.set_linewidth(0.5)
            s.set_color(SOFT)
            s.set_zorder(9)
        ax.set_title(title, loc="left", pad=2.5)
    cax = fig.add_axes(((edge + 0.35) / BOTH, 0.17 / H_, (w - 0.70) / BOTH, 0.085 / H_))
    bar = fig.colorbar(mpl.cm.ScalarMappable(norm, cmap), cax=cax, orientation="horizontal")
    bar.set_ticks([0, 0.25, 0.5, 0.75, 1], labels=["0%", "25%", "50%", "75%", "100%"])
    bar.outline.set_linewidth(0)
    cax.tick_params(length=1.5, width=0.4, pad=1.5)
    key = fig.add_axes((0, 0, 1, 0.36 / H_))
    key.set_xlim(0, BOTH)
    key.set_ylim(0, 0.36)
    key.set_axis_off()
    second, third = edge + w + gap, edge + 2 * (w + gap)
    for x, colour, text in ((second, GIVE, "hospitable"), (second + 0.80, TAKE, "not"), (second + 1.25, "white", "no view, or not studied"), (third + 0.50, Z.RIGHT, "right"), (third + 1.05, Z.WRONG, "wrong")):
        key.add_patch(mpl.patches.Rectangle((x, 0.17), 0.13, 0.085, fc=colour, ec=SOFT, lw=0.4))
        key.text(x + 0.17, 0.2125, text, va="center", fontsize=SMALL)
    return save(fig, folder, "forecast")


ALL = {"workflow": workflow, "events": events, "balance": balance, "reach": reach, "forecast": forecast}


def main(argv: list[str]) -> int:
    folder = Path(argv[0])
    for name in argv[1:] or ALL:
        print(ALL[name](folder))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
