"""The timeline of both extremes (``docs/paper/analysis_plan.md``, addendum G): how fast the loss of a heatwave builds up, how long it
stays when the heatwave is over, and whether a cyclone at its end shortens the wait.

    python -m picopast.two_extremes.heat days        # first: every single day in a heatwave
    python -m picopast.two_extremes.timeline         # after ``zones``; about a quarter of an hour

One regression per ocean, the one of the heatwave step, with more terms: every day has its place in the life of each heatwave near it, and
each place is one term, as the share of an 8-day period's days. A day can lie after one heatwave and before the next; then both terms count.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context

import numpy as np

from picopast.two_extremes import balance as B
from picopast.two_extremes import heat, stage, world
from picopast.two_extremes import run as R

STEP = 8                                                 # days
BEFORE, AFTER = 4, 9                                     # steps before the start and after the end: 32 and 72 days
SHORT, LONG = 15, 40                                     # days: up to 15, 16 to 40, longer
MEASURES = ("chl", "zone")
CELLS = 2000                                             # per piece of work
STORMS = len(B.RINGS) * B.LAGS


@dataclass(frozen=True)
class Course:
    """The steps of one curve. ``first``: how many 8-day steps after the start are told apart; ``last``: the last 8 days are."""

    first: int = 0
    last: bool = False

    @property
    def steps(self) -> list[str]:
        return [*(f"before {k}" for k in range(BEFORE, 0, -1)), *(f"first {k}" for k in range(1, self.first + 1)), "during",
                *(["last"] if self.last else []), *(f"after {k}" for k in range(1, AFTER + 1))]


WAYS = {"length": {"short": Course(), "medium": Course(1, True), "long": Course(4, True)}, "all": {"all": Course()},
        "end": {"without a storm": Course(0, True), "with a storm": Course(0, True)}}
TERMS = {way: sum(len(c.steps) for c in curves.values()) for way, curves in WAYS.items()}


# ---------------------------------------------------------------- the place of every day

def events(hot: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cell, first and last day of every heatwave in (days, cells)."""
    edge = np.diff(np.pad(hot.astype(np.int8), ((1, 1), (0, 0))), axis=0).T
    cell, start = np.nonzero(edge == 1)
    return cell, start, np.nonzero(edge == -1)[1] - 1


def places(cell: np.ndarray, start: np.ndarray, last: np.ndarray, course: Course, first_day: int, days: int, n: int):
    """One array (days, cells) of 0 and 1 for every step of the curve in turn, for ``days`` days from ``first_day`` on.

    Everything comes from the running numbers of starts and ends: between two days they grow by what lies in between. They are kept in
    single bytes, which run over; the differences stay right."""
    early, late = STEP * AFTER + STEP, STEP * BEFORE + STEP                               # what is needed on both sides of the days asked for
    o, size = first_day - early, early + days + late
    keep = (last >= o) & (start < o + size)
    cell, start, last = cell[keep], np.maximum(start[keep] - o, 0), last[keep] - o
    S, E = np.zeros((size + 1, n), np.uint8), np.zeros((size + 1, n), np.uint8)
    S[start + 1, cell] = 1
    ends = last < size
    E[last[ends] + 1, cell[ends]] = 1
    S, E = (np.cumsum(x, axis=0, dtype=np.uint8) for x in (S, E))
    at = lambda x, k: x[early + k:early + k + days]                                       # noqa: E731  running number up to the day k before today
    for k in range(BEFORE, 0, -1):
        yield at(S, STEP * k + 1) - at(S, STEP * (k - 1) + 1)
    inside = rest = at(S, 1) - at(E, 0)
    for k in range(1, course.first + 1):
        first = at(S, 1 - STEP * (k - 1)) - at(S, 1 - STEP * k)
        rest = rest - first
        yield first
    end = (at(E, STEP) - at(E, 0)) * inside if course.last else None
    yield rest if end is None else rest - end
    if end is not None:
        yield end
    for k in range(1, AFTER + 1):
        yield at(E, -STEP * (k - 1)) - at(E, -STEP * k)


