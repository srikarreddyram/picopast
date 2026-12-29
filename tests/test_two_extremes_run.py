"""The stages of the paper's numbers: heatwaves, calendar, normals, and one made-up ocean through the whole run."""

import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from picopast import mhw
from picopast.two_extremes import balance as B
from picopast.two_extremes import fetch, heat, run, stage


class InOrder:
    """Stands in for the pool of workers: one job after the other, in this process."""

    @staticmethod
    def map(f, jobs, chunksize=1):
        return [f(j) for j in jobs]


def test_the_quick_normals_are_those_of_the_definition():
    time = pd.date_range("1990-06-01", "2021-03-31")
    rng = np.random.default_rng(0)
    season = 200 * np.sin(2 * np.pi * time.day_of_year.to_numpy() / 365.25)
    sst = np.round(2700 + season[:, None] + rng.normal(0, 80, (len(time), 6)).cumsum(axis=0) * 0.02 + rng.normal(0, 60, (len(time), 6))).astype(np.float32)
    seas, high = mhw.climatology(sst, time)
    a, b, c = heat.normals(sst, time)
    assert np.allclose(a, seas, atol=2e-3) and np.allclose(b, high, atol=2e-3)
    assert np.allclose(c, -mhw.climatology(-sst, time)[1], atol=2e-3)                            # the 10th percentile is the 90th of the sign turned round


def test_days_become_periods_and_southern_years_start_in_july():
    days = pd.date_range("1997-12-30", "2026-01-03")
    p = stage.period_of(days)
    assert (p[:2] == -1).all() and p[2] == 0 and p[-1] == -1
    got = heat.per_period(np.ones((len(days), 2), np.uint8), p, 1288)
    assert np.array_equal(got[:, 0], stage.lengths()) and set(stage.lengths()) == {5, 6, 8}
    c, south = stage.calendar(), stage.blocks(True)
    assert np.array_equal(stage.blocks(False), c.year - 1998)
    same = south[c.get_loc(pd.Timestamp("2005-07-04"))]
    assert same == 7 == south[c.get_loc(pd.Timestamp("2006-06-26"))] and south[c.get_loc(pd.Timestamp("2005-06-26"))] == 6
    assert south[0] == south[-1] == 27 and (np.bincount(south) == 46).all()


def test_the_normal_is_the_mean_of_the_slot_and_its_neighbours():
    cycle = np.arange(46.0)
    x = np.tile(cycle, 28)[:, None].repeat(2, axis=1).astype(np.float32)
    x[:, 1] = np.nan
    x[5:9, 1] = 1.0                                                                             # four values are too few for a normal
    n = stage.normal_of(x)
    assert n[10, 0] == pytest.approx(10.0) and n[0, 0] == pytest.approx((45 + 0 + 1) / 3) and np.isnan(n[:, 1]).all()
    a = stage.anomaly(x, n)
    assert np.allclose(a[46 + 10, 0], 0.0) and a.shape == x.shape
    line = np.linspace(0, 2, 1288)[:, None] + 0.1 * np.sin(np.arange(1288))[:, None]
    flat = stage.without_trend(line.astype(np.float32))
    assert abs(np.polyfit(np.arange(1288), flat[:, 0], 1)[0]) < 1e-7 and flat.std() < 0.08


def test_the_nearest_storm_of_a_period_gives_distance_and_wind():
    day = (pd.Timestamp("1999-01-03") - pd.Timestamp("1970-01-01")).days
    p = {"cell": np.array([7, 7, 7, 9]), "km": np.array([250.0, 80.0, 90.0, 40.0], np.float32), "day": np.array([day, day + 1, day + 2, day + 400 * 30]),
         "wind": np.array([100.0, 40.0, 70.0, 50.0], np.float32)}
    near, wind = stage.nearest(p, np.array([3, 7, 9]))
    assert near[46, 1] == 80.0 and wind[46, 1] == 40 and np.isinf(near[:, 0]).all() and np.isinf(near[46, 2])


