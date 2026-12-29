"""The numbers of the paper: two effects and one balance in every ocean (``docs/paper/analysis_plan.md``).

    python -m picopast.two_extremes.run "North Indian"       # the ocean the idea comes from; it goes first
    python -m picopast.two_extremes.run others               # the five oceans of the tests, then everything that joins them
    python -m picopast.two_extremes.run noaa                 # one more variation: NOAA's own heatwave maps
    python -m picopast.two_extremes.run aqua                 # one satellite sensor alone, beside OC-CCI at the same places and times
    python -m picopast.two_extremes.run year                 # does one year decide? every year left out in turn, and the record years
    python -m picopast.two_extremes.run history              # reach of both since 1982
    python -m picopast.two_extremes.run growth               # is the spread of heatwaves the warming? days in them with and without it
    python -m picopast.two_extremes.run waters               # size, storms and coverage of each ocean
    python -m picopast.two_extremes.run places               # the balance on the map, after all oceans
    python -m picopast.two_extremes.run known                # does the method return a lift that was put in? every ocean
    python -m picopast.two_extremes.run overlap              # what is still missing then: storms in the wake of another storm
    python -m picopast.two_extremes.run planned              # all six oceans exactly as planned, before the correction of 28 December 2026
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from functools import lru_cache
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from picopast.two_extremes import balance as B
from picopast.two_extremes import stage, world

HOME = "North Indian"
TESTED = tuple(n for n in world.BASINS if n != HOME)
MEASURES = ("chl", "bbp")
MOVES = tuple(range(1, stage.YEARS))                    # wrong years: moved by 1 to 27
STRONG_KT = 64.0
CARBON = (13_000.0, 0.00035)                            # mg C per m3 from backscatter at 443 nm
SHORT_LAGS = 5                                          # 40 days
EARLY = 4                                               # the check of the weeks before an event: 32 days
WIDE = (*B.RINGS, B.FAR_KM)                             # storms out to where the comparison water begins
PLANNED, FREE = "planned", "free"                       # the normal: mean of all years, or of water without the two extremes
PASSES, CLOSE = 10, 0.01                                # the second is found in passes, until the gain changes by less than 1%
KNOWN = np.log10(1 + np.array([15, 15, 6, 4, 3, 2, 1, 1, 1]) / 100) * np.array([1.0, 0.65, 0.4])[:, None]     # a made-up lift, rings x lags
NOISE = (7, 17)                                         # years by which real chlorophyll is moved to serve as noise around it
HALVES = (("1998-2011", 0, 14), ("2012-2025", 14, 28))
RECORD = (2023, 2024)                                   # the hottest years; the check "does one year decide" leaves them out
SENSOR = (5, 24)                                        # the years of the check with one satellite sensor, 2003 to 2021
ZONES = {"zone": 0.5, "quarter": 0.75}                  # hospitable water: richer than this share of its ocean (``zones``)
RESULTS = world.OUT / "results"
AS_PLANNED = world.OUT / "results_as_planned"           # the analysis as it was written before the first result; the verdicts are its own
WORKERS = 8


@dataclass(frozen=True)
class Job:
    """One regression: what is explained, by what, with which choices. The defaults are the main analysis."""

    ocean: str
    what: str                                           # "heat", "lift", or "panel": all storms and heatwaves in one regression
    y: str = "chl"                                      # chl, bbp, carbon, hot (share of heatwave days), warm (temperature), zone or quarter
    lag: int = 0
    moved: int = 0                                      # years by which the heatwaves ("heat") or the storms ("lift") are moved
    rings: tuple[float, ...] = B.RINGS
    hot: str = "hot"                                    # or hot_flat: heatwaves without each cell's warming trend
    strong: bool = False
    bands: bool = False                                 # period means inside 10 degree bands of latitude
    boxes: bool = False                                 # period means inside boxes of 10 degrees of latitude by 30 of longitude
    means: bool = True
    flat: bool = False                                  # each cell's own trend in y taken out
    by_heat: bool = False
    max_lat: float = 35.0
    after: int = 1                                      # periods over which a heatwave may act, 1: only while it lasts
    also: str = ""                                      # a second share of days with its own slope: strong (heatwaves) or cold (spells)
    within: bool = False                                # the mean of every cell in every year taken out too
    early: int = 0                                      # periods by which every storm is said to have come before it did
    ahead: int = 0                                      # periods to come whose heatwave days get slopes of their own
    normal: str = FREE                                  # what the values are compared with: planned, free, or the state after a pass


# ---------------------------------------------------------------- one regression, in a worker

@lru_cache(maxsize=1)
def _ocean(name: str) -> dict:
    return stage.load(name)


@lru_cache(maxsize=1)
def _values(ocean: str, y: str, flat: bool, normal: str) -> np.ndarray:
    d = _ocean(ocean)
    if y in d and not flat and normal == PLANNED:
        return d[y]
    own = None if normal == PLANNED else np.load(_own_file(ocean, y, normal))["own"]
    return np.concatenate([_piece(d, y, flat, slice(k, k + 4000), own) for k in range(0, d["cell"].size, 4000)], axis=1)


def _piece(d: dict, y: str, flat: bool, cells: slice, own: np.ndarray | None = None) -> np.ndarray:
    """Some cells at a time, so that eight workers side by side fit into the memory. ``own``: what the extremes themselves add to the
    normal of every cell and slot (``clean``); given back to the values, they are left relative to water without the extremes."""
    if y.startswith("made"):
        a = _made_up(d, y, cells)
    elif y == "carbon":
        a = np.asarray(d["bbp"][:, cells])
        raw = (a.reshape(-1, stage.SLOTS, a.shape[1]) + d["bbp_normal"][:, cells][None]).reshape(a.shape)
        c = CARBON[0] * (10.0**raw - CARBON[1])
        x = np.where(c > 0, np.log10(np.where(c > 0, c, 1.0)), np.nan).astype(np.float32)
        a = stage.anomaly(x, stage.normal_of(x))
    elif y in ZONES:                                                               # 1 or 0 against the share of time that is usual there
        a = np.asarray(d["chl"][:, cells])
        rich = (a.reshape(-1, stage.SLOTS, a.shape[1]) + d["chl_normal"][:, cells][None]).reshape(a.shape) > d["levels"][list(ZONES).index(y)]
        x = np.where(np.isfinite(a), rich, np.nan).astype(np.float32)
        a = stage.anomaly(x, stage.normal_of(x))
    else:
        a = np.asarray(d[y][:, cells])
    if own is not None:
        if y in ("hot", "warm"):                                                   # not relative to the years of the study yet
            a = stage.anomaly(a, stage.normal_of(a))
        a = (a.reshape(-1, stage.SLOTS, a.shape[1]) + own[None, :, cells]).reshape(a.shape)
    return stage.without_trend(a) if flat else a


def _made_up(d: dict, y: str, cells: slice) -> np.ndarray:
    """"made 7": chlorophyll of a year 7 years off, which knows nothing of the storms of the day. "made 7 +": the same with the known lift
    after every passage, relative to its own normal like any record."""
    a = np.asarray(d["chl"][:, cells])
    x = np.where(np.isfinite(a), np.roll(a, stage.SLOTS * int(y.split()[1]), axis=0), np.nan)
    if y.endswith("+"):
        x = x + _effect(B.ring_of(np.asarray(d["near"][:, cells])), KNOWN)
    return stage.anomaly(x.astype(np.float32), stage.normal_of(x))


def _effect(ring: np.ndarray, theta: np.ndarray) -> np.ndarray:
    """Sum of the lifts of all storms of the last nine periods, for every cell and period."""
    table, e = np.vstack([theta, np.zeros((1, theta.shape[1]))]).astype(np.float32), np.zeros(ring.shape, np.float32)
    for lag in range(theta.shape[1]):
        e[lag:] += table[ring[:ring.shape[0] - lag], lag]                          # ring -1, no storm, is the row of zeros at the end
    return e


def _own_file(ocean: str, y: str, normal: str):
    return stage.folder(ocean) / "normal" / f"{y.replace(' ', '_')}_{normal}.npz"


def own_share(task: tuple) -> None:
    """What heatwaves (a step) and storms (lifts out to 500 km) add to the normal of every cell and slot of the year: their effect on
    every value there is, averaged over the years exactly as the normal is."""
    ocean, y, beta, theta, normal = task
    d, out = _ocean(ocean), []
    for k in range(0, d["cell"].size, 4000):
        cells = slice(k, k + 4000)
        e = beta * np.nan_to_num(d["hot"][:, cells]) + _effect(B.ring_of(np.asarray(d["near"][:, cells]), WIDE), theta)
        out.append(stage.normal_of(np.where(np.isfinite(_piece(d, y, False, cells)), e, np.nan).astype(np.float32)))
    np.savez(_own_file(ocean, y, normal), own=np.concatenate(out, axis=1), beta=beta, theta=theta)


def group_of(lat: np.ndarray, lon: np.ndarray, boxes: bool) -> np.ndarray:
    """The band of 10 degrees of latitude of every cell (from 5 on, each hemisphere for itself), or its box of 10 by 30 degrees."""
    band = ((np.abs(lat) - 5) // 10).astype(int)
    return band + 10 * (np.mod(lon, 360) // 30).astype(int) if boxes else band


@lru_cache(maxsize=2)
def _far(ocean: str) -> np.ndarray:
    return B.running(np.asarray(_ocean(ocean)["near"]) < B.FAR_KM)


def sums(job: Job) -> dict[str, np.ndarray]:
    d = _ocean(job.ocean)
    n = d["cell"].size if job.max_lat > stage.MAX_LAT else int(d["inner"])
    y, h, near, w = _values(job.ocean, job.y, job.flat, job.normal)[:, :n], d[job.hot][:, :n], d["near"][:, :n], d["area"][:n]
    group = group_of(d["lat"][:n], d["lon"][:n], job.boxes) if job.bands or job.boxes else None
    if job.what == "panel":
        h, near = (np.roll(x, stage.SLOTS * job.moved, axis=0) if job.moved else x for x in (h, near))
        A, b = B.panel_sums(y, h, B.ring_of(near, job.rings), w, d["block"], len(job.rings))
        return {"A": A, "b": b}
    if job.what == "heat":
        if job.moved:
            h = np.roll(h, stage.SLOTS * job.moved, axis=0)
        if job.within:
            A, b = B.heat_sums_within(y, h, B.ring_of(near), w, d["block"])
            return {"A": A, "b": b}
        also = np.asarray(d[job.also][:, :n]) if job.also else None
        if job.also == "strong":
            h = h - also                                                            # the other days of a heatwave
        A, b = B.heat_sums(y, h, B.ring_of(near), w, d["block"], group=group, means=job.means, after=job.after, also=also, ahead=job.ahead)
        return {"A": A, "b": b}
    barred = None
    if job.moved or job.early:
        near, barred = np.roll(near, stage.SLOTS * job.moved - job.early, axis=0), _far(job.ocean)[:, :n]
        if job.early:
            near[-job.early:] = np.inf                                                # the storms of the record's start do not belong at its end
    strong = d["wind"][:, :n] >= STRONG_KT if job.strong else None
    return B.lift_sums(y, h, near, w, d["block"], job.lag, job.rings, barred, group, job.by_heat, strong, job.means)


def exposures(ocean: str, rings: tuple[float, ...] = B.RINGS, hot: str = "hot", strong: bool = False, max_lat: float = 35.0,
              worth: str | None = None, once: bool = False) -> tuple[np.ndarray, np.ndarray, float]:
    """Area x days in heatwaves and after passages, per year and per ring and lag, and the study waters (km2, or mg/m3 x km2)."""
    d = _ocean(ocean)
    n = d["cell"].size if max_lat > stage.MAX_LAT else int(d["inner"])
    near, w, v = np.asarray(d["near"][:, :n]), d["area"][:n], None
    if strong:
        near = np.where(d["wind"][:, :n] >= STRONG_KT, near, np.inf)
    if worth:
        v = np.nan_to_num(10.0 ** d[f"{worth}_normal"][:, :n])
    H, S = B.exposure(d[hot][:, :n], B.ring_of(near, rings), w, stage.lengths().astype(float), d["block"], rings=len(rings), worth=v, once=once)
    return H, S, float(w.sum() if v is None else (w * v).sum(axis=1).mean())


# ---------------------------------------------------------------- from sums to numbers

def years_drawn(first: int = 0, last: int = stage.YEARS) -> np.ndarray:
    """Draws of whole years; with a range, only years of that range, drawn independently of other ranges."""
    W = np.zeros((B.N_BOOT + 1, stage.YEARS))
    W[:, first:last] = B.weights(last - first, B.N_BOOT, B.SEED + first)
    return W


def changed(early: dict, late: dict) -> dict:
    """Loss, gain and share given back: the second half of the record minus the first, from the draws of both. The share only where both can be read."""
    out = {k: B.summary(late[k] - early[k]) for k in ("loss", "gain")}
    clear = all(np.percentile(h[k][1:], 2.5) > 0 for h in (early, late) for k in ("loss", "gain"))
    if clear:
        with np.errstate(divide="ignore", invalid="ignore"):
            r = [np.where(h["loss"] > 0, h["gain"] / h["loss"], np.nan) for h in (early, late)]
        out["share"] = B.summary(r[1] - r[0])
    return out


def wrong(d: np.ndarray, moved: np.ndarray) -> float:
    """How much wider than the draws of years the wrong years spread around 0; never below 1."""
    return float(max(1.0, np.sqrt(np.mean(np.square(moved))) / d[1:].std()))


def lifts(got: list[dict], W: np.ndarray, rings: int) -> np.ndarray:
    return np.stack([B.solve(g["A"], g["b"], W)[:, :rings] for g in got], axis=2)


def plan_of(ocean: str, y: str, normal: str = FREE) -> dict[str, list[Job]]:
    """Every regression of one ocean and one measure, by the name of the version it belongs to: the heatwave step first, then the lags."""
    heat, lift = (Job(ocean, what, y, normal=normal) for what in ("heat", "lift"))
    lags = lambda j: [replace(j, lag=k) for k in range(B.LAGS)]                                        # noqa: E731
    panel = Job(ocean, "panel", y, rings=WIDE, normal=PLANNED)                                         # takes the means of the storms out itself
    out = {"main": [heat, *lags(lift)], "100 km": lags(replace(lift, rings=(100.0,))), "200 km": lags(replace(lift, rings=(100.0, 200.0))),
           "500 km": lags(replace(lift, rings=WIDE)), "as planned": lags(replace(lift, normal=PLANNED)),
           "all storms at once": [replace(panel, moved=k) for k in (0, *MOVES[::3])],
           "hurricanes": lags(replace(lift, strong=True)),
           "heatwaves without the warming trend": [replace(heat, hot="hot_flat"), *lags(replace(lift, hot="hot_flat"))],
           "no period means": [replace(heat, means=False), *lags(replace(lift, means=False))],
           "bands of latitude": [replace(heat, bands=True), *lags(replace(lift, bands=True))],
           "boxes of 10 by 30 degrees": [replace(heat, boxes=True), *lags(replace(lift, boxes=True))],
           "to 40 degrees": [replace(heat, max_lat=40.0), *lags(replace(lift, max_lat=40.0))],
           "own trend removed": [replace(heat, flat=True), *lags(replace(lift, flat=True))],
           "72 days for heatwaves too": [replace(heat, after=B.LAGS)], "heat before the storm": lags(replace(lift, by_heat=True)),
           "strong": [replace(heat, also="strong")], "cold": [replace(heat, also="cold")], "same place, same year": [replace(heat, within=True)],
           "weeks before a storm": [replace(lift, early=EARLY, lag=k) for k in range(EARLY)], "weeks before a heatwave": [replace(heat, ahead=EARLY)]}
    if y == "bbp":
        out["carbon"] = [replace(heat, y="carbon"), *lags(replace(lift, y="carbon"))]
    for k in MOVES:
        out[f"moved {k}"] = [replace(heat, moved=k), *lags(replace(lift, moved=k))]
    return out


def compose(ocean: str, y: str, got: dict[str, list[dict]], scale: float | None = None, into: Path | None = None) -> dict:
    """The balance of one ocean and one measure, and every variation of it. ``scale``: by how much the cleaned normal scales the gain up;
    the interval grows with it. It belongs to the storms of an ocean and is taken from chlorophyll for both measures. The draws are
    saved to the folder ``into``."""
    W, m, T = years_drawn(), len(B.RINGS), float(stage.YEARS)
    H, S, waters = exposures(ocean)
    beta = B.solve(got["main"][0]["A"], got["main"][0]["b"], W)[:, 0]
    theta = lifts(got["main"][1:], W, m)
    one = np.ones((1, stage.YEARS))
    passed = S.sum(axis=0) / T
    heat_moved = np.array([B.solve(got[f"moved {k}"][0]["A"], got[f"moved {k}"][0]["b"], one)[0, 0] for k in MOVES])
    lift_moved = np.stack([lifts(got[f"moved {k}"][1:], one, m)[0] for k in MOVES])
    gain_moved = (lift_moved * passed).sum(axis=(1, 2))
    gain_planned = float((lifts(got["as planned"], one, m)[0] * passed).sum())
    if scale is None:
        scale = max(1.0, float((theta[0] * passed).sum()) / gain_planned) if gain_planned > 0 else 1.0
    wider = wrong(beta, heat_moved), wrong((theta * passed).sum(axis=(1, 2)), gain_moved)
    widen = (wider[0], wider[1] * scale)

    def bal(b, t, H, S, waters, W=W, years=T):
        return B.balance(b, t, H, S, W, years, waters, widen)

    main = bal(beta, theta, H, S, waters)
    draws = main.pop("draws")
    cell_wide = scale * np.maximum(1.0, np.sqrt(np.mean(lift_moved**2, axis=0)) / theta[1:].std(axis=0))
    out = {"main": main, "widen": {"heatwave": widen[0], "cyclone": widen[1], "wrong_years": wider[1], "scale": scale}, "gain_as_planned": gain_planned,
           "beta": B.summary(beta, widen[0]), "beta_years_only": B.summary(beta),
           "theta": [[B.summary(theta[:, r, k], cell_wide[r, k]) for k in range(B.LAGS)] for r in range(m)],
           "moved": {"heatwave": heat_moved.tolist(), "cyclone": gain_moved.tolist()},
           "used": [(g["used"].sum(axis=0) / np.maximum(g["seen"].sum(axis=0), 1e-9)).tolist() for g in got["main"][1:]],
           "passed": passed.tolist(), "waters_km2": waters}
    more = {}
    v = exposures(ocean, worth="chl")
    more["weighted by normal chlorophyll"] = bal(beta, theta, *v)
    more["wakes counted once"] = bal(beta, theta, H, exposures(ocean, once=True)[1], waters)
    more["40 days"] = bal(beta, theta[:, :, :SHORT_LAGS], H, S[:, :, :SHORT_LAGS], waters)
    for name, rings in (("100 km", (100.0,)), ("200 km", (100.0, 200.0))):
        more[name] = bal(beta, lifts(got[name], W, len(rings)), H, exposures(ocean, rings)[1], waters)
    more["hurricanes"] = bal(beta, lifts(got["hurricanes"], W, m), H, exposures(ocean, strong=True)[1], waters)
    more["500 km"] = bal(beta, lifts(got["500 km"], W, len(WIDE)), H, exposures(ocean, WIDE)[1], waters)
    # one regression with all storms: its step for heatwaves, and the whole lift, h left out, so that heatwave days that storms end count
    both, whole = zip(*[_panel(g, W if i == 0 else one, m) for i, g in enumerate(got["all storms at once"])])
    spread = wrong(both[0], np.array([b[0] for b in both[1:]])), wrong((whole[0] * passed).sum(axis=(1, 2)), np.array([(t[0] * passed).sum() for t in whole[1:]]))
    more["all storms at once"] = B.balance(both[0], whole[0], H, S, W, T, waters, spread)
    for name, hot, lat in (("heatwaves without the warming trend", "hot_flat", 35.0), ("no period means", "hot", 35.0), ("bands of latitude", "hot", 35.0),
                           ("boxes of 10 by 30 degrees", "hot", 35.0), ("to 40 degrees", "hot", 40.0), ("own trend removed", "hot", 35.0), ("carbon", "hot", 35.0)):
        if name in got:
            e = exposures(ocean, hot=hot, max_lat=lat)
            more[name] = bal(B.solve(got[name][0]["A"], got[name][0]["b"], W)[:, 0], lifts(got[name][1:], W, m), *e)
    slopes = B.solve(got["72 days for heatwaves too"][0]["A"], got["72 days for heatwaves too"][0]["b"], W)[:, :B.LAGS]
    more["72 days for heatwaves too"] = bal(slopes.sum(axis=1), theta, H, S, waters)
    out["after_heatwaves"] = [B.summary(x, widen[0]) for x in slopes.T]
    more["same place, same year"] = bal(B.solve(got["same place, same year"][0]["A"], got["same place, same year"][0]["b"], W)[:, 0], theta, H, S, waters)
    # heatwaves by their strength, and cold spells beside heatwaves
    by = B.solve(got["strong"][0]["A"], got["strong"][0]["b"], W)
    more["strong heatwaves only"] = bal(by[:, 1], theta, exposures(ocean, hot="strong")[0], S, waters)
    out["by_strength"] = {"moderate": B.summary(by[:, 0], widen[0]), "strong": B.summary(by[:, 1], widen[0]), "difference": B.summary(by[:, 1] - by[:, 0], widen[0])}
    C, spells = exposures(ocean, hot="cold")[0][:, None, None], {}
    for name, U in (("all", W), *((k, years_drawn(a, b)) for k, a, b in HALVES)):
        two = B.solve(got["cold"][0]["A"], got["cold"][0]["b"], U)
        spells[name] = B.balance(two[:, 0], two[:, 1, None, None], H, C, U, T, waters, (widen[0], widen[0]))
        if name == "all":
            more["against neither"] = bal(two[:, 0], theta, H, S, waters)
    cold = [spells[k]["draws"] for k, _, _ in HALVES]
    out["cold_spells"] = {k: {a: b for a, b in r.items() if a != "draws"} for k, r in spells.items()} | {"change": changed(*cold)}
    parts = []
    for name, a, b in HALVES:
        U = years_drawn(a, b)
        more[name] = bal(B.solve(got["main"][0]["A"], got["main"][0]["b"], U)[:, 0], lifts(got["main"][1:], U, m), H, S, waters, U, T)
        parts.append(more[name]["draws"])
    out["change"] = changed(*parts)
    # does a heatwave before the storm change the lift? one extra slope per lag, averaged over the water passed at that lag
    extra = np.stack([B.solve(g["A"], g["b"], W)[:, m + 2] for g in got["heat before the storm"]], axis=1)
    by_lag = passed.sum(axis=0) / passed.sum()
    out["heat_before"] = B.summary(extra @ by_lag, widen[1])
    # was the water different in the four periods before the event? rings by the area passed; from the longest time before to the shortest
    early = np.einsum("dkr,r->dk", np.stack([B.solve(g["A"], g["b"], W)[:, :m] for g in got["weeks before a storm"]], axis=1), passed.sum(axis=1) / passed.sum())
    ahead = B.solve(got["weeks before a heatwave"][0]["A"], got["weeks before a heatwave"][0]["b"], W)[:, EARLY:0:-1]
    more["less the difference 32 days before"] = bal(beta - ahead[:, 0], theta, H, S, waters)
    out["weeks_before"] = {"storm": [B.summary(x, widen[1]) for x in early.T], "storm_mean": B.summary(early.mean(axis=1), widen[1]),
                           "heatwave": [B.summary(x, widen[0]) for x in ahead.T]}
    out["variations"] = {k: {a: b for a, b in r.items() if a != "draws"} for k, r in more.items()}
    np.savez((into or RESULTS) / f"{stage.folder(ocean).name}_{y}.npz", beta=beta, theta=theta, loss=draws["loss"], gain=draws["gain"], heat_moved=heat_moved,
             lift_moved=lift_moved, H=H, S=S, versions=list(more), **{f"versions_{k}": np.stack([r["draws"][k] for r in more.values()]) for k in ("loss", "gain")},
             **{f"{k}_{when}": d[k] for when, d in zip(("early", "late"), parts) for k in ("loss", "gain")},
             **{f"{k}_cold{when}": d[k] for when, d in zip(("", "_early", "_late"), (spells["all"]["draws"], *cold)) for k in ("loss", "gain")})
    return out


def _panel(g: dict, W: np.ndarray, m: int) -> tuple[np.ndarray, np.ndarray]:
    """From the sums of all storms at once: the heatwave step, and the lifts (rings x lags) without h among the terms."""
    t = B.solve(g["A"][:, 1:, 1:], g["b"][:, 1:], W)
    return B.solve(g["A"], g["b"], W)[:, 0], t.reshape(len(t), B.LAGS, -1).transpose(0, 2, 1)[:, :m]


def mirror(ocean: str, got: dict[str, list[dict]], beta_chl: np.ndarray, scale: float = 1.0) -> dict:
    """The same two regressions for temperature, and the heatwave days that storms end (worth: their number x the heatwave step)."""
    W, m, T = years_drawn(), len(B.RINGS), float(stage.YEARS)
    _, S, _ = exposures(ocean)
    passed = np.tensordot(W, S, 1) / T
    warm = lifts(got["warm"][1:], W, m)
    ended = lifts(got["ended"], W, m)
    days = (ended * passed).sum(axis=(1, 2))
    warmth = {k: B.summary(B.solve(got[g][0]["A"], got[g][0]["b"], W)[:, 0]) for k, g in (("heatwave_warmth", "warm"), ("heatwave_warmth_in_boxes", "boxes")) if g in got}
    return {**warmth,
            "cooling": [[B.summary(warm[:, r, k], scale) for k in range(B.LAGS)] for r in range(m)],
            "ended": [[B.summary(ended[:, r, k], scale) for k in range(B.LAGS)] for r in range(m)],
            "heatwave_km2_days_ended_per_year": B.summary(-days, scale), "worth": B.summary(days * beta_chl, scale)}


# ---------------------------------------------------------------- everything

def one(job: Job) -> dict:
    return sums(job)


def clean(ocean: str, pool, measures: tuple[str, ...] = (*MEASURES, "carbon", "warm", "hot"), told: int = len(WIDE)) -> dict[str, list[float]]:
    """The normal of water without the two extremes. A mean over all years contains the blooms of the storms and the losses of the
    heatwaves, so part of them is hidden where they are frequent. In passes: find the effects, take their share out of the normal,
    find them again, until the gain (storms out to 500 km) stands still. Returns the gain of every pass within the first ``told`` rings,
    all of them unless said otherwise; the first pass is that of the plan."""
    (stage.folder(ocean) / "normal").mkdir(exist_ok=True)
    passed, one_draw = exposures(ocean, WIDE)[1].sum(axis=0) / stage.YEARS, np.ones((1, stage.YEARS))
    gains, inner, normal, left = {y: [] for y in measures}, {y: [] for y in measures}, PLANNED, list(measures)
    for k in range(PASSES):
        jobs = [j for y in left for j in (Job(ocean, "heat", y, normal=normal), *[Job(ocean, "lift", y, lag=i, rings=WIDE, normal=normal) for i in range(B.LAGS)])]
        got, tasks = list(pool.map(one, jobs, chunksize=2)), []
        for i, y in enumerate(left):
            g = got[i * (B.LAGS + 1):(i + 1) * (B.LAGS + 1)]
            beta, theta = B.solve(g[0]["A"], g[0]["b"], one_draw)[0, 0], lifts(g[1:], one_draw, len(WIDE))[0]
            gains[y].append(float((theta * passed).sum()))
            inner[y].append(float((theta * passed)[:told].sum()))
            tasks.append((ocean, y, 0.0 if y == "hot" or y.startswith("made") else float(beta), theta, f"pass{k}"))
        list(pool.map(own_share, tasks))
        still = [y for y in left if k + 1 < PASSES and (k == 0 or abs(gains[y][-1] - gains[y][-2]) > CLOSE * abs(gains[y][-1]))]
        for y in left:
            if y not in still:
                _own_file(ocean, y, f"pass{k}").rename(_own_file(ocean, y, FREE))
            if k:
                _own_file(ocean, y, normal).unlink()
        normal, left = f"pass{k}", still
        if not left:
            break
    return inner


def known(pool) -> dict:
    """Does the method return a lift that was put in? The known lift after every real passage on top of chlorophyll of a wrong year, once with
    it and once without; the difference within 300 km, as in every gain of the study, over what was put in, with the normal of the plan and
    with the cleaned one."""
    out = {}
    for name in saved():
        put = float((KNOWN * exposures(name)[1].sum(axis=0) / stage.YEARS).sum())
        g = clean(name, pool, tuple(f"made {k}{plus}" for k in NOISE for plus in ("", " +")), told=len(B.RINGS))
        out[name] = {kind: [(g[f"made {k} +"][i] - g[f"made {k}"][i]) / put for k in NOISE] for kind, i in ((PLANNED, 0), (FREE, -1))}
        for f in (stage.folder(name) / "normal").glob("made_*.npz"):
            f.unlink()
        print(name, out[name], flush=True)
    (RESULTS / "known.json").write_text(json.dumps(out, indent=1))
    return out


def overlap(step: int = 9) -> dict:
    """What is still missing after the correction? The known lift on top of a perfect normal, every ninth cell: the part that comes back from
    all passages of the study, and from passages over water that no storm had touched in the 72 days before."""
    out, one_draw = {}, np.ones((1, stage.YEARS))
    for name in saved():
        d = stage.load(name)
        pick = slice(0, int(d["inner"]), step)
        near, h, w, a = np.asarray(d["near"][:, pick]), np.asarray(d["hot"][:, pick]), np.asarray(d["area"][pick]), np.asarray(d["chl"][:, pick])
        ring = B.ring_of(near)
        passed = B.exposure(h, ring, w, stage.lengths().astype(float), d["block"])[1].sum(axis=0)
        lift, out[name] = _effect(ring, KNOWN), {}
        for kind, untouched in (("all passages", False), ("untouched water", True)):
            gain = {}
            for k in NOISE:
                noise = np.where(np.isfinite(a), np.roll(a, stage.SLOTS * k, axis=0), np.nan)
                for plus, y in ((0, noise), (1, noise + lift)):
                    parts = [B.lift_sums(y, h, near, w, d["block"], lag, untouched=untouched) for lag in range(B.LAGS)]
                    gain[k, plus] = float((lifts(parts, one_draw, len(B.RINGS))[0] * passed).sum())
            out[name][kind] = [(gain[k, 1] - gain[k, 0]) / float((KNOWN * passed).sum()) for k in NOISE]
        print(name, out[name], flush=True)
    (RESULTS / "overlap.json").write_text(json.dumps(out, indent=1))
    return out


def ocean(name: str, pool: ProcessPoolExecutor, normal: str = FREE) -> dict:
    """All regressions of one ocean, side by side, then its numbers."""
    passes, into = (clean(name, pool), RESULTS) if normal == FREE else ({}, AS_PLANNED)
    plans = {y: plan_of(name, y, normal) for y in MEASURES}
    warm, ended = (Job(name, "lift", y, normal=normal) for y in ("warm", "hot"))
    plans["warm"] = {"warm": [replace(warm, what="heat"), *[replace(warm, lag=k) for k in range(B.LAGS)]],
                     "ended": [replace(ended, lag=k) for k in range(B.LAGS)], "boxes": [replace(warm, what="heat", boxes=True)]}
    jobs = list(dict.fromkeys(j for p in plans.values() for js in p.values() for j in js))
    jobs.sort(key=lambda j: (j.y, j.normal, j.flat, j.what))                    # the same arrays one after the other
    done = dict(zip(jobs, pool.map(one, jobs, chunksize=4)))
    into.mkdir(parents=True, exist_ok=True)
    res, scale = {}, None
    for y in MEASURES:
        res[y] = compose(name, y, {k: [done[j] for j in js] for k, js in plans[y].items()}, scale, into)
        scale = res["chl"]["widen"]["scale"]
        res[y]["passes"] = passes.get(y, [])
    beta = np.load(into / f"{stage.folder(name).name}_chl.npz")["beta"]
    res["mirror"] = mirror(name, {k: [done[j] for j in js] for k, js in plans["warm"].items()}, beta, scale)
    (into / f"{stage.folder(name).name}.json").write_text(json.dumps(res, indent=1))
    return res


def holm(p: list[float]) -> list[float]:
    order, out, last = np.argsort(p), [0.0] * len(p), 0.0
    for i, k in enumerate(order):
        last = max(last, min(1.0, (len(p) - i) * p[k]))
        out[k] = last
    return out


def verdicts(res: dict[str, dict]) -> dict:
    """H1 to H3 in the five oceans of the test, and what becomes of the claim."""
    def word(s: dict, p: float, holds_above: bool, at: float = 0.0) -> str:
        if p < 0.05 and (s["lo"] > at or s["hi"] < at):
            return "holds" if (s["lo"] > at) == holds_above else "contradicted"
        return "cannot tell"

    names = [n for n in TESTED if n in res]
    main = {n: res[n]["chl"]["main"] for n in names}
    p1, p2, p3 = (holm(x) for x in ([res[n]["chl"]["beta"]["p"] for n in names], [main[n]["gain"]["p"] for n in names], [main[n]["net"]["p"] for n in names]))
    out = {}
    for i, n in enumerate(names):
        r = main[n]
        h3 = word(r["share"], p3[i], False, 1.0) if r["readable"] else "cannot tell"
        out[n] = {"H1": {"word": word(res[n]["chl"]["beta"], p1[i], False), "p": p1[i]}, "H2": {"word": word(r["gain"], p2[i], True), "p": p2[i]},
                  "H3": {"word": h3, "p": p3[i], "readable": r["readable"]}}
    not_below = [n for n in names if out[n]["H3"]["word"] != "holds"]
    return {"oceans": out, "not_below_one": not_below, "claim_stands": len(not_below) <= 1,
            "largest_share": max(names, key=lambda n: main[n]["share"]["estimate"])}


def share_of(d: dict[str, np.ndarray]) -> dict:
    """Loss, gain and share given back from draws of the first two."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(d["loss"] > 0, d["gain"] / d["loss"], np.inf)
    lo, hi = np.percentile(r[1:], [2.5, 97.5], method="inverted_cdf")
    return {"share": {"estimate": float(r[0]), "lo": float(lo), "hi": float(hi)}, "gain": B.summary(d["gain"]), "loss": B.summary(d["loss"])}


