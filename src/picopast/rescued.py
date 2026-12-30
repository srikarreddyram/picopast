"""Are there places that cyclones bring back? The same place under different storms, and refuges against other good water.

Rules: ``docs/accuracy_preregistration.md``, Part U, written before what cyclones add was worked out for a single place.

    picopast rescued [--report-only]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import refuges as R
from picopast.config import Config, load_config
from picopast.final_test import holm
from picopast.fresh_floats import quoted
from picopast.tipping import GAPS, usual_class

OUT = Path("data/interim/accuracy/rescued")
SIZE, LEAST = 2, 4                               # degrees; cells of one storm in one square
OFTEN = 1 / 3                                    # share of the years with a storm within reach
N = 2 * 4 * 3 * 2                                # sea, season, how often good, state before


# ---------------------------------------------------------------- what a storm adds to a cell

def expected(state: np.ndarray, kind: np.ndarray, far: np.ndarray, area: np.ndarray) -> np.ndarray:
    """Share of storm-free cells hospitable after 2 or 3 periods, by stratum and state before: (gap, stratum x 2)."""
    T, out = state.shape[0], []
    for gap in GAPS:
        s, w = np.zeros(N), np.zeros(N)
        for t in range(T - gap):
            a, b = state[t], state[t + gap]
            m = np.isfinite(a) & np.isfinite(b) & far[t:t + gap + 1].all(axis=0)
            key = kind[t + gap][m] * 2 + a[m].astype(int)
            s += np.bincount(key, (area * b)[m], N)
            w += np.bincount(key, area[m], N)
        out.append(C.mean_of(s, w))
    return np.stack(out)


def added(rows: pd.DataFrame, state: np.ndarray, kind: np.ndarray, should: np.ndarray) -> pd.DataFrame:
    """Per crossing: the state after the storm minus what storm-free water of the same kind would show."""
    gap = rows["post1"] - rows["pre"]
    r = rows[gap.isin(GAPS) & (rows["post1"] < state.shape[0]) & (rows["pre"] >= 0)]
    a, b, c = (r[x].to_numpy() for x in ("pre", "post1", "cell"))
    before, after = state[a, c], state[b, c]
    ok = np.isfinite(before) & np.isfinite(after)
    r, a, b, c, before, after = r[ok], a[ok], b[ok], c[ok], before[ok].astype(int), after[ok]
    x = after - should[(b - a) - GAPS[0], kind[b, c] * 2 + before]
    return r.assign(x=x, at=b)[np.isfinite(x)].reset_index(drop=True)


# ---------------------------------------------------------------- the same place, another storm

def per_square(g: pd.DataFrame, place: np.ndarray, corner: np.ndarray, area: np.ndarray, year: np.ndarray, sea: np.ndarray, least: int = LEAST) -> pd.DataFrame:
    """One value per storm and square, centred within each sea, in the order of the storm's own row of squares."""
    q = g.assign(place=place[g["cell"]], w=area[g["cell"]], year=year[g["at"]])
    q["xw"] = q["x"] * q["w"]
    t = q.groupby(["sid", "place"]).agg(xw=("xw", "sum"), w=("w", "sum"), n=("x", "size"), year=("year", "min")).reset_index()
    t = t[t["n"] >= least].reset_index(drop=True)
    t["year"] = t.groupby("sid")["year"].transform("min")
    t["sea"], t["x"] = sea[t["place"]], t["xw"] / t["w"]
    t["x"] -= t.groupby("sea")["x"].transform("mean")
    order = np.zeros(len(t))
    for i in t.groupby("sid").indices.values():
        z = corner[t["place"].to_numpy()[i]].astype(float)
        z = z - z.mean(axis=0)
        order[i] = z @ np.linalg.svd(z, full_matrices=False)[2][0]
    return t.assign(order=order).sort_values(["sid", "order"]).reset_index(drop=True)


def likeness(x: np.ndarray, place: np.ndarray, year: np.ndarray, n_places: int, n_years: int, W: np.ndarray) -> np.ndarray:
    """Mean product over all pairs of storms of different years in the same square, over the mean square: per draw of years."""
    s, n = np.zeros((n_places, n_years)), np.zeros((n_places, n_years))
    np.add.at(s, (place, year), x)
    np.add.at(n, (place, year), 1.0)
    pairs = ((W @ s.T) ** 2 - W**2 @ (s**2).T).sum(axis=1)
    count = ((W @ n.T) ** 2 - W**2 @ (n**2).T).sum(axis=1)
    square = C.mean_of(W @ np.bincount(year, x**2, n_years), W @ np.bincount(year, minlength=n_years))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, pairs / count / square, np.nan)


