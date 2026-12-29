"""Hospitable water in six oceans (``docs/paper/analysis_plan.md``, addendum F): the balance once more, counted in km2 of water.

    python -m picopast.two_extremes.zones            # after ``run others``; about half an hour

Water is called hospitable when its chlorophyll lies above the median of its ocean. Everything else is the corrected main analysis: the
same two regressions, rings, lags and draws of years, with 27 wrong years worked out for this measure itself.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

from picopast.two_extremes import balance as B
from picopast.two_extremes import run as R
from picopast.two_extremes import stage

DAYS = 365.25
FINE = np.arange(-4.0, 4.0001, 1e-4)                    # log10 of mg per m3, for the medians


def levels(ocean: str) -> np.ndarray:
    """log10 of the chlorophyll above which water is hospitable: the median of the ocean's waters up to 35 degrees over all periods, each cell
    counted by its area, and the level of the richest quarter for the one variation. Written into the ocean's folder."""
    d = stage.load(ocean)
    n, count = int(d["inner"]), np.zeros(FINE.size - 1)
    for k in range(0, n, 4000):
        cells = slice(k, min(k + 4000, n))
        a = np.asarray(d["chl"][:, cells])
        x = (a.reshape(-1, stage.SLOTS, a.shape[1]) + d["chl_normal"][:, cells][None]).reshape(a.shape)
        ok = np.isfinite(x)
        count += np.histogram(x[ok], FINE, weights=np.broadcast_to(d["area"][cells], x.shape)[ok])[0]
    at = np.cumsum(count) / count.sum()
    out = np.array([np.interp(q, at, FINE[1:]) for q in R.ZONES.values()], np.float32)
    stage.put(stage.folder(ocean) / "levels.npy", out)
    return out


def usual(ocean: str) -> np.ndarray:
    """Share of the year in which each cell is hospitable when neither extreme is at work."""
    d = stage.load(ocean)
    n, own = int(d["inner"]), np.load(R._own_file(ocean, "zone", R.FREE))["own"]
    out = np.full(n, np.nan, np.float32)
    for k in range(0, n, 4000):
        cells = slice(k, min(k + 4000, n))
        a = np.asarray(d["chl"][:, cells])
        x = np.where(np.isfinite(a), (a.reshape(-1, stage.SLOTS, a.shape[1]) + d["chl_normal"][:, cells][None]).reshape(a.shape) > d["levels"][0], np.nan)
        out[cells] = np.nanmean(stage.normal_of(x.astype(np.float32)) - own[:, cells], axis=0)
    return np.clip(out, 0, 1)


def _km2(b: dict) -> dict:
    """The balance of one ocean with loss and gain as km2 on an average day."""
    return {k: {a: v / DAYS if k in ("loss", "gain", "net") and a != "p" else v for a, v in b[k].items()} if isinstance(b[k], dict) else b[k]
            for k in b if k != "draws"}


def one_ocean(ocean: str, pool, chl: dict) -> tuple[dict, dict]:
    """The numbers of one ocean and its draws. ``chl``: the saved results for chlorophyll, whose storms scale the interval of the gain."""
    W, m, T, one = R.years_drawn(), len(B.RINGS), float(stage.YEARS), np.ones((1, stage.YEARS))
    level = levels(ocean)
    R._ocean.cache_clear()                               # the folder has a new file
    R.clean(ocean, pool, tuple(R.ZONES))
    of = lambda y, k=0: [R.Job(ocean, "heat", y, moved=k), *[R.Job(ocean, "lift", y, lag=i, moved=k) for i in range(B.LAGS)]]                 # noqa: E731
    jobs = [j for k in (0, *R.MOVES) for j in of("zone", k)] + of("quarter")
    done = dict(zip(jobs, pool.map(R.one, jobs, chunksize=4)))
    H, S, waters = R.exposures(ocean)
    passed, got = S.sum(axis=0) / T, {}
    for k in (0, *R.MOVES):
        g, U = [done[j] for j in of("zone", k)], W if k == 0 else one
        got[k] = B.solve(g[0]["A"], g[0]["b"], U)[:, 0], R.lifts(g[1:], U, m)
    beta, theta = got[0]
    heat_moved, lift_moved = np.array([got[k][0][0] for k in R.MOVES]), np.stack([got[k][1][0] for k in R.MOVES])
    widen = (R.wrong(beta, heat_moved), R.wrong((theta * passed).sum(axis=(1, 2)), (lift_moved * passed).sum(axis=(1, 2))) * chl["widen"]["scale"])
    b = B.balance(beta, theta, H, S, W, T, waters, widen)
    draws, rich = b.pop("draws"), usual(ocean)
    area = stage.load(ocean)["area"][:rich.size]
    out = _km2(b) | {"beta": B.summary(beta, widen[0]), "widen": {"heatwave": widen[0], "cyclone": widen[1]}, "level": float(10 ** level[0]), "waters_km2": waters,
                     "usual": float(np.nansum(rich * area) / area[np.isfinite(rich)].sum()), "moved": {"heatwave": heat_moved.tolist(), "cyclone": (lift_moved * passed).sum(axis=(1, 2)).tolist()}}
    halves = []
    for name, a, z in R.HALVES:
        U, g = R.years_drawn(a, z), [done[j] for j in of("zone")]
        h = B.balance(B.solve(g[0]["A"], g[0]["b"], U)[:, 0], R.lifts(g[1:], U, m), H, S, U, T, waters, widen)
        halves.append(h["draws"])
        out[name] = _km2(h)
    out["change"] = R.changed(*({k: h[k] / DAYS for k in ("loss", "gain")} for h in halves))
    g = [done[j] for j in of("quarter")]
    q = B.balance(B.solve(g[0]["A"], g[0]["b"], W)[:, 0], R.lifts(g[1:], W, m), H, S, W, T, waters, widen)
    out["richest quarter"] = _km2(q) | {"level": float(10 ** level[1])}
    np.savez(R.RESULTS / f"zones_{stage.folder(ocean).name}.npz", beta=beta, theta=theta, S=S, H=H, usual=rich, cell=stage.load(ocean)["cell"][:rich.size],
             **{f"{k}{w}": x[k] for w, x in (("", draws), ("_early", halves[0]), ("_late", halves[1]), ("_quarter", q["draws"])) for k in ("loss", "gain")})
    return out, {"": draws, "early": halves[0], "late": halves[1], "quarter": q["draws"]}


def run(pool) -> dict:
    out, total = {}, {}
    for ocean, r in R.saved().items():
        out[ocean], draws = one_ocean(ocean, pool, r["chl"])
        for k, d in draws.items():
            total[k] = {a: total.get(k, {}).get(a, 0.0) + d[a] / DAYS for a in ("loss", "gain")}
        s = out[ocean]["share"]
        print(f"{ocean}: {100 * out[ocean]['beta']['estimate']:+.1f} points in a heatwave, given back {s['estimate']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]", flush=True)
    names = [h[0] for h in R.HALVES]
    out["all"] = R.share_of(total[""]) | {names[0]: R.share_of(total["early"]), names[1]: R.share_of(total["late"]), "change": R.changed(total["early"], total["late"]),
                                          "richest quarter": R.share_of(total["quarter"]), "usual_km2": sum(out[n]["usual"] * out[n]["waters_km2"] for n in R.saved())}
    (R.RESULTS / "zones.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(R.WORKERS, mp_context=get_context("spawn")) as workers:
        print(json.dumps(run(workers)["all"], indent=1))
    sys.exit(0)
