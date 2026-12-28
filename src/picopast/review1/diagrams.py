"""Architecture diagrams (HLD, LLD, sequence) drawn with matplotlib: Times New Roman, black text, grey fills,
every diagram with a legend."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch  # noqa: E402

plt.rcParams.update({"font.family": "Times New Roman", "text.color": "black"})
STYLE = {  # component kind -> (fill, edge, boxstyle)
    "source": ("#ffffff", "black", "round,pad=0.02,rounding_size=0.15"),
    "process": ("#e6e6e6", "black", "square,pad=0.02"),
    "store": ("#bfbfbf", "black", "round,pad=0.02,rounding_size=0.02"),
    "ui": ("#ffffff", "black", "round,pad=0.02,rounding_size=0.3"),
    "doc": ("#f5f5f5", "black", "sawtooth,pad=0.02"),
}
KIND_LABEL = {"source": "outside the system", "process": "Python module", "store": "files", "ui": "user interface",
              "doc": "rules or documents"}


def _box(ax, x, y, w, h, text, kind, fs=12):
    """A labelled box centred on (x, y); the first line of a multi-line label is bold."""
    fill, edge, style = STYLE[kind]
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, fc=fill, ec=edge,
                                lw=2.6 if kind == "ui" else 1.2, ls="--" if kind == "doc" else "-"))
    head, _, rest = text.partition("\n")
    lines = 1 + (rest.count("\n") + 1 if rest else 0)
    step = fs * 1.22 / 72                                                         # inches, and one axis unit is one inch
    top = y + (lines - 1) * step / 2
    ax.text(x, top, head, ha="center", va="center", fontsize=fs, fontweight="bold" if rest else "normal")
    for k, line in enumerate(rest.split("\n") if rest else [], 1):
        ax.text(x, top - k * step, line, ha="center", va="center", fontsize=fs)


def _arrow(ax, a, b, dashed=False):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=13, lw=1.2, color="black",
                                 ls=(0, (4, 3)) if dashed else "-", shrinkA=1, shrinkB=1))


def _legend(ax, kinds, rules=True):
    handles = [Patch(fc=STYLE[k][0], ec="black", ls="--" if k == "doc" else "-", lw=2.6 if k == "ui" else 1.0,
                     label=KIND_LABEL[k]) for k in kinds]
    handles += [Line2D([0], [0], color="black", lw=1.2, label="data flow")]
    if rules:
        handles += [Line2D([0], [0], color="black", lw=1.2, ls=(0, (4, 3)), label="rules")]
    ax.legend(handles=handles, loc="lower center", ncol=len(handles), fontsize=10.5, frameon=False, bbox_to_anchor=(0.5, -0.005),
              handlelength=1.7, columnspacing=1.3, handletextpad=0.5)


def _canvas(w: float, h: float):
    """Axes on which one unit is one inch."""
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def _save(fig, path: Path) -> Path:
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    return path


def hld(path: Path) -> Path:
    fig, ax = _canvas(13, 6.1)
    # sources -> ingest -> raw files
    sources = ["NASA OB.DAAC\nPACE and VIIRS ocean colour", "NOAA\nOISST sea temperature", "IBTrACS\ncyclone tracks",
               "Copernicus Marine\nARMOR3D water column", "Argo floats\nand counts made on ships"]
    for t, y in zip(sources, (5.05, 4.13, 3.21, 2.29, 1.37)):
        _box(ax, 1.3, y, 2.36, 0.68, t, "source")
        _arrow(ax, (2.5, y), (3.02, 4.1 + (y - 3.21) * 0.32))
    _box(ax, 4.0, 4.1, 1.9, 1.66, "Ingest\nreads only our box\nof ocean; retries;\nlogins stay outside\nthe repository", "process")
    _box(ax, 4.0, 2.0, 1.9, 0.72, "Raw files\ndata/raw", "store")
    _arrow(ax, (4.0, 3.27), (4.0, 2.37))
    # analysis modules
    modules = [("The record\nthree groups from PACE, ship\ncheck, one carried back to 2012", 4.72),
               ("Hospitable water\nwhat heatwaves take, what cyclones\ngive back, reach since 1982", 3.62),
               ("Forecast\nnext 8 days, and days 9 to 16", 2.62), ("Energy stress\nindex, storm tests, prediction", 1.72)]
    for t, y in modules:
        h = 0.90 if t.count("\n") == 2 else 0.68
        _box(ax, 6.75, y, 2.85, h, t, "process")
        _arrow(ax, (4.95, 2.0), (5.31, y))
        _arrow(ax, (8.19, y), (8.52, 3.62))
    # results -> story -> documents; results -> app
    _box(ax, 9.42, 3.62, 1.76, 0.95, "Results\ndata/interim: JSON,\nParquet, netCDF", "store")
    _box(ax, 9.42, 4.95, 1.76, 0.72, "Story\nchecked facts", "process")
    _arrow(ax, (9.42, 4.1), (9.42, 4.58))
    _box(ax, 11.8, 4.95, 2.1, 0.95, "Documents\nreports, article, deck,\npanel answers", "doc")
    _arrow(ax, (10.31, 4.95), (10.73, 4.95))
    _box(ax, 9.42, 1.95, 1.76, 0.95, "App data\nsmall files in\ndata/products", "store")
    _arrow(ax, (9.42, 3.14), (9.42, 2.44))
    _box(ax, 11.8, 2.55, 2.1, 1.15, "App\nfour views in the\nbrowser; local, offline\n(Streamlit)", "ui")
    _arrow(ax, (10.31, 1.95), (10.73, 2.4))
    _arrow(ax, (10.31, 4.7), (11.1, 3.15))
    _box(ax, 11.8, 1.15, 2.1, 0.5, "User", "source")
    _arrow(ax, (11.8, 1.96), (11.8, 1.41))
    # rules
    _box(ax, 6.75, 5.75, 5.6, 0.46, "Rules fixed first: config/picopast.yaml and dated pre-registrations", "doc")
    _arrow(ax, (6.75, 5.51), (6.75, 5.18), dashed=True)
    _legend(ax, ["source", "process", "store", "ui", "doc"])
    return _save(fig, path)


LLD_ROWS = [  # (what the row makes, [(label, kind)] from left to right)
    ("Record", [("fallback_run\ncheck_c, decision", "process"), ("reconstruct_run\nrun, choose_route", "process"),
                ("reconstruction/snpp/8D\none map per 8 days", "store"), ("climate\nsst_free_maps", "process"),
                ("cells_peuk_no_sst_snpp.nc\nthe picoeukaryote index", "store")]),
    ("Comparison", [("habitat\nload_record, zone", "process"), ("habitat_compare, _history\ntests, balance, blocks", "process"),
                    ("comparison.json\nreach_history.json", "store"), ("habitat_report\ntables and figures", "process"),
                    ("docs/reports/\nhabitat_comparison.md", "doc")]),
    ("Forecast", [("habitat_ocean\nbuild (ARMOR3D)", "process"), ("habitat_forecast\nload, run_lead, gates", "process"),
                  ("forecast.json, two models\nforecast_maps_h1, h2.nc", "store"), ("forecast_now\nstand_in, issue, score", "process"),
                  ("results/forecasts/\none file per forecast", "store")]),
    ("Energy stress", [("stress\nbuild_cube, squeeze", "process"), ("cube.nc\nfive variables, 0.25°", "store"),
                       ("stress_storms\nbuild, analyse", "process"), ("points.parquet\nstorms_results.json", "store"),
                       ("stress_model\ntemporal, gate, SHAP", "process")]),
    ("Story", [("all result files\nof the rows above", "store"), ("story\nfacts, steps, check", "process"),
               ("review1.evidence\nfacts", "process"), ("deck, article, panel\nbuild, results_docs", "process"),
               ("docs/storyline.md, README\ndocs/review1/", "doc")]),
    ("App", [("zone_data, storm_data\nbuild", "process"), ("data/products\nzone, storm, records", "store"),
             ("ZoneData, StormData\nForecasts; cached", "process"), ("zone, coming, storm_app\nand app: four views", "process"),
             ("home.py\nin the browser", "ui")])]


def lld(path: Path) -> Path:
    fig, ax = _canvas(13, 6.1)
    w, h, pitch, left = 2.06, 0.62, 0.925, 1.21
    xs = [1.31 + w / 2 + k * (w + 0.33) for k in range(5)]
    ys = [5.62 - k * pitch for k in range(len(LLD_ROWS))]
    for y, (name, items) in zip(ys, LLD_ROWS):
        ax.text(0.06, y, name, fontsize=12.5, fontweight="bold", va="center")
        for x, (t, kind) in zip(xs, items):
            _box(ax, x, y, w, h, t, kind, 11)
        for a, b in zip(xs, xs[1:]):
            _arrow(ax, (a + w / 2 + 0.02, y), (b - w / 2 - 0.02, y))
    # the record feeds the comparison and the forecast, through the gaps between the rows
    gaps = [(ys[k] + ys[k + 1]) / 2 for k in (0, 1)]
    ax.plot([xs[4], xs[4], left, left, xs[1]], [ys[0] - h / 2, gaps[0], gaps[0], gaps[1], gaps[1]], color="black", lw=1.2)
    _arrow(ax, (left, ys[1]), (xs[0] - w / 2 - 0.01, ys[1]))
    _arrow(ax, (xs[1], gaps[1]), (xs[1], ys[2] + h / 2))
    _legend(ax, ["process", "store", "ui", "doc"], rules=False)
    return _save(fig, path)


def sequence(path: Path) -> Path:
    fig, ax = _canvas(12, 5.9)
    lanes = [("User", 1.05, "source"), ("home.py", 3.45, "ui"), ("zone_app.py", 5.9, "ui"), ("ZoneData (cached)", 8.4, "process"),
             ("files on disk", 10.85, "store")]
    for name, x, k in lanes:
        _box(ax, x, 5.5, 2.0, 0.5, name, k)
        ax.plot([x, x], [0.55, 5.22], color="black", lw=0.8, ls=":")
    steps = [(1.05, 3.45, "opens http://localhost:8501"), (3.45, 5.9, "runs the opening view"), (5.9, 8.4, "first run: load"),
             (8.4, 10.85, "zones, tracks, numbers"), (5.9, 1.05, "question, answer, two maps, bars, balance"),
             (1.05, 5.9, "picks a cyclone, a date, or \"8 days on\""), (5.9, 8.4, "this period (no disk read)"),
             (5.9, 1.05, "new maps, bars and sentence")]
    y = 4.85
    for a, b, t in steps:
        _arrow(ax, (a, y), (b, y), dashed=b < a)
        ax.text((a + b) / 2, y + 0.07, t, ha="center", va="bottom", fontsize=11.5)
        y -= 0.56
    handles = [Line2D([0], [0], color="black", lw=1.2, label="request or call"),
               Line2D([0], [0], color="black", lw=1.2, ls=(0, (4, 3)), label="response shown on the page"),
               Line2D([0], [0], color="black", lw=0.8, ls=":", label="lifeline")]
    ax.legend(handles=handles, loc="lower center", ncol=3, fontsize=11, frameon=False)
    return _save(fig, path)


def all_diagrams(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    return {"hld": hld(out / "hld.png"), "lld": lld(out / "lld.png"), "sequence": sequence(out / "sequence.png")}
