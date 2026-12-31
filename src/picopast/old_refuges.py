"""Were the refuges there in 1997 to 2011, and do they give less shelter now?

Rules: ``docs/accuracy_preregistration.md``, Part W, written before any loss of those years was worked out for a single place.

    picopast old-refuges [--report-only]          # after refuges and early-years
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from picopast import early_years as Y
from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import refuges as R
from picopast.config import Config, load_config
from picopast.final_test import holm
from picopast.fresh_floats import quoted

OUT = Path("data/interim/accuracy/old_refuges")
TWO_YEARS = (1998, 2010)                         # they hold 37% of the heatwave water of 1997-2011
NAMES = ("W1", "W2", "W3", "W4")


def saved_map(res: dict) -> dict:
    """The map of Part T as it was saved: refuges, other good water, and thirds of the usual share."""
    third, sea = np.array(res["map"]["third"]), np.array(res["place_sea"])
    who = third >= 0
    usual = np.nan_to_num(np.array(res["map"]["usual"], float))
    salt = np.array(res["salinity"], float)
    return {"corner": np.array(res["corner"], float), "loss": np.array(res["map"]["first"], float), "third": third, "who": who, "sea": sea,
            "good": R.thirds(usual, who, sea), "fresh": R.thirds(np.nan_to_num(salt), who & np.isfinite(salt), sea) == 0}


def draws_of(m: dict, A: np.ndarray, hot: np.ndarray, normal: np.ndarray, k: dict, W: np.ndarray, who: np.ndarray, compare=R.change) -> dict:
    """Every measure per draw, with the map as it is."""
    refuge, rest = who & (m["third"] == 2), who & ((m["third"] == 0) | (m["third"] == 1))
    d, kk = compare(*R.by_place(A, hot, normal, k), W)
    now = R.of_places(d, kk)[:, who]
    return {"rank": R.rank_link(np.broadcast_to(m["loss"][who], now.shape), now), "gap": R.gap(d, kk, refuge, rest, m["sea"]),
            "gap_good": R.gap(d, kk, refuge, rest, m["sea"] * 3 + m["good"]), "refuges": R.of_group(d, kk, refuge)[0], "others": R.of_group(d, kk, rest)[0]}


def looked_at(m: dict, A: np.ndarray, hot: np.ndarray, normal: np.ndarray, k: dict, shifts, use: np.ndarray | None = None, periods: np.ndarray | None = None,
              allowed: np.ndarray | None = None, compare=R.change, n_boot: int = C.N_BOOT, seed: int = C.SEED) -> tuple[dict, dict, dict]:
    """(quoted results, draws, values in wrong years) of the saved map in the years ``use``. ``periods``: leave out the others."""
    use = np.ones(k["n_years"], bool) if use is None else use
    W = R.half_weights(k["years"], use, n_boot, seed)
    who = m["who"] if allowed is None else m["who"] & allowed
    keep = np.ones((len(hot), 1), bool) if periods is None else periods[:, None]
    x = draws_of(m, A, hot & keep, normal & keep, k, W, who, compare)
    moved = [draws_of(m, A, np.roll(hot, 46 * n, axis=0) & keep, np.roll(normal, 46 * n, axis=0) & keep, k, W[:1], who, compare) for n in shifts]
    wrong = {n: [float(r[n][0]) for r in moved] for n in x}
    return {n: quoted(v, wrong[n]) | {"p": C.summary(v)["p"]} for n, v in x.items()} | {"places": int(who.sum())}, x, wrong


def later(a: tuple, b: tuple, name: str) -> dict:
    """Era b minus era a: years redrawn in each on its own; wrong years one by one."""
    x = b[1][name] - a[1][name]
    return quoted(x, [q - p for p, q in zip(a[2][name], b[2][name])]) | {"p": C.summary(x)["p"]}


def gap_of(a: tuple, b: tuple) -> dict:
    """How the difference between refuges and others changed from era a to era b."""
    return later(a, b, "gap")


def equally_strong(m: dict, eras: list[dict], cuts: np.ndarray, n_boot: int = C.N_BOOT) -> dict:
    """The later era minus the earlier in the refuges, among heatwaves of the same strength."""
    step, weight = [], []
    refuge = m["who"] & (m["third"] == 2)
    for i, e in enumerate(eras):
        W = R.half_weights(e["k"]["years"], e["use"], n_boot, C.SEED + i)
        level = np.where(np.isfinite(e["warm"]), np.searchsorted(cuts, np.nan_to_num(e["warm"])), -1)
        got = [R.of_group(*R.change(*R.by_place(e["A"], e["hot"] & (level == j), e["normal"], e["k"]), W), refuge) for j in range(len(cuts) + 1)]
        step.append(np.stack([g[0] for g in got], axis=1))
        weight.append(np.stack([g[1] for g in got], axis=1))
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where((weight[0] > 0) & (weight[1] > 0), weight[0] * weight[1] / (weight[0] + weight[1]), 0.0)
    return C.summary(C.weighted(step[1] - step[0], w)) | {"by_strength": [C.summary(step[1][:, j] - step[0][:, j]) for j in range(len(cuts) + 1)]}


def warmth(cfg: Config, d: dict) -> np.ndarray:
    """Mean temperature anomaly of every period and study cell, in degrees."""
    import pandas as pd

    from picopast.heatwave_end import SSTA_FILL, cube_dir

    days = pd.DatetimeIndex(np.load(cube_dir(cfg) / "grid.npz")["time"].astype("datetime64[ns]"))
    x = np.load(cube_dir(cfg) / "ssta.npy", mmap_mode="r")
    out = np.full((len(d["starts"]), int(d["cells"].sum())), np.nan, np.float32)
    for t, (a, b) in enumerate(zip(d["starts"], d["ends"])):
        i, j = days.searchsorted(a), days.searchsorted(b + pd.Timedelta(days=1))
        if j > i:
            v = np.asarray(x[i:j])[:, d["cells"]]                       # hundredths of a degree
            out[t] = np.where(v == SSTA_FILL, np.nan, v / 100.0).mean(axis=0)
    return out


def still_good(m: dict, state: np.ndarray, hot: np.ndarray, normal: np.ndarray, k: dict, use: np.ndarray) -> dict:
    """Share of the water that is good, in heatwaves and in normal water."""
    s, w = R.by_place(state, hot, normal, k)
    s, w = s[use].sum(axis=(0, 3)), w[use].sum(axis=(0, 3))
    groups = {"refuges": m["who"] & (m["third"] == 2), "others": m["who"] & (m["third"] < 2)}
    return {n: {"normal": float(s[0, g].sum() / w[0, g].sum()), "heatwave": float(s[1, g].sum() / w[1, g].sum())} for n, g in groups.items()}


def reading(control: dict, T: dict) -> str:
    if control["gap"]["lo"] <= 0:
        return "no reading: the early record does not see the refuges in 2020–2026"
    if T["W2"]["clear"] and T["W2"]["estimate"] < 0:
        return "the map does not hold in the past"
    if not T["W2"]["clear"]:
        return "it cannot be shown that the refuges were there"
    return "the refuges are older than the map" + (", and were more than good places" if T["W3"]["clear"] and T["W3"]["estimate"] > 0 else "")


def reading_now(t: dict) -> str:
    return "refuges lose more than they did" if t["clear"] and t["estimate"] < 0 else "no wearing out can be shown"


def scene_of(d: dict) -> dict:
    return C.scene(*(d[n] for n in ("starts", "ends", "lat", "lon", "cells", "pts", "fixes", "hot", "hot_days", "is_ocean", "hw")))


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    cfg = cfg or load_config()
    m = saved_map(json.loads((R.OUT / "refuges.json").read_text()))
    ds, own = Y.build(cfg), C.inputs(cfg)
    starts, _ = H.calendar(Y.FIRST, H.LAST)
    everything = H.on_calendar(ds["peuk"].values, ds["time"].values, starts)
    one_normal = H.zone(everything, own["cells"], own["lon"], starts, H.baseline_mask(starts))     # normal state 2012-2019 for both eras
    d_old = Y.years_of(cfg, ds, cells=own["cells"])
    old, new = R.cut(d_old, scene_of(d_old)), R.cut(own, C.scene_for(own))
    if not (np.array_equal(old["corner"], m["corner"]) and np.array_equal(new["corner"], m["corner"])):
        raise ValueError("the squares are not those of the map")
    cells = own["cells"]
    A_old = H.zone(d_old["values"], cells, own["lon"], d_old["starts"], d_old["base"])["A"][:, cells]
    shared = {n: {e: one_normal[n][np.isin(starts, d["starts"])][:, cells] for e, d in (("old", d_old), ("new", own))} for n in ("A", "I")}
    seen = R.by_place(np.where(np.isfinite(A_old), 1.0, np.nan), old["hot"], old["normal"], {**old["k"], "area": np.ones_like(old["k"]["area"])})[1][:, 1].sum(axis=(0, 2))
    m["who"] = m["who"] & (seen >= R.SEEN)
    now = new["k"]["years"] > R.LAST_OF_MAP
    shifts_old, shifts_new = range(1, len(d_old["starts"]) // 46), range(1, 15)

    def past(**more):
        return looked_at(m, A_old, old["hot"], old["normal"], old["k"], shifts_old, n_boot=n_boot, **more)

    control = looked_at(m, shared["A"]["new"], new["hot"], new["normal"], new["k"], shifts_new, use=now, n_boot=n_boot, seed=C.SEED + 1)
    main = past()
    then = looked_at(m, shared["A"]["old"], old["hot"], old["normal"], old["k"], shifts_old, n_boot=n_boot)
    T = {"W1": main[0]["rank"], "W2": main[0]["gap"], "W3": main[0]["gap_good"], "W4": later(then, control, "refuges")}
    p = holm({n: t["p"] for n, t in T.items()})
    for n, t in T.items():
        t.update(holm_p=p[n], clear=bool(p[n] < 0.05 and (t["lo"] > 0 or t["hi"] < 0)), as_expected=bool((t["estimate"] < 0) == (n == "W4")))
    years = old["k"]["years"]
    bay = m["sea"] == 1
    beside = {"only within the same year": past(compare=R.change_within_years)[0], "Arabian Sea": past(allowed=~bay)[0], "Bay of Bengal": past(allowed=bay)[0],
              "Bay without its freshest third": past(allowed=bay & ~m["fresh"])[0],
              "July 2002 to 2011 only": past(use=years >= 2002, periods=np.asarray(d_old["starts"] >= Y.MANY))[0],
              "without 1998 and 2010": past(use=~np.isin(years, TWO_YEARS))[0], "against the normal state of 2012–2019": then[0]}
    warm = {"old": warmth(cfg, d_old), "new": warmth(cfg, own)}
    cuts = np.nanpercentile(warm["old"][old["hot"] & old["k"]["free"]], [100 / 3, 200 / 3])
    eras = [{"A": shared["A"]["old"], "hot": old["hot"], "normal": old["normal"], "k": old["k"], "warm": warm["old"], "use": np.ones(len(years), bool)},
            {"A": shared["A"]["new"], "hot": new["hot"], "normal": new["normal"], "k": new["k"], "warm": warm["new"], "use": now}]
    res = {"control": control[0], "tests": T, "main": main[0], "then": then[0], "beside": beside, "candidates": int(m["who"].sum()),
           "n_refuges": int((m["who"] & (m["third"] == 2)).sum()), "reading": reading(control[0], T), "reading_now": reading_now(T["W4"]),
           "change_since": {"others": later(then, control, "others"), "difference": gap_of(then, control), "equally strong": equally_strong(m, eras, cuts, n_boot)},
           "warm_cuts": cuts.tolist(), "still_good": {e: still_good(m, shared["I"][e], x["hot"], x["normal"], x["k"], u)
                                                      for e, x, u in (("old", old, np.ones(len(years), bool)), ("new", new, now))},
           "hot_share": {e: float(x["hot"][u[x["k"]["year"]]].mean()) for e, x, u in (("old", old, np.ones(len(years), bool)), ("new", new, now))},
           "remade": remade(cfg, ds, own, m, everything, starts, n_boot)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "old_refuges.json").write_text(json.dumps(res, indent=1, default=float))
    return res


def remade(cfg: Config, ds, own: dict, m: dict, values: np.ndarray, starts, n_boot: int) -> dict:
    """A map made from 1997-2011 alone, tested on 2012-2026, and how many of its refuges are those of the saved map."""
    d = Y.years_of(cfg, ds, Y.FIRST, str(starts[-1].date()), cells=own["cells"])
    p = R.cut(d, scene_of(d))
    old = p["k"]["years"] <= 2011
    z = H.zone(values, d["cells"], d["lon"], d["starts"], np.asarray(d["starts"].year <= 2011))
    r = R.scored({n: z[n][:, d["cells"]] for n in ("A", "I")}, p["hot"], p["normal"], p["k"], old, ~old, n_boot)
    third = np.array(r["map"]["third"])
    both = (third >= 0) & (m["third"] >= 0)
    same = int(((third == 2) & (m["third"] == 2)).sum())
    by_luck = sum(((third == 2) & both & (m["sea"] == s)).sum() * ((m["third"] == 2) & both & (m["sea"] == s)).sum() / max((both & (m["sea"] == s)).sum(), 1) for s in (0, 1))
    return {n: r[n] for n in ("tests", "refuges", "others", "candidates", "n_refuges")} | {"same": same, "by_luck": float(by_luck), "third": third.tolist()}


# ---------------------------------------------------------------- checks chosen after the result was seen

def ratio(f: dict) -> np.ndarray:
    """Green over the brightest blue, as a logarithm: rises with chlorophyll. No model, no place, no season."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return -np.log10(np.fmax(np.fmax(f["Rrs_443"], f["Rrs_490"]), f["Rrs_510"]) / f["Rrs_560"])