def together(res: dict[str, dict], where: Path | None = None) -> dict:
    """Total gain over total loss in all six oceans, with the same years drawn everywhere; the same in every version of the analysis."""
    out = {}
    for y in MEASURES:
        z = [dict(np.load((where or RESULTS) / f"{stage.folder(n).name}_{y}.npz")) for n in res]
        draws = lambda when, z=z: {k: sum(x[k + when] for x in z) for k in ("gain", "loss")}                # noqa: E731
        for key, tag in ((y, ""), (f"{y}, cold spells", "_cold")):
            early, late = draws(f"{tag}_early"), draws(f"{tag}_late")
            out[key] = share_of(draws(tag)) | {HALVES[0][0]: share_of(early), HALVES[1][0]: share_of(late), "change": changed(early, late)}
        out[y]["versions"] = {str(k): share_of({w: sum(x[f"versions_{w}"][i] for x in z) for w in ("gain", "loss")}) for i, k in enumerate(z[0]["versions"])}
    return out


def again(pool, name: str, measures: tuple[str, ...], W: np.ndarray, hot: str = "hot") -> dict:
    """The main version of the analysis once more with other data, in every ocean and in all six together, widened as the main result is.
    Measures that the main analysis does not have get their own cleaned normal first. Saved as ``name``.json."""
    out, sums_of = {}, {y: {"loss": 0.0, "gain": 0.0} for y in measures}
    for ocean, r in saved().items():
        new = tuple(y for y in measures if y not in MEASURES)
        if new:
            clean(ocean, pool, new)
        H, S, waters = exposures(ocean, hot=hot)
        out[ocean] = {}
        for y in measures:
            widen = tuple(r["chl" if y in new else y]["widen"][k] for k in ("heatwave", "cyclone"))
            got = list(pool.map(one, [Job(ocean, "heat", y, hot=hot), *[Job(ocean, "lift", y, lag=k, hot=hot) for k in range(B.LAGS)]]))
            beta = B.solve(got[0]["A"], got[0]["b"], W)[:, 0]
            b = B.balance(beta, lifts(got[1:], W, len(B.RINGS)), H, S, W, float(stage.YEARS), waters, widen)
            out[ocean][y] = {k: v for k, v in b.items() if k != "draws"} | {"beta": B.summary(beta, widen[0])}
            sums_of[y] = {k: v + b["draws"][k] for k, v in sums_of[y].items()}
    out["all"] = {y: share_of(d) for y, d in sums_of.items()}
    (RESULTS / f"{name}.json").write_text(json.dumps(out, indent=1))
    return out


