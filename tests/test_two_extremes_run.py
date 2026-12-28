"""The stages of the paper's numbers: heatwaves, calendar, normals, and one made-up ocean through the whole run."""

import numpy as np
import pandas as pd
import pytest

from picopast import mhw
from picopast.two_extremes import balance as B
from picopast.two_extremes import heat, run, stage


def test_the_quick_normals_are_those_of_the_definition():
    time = pd.date_range("1990-06-01", "2021-03-31")
    rng = np.random.default_rng(0)
    season = 200 * np.sin(2 * np.pi * time.day_of_year.to_numpy() / 365.25)
    sst = np.round(2700 + season[:, None] + rng.normal(0, 80, (len(time), 6)).cumsum(axis=0) * 0.02 + rng.normal(0, 60, (len(time), 6))).astype(np.float32)
    seas, high = mhw.climatology(sst, time)
    a, b = heat.normals(sst, time)
    assert np.allclose(a, seas, atol=2e-3) and np.allclose(b, high, atol=2e-3)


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
    a = -0.05 * h + rng.normal(0, 0.04, (T, n)) + rng.normal(0, 0.1, T)[:, None]
    for lag, up in enumerate((0.2, 0.1, 0.05)):
        a[lag:] += up * (near[:T - lag] <= 300)
    d = stage.folder("South Indian")
    d.mkdir(parents=True)
    a = np.where(rng.random((T, n)) < 0.2, np.nan, a).astype(np.float32)
    for name, v in {"chl": a, "bbp": 0.5 * a, "chl_normal": np.full((46, n), -1.0, np.float32), "bbp_normal": np.full((46, n), -2.8, np.float32), "hot": h, "hot_flat": h,
                    "warm": 1.5 * h, "near": near, "wind": np.where(near <= 500, 90, 0).astype(np.uint8)}.items():
        np.save(d / f"{name}.npy", v)
    np.savez(d / "cells.npz", index=np.arange(n), inner=330, cell=np.arange(n), lat=lat, lon=np.full(n, 60.0), area=np.full(n, 700.0))
    (tmp_path / "results").mkdir()
    yield {"h": h, "near": near}
    for f in (run._ocean, run._values, run._far):
        f.cache_clear()


def test_a_made_up_ocean_goes_through_every_version(made_up, monkeypatch):
    monkeypatch.setattr(run, "MEASURES", ("chl",))
    plan = run.plan_of("South Indian", "chl")
    res = run.compose("South Indian", "chl", {k: [run.sums(j) for j in jobs] for k, jobs in plan.items()})
    H, S, waters = run.exposures("South Indian")
    truth = 0.35 * (S.sum(axis=0)[:, 0].sum()) / (0.05 * H.sum())
    main = res["main"]
    assert waters == pytest.approx(330 * 700.0) and main["readable"]
    assert abs(res["beta"]["estimate"] + 0.05) < 0.004 and abs(res["theta"][0][0]["estimate"] - 0.2) < 0.02 and abs(res["theta"][2][8]["estimate"]) < 0.02
    assert main["share"]["estimate"] == pytest.approx(truth, rel=0.12)
    assert set(res["variations"]) >= {"40 days", "100 km", "200 km", "hurricanes", "no period means", "bands of latitude", "to 40 degrees", "own trend removed",
                                      "heatwaves without the warming trend", "1998-2011", "2012-2025", "weighted by normal chlorophyll",
                                      "72 days for heatwaves too", "boxes of 10 by 30 degrees"}
    assert abs(res["after_heatwaves"][0]["estimate"] + 0.05) < 0.005 and max(abs(x["estimate"]) for x in res["after_heatwaves"][1:]) < 0.005
    for k in ("72 days for heatwaves too", "no period means", "bands of latitude", "boxes of 10 by 30 degrees", "own trend removed", "1998-2011", "weighted by normal chlorophyll", "hurricanes"):
        assert res["variations"][k]["share"]["estimate"] == pytest.approx(truth, rel=0.3), k
    assert res["variations"]["100 km"]["gain"]["estimate"] < main["gain"]["estimate"] and abs(res["heat_before"]["estimate"]) < 0.03
    assert max(map(abs, res["moved"]["heatwave"])) < 0.02 and min(res["widen"].values()) >= 1.0
    c, early, late = res["change"], *(res["variations"][k] for k, _, _ in run.HALVES)
    assert c["loss"]["estimate"] == pytest.approx(late["loss"]["estimate"] - early["loss"]["estimate"]) and c["loss"]["lo"] < c["loss"]["estimate"] < c["loss"]["hi"]
    assert c["share"]["estimate"] == pytest.approx(late["share"]["estimate"] - early["share"]["estimate"]) and c["share"]["lo"] < 0 < c["share"]["hi"]
    both = run.together({"South Indian": res})["chl"]                                        # one ocean "together" is that ocean itself
    assert both["share"]["estimate"] == pytest.approx(main["share"]["estimate"]) and both["change"] == c and both["1998-2011"]["share"]["estimate"] == early["share"]["estimate"]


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
    got = {"warm": [run.sums(run.Job("South Indian", "heat", "warm")), *[run.sums(run.Job("South Indian", "lift", "warm", lag=k)) for k in range(B.LAGS)]],
           "ended": [run.sums(run.Job("South Indian", "lift", "hot", lag=k)) for k in range(B.LAGS)]}
    r = run.mirror("South Indian", got, np.full(B.N_BOOT + 1, -0.05))
    assert r["heatwave_warmth"]["estimate"] == pytest.approx(1.5, abs=0.01) and abs(r["ended"][0][0]["estimate"]) < 0.05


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


def test_the_second_calculation_agrees_on_made_up_series(made_up):
    """The plain code of ``check.py`` against the main code: heatwave days of one cell, and one regression with one lift."""
    from picopast.two_extremes import check

    time = pd.date_range("1991-01-01", "2025-12-31")
    rng = np.random.default_rng(4)
    noise = np.convolve(rng.normal(0, 1, len(time) + 40), np.ones(40) / 6, "valid")[: len(time)]
    sst = np.round(100 * (28 + 1.5 * np.sin(2 * np.pi * time.day_of_year.to_numpy() / 365.25) + 0.4 * noise)).astype(np.float32)[:, None]
    _, high = heat.normals(sst, time)
    hot = mhw.event_days(sst > high[mhw.day_of_year_366(time) - 1])
    ours = heat.per_period(hot.astype(np.uint8), stage.period_of(time), 1288)[:, 0] / stage.lengths()
    plain = check.heatwave_share(pd.Series(sst[:, 0], index=time))
    assert ours.max() == 1 and np.abs(plain.sort_index().to_numpy() - ours).max() < 1e-6
    r = check.regression("South Indian", every=1, lag=1)
    assert np.allclose(*r["heatwave_step"], atol=1e-6) and np.allclose(*r["lift"], atol=1e-6) and r["passages"] > 1000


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