def _colour_year(job) -> np.ndarray:
    from picopast import new_inputs as I
    from picopast import reconstruct as Rec
    from picopast.climate_maps import CELL, coarsen

    cfg, starts = job
    lat, lon, offshore = Rec._grid_and_offshore(cfg)
    out = np.full((len(starts), lat.size // CELL, lon.size // CELL), np.nan, np.float32)
    for i, t in enumerate(starts):
        f = I.fields(cfg, "occci", t)
        if f is not None:
            bands = {f"Rrs_{b}": np.where(f[f"occci_{b}"] > 0, f[f"occci_{b}"], np.nan) for b in (443, 490, 510, 560)}
            x = ratio(bands)
            ok = np.isfinite(x) & offshore & np.logical_and.reduce([np.isfinite(b) for b in bands.values()])
            out[i] = coarsen(np.where(ok, x, np.nan), ok)[::-1]
    return out


def colour(cfg: Config, workers: int = 6) -> tuple[np.ndarray, object]:
    """The colour ratio on the cells of the record, 1997-2026. Cached."""
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context

    starts, _ = H.calendar(Y.FIRST, H.LAST)
    path = OUT / "colour.npy"
    if not path.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            x = np.concatenate(list(pool.map(_colour_year, [(cfg, starts[starts.year == y]) for y in np.unique(starts.year)])))
        np.save(path, x)
    return np.load(path), starts


def clumps(value: np.ndarray, xy: np.ndarray, sea: np.ndarray) -> tuple[float, float]:
    """(share that varies smoothly, length in degrees) of an exponential correlation fitted to the ranks of ``value``."""
    from scipy.stats import norm, rankdata

    z = np.empty(len(value))
    for s in np.unique(sea):
        z[sea == s] = norm.ppf((rankdata(value[sea == s]) - 0.5) / (sea == s).sum())
    dist = np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(-1))
    pair = np.triu(sea[:, None] == sea[None], 1) & (dist < 12)
    b = np.floor(dist[pair]).astype(int)
    n = np.bincount(b)
    r = np.bincount(b, (z[:, None] * z[None])[pair]) / np.maximum(n, 1)
    h = np.bincount(b, dist[pair]) / np.maximum(n, 1)
    grid = [(float((n * (r - a * np.exp(-h / L)) ** 2).sum()), a, L) for a in np.linspace(0.05, 1, 20) for L in np.linspace(0.5, 12, 47)]
    return min(grid)[1:]


def clumpy_maps(m: dict, n: int = 2000, seed: int = C.SEED, wider: float = 1.0) -> tuple[np.ndarray, tuple[float, float]]:
    """Made-up maps of loss, as clumpy as the real one, for the candidates. ``wider``: clumps this many times as wide."""
    who, xy = m["who"], m["corner"][m["who"]] * [1.0, np.cos(np.radians(15))]
    a, L = clumps(m["loss"][who], xy, m["sea"][who])
    L *= wider
    dist = np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(-1))
    S = np.linalg.cholesky(a * np.exp(-dist / L) + (1 - a + 1e-9) * np.eye(len(xy)))
    out = np.full((n, len(who)), np.nan)
    out[:, who] = np.random.default_rng(seed).standard_normal((n, len(xy))) @ S.T
    return out, (a, L)