def noaa(pool: ProcessPoolExecutor) -> dict:
    """NOAA's heatwave maps in place of ours."""
    return again(pool, "noaa", MEASURES, years_drawn(), "hot_noaa")


def one_sensor(pool: ProcessPoolExecutor) -> dict:
    """Chlorophyll of MODIS-Aqua alone, and OC-CCI at the same places and times (plan, addendum B)."""
    return again(pool, "one_sensor", ("aqua", "same"), years_drawn(*SENSOR))


def one_year(pool) -> dict:
    """Does one year decide (plan, addendum E)? The main version without each year in turn, for the whole record and for the half that the
    year belongs to; and the second half without the record years, with its change from the first. The first draw of a set is the estimate."""
    T, cut, rings, two = stage.YEARS, HALVES[1][1], len(B.RINGS), ("loss", "gain")
    late, keep = np.arange(T) >= cut, np.array([k for k in range(cut, T) if stage.FIRST + k not in RECORD])
    fewer = np.zeros((B.N_BOOT + 1, T))
    fewer[:, keep] = B.weights(keep.size, B.N_BOOT, B.SEED + cut)
    without = 1.0 - np.eye(T)
    sets = {"whole record": np.vstack([np.ones(T), without]), "own half": np.vstack([np.ones(T), without * (late[:, None] == late)]), "fewer": fewer}
    total, out, hot = {k: dict.fromkeys(two, 0.0) for k in ("early", *sets)}, {"left out": list(RECORD)}, 0.0
    for ocean, r in saved().items():
        z, widen = np.load(RESULTS / f"{stage.folder(ocean).name}_chl.npz"), tuple(r["chl"]["widen"][k] for k in ("heatwave", "cyclone"))
        H, S, waters = exposures(ocean)
        got = list(pool.map(one, [Job(ocean, "heat"), *[Job(ocean, "lift", lag=k) for k in range(B.LAGS)]]))
        d = {"early": {k: z[f"{k}_early"] for k in two}}
        for name, W in sets.items():
            b = B.balance(B.solve(got[0]["A"], got[0]["b"], W)[:, 0], lifts(got[1:], W, rings), H, S, W, float(T), waters, widen if name == "fewer" else (1.0, 1.0))
            d[name] = b["draws"]
        if not all(np.isclose(d["whole record"][k][0], z[k][0], rtol=1e-6) for k in two):
            raise ValueError(f"{ocean}: not the data that the saved results come from")
        out[ocean] = share_of(d["fewer"]) | {"change": changed(d["early"], d["fewer"]), "hot": b["reach"]["heatwave"]["estimate"]}
        total, hot = {k: {q: total[k][q] + d[k][q] for q in two} for k in total}, hot + waters * out[ocean]["hot"]
    out["all"] = share_of(total["fewer"]) | {"change": changed(total["early"], total["fewer"]), "hot": hot / sum(exposures(n)[2] for n in saved())}
    out["one year left out"] = {k: (total[k]["gain"] / total[k]["loss"])[1:].tolist() for k in ("whole record", "own half")}
    (RESULTS / "one_year.json").write_text(json.dumps(out, indent=1))
    return out


