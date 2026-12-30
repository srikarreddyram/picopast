"""Do the refuges help the forecast?

Rules: ``docs/accuracy_preregistration.md``, Part V, written before any forecast was scored by refuge or given the map. The published forecast is not
trained again: V1 compares two models inside 2012-2019, V2 splits the saved forecasts, V3 needs no satellite view.

    picopast refuge-forecast [--report-only]
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import habitat_forecast as F
from picopast import refuges as R
from picopast import storms
from picopast.config import Config, load_config
from picopast.final_test import holm

OUT = Path("data/interim/accuracy/refuge_forecast")
ROWS = 600_000                                   # per fold, the same for both models
DAYS = {1: "days 1–8", 2: "days 9–16"}


# ---------------------------------------------------------------- the map as an input

def loss_without(s: np.ndarray, w: np.ndarray, years: np.ndarray, use: np.ndarray, place_sea: np.ndarray) -> np.ndarray:
    """The change of every place in heatwaves from the years ``use``; a place without a value gets the mean of its sea."""
    d, k = R.change(s, w, np.isin(years, use)[None, :].astype(float))
    loss, weight = R.of_places(d, k)[0], k[0].sum(axis=1)
    out = loss.copy()
    for v in np.unique(place_sea):
        i = (place_sea == v) & np.isfinite(loss)
        mean = np.average(loss[i], weights=weight[i]) if i.any() else 0.0
        out[(place_sea == v) & ~np.isfinite(loss)] = mean
    return out


def with_map(X: np.ndarray, loss: np.ndarray, hot: np.ndarray) -> np.ndarray:
    """Two more columns: the loss of the place, and that loss times the share of heatwave days now."""
    return np.column_stack([X, loss, loss * np.nan_to_num(hot)]).astype(np.float32)


def fold(parts: dict[int, dict], held: int, maps, place: np.ndarray, hot_col: int, rows: int = ROWS, jobs: int = 5, model=F.classifier) -> tuple[np.ndarray, np.ndarray]:
    """The held-out year forecast by both models, each trained on the same rows of the other years. ``maps(years left out)`` gives the loss per place."""
    rng = np.random.default_rng(F.SEED + held)
    others = [y for y in parts if y != held]
    total = sum(len(parts[y]["y"]) for y in others)
    X, Z, truth = [], [], []
    for y in others:
        r = parts[y]
        n = len(r["y"])
        i = np.sort(rng.choice(n, min(n, round(rows * n / total)), replace=False))
        x = r["X"][i]
        X.append(x)
        Z.append(with_map(x, maps((held, y))[place[r["cell"][i]]], x[:, hot_col]))
        truth.append(r["y"][i])
    y, t = np.concatenate(truth), parts[held]
    new = with_map(t["X"], maps((held,))[place[t["cell"]]], t["X"][:, hot_col])
    plain = model(jobs).fit(np.concatenate(X), y).predict_proba(t["X"])[:, 1]
    return plain, model(jobs).fit(np.concatenate(Z), y).predict_proba(new)[:, 1]


# ---------------------------------------------------------------- scores

def in_sea(q: np.ndarray, sea: np.ndarray, group: np.ndarray, t: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """(sums, cells): period x group (0 refuge, 1 other) x sea."""
    s, w = np.zeros((n, 2, 2)), np.zeros((n, 2, 2))
    m = group >= 0
    np.add.at(s, (t[m], group[m], sea[m]), q[m])
    np.add.at(w, (t[m], group[m], sea[m]), 1.0)
    return s, w


def refuges_minus_others(s: np.ndarray, w: np.ndarray, W: np.ndarray) -> np.ndarray:
    return R.E.between(s, w, W, 0, 1)


def skill(a: np.ndarray, b: np.ndarray, W: np.ndarray) -> np.ndarray:
    """1 - squared error of a over that of b, per draw; ``a`` and ``b`` are ``period_scores``."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return 1 - (W @ a[:, 0]) / (W @ b[:, 0])


def rule_of_thumb(normal: np.ndarray, loss: np.ndarray) -> np.ndarray:
    return np.clip(normal + loss, 0.0, 1.0)


# ---------------------------------------------------------------- the three questions

