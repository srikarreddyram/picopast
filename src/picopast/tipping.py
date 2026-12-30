"""Do heatwaves tip hospitable water over or hold poor water down? Do cyclones rescue poor water or protect good water?

Rules: ``docs/accuracy_preregistration.md``, Part S, written before any change of state was split by heatwave or cyclone.

    picopast tipping [--report-only]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from picopast import event_size as E
from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config, load_config
from picopast.final_test import holm
from picopast.fresh_early import seasons
from picopast.fresh_floats import quoted

OUT = Path("data/interim/accuracy/tipping")
GAPS = (2, 3)                                    # periods between the last look before a storm and the first after it
LOSE, GAIN = "turns poor", "recovers"
TESTS = {"S1": ("heatwave", LOSE, 1), "S2": ("heatwave", GAIN, -1), "S3": ("cyclone", GAIN, 1), "S4": ("cyclone", LOSE, -1)}


def turns(before: np.ndarray, after: np.ndarray) -> dict[str, np.ndarray]:
    """1 where the state changed, 0 where it stayed, NaN where the question does not arise or a look is missing."""
    seen = np.isfinite(before) & np.isfinite(after)
    return {LOSE: np.where(seen & (before == 1), 1.0 - after, np.nan), GAIN: np.where(seen & (before == 0), after, np.nan)}


def usual_class(f: np.ndarray) -> np.ndarray:
    """0, 1, 2: normally hospitable less than a third, one to two thirds, more than two thirds of the time."""
    return (np.nan_to_num(f) >= 1 / 3).astype(int) + (np.nan_to_num(f) > 2 / 3)


def rate(s: np.ndarray, w: np.ndarray, W: np.ndarray, a: int, b: int) -> tuple[np.ndarray, np.ndarray]:
    """The rates of groups a and b over the same mix of strata (weights a b / (a + b)), per draw."""
    sa, sb, wa, wb = W @ s[:, a], W @ s[:, b], W @ w[:, a], W @ w[:, b]
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(wa + wb > 0, wa * wb / (wa + wb), 0.0)
    return C.weighted(C.mean_of(sa, wa), k), C.weighted(C.mean_of(sb, wb), k)


def in_heatwaves(k: dict, hot: np.ndarray, normal: np.ndarray, W: np.ndarray) -> dict:
    """Normal (0) and heatwave (1) water, from each period to the next. ``k``: the cube of one zone."""
    group = np.where(hot, 1, np.where(normal, 0, -1))[1:]
    out = {}
    for what, y in turns(k["I"][:-1], k["I"][1:]).items():
        s, w = E.heat_sums(y, group, k["free"][1:], k["area"], k["year"][1:], k["stratum"][1:], k["n_years"], 24, 2)
        out[what] = rate(s, w, W, 1, 0) + (int((np.isfinite(y) & k["free"][1:] & (group == 1)).sum()),)
    return out


def after_storms(k: dict, crossed, far: np.ndarray, W: np.ndarray) -> dict:
    """Storm-free (0) and crossed (1) cells over 2 or 3 periods."""
    T, Y = k["I"].shape[0], k["n_years"]
    total = {w: (np.zeros((Y, 2, 48)), np.zeros((Y, 2, 48)), 0) for w in (LOSE, GAIN)}
    for j, gap in enumerate(GAPS):
        clear = np.logical_and.reduce([far[i:T - gap + i] for i in range(gap + 1)])
        r = crossed[(crossed["post1"] - crossed["pre"] == gap) & (crossed["post1"] < T)]
        a, b, c = r["pre"].to_numpy(), r["post1"].to_numpy(), r["cell"].to_numpy()
        free, hit = turns(k["I"][:-gap], k["I"][gap:]), turns(k["I"][a, c], k["I"][b, c])
        for what in total:
            s, w, n = total[what]
            fs, fw = E.heat_sums(free[what], np.zeros(clear.shape, int), clear, k["area"], k["year"][gap:], k["stratum"][gap:], Y, 24, 1)
            s[:, 0, 24 * j:24 * j + 24] += fs[:, 0]
            w[:, 0, 24 * j:24 * j + 24] += fw[:, 0]
            y = hit[what]
            ok = np.isfinite(y)
            at = (k["year"][b[ok]], 1, 24 * j + k["stratum"][b[ok], c[ok]])
            np.add.at(s, at, k["area"][c[ok]] * y[ok])
            np.add.at(w, at, k["area"][c[ok]])
            total[what] = (s, w, n + int(ok.sum()))
    return {what: rate(s, w, W, 1, 0) + (n,) for what, (s, w, n) in total.items()}


def long_run(lose: float, gain: float) -> float:
    """The share of hospitable water at which gains and losses cancel."""
    return gain / (gain + lose)


def cube(z: dict, sc: dict, sea: int | None = None) -> dict:
    cells = sc["cells"]
    stratum = (sc["cell_sea"][None, :] * 4 + seasons(sc["starts"])[:, None]) * 3 + usual_class(z["F"][z["slot"]][:, cells])
    state = z["I"][:, cells] if sea is None else np.where(sc["cell_sea"] == sea, z["I"][:, cells], np.nan)
    return {"I": state, "free": sc["cell_free"], "area": sc["area"][cells], "year": sc["year_of_period"], "n_years": len(sc["years"]), "stratum": stratum}


def words(pair: tuple) -> dict:
    a, b, n = pair
    return {"event": C.summary(a), "without": C.summary(b), "difference": C.summary(a - b), "cell_periods": n}


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    cfg = cfg or load_config()
    d = C.inputs(cfg)
    sc = C.scene_for(d)
    W, crossed, far = C.year_weights(len(sc["years"]), n_boot), C.crossed(sc), sc["cell_dist"] > H.FREE_KM
    hot, normal = sc["hw_cells"] >= storms.HOT, sc["hw_cells"] < storms.NORMAL
    chl, _, _ = H.load_record(cfg, "chl", d["starts"])
    zones = {n: H.zone(x, d["cells"], d["lon"], d["starts"], d["base"]) for n, x in (("index", d["values"]), ("chlorophyll-a", chl))}
    k = cube(zones["index"], sc)
    got = {"heatwave": in_heatwaves(k, hot, normal, W), "cyclone": after_storms(k, crossed, far, W)}
    res = {"tests": {}, "beside": {}}
    moved = [in_heatwaves(k, np.roll(hot, 46 * n, axis=0), np.roll(normal, 46 * n, axis=0), W[:1]) for n in range(1, 15)]
    for name, (event, what, _) in TESTS.items():
        a, b, n = got[event][what]
        r = words((a, b, n))
        if event == "heatwave":
            chance = [float(m[what][0][0] - m[what][1][0]) for m in moved]
            r["difference"] = quoted(a - b, chance) | {"p": r["difference"]["p"]}
            r["moved"] = chance
        res["tests"][name] = r | {"event_name": event, "what": what}
    p = holm({n: r["difference"]["p"] for n, r in res["tests"].items()})
    for n, r in res["tests"].items():
        t = r["difference"]
        t.update(holm_p=p[n], clear=bool(p[n] < 0.05 and (t["lo"] > 0 or t["hi"] < 0)), as_expected=bool(np.sign(t["estimate"]) == TESTS[n][2]))
    gaps = crossed["post1"] - crossed["pre"]
    res["crossings_used"] = float(gaps.isin(GAPS).mean())
    for label, q in (("zone from chlorophyll-a", cube(zones["chlorophyll-a"], sc)), *((s, cube(zones["index"], sc, i)) for i, s in enumerate(H.SEAS))):
        more = {"heatwave": in_heatwaves(q, hot, normal, W), "cyclone": after_storms(q, crossed, far, W)}
        res["beside"][label] = {n: words(more[e][w]) for n, (e, w, _) in TESTS.items()}
    (la, lb, _), (ga, gb, _) = (got["heatwave"][w] for w in (LOSE, GAIN))
    base = long_run(lb, gb)
    parts = {"both": long_run(la, ga) - base, "tipped over only": long_run(la, gb) - base, "held down only": long_run(lb, ga) - base}
    res["long_run"] = {"normal": C.summary(base), **{n: C.summary(x) for n, x in parts.items()}, "held minus tipped": C.summary(parts["held down only"] - parts["tipped over only"])}
    res["poor_days"] = {"heatwave": C.summary(8 / ga), "normal": C.summary(8 / gb)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tipping.json").write_text(json.dumps(res, indent=1, default=float))
    return res