def history() -> dict:
    """Reach of both extremes in every calendar year since the sea temperature starts, in the study waters of 1998-2025: days in a
    heatwave, and 72 days for every passage within 300 km (one per cell and period), as shares of all days. Days in cold spells beside them."""
    from scipy.stats import theilslopes

    from picopast.config import load_config
    from picopast.two_extremes import passages

    s, p = stage.study(load_config(None)), passages.load(load_config(None))
    first = json.loads((world.OUT / "heat.json").read_text())["first_year"]
    hot, cold = (np.load(world.OUT / f"{k}_year.npy", mmap_mode="r") for k in ("hot", "cold"))
    years, both_ways = np.arange(first, stage.LAST + 1), ("heatwave", "cyclone", "cold")
    day = np.datetime64("1970-01-01") + p["day"].astype("timedelta64[D]")
    year = day.astype("datetime64[Y]").astype(int) + 1970
    slot = np.minimum((day - day.astype("datetime64[Y]").astype("datetime64[D]")).astype(int) // 8, stage.SLOTS - 1)
    length = np.array([366 if y % 4 == 0 else 365 for y in years], float)
    out = {"years": years.tolist()}
    where = np.full(world.LAT.size * world.LON.size, -1)
    for i, name in enumerate(world.BASINS):
        c = np.flatnonzero((s["ocean"] == i) & (np.abs(s["lat"]) <= stage.MAX_LAT))
        where[:] = -1
        where[s["cell"][c]] = np.arange(c.size)
        w = s["area"][c]
        near = np.flatnonzero((p["km"] < world.NEAR_KM) & (year >= first) & (year <= stage.LAST) & (where[p["cell"]] >= 0))
        once = np.unique(((year[near] - first) * stage.SLOTS + slot[near]).astype(np.int64) * c.size + where[p["cell"][near]])
        area = np.bincount(once // c.size // stage.SLOTS, w[once % c.size], years.size)
        reach = dict(zip(both_ways, ((hot[:, c] @ w) / (w.sum() * length), 8.0 * B.LAGS * area / (w.sum() * length), (cold[:, c] @ w) / (w.sum() * length))))
        out[name] = {k: v.tolist() for k, v in reach.items()} | {"area": float(w.sum())}
        for k, v in reach.items():
            m, _, lo, hi = theilslopes(v, years)
            out[name][f"{k}_per_decade"] = {"estimate": 10 * m, "lo": 10 * lo, "hi": 10 * hi}
    total = sum(out[n]["area"] for n in world.BASINS)
    both = {k: sum(np.array(out[n][k]) * out[n]["area"] for n in world.BASINS) / total for k in both_ways}
    out["all"] = {k: v.tolist() for k, v in both.items()}
    for k, v in both.items():
        m, _, lo, hi = theilslopes(v, years)
        out["all"][f"{k}_per_decade"] = {"estimate": 10 * m, "lo": 10 * lo, "hi": 10 * hi}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "history.json").write_text(json.dumps(out, indent=1))
    return out


def growth() -> dict:
    """Is the spread of heatwaves the warming of the sea? The share of area and days in a heatwave in the two halves of the record, as it is and
    with each cell's own warming trend taken out first. A description made on 29 December 2026, after the results; as it is, it must be the published reach."""
    out, total, area = {}, {k: np.zeros(len(HALVES)) for k in ("hot", "hot_flat")}, 0.0
    for name, r in saved().items():
        reach = {}
        for k in total:
            H, _, waters = exposures(name, hot=k)
            reach[k] = [float(H[a:b].sum() / ((b - a) * waters * 365.25)) for _, a, b in HALVES]
            total[k] += waters * np.array(reach[k])
        if not np.allclose(reach["hot"], [r["chl"]["variations"][h]["reach"]["heatwave"]["estimate"] for h, _, _ in HALVES], rtol=1e-6):
            raise ValueError(f"{name}: not the reach that the saved results hold")
        out[name], area = reach, area + waters
    out["all"] = {k: (v / area).tolist() for k, v in total.items()}
    (RESULTS / "growth.json").write_text(json.dumps(out, indent=1))
    return out


def waters() -> dict:
    """What each ocean holds: cells, area, storms that came within 300 km, and how much of the colour and of the passages is seen."""
    from picopast.config import load_config
    from picopast.two_extremes import passages

    p = passages.load(load_config(None))
    t = stage.period_of(np.datetime64("1970-01-01") + p["day"].astype("timedelta64[D]"))
    near = np.flatnonzero((p["km"] < world.NEAR_KM) & (t >= 0))
    where, out = np.zeros(world.LAT.size * world.LON.size, bool), {}
    for name in world.BASINS:
        d = stage.load(name)
        n = int(d["inner"])
        where[:] = False
        where[d["cell"][:n]] = True
        inside = near[where[p["cell"][near]]]
        w = d["area"][:n] / d["area"][:n].sum()
        out[name] = {"cells": n, "million_km2": float(d["area"][:n].sum() / 1e6), "storms": int(np.unique(p["storm"][inside]).size),
                     "normal_chl": float(10 ** (np.nanmean(d["chl_normal"][:, :n], axis=0) @ w)),
                     "seen": {y: float((np.isfinite(d[y][:, :n]) @ w).mean()) for y in MEASURES}}
    out["storms_in_all"] = int(np.unique(p["storm"][near[np.isin(p["cell"][near], np.concatenate([stage.load(n)["cell"][:int(stage.load(n)["inner"])] for n in world.BASINS]))]]).size)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "waters.json").write_text(json.dumps(out, indent=1))
    return out