@pytest.fixture()
def made_up(tmp_path, monkeypatch):
    """One ocean of 400 cells and 28 years in the files that ``stage.build`` writes: a heatwave step of -0.05, a lift of 0.2, 0.1, 0.05 for
    three periods in every ring, whole-ocean weeks and noise."""
    monkeypatch.setattr(stage.world, "OUT", tmp_path)
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "MOVES", (4, 9, 14, 19))
    monkeypatch.setattr(B, "N_BOOT", 300)
    for f in (run._ocean, run._values, run._far):
        f.cache_clear()
    rng, T, n = np.random.default_rng(5), 1288, 400
    lat, x, y = np.r_[np.full(330, 18.0), np.full(70, 37.0)], np.tile(np.arange(20), 20) * 25.0, np.repeat(np.arange(20), 20) * 25.0
    h, near = np.zeros((T, n), np.float32), np.full((T, n), np.inf, np.float32)
    for _ in range(500):
        t, a, b, r = rng.integers(0, T), rng.uniform(0, 500), rng.uniform(0, 500), rng.uniform(80, 220)
        h[t:t + rng.integers(1, 9), np.hypot(x - a, y - b) < r] = 1.0
    for _ in range(260):
        t, c = rng.integers(3, T), rng.uniform(-300, 800)
        near[t] = np.minimum(near[t], np.abs(y - c))
    near[near > 500] = np.inf
    strong, cold = h * (rng.random((T, n)) < 0.3), np.zeros((T, n), np.float32)
    for _ in range(200):
        t, a, b = rng.integers(0, T), rng.uniform(0, 500), rng.uniform(0, 500)
        cold[t:t + rng.integers(1, 5), np.hypot(x - a, y - b) < 120] = 1.0
    cold[h > 0] = 0
    a = -0.05 * h - 0.02 * strong + 0.03 * cold + rng.normal(0, 0.04, (T, n)) + rng.normal(0, 0.1, T)[:, None]
    for lag, up in enumerate((0.2, 0.1, 0.05)):
        a[lag:] += up * (near[:T - lag] <= 300)
    d = stage.folder("South Indian")
    d.mkdir(parents=True)
    a = np.where(rng.random((T, n)) < 0.2, np.nan, a).astype(np.float32)
    a = stage.anomaly(a, stage.normal_of(a))                                                   # relative to the mean of all years, like the real files
    for name, v in {"chl": a, "bbp": 0.5 * a, "chl_normal": np.full((46, n), -1.0, np.float32), "bbp_normal": np.full((46, n), -2.8, np.float32), "hot": h, "hot_flat": h,
                    "strong": strong.astype(np.float32), "cold": cold, "warm": 1.5 * h, "near": near, "wind": np.where(near <= 500, 90, 0).astype(np.uint8)}.items():
        np.save(d / f"{name}.npy", v)
    np.savez(d / "cells.npz", index=np.arange(n), inner=330, cell=np.arange(n), lat=lat, lon=np.full(n, 60.0), area=np.full(n, 700.0))
    (tmp_path / "results").mkdir()
    yield {"h": h, "near": near, "strong": strong, "cold": cold}
    for f in (run._ocean, run._values, run._far):
        f.cache_clear()


