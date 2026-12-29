"""Pictures made for the Review I deck and article. Data figures read the saved results; the sketch says it is a sketch."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast.habitat_report import GIVE, GREY, GRID, LAND, TAKE, _bare, _land, _map, _plt, _ramp

STORMS = Path("data/interim/storms/storm_table.parquet")
ZONES = Path("data/products/zone_explorer")
MOANA = Path("data/interim/moana/operational/8D")
SERIES = Path("data/products/reconstruction/snpp_8D_regional_means.csv")
PACE_START = pd.Timestamp("2024-03-05")
GROUPS = (("peuk", "picoeukaryotes"), ("syn", "Synechococcus"), ("pro", "Prochlorococcus"))


def _save(fig, path: Path) -> Path:
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- cover

def track_lines(points: pd.DataFrame, gap_hours: float = 12) -> list[np.ndarray]:
    """One (lon, lat) line per unbroken stretch of a storm's 6-hourly points."""
    lines = []
    for _, s in points.sort_values("time").groupby("sid", sort=False):
        cut = np.flatnonzero(s["time"].diff().dt.total_seconds().to_numpy() > gap_hours * 3600)
        lines += [part for part in np.split(s[["lon", "lat"]].to_numpy(), cut) if len(part) > 1]
    return lines


def cover(path: Path) -> Path:
    """Where heatwaves sit (share of days) and where cyclones have passed, 2012-2026."""
    import xarray as xr
    from matplotlib.collections import LineCollection

    plt = _plt()
    with xr.open_dataset(H.OUT / "zone_maps.nc") as m:
        lat, lon, heat = m["lat"].values, m["lon"].values, 100 * m["heatwave reach"].values
    south, north = 5.3, 23.7                                                      # fills the lower part of a 16:9 slide
    fig = plt.figure(figsize=(12.4, 12.4 * (north - south) / 50))
    ax = fig.add_axes([0, 0, 1, 1])
    _map(ax, lat, lon, heat, _land(), _ramp("h", ["#fdf3ee", "#f6b395", TAKE, "#9c3d16"]), 0, 32, "")
    ax.set_ylim(south, north)
    lines = track_lines(pd.read_parquet(STORMS))
    ax.add_collection(LineCollection(lines, colors="white", linewidths=3.4, capstyle="round"))
    ax.add_collection(LineCollection(lines, colors=GIVE, linewidths=1.9, capstyle="round"))
    ax.set_axis_off()
    return _save(fig, path)


# ---------------------------------------------------------------- the idea, drawn

def _scatter(ax, rng, n: int, x, y, colour: str, size: float, keep_out=()) -> None:
    """`n` random dots in a rectangle, none of them under a label."""
    got: list[tuple[float, float]] = []
    while len(got) < n:
        px, py = rng.uniform(*x), rng.uniform(*y)
        if not any(x0 < px < x1 and y0 < py < y1 for x0, x1, y0, y1 in keep_out):
            got.append((px, py))
    ax.scatter(*zip(*got), s=size, color=colour, lw=0, zorder=4)


def _cyclone_symbol(ax, x: float, y: float, r: float, colour: str, squeeze: float) -> None:
    """The weather-map sign: a ring with two tapering arms. `squeeze` makes it round on axes of unequal scale."""
    t = np.linspace(0, 1, 60)
    for start in (0.0, np.pi):
        angle, radius = start + 2.4 * t, r * (0.62 + 0.95 * t)
        width = r * 0.42 * (1 - t) ** 0.8
        out = [((radius + k * width) * np.cos(angle), (radius + k * width) * np.sin(angle)) for k in (0.5, -0.5)]
        xs, ys = np.concatenate([out[0][0], out[1][0][::-1]]), np.concatenate([out[0][1], out[1][1][::-1]])
        ax.fill(x + xs * squeeze, y + ys, color=colour, lw=0)
    ring = np.linspace(0, 2 * np.pi, 80)
    ax.fill(x + r * 0.72 * np.cos(ring) * squeeze, y + r * 0.72 * np.sin(ring), color=colour, lw=0)
    ax.fill(x + r * 0.30 * np.cos(ring) * squeeze, y + r * 0.30 * np.sin(ring), color="#f4f6f8", lw=0)