def smooth(v: np.ndarray, cell: np.ndarray, w: np.ndarray, size: int = 9) -> np.ndarray:
    """Area-weighted mean over the study cells of the same ocean in a square of ``size`` cells (2.25 degrees) around each cell."""
    from scipy.ndimage import uniform_filter

    top, bottom = np.zeros(world.SHAPE), np.zeros(world.SHAPE)
    top.flat[cell], bottom.flat[cell] = v * w, w
    a, b = (uniform_filter(x, size, mode=("constant", "wrap")) for x in (top, bottom))
    return a.flat[cell] / b.flat[cell]


def places(n_draws: int = 500) -> dict:
    """The balance of every cell: its own days in heatwaves and after passages times the effects of its ocean; and the share of each
    ocean's waters in which the gain is larger than the loss. The interval comes from the draws of the effects, widened as everywhere."""
    days, res, out, keep = stage.lengths().astype(float), saved(), {}, {}
    total, over = 0.0, np.zeros(n_draws + 1)
    long = np.append(days, np.full(B.LAGS, 8.0))
    for name, r in res.items():
        d, z = stage.load(name), np.load(RESULTS / f"{stage.folder(name).name}_chl.npz")
        n, widen = int(d["inner"]), r["chl"]["widen"]
        cell, w = d["cell"][:n], d["area"][:n]
        ring = B.ring_of(np.asarray(d["near"][:, :n]))
        hot = days @ np.nan_to_num(d["hot"][:, :n]) / days.sum()
        after = np.stack([np.stack([long[k:k + days.size] @ (ring == q) for k in range(B.LAGS)]) for q in range(len(B.RINGS))]) / days.sum()
        hot = smooth(hot, cell, w)
        after = np.stack([smooth(x, cell, w) for x in after.reshape(-1, n)])                              # (rings x lags, cells)
        beta, theta = z["beta"][:n_draws + 1], z["theta"][:n_draws + 1].reshape(-1, after.shape[0])
        beta, theta = beta[0] + (beta - beta[0]) * widen["heatwave"], theta[0] + (theta - theta[0]) * widen["cyclone"]
        more = np.array([w @ (t @ after > -b * hot) for b, t in zip(beta, theta)])                       # area where the gain is larger, per draw
        keep |= {f"{stage.folder(name).name}_{k}": v for k, v in (("cell", cell), ("loss", -beta[0] * hot), ("gain", theta[0] @ after))}
        out[name] = _part(more / w.sum())
        total, over = total + w.sum(), over + more
    out["all"] = _part(over / total)
    np.savez_compressed(RESULTS / "places.npz", **keep)
    (RESULTS / "places.json").write_text(json.dumps(out, indent=1))
    return out