def test_a_made_up_ocean_goes_through_every_version(made_up, monkeypatch):
    monkeypatch.setattr(run, "MEASURES", ("chl",))
    passes = run.clean("South Indian", InOrder())
    put = (run.exposures("South Indian")[1].sum(axis=0)[:, :3] @ [0.2, 0.1, 0.05]).sum() / stage.YEARS
    assert set(passes) == {"chl", "bbp", "carbon", "warm", "hot"} and passes["chl"][-1] == pytest.approx(put, rel=0.1)
    assert sorted(f.name for f in (stage.folder("South Indian") / "normal").iterdir()) == [f"{y}_free.npz" for y in ("bbp", "carbon", "chl", "hot", "warm")]
    plan = run.plan_of("South Indian", "chl")
    res = run.compose("South Indian", "chl", {k: [run.sums(j) for j in jobs] for k, jobs in plan.items()})
    H, S, waters = run.exposures("South Indian")
    step = 0.05 + 0.02 * made_up["strong"].sum() / made_up["h"].sum()                           # strong days take 0.07, the others 0.05
    truth = 0.35 * (S.sum(axis=0)[:, 0].sum()) / (step * H.sum())
    main = res["main"]
    assert waters == pytest.approx(330 * 700.0) and main["readable"]
    assert abs(res["beta"]["estimate"] + step) < 0.004 and abs(res["theta"][0][0]["estimate"] - 0.2) < 0.02 and abs(res["theta"][2][8]["estimate"]) < 0.02
    assert main["share"]["estimate"] == pytest.approx(truth, rel=0.12)
    assert set(res["variations"]) >= {"40 days", "100 km", "200 km", "hurricanes", "no period means", "bands of latitude", "to 40 degrees", "own trend removed",
                                      "heatwaves without the warming trend", "1998-2011", "2012-2025", "weighted by normal chlorophyll",
                                      "72 days for heatwaves too", "boxes of 10 by 30 degrees", "same place, same year", "strong heatwaves only", "against neither",
                                      "wakes counted once", "500 km", "all storms at once"}
    assert res["variations"]["all storms at once"]["share"]["estimate"] == pytest.approx(truth, rel=0.12) and 1.0 <= res["widen"]["scale"] < 1.2
    assert res["variations"]["wakes counted once"]["reach"]["cyclone"]["estimate"] < main["reach"]["cyclone"]["estimate"]
    by, cold = res["by_strength"], res["cold_spells"]
    assert abs(by["moderate"]["estimate"] + 0.05) < 0.004 and abs(by["strong"]["estimate"] + 0.07) < 0.004 and by["difference"]["hi"] < 0
    assert res["variations"]["strong heatwaves only"]["share"]["estimate"] == pytest.approx(truth * step * made_up["h"].sum() / (0.07 * made_up["strong"].sum()), rel=0.15)
    given = 0.03 * made_up["cold"][:, :330].sum() / (step * made_up["h"][:, :330].sum())                 # what cold spells give over what heatwaves take
    assert abs(cold["all"]["strength"]["cyclone"]["estimate"] - 0.03) < 0.004 and cold["all"]["share"]["estimate"] == pytest.approx(given, rel=0.12)
    assert {"all", "1998-2011", "2012-2025", "change"} == set(cold) and cold["change"]["share"]["lo"] < 0 < cold["change"]["share"]["hi"]
    assert res["variations"]["same place, same year"]["strength"]["heatwave"]["estimate"] == pytest.approx(-step, abs=0.004)
    assert abs(res["after_heatwaves"][0]["estimate"] + step) < 0.005 and max(abs(x["estimate"]) for x in res["after_heatwaves"][1:]) < 0.005
    for k in ("72 days for heatwaves too", "no period means", "bands of latitude", "boxes of 10 by 30 degrees", "own trend removed", "1998-2011", "weighted by normal chlorophyll", "hurricanes"):
        assert res["variations"][k]["share"]["estimate"] == pytest.approx(truth, rel=0.3), k
    assert res["variations"]["100 km"]["gain"]["estimate"] < main["gain"]["estimate"] and abs(res["heat_before"]["estimate"]) < 0.03
    assert max(map(abs, res["moved"]["heatwave"])) < 0.02 and min(res["widen"].values()) >= 1.0
    assert all(abs(x["estimate"]) < 0.02 for x in res["weeks_before"]["storm"]) and all(abs(x["estimate"]) < 0.005 for x in res["weeks_before"]["heatwave"])
    c, early, late = res["change"], *(res["variations"][k] for k, _, _ in run.HALVES)
    assert c["loss"]["estimate"] == pytest.approx(late["loss"]["estimate"] - early["loss"]["estimate"]) and c["loss"]["lo"] < c["loss"]["estimate"] < c["loss"]["hi"]
    assert c["share"]["estimate"] == pytest.approx(late["share"]["estimate"] - early["share"]["estimate"]) and c["share"]["lo"] < 0 < c["share"]["hi"]
    both = run.together({"South Indian": res})                                               # one ocean "together" is that ocean itself
    assert both["chl, cold spells"]["share"]["estimate"] == pytest.approx(cold["all"]["share"]["estimate"]) and both["chl, cold spells"]["change"] == cold["change"]
    both = both["chl"]
    assert both["share"]["estimate"] == pytest.approx(main["share"]["estimate"]) and both["change"] == c and both["1998-2011"]["share"]["estimate"] == early["share"]["estimate"]
    assert set(both["versions"]) == set(res["variations"])
    assert all(both["versions"][k][w][q] == pytest.approx(v[w][q]) for k, v in res["variations"].items() for w in ("share", "loss") for q in ("estimate", "lo"))
    dip = main["loss"]["estimate"] * res["weeks_before"]["heatwave"][0]["estimate"] / res["beta"]["estimate"]
    assert res["variations"]["less the difference 32 days before"]["loss"]["estimate"] == pytest.approx(main["loss"]["estimate"] - dip)


def _stormy_half(rng, often: float, T: int = 1288, n: int = 400) -> np.ndarray:
    """Distances of storms that come in one season to the first 200 cells, each over nine of twenty columns, and never to the others."""
    near, slot, column = np.full((T, n), np.inf, np.float32), np.arange(T) % 46, np.arange(200) % 20
    for t in np.flatnonzero((slot > 20) & (slot < 36) & (rng.random(T) < often)):
        away = np.abs(column - rng.integers(0, 20))
        km = 65 * np.minimum(away, 20 - away) + rng.uniform(0, 40, 200)
        near[t, :200] = np.where(km < 500, km, np.inf)
    return near


def test_storms_hidden_in_the_normal_are_found(made_up, monkeypatch):
    """Storms that come every year to one part of the ocean and never to the other. The mean of all years there contains their blooms: the
    plan's method misses a good part of the lift and its wrong years lie below zero; the cleaned normal returns what was put in."""
    monkeypatch.setattr(run, "MEASURES", ("chl",))
    f, rng, T, n = stage.folder("South Indian"), np.random.default_rng(8), 1288, 400
    near = _stormy_half(rng, 0.08)                                                               # about one storm a year
    a = rng.normal(0, 0.02, (T, n)) + rng.normal(0, 0.1, T)[:, None]
    a = (a + run._effect(B.ring_of(near), run.KNOWN)).astype(np.float32)
    np.save(f / "chl.npy", stage.anomaly(a, stage.normal_of(a)))
    np.save(f / "near.npy", near)
    np.save(f / "hot.npy", np.zeros((T, n), np.float32))
    run._ocean.cache_clear()
    run._far.cache_clear()
    passes = run.clean("South Indian", InOrder(), ("chl",))["chl"]
    plan, one = run.plan_of("South Indian", "chl"), np.ones((1, stage.YEARS))
    passed = run.exposures("South Indian")[1].sum(axis=0) / stage.YEARS
    gain = lambda jobs: (run.lifts([run.sums(j) for j in jobs], one, 3)[0] * passed).sum() / (run.KNOWN * passed).sum()                # noqa: E731
    assert gain(plan["as planned"]) < 0.85 and gain(plan["main"][1:]) == pytest.approx(1.0, abs=0.03) and len(passes) > 3
    planned, cleaned = (np.mean([gain([replace(j, normal=k) for j in plan[f"moved {m}"][1:]]) for m in run.MOVES]) for k in (run.PLANNED, run.FREE))
    assert planned < -0.15 and abs(cleaned) < 0.08
    lift = run._panel(run.sums(plan["all storms at once"][0]), one, 3)[1]
    assert (lift[0] * passed).sum() / (run.KNOWN * passed).sum() == pytest.approx(1.0, abs=0.04)


