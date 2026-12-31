"""Map and page for ``picopast refuges`` (rules: ``docs/accuracy_preregistration.md``, Part T)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np

from picopast.config import Config, load_config
from picopast.habitat_report import TAKE, _bare, _plt, _save, clear, num, pts
from picopast.refuges import LAST_OF_MAP, OUT

REPORT = Path("docs/reports/refuges.md")
FIGURE = "refuges.png"
REFUGE, REST, NONE, LAND = "#1baf7a", "#f6c3ab", "#e7e6e1", "#b9b7ae"
SAME = "only within the same year"
STRONG = "tested on the strongest third of heatwave water only"
WHAT = {"T1": "Loss of a place, 2012–2019 against 2020–2026 (rank correlation)", "T2": "Refuges minus the others (points)",
        "T3": "The same, among places equally often hospitable (points)"}


def load(path: Path = OUT / "refuges.json") -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def squares_map(ax, cfg: Config, corner: np.ndarray, kind: np.ndarray, colours: list[str]) -> None:
    """The 1-degree squares in the colour of their kind (0, 1, 2 ...), with the land over them."""
    from matplotlib.colors import ListedColormap

    from picopast.heatwave_end import cube_dir

    g = np.load(cube_dir(cfg) / "grid.npz")
    lat0, lon0 = corner.min(axis=0).astype(int)
    grid = np.full((corner[:, 0].max().astype(int) - lat0 + 1, corner[:, 1].max().astype(int) - lon0 + 1), np.nan)
    grid[corner[:, 0].astype(int) - lat0, corner[:, 1].astype(int) - lon0] = kind
    ax.pcolormesh(np.arange(grid.shape[1] + 1) + lon0, np.arange(grid.shape[0] + 1) + lat0, grid, cmap=ListedColormap(colours), vmin=-0.5, vmax=len(colours) - 0.5,
                  edgecolors="white", linewidth=0.4)
    ax.pcolormesh(g["lon"], g["lat"], np.where(g["ocean"], np.nan, 1.0), cmap=ListedColormap([LAND]), shading="nearest", rasterized=True)
    ax.set(xlim=(lon0, lon0 + grid.shape[1]), ylim=(lat0, lat0 + grid.shape[0]), aspect=1.04)
    ax.set_xticks(range(50, 101, 10), [f"{x}°E" for x in range(50, 101, 10)])
    ax.set_yticks(range(5, 26, 5), [f"{y}°N" for y in range(5, 26, 5)])
    ax.tick_params(length=0)


def plot(res: dict, cfg: Config) -> Path:
    """Where the refuges are, and what heatwaves took there in years the map had not seen."""
    from matplotlib.patches import Patch

    plt = _plt()
    third = np.array(res["map"]["third"])
    fig = plt.figure(figsize=(12.6, 4.1))
    ax = fig.add_axes((0.04, 0.13, 0.57, 0.80))
    squares_map(ax, cfg, np.array(res["corner"]), np.where(third == 2, 2, np.where(third >= 0, 1, 0)), [NONE, REST, REFUGE])
    ax.set_title(f"Refuges, mapped from 2012–{LAST_OF_MAP}", loc="left", fontweight="bold", fontsize=13)
    ax.legend(handles=[Patch(color=REFUGE, label="refuge"), Patch(color=REST, label="other good water"), Patch(color=NONE, label="seldom good or too little data"), Patch(color=LAND, label="land")],
              loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=4, frameon=False, fontsize=11)
    ax = fig.add_axes((0.69, 0.17, 0.30, 0.73))
    P = res["post_hoc"]["checks"]
    rows = (("all heatwave\nwater", res), ("strongest\nthird", P[STRONG]), ("within the\nsame year", P[SAME]))
    for x, (_, r) in enumerate(rows):
        for dx, key, c in ((-0.19, "refuges", REFUGE), (0.19, "others", TAKE)):
            s = r[key]
            ax.bar(x + dx, 100 * s["estimate"], 0.35, color=c, label={"refuges": "refuges", "others": "other good water"}[key] if x == 0 else None)
            ax.plot([x + dx] * 2, [100 * s["lo"], 100 * s["hi"]], color="black", lw=1.1)
            ax.text(x + dx, 100 * s["lo"] - 0.6, f"{100 * abs(s['estimate']):.0f}", ha="center", va="top", fontsize=12, fontweight="bold")
    ax.axhline(0, color="black", lw=0.9)
    ax.set_xticks(range(len(rows)), [n for n, _ in rows], fontsize=11)
    ax.set(ylim=(-32, 0), xlim=(-0.55, 2.55))
    ax.set_title("Taken by heatwaves in 2020–2026 (points)", loc="left", fontweight="bold", fontsize=12.5)
    ax.legend(frameon=False, loc="lower left", fontsize=11)
    _bare(ax, "y")
    return _save(fig, FIGURE)


def _p(p: float) -> str:
    return "< 0.01" if p < 0.01 else f"{p:.2f}"


def _row(label: str, r: dict) -> str:
    t = r["tests"]
    return f"| {label} | {num(t['T1'])} | {pts(t['T2'])} | {pts(t['T3'])} | {pts(r['refuges'])} | {pts(r['others'])} |"


def older(path: Path = Path("data/interim/accuracy/old_refuges/old_refuges.json")) -> list[str]:
    """One line on the years before the map (Part W), if they have been looked at."""
    if not path.exists():
        return []
    r = json.loads(path.read_text())
    return [f"- **Older than the map?** Held against 1997–2011, by Part W: {r['reading']}. The difference then: {pts(r['tests']['W2'])} points, and {pts(r['beside'][SAME]['gap'])} within the same year (`old_refuges.md`)."]


def write(res: dict | None = None, path: Path = REPORT, cfg: Config | None = None) -> Path:
    res = res or load()
    plot(res, cfg or load_config())
    T, P, B, kept = res["tests"], res["post_hoc"], res["beside"], res["kept"]
    same, strong = P["checks"][SAME], P["checks"][STRONG]
    head = "| | T1 | T2 (points) | T3 (points) | Taken from refuges | Taken from the others |"
    L = ["# Are there refuges?", "",
         f"Generated {date.today()} by `picopast refuges`. Rules: `docs/accuracy_preregistration.md`, Part T, written before any loss was worked out for a single place.", "",
         f"A *refuge* is a square of 1° by 1° that is often hospitable and lost least in the heatwaves of 2012–{LAST_OF_MAP}: the best third of each sea. The map was then tested on 2020–2026, which it had not seen.", "",
         "## In short", "",
         f"- **Reading by the rule: {res['reading']}.**",
         f"- In 2020–2026 heatwaves went with a change of {pts(res['refuges'])} points of hospitable water in the {res['n_refuges']} refuges and {pts(res['others'])} in the other {res['candidates'] - res['n_refuges']} places: {pts(T['T2'])} between them.",
         f"- **The careful number is smaller.** With heatwave and normal water compared only within the same year, the difference is {pts(same['tests']['T2'])} points. It is still clear, but about {same['tests']['T2']['estimate'] / T['T2']['estimate']:.0%} of the first one.",
         f"- In the strongest third of heatwave water the refuges lost {pts(strong['refuges'])} points and the others {pts(strong['others'])}. Refuges lose less; they are not untouched.",
         f"- The refuges held {res['share_of_good_hot_water']:.0%} of the good water left in heatwaves on {res['share_of_hot_water']:.0%} of the area in heatwaves. {kept['refuges']['heatwave']:.0%} of refuge water was still good in a heatwave, against {kept['others']['heatwave']:.0%} elsewhere.",
         *older(), "", f"![Refuges](figures/{FIGURE})", "", "## The three tests", "", "| Test | Result [95%] | Corrected p | Reading |", "| --- | --- | --- | --- |"]
    for n, t in T.items():
        read = ("clear, as expected" if t["as_expected"] else "clear, opposite to what was expected") if t["clear"] else "not clear"
        L.append(f"| {n}. {WHAT[n]} | {num(t) if n == 'T1' else pts(t)} | {_p(t['holm_p'])} | {read} |")
    L += ["", "- For every test the wider of two intervals is given: whole years redrawn, and the heatwaves of the test years moved to 14 wrong years.", "",
          "## Beside it (no verdict)", "", head, "| --- | --- | --- | --- | --- | --- |", *[_row(n, r) for n, r in B.items()], ""]
    names = {"T1": "the rank correlation", "T2": "the difference", "T3": "the difference among equally good places"}
    for n, r in B.items():
        bad = [names[t] for t in names if not clear(r["tests"][t])]
        L += [f"- {n}: not clear on its own for {', '.join(bad)}."] if bad else []
    L += ["- In the Bay of Bengal much of the map is the fresh water of Part O; without it the Bay alone cannot show refuges. In the Arabian Sea refuges lose less, but it cannot be shown that they are more than places where the water is usually good.", "",
          "## Attempts to break it (post hoc)", "", "Chosen after the results were seen; no verdict changes.", "", head, "| --- | --- | --- | --- | --- | --- |", *[_row(n, r) for n, r in P["checks"].items()], "",
          f"- Heatwaves are as strong in the refuges as elsewhere ({P['strength']['refuges']:.2f} against {P['strength']['others']:.2f}, where 1 is the limit of a heatwave) and as frequent ({P['hot_share']['refuges']:.0%} against {P['hot_share']['others']:.0%} of the time). The refuges are not spared by the heat.",
          f"- Refuges lie closer to land (median {P['km_to_land']['refuges']:.0f} km against {P['km_to_land']['others']:.0f}), but the result stands with the open sea alone.", "",
          "## What this does not show", "", "- **Why a place is a refuge.** In the Bay it goes with fresh water, and Part R found no explanation for that.",
          "- **A safe place for all life.** The index is a satellite estimate of one group of phytoplankton. Nothing here is about fish or corals.",
          "- **A single square.** The map holds as a whole. One square can be on the wrong side by chance.",
          "- **The far future.** The map held in the years looked at, in heatwaves of the strength seen so far.", ""]
    path.write_text("\n".join(L))
    return path
