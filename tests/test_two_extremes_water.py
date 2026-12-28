"""The float part of the paper on made-up floats with known effects, and the pieces that read a profile."""

import numpy as np
import pandas as pd
import pytest

from picopast import floats
from picopast.two_extremes import balance as B
from picopast.two_extremes import stage, water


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


def test_a_float_is_a_line_through_the_periods():
    d = pd.DataFrame({"wmo": "1", "time": pd.to_datetime(["2012-01-02", "2012-01-05", "2012-01-20", "2012-06-01"]), "lat": [10.0, 10.2, 12.1, 15.0],
                      "lon": [359.8, 0.2, 2.0, 3.0], "chl20": [0.1, 0.1, 0.4, 0.2], "chl200": np.nan, "bbp20": 1e-3, "bbp200": 1e-3})
    z = water.paths(d)
    first = stage.period_of(["2012-01-02"])[0]
    assert z["chl20"][0, first] == pytest.approx(-1.0) and z["lat"][0, first] == pytest.approx(10.1) and np.isnan(z["chl20"][0, first + 1])
    assert z["lat"][0, first + 1] == pytest.approx(11.1) and z["lon"][0, first] % 360 == pytest.approx(0.0, abs=1e-6)       # across Greenwich
    assert np.isnan(z["lat"][0, first + 4])                                                                             # too long a hole
    assert water.cell_of([-39.9, 39.9, 41.0], [0.1, 359.9, 10.0]).tolist() == [0, 319 * 1440 + 1439, -1]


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