def _v1(job) -> tuple[int, dict]:
    """Both models at one lead, every year of 2012-2019 held out once; in a process of its own."""
    cfg, lead, n_boot = job
    d, p = F.load(cfg), R.pieces(cfg)
    k, year, t = p["k"], d["starts"].year.to_numpy(), np.arange(len(d["starts"]))
    s, w = R.by_place(R.zone_of(p["d"], p["d"]["values"], d["cells"])["A"], p["hot"], p["normal"], k)
    years = [int(y) for y in np.unique(year[d["base"]])]
    parts = {y: F.rows(d, lead, t[(year == y) & (t >= lead)], y) for y in years}
    names = parts[years[0]]["names"]
    kept: dict = {}

    def maps(out):
        key = tuple(sorted(out))
        if key not in kept:
            kept[key] = loss_without(s, w, k["years"], np.array([y for y in years if y not in key]), k["place_sea"])
        return kept[key]

    n = int((year <= years[-1]).sum())
    total = {name: [np.zeros((n, 3)), np.zeros((n, 3))] for name in ("all", "in heatwaves")}
    by_year = {}
    for held in years:
        r = parts[held]
        both = fold(parts, held, maps, k["place"], names.index("heatwave_share"))
        hot = d["hw"][r["target"], r["cell"]] >= storms.HOT
        for name, m in (("all", slice(None)), ("in heatwaves", hot)):
            for i, q in enumerate(both):
                total[name][i] += F.period_scores(q[m], r["y"][m], r["target"][m], 0, n)
        plain, mapped = (((q - r["y"]) ** 2).mean() for q in both)
        by_year[held] = float(1 - mapped / plain)
    W = F.block_weights(n, n_boot)
    out = {name: C.summary(skill(b, a, W)) for name, (a, b) in total.items()}
    return lead, {"skill": out["all"], "in_heatwaves": out["in heatwaves"], "by_year": by_year, "years_better": int(sum(v > 0 for v in by_year.values())),
                  "right": [float(x[:, 1].sum() / x[:, 2].sum()) for x in total["all"]], "cells": int(total["all"][0][:, 2].sum())}