def shares(hot: np.ndarray, near: np.ndarray, period: np.ndarray) -> dict[str, np.ndarray]:
    """Days of every 8-day period in every step, (periods, cells, terms) for each way of telling heatwaves apart. ``period``: that of every
    day of ``hot``, -1 outside the study; ``near``: distance of the nearest storm per period."""
    cell, start, last = events(hot)
    use, (T, n) = np.flatnonzero(period >= 0), near.shape
    first = np.r_[True, np.diff(period[use]) != 0].nonzero()[0]
    p = np.where(last >= use[0], period[last], (last - use[0]) // STEP)                    # the last days of 1997 have the numbers before 0
    storm = np.zeros(cell.size, bool)
    for k in (-1, 0, 1):
        ok = (p + k >= 0) & (p + k < T)
        storm[ok] |= near[p[ok] + k, cell[ok]] < max(B.RINGS)
    length = last - start + 1
    kind = {"length": (length > SHORT).astype(int) + (length > LONG), "all": np.zeros(cell.size, int), "end": storm.astype(int)}
    out = {}
    for way, curves in WAYS.items():
        x, i = np.zeros((T, n, TERMS[way]), np.uint8), 0
        for k, course in enumerate(curves.values()):
            of = kind[way] == k
            for day in places(cell[of], start[of], last[of], course, use[0], use.size, n):
                x[:, :, i] = np.add.reduceat(day, first, axis=0)
                i += 1
        out[way] = x
    return out


# ---------------------------------------------------------------- one piece of an ocean, in a worker

def heatwave_days(columns: np.ndarray) -> np.ndarray:
    """(days, cells) since the start of the sea temperature: in a heatwave or not."""
    total = json.loads((world.OUT / "heat.json").read_text())["days"]
    packed = np.load(world.OUT / heat.DAYS.name, mmap_mode="r")[:, columns]
    return np.unpackbits(packed, axis=0, count=total).astype(bool)


def calendar_of(days: int) -> np.ndarray:
    first = np.datetime64(f"{json.loads((world.OUT / 'heat.json').read_text())['first_year']}-01-01")
    return stage.period_of(first + np.arange(days))


def piece(job: tuple) -> dict:
    """Sums of products of some cells, before the means of the ocean are taken out: those belong to all pieces together."""
    ocean, cells, use, moves = job
    d = R._ocean(ocean)
    y = np.stack([R._piece(d, m, False, cells, np.load(R._own_file(ocean, m, R.FREE))["own"]) for m in MEASURES], axis=2).astype(float)
    hot, near, w = heatwave_days(d["index"][cells]), np.asarray(d["near"][:, cells]), d["area"][cells]
    X, ring, size, T = shares(hot, near, calendar_of(hot.shape[0])), B.ring_of(near), stage.lengths().astype(float), y.shape[0]
    lay = [k for k, name in enumerate(WAYS["all"]["all"].steps) if name == "during"]
    if not np.array_equal(X["all"][:, :, lay[0]], np.rint(d["hot"][:, cells] * size[:, None])):
        raise ValueError(f"{ocean}: the single days are not those behind the shares of the main analysis")
    ok, years, K = np.isfinite(y).all(axis=2), stage.YEARS, len(moves)
    out = {"w": np.zeros(T), "y": np.zeros((T, len(MEASURES)))}
    for way in WAYS:
        p = TERMS[way] + STORMS
        out[way] = {"xx": np.zeros((years, p, p)), "xy": np.zeros((years, p, len(MEASURES))), "x": np.zeros((K, T, p)),
                    "moved_xx": np.zeros((K - 1, p, p)), "moved_xy": np.zeros((K - 1, p, len(MEASURES))),
                    "days": np.stack([np.tensordot(w, X[way][d["block"] == k].sum(axis=0, dtype=np.int64), 1) for k in range(years)])}
    for t in use:
        idx = np.flatnonzero(ok[t])
        if not idx.size:
            continue
        storms, v, now = np.zeros((idx.size, STORMS)), w[idx], y[t, idx]
        B._storms(storms, ring, t, idx, 0, B.LAGS, len(B.RINGS))
        out["w"][t], out["y"][t] = v.sum(), v @ now
        for way in WAYS:
            o, Z = out[way], np.empty((idx.size, TERMS[way] + STORMS))
            Z[:, TERMS[way]:] = storms
            for i, k in enumerate(moves):                                                 # 0 is the truth, the others are wrong years
                Z[:, :TERMS[way]] = X[way][(t - stage.SLOTS * k) % T][idx] / size[t]
                Zw = Z * v[:, None]
                xx, xy, o["x"][i, t] = Zw.T @ Z, Zw.T @ now, Zw.sum(axis=0)
                if i:
                    o["moved_xx"][i - 1] += xx
                    o["moved_xy"][i - 1] += xy
                else:
                    o["xx"][d["block"][t]] += xx
                    o["xy"][d["block"][t]] += xy
    return out


def add(a: dict | None, b: dict) -> dict:
    return b if a is None else {k: add(a[k], v) if isinstance(v, dict) else a[k] + v for k, v in b.items()}


# ---------------------------------------------------------------- from sums to curves

def solved(s: dict, way: str, block: np.ndarray, W: np.ndarray) -> dict:
    """Draws of all terms (draws, terms, measures), the same for every wrong year, and which storms the water of every step had seen."""
    o, safe = s[way], np.where(s["w"] > 0, s["w"], 1.0)
    years, h = W.shape[1], TERMS[way]
    x = o["x"][0] / safe[:, None]
    A, b = o["xx"].copy(), o["xy"].copy()
    for k in range(years):
        t = block == k
        A[k] -= o["x"][0][t].T @ x[t]
        b[k] -= x[t].T @ s["y"][t]
    draws = np.stack([B.solve(A, b[:, :, m], W) for m in range(b.shape[2])], axis=2)
    one, moved = np.ones((1, 1)), []
    for i, (xx, xy) in enumerate(zip(o["moved_xx"], o["moved_xy"]), 1):
        x = o["x"][i] / safe[:, None]
        Am, bm = xx - o["x"][i].T @ x, xy - x.T @ s["y"]
        moved.append(np.stack([B.solve(Am[None], bm[None, :, m], one)[0] for m in range(b.shape[2])], axis=1))
    per_year = np.stack([o["x"][0][block == k].sum(axis=0) for k in range(years)])
    with np.errstate(divide="ignore", invalid="ignore"):
        seen = np.tensordot(W, o["xx"][:, :h, h:], 1) / (W @ per_year[:, :h])[:, :, None]
    return {"draws": draws, "moved": np.stack(moved), "storms": np.nan_to_num(seen), "days": o["days"].sum(axis=0) / years}


def curves(ocean: str, s: dict, W: np.ndarray) -> dict:
    """Every curve of one ocean: draws (draws, steps, measures), the wrong years, and the area x days of every step in a year."""
    block, out = stage.blocks(ocean.startswith("South")), {}
    for way, kinds in WAYS.items():
        r, at, h = solved(s, way, block, W), 0, TERMS[way]
        for name, course in kinds.items():
            i = slice(at, at + len(course.steps))
            at = i.stop
            out[name] = {"draws": r["draws"][:, i], "moved": r["moved"][:, i], "days": r["days"][i]}
            if name == "with a storm":                                                    # the water as it is: with the lift of the storms it had
                out[name]["alone"] = out[name]["draws"]
                out[name]["draws"] = out[name]["draws"] + np.einsum("dks,dsm->dkm", r["storms"][:, i], r["draws"][:, h:])
    a, b = out["with a storm"], out["without a storm"]
    out["difference"] = {"draws": a["draws"] - b["draws"], "moved": a["moved"] - b["moved"], "days": a["days"]}
    return out


def in_heatwaves(c: dict, course: Course) -> float:
    """Area x days a year in the heatwaves of a curve, by which the oceans are weighted."""
    return float(sum(d for d, k in zip(c["days"], course.steps) if k.split()[0] in ("first", "during", "last")))


def factor(draws: np.ndarray, moved: np.ndarray) -> float:
    """How much wider than the draws of years the wrong years spread around 0, over all steps of a curve; never below 1."""
    sd = draws[1:].std(axis=0)
    use = sd > 0
    return float(max(1.0, np.sqrt(np.mean(np.square(moved[:, use] / sd[use]))))) if use.any() else 1.0


def wide(draws: np.ndarray, f: float) -> np.ndarray:
    return draws[0] + (draws - draws[0]) * f


def _span(x: np.ndarray) -> dict:
    lo, hi = np.percentile(x[1:], [2.5, 97.5], method="inverted_cdf")
    return {"estimate": float(x[0]), "lo": float(lo), "hi": float(hi)}


def read(draws: np.ndarray, days: np.ndarray, course: Course) -> dict:
    """What addendum G reads off a curve, from draws (draws, steps) that are widened already. Steps count from 1; one more than there are
    means: not within the steps we follow."""
    at = {k: i for i, k in enumerate(course.steps)}
    loss, after = -draws, [at[f"after {k}"] for k in range(1, AFTER + 1)]
    inside = [i for k, i in at.items() if k.split()[0] in ("first", "during", "last")]
    whole = loss[:, inside] @ days[inside] / days[inside].sum()
    end = loss[:, at["last"]] if course.last else whole
    left = loss[:, after] < 0.5 * end[:, None]
    out = {"in the heatwave": B.summary(-whole), "half gone": _span(np.where(left.any(axis=1), left.argmax(axis=1) + 1, AFTER + 1)),
           "before": _span(loss[:, at[f"before {BEFORE}"]] / whole), "tail": _span((loss[:, after] @ days[after]) / (whole * days[inside].sum()))}
    clear = [B.summary(draws[:, i])["hi"] < 0 for i in after]
    out["clearly below for"] = int(np.argmin([*clear, False]))
    if course.first == BEFORE:                                                            # long heatwaves: the full loss is that from day 33 on
        late = [at["during"], at["last"]]
        full = loss[:, late] @ days[late] / days[late].sum()
        first = np.stack([loss[:, at[f"first {k}"]] for k in range(1, course.first + 1)], axis=1)
        there = first >= 0.5 * full[:, None]
        out |= {"full": B.summary(-full), "first 8 days": _span(first[:, 0] / full),
                "half there": _span(np.where(there.any(axis=1), there.argmax(axis=1) + 1, course.first + 1)), "growth": B.summary(first[:, -1] - first[:, 0])}
    return out


def told(c: dict, course: Course, m: int, reading: bool = True) -> dict:
    """One curve and one measure in numbers."""
    f = factor(c["draws"][:, :, m] if "alone" not in c else c["alone"][:, :, m], c["moved"][:, :, m])
    d = wide(c["draws"][:, :, m], f)
    out = {"steps": {k: B.summary(d[:, i]) for i, k in enumerate(course.steps)}, "widen": f, "days": dict(zip(course.steps, map(float, c["days"])))}
    return out | (read(d, c["days"], course) if reading else {})


# ---------------------------------------------------------------- the cyclone on the same axis

def cyclone(pool, W: np.ndarray) -> dict:
    """Lift averaged over 300 km for the 32 days before a passage and the 72 days after it, per ocean and for all six by the area passed."""
    zones, res, m = json.loads((R.RESULTS / "zones.json").read_text()), R.saved(), len(B.RINGS)
    jobs = [R.Job(n, "lift", y, early=R.EARLY, lag=k) for y in MEASURES for n in res for k in range(R.EARLY)]
    done, out = dict(zip(jobs, pool.map(R.one, jobs))), {}
    for y in MEASURES:
        total, weight = 0.0, 0.0
        for n in res:
            z = np.load(R.RESULTS / (f"{stage.folder(n).name}_chl.npz" if y == "chl" else f"zones_{stage.folder(n).name}.npz"))
            passed = z["S"].sum(axis=0) / stage.YEARS
            rings = passed.sum(axis=1) / passed.sum()
            before = np.einsum("dkr,r->dk", np.stack([B.solve(done[j]["A"], done[j]["b"], W)[:, :m] for j in jobs if j.ocean == n and j.y == y], axis=1), rings)
            d = np.concatenate([before, np.einsum("drk,r->dk", z["theta"], rings)], axis=1)
            d = wide(d, (res[n]["chl"] if y == "chl" else zones[n])["widen"]["cyclone"])
            out.setdefault(n, {})[y] = _lift(d)
            total, weight = total + d * passed.sum(), weight + passed.sum()
        out.setdefault("all", {})[y] = _lift(total / weight)
    return out


def _lift(d: np.ndarray) -> dict:
    return {"before": [B.summary(x) for x in d[:, :R.EARLY].T], "after": [B.summary(x) for x in d[:, R.EARLY:].T]}


# ---------------------------------------------------------------- everything

def of_ocean(ocean: str, pool, W: np.ndarray, moves: tuple[int, ...]) -> dict:
    d = stage.load(ocean)
    n = int(d["inner"])
    seen = sum(np.isfinite(d["chl"][:, k:min(k + 4000, n)]).sum(axis=1) for k in range(0, n, 4000))
    use = [t for t in range(B.LAGS - 1, len(seen) - BEFORE) if seen[t] >= B.MIN_CELLS]
    s = None
    for got in pool.map(piece, [(ocean, slice(a, min(a + CELLS, n)), use, (0, *moves)) for a in range(0, n, CELLS)]):
        s = add(s, got)
    return curves(ocean, s, W)


def together(by: dict[str, dict]) -> dict:
    """All six oceans: each counts by its area and days in the heatwaves of the curve, the same for every step."""
    courses, out = {k: c for kinds in WAYS.values() for k, c in kinds.items()}, {}
    for name in next(iter(by.values())):
        course = courses.get(name, courses["with a storm"])
        w = {n: in_heatwaves(c[name], course) for n, c in by.items()}
        total = sum(w.values())
        out[name] = {k: sum(w[n] * c[name][k] for n, c in by.items()) / total for k in by[next(iter(by))][name] if k != "days"}
        out[name]["days"] = sum(c[name]["days"] for c in by.values())
    return out


def run(pool, moves: tuple[int, ...] | None = None) -> dict:
    W, by = R.years_drawn(), {}
    for ocean in R.saved():
        by[ocean] = of_ocean(ocean, pool, W, moves or R.MOVES)
        print(ocean, {k: f"{100 * (10 ** x - 1):+.1f}%" for k, x in zip(Course().steps, by[ocean]["all"]["draws"][0, :, 0])}, flush=True)
    courses, out = {k: c for kinds in WAYS.values() for k, c in kinds.items()}, {}
    for name, c in (*by.items(), ("all", together(by))):
        out[name] = {y: {k: told(x, courses.get(k, courses["with a storm"]), m, k in courses) for k, x in c.items()} for m, y in enumerate(MEASURES)}
        out[name]["area and days in heatwaves"] = {k: in_heatwaves(x, courses[k]) for k, x in c.items() if k in courses}
    out["cyclone"] = cyclone(pool, W)
    out["steps"] = {k: c.steps for k, c in courses.items()}
    (R.RESULTS / "timeline.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(R.WORKERS, mp_context=get_context("spawn")) as workers:
        run(workers)
    sys.exit(0)
