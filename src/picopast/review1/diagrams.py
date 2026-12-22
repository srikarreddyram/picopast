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
KIND_LABEL = {"source": "external open data source", "process": "processing module (Python)",
              "store": "file store (netCDF / Parquet / JSON)", "ui": "user interface", "doc": "rule or report document"}


def _box(ax, x, y, w, h, text, kind, fs=9):
    fill, edge, style = STYLE[kind]
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=style, fc=fill, ec=edge,
                                lw=2.6 if kind == "ui" else 1.2, ls="--" if kind == "doc" else "-"))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, wrap=True)


def _arrow(ax, a, b, dashed=False, text=None):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=12, lw=1.1, color="black",
                                 ls=(0, (4, 3)) if dashed else "-", shrinkA=2, shrinkB=2))
    if text:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.12, text, ha="center", fontsize=7.5, style="italic")


def _legend(ax, kinds, extra=True, loc="lower center", dashed=True):
    handles = [Patch(fc=STYLE[k][0], ec="black", ls="--" if k == "doc" else "-", lw=2.6 if k == "ui" else 1.0,
                     label=KIND_LABEL[k]) for k in kinds]
    if extra:
        handles += [Line2D([0], [0], color="black", lw=1.1, label="data flow")]
        if dashed:
            handles += [Line2D([0], [0], color="black", lw=1.1, ls=(0, (4, 3)), label="rules / configuration")]
    ax.legend(handles=handles, loc=loc, ncol=4, fontsize=8, frameon=True, edgecolor="black",
              bbox_to_anchor=(0.5, -0.02))


def hld(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(13, 7.2))
    ax.set_xlim(0, 13)
    ax.set_ylim(-0.6, 7.2)
    ax.axis("off")
    srcs = [("NASA OB.DAAC\nVIIRS SNPP, NOAA-20, PACE", 6.4), ("NOAA PSL\nOISST v2.1, DMI, ONI", 5.2),
            ("IBTrACS\nstorm tracks", 4.0), ("Argo GDAC\nprofiles", 2.8)]
    for t, y in srcs:
        _box(ax, 1.2, y, 2.0, 0.8, t, "source", 8.5)
        _arrow(ax, (2.2, y), (3.1, 4.6))
    _box(ax, 4.0, 4.6, 1.8, 1.0, "Ingest\nbox-only chunk reads,\nretries, no credentials\nin the repository", "process", 8)
    _box(ax, 4.0, 2.6, 1.8, 0.8, "Raw store\ndata/raw (netCDF)", "store", 8.5)
    _arrow(ax, (4.0, 4.1), (4.0, 3.0))
    _box(ax, 6.4, 5.6, 2.0, 0.9, "Gridding and\nbaseline climatology\n(2012-2019 only)", "process", 8)
    _box(ax, 6.4, 4.2, 2.0, 0.9, "Stress index\ndemand, supply, squeeze;\nregime thresholds", "process", 8)
    _box(ax, 6.4, 2.8, 2.0, 0.9, "Storm analysis\npre-registered tests,\ncloud-bias check", "process", 8)
    _box(ax, 6.4, 1.4, 2.0, 0.9, "Prediction model\nheld-out storms, gate,\nSHAP", "process", 8)
    _arrow(ax, (4.9, 2.6), (5.4, 5.6))
    for y0, y1 in ((5.15, 4.65), (3.75, 3.25), (2.35, 1.85)):
        _arrow(ax, (6.4, y0), (6.4, y1))
    _box(ax, 9.0, 4.9, 2.0, 0.9, "Results store\ndata/interim (JSON,\nParquet, netCDF)", "store", 8)
    for y in (5.6, 4.2, 2.8, 1.4):
        _arrow(ax, (7.4, y), (8.0, 4.9))
    _box(ax, 9.0, 3.2, 2.0, 0.8, "Reports and headline\ntable (Markdown)", "doc", 8)
    _arrow(ax, (9.0, 4.45), (9.0, 3.6))
    _box(ax, 9.0, 1.6, 2.0, 0.9, "Explorer data builder\ncompact files for\nthe laptop", "process", 8)
    _arrow(ax, (9.6, 4.45), (9.6, 2.05))
    _box(ax, 11.7, 1.6, 2.0, 0.9, "Storm Explorer\n(Streamlit, local)\npicopast serve", "ui", 8.5)
    _arrow(ax, (10.0, 1.6), (10.7, 1.6))
    _box(ax, 11.7, 3.2, 1.6, 0.7, "User\n(browser)", "source", 8.5)
    _arrow(ax, (11.7, 2.05), (11.7, 2.85))
    _box(ax, 6.4, 6.75, 4.6, 0.6, "config/picopast.yaml and dated pre-registrations in docs/", "doc", 8.5)
    _arrow(ax, (6.4, 6.45), (6.4, 6.05), dashed=True)
    ax.set_title("High-level design: layered offline pipeline feeding a local single-user web app", fontsize=12)
    _legend(ax, ["source", "process", "store", "ui", "doc"])
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return path


