"""Refuges (rules: docs/accuracy_preregistration.md, Part T). A made-up sea in which it is known which places keep their good water."""

import numpy as np
import pytest

from picopast import refuges as R


def test_places_are_squares_of_one_degree():
    place, corner = R.places(np.array([5.1, 5.9, 6.1]), np.array([80.1, 80.9, 80.5]))
    assert place.tolist() == [0, 0, 1] and corner.tolist() == [[5, 80], [6, 80]]


def test_thirds_are_made_in_each_sea():
    x, sea = np.array([1, 2, 3, 30, 20, 10, 99.0]), np.array([0, 0, 0, 1, 1, 1, 1])
    assert R.thirds(x, np.array([1, 1, 1, 1, 1, 1, 0], bool), sea).tolist() == [0, 1, 2, 2, 1, 0, -1]


def sea(lasting: bool, seed: int = 3):
    """60 places of 6 cells. A third of the places lose nothing in heatwaves; if not ``lasting``, other ones in every year."""
    rng = np.random.default_rng(seed)
    Y, per, B, m = 12, 46, 60, 6
    T, N = Y * per, B * m
    year, place = np.repeat(np.arange(Y), per), np.repeat(np.arange(B), m)
    hot = rng.random((T // 4, N)).repeat(4, axis=0) < 0.3
    safe = np.zeros((Y, B), bool)
    for y in range(Y):
        safe[y, np.arange(0, B, 3) if lasting else rng.choice(B, B // 3, replace=False)] = True
    p = 0.7 - 0.4 * hot * ~safe[year][:, place]
    state = (rng.random((T, N)) < p).astype(float)
    k = {"free": np.ones((T, N), bool), "area": np.ones(N), "year": year, "years": 2012 + np.arange(Y), "n_years": Y, "season": np.arange(T) % per * 4 // per,
         "place": place, "n_places": B, "place_sea": (np.arange(B) >= 30).astype(int)}
    return R.scored({"A": state - 0.6, "I": state}, hot, ~hot, k, np.arange(Y) < 6, np.arange(Y) >= 6, 200, range(1, 6))


def test_lasting_refuges_are_found():
    r = sea(True)
    assert np.flatnonzero(np.array(r["map"]["third"]) == 2).tolist() == list(range(0, 60, 3))
    assert r["tests"]["T2"]["estimate"] == pytest.approx(0.4, abs=0.05) and all(r["tests"][n]["lo"] > 0 for n in R.NAMES)
    assert r["refuges"]["estimate"] == pytest.approx(0, abs=0.04) and r["others"]["estimate"] == pytest.approx(-0.4, abs=0.04)


def test_places_that_were_only_lucky_are_not_refuges():
    r = sea(False)
    assert abs(r["tests"]["T2"]["estimate"]) < 0.07 and r["tests"]["T2"]["lo"] < 0 < r["tests"]["T2"]["hi"]


def test_the_test_years_do_not_enter_the_map():
    years = np.arange(2012, 2027)
    W = R.half_weights(years, years <= 2019, 50, 1)
    assert (W[:, years > 2019] == 0).all() and (W.sum(axis=1) == 8).all()


def test_a_comparison_within_years_does_not_see_a_step_between_years():
    s, w = np.zeros((2, 2, 1, 4)), np.zeros((2, 2, 1, 4))
    w[0, 0], w[1, 1], w[0, 1], w[1, 0] = 9, 9, 1, 1                      # heatwaves mostly in the second year, which is lower anyway by 1
    s[1] = -w[1]
    W = np.ones((1, 2))
    assert R.of_places(*R.change(s, w, W))[0, 0] == pytest.approx(-0.8) and R.of_places(*R.change_within_years(s, w, W))[0, 0] == pytest.approx(0)


def test_distance_to_land():
    lat, lon = np.arange(0, 11.0), np.arange(70, 81.0)
    ocean = np.ones((11, 11), bool)
    ocean[:, 0] = False
    assert R.km_to_land(np.array([0.0]), np.array([73.0]), {"lat": lat, "lon": lon, "is_ocean": ocean})[0] == pytest.approx(333.6, abs=0.5)