def _part(x: np.ndarray) -> dict:
    lo, hi = np.percentile(x[1:], [2.5, 97.5])
    return {"estimate": float(x[0]), "lo": float(lo), "hi": float(hi)}


def saved(where: Path | None = None) -> dict[str, dict]:
    return {n: json.loads(f.read_text()) for n in world.BASINS if (f := (where or RESULTS) / f"{stage.folder(n).name}.json").exists()}


def main(argv: list[str]) -> int:
    if argv[0] == "history":
        print(json.dumps({k: v for k, v in history()["all"].items() if k.endswith("decade")}, indent=1))
        return 0
    if argv[0] in ("waters", "places", "overlap", "growth"):
        print(json.dumps({"waters": waters, "places": places, "overlap": overlap, "growth": growth}[argv[0]](), indent=1))
        return 0
    if argv[0] in ("noaa", "aqua"):
        with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
            for n, r in {"noaa": noaa, "aqua": one_sensor}[argv[0]](pool).items():
                print(n, *(f"{y}: {part['share']}" for y, part in r.items()), sep="\n  ")
        return 0
    if argv[0] == "year":
        with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
            print(json.dumps(one_year(pool), indent=1))
        return 0
    if argv[0] == "known":
        with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
            known(pool)
        return 0
    planned = argv[0] == "planned"
    names = (HOME, *TESTED) if planned else TESTED if argv[0] == "others" else (argv[0],)
    normal, where = (PLANNED, AS_PLANNED) if planned else (FREE, RESULTS)
    if planned and saved(AS_PLANNED):
        raise SystemExit(f"{AS_PLANNED} holds the planned analysis already; it is never overwritten.")
    if names[0] != HOME and HOME not in saved():
        raise SystemExit("The North Indian Ocean goes first (analysis plan, section 10).")
    with ProcessPoolExecutor(WORKERS, mp_context=get_context("spawn")) as pool:
        for n in names:
            r = ocean(n, pool, normal)["chl"]
            s = r["main"]["share"]
            print(f"{n}: heatwave step {r['beta']['estimate']:+.3f} [{r['beta']['lo']:+.3f}, {r['beta']['hi']:+.3f}], "
                  f"given back {s['estimate']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]", flush=True)
    res = saved(where)
    if len(res) == len(world.BASINS):
        (where / "all.json").write_text(json.dumps({"verdicts": verdicts(res), "together": together(res, where)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