def lld(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(13, 7.8))
    ax.set_xlim(0, 13)
    ax.set_ylim(-1.6, 7.8)
    ax.axis("off")
    rows = [
        (7.0, [("ingest.earthdata\nfetch(product, start, end)", "process"), ("data/raw/viirs_snpp_*\n*.box.nc", "store")]),
        (5.6, [("stress.build_cube()\ncoarsen 4 km -> 0.25°", "process"), ("stress/cube.nc\n(period, lat, lon)", "store"),
               ("stress.anomalies()\nclimatology(): baseline only", "process")]),
        (4.2, [("stress.run()\ndisc_means, thresholds,\nclassify", "process"), ("index_results.json\nmaps.nc", "store"),
               ("stress.report()", "process")]),
        (2.8, [("stress_storms.build()\nwindows, state, control", "process"), ("stress/points.parquet", "store"),
               ("stress_storms.analyse()\ndiff_test, h3, holm", "process")]),
        (1.4, [("stress_model.run()\ntemporal, grouped, gate", "process"), ("model_results.json\nloso_predictions.parquet", "store"),
               ("explorer.storm_data.build()", "process")]),
        (0.0, [("data/products/storm_explorer\npoints, tracks, fields, meta", "store"), ("explorer.StormData\n(cached loader)", "process"),
               ("explorer.home / storm_app\n(Streamlit views)", "ui")]),
    ]
    xs = [1.9, 5.6, 9.3]
    for y, items in rows:
        for (t, k), x in zip(items, xs):
            _box(ax, x, y, 3.0, 0.9, t, k, 8.5)
        for i in range(len(items) - 1):
            _arrow(ax, (xs[i] + 1.5, y), (xs[i + 1] - 1.5, y))
    for (ya, xa), (yb, xb) in [((7.0, 5.6), (5.6, 1.9)), ((5.6, 9.3), (4.2, 1.9)), ((4.2, 5.6), (2.8, 1.9)),
                               ((2.8, 5.6), (1.4, 1.9)), ((1.4, 9.3), (0.0, 1.9))]:
        _arrow(ax, (xa, ya - 0.45), (xb, yb + 0.45))
    _box(ax, 12.0, 4.2, 1.6, 1.6, "docs/reports/\nstress_index.md\nstress_storms.md\nstress_model.md\ncloud_bias.md", "doc", 7.5)
    _arrow(ax, (10.8, 4.2), (11.2, 4.2))
    _arrow(ax, (10.8, 2.8), (11.2, 3.6))
    ax.set_title("Low-level design: modules, functions and the files between them (WP2-WP4, WP8)", fontsize=12)
    _legend(ax, ["process", "store", "ui", "doc"], extra=True, dashed=False)
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return path


def sequence(path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.set_xlim(-0.2, 12)
    ax.set_ylim(0, 6.4)
    ax.axis("off")
    lanes = [("User", 1.0, "source"), ("home.py", 3.4, "ui"), ("storm_app.py", 5.8, "ui"),
             ("StormData (cached)", 8.2, "process"), ("files on disk", 10.6, "store")]
    for name, x, k in lanes:
        _box(ax, x, 5.9, 2.0, 0.6, name, k, 9)
        ax.plot([x, x], [0.3, 5.6], color="black", lw=0.8, ls=":")
    steps = [(1.0, 3.4, "opens http://localhost:8501"), (3.4, 5.8, "runs the selected view"),
             (5.8, 8.2, "first run: load data"), (8.2, 10.6, "read points, tracks, fields, meta"),
             (5.8, 1.0, "storm list, maps, stress plane"), (1.0, 5.8, "selects storm / variable"),
             (5.8, 8.2, "field(sid, phase, var)  (no disk read)"), (5.8, 1.0, "updated maps, model, groups")]
    y = 5.2
    for a, b, t in steps:
        _arrow(ax, (a, y), (b, y), dashed=b < a)
        ax.text((a + b) / 2, y + 0.1, t, ha="center", fontsize=8.5)
        y -= 0.6
    handles = [Line2D([0], [0], color="black", lw=1.1, label="request / call"),
               Line2D([0], [0], color="black", lw=1.1, ls=(0, (4, 3)), label="response / rendered output"),
               Line2D([0], [0], color="black", lw=0.8, ls=":", label="lifeline")]
    ax.legend(handles=handles, loc="lower center", ncol=3, fontsize=8, edgecolor="black")
    ax.set_title("Sequence: a user explores one storm in the Storm Explorer", fontsize=12)
    fig.savefig(path, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return path


def all_diagrams(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    return {"hld": hld(out / "hld.png"), "lld": lld(out / "lld.png"), "sequence": sequence(out / "sequence.png")}