def sketch(path: Path) -> Path:
    """Two slices through the sea: a heatwave puts a lid on, a cyclone breaks it. Drawn by hand-set rules, no data."""
    from matplotlib.patches import FancyArrowPatch, Rectangle

    plt = _plt()
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.3))
    fig.subplots_adjust(0.004, 0.01, 0.996, 0.93, wspace=0.05)
    rng = np.random.default_rng(3)
    warm, light, deep, green, grain = "#f4a583", "#c4dcf6", "#9dc3f0", "#2f8f3a", "#3d3c38"
    for ax, title in zip(axes, ("Marine heatwave: the lid is on", "Cyclone: the lid breaks")):
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6.6)
        ax.set_axis_off()
        ax.set_title(title, fontsize=18, fontweight="bold", loc="left", pad=6)
        ax.add_patch(Rectangle((0, 4.6), 10, 2.0, fc="#f4f6f8", ec="none"))
        ax.add_patch(Rectangle((0, 0), 10, 4.6, fc=deep, ec="none"))
    a, b = axes
    squeeze = (4.3 * 0.92 / 6.6) / (12.2 * 0.484 / 10)                            # inches per y unit over inches per x unit
    # heatwave: a thin warm layer, nutrients held below it, little phytoplankton
    a.add_patch(Rectangle((0, 3.3), 10, 1.3, fc=warm, ec="none"))
    a.plot([0, 10], [3.3, 3.3], color="black", lw=3)
    ring = np.linspace(0, 2 * np.pi, 80)
    a.fill(8.7 + 0.46 * np.cos(ring) * squeeze, 5.6 + 0.46 * np.sin(ring), color="#f6c65b", lw=0)
    for t in np.linspace(0, 2 * np.pi, 13)[:-1]:
        a.plot(8.7 + np.array([0.6, 0.82]) * np.cos(t) * squeeze, 5.6 + np.array([0.6, 0.82]) * np.sin(t), color="#d99a1c", lw=2.2)
    _scatter(a, rng, 6, (5.6, 9.6), (3.6, 4.35), green, 70)
    _scatter(a, rng, 110, (0.2, 9.8), (0.2, 3.0), grain, 14, [(0, 3.7, 1.15, 1.95)])
    a.text(0.25, 5.45, "calm, sunny weather", fontsize=16)
    a.text(0.25, 3.8, "warm water, little phytoplankton", fontsize=16)
    a.text(0.25, 1.4, "nutrients stay below", fontsize=16)
    # cyclone: a deep mixed layer, nutrients carried up, more phytoplankton
    b.add_patch(Rectangle((0, 1.6), 10, 3.0, fc=light, ec="none"))
    _cyclone_symbol(b, 8.6, 5.58, 0.52, GIVE, squeeze)
    labels = [(0, 4.2, 3.4, 4.1), (0, 3.4, 1.85, 2.6)]
    arrows = [(x - 0.25, x + 0.25, 0.5, 3.2) for x in (5.0, 7.0, 9.0)]
    _scatter(b, rng, 40, (0.3, 9.7), (3.05, 4.4), green, 70, labels + arrows)
    _scatter(b, rng, 60, (0.2, 9.8), (0.2, 1.5), grain, 14, arrows)
    _scatter(b, rng, 44, (0.2, 9.8), (1.65, 4.3), grain, 14, labels + arrows)
    for x in (5.0, 7.0, 9.0):
        b.add_patch(FancyArrowPatch((x, 0.6), (x, 3.1), arrowstyle="-|>", mutation_scale=28, lw=3.6, color="black", zorder=6))
    b.text(0.25, 5.45, "strong wind mixes the sea", fontsize=16)
    b.text(0.25, 3.58, "phytoplankton can grow", fontsize=16)
    b.text(0.25, 2.05, "nutrients come up", fontsize=16)
    fig.text(0.996, 0.952, "sketch, not data", fontsize=13, style="italic", ha="right")
    return _save(fig, path)


# ---------------------------------------------------------------- the ruler

RULER_X = (0.004, 0.258, 0.514, 0.762)          # left edge of each step, as a share of the figure's width
RULER_STEPS = ("PACE estimates the smallest phytoplankton, since 2024", "Counts made on ships check it: one group of three passes",
               "An older satellite carries that group back to 2012", "Hospitable: the index is above that sea's normal")


