"""The figures of the paper, drawn from the saved results only.

    python -m picopast.two_extremes.figures
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from picopast.config import Config, load_config
from picopast.habitat_report import GIVE, GRID, LAND, TAKE, _plt, minus
from picopast.two_extremes import balance as B
from picopast.two_extremes import run, stage, world

FIG = Path("docs/paper/figures")
#: from the Indian Ocean eastwards, north above south
ORDER = ("North Indian", "South Indian", "Western Pacific", "South Pacific", "Eastern Pacific", "North Atlantic")
RING_NAMES = ("0–100 km", "100–200 km", "200–300 km")
RING_COLOURS = ("#0f3f78", "#2a78d6", "#93bdee")
NOTE = "#6f6e67"
WEST = 20.0                                                  # the maps start at 20°E, so no ocean is cut


def percent(x):
    """A difference of log10 as a change in percent."""
    return 100 * (10.0 ** np.asarray(x, float) - 1)


def _save(fig, name: str) -> Path:
    import matplotlib.pyplot as plt

    FIG.mkdir(parents=True, exist_ok=True)
    for kind in ("png", "pdf"):
        fig.savefig(FIG / f"{name}.{kind}", dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.05,
                    metadata={"CreationDate": None} if kind == "pdf" else None)     # the same picture is the same file
    plt.close(fig)
    return FIG / f"{name}.png"


def _bare(ax, axis: str) -> None:
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=3)


def _dot(ax, s: dict, y: float, colour: str, filled: bool = True, size: float = 7.5, f=percent) -> None:
    lo, mid, hi = (float(f(s[k])) for k in ("lo", "estimate", "hi"))
    ax.plot([lo, hi], [y, y], color=colour, lw=2.2 if filled else 1.4, solid_capstyle="butt", zorder=3)
    ax.plot(mid, y, "o", ms=size, color=colour if filled else "white", mec="white" if filled else colour, mew=1.1 if filled else 1.6, zorder=4)


def _letter(ax, letter: str, title: str, dx: float = 0.0, dy: float = 1.02) -> None:
    ax.text(dx, dy, letter, transform=ax.transAxes, fontweight="bold", fontsize=13, va="bottom")
    ax.annotate(title, (dx, dy), xycoords="axes fraction", xytext=(16, 0), textcoords="offset points", fontsize=11.5, va="bottom")


# ---------------------------------------------------------------- 1: where the two extremes strike

def maps(cfg: Config) -> Path:
    """Share of all days in a heatwave, and share of days credited to cyclones (72 days for every passage within 300 km). The scales differ."""
    import matplotlib.colors as mc

    plt = _plt()
    days, n = stage.lengths().astype(float), world.LAT.size * world.LON.size
    hot, storm = np.full(n, np.nan), np.full(n, np.nan)
    for name in world.BASINS:
        d = stage.load(name)
        k = int(d["inner"])
        cell = d["cell"][:k]
        hot[cell] = days @ d["hot"][:, :k] / days.sum()
        passes = np.asarray(d["near"][:, :k]) < world.NEAR_KM
        after = np.array([days[t:t + B.LAGS].sum() + 8.0 * max(0, t + B.LAGS - days.size) for t in range(days.size)])
        storm[cell] = after @ passes / days.sum()
    land = stage.depth(cfg) >= 0
    roll = -int(WEST / 0.25)
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.7), layout="constrained")
    ramps = {"heat": ["#fdeee6", "#f7b898", TAKE, "#a63c10", "#5c1d03"], "storm": ["#e8f1fc", "#9cc3f0", GIVE, "#174f97", "#08264f"]}
    edge = np.arange(WEST, WEST + 361, 60)
    for ax, v, ramp, top, letter, title in ((axes[0], hot, "heat", 20, "a", "Marine heatwaves: share of all days"),
                                            (axes[1], storm, "storm", 80, "b", "Cyclones: share of days within 72 days of a passage")):
        ax.imshow(np.where(np.roll(land, roll, axis=1), 1.0, np.nan), origin="lower", extent=(WEST, WEST + 360, -40, 40), cmap=mc.ListedColormap([LAND]), aspect="equal",
                  interpolation="nearest")
        im = ax.imshow(100 * np.roll(v.reshape(world.SHAPE), roll, axis=1), origin="lower", extent=(WEST, WEST + 360, -40, 40), vmin=0, vmax=top, aspect="equal",
                       cmap=mc.LinearSegmentedColormap.from_list(ramp, ramps[ramp]), interpolation="nearest")
        ax.set(xticks=edge, yticks=(-30, 0, 30), xlim=(WEST, WEST + 360), ylim=(-37, 37))
        ax.set_xticklabels([_east(x) for x in edge])
        ax.set_yticklabels(["30°S", "0°", "30°N"])
        ax.tick_params(length=2.5, labelsize=9)
        _letter(ax, letter, title)
        cb = fig.colorbar(im, ax=ax, shrink=0.8, aspect=14, pad=0.015, extend="max")
        steps = [top // 4 * k for k in range(5)]
        cb.set_ticks(steps, labels=[*map(str, steps[:-1]), f"{top}%"])
        cb.ax.tick_params(length=2, labelsize=9)
        cb.outline.set_visible(False)
    for name, (x, y) in {"North Indian": (75, 0), "South Indian": (80, -20), "Western Pacific": (155, 0), "South Pacific": (205, -20), "Eastern Pacific": (235, 0),
                         "North Atlantic": (325, 0)}.items():                                      # the southern names stand in their waters: between the hemispheres there is room for one line
        axes[0].text(x, y, name, ha="center", va="center", fontsize=9, fontstyle="italic")
    return _save(fig, "fig1_where")


def place() -> Path:
    """Both extremes together: the change in mean chlorophyll in every part of the study waters."""
    import matplotlib.colors as mc

    plt = _plt()
    z, v = np.load(run.RESULTS / "places.npz"), np.full(world.LAT.size * world.LON.size, np.nan)
    for name in world.BASINS:
        k = stage.folder(name).name
        v[z[f"{k}_cell"]] = percent(z[f"{k}_gain"] - z[f"{k}_loss"])
    land, roll = stage.depth(load_config(None)) >= 0, -int(WEST / 0.25)
    top = max(1.0, float(np.ceil(np.nanpercentile(np.abs(v), 99))))
    fig, ax = plt.subplots(figsize=(7.2, 2.7), layout="constrained")
    ax.imshow(np.where(np.roll(land, roll, axis=1), 1.0, np.nan), origin="lower", extent=(WEST, WEST + 360, -40, 40), cmap=mc.ListedColormap([LAND]), aspect="equal", interpolation="nearest")
    ramp = mc.LinearSegmentedColormap.from_list("net", ["#a63c10", TAKE, "#f7b898", "#f1f0ec", "#9cc3f0", GIVE, "#174f97"])
    net = np.roll(v.reshape(world.SHAPE), roll, axis=1)
    im = ax.imshow(net, origin="lower", extent=(WEST, WEST + 360, -40, 40), vmin=-top, vmax=top, cmap=ramp, aspect="equal", interpolation="nearest")
    edge = np.arange(WEST, WEST + 361, 60)
    ax.set(xticks=edge, yticks=(-30, 0, 30), xlim=(WEST, WEST + 360), ylim=(-37, 37))
    ax.set_xticklabels([_east(x) for x in edge])
    ax.set_yticklabels(["30°S", "0°", "30°N"])
    ax.tick_params(length=2.5, labelsize=9)
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", shrink=0.6, aspect=32, pad=0.03, extend="both")
    cb.ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}%") if abs(x) > 1e-9 else "0")
    cb.set_label("change in mean chlorophyll, both extremes together", fontsize=10)
    cb.ax.tick_params(length=2, labelsize=9)
    cb.outline.set_visible(False)
    return _save(fig, "fig7_places")


def _east(x: float) -> str:
    x = (x + 180) % 360 - 180
    return "180°" if abs(x) == 180 else f"{abs(x):.0f}°{'E' if x > 0 else 'W' if x < 0 else ''}"


# ---------------------------------------------------------------- 2: how strong each is where it strikes

def effects(res: dict) -> Path:
    """(a) the heatwave step in every ocean; (b) the lift after a passage by ring and time, in the same unit."""
    plt = _plt()
    names = [n for n in ORDER if n in res]
    fig = plt.figure(figsize=(7.2, 7.9))
    top = fig.add_axes((0.2, 0.775, 0.74, 0.185))
    for i, n in enumerate(names):
        for off, y, filled in ((-0.17, "chl", True), (0.17, "bbp", False)):
            _dot(top, res[n][y]["beta"], i + off, TAKE, filled)
    top.axvline(0, color="black", lw=0.8)
    top.set_yticks(range(len(names)), names)
    top.set_ylim(len(names) - 0.45, -0.55)
    top.xaxis.set_major_locator(plt.MaxNLocator(7, steps=[1, 2, 5, 10], integer=True))
    top.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.0f}%") if x else "0")
    _bare(top, "x")
    top.spines["left"].set_visible(False)
    top.tick_params(axis="y", length=0)
    _letter(top, "a", "In a heatwave, against other water of the same basin and week", -0.255)
    for filled, text in ((True, "chlorophyll"), (False, "backscattering by particles")):
        top.plot([], [], "o", ms=7, color=TAKE if filled else "white", mec="white" if filled else TAKE, mew=1.1 if filled else 1.6, label=text)
    top.legend(frameon=False, loc="lower left", bbox_to_anchor=(-0.02, -0.4), ncol=2, handletextpad=0.2, columnspacing=1.2, fontsize=10)
    days = 8 * np.arange(B.LAGS) + 4
    early = 8 * np.arange(-run.EARLY, 0) + 4
    span = [percent([x[k] for r in (*res[n]["chl"]["theta"], res[n]["chl"]["weeks_before"]["storm"]) for x in r]) for n in names for k in ("lo", "hi")]
    low, high = min(map(np.min, span)), max(map(np.max, span))
    for i, n in enumerate(names):
        ax = fig.add_axes((0.09 + 0.305 * (i % 3), 0.36 - 0.295 * (i // 3), 0.27, 0.225))
        for r in (2, 1, 0):
            t = res[n]["chl"]["theta"][r]
            lo, mid, hi = (percent([x[k] for x in t]) for k in ("lo", "estimate", "hi"))
            ax.fill_between(days, lo, hi, color=RING_COLOURS[r], alpha=0.18, lw=0)
            ax.plot(days, mid, color=RING_COLOURS[r], lw=2, label=RING_NAMES[r])
        lo, mid, hi = (percent([x[k] for x in res[n]["chl"]["weeks_before"]["storm"]]) for k in ("lo", "estimate", "hi"))
        ax.fill_between(early, lo, hi, color=NOTE, alpha=0.2, lw=0)
        ax.plot(early, mid, color=NOTE, lw=2, label="weeks before")
        ax.axhline(0, color="black", lw=0.8)
        ax.axvline(0, color="black", lw=0.8, ls=(0, (2, 2)))
        ax.set(xlim=(-32, 72), ylim=(low - 0.04 * (high - low), high + 0.06 * (high - low)), xticks=(-24, 0, 24, 48, 72))
        ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:.0f}"))
        ax.yaxis.set_major_formatter(lambda x, _: minus(f"{x:+.0f}%") if x else "0")
        if i % 3:
            ax.set_yticklabels([])
        if i // 3 == (len(names) - 1) // 3:
            ax.set_xlabel("days from the passage", fontsize=10)
        ax.set_title(n, fontsize=11, loc="left", pad=4)
        _bare(ax, "y")
        if i == 0:
            _letter(ax, "b", "Around a cyclone:", -0.24, 1.2)
            h, t = ax.get_legend_handles_labels()
            fig.legend([h[3], *h[2::-1]], [t[3], *t[2::-1]], frameon=False, loc="lower right", bbox_to_anchor=(0.985, 0.6185), ncol=4, fontsize=10, handlelength=1.3, columnspacing=1.0, handletextpad=0.5)
    return _save(fig, "fig2_effects")


# ---------------------------------------------------------------- 3: the balance, and why it comes out as it does

def whole_year(s: dict, waters: float) -> dict:
    """Effect averaged over all study waters and all days of the year (log10)."""
    return {k: s[k] / (waters * 365.25) for k in ("estimate", "lo", "hi")}


def balance(res: dict) -> Path:
    """(a) what heatwaves take and cyclones give, averaged over all waters and days; (b) the share given back; (c) strength and reach."""
    plt = _plt()
    names = [n for n in ORDER if n in res]
    from matplotlib.patches import Patch

    fig = plt.figure(figsize=(7.2, 7.0))
    a, b, c = fig.add_axes((0.2, 0.625, 0.36, 0.32)), fig.add_axes((0.62, 0.625, 0.35, 0.32)), fig.add_axes((0.2, 0.07, 0.6, 0.38))
    for i, n in enumerate(names):
        r = res[n]["chl"]
        w = r["waters_km2"]
        loss, gain = whole_year(r["main"]["loss"], w), whole_year(r["main"]["gain"], w)
        for s, sign, colour, off in ((loss, -1, TAKE, -0.17), (gain, 1, GIVE, 0.17)):
            v = sorted(float(percent(sign * s[k])) for k in ("lo", "hi"))
            mid = float(percent(sign * s["estimate"]))
            a.barh(i + off, mid, height=0.3, color=colour, zorder=2)
            a.plot(v, [i + off] * 2, color="black", lw=1.1, zorder=3)
        for y, filled, off in (("chl", True, -0.17), ("bbp", False, 0.17)):
            m = res[n][y]["main"]
            if m["readable"]:
                _dot(b, m["share"], i + off, "black" if filled else NOTE, filled, f=lambda x: 100 * np.minimum(x, 9.99))
            else:
                b.text(4, i + off, "cannot be read", fontsize=9, va="center", color=NOTE)
    for ax in (a, b):
        ax.set_ylim(len(names) - 0.45, -0.55)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    a.axvline(0, color="black", lw=0.8)
    a.set_yticks(range(len(names)), names)
    a.xaxis.set_major_locator(plt.MaxNLocator(5, steps=[1, 2, 5, 10]))
    a.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}%") if abs(x) > 1e-9 else "0")
    a.set_xlabel("change in chlorophyll", fontsize=10)
    _letter(a, "a", "Averaged over all waters and days", -0.52)
    b.axvline(100, color="black", lw=1.0, ls=(0, (4, 3)))
    b.set_yticks(range(len(names)), [""] * len(names))
    b.set_xlim(0, max(130, 1.04 * b.get_xlim()[1]))
    b.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    b.set_xlabel("share of the loss that cyclones give back", fontsize=10)
    b.plot([], [], "o", ms=7, color="black", mec="white", label="chlorophyll")
    b.plot([], [], "o", ms=7, color="white", mec=NOTE, mew=1.6, label="backscattering")
    b.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.03, 0.98), ncol=2, handletextpad=0.2, columnspacing=0.8, fontsize=9.5)
    _letter(b, "b", "", -0.04)
    a.legend(handles=[Patch(color=TAKE, label="heatwaves take"), Patch(color=GIVE, label="cyclones give")], frameon=False, loc="lower left",
             bbox_to_anchor=(-0.04, -0.37), ncol=2, handlelength=1.0, handletextpad=0.4, columnspacing=1.0, fontsize=9.5)
    # c: the share is strength x reach
    x, y = np.array([_ratio(res[n], "reach") for n in names]), np.array([_ratio(res[n], "strength") for n in names])
    lim = (0.5 * x.min(), 1.9 * x.max()), (0.65 * y.min(), max(1.6, 1.4 * y.max()))
    grid = np.array(lim[0])
    for k in (0.05, 0.1, 0.2, 0.5, 1.0, 2.0):
        c.plot(grid, k / grid, color="black" if k == 1 else "#b9b8b1", lw=1.1 if k == 1 else 0.8, ls=(0, (4, 3)) if k == 1 else "-", zorder=1)
        u = max(1.09 * lim[0][0], k / (0.88 * lim[1][1]))                                        # where the line comes in, on the left or at the top
        if k / u > 1.15 * lim[1][0]:
            c.text(u, k / u, f"{100 * k:.0f}%", fontsize=9, ha="center", va="center", color=NOTE, bbox={"fc": "white", "ec": "none", "pad": 0.8})
    c.plot(x, y, "o", ms=8, color="black", mec="white", mew=1.1, zorder=4)
    c.set(xscale="log", yscale="log", xlim=lim[0], ylim=lim[1])
    ticks = [t for t in (0.1, 0.2, 0.5, 1, 2, 5)]
    for axis in (c.xaxis, c.yaxis):
        axis.set_major_locator(plt.FixedLocator(ticks))
        axis.set_minor_locator(plt.NullLocator())
        axis.set_major_formatter(lambda v, _: f"{v:g}×")
    c.set_xlabel("reach: cyclone days ÷ heatwave days", fontsize=10)
    c.set_ylabel("strength: cyclone ÷ heatwave", fontsize=10)
    _bare(c, "both")
    _names(c, names, x, y)
    _letter(c, "c", "Why: strength times reach gives the share (lines)", -0.31)
    return _save(fig, "fig3_balance")


def _names(ax, names: list[str], x: np.ndarray, y: np.ndarray) -> None:
    """A name beside every point. All places are chosen together, so that names keep clear of the points, of each other and of the edge."""
    ax.figure.canvas.draw()
    at, edge = ax.transData.transform(np.column_stack([x, y])), ax.get_window_extent()
    r = 9 * ax.figure.dpi / 100
    dots = [(u - r, v - r, u + r, v + r) for u, v in at]
    places = ((8, 0, "left"), (-8, 0, "right"), (8, 9, "left"), (-8, 9, "right"), (8, -9, "left"), (-8, -9, "right"), (0, 13, "center"), (0, -13, "center"))

    def note(k: int, q: tuple, **more):
        return ax.annotate(names[k], (x[k], y[k]), xytext=q[:2], textcoords="offset points", ha=q[2], va="center", fontsize=10, zorder=3, **more)

    def over(p, q) -> bool:
        return p[0] < q[2] and p[2] > q[0] and p[1] < q[3] and p[3] > q[1]

    boxes = []
    for k in range(len(names)):
        row = []
        for q in places:
            t = note(k, q)
            row.append(t.get_window_extent().extents)
            t.remove()
        boxes.append(row)
    cost = [[10 * sum(over(e, d) for j, d in enumerate(dots) if j != k) + 10 * (e[2] > edge.x1 or e[1] < edge.y0) + 0.1 * i for i, e in enumerate(row)] for k, row in enumerate(boxes)]
    best = [np.inf, ()]

    def place(chosen: tuple, so_far: float):
        k = len(chosen)
        if so_far >= best[0]:
            return
        if k == len(names):
            best[:] = [so_far, chosen]
            return
        for i in np.argsort(cost[k]):
            place((*chosen, int(i)), so_far + cost[k][i] + 10 * sum(over(boxes[k][i], boxes[j][c]) for j, c in enumerate(chosen)))
    place((), 0.0)
    for k, i in enumerate(best[1]):
        note(k, places[i], bbox={"fc": "white", "ec": "none", "pad": 0.8})                          # over the lines, under the points


def _ratio(r: dict, what: str) -> float:
    m = r["chl"]["main"][what]
    return abs(m["cyclone"]["estimate"] / m["heatwave"]["estimate"])


# ---------------------------------------------------------------- 4: the same in the water

WATER_ROWS = (("sat", "Satellite, where the floats were"), ("20", "Floats, 0–20 m"), ("200", "Floats, 0–200 m"))


#: measure, title, unit, how it moves when the sea opens (1: up), and how a number of the result becomes one of the axis
IN_WATER = (("beta", "In a heatwave", TAKE), ("cyclone_first_24_days", "Cyclone, first 24 days", GIVE), ("cyclone", "Cyclone, 72 days", GIVE))
LID_PANELS = (("mld", "Mixed layer", "%", 1, percent), ("step", "Density step", "kg m$^{-3}$", -1, None), ("no3", "Nitrate, 0–100 m", "µmol kg$^{-1}$", 1, None),
              ("cline", "Depth of nitrate", "m", -1, None))


def water(got: dict, depths: dict | None = None, part: str = "six oceans") -> Path:
    """(a-c) Heatwaves and cyclones, seen from above and measured by floats near the surface and over the sunlit column; (d-f) the same by depth: change in percent
    of the mean chlorophyll of the usual column, so that the area of a bar is what its layer adds to the change of the column."""
    from picopast.two_extremes.depths import EDGES, LAYERS

    plt = _plt()
    fig = plt.figure(figsize=(7.2, 6.0 if depths else 3.0))
    low, tall = (0.63, 0.32) if depths else (0.31, 0.58)                                                 # of the upper row
    left, width, r = (0.295, 0.54, 0.785), 0.205, got[part]
    upper = [fig.add_axes((x, low, width, tall)) for x in left]
    for ax, (key, title, colour), letter in zip(upper, IN_WATER, "abc"):
        for i, (layer, _) in enumerate(WATER_ROWS):
            for y, off, filled in (("chl", -0.16, True), ("bbp", 0.16, False)):
                _dot(ax, r[f"sat_{y}" if layer == "sat" else f"{y}{layer}"][key], i + off, colour, filled)
        ax.axvline(0, color="black", lw=0.8)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4, steps=[1, 2, 5, 10], integer=True))
        ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.0f}") if x else "0")
        _letter(ax, letter, title)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_yticks(range(3), [t for _, t in WATER_ROWS] if ax is upper[0] else [""] * 3)
        ax.set_ylim(2.5, -0.5)
    for filled, text in ((True, "chlorophyll"), (False, "backscattering by particles")):
        upper[0].plot([], [], "o", ms=7, color=NOTE if filled else "white", mec="white" if filled else NOTE, mew=1.1 if filled else 1.6, label=text)
    middle, under = left[0] + (left[2] + width - left[0]) / 2, 0.055 if depths else 0.12
    fig.text(middle, low - under, "Change, in %", fontsize=11, ha="center", va="top")
    fig.legend(*upper[0].get_legend_handles_labels(), frameon=False, loc="upper left", bbox_to_anchor=(0.0, low - 0.2 * under), handletextpad=0.2, labelspacing=0.3, borderaxespad=0, fontsize=10)
    if depths:
        top, thick = np.array(EDGES[:-1], float), np.diff(EDGES).astype(float)
        lower: list = []
        for x, (key, title, colour), letter in zip(left, IN_WATER, "def"):
            ax = fig.add_axes((x, 0.1, width, 0.37), **({"sharex": lower[0], "sharey": lower[0]} if lower else {}))
            mid, lo, hi = (np.array([100 * depths[part][k][key][w] for k in LAYERS]) * EDGES[-1] / thick for w in ("estimate", "lo", "hi"))
            ax.barh(top + thick / 2, mid, height=thick - 2, color=colour, alpha=0.75, lw=0, zorder=2)
            ax.hlines(top + thick / 2, lo, hi, color="black", lw=1.1, zorder=3)
            ax.axvline(0, color="black", lw=0.8, zorder=4)
            _letter(ax, letter, title)
            _bare(ax, "x")
            ax.tick_params(axis="y", labelleft=not lower)
            lower.append(ax)
        lower[0].xaxis.set_major_locator(plt.MaxNLocator(4, steps=[1, 2, 5, 10]))
        lower[0].xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}") if x else "0")
        lower[0].set_yticks(EDGES, [str(e) for e in EDGES])
        lower[0].set_ylim(EDGES[-1], 0)
        lower[0].set_ylabel("Depth (m)")
        fig.text(middle, 0.005, "Change by layer, in % of the mean chlorophyll of the usual column", fontsize=11, ha="center", va="bottom")
    return _save(fig, "fig4_water")


def lid(got: dict, part: str = "six oceans") -> Path:
    """What both extremes do to the lid, in natural numbers on axes that always open the sea to the right."""
    plt = _plt()
    fig = plt.figure(figsize=(7.2, 1.9))
    for i, (m, title, unit, opens, f) in enumerate(LID_PANELS):
        ax = fig.add_axes((0.25 + i * 0.2, 0.36, 0.125, 0.52))
        for j, (key, _, colour) in enumerate(IN_WATER):
            q = got[part][m][key]                                                                         # saved so that a sea that opens goes up
            _dot(ax, q if opens > 0 else {"estimate": -q["estimate"], "lo": -q["hi"], "hi": -q["lo"]}, j, colour, f=f or float)
        ax.axvline(0, color="black", lw=0.8)
        ax.set_xlim(np.abs(ax.get_xlim()).max() * np.array([-1.08, 1.08]) * opens)
        ax.xaxis.set_major_locator(plt.MaxNLocator(3, steps=[1, 2, 5, 10], symmetric=True))
        ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}") if x else "0")
        ax.set_xlabel(unit, fontsize=10, labelpad=1)
        _letter(ax, "abcd"[i], "")
        ax.annotate(title, (0, 1.02), xycoords="axes fraction", xytext=(12, 1), textcoords="offset points", fontsize=10, va="bottom")
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="x", labelsize=9.5)
        ax.tick_params(axis="y", length=0)
        ax.set_yticks(range(3), [t for _, t, _ in IN_WATER] if i == 0 else [""] * 3)
        ax.set_ylim(2.5, -0.5)
    fig.text(0.25, 0.01, "← lid", fontsize=10, color=NOTE, va="bottom")
    fig.text(0.975, 0.01, "open sea →", fontsize=10, color=NOTE, va="bottom", ha="right")
    return _save(fig, "fig8_lid")


# ---------------------------------------------------------------- 5: since 1982

def since(h: dict) -> Path:
    """Reach of both in every year, one panel for each ocean."""
    plt = _plt()
    names, x = [n for n in ORDER if n in h], np.array(h["years"])
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.09, right=0.985, top=0.93, bottom=0.17, hspace=0.3, wspace=0.12)
    for ax, n in zip(axes.flat, names):
        for key, colour, text in (("cold", "#a3a29b", "in a cold spell"), ("heatwave", TAKE, "in a heatwave"), ("cyclone", GIVE, "within 72 days of a cyclone within 300 km")):
            ax.plot(x, 100 * np.array(h[n][key]), color=colour, lw=1.2 if key == "cold" else 1.8, label=text)
        ax.set_title(n, fontsize=11, loc="left", pad=4)
        ax.set_xticks((1985, 2005, 2025))
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        _bare(ax, "y")
    axes.flat[0].set_ylim(0, 105 * max(max(h[n][k]) for n in names for k in ("heatwave", "cyclone")))
    a, t = axes.flat[0].get_legend_handles_labels()
    fig.legend([a[k] for k in (1, 2, 0)], [t[k] for k in (1, 2, 0)], frameon=False, loc="lower center", bbox_to_anchor=(0.53, -0.01), ncol=3, handlelength=1.4,
               columnspacing=1.4, fontsize=10)
    return _save(fig, "fig5_since_1982")


# ---------------------------------------------------------------- 6: has the balance tipped

def halves(res: dict, together: dict | None = None) -> Path:
    """Loss, gain and share given back in the two halves of the record, ocean by ocean and for all of them."""
    plt = _plt()
    names = [n for n in ORDER if n in res]
    rows = [(n, {k: res[n]["chl"]["variations"][k] for k, _, _ in run.HALVES}, res[n]["chl"]["waters_km2"]) for n in names]
    if together:
        rows.append(("All six", {k: together["chl"][k] for k, _, _ in run.HALVES}, sum(res[n]["chl"]["waters_km2"] for n in names)))
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 0.5 * len(rows) + 1.2), sharey=True)
    fig.subplots_adjust(left=0.19, right=0.985, top=0.9, bottom=0.2, wspace=0.12)
    for i, (_, r, w) in enumerate(rows):
        for (k, _, _), filled, off in zip(run.HALVES, (False, True), (-0.17, 0.17)):
            for ax, what, sign, colour in ((axes[0], "loss", -1, TAKE), (axes[1], "gain", 1, GIVE)):
                s = whole_year(r[k][what], w)
                lo, hi = sorted((sign * s["lo"], sign * s["hi"]))
                _dot(ax, {"estimate": sign * s["estimate"], "lo": lo, "hi": hi}, i + off, colour, filled)
            clear = r[k]["loss"]["lo"] > 0 and r[k]["gain"]["lo"] > 0
            if clear:
                _dot(axes[2], r[k]["share"], i + off, "black", filled, f=lambda x: 100 * np.minimum(x, 9.99))
            else:
                axes[2].text(4, i + off, "cannot be read", fontsize=9, va="center", color=NOTE)
    for ax, letter, title in zip(axes, "abc", ("Heatwaves take", "Cyclones give", "Share given back")):
        ax.set_ylim(len(rows) - 0.45, -0.55)
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4, steps=[1, 2, 5, 10]))
        _letter(ax, letter, title)
    if together:
        for ax in axes:
            ax.axhline(len(rows) - 1.5, color="#b9b8b1", lw=0.8)
    for ax in axes[:2]:
        ax.axvline(0, color="black", lw=0.8)
        ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}%") if abs(x) > 1e-9 else "0")
    axes[2].axvline(100, color="black", lw=1.0, ls=(0, (4, 3)))
    axes[2].set_xlim(0, min(400, max(130, 1.04 * axes[2].get_xlim()[1])))
    axes[2].xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    axes[0].set_yticks(range(len(rows)), [r[0] for r in rows])
    from matplotlib.lines import Line2D

    fig.legend(handles=[Line2D([], [], color=NOTE, lw=1.4, marker="o", ms=7.5, mfc="white", mec=NOTE, mew=1.6, label="1998–2011"),
                        Line2D([], [], color=NOTE, lw=2.2, marker="o", ms=7.5, mfc=NOTE, mec="white", label="2012–2025")],
               frameon=False, loc="lower center", bbox_to_anchor=(0.58, -0.01), ncol=2, handlelength=2.2, fontsize=10)
    return _save(fig, "fig6_halves")


# ---------------------------------------------------------------- 7: hospitable water

GREENS = ("#edf6ec", "#b3dcb4", "#5fb06a", "#157a2e", "#05421a")


def zones(z: dict, res: dict) -> Path:
    """(a) How much of the year each part of the study waters is hospitable when neither extreme is at work; (b) what heatwaves take and cyclones
    add, in km2 on an average day; (c) the share given back, beside the share in chlorophyll."""
    import matplotlib.colors as mc

    plt = _plt()
    names, v = [n for n in ORDER if n in z], np.full(world.LAT.size * world.LON.size, np.nan)
    for n in names:
        d = np.load(run.RESULTS / f"zones_{stage.folder(n).name}.npz")
        v[d["cell"]] = 100 * d["usual"]
    fig = plt.figure(figsize=(7.2, 5.3))
    ax, a, b = fig.add_axes((0.065, 0.69, 0.925, 0.27)), fig.add_axes((0.2, 0.105, 0.37, 0.4)), fig.add_axes((0.62, 0.105, 0.355, 0.4))
    land, roll = stage.depth(load_config(None)) >= 0, -int(WEST / 0.25)
    ax.imshow(np.where(np.roll(land, roll, axis=1), 1.0, np.nan), origin="lower", extent=(WEST, WEST + 360, -40, 40), cmap=mc.ListedColormap([LAND]), aspect="equal", interpolation="nearest")
    im = ax.imshow(np.roll(v.reshape(world.SHAPE), roll, axis=1), origin="lower", extent=(WEST, WEST + 360, -40, 40), vmin=0, vmax=100, aspect="equal",
                   cmap=mc.LinearSegmentedColormap.from_list("rich", GREENS), interpolation="nearest")
    edge = np.arange(WEST, WEST + 361, 60)
    ax.set(xticks=edge, yticks=(-30, 0, 30), xlim=(WEST, WEST + 360), ylim=(-37, 37))
    ax.set_xticklabels([_east(x) for x in edge])
    ax.set_yticklabels(["30°S", "0°", "30°N"])
    ax.tick_params(length=2.5, labelsize=9)
    _letter(ax, "a", "How much of the year the water is hospitable")
    cb = fig.colorbar(im, cax=fig.add_axes((0.3, 0.635, 0.45, 0.017)), orientation="horizontal", ticks=(0, 25, 50, 75, 100))
    cb.ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    cb.ax.tick_params(length=2, labelsize=9)
    cb.outline.set_visible(False)
    rows = [*names, "all"]
    for i, n in enumerate(rows):
        r, other = z[n], None if n == "all" else res[n]["chl"]["main"]
        if n != "all":
            for what, sign, colour, off in (("loss", -1, TAKE, -0.17), ("gain", 1, GIVE, 0.17)):
                s = sorted(sign * r[what][k] / 1e3 for k in ("lo", "hi"))
                a.barh(i + off, sign * r[what]["estimate"] / 1e3, height=0.3, color=colour, zorder=2)
                a.plot(s, [i + off] * 2, color="black", lw=1.1, zorder=3)
        else:
            a.annotate(minus(f"-{r['loss']['estimate'] / 1e3:.0f}"), (0, i), xytext=(-6, 0), textcoords="offset points", fontsize=10, va="center", ha="right")
            a.annotate(f"+{r['gain']['estimate'] / 1e3:.0f}", (0, i), xytext=(6, 0), textcoords="offset points", fontsize=10, va="center", ha="left")
            other = (read("all") or {}).get("together", {}).get("chl", r)
        if not readable(r) and not readable(other):
            b.text(4, i, "neither can be read", fontsize=9, va="center", color=NOTE)
            continue
        for q, filled, off in ((r, True, -0.17), (other, False, 0.17)):
            if readable(q):
                _dot(b, q["share"], i + off, "black" if filled else NOTE, filled, f=lambda x: 100 * np.minimum(x, 9.99))
            else:
                b.text(4, i + off, "cannot be read", fontsize=9, va="center", color=NOTE)
    for q in (a, b):
        q.set_ylim(len(rows) - 0.45, -0.55)
        _bare(q, "x")
        q.spines["left"].set_visible(False)
        q.tick_params(axis="y", length=0)
        q.axhline(len(rows) - 1.5, color="#b9b8b1", lw=0.8)
    a.axvline(0, color="black", lw=0.8)
    a.set_yticks(range(len(rows)), ["All six" if n == "all" else n for n in rows])
    a.xaxis.set_major_locator(plt.MaxNLocator(5, steps=[1, 2, 5, 10]))
    a.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.0f}") if abs(x) > 1e-9 else "0")
    a.set_xlabel("hospitable water, 1,000 km² on an average day", fontsize=10)
    from matplotlib.patches import Patch

    a.legend(handles=[Patch(color=TAKE, label="heatwaves take"), Patch(color=GIVE, label="cyclones add")], frameon=False, loc="lower left", bbox_to_anchor=(-0.04, 0.985), ncol=2, handlelength=1.0,
             handletextpad=0.4, columnspacing=1.0, fontsize=9.5)
    b.axvline(100, color="black", lw=1.0, ls=(0, (4, 3)))
    b.set_yticks(range(len(rows)), [""] * len(rows))
    b.set_xlim(0, max(130, 1.04 * b.get_xlim()[1]))
    b.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    b.set_xlabel("share of the loss that cyclones give back", fontsize=10)
    b.plot([], [], "o", ms=7, color="black", mec="white", label="hospitable water")
    b.plot([], [], "o", ms=7, color="white", mec=NOTE, mew=1.6, label="chlorophyll")
    b.legend(frameon=False, loc="lower left", bbox_to_anchor=(-0.05, 0.985), ncol=2, handletextpad=0.2, columnspacing=0.8, fontsize=9.5)
    for q, letter, dx in ((a, "b", -0.505), (b, "c", -0.1)):
        _letter(q, letter, "", dx, 1.02)
    return _save(fig, "fig9_zones")


# ---------------------------------------------------------------- 8: how the loss builds up and fades

def course(t: dict, measure: str = "chl", name: str = "fig10_course") -> Path:
    """(a-c) The loss by the length of the heatwave, (d) by how it ends, (e) the cyclone on the same axis. One step is 8 days; the shaded part is the
    heatwave itself, drawn as many steps wide as are told apart in it."""
    plt = _plt()
    f = percent if measure == "chl" else lambda x: 100 * np.asarray(x, float)
    got, lift = t["all"][measure], t["cyclone"]["all"][measure]
    panels = (("short", "5–15 days"), ("medium", "16–40 days"), ("long", "more than 40 days"))
    inside = lambda c: [k for k in c if k.split()[0] in ("first", "during", "last")]                         # noqa: E731

    def curve(ax, steps: dict, colour: str, label: str | None = None, only: int = 9) -> int:
        """Draws the steps of a curve; returns how many lie inside the heatwave."""
        before, mid = [k for k in steps if k.startswith("before")], inside(steps)
        x = np.array([*(-int(k.split()[1]) + 0.5 for k in before), *(np.arange(len(mid)) + 0.5), *(len(mid) + np.arange(9) + 0.5)])
        lo, y, hi = (f([steps[k][q] for k in (*before, *mid, *(f"after {i}" for i in range(1, 10)))]) for q in ("lo", "estimate", "hi"))
        ax.fill_between(x, lo, hi, color=colour, alpha=0.18, lw=0)
        ax.plot(x, y, "o-", color=colour, lw=2, ms=4.5, mec="white", mew=0.6, label=label)
        return len(mid)

    fig = plt.figure(figsize=(7.2, 5.6))
    wide, left, axes = 0.0166, 0.085, []
    values = [v for k in ("short", "medium", "long", "without a storm", "with a storm") for s in got[k]["steps"].values() for v in (s["lo"], s["hi"])]
    values += [s[k] for part_ in ("before", "after") for s in lift[part_] for k in ("lo", "hi")]
    low, high = float(f(min(values))), float(f(max(values)))
    for (k, title), letter in zip(panels, "abc"):
        n = len(inside(got[k]["steps"]))
        ax = fig.add_axes((left, 0.585, wide * (13 + n), 0.34))
        curve(ax, got[k]["steps"], TAKE)
        ax.axvspan(0, n, color=TAKE, alpha=0.09, lw=0)
        ax.set_xlim(-4, n + 9)
        ax.set_xticks([-3, 0, n, n + 3, n + 6, n + 9], [minus("-24"), "", "", "24", "48", "72"])
        ax.text(n / 2, high + 0.03 * (high - low), "heatwave", rotation=90, fontsize=9, color=NOTE, ha="center", va="top")
        _letter(ax, letter, title)
        left += wide * (13 + n) + 0.022
        axes.append(ax)
    d, e = fig.add_axes((0.085, 0.1, 0.44, 0.34)), fig.add_axes((0.575, 0.1, 0.41, 0.34))
    for k, colour, label in (("without a storm", TAKE, "no cyclone at the end"), ("with a storm", GIVE, "a cyclone at the end")):
        steps = {s: v for s, v in got[k]["steps"].items() if not s.startswith("before")}
        n = curve(d, steps, colour, label)
    d.axvspan(0, n, color=TAKE, alpha=0.09, lw=0)
    d.set_xlim(0, n + 9)
    d.text(n / 2, high + 0.03 * (high - low), "heatwave", fontsize=9, color=NOTE, ha="center", va="top")
    d.set_xticks([n - 1, n, n + 3, n + 6, n + 9], [minus("-8"), "0", "24", "48", "72"])
    d.legend(frameon=False, loc="lower right", fontsize=10, handlelength=1.4)
    _letter(d, "d", "All heatwaves, by how they end")
    x, both = 8 * np.arange(-4, 9) + 4, [*lift["before"], *lift["after"]]
    lo, y, hi = (f([s[q] for s in both]) for q in ("lo", "estimate", "hi"))
    e.fill_between(x, lo, hi, color=GIVE, alpha=0.18, lw=0)
    e.plot(x, y, "o-", color=GIVE, lw=2, ms=4.5, mec="white", mew=0.6)
    e.axvline(0, color="black", lw=0.8, ls=(0, (2, 2)))
    e.set_xlim(-32, 72)
    e.set_xticks((-32, -16, 0, 24, 48, 72), [minus("-32"), minus("-16"), "0", "24", "48", "72"])
    _letter(e, "e", "The cyclone alone, within 300 km")
    for ax in (*axes, d, e):
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylim(low - 0.04 * (high - low), high + 0.06 * (high - low))
        ax.yaxis.set_major_locator(plt.MaxNLocator(5, steps=[1, 2, 5, 10], integer=True))
        ax.yaxis.set_major_formatter(lambda v, _: minus(f"{v:+.0f}{'%' if measure == 'chl' else ''}") if abs(v) > 1e-9 else "0")
        _bare(ax, "y")
        ax.tick_params(labelsize=9.5)
        if ax not in (axes[0], d):
            ax.set_yticklabels([])
    for y in (0.755, 0.27):
        fig.text(0.0, y, "chlorophyll" if measure == "chl" else "chance of hospitable water, points", fontsize=10, rotation=90, va="center", ha="left")
    fig.text(0.51, 0.505, "days before its start and after its end (white parts)", fontsize=10, ha="center", va="bottom")
    fig.text(0.305, 0.02, "days from the end of the heatwave", fontsize=10, ha="center", va="bottom")
    fig.text(0.78, 0.02, "days from the passage", fontsize=10, ha="center", va="bottom")
    return _save(fig, name)


# ---------------------------------------------------------------- supplement

def wrong_years(res: dict, planned: dict | None = None) -> Path:
    """Both effects with the events moved to 27 wrong years, where nothing should be found, and as they are. With the planned analysis at
    hand, the cyclones of both stand side by side: against a normal of all years the wrong years do not lie around 0."""
    from matplotlib.lines import Line2D

    plt = _plt()
    names = [n for n in ORDER if n in res]
    gains = [(res, "Cyclones, corrected")] if not planned else [(planned, "Cyclones, as planned"), (res, "Cyclones, corrected")]
    panels = [("Heatwaves", TAKE, lambda n: (res[n]["chl"]["moved"]["heatwave"], res[n]["chl"]["beta"]["estimate"]))]
    for got, title in gains:
        panels.append((title, GIVE, lambda n, got=got: (np.array(got[n]["chl"]["moved"]["cyclone"]) / (got[n]["chl"]["waters_km2"] * 365.25),
                                                        got[n]["chl"]["main"]["gain"]["estimate"] / (got[n]["chl"]["waters_km2"] * 365.25))))
    fig, axes = plt.subplots(1, len(panels), figsize=(7.2, 3.6), sharey=True)
    fig.subplots_adjust(left=0.17, right=0.985, top=0.9, bottom=0.25, wspace=0.12)
    for ax, letter, (title, colour, get) in zip(axes, "abc", panels):
        for i, n in enumerate(names):
            moved, real = (percent(v) for v in get(n))
            ax.plot(moved, np.full(len(moved), i), "|", ms=11, color=NOTE, mew=1.0)
            ax.plot(real, i, "o", ms=8, color=colour, mec="white", zorder=4)
        ax.axvline(0, color="black", lw=0.8)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4, steps=[1, 2, 5, 10]))
        ax.xaxis.set_major_formatter(lambda x, _: minus(f"{x:+.3g}%") if abs(x) > 1e-9 else "0")
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        _letter(ax, letter, title)
    if planned:                                                                                  # one scale for the two panels that are compared
        lim = [f(q) for f, q in zip((min, max), zip(*(ax.get_xlim() for ax in axes[1:])))]
        for ax in axes[1:]:
            ax.set_xlim(lim)
    axes[0].set_yticks(range(len(names)), names)
    axes[0].set_ylim(len(names) - 0.45, -0.55)
    fig.legend(handles=[Line2D([], [], ls="", marker="|", ms=11, color=NOTE, label="events moved to a wrong year (27)"),
                        Line2D([], [], ls="", marker="o", ms=8, color="black", mec="white", label="events when they happened")],
               frameon=False, loc="lower center", bbox_to_anchor=(0.58, -0.01), ncol=2, handletextpad=0.3, fontsize=10)
    return _save(fig, "figS1_wrong_years")


SIX = "All six"
BEYOND = 2.0                                                 # shares above 200% are written, not drawn
#: every version of the analysis; a star: added after the planned results were known
VERSIONS = (("main", "Main analysis"), ("planned", "As planned, before the correction"), ("all storms at once", "All storms in one regression*"),
            ("72 days for heatwaves too", "72 days for heatwaves too"), ("wakes counted once", "Overlapping wakes counted once"),
            ("40 days", "40 days after a passage"), ("500 km", "Within 500 km*"), ("200 km", "Within 200 km"), ("100 km", "Within 100 km"), ("hurricanes", "Storms of at least 64 kt"),
            ("less the difference 32 days before", "Less the difference 32 days before*"), ("strong heatwaves only", "Strong heatwaves only"), ("heatwaves without the warming trend", "Heatwaves without the warming trend"),
            ("noaa", "NOAA's heatwave maps"), ("same place, same year", "Same place, same year"), ("against neither", "Against neither hot nor cold spells"),
            ("own trend removed", "Trend in chlorophyll removed"), ("bands of latitude", "Compared inside 10° of latitude"),
            ("boxes of 10 by 30 degrees", "Compared inside boxes of 10° × 30°"),
            ("no period means", "Not compared with other water"), ("to 40 degrees", "Study waters to 40°"),
            ("weighted by normal chlorophyll", "In milligrams of chlorophyll"), ("1998-2011", "1998–2011 only"), ("2012-2025", "2012–2025 only"),
            ("aqua", "One sensor, MODIS-Aqua, 2003–2021*"), ("same", "OC-CCI, same places and times*"),
            ("bbp", "Backscattering by particles"), ("carbon", "Phytoplankton carbon"),
            ("zone", "Hospitable water, richer half*"), ("quarter", "Hospitable water, richest quarter*"))


def readable(b: dict) -> bool:
    """A share means something only where both sides of it are clearly above 0."""
    return b["loss"]["lo"] > 0 and b["gain"]["lo"] > 0


def versions(rows: list[tuple[str, dict[str, dict]]]) -> Path:
    """The share given back in every version of the analysis (``Facts.versions``), ocean by ocean and for all six together."""
    plt = _plt()
    names = [n for n in (*ORDER, SIX) if n in rows[0][1]]
    fig, axes = plt.subplots(1, len(names), figsize=(9.6, 0.27 * len(rows) + 1.1), sharey=True, sharex=True)
    fig.subplots_adjust(left=0.25, right=0.99, top=0.93, bottom=0.1, wspace=0.1)
    top = 0.0
    for ax, n in zip(np.atleast_1d(axes), names):
        for i, (_, got) in enumerate(rows):
            if n not in got:
                continue
            v = got[n]
            if readable(v) and v["share"]["estimate"] > BEYOND:
                ax.text(0.98, i, f"{100 * v['share']['estimate']:.0f}% →", fontsize=9, va="center", ha="right", transform=ax.get_yaxis_transform(),
                        bbox={"fc": "white", "ec": "none", "pad": 0.6}, zorder=5)
            elif readable(v):
                _dot(ax, v["share"], i, "black", not i, 6 if i else 7.5, f=lambda x: 100 * np.minimum(x, 9.99))
                top = max(top, 100 * min(v["share"]["hi"], BEYOND))
            else:
                ax.text(0.04, i, "cannot be read", fontsize=8, va="center", color=NOTE, transform=ax.get_yaxis_transform(),
                        bbox={"fc": "white", "ec": "none", "pad": 0.6}, zorder=5)
        ax.axvline(100, color="black", lw=1.0, ls=(0, (4, 3)))
        ax.set_title(n, fontsize=10, loc="left", pad=5, fontweight="bold" if n == SIX else None)
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
        _bare(ax, "x")
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    first = np.atleast_1d(axes)[0]
    first.set_xlim(0, max(125, 1.05 * top))
    first.set_xticks((0, 100))                                                                    # room for the labels of the next panel
    first.set_yticks(range(len(rows)), [t for t, _ in rows])
    first.set_ylim(len(rows) - 0.4, -0.6)
    return _save(fig, "figS2_versions")


# ---------------------------------------------------------------- everything

def read(name: str, where: Path | None = None) -> dict | None:
    f = (where or run.RESULTS) / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def main(rows: list | None = None) -> list[Path]:
    from picopast.two_extremes import water as W

    if rows is None:
        from picopast.two_extremes.report import Facts  # it imports this module

        rows = Facts().versions()
    cfg, res, planned, history = load_config(None), run.saved(), run.saved(run.AS_PLANNED), read("history")
    out = [effects(res), balance(res), wrong_years(res, planned), versions(rows)]
    if len(res) == len(world.BASINS):
        out += [maps(cfg), halves(res, (read("all") or {}).get("together"))]
    if (run.RESULTS / "places.npz").exists():
        out.append(place())
    got = {k: json.loads((W.OUT / f"{k}.json").read_text()) for k in ("water", "depths", "lid") if (W.OUT / f"{k}.json").exists()}
    if "water" in got:
        out.append(water(got["water"], got.get("depths")))
    if "lid" in got:
        out.append(lid(got["lid"]))
    if history:
        out.append(since(history))
    if (z := read("zones")) is not None:
        out.append(zones(z, res))
    if (t := read("timeline")) is not None:
        out += [course(t), course(t, "zone", "figS3_course_zone")]
    return out


if __name__ == "__main__":
    print(json.dumps([str(p) for p in main()], indent=1))
