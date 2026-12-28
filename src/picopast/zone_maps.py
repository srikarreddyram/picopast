"""High-definition maps of the hospitable water, drawn at the satellite's own 4.6 km.

Rules: ``docs/accuracy_preregistration.md``, Part F. Every event is picked by rule, not by eye, and no test uses a map.
Each image pixel block stands for exactly one satellite pixel (or a whole number of them), so nothing is smoothed.

``picopast zone-maps`` writes the images to ``docs/reports/figures/hd/`` and ``docs/reports/zone_maps.md``.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import coast, storms
from picopast import habitat as H
from picopast import zone_hd as Z
from picopast.config import Config
from picopast.habitat_report import GIVE, TAKE, _plt

HD = Path("docs/reports/figures/hd")
REPORT = Path("docs/reports/zone_maps.md")
FACTS = Path("data/interim/accuracy/zone_maps.json")
SEEN = 0.60                       # an event's water must be at least this visible (Part F)
QUIET = 0.10                      # "under 10% heatwave area"
INK, SOFT = "black", "#6b6a63"
#: one hue on each side of the threshold; the lightest steps still differ from white, which means "no view"
MARGIN = (["#7a2f0b", "#b84d1c", TAKE, "#f2a27f", "#fad9c9"], ["#d3e4f9", "#93bff1", GIVE, "#1d559d", "#0f3364"])
SHARE = ["#8c3a12", TAKE, "#f6cdb9", "#ecebe7", "#bdd7f6", GIVE, "#173f73"]
SPAN = 2.0                        # the colour scale ends this many SD either side of the threshold
STEPS = 200                       # colours on a scale: leaves room for land, lines and greys in a 256-colour image
RIGHT, WRONG = "#dfe9e4", "black"


# ---------------------------------------------------------------- colours

def margin_colours():
    """Colour map and norm for "index minus threshold", with a clean step at the threshold."""
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap, Normalize

    a, b = (LinearSegmentedColormap.from_list("s", list(c))(np.linspace(0, 1, STEPS // 2)) for c in MARGIN)
    return ListedColormap(np.vstack([a, b]), name="margin"), Normalize(-SPAN, SPAN, clip=True)


def share_colours():
    from matplotlib.colors import LinearSegmentedColormap, Normalize

    return LinearSegmentedColormap.from_list("share", SHARE, N=STEPS), Normalize(0, 1)


# ---------------------------------------------------------------- the page, measured in pixels

class Page:
    """A page of equal map panels whose size is set in image pixels, so each satellite pixel is `k` image pixels wide."""

    def __init__(self, box: tuple[float, float, float, float], rows: int, cols: int, k: float, size: float,
                 title: str, under: str = "", key: float = 5.8, dpi: int = 300, step: float = 10.0, named: bool = True):
        self.plt, self.box, self.k, self.size, self.dpi, self.step, self.cols = _plt(), box, k, size, dpi, step, cols
        lon0, lon1, lat0, lat1 = box
        em = size / 72 * dpi                                                   # one line of text in pixels
        w, h = (lon1 - lon0) * 24 * k, (lat1 - lat0) * 24 * k
        left, right, gap, head = 3.6 * em, 1.8 * em, 1.6 * em, (1.9 if named else 0.4) * em
        top = (2.6 + (1.5 if under else 0)) * em
        self.W, self.H = left + cols * w + (cols - 1) * gap + right, top + rows * (h + head + 0.7 * em) + (key + 1.2) * em
        self.fig = self.plt.figure(figsize=(self.W / dpi, self.H / dpi), dpi=dpi)
        self.em, self.left, self.width = em, left, cols * w + (cols - 1) * gap
        self.axes = []
        for r in range(rows):
            for c in range(cols):
                x, y = left + c * (w + gap), self.H - top - r * (h + head + 0.7 * em) - head - h
                ax = self.fig.add_axes((x / self.W, y / self.H, w / self.W, h / self.H))
                ax.outer = (c == 0, r == rows - 1)
                self.axes.append(ax)
        self.fig.text(left / self.W, 1 - 0.6 * em / self.H, title, fontsize=size * 1.45, fontweight="bold", va="top")
        if under:
            self.fig.text(left / self.W, 1 - 2.5 * em / self.H, under, fontsize=size, va="top")

    def map(self, ax, z, cmap, norm, title: str, waters=None, lat=None, lon=None) -> None:
        """One panel. `z` runs north to south on `lat`, `lon` (pixel centres)."""
        dy, dx = abs(lat[1] - lat[0]) / 2, abs(lon[1] - lon[0]) / 2
        ax.imshow(np.ma.masked_invalid(z), cmap=cmap, norm=norm, interpolation="nearest", origin="upper", zorder=1,
                  extent=(lon[0] - dx, lon[-1] + dx, lat[-1] - dy, lat[0] + dy), aspect="auto", interpolation_stage="data")
        coast.draw(ax, width=self.size / 22)
        if waters is not None:
            wlat, wlon, mask = waters
            ax.contour(wlon, wlat, mask.astype(float), levels=[0.5], colors=INK, linewidths=self.size / 16,
                       linestyles=[(0, (5, 3))], zorder=4)
        self.frame(ax, title)

    def frame(self, ax, title: str) -> None:
        lon0, lon1, lat0, lat1 = self.box
        if lon0 < storms.SPLIT_LON < lon1:                                     # each sea has its own threshold
            ax.plot([storms.SPLIT_LON] * 2, [lat0, lat1], color=SOFT, lw=self.size / 16, zorder=3)
        ax.set_xlim(lon0, lon1)
        ax.set_ylim(lat0, lat1)
        xt = np.arange(np.ceil(lon0 / self.step) * self.step, lon1 + 0.01, self.step)
        yt = np.arange(np.ceil(lat0 / self.step) * self.step, lat1 + 0.01, self.step)
        if self.cols > 1:                                                      # labels at the corners would touch the next panel's
            xt = xt[(xt - lon0 > self.step / 5) & (lon1 - xt > self.step / 5)]
        first, last = ax.outer
        ax.set_xticks(xt, [f"{v:g}°E" for v in xt] if last else [])
        ax.set_yticks(yt, [f"{v:g}°N" if v else "0°" for v in yt] if first else [])
        ax.tick_params(length=self.size / 3, width=self.size / 18, labelsize=self.size * 0.9, color=SOFT)
        for s in ax.spines.values():
            s.set_linewidth(self.size / 16)
            s.set_color(SOFT)
            s.set_zorder(9)
        ax.set_title(title, loc="left", fontsize=self.size * 1.1, pad=self.size * 0.45)

    def key(self, cmap, norm, ticks, labels, ends: tuple[str, str], notes: tuple = (), x: float = 0.0, wide: float = 0.44) -> None:
        """The colour scale, with a word at each end, and small boxes for what the other colours mean."""
        import matplotlib as mpl

        cax = self.fig.add_axes(((self.left + x * self.width) / self.W, 2.7 * self.em / self.H, wide * self.width / self.W,
                                 1.0 * self.em / self.H))
        bar = self.fig.colorbar(mpl.cm.ScalarMappable(norm, cmap), cax=cax, orientation="horizontal")
        bar.set_ticks(ticks, labels=labels)
        bar.outline.set_linewidth(0)
        cax.tick_params(length=self.size / 4, width=self.size / 18, labelsize=self.size * 0.9)
        cax.text(0, 1.35, ends[0], transform=cax.transAxes, fontsize=self.size, ha="left", va="bottom")
        cax.text(1, 1.35, ends[1], transform=cax.transAxes, fontsize=self.size, ha="right", va="bottom")
        at = self.left + (x + wide + 0.045) * self.width
        for i, (kind, colour, text) in enumerate(notes):
            y = (4.15 - 1.55 * (i % 3)) * self.em
            xx = at + (i // 3) * 0.26 * self.width
            box = self.fig.add_axes((xx / self.W, y / self.H, 1.7 * self.em / self.W, 0.95 * self.em / self.H))
            box.set_xticks([])
            box.set_yticks([])
            box.set_xlim(0, 1)
            box.set_ylim(0, 1)
            if kind == "box":
                box.set_facecolor(colour)
                for s in box.spines.values():
                    s.set_linewidth(self.size / 20)
                    s.set_color(SOFT)
            else:
                box.set_axis_off()
                box.plot([0, 1], [0.5, 0.5], color=colour, lw=self.size / {"line": 6, "hair": 10}.get(kind, 14),
                         ls=(0, (5, 3)) if kind == "dash" else "-")
            self.fig.text((xx + 2.2 * self.em) / self.W, (y + 0.47 * self.em) / self.H, text, fontsize=self.size, va="center")

    def save(self, name: str, cmap) -> Path:
        """PNG with 256 colours: every colour of the scale is kept exactly, only the edges of letters and lines are rounded."""
        from matplotlib.colors import to_rgb
        from PIL import Image

        def mix(a, b, n):
            a, b = np.array(to_rgb(a)), np.array(to_rgb(b))
            return [a + (b - a) * t for t in np.linspace(0, 1, n)]

        extra = [to_rgb(c) for c in (coast.LAND, coast.SHORE, SOFT, TAKE, GIVE, RIGHT)]
        extra += mix("black", "white", 26) + mix(coast.LAND, coast.SHORE, 12)[1:-1] + mix("white", coast.SHORE, 12)[1:-1]
        colours = np.vstack([cmap(np.arange(cmap.N))[:, :3], extra])[:256]
        table = Image.new("P", (1, 1))
        table.putpalette((np.vstack([colours, np.repeat(colours[-1:], 256 - len(colours), 0)]) * 255).round().astype(np.uint8).tobytes())
        HD.mkdir(parents=True, exist_ok=True)
        out = HD / name
        self.fig.canvas.draw()
        im = Image.fromarray(np.asarray(self.fig.canvas.buffer_rgba())[..., :3].copy())
        self.plt.close(self.fig)
        im.quantize(palette=table, dither=Image.Dither.NONE).save(out, optimize=True, dpi=(self.dpi, self.dpi))
        return out


MARGIN_TICKS = ([-2, -1, 0, 1, 2], ["−2", "−1", "threshold", "+1", "+2 SD"])
NO_VIEW = ("box", "white", "no view: cloud, or within 25 km of land")
WATERS = ("dash", INK, "study waters: within 300 km of a cyclone, 5°N and up")
SPLIT = ("hair", SOFT, "77.5°E: each sea has its own threshold")


class Zones:
    """The 4.6 km file, the study waters and the thresholds, opened once."""

    def __init__(self, cfg: Config, ds: xr.Dataset | None = None):
        self.cfg, self.ds = cfg, ds if ds is not None else Z.open_zones(cfg)
        self.lat, self.lon = self.ds["lat"].values, self.ds["lon"].values
        self.time = pd.DatetimeIndex(self.ds["time"].values)
        self.where = {t: i for i, t in enumerate(self.time)}
        self.row = Z.threshold_row(self.lon, Z.thresholds_of(self.ds))[None, :]
        self.starts, self.ends = H.calendar()
        self.points = H.primary_points(cfg)
        self.cells = self.normal = None

    def margin(self, start) -> np.ndarray:
        """Index minus its sea's threshold in one 8-day period; NaN where there was no view."""
        i = self.where.get(pd.Timestamp(start))
        shape = (self.lat.size, self.lon.size)
        return np.full(shape, np.nan, np.float32) if i is None else (self.ds["index"][i].values - self.row).astype(np.float32)

    def mean_margin(self, starts) -> np.ndarray:
        total, n = 0.0, 0
        for s in starts:
            m = self.margin(s)
            total, n = total + np.nan_to_num(m), n + np.isfinite(m)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(n > 0, total / n, np.nan).astype(np.float32)

    def waters(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """The study waters' outline on the 0.25° grid, land ignored (the land is drawn over it)."""
        lat, lon = np.arange(0.125, 25, 0.25), np.arange(50.125, 100, 0.25)
        la, lo = np.meshgrid(lat, lon, indexing="ij")
        near = H.near_any(la, lo, self.points["lat"], self.points["lon"], H.NEAR_KM).reshape(la.shape)
        return lat, lon, near & (la >= H.LAT_MIN)

    def study(self) -> np.ndarray:
        """The study cells of the results, blown up to the 4.6 km grid (north to south)."""
        if self.cells is None:
            v, lat, lon = H.load_record(self.cfg, "peuk_nosst", self.starts)
            c = H.study_cells(lat, lon, np.isfinite(v).any(axis=0), self.points)
            self.cells = np.repeat(np.repeat(c[::-1], 6, axis=0), 6, axis=1)
        return self.cells

    def usual(self, start, where: np.ndarray) -> float:
        """Share of the pixels in `where` that are hospitable in these weeks of a normal year (2012-2019, 0.25° cells)."""
        if self.normal is None:
            v, lat, lon = H.load_record(self.cfg, "peuk_nosst", self.starts)
            c = H.study_cells(lat, lon, np.isfinite(v).any(axis=0), self.points)
            self.normal = H.zone(v, c, lon, self.starts, H.baseline_mask(self.starts))["F"]
        f = self.normal[(pd.Timestamp(start).dayofyear - 1) // 8][::-1]
        return float(np.nanmean(np.repeat(np.repeat(f, 6, axis=0), 6, axis=1)[where]))

    def span(self, start) -> str:
        i = self.starts.get_loc(pd.Timestamp(start))
        a, b = self.starts[i], self.ends[i]
        same = a.month == b.month
        return f"{a.day}–{b.day} {b:%B %Y}" if same else f"{a.day} {a:%B} – {b.day} {b:%B %Y}"


# ---------------------------------------------------------------- 1. the normal state

def seasons(z: Zones) -> dict:
    """How often each pixel is hospitable, by season, in the normal years 2012-2019."""
    p = Page((50, 100, 0, 25), 2, 2, 2, 15, "Where the water is hospitable to picoeukaryotes, season by season",
             "Share of all 8-day periods with a view, 2012–2019 (the project's normal years), at 4.6 km")
    cmap, norm = share_colours()
    waters, facts = z.waters(), {}
    for ax, (name, months) in zip(p.axes, Z.SEASONS.items()):
        f, n = Z.frequency(z.ds, months)
        f = np.where(n >= H.MIN_CLIM, f, np.nan)
        p.map(ax, f, cmap, norm, name, waters, z.lat, z.lon)
        s = z.study() & np.isfinite(f)
        facts[name] = {m: float(np.nanmean(f[:, H.sea_of(z.lon) == m][s[:, H.sea_of(z.lon) == m]])) for m in H.SEAS}
    p.key(cmap, norm, [0, 0.25, 0.5, 0.75, 1], ["never", "25%", "half the time", "75%", "always"], ("rarely hospitable", "often hospitable"),
          (("box", "white", f"seen fewer than {H.MIN_CLIM} times, or within 25 km of land"), WATERS, SPLIT))
    return {"file": p.save("zones_seasons.png", cmap).name, "share": facts}


def groups(z: Zones) -> dict:
    """The same picture for all three groups. Only picoeukaryotes passed their check; the other two are exploratory."""
    p = Page((50, 100, 0, 25), 4, 3, 1, 9, "The three groups side by side: how often the water is hospitable to each",
             "Share of 8-day periods with a view, 2012–2019. Each group is compared only with its own middle value in each sea. The square "
             "tiles of the two exploratory groups come from their model's 1° nitrate map, not from the sea.")
    cmap, norm = share_colours()
    waters = z.waters()
    cube = group_frequency(z)
    heads = {"peuk": "Picoeukaryotes (passed its ship check)", "syn": r"$\it{Synechococcus}$ (exploratory)",
             "pro": r"$\it{Prochlorococcus}$ (exploratory)"}
    for i, ax in enumerate(p.axes):
        season, g = list(Z.SEASONS)[i // 3], list(heads)[i % 3]
        p.map(ax, cube[g][i // 3], cmap, norm, f"{heads[g]}, {season.split(' (')[0].lower()}", waters, z.lat, z.lon)
    p.key(cmap, norm, [0, 0.25, 0.5, 0.75, 1], ["never", "25%", "half the time", "75%", "always"], ("rarely hospitable", "often hospitable"),
          (("box", "white", f"seen fewer than {H.MIN_CLIM} times, or within 25 km of land"), WATERS, SPLIT))
    s = z.study()
    alike = {g: float(np.nanmean([np.corrcoef(*(cube[k][q][s & np.isfinite(cube[g][q]) & np.isfinite(cube["peuk"][q])]
                                                for k in (g, "peuk")))[0, 1] for q in range(4)])) for g in ("syn", "pro")}
    return {"file": p.save("zones_groups.png", cmap).name, "pattern_r_with_picoeukaryotes": alike}


def group_frequency(z: Zones) -> dict:
    """{group: (season, lat, lon)} share of normal-year periods above the group's own median, sea by sea. Cached."""
    out = FACTS.parent / "group_frequency.npz"
    if out.exists():
        with np.load(out) as f:
            return {k: f[k] for k in f.files}
    base = H.baseline_mask(z.starts)
    row = {}
    for g in ("syn", "pro"):
        v, lat, lon = H.load_record(z.cfg, f"{g}_nosst", z.starts)
        cells = H.study_cells(lat, lon, np.isfinite(v).any(axis=0), z.points)
        row[g] = Z.threshold_row(z.lon, H.thresholds(v, cells, lon, base))[None, :]
    yes, seen = ({g: np.zeros((4, z.lat.size, z.lon.size), np.int32) for g in row} for _ in range(2))
    season_of = {m: i for i, months in enumerate(Z.SEASONS.values()) for m in months}
    folder = z.cfg.path("products") / "reconstruction" / "snpp_route_d" / "8D"
    for t in z.starts[base]:
        f = folder / f"recon_d_{t:%Y%m%d}.nc"
        if not f.exists():
            continue
        with xr.open_dataset(f) as ds:
            for g in row:
                x = np.where(ds[f"{g}_reliable"].values[0] == 1, ds[f"{g}_nosst"].values[0], np.nan)
                yes[g][season_of[t.month]] += x > row[g]
                seen[g][season_of[t.month]] += np.isfinite(x)
    with np.errstate(invalid="ignore", divide="ignore"):
        cube = {g: np.where(seen[g] >= H.MIN_CLIM, yes[g] / seen[g], np.nan).astype(np.float32) for g in row}
    peuk = [Z.frequency(z.ds, months) for months in Z.SEASONS.values()]
    cube["peuk"] = np.stack([np.where(n >= H.MIN_CLIM, f, np.nan) for f, n in peuk]).astype(np.float32)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, **cube)
    return cube


# ---------------------------------------------------------------- 2. one year, month by month

def year(z: Zones, y: int | None = None) -> dict:
    """The twelve months of the last complete year."""
    y = y or max(v for v in set(z.time.year) if (z.time.year == v).sum() >= 45)
    p = Page((50, 100, 0, 25), 4, 3, 1, 9, f"Hospitable water month by month, {y}",
             "Average of the picoeukaryote relative index in each month, against each sea's threshold, at 4.6 km")
    cmap, norm = margin_colours()
    waters, facts = z.waters(), []
    for m, ax in enumerate(p.axes, 1):
        g = z.mean_margin(z.starts[(z.starts.year == y) & (z.starts.month == m)])
        p.map(ax, g, cmap, norm, f"{pd.Timestamp(y, m, 1):%B}", waters, z.lat, z.lon)
        s = z.study() & np.isfinite(g)
        facts.append(float((g[s] > 0).mean()) if s.any() else np.nan)
    p.key(cmap, norm, *MARGIN_TICKS, ("not hospitable", "hospitable"), (NO_VIEW, WATERS, SPLIT))
    return {"file": p.save("zones_year.png", cmap).name, "year": int(y), "share_by_month": facts}


# ---------------------------------------------------------------- 3. the newest map

def latest(z: Zones) -> dict:
    """The newest 8-day period in which at least 60% of the study waters could be seen."""
    s = z.study()
    for t in z.time[::-1]:
        m = z.margin(t)
        seen = float(np.isfinite(m[s]).mean())
        if seen >= SEEN:
            break
    p = Page((50, 100, 0, 25), 1, 1, 3, 15, f"Hospitable water for picoeukaryotes, {z.span(t)}",
             "Colour: how far the relative index lies above or below its sea's threshold, in standard deviations (SD). One pixel is 4.6 km.",
             named=False)
    cmap, norm = margin_colours()
    p.map(p.axes[0], m, cmap, norm, "", z.waters(), z.lat, z.lon)
    p.key(cmap, norm, *MARGIN_TICKS, ("not hospitable", "hospitable"), (NO_VIEW, WATERS, SPLIT))
    return {"file": p.save("zones_latest.png", cmap).name, "start": f"{t:%Y-%m-%d}", "span": z.span(t), "seen": seen,
            "share": float((m[s & np.isfinite(m)] > 0).mean())}


# ---------------------------------------------------------------- 4. a cyclone in each sea

def _view(track: pd.DataFrame, pad: float = 2.6, least: tuple[float, float] = (18.0, 15.0)) -> tuple[float, float, float, float]:
    """A box around the track, inside the study box, at least `least` degrees wide and high."""
    out = []
    for v, lo, hi, need in ((track["lon"], 50.0, 100.0, least[0]), (track["lat"], 0.0, 25.0, least[1])):
        a, b = v.min() - pad, v.max() + pad
        grow = max(0.0, need - (b - a)) / 2
        a, b = a - grow, b + grow
        a, b = (lo, b + lo - a) if a < lo else (a - (b - hi), hi) if b > hi else (a, b)
        out += [np.floor(max(a, lo)), np.ceil(min(b, hi))]
    return tuple(out)


def pick_cyclone(z: Zones, sea: str) -> dict:
    """The strongest storm of 2012-2026 whose 150 km track was at least 60% visible before and after it."""
    pts = z.points
    top = pts.loc[pts.groupby("sid")["wind"].idxmax()]
    top = top[H.sea_of(top["lon"]) == sea].sort_values(["wind", "d0"], ascending=[False, True])
    la, lo = np.meshgrid(z.lat, z.lon, indexing="ij")
    passed = []
    for r in top.itertuples():
        g = pts[pts["sid"] == r.sid]
        before, _, _ = storms.pre_post(z.starts, z.ends, g["d0"].min())
        _, after, _ = storms.pre_post(z.starts, z.ends, g["d0"].max())
        if before < 0 or after < 0:
            continue
        near = z.study() & H.near_any(la, lo, g["lat"], g["lon"], H.R_KM).reshape(la.shape)
        a, b = z.margin(z.starts[before]), z.margin(z.starts[after])
        seen = [float(np.isfinite(x[near]).mean()) if near.any() else 0.0 for x in (a, b)]
        if min(seen) >= SEEN:
            both = near & np.isfinite(a) & np.isfinite(b)
            return {"sid": r.sid, "name": _storm(r.name), "wind_kt": float(r.wind), "peak": f"{r.time:%Y-%m-%d}", "sea": sea,
                    "before": z.starts[before], "after": z.starts[after], "seen": seen, "near": near, "a": a, "b": b,
                    "share": [float((x[both] > 0).mean()) for x in (a, b)], "compared": float(both.sum() / near.sum()),
                    "usual": [z.usual(z.starts[i], both) for i in (before, after)], "passed_over": passed}
        passed.append([_storm(r.name), float(r.wind), *seen])
    raise ValueError(f"no storm in the {sea} meets the rule")


def _storm(name: str) -> str:
    return name.split(":")[-1].title()


def cyclone(z: Zones, sea: str, name: str) -> dict:
    e = pick_cyclone(z, sea)
    fixes = storms.all_fixes(z.cfg)
    track = fixes[fixes["sid"] == e["sid"]].sort_values("time")
    pts = z.points[z.points["sid"] == e["sid"]]
    box = _view(pts)
    k = max(3, int(np.ceil(3600 / 2 / (24 * (box[1] - box[0])))))
    p = Page(box, 1, 2, k, 15, f"Cyclone {e['name']}, {sea}, {pd.Timestamp(e['peak']):%B %Y}",
             f"Hospitable water before and after the cyclone (peak wind {e['wind_kt']:.0f} knots), at 4.6 km", step=5)
    cmap, norm = margin_colours()
    for ax, m, start, word in ((p.axes[0], e["a"], e["before"], "Before"), (p.axes[1], e["b"], e["after"], "After")):
        p.map(ax, m, cmap, norm, f"{word}: {z.span(start)}", None, z.lat, z.lon)
        ax.contour(z.lon, z.lat, _corridor(z, pts), levels=[0.5], colors=INK, linewidths=1.0, zorder=6)
        ax.plot(track["lon"], track["lat"], color="white", lw=5, zorder=7, solid_capstyle="round")
        ax.plot(track["lon"], track["lat"], color=INK, lw=2.4, zorder=8, solid_capstyle="round")
        peak = pts.loc[pts["wind"].idxmax()]
        ax.plot(peak["lon"], peak["lat"], "o", ms=9, mfc="white", mec=INK, mew=2, zorder=9)
    p.key(cmap, norm, *MARGIN_TICKS, ("not hospitable", "hospitable"),
          (NO_VIEW, ("line", INK, "the cyclone's track (ring: strongest wind)"), ("thin", INK, "150 km either side of the track")))
    out = {k: v for k, v in e.items() if k not in ("near", "a", "b")}
    return out | {"file": p.save(f"zones_cyclone_{name}.png", cmap).name, "before": f"{e['before']:%Y-%m-%d}", "after": f"{e['after']:%Y-%m-%d}",
                  "spans": [z.span(e["before"]), z.span(e["after"])]}


def _corridor(z: Zones, pts: pd.DataFrame) -> np.ndarray:
    la, lo = np.meshgrid(z.lat, z.lon, indexing="ij")
    return H.near_any(la, lo, pts["lat"], pts["lon"], H.R_KM).reshape(la.shape).astype(float)


# ---------------------------------------------------------------- 5. a heatwave in each sea

def heatwave_share(z: Zones) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(share of days in a heatwave per period and 0.25° cell, lat, lon)."""
    with xr.open_dataset(z.cfg.path("interim") / "climate" / "heatwave_cells_8D.nc") as ds:
        return H.on_calendar(ds["heatwave_fraction"].values, ds["time"].values, z.starts), ds["lat"].values, ds["lon"].values


def pick_heatwave(z: Zones, sea: str, hw: np.ndarray, lat, lon) -> dict:
    """The period with the largest heatwave area among those with 60% of the sea's study waters visible, and the same
    weeks of the nearest year with under 10% heatwave area (the earlier year if two are as near)."""
    v, _, _ = H.load_record(z.cfg, "peuk_nosst", z.starts)
    cells = H.study_cells(lat, lon, np.isfinite(v).any(axis=0), z.points) & (H.sea_of(lon) == sea)
    with np.errstate(invalid="ignore"):
        area = np.nanmean(hw[:, cells] >= storms.HOT, axis=1)
    here = z.study() & (H.sea_of(z.lon) == sea)
    seen = np.isfinite(v[:, cells]).mean(axis=1)
    order = [i for i in np.argsort(-area, kind="stable") if seen[i] >= SEEN]
    hot = order[0]
    slot = (z.starts.dayofyear - 1) // 8
    same = [i for i in np.flatnonzero((slot == slot[hot]) & (area < QUIET)) if z.starts[i] in z.where]
    calm = min(same, key=lambda i: (abs(z.starts[i].year - z.starts[hot].year), z.starts[i].year))
    a, b = z.margin(z.starts[hot]), z.margin(z.starts[calm])
    both = here & np.isfinite(a) & np.isfinite(b)
    return {"sea": sea, "hot": z.starts[hot], "calm": z.starts[calm], "area": [float(area[hot]), float(area[calm])],
            "seen": [float(seen[hot]), float(seen[calm])], "a": a, "b": b, "i": hot,
            "share": [float((x[both] > 0).mean()) for x in (a, b)], "compared": float(both.sum() / here.sum()),
            "usual": z.usual(z.starts[hot], both)}


def heatwave(z: Zones, sea: str, name: str) -> dict:
    hw, lat, lon = heatwave_share(z)
    e = pick_heatwave(z, sea, hw, lat, lon)
    box = (50, storms.SPLIT_LON, 4, 25) if sea == H.SEAS[0] else (storms.SPLIT_LON, 100, 4, 25)
    k = max(3, int(np.ceil(3600 / 2 / (24 * (box[1] - box[0])))))
    p = Page(box, 1, 2, k, 15, f"The largest heatwave with a clear view, {sea}",
             "Hospitable water during the heatwave and in the same weeks of the nearest year without one, at 4.6 km", step=5)
    cmap, norm = margin_colours()
    waters = z.waters()
    for ax, m, start, word, share in ((p.axes[0], e["b"], e["calm"], "No heatwave", e["area"][1]),
                                      (p.axes[1], e["a"], e["hot"], "Heatwave", e["area"][0])):
        p.map(ax, m, cmap, norm, f"{word}: {z.span(start)} ({100 * share:.0f}% of the study waters hot)", waters, z.lat, z.lon)
    p.key(cmap, norm, *MARGIN_TICKS, ("not hospitable", "hospitable"), (NO_VIEW, WATERS))
    out = {k: v for k, v in e.items() if k not in ("a", "b", "i")}
    return out | {"file": p.save(f"zones_heatwave_{name}.png", cmap).name, "hot": f"{e['hot']:%Y-%m-%d}", "calm": f"{e['calm']:%Y-%m-%d}",
                  "spans": [z.span(e["hot"]), z.span(e["calm"])]}


# ---------------------------------------------------------------- 6. the forecast beside what came

def pick_forecast(lead: int = 1) -> tuple[int, dict, xr.Dataset]:
    """The test period whose share right is closest to the average over all test periods with a view."""
    with xr.open_dataset(H.OUT / f"forecast_maps_h{lead}.nc") as f:
        ds = f.load()
    p, y = ds["probability"].values, ds["observed"].values
    ok = np.isfinite(p) & np.isfinite(y)
    n = ok.sum(axis=(1, 2))
    right = np.where(ok, (p >= 0.5) == (y > 0.5), False).sum(axis=(1, 2)) / np.maximum(n, 1)
    use = n >= SEEN * np.isfinite(p).any(axis=0).sum()                          # clear enough to look at
    mean = float((right * n).sum() / n.sum())
    i = min(np.flatnonzero(use), key=lambda j: abs(right[j] - mean))
    return int(i), {"right": float(right[i]), "average": mean, "start": pd.Timestamp(ds["time"].values[i])}, ds


def forecast(z: Zones, lead: int = 1) -> dict:
    from matplotlib.colors import ListedColormap, Normalize

    i, e, ds = pick_forecast(lead)
    lat, lon = ds["lat"].values[::-1], ds["lon"].values
    prob, seen = ds["probability"].values[i][::-1], ds["observed"].values[i][::-1]
    m = np.where(z.study(), z.margin(e["start"]), np.nan)
    p = Page((50, 100, 5, 25), 3, 1, 3, 15, f"A forecast of typical quality, {z.span(e['start'])}",
             f"Made {8 * lead} days ahead; right in {100 * e['right']:.0f}% of the cells (average of all test periods: {100 * e['average']:.0f}%)")
    cmap, norm = share_colours()
    p.map(p.axes[0], prob, cmap, norm, "Forecast: chance that the water will be hospitable (0.25° cells)", None, lat, lon)
    zone = ListedColormap([TAKE, GIVE])
    p.map(p.axes[1], np.where(np.isfinite(m), m > 0, np.nan), zone, Normalize(0, 1), "What the satellite then saw (4.6 km)", None, z.lat, z.lon)
    ok = np.where(np.isfinite(prob) & np.isfinite(seen), (prob >= 0.5) == (seen > 0.5), np.nan)
    p.map(p.axes[2], ok, ListedColormap([WRONG, RIGHT]), Normalize(0, 1), "Where the forecast was wrong (black)", None, lat, lon)
    p.key(cmap, norm, [0, 0.25, 0.5, 0.75, 1], ["0%", "25%", "50%", "75%", "100%"], ("not hospitable", "hospitable"),
          (("box", "white", "no view, or outside the study waters"), ("box", WRONG, "forecast wrong"), ("box", RIGHT, "forecast right")))
    return {"file": p.save("zones_forecast.png", cmap).name, "start": f"{e['start']:%Y-%m-%d}", "span": z.span(e["start"]),
            "right": e["right"], "average": e["average"], "lead_days": 8 * lead}


# ---------------------------------------------------------------- 7. how much detail the 4.6 km adds

def detail(z: Zones, start: str, box: tuple[float, float, float, float] = (56, 74, 12, 25)) -> dict:
    """The same period and place at 0.25° (as the results use it) and at 4.6 km."""
    from picopast.climate_maps import CELL, coarsen

    m = z.margin(start)
    c = coarsen(np.nan_to_num(m), np.isfinite(m))
    c = np.repeat(np.repeat(c, CELL, 0), CELL, 1)
    k = max(3, int(np.ceil(3600 / 2 / (24 * (box[1] - box[0])))))
    p = Page(box, 1, 2, k, 15, "What the finer maps add", f"The same water in the same days, {z.span(start)}", step=5)
    cmap, norm = margin_colours()
    p.map(p.axes[0], c, cmap, norm, "0.25° cells (about 28 km), used for every result", None, z.lat, z.lon)
    p.map(p.axes[1], m, cmap, norm, "Satellite pixels (4.6 km), used for the maps", None, z.lat, z.lon)
    p.key(cmap, norm, *MARGIN_TICKS, ("not hospitable", "hospitable"), (NO_VIEW,))
    return {"file": p.save("zones_detail.png", cmap).name, "start": start, "span": z.span(start)}


# ---------------------------------------------------------------- everything

SHORT = {H.SEAS[0]: "arabian_sea", H.SEAS[1]: "bay_of_bengal"}


def run(cfg: Config) -> dict:
    z = Zones(cfg)
    res: dict = {"agreement": Z.agreement_with_cells(cfg, z.ds), "seasons": seasons(z), "groups": groups(z), "year": year(z), "latest": latest(z),
                 "cyclones": [cyclone(z, s, SHORT[s]) for s in H.SEAS], "heatwaves": [heatwave(z, s, SHORT[s]) for s in H.SEAS],
                 "forecast": forecast(z)}
    res["detail"] = detail(z, res["heatwaves"][0]["calm"])
    FACTS.parent.mkdir(parents=True, exist_ok=True)
    FACTS.write_text(json.dumps(res, indent=1, default=str))
    return res


def _p(x: float) -> str:
    return f"{100 * x:.0f}%"


def _change(e: dict) -> str:
    a, b = e["share"]
    word = "from" if abs(a - b) >= 0.005 else "stayed at"
    return f"{word} {_p(a)} to {_p(b)}" if word == "from" else f"{word} {_p(a)}"


def report(res: dict) -> Path:
    from PIL import Image

    def figure(name: str, words: str) -> list[str]:
        with Image.open(HD / name) as im:
            size = f"{im.width:,} × {im.height:,} pixels"
        return ["", f"![{words}](figures/hd/{name})", "", f"*{size}*", ""]

    ag, se, yr, new, fc = (res[k] for k in ("agreement", "seasons", "year", "latest", "forecast"))
    a, b = H.SEAS
    share = se["share"]
    best = max(share, key=lambda k: np.mean(list(share[k].values())))
    worst = min(share, key=lambda k: np.mean(list(share[k].values())))
    month = [f"{m:%B}" for m in pd.date_range("2025-01-01", periods=12, freq="MS")]
    by = yr["share_by_month"]
    top, low = int(np.nanargmax(by)), int(np.nanargmin(by))
    L = ["# Hospitable water in high definition", "",
         f"Generated {date.today().isoformat()} by `picopast zone-maps`. Rules: `docs/accuracy_preregistration.md`, Part F. The "
         "maps are for looking at; no test reads them.", "",
         "**What is drawn.** Water is *hospitable* when the picoeukaryote relative index is above the middle value of its sea in "
         "the normal years 2012–2019. That definition has not changed. What is new is the detail: one point on the map is now "
         "one satellite pixel (4.6 km) and no longer a 28 km cell. The two versions put the same water on the same side in all but "
         f"{round((1 - ag['cells_same']) * ag['cell_periods']):,} of {ag['cell_periods']:,} cases (every fifth 8-day period, 2012–2026).", "",
         "**In short**", "",
         f"- The season decides most: {_p(share[best][a])} of the Arabian Sea's study waters and {_p(share[best][b])} of the Bay of "
         f"Bengal's are hospitable in {best.split(' (')[0].lower()}, against {_p(share[worst][a])} and {_p(share[worst][b])} in the "
         f"{worst.split(' (')[0].lower()} months.",
         *(f"- Cyclone {e['name']} ({e['sea']}, {pd.Timestamp(e['peak']):%B %Y}): within 150 km of the track the hospitable share went "
           f"{_change(e)}. In normal years the same water goes from {_p(e['usual'][0])} to {_p(e['usual'][1])} in those weeks."
           for e in res["cyclones"]),
         *(f"- Largest heatwave with a clear view, {e['sea']} ({e['spans'][0]}): {_p(e['share'][0])} hospitable, against "
           f"{_p(e['share'][1])} in the same water in {e['spans'][1]} and {_p(e['usual'])} in normal years."
           for e in res["heatwaves"]),
         "", "These are single events, picked by a rule written before the maps were drawn. The averages over all events, with their "
         "uncertainty, are in `habitat_comparison.md`; one map proves nothing about cause.",
         "", "## The normal state, season by season", *figure(se["file"], "Share of time hospitable by season"),
         "| Season | " + " | ".join(H.SEAS) + " |", "| --- | --- | --- |",
         *(f"| {k} | {_p(v[a])} | {_p(v[b])} |" for k, v in share.items()), "",
         "Average share of time hospitable over the study waters. In July and August cloud hides most of the northern Arabian Sea, so "
         "that number stands for its southern part only.", "",
         f"## Month by month, {yr['year']}", *figure(yr["file"], "Hospitable water in each month"),
         f"{yr['year']} is the last complete year. Most hospitable water: {month[top]} ({_p(by[top])} of the study waters seen); least: "
         f"{month[low]} ({_p(by[low])}).", "",
         "## The newest clear map", *figure(new["file"], "Newest map"),
         f"The newest 8-day period in which at least {_p(SEEN)} of the study waters could be seen: {new['span']} ({_p(new['seen'])} seen, "
         f"{_p(new['share'])} of that hospitable).", ""]
    for e in res["cyclones"]:
        over = "; ".join(f"{n} ({w:.0f} knots, {_p(x)} and {_p(y)} visible)" for n, w, x, y in e["passed_over"])
        L += [f"## Cyclone {e['name']}, {e['sea']}", *figure(e["file"], f"Before and after {e['name']}"),
              f"Picked by rule: the strongest storm of 2012–2026 in this sea (peak wind {e['wind_kt']:.0f} knots) with at least {_p(SEEN)} "
              f"of the water within 150 km of its track visible before and after." + (f" Passed over: {over}." if over else ""), "",
              f"Hospitable share there: {_change(e)}, counting only water seen both times ({_p(e['compared'])} of it). Normal years: "
              f"{_p(e['usual'][0])} to {_p(e['usual'][1])}.", ""]
    for e in res["heatwaves"]:
        gap = e["share"][0] - e["share"][1]
        L += [f"## The largest heatwave with a clear view, {e['sea']}", *figure(e["file"], f"Heatwave, {e['sea']}"),
              f"Picked by rule: the 8-day period with the largest heatwave area ({_p(e['area'][0])} of the study waters) among those at "
              f"least {_p(SEEN)} visible, beside the same weeks of the nearest year with under {_p(QUIET)}.", "",
              f"Hospitable share in water seen both times ({_p(e['compared'])} of it): {_p(e['share'][0])} in the heatwave, "
              f"{_p(e['share'][1])} without, {_p(e['usual'])} in normal years."
              + (" The two years do not differ here. It stays in the report because the rule picked it." if abs(gap) < 0.05 else ""), ""]
    L += ["## A forecast and what came", *figure(fc["file"], "Forecast and outcome"),
          f"Made {fc['lead_days']} days ahead for {fc['span']}. Picked by rule: the test period whose share right ({100 * fc['right']:.1f}%) is "
          f"closest to the average ({100 * fc['average']:.1f}%), among periods at least {_p(SEEN)} visible. The forecast exists only in 0.25° "
          "cells. Its mistakes sit along the edges of the zones, where the index is close to the threshold.", "",
          "## What the finer maps add", *figure(res["detail"]["file"], "0.25 degree and 4.6 km"),
          "Eddies, filaments and the real shape of the cloud gaps. The results still use the 0.25° cells: they average 36 pixels, which "
          "removes noise, and every test was fixed on them.", "",
          "## All three groups (two of them exploratory)", *figure(res["groups"]["file"], "Three groups by season"),
          "Only the picoeukaryote index passed its check against ship counts (1993–2005, mostly the Arabian Sea; newer counts from the east "
          "did not support it, see `ship_checks_new.md`). *Synechococcus* follows a similar pattern, "
          "*Prochlorococcus* mostly the opposite one: it does best in the clear, food-poor water.", "",
          "**Do not read the fine detail of the two right-hand columns.** The square tiles are not in the sea: the model behind these two "
          "groups uses a nitrate map with 1° squares.", "",
          "## The data behind the maps", "",
          "`data/products/zones_4km/zones_peuk_snpp.nc` (about 300 MB, made by `picopast zone-hd` in ten minutes; not in git). It opens in "
          "QGIS, Panoply or xarray and holds, for every 8-day period of 2012–2026: `index` (the relative index, in standard deviations) "
          "and `hospitable` (1 yes, 0 no, empty where there was no view).", "",
          "## Limits", "",
          "- An 8-day map is put together from several passes; its pixels are not all from the same day.",
          "- White is \"not seen\". It says nothing about the water.",
          "- The index comes from ocean colour through a model. It ranks water; it does not count cells.",
          "- The step at 77.5°E is ours: each sea is compared with its own middle value.",
          "- The bright rings around the Maldives may be real (islands do feed the water around them) or the sea floor showing "
          "through shallow water. We did not test which.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