def pushed(t: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    """Every storm's values pushed along its own row of squares by a random number of places."""
    x, out = t["x"].to_numpy(), np.empty(len(t))
    for i in t.groupby("sid").indices.values():
        out[i] = np.roll(x[i], rng.integers(0, i.size))
    return out


def same_place(t: pd.DataFrame, n_places: int, n_years: int, n_boot: int = C.N_BOOT) -> dict:
    place, year = t["place"].to_numpy(), t["year"].to_numpy()
    r = C.summary(likeness(t["x"].to_numpy(), place, year, n_places, n_years, C.year_weights(n_years, n_boot)))
    rng, one = np.random.default_rng(C.SEED), np.ones((1, n_years))
    chance = np.array([likeness(pushed(t, rng), place, year, n_places, n_years, one)[0] for _ in range(n_boot)])
    high, low = (1 + (chance >= r["estimate"]).sum()) / (1 + n_boot), (1 + (chance <= r["estimate"]).sum()) / (1 + n_boot)
    n = t.groupby("place")["year"].nunique()
    return r | {"p": float(min(1.0, 2 * min(high, low))), "chance_mean": float(chance.mean()), "chance_low": float(np.percentile(chance, 2.5)),
                "could_see": float(np.percentile(chance, 97.5)), "storms": int(t["sid"].nunique()), "values": len(t), "squares_twice": int((n >= 2).sum())}


# ---------------------------------------------------------------- refuges against other good water

def by_group(g: pd.DataFrame, group: np.ndarray, area: np.ndarray, year: np.ndarray, sea: np.ndarray, n_years: int) -> tuple[np.ndarray, np.ndarray]:
    """(sums, areas): year x group x sea. ``group`` per cell: 0 refuge, 1 other good water, -1 left out."""
    s, w = np.zeros((n_years, 2, 2)), np.zeros((n_years, 2, 2))
    c = g["cell"].to_numpy()
    m = group[c] >= 0
    at = (year[g["at"].to_numpy()[m]], group[c[m]], sea[c[m]])
    np.add.at(s, at, (area[c] * g["x"].to_numpy())[m])
    np.add.at(w, at, area[c[m]])
    return s, w


def wrong_years(rows: pd.DataFrame, far: np.ndarray, shifts=range(1, 15)):
    """The storms laid over other years, without the cells that a real storm was near then."""
    T, c = far.shape[0], rows["cell"].to_numpy()
    gap = (rows["post1"] - rows["pre"]).to_numpy()
    for n in shifts:
        a = (rows["pre"].to_numpy() + 46 * n) % T
        ok = a + gap < T
        for i in range(int(gap.max()) + 1):
            ok &= (i > gap) | far[np.minimum(a + i, T - 1), c]
        yield rows.assign(pre=a, post1=a + gap)[ok]


def kinds_of_water(third: np.ndarray, reached: np.ndarray, place_sea: np.ndarray, loss: np.ndarray, hot: np.ndarray, area: np.ndarray) -> dict:
    """Refuges, other good water often reached by cyclones, and other good water seldom reached; all per 1-degree square."""
    other = (third == 0) | (third == 1)
    who = {"refuge": third == 2, "often reached": other & (reached >= OFTEN), "seldom reached": other & (reached < OFTEN)}
    total = area[third >= 0].sum()

    def mean(x, m):
        return float((x * area)[m].sum() / area[m].sum()) if m.any() else float("nan")

    return {n: {"area": float(area[m].sum() / total), "squares": int(m.sum()), "in_heatwave": mean(hot, m), "years_with_storm": mean(reached, m), "loss": mean(loss, m),
                "in_bay": float(area[m & (place_sea == 1)].sum() / area[m].sum()) if m.any() else float("nan")} for n, m in who.items()}


# ---------------------------------------------------------------- the run

def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    cfg = cfg or load_config()
    p = R.pieces(cfg)
    d, sc, k = p["d"], p["sc"], p["k"]
    cells, area, sea, year, Y = sc["cells"], k["area"], sc["cell_sea"], k["year"], k["n_years"]
    rows, far, W = C.crossed(sc), sc["cell_dist"] > H.FREE_KM, C.year_weights(k["n_years"], n_boot)
    chl, _, _ = H.load_record(cfg, "chl", d["starts"])

    def ready(values):
        z = H.zone(values, d["cells"], d["lon"], d["starts"], d["base"])
        kind = (sea[None, :] * 4 + k["season"][:, None]) * 3 + usual_class(z["F"][z["slot"]][:, cells])
        state = z["I"][:, cells]
        return state, kind, expected(state, kind, far, area)

    def squares(g, size=SIZE):
        place, corner = R.places(p["lat"], p["lon"], size)
        west = np.bincount(place, area * sea) / np.bincount(place, area)
        return per_square(g, place, corner, area, year, (west >= 0.5).astype(int)), len(corner)

    index = ready(d["values"])
    g = added(rows, *index)
    t, n = squares(g)
    refuges = json.loads((R.OUT / "refuges.json").read_text())
    third = np.array(refuges["map"]["third"])
    group = np.where(third == 2, 0, np.where(third >= 0, 1, -1))[k["place"]]

    def u2(g, W, only=None):
        s, w = by_group(g, group if only is None else np.where(sea == only, group, -1), area, year, sea, Y)
        return R.E.between(s, w, W, 1, 0)

    res = {"tests": {"U1": same_place(t, n, Y, n_boot)}, "beside": {}}
    draws, chance = u2(g, W), [float(u2(added(r, *index), W[:1])[0]) for r in wrong_years(rows, far)]
    res["tests"]["U2"] = quoted(draws, chance) | {"p": C.summary(draws)["p"], "moved": chance}
    s, w = by_group(g, group, area, year, sea, Y)
    res["added"] = {name: C.summary(C.mean_of(W @ s[:, i].sum(axis=1), W @ w[:, i].sum(axis=1))) for i, name in enumerate(("refuges", "others"))}
    res["added"]["crossings"] = [int((group[g["cell"]] == i).sum()) for i in (0, 1)]
    c = holm({m: r["p"] for m, r in res["tests"].items()})
    for m, r in res["tests"].items():
        r.update(holm_p=c[m], clear=bool(c[m] < 0.05 and (r["lo"] > 0 or r["hi"] < 0)), as_expected=bool(r["estimate"] > 0))
    u1 = res["tests"]["U1"]
    res["reading"] = "cyclones help more in some places than in others" if u1["clear"] and u1["as_expected"] else "it cannot be shown that the place matters"
    for i, name in enumerate(H.SEAS):
        res["beside"][name] = {"U1": same_place(t[t["sea"] == i].reset_index(drop=True), n, Y, n_boot), "U2": C.summary(u2(g, W, i))}
    res["beside"]["squares of 3°"] = {"U1": same_place(*squares(g, 3), Y, n_boot)}
    gc = added(rows, *ready(chl))
    res["beside"]["zone from chlorophyll-a"] = {"U1": same_place(*squares(gc), Y, n_boot), "U2": C.summary(u2(gc, W))}

    # how often cyclones come, seen by the satellite or not
    came = np.zeros((Y, k["n_places"]))
    came[year[np.clip(rows["pre"].to_numpy() + 1, 0, len(year) - 1)], k["place"][rows["cell"]]] = 1
    reached = came.mean(axis=0)
    pa = np.bincount(k["place"], area)
    hot = np.bincount(k["place"], area * p["hot"].mean(axis=0)) / pa
    learn = k["years"] <= R.LAST_OF_MAP
    z = R.zone_of(d, d["values"], cells)
    loss = R.of_places(*R.change(*R.by_place(z["A"], p["hot"], p["normal"], k), np.ones((1, Y))))[0]
    res["water"] = kinds_of_water(third, reached, k["place_sea"], np.nan_to_num(loss), hot, pa)
    res["map"] = {"corner": p["corner"].tolist(), "third": third.tolist(), "reached": reached.tolist(), "map_years": int(learn.sum())}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "rescued.json").write_text(json.dumps(res, indent=1, default=float))
    return res