def test_the_known_lift_comes_back(made_up, monkeypatch):
    """The check that ``run known`` makes in every ocean, and the made-up record it uses."""
    monkeypatch.setattr(run, "saved", lambda: ["South Indian"])
    got = run.known(InOrder())["South Indian"]
    assert np.allclose(got[run.FREE], 1.0, atol=0.03) and max(got[run.PLANNED]) < min(got[run.FREE])
    assert not list((stage.folder("South Indian") / "normal").glob("made*"))


def test_what_overlapping_wakes_hide(made_up, monkeypatch):
    """With a perfect normal all of the lift comes back from water without an older wake, and a little less from all passages."""
    monkeypatch.setattr(run, "saved", lambda: ["South Indian"])
    f, rng, T, n = stage.folder("South Indian"), np.random.default_rng(9), 1288, 400
    a = np.zeros((T, n), np.float32)
    for t in range(1, T):
        a[t] = 0.9 * a[t - 1] + rng.normal(0, 0.03, n)                                           # what differs today differs for months
    for name, x in {"chl": a, "near": _stormy_half(rng, 0.25), "hot": np.zeros((T, n), np.float32)}.items():
        np.save(f / f"{name}.npy", x)
    run._ocean.cache_clear()
    got = run.overlap(step=1)["South Indian"]
    assert np.allclose(got["untouched water"], 1.0, atol=1e-3) and 0.7 < max(got["all passages"]) < 0.97


def test_years_left_out_one_at_a_time(made_up, monkeypatch):
    """Heatwaves that take twice as much in 2023 and 2024: without the two the second half gives the plain step back. The shares without a
    single year are those of a plain sum over the other years."""
    f, a, years = stage.folder("South Indian") / "chl.npy", np.load(stage.folder("South Indian") / "chl.npy"), stage.blocks(True)
    x = a - 0.05 * made_up["h"] * np.isin(years, [k - stage.FIRST for k in run.RECORD])[:, None]
    np.save(f, stage.anomaly(x, stage.normal_of(x)).astype(np.float32))
    run._ocean.cache_clear()
    run.clean("South Indian", InOrder(), ("chl",))
    plan, W = run.plan_of("South Indian", "chl")["main"], run.years_drawn()
    H, S, waters = run.exposures("South Indian")
    draws = {}
    for when, U in (("", W), ("_early", run.years_drawn(0, 14))):
        got = [run.sums(j) for j in plan]
        d = B.balance(B.solve(got[0]["A"], got[0]["b"], U)[:, 0], run.lifts(got[1:], U, 3), H, S, U, float(stage.YEARS), waters)["draws"]
        draws |= {f"{k}{when}": d[k] for k in ("loss", "gain")}
    np.savez(run.RESULTS / "south_indian_chl.npz", **draws)
    monkeypatch.setattr(run, "saved", lambda: {"South Indian": {"chl": {"widen": {"heatwave": 1.0, "cyclone": 1.0}}}})
    r = run.one_year(InOrder())
    kept = np.array([k for k in range(14, 28) if stage.FIRST + k not in run.RECORD])
    step = r["all"]["loss"]["estimate"] / H[kept].mean()
    assert r["all"] == r["South Indian"] and step == pytest.approx(0.05 + 0.02 * 0.3, abs=0.004)
    g, alone = [run.sums(j) for j in plan], r["one year left out"]

    def plain(k: int, years: range) -> float:
        u = np.array([float(y in years and y != k) for y in range(stage.YEARS)])
        return (run.lifts(g[1:], u[None], 3)[0] * np.tensordot(u, S, 1)).sum() / (-B.solve(g[0]["A"], g[0]["b"], u[None])[0, 0] * (u @ H))
    assert [len(v) for v in alone.values()] == [28, 28] and r["left out"] == [2023, 2024] and (run.RESULTS / "one_year.json").exists()
    for kind, k, among in (("own half", 3, range(14)), ("own half", 25, range(14, 28)), ("whole record", 25, range(28))):
        assert alone[kind][k] == pytest.approx(plain(k, among))
    draws["loss"][0] *= 1.01
    np.savez(run.RESULTS / "south_indian_chl.npz", **draws)
    with pytest.raises(ValueError, match="not the data"):
        run.one_year(InOrder())