def saved(lead: int, cells: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The published forecast of 2020 onwards as it was saved: chance and what was seen, period x study cell."""
    import xarray as xr

    with xr.open_dataset(H.OUT / f"forecast_maps_h{lead}.nc") as ds:
        return ds["probability"].values[:, cells], ds["observed"].values[:, cells]


def v2(lead: int, d: dict, normal: np.ndarray, group: np.ndarray, sea: np.ndarray, first: int, W: np.ndarray) -> dict:
    p, y = saved(lead, d["cells"])
    hot = d["hw"][first:first + len(p)] >= storms.HOT
    ok = np.isfinite(p) & np.isfinite(y) & np.isfinite(normal) & hot & (group >= 0)[None, :]
    t, c = np.nonzero(ok)
    pv, yv, f = p[ok], y[ok], normal[ok]
    r = {"right": C.summary(refuges_minus_others(*in_sea(((pv >= 0.5) == (yv == 1)).astype(float), sea[c], group[c], t, len(W[0])), W))}
    over = {}
    for i, name in enumerate(("refuges", "others")):
        m = group[c] == i
        a, b = (F.period_scores(q[m], yv[m], t[m], 0, len(W[0])) for q in (pv, f))
        over[name] = skill(a, b, W)
        r[name] = {"right": C.summary((W @ a[:, 1]) / (W @ a[:, 2])), "season_right": C.summary((W @ b[:, 1]) / (W @ b[:, 2])), "skill_over_season": C.summary(over[name]), "cells": int(m.sum())}
    return r | {"skill_difference": C.summary(over["refuges"] - over["others"])}


def v3(p: dict, d: dict, z: dict, normal: np.ndarray, group: np.ndarray, first: int, W: np.ndarray) -> dict:
    """The season plus one loss per class of place, against the season plus one loss per sea."""
    k, sea = p["k"], p["sc"]["cell_sea"]
    s, w = R.by_place(z["A"], p["hot"], p["normal"], k)
    dd, kk = R.change(s, w, (k["years"] <= R.LAST_OF_MAP)[None, :].astype(float))
    of_place = np.full(k["n_places"], -1)
    of_place[k["place"]] = group
    losses = {}
    for v in (0, 1):
        mine = (k["place_sea"] == v)
        losses[v] = {"refuges": float(R.of_group(dd, kk, mine & (of_place == 0))[0][0]), "others": float(R.of_group(dd, kk, mine & (of_place == 1))[0][0]),
                     "sea": float(R.of_group(dd, kk, mine & (of_place >= 0))[0][0])}
    at = k["place_sea"][k["place"]]
    by_class = np.array([losses[v][("refuges", "others")[g]] if g >= 0 else np.nan for v, g in zip(at, group)])
    by_sea = np.array([losses[v]["sea"] for v in at])
    y = z["I"][first:]
    ok = np.isfinite(y) & np.isfinite(normal) & (d["hw"][first:] >= storms.HOT) & (group >= 0)[None, :]
    t, c = np.nonzero(ok)
    yv, f = y[ok], normal[ok]
    q = {"season": f, "one loss per sea": rule_of_thumb(f, by_sea[c]), "with the refuge map": rule_of_thumb(f, by_class[c])}
    a = {n: F.period_scores(x, yv, t, 0, len(W[0])) for n, x in q.items()}
    per_sea = {}
    for i, name in enumerate(H.SEAS):
        m = sea[c] == i
        per_sea[name] = C.summary(skill(*(F.period_scores(q[n][m], yv[m], t[m], 0, len(W[0])) for n in ("with the refuge map", "one loss per sea")), W))
    return {"skill": C.summary(skill(a["with the refuge map"], a["one loss per sea"], W)), "over_season": C.summary(skill(a["with the refuge map"], a["season"], W)),
            "sea_over_season": C.summary(skill(a["one loss per sea"], a["season"], W)), "by_sea": per_sea, "losses": {H.SEAS[v]: x for v, x in losses.items()},
            "right": {n: float(x[:, 1].sum() / x[:, 2].sum()) for n, x in a.items()}, "cells": int(ok.sum())}


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    from picopast.rescued import water_of

    cfg = cfg or load_config()
    with ProcessPoolExecutor(2, mp_context=get_context("spawn")) as pool:
        slow = pool.map(_v1, [(cfg, h, n_boot) for h in F.LEADS])
        d, p = F.load(cfg), R.pieces(cfg)
        if not np.array_equal(d["cells"], p["sc"]["cells"]) or not (d["starts"] == p["d"]["starts"]).all():
            raise ValueError("the forecast and the refuge map are not on the same cells and periods")
        first = int(np.flatnonzero(d["starts"] >= F.TEST_FROM)[0])
        W = F.block_weights(len(d["starts"]) - first, n_boot)
        zone = H.zone(p["d"]["values"], d["cells"], p["d"]["lon"], d["starts"], d["base"])
        normal = zone["F"][zone["slot"]][first:, d["cells"]]
        z = {n: zone[n][:, d["cells"]] for n in ("A", "I")}
        group, _ = water_of(p["k"])
        res = {"V2": {str(h): v2(h, d, normal, group, p["sc"]["cell_sea"], first, W) for h in F.LEADS}, "V3": v3(p, d, z, normal, group, first, W)}
        res["V1"] = {str(h): r for h, r in slow}
    tests = {f"V1, {DAYS[h]}": res["V1"][str(h)]["skill"] for h in F.LEADS} | {f"V2, {DAYS[h]}": res["V2"][str(h)]["right"] for h in F.LEADS} | {"V3": res["V3"]["skill"]}
    c = holm({n: t["p"] for n, t in tests.items()})
    for n, t in tests.items():
        t.update(holm_p=c[n], clear=bool(c[n] < 0.05 and (t["lo"] > 0 or t["hi"] < 0)))
    res["tests"] = tests
    better = [t["clear"] and t["estimate"] > 0 for n, t in tests.items() if n.startswith("V1")]
    res["reading"] = "the map improves the forecast" if all(better) else "the map improves the forecast at one of the two leads" if any(better) else "the map adds nothing to the forecast that we can detect"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refuge_forecast.json").write_text(json.dumps(res, indent=1, default=float))
    return res