def ruler(path: Path, N: dict, titles: bool = True) -> Path:
    """How the record was made: PACE, the check against ships, the carry-back, and what counts as hospitable."""
    import textwrap

    from matplotlib.patches import Patch

    plt = _plt()
    top = 0.55 if titles else 0.0                                                 # inches for the step titles
    tall = 2.35 + top
    fig = plt.figure(figsize=(12.4, tall))

    def panel(x, y, w, h):                                                        # y and h in inches from the bottom
        return fig.add_axes([x, y / tall, w, h / tall])
    land = _land()
    a, b, c, d = panel(0.004, 0.86, 0.236, 1.22), panel(0.356, 0.56, 0.130, 1.74), panel(0.520, 0.56, 0.212, 1.62), \
        panel(0.762, 0.86, 0.236, 1.22)
    if titles:
        for i, (x, t) in enumerate(zip(RULER_X, RULER_STEPS), 1):
            fig.text(x, 0.985, textwrap.fill(f"{i}. {t}", 32), fontsize=13, va="top", fontweight="bold", linespacing=1.15)

    def clean(ax):
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title("")

    def caption(x, text):
        fig.text(x, 0.05 / tall, text, fontsize=12, ha="center")

    # 1: the PACE-era mean of the picoeukaryote estimate
    mean, lat, lon = pace_mean()
    lo, hi = np.nanpercentile(mean, [3, 97])
    im = _map(a, lat, lon, mean, np.zeros_like(mean, bool), _ramp("g", ["#f2f7ee", "#a9cf9b", "#4b9a4f", "#13502a"]), lo, hi, "")
    _coast(a, land)
    clean(a)
    bar = fig.colorbar(im, cax=panel(0.047, 0.62, 0.15, 0.10), orientation="horizontal", ticks=[lo, hi])
    bar.ax.set_xticklabels(["low", "high"], fontsize=12)
    bar.ax.tick_params(length=0)
    caption(0.122, "picoeukaryotes, mean 2024–2026")
    # 2: rank agreement with the ship counts, all three groups
    for y, (g, _) in enumerate(GROUPS):
        s = N["raw"]["gate"]["groups"][g]["moana_stats"]
        ok = N["raw"]["gate"]["groups"][g]["moana_verdict"] == "pattern consistent"
        b.plot([s["lo"], s["hi"]], [y, y], color=GIVE if ok else GREY, lw=3.2, solid_capstyle="round")
        b.plot(s["rho"], y, "o", ms=11, color=GIVE if ok else "white", mec=GIVE if ok else GREY, mew=2.2)
        b.annotate(f"{s['rho']:.2f}", (s["rho"], y), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=13,
                   fontweight="bold" if ok else "normal", bbox=dict(fc="white", ec="none", pad=0.6))
    b.axvline(0, color="#6b6a63", lw=0.9)
    b.set_yticks(range(3), [n for _, n in GROUPS], fontsize=12.5)
    for label in b.get_yticklabels()[1:]:
        label.set_style("italic")
    b.set_ylim(2.4, -0.65)
    b.set_xlim(-0.3, 0.75)
    b.set_xticks([0, 0.5], ["0", "0.5"], fontsize=12)
    _bare(b, "x")
    b.spines["left"].set_visible(False)
    caption(0.385, "rank correlation with ship counts")
    # 3: the record since 2012
    s = pd.read_csv(SERIES, parse_dates=["time"])
    s = s[s["region"] == "study_box"].set_index("time")["peuk"].rolling(5, center=True, min_periods=3).mean()
    c.axvspan(PACE_START, s.index[-1], color="#e4e2db", lw=0, zorder=0)
    c.plot(s.index, s, color="#2f8f3a", lw=1.4)
    c.set_ylim(s.min() - 0.02, s.max() + 0.14 * (s.max() - s.min()))
    c.text(PACE_START + (s.index[-1] - PACE_START) / 2, c.get_ylim()[1], "PACE", fontsize=12, ha="center", va="top")
    c.set_yticks([])
    c.set_xticks([pd.Timestamp(f"{y}-01-01") for y in (2012, 2016, 2020, 2024)], ["2012", "2016", "2020", "2024"], fontsize=12)
    _bare(c)
    c.spines["left"].set_visible(False)
    caption(0.626, f"index, mean of the study box; {N['periods']} maps")
    # 4: one real period, the one the app opens on
    seen, zlat, zlon, zland, when = opening_zone()
    _map(d, zlat, zlon, seen, zland, _ramp("o", [TAKE, GIVE]), 0, 1, "")
    clean(d)
    fig.legend(handles=[Patch(color=GIVE, label="hospitable"), Patch(color=TAKE, label="not"),
                        Patch(fc="white", ec=GREY, label="no view")], loc="center", bbox_to_anchor=(0.88, 0.58 / tall), ncol=3,
               frameon=False, fontsize=12, handlelength=1.1, columnspacing=1.1)
    caption(0.88, when)
    return _save(fig, path)


def _coast(ax, land: np.ndarray) -> None:
    """Land over a finer field, on the 0.25 degree grid of the study."""
    lat, lon = np.arange(100) * 0.25 + 0.125, np.arange(200) * 0.25 + 50.125
    ax.pcolormesh(lon, lat, np.where(land, 1.0, np.nan), cmap=_ramp("land", [LAND, LAND]), shading="nearest")


