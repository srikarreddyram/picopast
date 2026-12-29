"""The float part of the paper on made-up floats with known effects, and the pieces that read a profile."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import floats
from picopast.heatwave_depth import rho0
from picopast.two_extremes import balance as B
from picopast.two_extremes import depths, lid, stage, water


def test_the_deep_layer_needs_values_down_to_175_metres():
    p = np.arange(0.0, 201.0, 10.0)
    c = np.where(p < 100, 0.2, 0.1)
    assert floats.upper_mean(p, c, 200.0) == pytest.approx(0.15, abs=0.01) and np.isfinite(floats.upper_mean(p[p <= 180], c[p <= 180], 200.0))
    assert np.isnan(floats.upper_mean(p[p <= 170], c[p <= 170], 200.0)) and floats.upper_mean(p, c) == pytest.approx(0.2, abs=0.01)
    hole = np.where((p > 60) & (p < 100), np.nan, c)
    assert np.isnan(floats.upper_mean(p, hole, 200.0))


def test_single_spikes_of_scatter_are_taken_out():
    v = np.full(12, 1e-3)
    v[5], v[8] = 0.05, np.nan
    out = water.smooth(v)
    assert np.isnan(out[8]) and np.nanmax(out) == pytest.approx(1e-3) and np.isnan(water.smooth(np.array([1.0, 2.0]))).all()


def test_the_layers_of_a_profile():
    p = np.arange(0.0, 251.0, 5.0)
    t, s = np.where(p <= 40, 28.0, 28 - 0.1 * (p - 40)), np.full(p.size, 35.0)
    c = np.where(p <= 10, 0.05, np.where(p <= 40, 0.2, 0.1))                                    # dimmed near the surface by day
    by_day, by_night = (water.layers(p, t, s, c, np.full(p.size, 5e-4), day) for day in (True, False))
    assert by_day["chl20"] == pytest.approx(0.2) and by_night["chl20"] < 0.15 and by_day["bbp200"] == pytest.approx(5e-4)
    assert by_day["chl200"] == pytest.approx((9 * 0.2 + 32 * 0.1) / 41, abs=0.002)


def test_what_lies_below_the_surface():
    d = pd.DataFrame({"wmo": ["1", "1", "2", "2"], "chl20": [0.1, 0.2, 0.1, np.nan], "chl200": [0.2, 0.4, 0.8, 0.5], "bbp20": 1e-3, "bbp200": [5e-4, 5e-4, 5e-4, 0.0]})
    got = water.contrast(d)
    assert got["chl"] == pytest.approx(4.0) and got["bbp"] == pytest.approx(0.5)                                   # each float counts once: 2 and 8 times


def test_a_float_is_a_line_through_the_periods():
    d = pd.DataFrame({"wmo": "1", "time": pd.to_datetime(["2012-01-02", "2012-01-05", "2012-01-20", "2012-06-01"]), "lat": [10.0, 10.2, 12.1, 15.0],
                      "lon": [359.8, 0.2, 2.0, 3.0], "chl20": [0.1, 0.1, 0.4, 0.2], "chl200": np.nan, "bbp20": 1e-3, "bbp200": 1e-3})
    z = water.paths(d)
    first = stage.period_of(["2012-01-02"])[0]
    assert z["chl20"][0, first] == pytest.approx(-1.0) and z["lat"][0, first] == pytest.approx(10.1) and np.isnan(z["chl20"][0, first + 1])
    assert z["lat"][0, first + 1] == pytest.approx(11.1) and z["lon"][0, first] % 360 == pytest.approx(0.0, abs=1e-6)       # across Greenwich
    assert np.isnan(z["lat"][0, first + 4])                                                                             # too long a hole
    assert water.cell_of([-39.9, 39.9, 41.0], [0.1, 359.9, 10.0]).tolist() == [0, 319 * 1440 + 1439, -1]


def test_the_lid_of_a_profile():
    p = np.arange(0.0, 301.0, 5.0)
    t, s = np.where(p <= 40, 28.0, np.maximum(28 - 0.1 * (p - 40), 12.0)), np.full(p.size, 35.0)
    n = np.where(p <= 80, 0.0, 0.1 * (p - 80))
    m = lid.measures(p, t, s, n)
    assert 40 < m["mld"] < 45 and m["step"] == pytest.approx(rho0(35.0, 12.0) - rho0(35.0, 28.0)) and m["no3"] == pytest.approx(5 / 21) and m["cline"] == pytest.approx(100.0)
    spike = np.where(p == 30, 9.0, n)
    assert lid.food_depth(p, spike) == pytest.approx(100.0) and lid.food_depth(p, n + 5) == 0.0 and np.isnan(lid.food_depth(p, 0 * n))
    far, near = (np.where((p > 60) & (p < q), np.nan, n) for q in (115, 105))                                  # 55 m and 45 m without a value where it rises
    assert np.isnan(lid.food_depth(p, far)) and lid.food_depth(p, near) == pytest.approx(60 + 45 * 2 / 2.5) and np.isnan(lid.food_depth(p[p > 25], n[p > 25]))
    short = lid.measures(*(v[p <= 170] for v in (p, t, s, n)))
    assert np.isnan(short["step"]) and short["mld"] == m["mld"] and np.isfinite(lid.measures(*(v[p <= 200] for v in (p, t, s, n)))["step"])


def test_the_layers_add_up_to_the_column():
    p = np.arange(0.0, 251.0, 5.0)
    c = np.where(p <= 100, 0.1 + 0.002 * p, np.maximum(0.3 - 0.004 * (p - 100), 0.01))
    got = depths.amounts(p, c)
    assert got[0] == pytest.approx(20 * 0.12) and got[5] == pytest.approx(50 * 0.2) and got.sum() == pytest.approx(200 * floats.upper_mean(p, c, 200.0), rel=0.02)
    assert np.isnan(depths.amounts(p[p < 170], c[p < 170])).all() and depths.amounts(p[p >= 10], c[p >= 10])[0] == pytest.approx(10 * 0.12 + 10 * 0.13)


def test_each_float_counts_against_its_own_column():
    days = pd.to_datetime(["2012-01-02", "2012-01-20", "2012-02-05", "2012-03-05"])
    one = np.array([1.0, 2.0, 1.0, 30.0])                                                                       # the last one: a sensor grown over
    d = pd.DataFrame([{"wmo": w, "time": t, "lat": 10.0, "lon": 60.0} | dict.fromkeys(depths.LAYERS, much * v) for w, much in (("1", 1.0), ("2", 40.0)) for t, v in zip(days, one)])
    z, usual = depths.lines(d)
    t = stage.period_of(days)
    assert usual.tolist() == pytest.approx([7 * 1.5, 40 * 7 * 1.5]) and np.allclose(z["0-20"][:, t[:3]], np.array([1, 2, 1]) / 10.5) and np.isnan(z["0-20"][:, t[3]]).all()


def test_a_float_file_gives_its_good_values_in_order(tmp_path):
    """Three profiles: a good one, turned upside down, with one bad nitrate; one with raw temperature and salt only; one of 1950, before the study."""
    p = np.arange(0.0, 301.0, 5.0)
    t, n = np.where(p <= 40, 28.0, np.maximum(28 - 0.1 * (p - 40), 12.0)), np.where(p <= 80, 0.0, 0.1 * (p - 80))
    late = [float((pd.Timestamp(d) - pd.Timestamp("1950-01-01")).days) for d in ("2015-06-01", "2015-06-11", "1950-06-01")]
    good, rows = np.full((3, p.size), b"1"), np.ones((3, 1))
    var = {"PRES": (rows * p)[:, ::-1], "TEMP": (rows * t)[:, ::-1], "PSAL": np.full((3, p.size), 35.0), "NITRATE": np.full((3, p.size), 7.0), "CHLA": np.full((3, p.size), 9.0)}
    adjusted = {"NITRATE_ADJUSTED": (rows * n)[:, ::-1].copy(), "TEMP_ADJUSTED": var["TEMP"] + 0.0, "PSAL_ADJUSTED": var["PSAL"] + 0.0}
    adjusted["NITRATE_ADJUSTED"][0, -3], bad = 40.0, good.copy()                                                # 40 at 10 m, marked as bad
    bad[0, -3] = b"4"
    for k in adjusted:
        adjusted[k][1] = np.nan
    ds = xr.Dataset({k: (("N_PROF", "N_LEVELS"), v) for k, v in (var | adjusted).items()} | {f"{k}_QC": (("N_PROF", "N_LEVELS"), bad if k == "NITRATE_ADJUSTED" else good) for k in var | adjusted}
                    | {"JULD": ("N_PROF", late), "LATITUDE": ("N_PROF", [10.0, 10.5, 11.0]), "LONGITUDE": ("N_PROF", [-60.0, -60.5, -61.0])})
    f = tmp_path / "4900001_Sprof.nc"
    ds.to_netcdf(f)
    d = lid.read(f)
    assert d["wmo"].tolist() == ["4900001"] * 2 and d["lon"].tolist() == [300.0, 299.5] and d["time"][0] == pd.Timestamp("2015-06-01")
    assert d["no3"][0] == pytest.approx(5 / 21) and d["cline"][0] == pytest.approx(100.0) and np.isnan(d["no3"][1])      # no adjusted nitrate, no value
    assert d["step"][1] == pytest.approx(d["step"][0]) and d["mld"][1] == pytest.approx(d["mld"][0]) and 40 < d["mld"][0] < 45
    assert water.read_float(f).empty                                                                            # chlorophyll as measured does not count


def test_a_sea_that_opens_counts_upwards():
    days = pd.to_datetime(["2012-01-02", "2012-01-20", "2012-02-05"])
    z, same = lid.lines(pd.DataFrame({"wmo": "1", "time": days, "lat": 10.0, "lon": 60.0, "chl20": 0.1, "chl200": 0.2, "bbp20": 1e-3, "bbp200": 1e-3,
                                      "mld": [10.0, 100.0, np.nan], "step": [4.0, 3.0, 2.0], "no3": [0.0, 1.5, np.nan], "cline": [90.0, 60.0, 0.0]}))
    t = stage.period_of(days)
    assert z["mld"][0, t[1]] > z["mld"][0, t[0]] and z["step"][0, t].tolist() == [-4, -3, -2] and z["no3"][0, t[1]] == 1.5 and z["cline"][0, t].tolist() == [-90, -60, 0]
    assert np.isfinite(same["chl20"][0, t[:2]]).all() and np.isnan(same["chl20"][0, t[2]]) and np.isfinite(z["chl20"][0, t[2]])


@pytest.fixture(scope="module")
def drifters():
    """90 floats over eight years: each with a level of its own, a yearly course, heatwaves (-0.15) and passages (+0.3, then half, then none)."""
    rng, F, T = np.random.default_rng(2), 90, stage.YEARS * stage.SLOTS
    t0, t1 = 14 * 46, 22 * 46
    live = np.zeros((F, T), bool)
    live[:, t0:t1] = True
    ocean = np.where(live, np.arange(F)[:, None] % 2, -1)
    month = np.broadcast_to(stage.calendar().month.to_numpy() - 1, (F, T)).copy()
    normal = 0.2 * np.sin(2 * np.pi * np.arange(T) / 46)[None] + rng.normal(0, 0.2, F)[:, None]
    h, near = np.zeros((F, T)), np.full((F, T), np.inf)
    for f in range(F):
        for t in rng.integers(0, T, 40):
            h[f, t:t + rng.integers(1, 8)] = 1.0
        near[f, rng.integers(0, T, 60)] = rng.uniform(0, 500, 60)
    y = rng.normal(0, 0.5, F)[:, None] + 1.3 * normal + 0.05 * month - 0.15 * h + rng.normal(0, 0.12, (F, T))
    for lag, up in enumerate((0.3, 0.15)):
        y[:, lag:] += up * (near[:, :T - lag] <= 300)
    y[rng.random((F, T)) < 0.2] = np.nan
    x = {"ocean": ocean, "month": month, "year": np.broadcast_to(np.arange(T) // 46, (F, T)).copy(), "h": np.where(live, h, np.nan), "chl_normal": normal,
         "bbp_normal": normal, "sat_chl": y, "sat_bbp": y}
    near = np.where(live, near, np.nan)
    path = {0: near} | {k: np.where(live, np.roll(np.nan_to_num(near, nan=np.inf), 46 * k, axis=1), np.nan) for k in (3, 5)}
    path["rings"] = [B.ring_of(np.roll(np.nan_to_num(near, nan=np.inf), lag, axis=1)) for lag in range(B.LAGS)]
    hot = {0: x["h"]} | {k: np.where(live, np.roll(h, 46 * k, axis=1), np.nan) for k in (3, 5)}
    return {"chl20": np.where(live, y, np.nan)}, x, path, hot, live


def test_floats_return_the_known_effects(drifters, monkeypatch):
    monkeypatch.setattr(water, "MOVES", (3, 5))
    z, x, near, hot, live = drifters
    e = water.effects(z, x, near, hot, "chl20", live, n_boot=200)
    assert e["floats"] == 90 and e["beta"][0] == pytest.approx(-0.15, abs=0.015) and np.abs(e["heat_moved"]).max() < 0.03
    assert np.allclose(e["theta"][0][:, 0], 0.3, atol=0.08) and np.allclose(e["theta"][0][:, 1], 0.15, atol=0.08) and np.abs(e["theta"][0][:, 4:]).max() < 0.1
    S = np.outer([1.0, 3.0, 5.0], np.ones(9)) * 10
    r = water.numbers(e, 400.0, S, 1e4)
    assert r["share"]["estimate"] == pytest.approx(0.45 * 90 / (0.15 * 400), rel=0.2) and r["readable"] and r["loss"]["estimate"] > 0


def test_moved_is_not_gone(drifters):
    """A storm carries 0.3, then 0.15 of what is below up to the surface; a heatwave takes 0.15 from the surface and gives nothing to the layer below."""
    z, x, near, hot, live = drifters
    rng, y = np.random.default_rng(5), z["chl20"]
    noise = {k: rng.normal(0, 0.05, y.shape) for k in depths.LAYERS}
    lifted = sum(up * (near["rings"][lag] >= 0) for lag, up in ((0, 0.3), (1, 0.15)))
    parts = {k: np.where(np.isfinite(y), v, np.nan) for k, v in noise.items()}
    parts["0-20"], parts["100-150"] = y + noise["0-20"], parts["100-150"] - lifted
    e = {k: water.effects(parts, x, near, hot, k, live, n_boot=60, moves=(3,), state=depths.LAYERS) for k in depths.LAYERS}
    column = depths.together(list(e.values()))
    whole = water.effects(parts | {"column": sum(parts.values())}, x, near, hot, "column", live, n_boot=60, moves=(3,), state=depths.LAYERS)
    for k in ("beta", "theta", "heat_moved", "theta_moved"):
        assert np.allclose(column[k], whole[k], atol=1e-6)                                                      # the layers are the column, draw by draw
    assert np.allclose(e["0-20"]["theta"][0][:, 0], 0.3, atol=0.08) and np.allclose(e["100-150"]["theta"][0][:, 0], -0.3, atol=0.04)
    below = depths.found_below({"beta": np.array([-0.3, -0.2, -0.4])}, {"beta": np.array([0.1, 0.1, 0.1])})
    assert below["estimate"] == pytest.approx(1 / 3) and 0.25 <= below["lo"] < below["hi"] <= 0.5
    assert np.abs(column["theta"][0][:, :2]).max() < 0.1 and column["beta"][0] == pytest.approx(-0.15, abs=0.02) and abs(e["100-150"]["beta"][0]) < 0.01


def test_what_goes_with_the_lid(drifters):
    """Part of both effects runs through the lid: 0.8 x (-0.1 in a heatwave, +0.2 and +0.1 after a storm) beside -0.15, +0.3 and +0.15 of their own."""
    z, x, near, hot, live = drifters
    rng, y = np.random.default_rng(4), z["chl20"]
    closed = -0.1 * np.nan_to_num(x["h"]) + rng.normal(0, 0.15, y.shape) + rng.normal(0, 1.0, (y.shape[0], 1))
    for up, ring in ((0.2, near["rings"][0]), (0.1, near["rings"][1])):
        closed = closed + up * (ring >= 0)
    lines = {"chl20": y + 0.8 * closed, "step": closed, "mld": rng.normal(0, 0.1, y.shape)}
    alone, beside = (water.effects(lines, x, near, hot, "chl20", live, n_boot=100, more=more, moves=()) for more in ((), lid.TERMS))
    got = lid.goes_with(alone, beside, np.outer([1.0, 3.0, 5.0], np.ones(9)))
    assert alone["values"] == beside["values"] and alone["passages"] == beside["passages"]
    for k, all_of_it in (("beta", -0.23), ("cyclone", 0.69 / 9)):
        assert got[k]["readable"] and got[k]["alone"]["estimate"] == pytest.approx(all_of_it, rel=0.15) and got[k]["part"]["estimate"] == pytest.approx(0.08 / 0.23, abs=0.1)
        assert got[k]["part"]["lo"] < got[k]["part"]["estimate"] < got[k]["part"]["hi"]
