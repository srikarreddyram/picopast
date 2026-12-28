"""The paper's two regressions on made-up seas with a known loss, a known lift and a drift that must not matter."""

import numpy as np
import pandas as pd
import pytest

from picopast.two_extremes import balance as B
from picopast.two_extremes import passages, world

BETA = -0.08
LIFT = np.array([[0.10, 0.12, 0.08, 0.05, 0.03, 0.02, 0.01, 0.0, 0.0], [0.05, 0.06, 0.04, 0.02, 0.01, 0.0, 0.0, 0.0, 0.0], [0.02] * 3 + [0.0] * 6])


@pytest.fixture(scope="module")
def sea():
    """900 cells, 12 years: heatwaves in patches, about 9 storms a year, noise that lasts, and a shared weekly mean with a strong drift."""
    rng = np.random.default_rng(3)
    T, side = 46 * 12, 30
    n = side * side
    x, y = np.meshgrid(np.arange(side), np.arange(side))
    x, y = 25.0 * x.ravel(), 25.0 * y.ravel()
    h = np.zeros((T, n), np.float32)
    for _ in range(260):
        t, cx, cy, r, long = rng.integers(0, T), rng.uniform(0, 750), rng.uniform(0, 750), rng.uniform(100, 300), rng.integers(1, 9)
        h[t:t + long, np.hypot(x - cx, y - cy) < r] = rng.uniform(0.5, 1.0)
    near = np.full((T, n), np.inf, np.float32)
    for _ in range(110):
        t, c, slope = rng.integers(3, T - 1), rng.uniform(-300, 900), rng.uniform(-0.8, 0.8)
        near[t] = np.minimum(near[t], np.abs(y - c - slope * x) / np.hypot(1, slope))
    near[near > B.FAR_KM] = np.inf
    noise = np.zeros((T, n), np.float32)
    for t in range(1, T):
        noise[t] = 0.6 * noise[t - 1] + rng.normal(0, 0.05, n)
    ring = B.ring_of(near)
    a = BETA * h + noise
    for t in range(T):
        for lag in range(min(B.LAGS, T - t)):
            hit = ring[t] >= 0
            a[t + lag, hit] += LIFT[ring[t, hit], lag]
    week = rng.normal(0, 0.2, T) + np.linspace(0, 1.0, T)
    a = (a + week[:, None]).astype(np.float32)
    a[rng.random(a.shape) < 0.3] = np.nan
    return {"a": a, "h": h, "near": near, "ring": ring, "w": np.full(n, 625.0), "block": np.arange(T) // 46, "days": np.full(T, 8.0), "week": week}


def test_the_heatwave_step_is_found_in_spite_of_drift_and_storms(sea):
    A, b = B.heat_sums(sea["a"], sea["h"], sea["ring"], sea["w"], sea["block"])
    d = B.solve(A, b, B.weights(12, 400))
    s = B.summary(d[:, 0])
    assert abs(s["estimate"] - BETA) < 0.006 and s["lo"] < BETA < s["hi"] and s["hi"] < 0
    assert np.abs(d[0, 1:].reshape(B.LAGS, 3).T - LIFT).max() < 0.02                    # the storm terms are the lifts themselves


def test_what_a_heatwave_leaves_behind_is_found_when_it_is_there(sea):
    """The same sea with half of the step carried on for two periods after the heatwave."""
    a = sea["a"].copy()
    for lag in (1, 2):
        a[lag:] += 0.5 * BETA * sea["h"][:-lag]
    A, b = B.heat_sums(a, sea["h"], sea["ring"], sea["w"], sea["block"], after=5)
    got = B.solve(A, b, np.ones((1, 12)))[0, :5]
    assert np.abs(got - BETA * np.array([1, 0.5, 0.5, 0, 0])).max() < 0.012


def test_the_lift_is_found_for_every_ring_and_lag(sea):
    got = np.array([B.solve(z["A"], z["b"], np.ones((1, 12)))[0, :3] for z in
                    (B.lift_sums(sea["a"], sea["h"], sea["near"], sea["w"], sea["block"], lag) for lag in (0, 1, 3, 8))]).T
    assert np.abs(got - LIFT[:, [0, 1, 3, 8]]).max() < 0.02


def test_the_balance_returns_the_known_share(sea):
    W = B.weights(12, 400)
    A, b = B.heat_sums(sea["a"], sea["h"], sea["ring"], sea["w"], sea["block"])
    beta = B.solve(A, b, W)[:, 0]
    th = []
    for lag in range(B.LAGS):
        z = B.lift_sums(sea["a"], sea["h"], sea["near"], sea["w"], sea["block"], lag)
        assert (z["used"] <= z["seen"] + 1e-6).all() and z["used"].sum() > 0
        th.append(B.solve(z["A"], z["b"], W)[:, :3])
    H, S = B.exposure(sea["h"], sea["ring"], sea["w"], sea["days"], sea["block"])
    r = B.balance(beta, np.stack(th, axis=2), H, S, W, 12.0, sea["w"].sum())
    truth = (LIFT * S.sum(axis=0)).sum() / (-BETA * H.sum())
    assert r["readable"] and r["share"]["lo"] < truth < r["share"]["hi"] and abs(r["share"]["estimate"] / truth - 1) < 0.15
    assert r["reach"]["heatwave"]["estimate"] == pytest.approx((sea["h"].mean() * 8 * 46 / 365.25), rel=1e-6)


def test_storms_and_heatwaves_of_the_wrong_year_do_nothing(sea):
    """Moved by five years, with the real storms kept out, the lift is 0; so is the step of moved heatwaves."""
    far = B.running(sea["near"] < B.FAR_KM)
    z = B.lift_sums(sea["a"], sea["h"], np.roll(sea["near"], 46 * 5, axis=0), sea["w"], sea["block"], 1, barred=far)
    s = [B.summary(d) for d in B.solve(z["A"], z["b"], B.weights(12, 400))[:, :3].T]
    assert max(abs(x["estimate"]) for x in s) < 0.02
    A, b = B.heat_sums(sea["a"], np.roll(sea["h"], 46 * 5, axis=0), sea["ring"], sea["w"], sea["block"])
    assert abs(B.solve(A, b, np.ones((1, 12)))[0, 0]) < 0.015


def test_the_sums_agree_with_a_plain_regression_with_one_term_per_period(sea):
    """The same estimate from an ordinary least-squares fit that carries every period mean as a term of its own."""
    first = 46
    a, h, ring = sea["a"][:first], sea["h"][:first], sea["ring"][:first]
    A, b = B.heat_sums(a, h, ring, sea["w"], np.zeros(first, int), lags=2)
    ours = B.solve(A, b, np.ones((1, 1)))[0]
    t, c = np.nonzero(np.isfinite(a))
    t, c = t[t >= 1], c[t >= 1]                                                                  # the storms before the first period are not known
    X = np.zeros((t.size, 1 + 6 + first))
    X[:, 0] = h[t, c]
    for lag in range(2):
        r = ring[t - lag, c]
        X[np.flatnonzero(r >= 0), 1 + 3 * lag + r[r >= 0]] = 1
    X[np.arange(t.size), 7 + t] = 1
    plain = np.linalg.lstsq(X, a[t, c].astype(float), rcond=None)[0]
    assert np.allclose(ours, plain[:7], atol=1e-5)


def test_the_state_before_is_the_mean_of_what_was_seen():
    a = np.array([[1.0], [np.nan], [3.0], [5.0]], np.float32)
    assert [float(B.before(a, t)[0]) for t in (2, 3)] == [1.0, 3.0] and np.isnan(B.before(np.full((3, 1), np.nan), 2)[0])


def test_every_place_has_the_right_ocean():
    places = {"North Indian": (15, 65), "Western Pacific": (20, 130), "Eastern Pacific": (15, 250), "North Atlantic": (25, 290),
              "South Indian": (-15, 70), "South Pacific": (-18, 175)}
    names = list(world.BASINS)
    for name, (lat, lon) in places.items():
        assert names[int(world.basin_of(np.array(lat), np.array(lon)))] == name
    assert names[int(world.basin_of(np.array(13.0), np.array(268.0)))] == "Eastern Pacific"            # off El Salvador
    assert names[int(world.basin_of(np.array(20.0), np.array(266.0)))] == "North Atlantic"             # Bay of Campeche
    assert int(world.basin_of(np.array(-20.0), np.array(330.0))) == -1                                 # no storms in the South Atlantic


def test_a_circle_on_the_grid_crosses_the_date_line_and_greenwich():
    for lon0 in (0.0, 180.0, 359.9):
        cell, d = world.around(20.0, lon0, 200.0)
        lon = world.LON[cell % world.LON.size]
        away = np.abs((lon - lon0 + 180) % 360 - 180)
        assert d.max() <= 200 and away.max() < 2.1 and (((lon - lon0 + 180) % 360 - 180) < 0).any() and (((lon - lon0 + 180) % 360 - 180) > 0).any()
        area = (111.195 * 0.25) ** 2 * np.cos(np.radians(20.0)) * cell.size
        assert area == pytest.approx(np.pi * 200**2, rel=0.03)


def test_a_passage_is_the_nearest_approach():
    lat, lon, hour = np.full(9, 15.0), np.arange(60.0, 69.0), np.arange(9) * 6.0
    c, d, h, w = passages.of_storm(lat, lon, np.arange(9) * 10.0 + 40, hour)
    here = np.flatnonzero(c == int((15.125 + 39.875) / 0.25) * world.LON.size + int((64.125 - 0.125) / 0.25))[0]
    assert h[here] == 24.0 and w[here] == 80.0 and d[here] == pytest.approx(world.EARTH_KM * np.radians(0.125) * np.sqrt(1 + np.cos(np.radians(15)) ** 2), rel=0.01)
    assert np.unique(c).size == c.size


def test_tracks_are_filled_between_fixes_but_not_across_gaps_or_after_the_tropical_stage():
    t = pd.DataFrame({"sid": "A", "name": "X", "time": pd.to_datetime(["2005-01-01 00:00", "2005-01-01 06:00", "2005-01-02 12:00", "2005-01-02 18:00"]),
                      "nature": ["TS", "TS", "TS", "ET"], "lat": [10.0, 11.0, 14.0, 15.0], "lon": [359.5, 0.5, 3.0, 4.0], "wind": [30.0, 60.0, 60.0, 50.0]})
    x = world.hourly(t)
    hours = ((x["time"] - x["time"].iloc[0]).dt.total_seconds() / 3600).tolist()
    assert hours == [0, 1, 2, 3, 4, 5, 6, 36]                                                    # the lone fix counts, the way to the last one does not
    assert x["wind"].iloc[3] == 45.0 and min(x["lon"].iloc[3], 360 - x["lon"].iloc[3]) < 1e-6