def by_luck(m: dict, A: np.ndarray, hot: np.ndarray, normal: np.ndarray, k: dict, use: np.ndarray, maps: np.ndarray) -> dict:
    """How often a made-up map does as well as the real one."""
    d, kk = R.change(*R.by_place(A, hot, normal, k), use.astype(float)[None])
    now = R.of_places(d, kk)[:, m["who"]]

    def measures(loss, third):
        refuge, rest = third == 2, (third == 0) | (third == 1)
        return (float(R.rank_link(loss[None, m["who"]], now)[0]), float(R.gap(d, kk, refuge, rest, m["sea"])[0]), float(R.gap(d, kk, refuge, rest, m["sea"] * 3 + m["good"])[0]))

    real = measures(m["loss"], np.where(m["who"], m["third"], -1))
    fake = np.array([measures(x, R.thirds(np.nan_to_num(x), m["who"], m["sea"])) for x in maps])
    return {n: {"real": real[i], "as_good": float((fake[:, i] >= real[i]).mean()), "highest_5": float(np.percentile(fake[:, i], 95))} for i, n in enumerate(("rank", "gap", "gap_good"))}


def checks(cfg: Config | None = None, n_boot: int = C.N_BOOT, n_maps: int = 2000) -> dict:
    """Attempts to break the result; none changes a verdict."""
    cfg = cfg or load_config()
    m = saved_map(json.loads((R.OUT / "refuges.json").read_text()))
    ds, own = Y.build(cfg), C.inputs(cfg)
    d = Y.years_of(cfg, ds, cells=own["cells"])
    old, new, cells = R.cut(d, scene_of(d)), R.cut(own, C.scene_for(own)), own["cells"]
    x, starts = colour(cfg)
    then, now = x[np.isin(starts, d["starts"])], x[np.isin(starts, own["starts"])]
    late = new["k"]["years"] > R.LAST_OF_MAP
    zone = {"then": H.zone(then, cells, own["lon"], d["starts"], d["base"])["A"][:, cells], "now": H.zone(now, cells, own["lon"], own["starts"], own["base"])["A"][:, cells]}
    a = (old["hot"], old["normal"], old["k"])
    b = (new["hot"], new["normal"], new["k"])
    res = {"colour": {"1997–2011": looked_at(m, zone["then"], *a, range(1, len(d["starts"]) // 46), n_boot=n_boot)[0],
                      "1997–2011, only within the same year": looked_at(m, zone["then"], *a, range(1, len(d["starts"]) // 46), n_boot=n_boot, compare=R.change_within_years)[0],
                      "2020–2026": looked_at(m, zone["now"], *b, range(1, 15), use=late, n_boot=n_boot, seed=C.SEED + 1)[0]}}
    everything = np.ones(old["k"]["n_years"], bool)
    A = {"early": H.zone(d["values"], cells, own["lon"], d["starts"], d["base"])["A"][:, cells], "story": H.zone(own["values"], cells, own["lon"], own["starts"], own["base"])["A"][:, cells]}
    for name, wider in (("clumpy", 1.0), ("clumps twice as wide", 2.0)):
        maps, shape = clumpy_maps(m, n_maps, wider=wider)
        res[name] = {"smooth_share": shape[0], "length_deg": shape[1], "maps": n_maps, "1997–2011": by_luck(m, A["early"], *a, everything, maps),
                     "2020–2026 (Part T)": by_luck(m, A["story"], *b, late, maps)}
    path = OUT / "old_refuges.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"post_hoc": res}, indent=1, default=float))
    return res
