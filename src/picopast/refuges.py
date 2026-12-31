"""Are there places that keep their hospitable water in heatwaves, and are they the same places years later?

Rules: ``docs/accuracy_preregistration.md``, Part T, written before any loss was worked out for a single place.

    picopast refuges [--report-only]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from picopast import event_size as E
from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config, load_config
from picopast.final_test import holm
from picopast.fresh_early import seasons
from picopast.fresh_floats import quoted

OUT = Path("data/interim/accuracy/refuges")
LAST_OF_MAP = 2019                               # the map: up to this year; the test: the years after it
USUAL, SEEN = 1 / 3, 100                         # a candidate: normally good this often, and this many cell-periods in heatwaves in each half
NAMES = ("T1", "T2", "T3")


def places(lat: np.ndarray, lon: np.ndarray, size: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """The square of ``size`` degrees of every cell, and the south-west corner of every square."""
    corner, block = np.unique(np.stack([np.floor(lat / size), np.floor(lon / size)], axis=1) * size, axis=0, return_inverse=True)
    return block.ravel(), corner


def by_place(A: np.ndarray, hot: np.ndarray, normal: np.ndarray, k: dict) -> tuple[np.ndarray, np.ndarray]:
    """(sums, areas): year x normal/heatwave x place x season, storm-free."""
    n = k["n_places"]
    s, w = E.heat_sums(A, np.where(hot, 1, np.where(normal, 0, -1)), k["free"], k["area"], k["year"], k["place"][None, :] * 4 + k["season"][:, None], k["n_years"], 4 * n, 2)
    return s.reshape(-1, 2, n, 4), w.reshape(-1, 2, n, 4)


def change(s: np.ndarray, w: np.ndarray, W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Heatwave minus normal water per draw, place and season, and its weight a b / (a + b)."""
    (s0, s1), (w0, w1) = ([np.tensordot(W, x[:, g], axes=1) for g in (0, 1)] for x in (s, w))
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where((w0 > 0) & (w1 > 0), w0 * w1 / (w0 + w1), 0.0)
    return np.nan_to_num(C.mean_of(s1, w1) - C.mean_of(s0, w0)), k