def test_water_that_differs_before_the_event_is_seen(made_up):
    """A dip of 0.05 in the 8 days before every storm turns up there and only there; so does one of 0.04 in the 8 days before heatwave days."""
    f, one, plan = stage.folder("South Indian") / "chl.npy", np.ones((1, stage.YEARS)), run.plan_of("South Indian", "chl")
    a, h, near = np.load(f), made_up["h"], made_up["near"]

    def steps(jobs: str, first: int, last: int, dip: np.ndarray) -> np.ndarray:
        got = []
        for d in (0 * dip, dip):
            np.save(f, np.concatenate([a[:-1] - d, a[-1:]]).astype(np.float32))
            run._ocean.cache_clear()
            run._values.cache_clear()
            got.append(np.array([B.solve(g["A"], g["b"], one)[0, first:last] for g in map(run.sums, (replace(j, normal=run.PLANNED) for j in plan[jobs]))]))
        return got[1] - got[0]

    storm = steps("weeks before a storm", 0, 3, 0.05 * (near[1:] <= 300))                        # 4, 3, 2 and 1 periods before
    assert np.allclose(storm[3], -0.05, atol=0.005) and np.allclose(storm[:3], 0, atol=0.005)
    heat = steps("weeks before a heatwave", 0, 1 + run.EARLY, 0.04 * h[1:])[0]                   # in the heatwave, then 1, 2, 3, 4 periods before
    assert np.allclose(heat, [0, -0.04, 0, 0, 0], atol=0.002)


def test_each_place_against_itself_in_the_same_year():
    """Years that are poor at a place and full of heatwaves there fool the main step, not this one; and the sums are those of a plain
    regression with one term for every cell and year and one for every period."""
    rng, T, n, years = np.random.default_rng(6), 46 * 6, 220, 6
    block, state = np.repeat(np.arange(years), 46), rng.normal(0, 0.1, (years, n))
    h = (rng.random((T, n)) < np.clip(0.25 - 1.5 * state[block], 0, 1)).astype(np.float32)
    ring = np.where(rng.random((T, n)) < 0.01, rng.integers(0, 3, (T, n)), -1).astype(np.int8)
    a = -0.05 * h + state[block] + rng.normal(0, 0.05, T)[:, None] + rng.normal(0, 0.03, (T, n))
    a = np.where(rng.random((T, n)) < 0.3, np.nan, a).astype(np.float32)
    w = rng.uniform(0.5, 1.0, n)
    fooled, ours = (B.solve(*f(a, h, ring, w, block, lags=2), np.ones((1, years)))[0] for f in (B.heat_sums, B.heat_sums_within))
    assert fooled[0] < -0.08 and ours[0] == pytest.approx(-0.05, abs=0.002)
    t, c = np.nonzero(np.isfinite(a))
    t, c = t[t >= 1], c[t >= 1]
    X = np.zeros((t.size, 7 + T + years * n), np.float32)
    X[:, 0] = h[t, c]
    for lag in range(2):
        r = ring[t - lag, c]
        X[np.flatnonzero(r >= 0), 1 + 3 * lag + r[r >= 0]] = 1
    X[np.arange(t.size), 7 + t] = 1
    X[np.arange(t.size), 7 + T + block[t] * n + c] = 1
    v = np.sqrt(w[c])
    from scipy.sparse import csr_matrix
    from scipy.sparse.linalg import lsqr

    plain = lsqr(csr_matrix(X * v[:, None]), a[t, c].astype(float) * v, atol=1e-13, btol=1e-13, iter_lim=5000)[0]
    assert np.allclose(ours, plain[:7], atol=1e-5)


def test_overlapping_wakes_can_be_counted_once():
    ring = np.full((8, 2), -1, np.int8)
    ring[1, 0], ring[3, 0], ring[2, 1] = 0, 2, 1                                                   # two storms two periods apart, and one alone
    w, days, block = np.array([10.0, 1.0]), np.full(8, 8.0), np.zeros(8, int)
    full, one = (B.exposure(np.zeros((8, 2)), ring, w, days, block, lags=4, once=k)[1][0] for k in (False, True))
    assert full[0].tolist() == [80.0] * 4 and one[0].tolist() == [80.0, 80.0, 0.0, 0.0]            # the first wake ends where the second begins
    assert one[2].tolist() == full[2].tolist() == [80.0] * 4 and one[1].tolist() == full[1].tolist() == [8.0] * 4


