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
    """0, 1, 2: normally hospitable less than a third, one to two thirds, more than two thirds of the time. -1: not known, belongs to no class."""
    return np.where(np.isfinite(f), (np.nan_to_num(f) >= 1 / 3).astype(int) + (np.nan_to_num(f) > 2 / 3), -1)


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
        s, w = E.heat_sums(y, group, k["free"][1:], k["area"], k["year"][1:], k["stratum"][1:], k["n_years"], k.get("n_strata", 24), 2)
        out[what] = rate(s, w, W, 1, 0) + (int((np.isfinite(y) & k["free"][1:] & (group == 1)).sum()),)
    return out


def after_storms(k: dict, crossed, far: np.ndarray, W: np.ndarray) -> dict:
    """Storm-free (0) and crossed (1) cells over 2 or 3 periods."""
    T, Y, N = k["I"].shape[0], k["n_years"], k.get("n_strata", 24)
    total = {w: (np.zeros((Y, 2, 2 * N)), np.zeros((Y, 2, 2 * N)), 0) for w in (LOSE, GAIN)}
    for j, gap in enumerate(GAPS):
        clear = np.logical_and.reduce([far[i:T - gap + i] for i in range(gap + 1)] + ([k["known"][gap:]] if "known" in k else []))
        r = crossed[(crossed["post1"] - crossed["pre"] == gap) & (crossed["post1"] < T)]
        a, b, c = r["pre"].to_numpy(), r["post1"].to_numpy(), r["cell"].to_numpy()
        free, hit = turns(k["I"][:-gap], k["I"][gap:]), turns(k["I"][a, c], k["I"][b, c])
        for what in total:
            s, w, n = total[what]
            fs, fw = E.heat_sums(free[what], np.zeros(clear.shape, int), clear, k["area"], k["year"][gap:], k["stratum"][gap:], Y, N, 1)
            s[:, 0, N * j:N * j + N] += fs[:, 0]
            w[:, 0, N * j:N * j + N] += fw[:, 0]
            y = hit[what]
            ok = np.isfinite(y) & (k["known"][b, c] if "known" in k else True)
            at = (k["year"][b[ok]], 1, N * j + k["stratum"][b[ok], c[ok]])
            np.add.at(s, at, k["area"][c[ok]] * y[ok])
            np.add.at(w, at, k["area"][c[ok]])
            total[what] = (s, w, n + int(ok.sum()))
    return {what: rate(s, w, W, 1, 0) + (n,) for what, (s, w, n) in total.items()}


def long_run(lose: float, gain: float) -> float:
    """The share of hospitable water at which gains and losses cancel."""
    return gain / (gain + lose)


def cube(z: dict, sc: dict, sea: int | None = None) -> dict:
    cells = sc["cells"]
    often = usual_class(z["F"][z["slot"]][:, cells])
    known = often >= 0                                                  # where the usual share is not known there is nothing alike to compare with
    stratum = (sc["cell_sea"][None, :] * 4 + seasons(sc["starts"])[:, None]) * 3 + np.maximum(often, 0)
    state = z["I"][:, cells] if sea is None else np.where(sc["cell_sea"] == sea, z["I"][:, cells], np.nan)
    return {"I": state, "free": sc["cell_free"] & known, "known": known, "area": sc["area"][cells], "year": sc["year_of_period"], "n_years": len(sc["years"]), "stratum": stratum}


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


# ---------------------------------------------------------------- checks chosen after the result was seen

def within_years(k: dict) -> dict:
    """The same cube, every comparison held inside its own year."""
    n = k.get("n_strata", 24)
    return {**k, "stratum": k["stratum"] + n * k["year"][:, None], "n_strata": n * k["n_years"]}


def by_onset(k: dict, hot: np.ndarray, normal: np.ndarray, W: np.ndarray) -> dict:
    """Heatwave water against normal water, by what the period before was: normal (just begun) or already a heatwave (going on)."""
    before = {"just begun": normal, "going on": hot}
    out = {}
    for name, was in before.items():
        mine = hot.copy()
        mine[1:] &= was[:-1]
        out[name] = in_heatwaves(k, mine, normal, W)
    return out


def wrong_years(k: dict, crossed, far: np.ndarray, W: np.ndarray, shifts=range(1, 15)) -> dict[str, list[float]]:
    """The storms' tracks laid over other years. Cells that a real storm was near then are left out."""
    T, out = k["I"].shape[0], {LOSE: [], GAIN: []}
    for n in shifts:
        a = (crossed["pre"].to_numpy() + 46 * n) % T
        c, gap = crossed["cell"].to_numpy(), (crossed["post1"] - crossed["pre"]).to_numpy()
        ok = a + gap < T
        for i in range(int(gap.max()) + 1):
            ok &= (i > gap) | far[np.minimum(a + i, T - 1), c]
        r = after_storms(k, crossed.assign(pre=a, post1=a + gap)[ok], far, W[:1])
        for what in out:
            out[what].append(float(r[what][0][0] - r[what][1][0]))
    return out


def checks(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    """Attempts to break the four results; none changes a verdict."""
    from picopast import moving_normal as M

    cfg = cfg or load_config()
    d = C.inputs(cfg)
    sc = C.scene_for(d)
    W, crossed, far = C.year_weights(len(sc["years"]), n_boot), C.crossed(sc), sc["cell_dist"] > H.FREE_KM
    hot, normal = sc["hw_cells"] >= storms.HOT, sc["hw_cells"] < storms.NORMAL
    k = cube(H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"]), sc)
    y = within_years(k)
    b = M.build(cfg)
    flat = M.with_flags(d, b["flat"], b["days"])["hw"][:, sc["cells"]]
    onset = by_onset(k, hot, normal, W)
    was = sc["hw_cells"][crossed["pre"].to_numpy(), crossed["cell"].to_numpy()]
    heat = {"only within the same year": in_heatwaves(y, hot, normal, W),
            "heatwaves counted without the warming trend": in_heatwaves(k, flat >= storms.HOT, flat < storms.NORMAL, W),
            "heatwave just begun": onset["just begun"], "heatwave going on": onset["going on"]}
    storm = {"only within the same year": after_storms(y, crossed, far, W),
             "water not in a heatwave before the storm": after_storms(k, crossed[was < storms.NORMAL], far, W),
             "water in a heatwave before the storm": after_storms(k, crossed[was >= storms.HOT], far, W)}
    out = {"heatwave": {n: {w: words(r[w]) for w in (LOSE, GAIN)} for n, r in heat.items()},
           "cyclone": {n: {w: words(r[w]) for w in (LOSE, GAIN)} for n, r in storm.items()},
           "storms_in_wrong_years": wrong_years(k, crossed, far, W)}
    path = OUT / "tipping.json"
    res = json.loads(path.read_text())
    res["post_hoc"] = out
    path.write_text(json.dumps(res, indent=1, default=float))
    return out