def change_within_years(s: np.ndarray, w: np.ndarray, W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """As ``change``, but heatwave and normal water are compared within the same year only."""
    a, b = w[:, 0], w[:, 1]
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where((a > 0) & (b > 0), a * b / (a + b), 0.0)
    d = np.nan_to_num(C.mean_of(s[:, 1], b) - C.mean_of(s[:, 0], a))
    total = np.tensordot(W, k, axes=1)
    return np.nan_to_num(C.mean_of(np.tensordot(W, k * d, axes=1), total)), total


def of_places(d: np.ndarray, k: np.ndarray) -> np.ndarray:
    """The change of every place over its seasons, per draw."""
    return C.mean_of((d * k).sum(axis=2), k.sum(axis=2))


def of_group(d: np.ndarray, k: np.ndarray, who: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    kk = k[:, who].sum(axis=(1, 2))
    return C.mean_of((d[:, who] * k[:, who]).sum(axis=(1, 2)), kk), kk


def gap(d: np.ndarray, k: np.ndarray, refuge: np.ndarray, rest: np.ndarray, stratum: np.ndarray) -> np.ndarray:
    """Refuges minus the others within each stratum of places, per draw. Above 0: the refuges lose less."""
    diff, weight = [], []
    for v in np.unique(stratum[refuge | rest]):
        (a, ka), (b, kb) = of_group(d, k, refuge & (stratum == v)), of_group(d, k, rest & (stratum == v))
        diff.append(a - b)
        with np.errstate(invalid="ignore", divide="ignore"):
            weight.append(np.where((ka > 0) & (kb > 0), ka * kb / (ka + kb), 0.0))
    return C.weighted(np.stack(diff, axis=1), np.stack(weight, axis=1))


def rank_link(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Rank correlation over places, per draw; places without a value in a draw are left out of it."""
    out = np.full(len(x), np.nan)
    for i, (a, b) in enumerate(zip(x, y)):
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() > 3:
            out[i] = np.corrcoef(rankdata(a[ok]), rankdata(b[ok]))[0, 1]
    return out


def thirds(x: np.ndarray, who: np.ndarray, sea: np.ndarray) -> np.ndarray:
    """0, 1, 2: low, middle, high third of ``x`` among ``who`` in each sea; -1 elsewhere."""
    out = np.full(x.size, -1)
    for v in np.unique(sea[who]):
        i = np.flatnonzero(who & (sea == v))
        out[i] = (rankdata(x[i], method="ordinal") - 1) * 3 // i.size
    return out


def half_weights(years: np.ndarray, use: np.ndarray, n_boot: int, seed: int) -> np.ndarray:
    W = np.zeros((n_boot + 1, years.size))
    W[:, use] = C.year_weights(int(use.sum()), n_boot, seed)
    return W


def scored(z: dict, hot: np.ndarray, normal: np.ndarray, k: dict, learn: np.ndarray, test: np.ndarray, n_boot: int = C.N_BOOT, shifts=range(1, 15),
           allowed: np.ndarray | None = None, compare=change) -> dict:
    """The map from the years ``learn``, its three tests on the years ``test``."""
    W1, W2 = half_weights(k["years"], learn, n_boot, C.SEED), half_weights(k["years"], test, n_boot, C.SEED + 1)
    s, w = by_place(z["A"], hot, normal, k)
    seen = by_place(np.where(np.isfinite(z["A"]), 1.0, np.nan), hot, normal, {**k, "area": np.ones_like(k["area"])})[1][:, 1].sum(axis=2)
    si, wi = by_place(z["I"], hot, normal, k)
    usual = C.mean_of(si[learn, 0].sum(axis=(0, 2)), wi[learn, 0].sum(axis=(0, 2)))
    who = (np.nan_to_num(usual) >= USUAL) & (seen[learn].sum(axis=0) >= SEEN) & (seen[test].sum(axis=0) >= SEEN)
    if allowed is not None:
        who &= allowed
    first, (d, kk) = of_places(*compare(s, w, W1)), compare(s, w, W2)
    third = thirds(np.nan_to_num(first[0]), who, k["place_sea"])
    refuge, rest = third == 2, (third == 0) | (third == 1)
    good = thirds(np.nan_to_num(usual), who, k["place_sea"])
    strata = {"T2": k["place_sea"], "T3": k["place_sea"] * 3 + good}
    draws = {"T1": rank_link(first[:, who], of_places(d, kk)[:, who])} | {n: gap(d, kk, refuge, rest, v) for n, v in strata.items()}
    chance = {n: [] for n in draws}
    for n in shifts:
        dm, km = compare(*by_place(z["A"], np.roll(hot, 46 * n, axis=0), np.roll(normal, 46 * n, axis=0), k), W2[:1])
        chance["T1"].append(float(rank_link(first[:1, who], of_places(dm, km)[:, who])[0]))
        for t, v in strata.items():
            chance[t].append(float(gap(dm, km, refuge, rest, v)[0]))
    tests = {n: quoted(x, chance[n]) | {"p": C.summary(x)["p"], "moved": chance[n]} for n, x in draws.items()}
    hi, hw = si[test, 1].sum(axis=(0, 2)), wi[test, 1].sum(axis=(0, 2))
    ni, nw = si[test, 0].sum(axis=(0, 2)), wi[test, 0].sum(axis=(0, 2))
    kept = {name: {"heatwave": float(hi[g].sum() / hw[g].sum()), "normal": float(ni[g].sum() / nw[g].sum())} for name, g in (("refuges", refuge), ("others", rest))}
    return {"tests": tests, "refuges": C.summary(of_group(d, kk, refuge)[0]), "others": C.summary(of_group(d, kk, rest)[0]),
            "thirds": [C.summary(of_group(d, kk, third == i)[0]) for i in range(3)], "candidates": int(who.sum()), "n_refuges": int(refuge.sum()),
            "share_of_hot_water": float(hw[refuge].sum() / hw[who].sum()), "share_of_good_hot_water": float(hi[refuge].sum() / hi[who].sum()), "kept": kept,
            "map": {"first": first[0].tolist(), "second": of_places(d[:1], kk[:1])[0].tolist(), "usual": usual.tolist(), "third": third.tolist()}}


def cut(d: dict, sc: dict, size: int = 1) -> dict:
    """A record and its scene cut into places."""
    cells = sc["cells"]
    lat, lon = (np.broadcast_to(x, cells.shape)[cells] for x in (d["lat"][:, None], d["lon"][None, :]))
    place, corner = places(lat, lon, size)
    area = sc["area"][cells]
    share = np.bincount(place, area * sc["cell_sea"]) / np.bincount(place, area)
    k = {"free": sc["cell_free"], "area": area, "year": sc["year_of_period"], "years": np.asarray(sc["years"]), "n_years": len(sc["years"]),
         "season": seasons(sc["starts"]), "place": place, "n_places": len(corner), "place_sea": (share >= 0.5).astype(int)}
    return {"d": d, "sc": sc, "k": k, "corner": corner, "lat": lat, "lon": lon, "hot": sc["hw_cells"] >= storms.HOT, "normal": sc["hw_cells"] < storms.NORMAL}


def pieces(cfg: Config, size: int = 1) -> dict:
    """The story's record cut into places."""
    d = C.inputs(cfg)
    return cut(d, C.scene_for(d), size)


def zone_of(d: dict, values: np.ndarray, cells: np.ndarray) -> dict:
    z = H.zone(values, d["cells"], d["lon"], d["starts"], d["base"])
    return {n: z[n][:, cells] for n in ("A", "I")}


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    from picopast import habitat_ocean as O

    cfg = cfg or load_config()
    p = pieces(cfg)
    d, k, cells = p["d"], p["k"], p["sc"]["cells"]
    z = zone_of(d, d["values"], cells)
    learn = k["years"] <= LAST_OF_MAP
    main = scored(z, p["hot"], p["normal"], k, learn, ~learn, n_boot)
    c = holm({n: t["p"] for n, t in main["tests"].items()})
    for n, t in main["tests"].items():
        t.update(holm_p=c[n], clear=bool(c[n] < 0.05 and (t["lo"] > 0 or t["hi"] < 0)), as_expected=bool(t["estimate"] > 0))
    yes = {n: t["clear"] and t["as_expected"] for n, t in main["tests"].items()}
    reading = "no lasting refuges can be shown" if not yes["T2"] else "there are refuges, and they are more than good places" if yes["T3"] else "there are refuges"
    sss = O.build(cfg)["sss"].values[:, cells]
    salt = C.mean_of(np.bincount(k["place"], np.nansum(sss, axis=0), k["n_places"]), np.bincount(k["place"], np.isfinite(sss).sum(axis=0), k["n_places"]))
    bay = k["place_sea"] == 1
    who = np.array(main["map"]["third"]) >= 0
    fresh = thirds(np.nan_to_num(salt), who & np.isfinite(salt), k["place_sea"]) == 0
    chl, _, _ = H.load_record(cfg, "chl", d["starts"])

    def more(zone=z, a=learn, b=~learn, allowed=None):
        r = scored(zone, p["hot"], p["normal"], k, a, b, n_boot, allowed=allowed)
        return {key: r[key] for key in ("tests", "refuges", "others", "candidates", "n_refuges")}

    res = main | {"reading": reading, "corner": p["corner"].tolist(), "place_sea": k["place_sea"].tolist(), "salinity": salt.tolist(), "beside": {
        "Arabian Sea": more(allowed=~bay), "Bay of Bengal": more(allowed=bay), "Bay without its freshest third": more(allowed=bay & ~fresh),
        "map from 2020–2026, tested on 2012–2019": more(a=~learn, b=learn), "zone from chlorophyll-a": more(zone=zone_of(d, chl, cells))}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refuges.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ---------------------------------------------------------------- checks chosen after the result was seen

def km_to_land(lat: np.ndarray, lon: np.ndarray, sea: dict) -> np.ndarray:
    """Distance of every cell to the nearest cell of the temperature grid that is not sea."""
    from scipy.spatial import cKDTree

    def xyz(la, lo):
        la, lo = np.radians(la), np.radians(lo)
        return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], axis=1)

    la, lo = np.meshgrid(sea["lat"], sea["lon"], indexing="ij")
    land = ~sea["is_ocean"]
    chord = cKDTree(xyz(la[land], lo[land])).query(xyz(lat, lon))[0]
    return 2 * 6371.0 * np.arcsin(chord / 2)


def checks(cfg: Config | None = None, n_boot: int = C.N_BOOT, open_sea_km: float = 200.0) -> dict:
    """Attempts to break the result; none changes a verdict."""
    from picopast import moving_normal as M

    cfg = cfg or load_config()
    p, two = pieces(cfg), pieces(cfg, 2)
    d, k, cells, hot, normal = p["d"], p["k"], p["sc"]["cells"], p["hot"], p["normal"]
    z = zone_of(d, d["values"], cells)
    learn = k["years"] <= LAST_OF_MAP
    b = M.build(cfg)
    flat = M.with_flags(d, b["flat"], b["days"])["hw"][:, cells]
    strength = E.heat_measures(cfg, d)["strength"]
    g, cuts = E.thirds(strength, hot)
    tested = ~learn[k["year"]]
    strongest = np.where(tested[:, None], g == 2, hot)
    km = km_to_land(p["lat"], p["lon"], d)
    far = np.bincount(k["place"], km) / np.bincount(k["place"])
    jobs = {"only within the same year": (hot, normal, k, {"compare": change_within_years}),
            "heatwaves counted without the warming trend": (flat >= storms.HOT, flat < storms.NORMAL, k, {}),
            "squares of 2°": (hot, normal, two["k"], {}),
            "tested on the strongest third of heatwave water only": (strongest, normal, k, {}),
            f"open sea only, over {open_sea_km:.0f} km from land": (hot, normal, k, {"allowed": far > open_sea_km})}
    out = {}
    for name, (h, n, kk, more) in jobs.items():
        r = scored(z, h, n, kk, learn, ~learn, n_boot, **more)
        out[name] = {key: r[key] for key in ("tests", "refuges", "others", "candidates", "n_refuges")}
    path = OUT / "refuges.json"
    res = json.loads(path.read_text())
    third = np.array(res["map"]["third"])[k["place"]]
    use = p["sc"]["cell_free"] & hot & tested[:, None] & np.isfinite(z["A"])
    who = {"refuges": third == 2, "others": (third == 0) | (third == 1)}
    res["post_hoc"] = {"checks": out, "strongest_from": cuts[1],
                       "strength": {n: float(np.nanmean(strength[use & w])) for n, w in who.items()},
                       "km_to_land": {n: float(np.median(km[w])) for n, w in who.items()},
                       "hot_share": {n: float(hot[tested][:, w].mean()) for n, w in who.items()}}
    path.write_text(json.dumps(res, indent=1, default=float))
    return res["post_hoc"]