def pace_mean() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean log10 of every flag-free 8-day PACE picoeukaryote estimate, thinned to every third pixel."""
    import xarray as xr

    total = count = None
    for f in sorted(MOANA.glob("moana_*.nc")):
        with xr.open_dataset(f) as ds:
            x = ds["peuk"].isel(time=0, lat=slice(1, None, 3), lon=slice(1, None, 3)).values
            ok = (ds["flags"].isel(time=0, lat=slice(1, None, 3), lon=slice(1, None, 3)).values == 0) & (x > 0)
            lat, lon = ds["lat"].values[1::3], ds["lon"].values[1::3]
        v = np.where(ok, np.log10(np.where(ok, x, 1.0)), 0.0)
        total, count = (v, ok.astype(int)) if total is None else (total + v, count + ok)
    if total is None:
        raise FileNotFoundError(f"no PACE maps in {MOANA}; run `picopast moana-run --period 8D`")
    return np.where(count >= 10, total / np.maximum(count, 1), np.nan), lat, lon


def opening_zone() -> tuple:
    """What the satellite saw in the 8 days the app opens on (chosen by its own rule, not by eye)."""
    from picopast.explorer.zone_data import ZoneData

    z = ZoneData(ZONES)
    k = z.opening()
    m = z.maps(k)
    return m["observed"], z.lat, z.lon, z.land, z.span(k)


def coming(path: Path, N: dict) -> Path | None:
    """The forecast of the furthest days written down before they began, beside what is normal for them."""
    from picopast import forecast_now, forecast_now_report

    x = N["live"]
    return _save(forecast_now_report.draw(forecast_now.ISSUES / x["file"], [x["lead"]]), path) if x["days"] else None


# ---------------------------------------------------------------- does the answer depend on our choices?

def choices(path: Path, N: dict) -> Path:
    """Share given back under every way of counting we ran; 100% would mean cyclones undo all of it."""
    plt = _plt()
    rows = N["counted"]
    fig, ax = plt.subplots(figsize=(12.2, 1.2 + 0.235 * len(rows)), layout="constrained")
    for y, r in enumerate(rows):
        s = r["ratio"]
        if s is None:
            ax.text(1.5, y, r["note"], va="center", fontsize=12, style="italic")
            continue
        main = y == 0
        ax.plot([100 * s["lo"], 100 * s["hi"]], [y, y], color=GIVE, lw=5 if main else 3, solid_capstyle="round")
        ax.plot(100 * s["estimate"], y, "o", ms=12 if main else 9, color=GIVE, mec="white", mew=1.6)
        ax.annotate(f"{100 * s['estimate']:.0f}%", (100 * s["hi"], y), xytext=(8, 0), textcoords="offset points", va="center",
                    fontsize=13, fontweight="bold" if main else "normal")
    ax.axvline(100, color="black", lw=1.6)
    ax.text(99, 0.0, "100%: cyclones undo all of it", ha="right", va="center", fontsize=13)
    ax.axvline(0, color="#6b6a63", lw=0.9)
    ax.set_yticks(range(len(rows)), [r["label"] for r in rows], fontsize=13)
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.set_ylim(len(rows) - 0.4, -0.7)
    ax.set_xlim(0, 104)
    ax.set_xticks([0, 20, 40, 60, 80, 100], [f"{x}%" for x in (0, 20, 40, 60, 80, 100)], fontsize=12)
    ax.set_xlabel("share of the hospitable water taken by heatwaves that cyclones give back, with 95% intervals", fontsize=13)
    _bare(ax, "x")
    ax.spines["left"].set_visible(False)
    return _save(fig, path)


def hundred(path: Path, share: float) -> Path:
    """One hundred squares taken by heatwaves; the share cyclones give back is filled in blue."""
    from matplotlib.patches import Rectangle

    plt = _plt()
    n = round(100 * share)
    fig = plt.figure(figsize=(5.2, 5.2))
    ax = fig.add_axes([0, 0, 1, 1])
    for i in range(100):
        row, col = divmod(i, 10)
        ax.add_patch(Rectangle((col + 0.06, 9 - row + 0.06), 0.88, 0.88, fc=GIVE if i < n else TAKE, ec="none"))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.set_aspect("equal")
    ax.set_axis_off()
    return _save(fig, path)


def all_figures(out: Path, N: dict) -> dict[str, Path]:
    return {"cover": cover(out / "cover.png"), "sketch": sketch(out / "sketch.png"), "ruler": ruler(out / "ruler.png", N),
            "ruler_bare": ruler(out / "ruler_bare.png", N, titles=False), "choices": choices(out / "choices.png", N),
            "coming": coming(out / "coming.png", N),
            "hundred": hundred(out / "hundred.png", N["raw"]["zone"]["main"]["Q4"]["ratio"]["estimate"])}


__all__ = ["all_figures", "choices", "coming", "cover", "hundred", "opening_zone", "pace_mean", "ruler", "sketch", "track_lines", "GRID"]
