"""How far can chance move the story's numbers? The same tests with heatwave dates from the wrong year.

Post hoc, after the floats showed that redrawing whole years can give too narrow an interval; how it is read was written down before
the run (``docs/accuracy_preregistration.md``, change log of 2026-12-28).

The heatwave flags of 2012-2026 are moved by 1 to 14 years in a circle. Their number and shape stay the same, only their timing is
wrong, so the heatwave step should vanish. A move of 0 years must give the story itself.

    python -m picopast.wrong_years
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config, load_config

OUT = H.OUT / "wrong_years.json"
FIRST, YEARS = 2012, 15                       # 2012 to 2026


def moved(days: pd.DatetimeIndex, k: int, last: pd.Timestamp) -> pd.DatetimeIndex:
    """The same day of the year ``k`` years later, in a circle over 2012-2026. Days after ``last`` are taken from 2011."""
    year = FIRST + (days.year.to_numpy() - FIRST + k) % YEARS
    day = np.where((days.month == 2) & (days.day == 29), 28, days.day) if k else days.day.to_numpy()
    out = pd.to_datetime(pd.DataFrame({"year": year if k else days.year, "month": days.month, "day": day}))
    late = out > last
    out[late] = [t.replace(year=FIRST - 1) for t in out[late]]
    return pd.DatetimeIndex(out)


def one(job) -> tuple[int, dict]:
    """The story's tests with the flags moved by ``k`` years."""
    from picopast.heatwave_end import cube_dir

    cfg, k, n_boot = job
    d = C.inputs(cfg)
    g = np.load(cube_dir(cfg) / "grid.npz")
    cube = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    days, starts, ends = pd.DatetimeIndex(d["hot_days"]), d["starts"], d["ends"]
    at = cube.get_indexer(moved(days, k, days[-1]))
    order = np.argsort(at)
    hot = np.empty_like(d["hot"])
    hot[order] = np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")[at[order]]
    total = np.concatenate([np.zeros((1,) + hot.shape[1:], np.int32), np.cumsum(hot, axis=0, dtype=np.int32)])
    a, b = days.searchsorted(starts), days.searchsorted(ends + pd.Timedelta(days=1))
    hw = np.where(np.isfinite(d["hw"]), (total[b] - total[a]) / np.maximum(b - a, 1)[:, None, None], np.nan).astype(np.float32)
    day, e = {t: i for i, t in enumerate(days)}, []
    for q in d["pts"].itertuples():
        iy, ix = storms.disc(d["lat"], d["lon"], q.lat, q.lon, storms.R_KM, d["is_ocean"])
        i = day.get(q.d0 - pd.Timedelta(days=storms.LAG))
        e.append(np.nan if i is None or not iy.size else float(hot[i][iy, ix].mean()))
    sc = C.scene(starts, ends, d["lat"], d["lon"], d["cells"], d["pts"].assign(E=e), d["fixes"], hot, d["hot_days"], d["is_ocean"], hw)
    z = H.zone(d["values"], d["cells"], d["lon"], starts, d["base"])
    W = C.year_weights(len(sc["years"]), n_boot)
    v = C.disc_values(z["A"], sc)
    t = C.tests(z["A"], z["F"], sc, W, v=v)
    return k, {"Q1": t["Q1"], "Q2": t["Q2"], "Q3": t["Q3"], "Q4": {x: t["Q4"][x] for x in ("estimate", "lo", "hi")} | {"readable": t["Q4"]["readable"]},
               "same_year_Q1": C.summary(C.same_year_q1(v, sc, W)), "reach": t["Q4"]["reach"]["heatwave"]["estimate"]}


def read(real: dict, wrong: dict) -> dict:
    """The spread of the wrong years, whether the real step lies below all of them, and the interval that the spread gives."""
    out = {}
    for q in ("Q1", "same_year_Q1"):
        v, x = np.array([r[q]["estimate"] for r in wrong.values()]), real[q]
        sd = float(v.std(ddof=1))
        wide = {"estimate": x["estimate"], "lo": x["estimate"] - 1.96 * sd, "hi": x["estimate"] + 1.96 * sd}
        out[q] = {"mean": float(v.mean()), "sd": sd, "lowest": float(v.min()), "highest": float(v.max()), "years": len(v), "stands": bool(x["estimate"] < v.min()),
                  "interval": wide, "own": {k: x[k] for k in ("estimate", "lo", "hi")}, "wider": bool(2 * 1.96 * sd > x["hi"] - x["lo"])}
    return out


def run(cfg: Config, workers: int = 2, n_boot: int = 500) -> dict:
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        got = dict(pool.map(one, [(cfg, k, C.N_BOOT if k == 0 else n_boot) for k in range(YEARS)]))
    res = {"real": got[0], "wrong": {k: got[k] for k in range(1, YEARS)}, "reading": read(got[0], {k: got[k] for k in range(1, YEARS)})}
    OUT.write_text(json.dumps(res, indent=1, default=float))
    return res


if __name__ == "__main__":
    r = run(load_config(None))
    print(json.dumps(r["reading"], indent=1, default=float))