def test_boxes_take_out_a_seesaw_inside_one_ocean():
    lat, lon = np.array([5.1, 14.9, 15.1, -5.1, 34.9]), np.array([179.9, 179.9, -179.9, 60.0, -30.1])
    assert run.group_of(lat, lon, False).tolist() == [0, 0, 1, 0, 2] and run.group_of(lat, lon, True).tolist() == [50, 50, 61, 20, 102]
    rng, T, n = np.random.default_rng(1), 460, 600                              # ten years of an ocean whose two sides move against each other, like El Niño
    lon = np.repeat([130.0, 200.0], n // 2)
    side, state = np.where(lon < 180, 1.0, -1.0), np.repeat(rng.normal(0, 0.1, 10), 46)[:, None]
    h = (rng.random((T, n)) < 0.2 - 1.5 * state * side).astype(np.float32)         # heatwaves come where the chlorophyll is low anyway
    a = (-0.05 * h + state * side + rng.normal(0, 0.03, (T, n))).astype(np.float32)
    ring, w, block = np.full((T, n), -1, np.int8), np.ones(n), np.repeat(np.arange(10), 46)
    step = [B.solve(*B.heat_sums(a, h, ring, w, block, group=g), np.ones((1, 10)))[0, 0] for g in (None, run.group_of(np.full(n, 10.0), lon, True))]
    assert step[0] < -0.08 and step[1] == pytest.approx(-0.05, abs=0.002)


def test_the_balance_on_the_map_adds_up_to_the_balance_of_the_ocean(made_up, monkeypatch):
    monkeypatch.setattr(run, "smooth", lambda v, cell, w: v)
    d, n = stage.load("South Indian"), 330
    res = {"chl": {"widen": {"heatwave": 1.0, "cyclone": 1.0}}}
    monkeypatch.setattr(run, "saved", lambda: {"South Indian": res})
    rng = np.random.default_rng(2)
    beta, theta = -0.05 + 0.002 * rng.normal(size=41), np.tile(np.r_[0.2, 0.1, 0.05, np.zeros(6)], (41, 3, 1)) + 0.002 * rng.normal(size=(41, 3, 9))
    np.savez(run.RESULTS / "south_indian_chl.npz", beta=beta, theta=theta)
    got = run.places(n_draws=40)
    z = np.load(run.RESULTS / "places.npz")
    H, S, waters = run.exposures("South Indian")
    whole = stage.lengths().sum()
    assert z["south_indian_loss"] @ d["area"][:n] == pytest.approx(-beta[0] * H.sum() / whole, rel=1e-5)
    assert z["south_indian_gain"] @ d["area"][:n] == pytest.approx((theta[0] * S.sum(axis=0)).sum() / whole, rel=1e-5)
    more = z["south_indian_gain"] > z["south_indian_loss"]
    assert got["South Indian"]["estimate"] == pytest.approx(more.mean()) and got["all"] == got["South Indian"] and got["all"]["lo"] <= got["all"]["hi"]


def test_smoothing_keeps_to_the_study_cells():
    cell = np.array([5, 6, 7, 40, 1440 + 6])                                       # three neighbours, one far away, one a row above
    v, w = np.array([1.0, 2.0, 3.0, 10.0, 6.0]), np.array([1.0, 1.0, 1.0, 1.0, 3.0])
    assert run.smooth(v, cell, w, 3) == pytest.approx([(1 + 2 + 18) / 5, (1 + 2 + 3 + 18) / 6, (2 + 3 + 18) / 5, 10.0, (1 + 2 + 3 + 18) / 6])


def test_storms_that_end_heatwaves_and_the_mirror(made_up):
    run.clean("South Indian", InOrder(), ("warm", "hot"))
    got = {"warm": [run.sums(run.Job("South Indian", "heat", "warm")), *[run.sums(run.Job("South Indian", "lift", "warm", lag=k)) for k in range(B.LAGS)]],
           "ended": [run.sums(run.Job("South Indian", "lift", "hot", lag=k)) for k in range(B.LAGS)], "boxes": [run.sums(run.Job("South Indian", "heat", "warm", boxes=True))]}
    r = run.mirror("South Indian", got, np.full(B.N_BOOT + 1, -0.05))
    assert r["heatwave_warmth"]["estimate"] == pytest.approx(1.5, abs=0.01) and abs(r["ended"][0][0]["estimate"]) < 0.05
    assert r["heatwave_warmth_in_boxes"]["estimate"] == pytest.approx(1.5, abs=0.01)


def test_holm_and_the_verdicts():
    assert run.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    def s(e, lo, hi, p):
        return {"estimate": e, "lo": lo, "hi": hi, "p": p}
    good = {"chl": {"beta": s(-0.1, -0.15, -0.05, 0.0005), "main": {"gain": s(1, 0.5, 1.5, 0.0005), "loss": s(4, 3, 5, 0.0005), "net": s(-3, -4, -2, 0.0005),
                                                                   "share": s(0.25, 0.1, 0.4, 0.0005), "readable": True}}}
    more = {"chl": {**good["chl"], "main": {**good["chl"]["main"], "share": s(1.6, 1.2, 2.0, 0.0005), "net": s(2, 1, 3, 0.0005)}}}
    dim = {"chl": {**good["chl"], "main": {**good["chl"]["main"], "gain": s(1, -0.5, 2.5, 0.2), "readable": False}}}
    names = run.TESTED
    v = run.verdicts({names[0]: good, names[1]: good, names[2]: good, names[3]: good, names[4]: more})
    assert v["oceans"][names[4]]["H3"]["word"] == "contradicted" and v["claim_stands"] and v["not_below_one"] == [names[4]]
    v = run.verdicts({names[0]: good, names[1]: dim, names[2]: good, names[3]: good, names[4]: more})
    assert v["oceans"][names[1]]["H2"]["word"] == "cannot tell" and v["oceans"][names[1]]["H3"]["word"] == "cannot tell" and not v["claim_stands"]


def test_the_second_calculation_agrees_on_made_up_series(made_up, monkeypatch, tmp_path):
    """The plain code of ``check.py`` against the main code: heatwave days of one cell, and one regression with one lift."""
    from picopast.two_extremes import check

    time = pd.date_range("1991-01-01", "2025-12-31")
    rng = np.random.default_rng(4)
    noise = np.convolve(rng.normal(0, 1, len(time) + 40), np.ones(40) / 6, "valid")[: len(time)]
    sst = np.round(100 * (28 + 1.5 * np.sin(2 * np.pi * time.day_of_year.to_numpy() / 365.25) + 0.4 * noise)).astype(np.float32)[:, None]
    monkeypatch.setattr(heat, "SST", tmp_path / "sst.npy")
    np.save(heat.SST, sst.astype(np.int16))
    start, ours = heat.block((0, 1, time.values))
    plain, cold = (check.heatwave_share(pd.Series(sign * sst[:, 0], index=time)).sort_index() for sign in (1, -1))
    for k, p in (("hot", plain["hot"]), ("strong", plain["strong"]), ("cold", cold["hot"])):
        share = ours[k][:, 0] / stage.lengths()
        assert share.max() == 1 and np.abs(p.to_numpy() - share).max() < 1e-6, k
    assert (ours["strong"] <= ours["hot"]).all() and not ((ours["hot"] == 8) & (ours["cold"] > 0)).any()
    assert ours["hot_year"].shape == (35, 1) and ours["hot_year"][7:].sum() == ours["hot"].sum() and ours["cold_year"][7:].sum() == ours["cold"].sum()
    r = check.regression("South Indian", every=1, lag=1)
    assert np.allclose(*r["heatwave_step"], atol=1e-6) and np.allclose(*r["lift"], atol=1e-6) and r["passages"] > 1000
    assert check.cleaned("South Indian") == {}
    run.clean("South Indian", InOrder(), ("chl",))
    c, q = check.cleaned("South Indian"), check.regression("South Indian", every=1, lag=1)
    assert c["chl_largest_difference"] < 1e-6 < 0.005 < c["chl_largest_correction"] and c["chl_normals_compared"] == 46 * check.CELLS
    assert np.allclose(*q["lift"], atol=1e-6) and max(np.subtract(q["lift"][0], r["lift"][0])) > 0.001


def test_the_four_pixels_of_a_cell_are_held_against_all_36(monkeypatch, tmp_path):
    """The answer of the server is made up from its own global grid, so the test also shows that the four are the ones that ``fetch`` reads."""
    from picopast.two_extremes import check, fetch, world

    lat, lon = (q.ravel() for q in np.meshgrid(np.arange(10.125, 12, 0.25), np.arange(200.125, 203, 0.25), indexing="ij"))
    monkeypatch.setattr(stage, "load", lambda name: {"lat": np.r_[lat, -30.125], "lon": np.r_[lon, 20.125], "inner": lat.size + 1})
    monkeypatch.setattr(world, "OUT", tmp_path)
    (tmp_path / "results").mkdir()

    def answer(start, names, north_to_south, west_to_east):
        row, col = np.rint((90 - north_to_south) * 24 - 0.5).astype(int), np.rint((west_to_east + 180) * 24 - 0.5).astype(int)
        read = ((row - fetch.ROWS[0]) % fetch.STEP == 0)[:, None] & ((col - fetch.COLS[0]) % fetch.STEP == 0)
        cell = 0.01 * (row // 6)[:, None] + 0.02 * (col // 6)
        gap = read & (np.floor(west_to_east * 4) == -160 * 4)                                      # one of twelve columns of cells
        return {"chlor_a": np.where(gap, 9.97e36, 10**cell).astype(np.float32), "bbp_443": (10 ** (cell + 0.1 * read)).astype(np.float32)}

    monkeypatch.setattr(check, "subset", answer)
    got = check.pixels(dates=("2001-02-10", "2008-05-16"))
    six = got["all"]
    assert set(got) == {"dates", "side", "all", *world.BASINS} and six["bbp"]["values"] == 6 * 2 * lat.size
    assert abs(six["chl"]["mean"]) < 1e-6 and six["chl"]["rms"] < 1e-5 and abs(six["chl"]["missed"] - 1 / 12) < 1e-9
    assert abs(six["bbp"]["mean"] - 0.1 * 32 / 36) < 1e-5 and six["bbp"]["missed"] == 0
    assert (tmp_path / "results" / "check_pixels.json").exists()


def test_noaas_categories_become_cells_and_bits():
    from picopast.two_extremes import fetch

    a = np.zeros((10, 10), np.int8)
    a[:5, :5] = -127                                                                            # all land
    a[:5, 5:] = 1
    a[5:, :5][:2] = 2                                                                           # ten of 25 water pixels
    a[5:, 5:] = -2
    a[5:, 5:][0, :3] = 3                                                                        # ice, but all three water pixels are hot
    assert fetch.in_heatwave(a).tolist() == [[False, True], [False, True]]
    late = np.where(a < 0, 251, a).astype(np.uint8)
    assert np.array_equal(fetch.in_heatwave(late), fetch.in_heatwave(a))
    flags = np.random.default_rng(1).random((7, 29)) < 0.4
    pick = np.array([0, 3, 8, 9, 28])
    assert np.array_equal(heat.bits(np.packbits(flags, axis=1), pick), flags[:, pick])


def test_four_or_nine_pixels_make_a_cell():
    for k in (2, 3):
        v = np.full((k * 320, k * 1440), -32767.0, np.float32)
        v[:k, :k] = 0.1                                                                        # the north-western corner of the map: 39.875N, 179.875W
        v[0, 0], v[-1, -1] = np.nan, 10.0
        whole, n = fetch.to_cells(v, 0.0)
        assert whole[319, 720] == -10_000 and n[319, 720] == k * k - 1 and whole[0, 719] == 10_000 and n[0, 719] == 1 and (n > 0).sum() == 2


def test_the_growth_of_heatwaves_with_and_without_the_warming(made_up, monkeypatch):
    """Heatwaves that are thinned in the first half grow; the ones without the warming, left alone, do not. Another reach than the saved one is an error."""
    name, block, days = "South Indian", stage.blocks(True), stage.lengths()[:, None]
    hot = np.where((block < 14)[:, None], 0.25, 1.0).astype(np.float32) * made_up["h"]
    np.save(stage.folder(name) / "hot.npy", hot)
    run._ocean.cache_clear()
    monkeypatch.setattr(stage.world, "BASINS", {name: stage.world.BASINS[name]})
    want = {k: [(v * days)[(block >= a) & (block < b), :330].sum() / (330 * 14 * 365.25) for _, a, b in run.HALVES] for k, v in (("hot", hot), ("hot_flat", made_up["h"]))}
    path, saved = run.RESULTS / "south_indian.json", lambda x: {"chl": {"variations": {h: {"reach": {"heatwave": {"estimate": v}}} for (h, _, _), v in zip(run.HALVES, x)}}}
    path.write_text(json.dumps(saved(want["hot"])))
    got = run.growth()
    for k in want:
        assert got[name][k] == pytest.approx(want[k], rel=1e-5) and got["all"][k] == pytest.approx(got[name][k])
    assert got["all"]["hot"][1] / got["all"]["hot"][0] > 3 and 0.8 < got["all"]["hot_flat"][1] / got["all"]["hot_flat"][0] < 1.25
    path.write_text(json.dumps(saved([v * 1.01 for v in want["hot"]])))
    with pytest.raises(ValueError, match="not the reach"):
        run.growth()


def test_one_sensor_alone_gives_the_same_balance(made_up, monkeypatch, tmp_path):
    """The other sensor reads everything a little higher, sees less, and has noise of its own; the balance must not mind."""
    rng, name, starts = np.random.default_rng(3), "South Indian", stage.calendar()
    d = stage.load(name)
    x = d["chl"] + d["chl_normal"][0, 0] + 0.05 + rng.normal(0, 0.02, d["chl"].shape)
    x[rng.random(x.shape) < 0.1] = np.nan
    for i, t in enumerate(starts):
        if 2003 <= t.year <= 2021:
            np.savez(tmp_path / f"{t:%Y%m%d}.npz", chl=np.where(np.isfinite(x[i]), np.round(np.nan_to_num(x[i]) * fetch.SCALE), fetch.MISSING).astype(np.int16))
    monkeypatch.setattr(stage, "study", lambda cfg: {"cell": np.arange(400), "column": np.arange(400)})
    monkeypatch.setattr(stage.world, "BASINS", {name: stage.world.BASINS[name]})
    monkeypatch.setattr(fetch, "aqua_path", lambda cfg, t: tmp_path / f"{t:%Y%m%d}.npz")
    left = stage.one_sensor(None)
    run._ocean.cache_clear()
    a, b = (stage.load(name)[k] for k in ("aqua", "same"))
    years = (starts.year >= 2003) & (starts.year <= 2021)
    assert left[name] == pytest.approx(0.9, abs=0.01) and np.array_equal(np.isfinite(a), np.isfinite(b)) and not np.isfinite(a[~years]).any()
    (run.RESULTS / "south_indian.json").write_text('{"chl": {"widen": {"heatwave": 1.0, "cyclone": 1.0}}}')
    got = run.one_sensor(InOrder())
    H, S, _ = run.exposures(name)
    step, y = 0.05 + 0.02 * made_up["strong"].sum() / made_up["h"].sum(), slice(*run.SENSOR)
    truth = (S[y].sum(axis=0)[:, :3] @ [0.2, 0.1, 0.05]).sum() / (step * H[y].sum())
    for k in ("aqua", "same"):
        assert got[name][k]["share"]["estimate"] == pytest.approx(truth, rel=0.15) and got["all"][k]["share"]["estimate"] == pytest.approx(got[name][k]["share"]["estimate"])
        assert abs(got[name][k]["beta"]["estimate"] + step) < 0.006
