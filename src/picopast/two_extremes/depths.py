"""Moved or gone: the two effects in seven layers of the upper 200 m (analysis plan, Addendum D).

    python -m picopast.two_extremes.depths            # after water.py

A loss at the surface can be a loss, or chlorophyll that now sits deeper; a gain can be growth, or chlorophyll brought up from below. Here every
layer of a float's column is a part of the column, all layers go through the same two regressions with the same terms, and so the layers add up:
what one layer gains and another loses can be read against each other.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import floats
from picopast.config import Config, load_config
from picopast.two_extremes import water, world

EDGES = (0, 20, 40, 60, 80, 100, 150, 200)            # m
LAYERS = tuple(f"{a}-{b}" for a, b in zip(EDGES[:-1], EDGES[1:]))
SUMS = {"0-60": LAYERS[:3], "60-200": LAYERS[3:], "0-200": LAYERS}
ODD = 5.0                                             # a column with more than this many times the float's median, or less than one part in this many
OUT = water.OUT / "depths.json"


def amounts(p: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Chlorophyll of every layer (mg m-2) of a profile sorted by depth; NaN unless 0-200 m are covered as for the mean of the column."""
    if np.isnan(floats.upper_mean(p, c, water.DEEP)):
        return np.full(len(LAYERS), np.nan)
    k = np.isfinite(c) & np.isfinite(p)
    grid = np.arange(0.0, EDGES[-1] + 1)
    v = np.interp(grid, p[k], c[k])
    under = np.concatenate([[0.0], np.cumsum(0.5 * (v[1:] + v[:-1]))])                                   # from the surface down to every metre
    return np.diff(under[list(EDGES)])


def read(path: Path) -> pd.DataFrame:
    rows = [where | dict(zip(LAYERS, amounts(p, water.glow(p, v["TEMP"], v["PSAL"], v["CHLA"], day)))) for where, day, p, v in water.casts(path, ("CHLA",))]
    return pd.DataFrame(rows)


def lines(d: pd.DataFrame) -> tuple[dict, np.ndarray]:
    """Floats x periods: every layer as a part of the float's usual column (the median of its periods), without periods of a failing sensor;
    and the usual columns (mg m-2)."""
    z = water.paths(d, (), LAYERS)
    column = np.sum([z[k] for k in LAYERS], axis=0)
    with np.errstate(all="ignore"):
        usual = np.array([np.median(q[np.isfinite(q)]) if np.isfinite(q).any() else np.nan for q in column])
        part = column / usual[:, None]
        ok = (part <= ODD) & (part >= 1 / ODD)
    return z | {k: np.where(ok, z[k] / usual[:, None], np.nan) for k in LAYERS}, usual


def together(e: list[dict]) -> dict:
    """The effects on the sum of several layers: same rows, same terms and same draws of years, so everything adds up."""
    return e[0] | {k: np.sum([q[k] for q in e], axis=0) for k in ("beta", "heat_moved", "theta", "theta_moved")}


def found_below(up: dict, down: dict) -> dict:
    """The part of what heatwaves take from the upper layers that is found again below them; from the same draws of years."""
    part = -down["beta"] / up["beta"]
    lo, hi = np.percentile(part[1:], [2.5, 97.5])
    return {"estimate": float(part[0]), "lo": float(lo), "hi": float(hi)}


_mine: dict = {}


def _start(shared: dict) -> None:
    _mine.update(shared)


def _one(job: tuple[str, str]) -> tuple[tuple, dict]:
    layer, which = job
    return job, water.effects(_mine["z"], _mine["x"], _mine["near"], _mine["hot"], layer, _mine["parts"][which], state=LAYERS)


def run(cfg: Config, workers: int = 6) -> dict:
    z, usual = lines(water.profiles(cfg, name="depths", read=read))
    x = water.surroundings(z)
    near, hot = water.events(x)
    inside, home = x["ocean"] >= 0, list(world.BASINS).index("North Indian")
    parts = {"six oceans": inside, "without the North Indian": inside & (x["ocean"] != home)}
    areas = {"six oceans": water.reach(list(world.BASINS)), "without the North Indian": water.reach([n for n in world.BASINS if n != "North Indian"])}
    with ProcessPoolExecutor(workers, get_context("spawn"), _start, ({"z": z, "x": x, "near": near, "hot": hot, "parts": parts},)) as pool:
        got = dict(pool.map(_one, [(k, w) for w in parts for k in LAYERS]))
    res: dict = {}
    for w, use in parts.items():
        every = {k: got[k, w] for k in LAYERS} | {name: together([got[k, w] for k in these]) for name, these in SUMS.items()}
        calm = use & (x["h"] == 0)
        res[w] = {k: water.numbers(e, *areas[w]) for k, e in every.items()} | {"found below": found_below(every["0-60"], every["60-200"])}
        res[w]["usual"] = {k: float(np.nanmean(z[k][calm])) for k in LAYERS} | {"column": float(np.nanmedian(usual[use.any(axis=1)]))}
    OUT.write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    for which, r in run(load_config(None)).items():
        print(which, "usual", {k: round(v, 3) for k, v in r["usual"].items()}, "found below", r["found below"])
        for k in (*LAYERS, *SUMS):
            own = r["usual"].get(k) or sum(r["usual"][q] for q in SUMS[k])
            text = [f"{100 * q['estimate']:+.2f} [{100 * q['lo']:+.2f}, {100 * q['hi']:+.2f}] ({100 * q['estimate'] / own:+.0f}% of its own)"
                    for q in (r[k]["beta"], r[k]["cyclone_first_24_days"], r[k]["cyclone"])]
            print(f"  {k} m, % of the column: heatwave {text[0]}, first 24 days {text[1]}, 72 days {text[2]}")
