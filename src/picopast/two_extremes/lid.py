"""The lid itself: mixed layer, density step and nitrate of the floats (analysis plan, Addendum C).

    python -m picopast.two_extremes.lid               # after water.py

A heatwave is said to put a lid on the sea and a cyclone to take it off. The floats that measure chlorophyll also measure temperature and
salt, and many of them nitrate. The two regressions of water.py show what happens to the lid, and how much of the change in chlorophyll
goes with it. All four measures are counted so that a sea that opens goes up: a thicker mixed layer, a smaller density step, more nitrate,
nitrate nearer to the surface. The loss, the gain and the share given back then mean the same as for chlorophyll.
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
from picopast.heatwave_depth import rho0
from picopast.two_extremes import balance as B
from picopast.two_extremes import water, world

SUNLIT = 100.0                                        # m, the layer whose nitrate counts
LEVEL = 2.0                                           # µmol kg-1: from here on down there is food
LOWEST = 500.0                                        # m, how far down it is looked for
HOLE = 50.0                                           # m, the widest gap between two values across which that depth is drawn as a line
OPENS = {"mld": 1, "step": -1, "no3": 1, "cline": -1}      # how each measure moves when the sea opens
TERMS = ("step", "mld")                               # the lid as terms beside a heatwave and a cyclone
CHLOROPHYLL = ("chl20", "chl200")
KEYS = ["wmo", "time", "lat", "lon"]
OUT = water.OUT / "lid.json"


# ---------------------------------------------------------------- one profile

def at(p: np.ndarray, v: np.ndarray, depth: float) -> float:
    """The value at a depth, on a line between its neighbours; NaN if one of them is more than 25 m away."""
    k = np.isfinite(p) & np.isfinite(v)
    p, v = p[k], v[k]
    if not (p <= depth).any() or not (p >= depth).any() or depth - p[p <= depth].max() > floats.MAX_GAP or p[p >= depth].min() - depth > floats.MAX_GAP:
        return np.nan
    return float(np.interp(depth, p, v))


def food_depth(p: np.ndarray, n: np.ndarray) -> float:
    """The shallowest depth with nitrate above LEVEL in two neighbouring values, on a line from the value before; 0 if it is so at the top."""
    k = np.isfinite(n) & (p <= LOWEST)
    p, n = p[k], n[k]
    if p.size < 2 or p[0] > floats.MAX_GAP:
        return np.nan
    both = (n[:-1] > LEVEL) & (n[1:] > LEVEL)
    if not both.any():
        return np.nan
    j = int(np.argmax(both))
    if j == 0:
        return 0.0
    return float(np.interp(LEVEL, n[j - 1:j + 1], p[j - 1:j + 1])) if p[j] - p[j - 1] <= HOLE else np.nan


def measures(p: np.ndarray, t: np.ndarray, s: np.ndarray, n: np.ndarray) -> dict[str, float]:
    """The four measures of one profile, sorted by depth, on their own scales."""
    rho = rho0(s, t)
    top = rho[(p <= floats.SURFACE) & np.isfinite(rho)]
    return {"mld": floats.mixed_layer(p, t, s), "step": at(p, rho, water.DEEP) - float(top.mean()) if top.size >= 2 else np.nan,
            "no3": floats.upper_mean(p, n, SUNLIT), "cline": food_depth(p, n)}


def read(path: Path) -> pd.DataFrame:
    return pd.DataFrame([where | measures(p, v["TEMP"], v["PSAL"], v["NITRATE"]) for where, _, p, v in water.casts(path, ("TEMP", "PSAL", "NITRATE"))])


def profiles(cfg: Config) -> pd.DataFrame:
    """Every profile of the floats of water.py: chlorophyll, scatter and the lid side by side."""
    a, b = (d.drop_duplicates(KEYS) for d in (water.profiles(cfg), water.profiles(cfg, name="lid", read=read)))
    return a.merge(b, on=KEYS, how="outer")


# ---------------------------------------------------------------- the two regressions

def goes_with(alone: dict, beside: dict, S: np.ndarray) -> dict:
    """The part of the heatwave step and of the mean lift that disappears once the lid stands beside them; from the same draws of years."""
    out = {}
    for key, of in (("beta", lambda e: e["beta"]), ("cyclone", lambda e: (e["theta"] * S).sum(axis=(1, 2)) / S.sum())):
        a, b = of(alone), of(beside)
        part, s = 1 - b / a, B.summary(a)
        lo, hi = np.percentile(part[1:], [2.5, 97.5])
        out[key] = {"alone": s, "beside": B.summary(b), "part": {"estimate": float(part[0]), "lo": float(lo), "hi": float(hi)}, "readable": bool(s["lo"] > 0 or s["hi"] < 0)}
    return out | {k: alone[k] for k in ("values", "floats", "passages")}


_mine: dict = {}


def _start(shared: dict) -> None:
    _mine.update(shared)


def _one(job: tuple[str, str, str]) -> tuple[tuple, dict]:
    measure, which, kind = job
    z = _mine["z"] if kind == "own" else _mine["z"] | _mine["same"]
    return job, water.effects(z, _mine["x"], _mine["near"], _mine["hot"], measure, _mine["parts"][which], more=TERMS if kind == "beside" else (),
                              moves=None if kind == "own" else ())


def lines(d: pd.DataFrame) -> tuple[dict, dict]:
    """Floats x periods, every measure of the lid counted upwards when the sea opens; and chlorophyll where the terms of the lid are known too."""
    z = water.paths(d, (*water.LAYERS, "mld"), tuple(k for k in OPENS if k != "mld"))
    z |= {k: sign * z[k] for k, sign in OPENS.items()}
    known = np.all([np.isfinite(z[k]) for k in TERMS], axis=0)
    return z, {k: np.where(known, z[k], np.nan) for k in CHLOROPHYLL}


def run(cfg: Config, workers: int = 6) -> dict:
    z, same = lines(profiles(cfg))
    x = water.surroundings(z)
    near, hot = water.events(x)
    inside, home = x["ocean"] >= 0, list(world.BASINS).index("North Indian")
    parts = {"six oceans": inside, "without the North Indian": inside & (x["ocean"] != home)}
    areas = {"six oceans": water.reach(list(world.BASINS)), "without the North Indian": water.reach([n for n in world.BASINS if n != "North Indian"])}
    jobs = [(m, w, "own") for w in parts for m in OPENS] + [(m, w, kind) for w in parts for m in CHLOROPHYLL for kind in ("alone", "beside")]
    with ProcessPoolExecutor(workers, get_context("spawn"), _start, ({"z": z, "same": same, "x": x, "near": near, "hot": hot, "parts": parts},)) as pool:
        got = dict(pool.map(_one, jobs))
    res: dict = {w: {m: water.numbers(got[m, w, "own"], *areas[w]) for m in OPENS} for w in parts}
    for w in parts:
        res[w]["goes with the lid"] = {m: goes_with(got[m, w, "alone"], got[m, w, "beside"], areas[w][1]) for m in CHLOROPHYLL}
    calm = inside & (x["h"] == 0)
    res["usual"] = {k: float(np.nanmean(sign * z[k][calm])) for k, sign in OPENS.items()} | {"mld": float(10 ** np.nanmean(z["mld"][calm]))}
    seen = {"chlorophyll": np.any([np.isfinite(z[k]) for k in CHLOROPHYLL], axis=0), "step": np.isfinite(z["step"]), "no3": np.isfinite(z["no3"])}
    res["floats"] = {k: int((v & inside).any(axis=1).sum()) for k, v in seen.items()}                                 # each counted once, wherever it went
    res["floats_per_ocean"] = {n: {k: int((v & (x["ocean"] == i)).any(axis=1).sum()) for k, v in seen.items()} for i, n in enumerate(world.BASINS)}
    OUT.write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = run(load_config(None))
    print("usual", r["usual"], "floats", r["floats"], r["floats_per_ocean"])
    for which in ("six oceans", "without the North Indian"):
        for m in OPENS:
            q = r[which][m]
            print(f"{which} {m}: heat {q['beta']['estimate']:+.3f} [{q['beta']['lo']:+.3f}, {q['beta']['hi']:+.3f}], first 24 days {q['cyclone_first_24_days']['estimate']:+.3f} "
                  f"[{q['cyclone_first_24_days']['lo']:+.3f}, {q['cyclone_first_24_days']['hi']:+.3f}], 72 days {q['cyclone']['estimate']:+.3f} [{q['cyclone']['lo']:+.3f}, "
                  f"{q['cyclone']['hi']:+.3f}], share {q['share']['estimate']:.2f} [{q['share']['lo']:.2f}, {q['share']['hi']:.2f}], readable {q['readable']}, {q['floats']} floats, {q['values']} values")
        for m, q in r[which]["goes with the lid"].items():
            for k in ("beta", "cyclone"):
                a, b, c = q[k]["alone"], q[k]["beside"], q[k]["part"]
                print(f"{which} {m} {k}: {a['estimate']:+.3f} [{a['lo']:+.3f}, {a['hi']:+.3f}] -> {b['estimate']:+.3f} [{b['lo']:+.3f}, {b['hi']:+.3f}], goes with the lid "
                      f"{100 * c['estimate']:.0f}% [{100 * c['lo']:.0f}, {100 * c['hi']:.0f}], readable {q[k]['readable']}, {q['values']} values")
