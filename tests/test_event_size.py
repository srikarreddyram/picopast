"""Does the size of the event matter? (rules: docs/accuracy_preregistration.md, Part N). Made-up events with a known answer."""

import numpy as np
import pandas as pd
import pytest

from picopast import event_size as E
from picopast import habitat_compare as C


def test_age_counts_from_the_first_day_and_starts_again():
    hot = np.array([[1, 1, 0, 1, 1, 1], [0, 0, 0, 0, 1, 0]]).T
    np.testing.assert_array_equal(E.running_days(hot).T, [[1, 2, 0, 1, 2, 3], [0, 0, 0, 0, 1, 0]])


def test_strength_is_one_at_the_90th_percentile():
    ssta, high = np.array([[1.0, 2.0], [1.0, 4.0]]), np.array([[1.0, 1.0], [1.0, 1.0]])
    np.testing.assert_allclose(E.strength_of(ssta, ssta - high), [1.0, 3.0])


def test_thirds_are_equal_and_leave_out_water_without_a_heatwave():
    x = np.arange(12.0).reshape(3, 4)
    hot = x >= 3
    g, _ = E.thirds(x, hot)
    assert (g[~hot] == -1).all()
    assert [int((g == i).sum()) for i in range(3)] == [3, 3, 3]
    assert g[2, 3] == 2 and g[0, 3] == 0


@pytest.mark.parametrize("effect", [0.0, -0.2])
def test_a_planted_link_is_found_and_the_season_is_not_taken_for_one(effect):
    rng = np.random.default_rng(1)
    T, N, years = 300, 80, 10
    year, stratum = np.arange(T) % years, np.broadcast_to((np.arange(T) % 8)[:, None], (T, N))
    # strong events are more common in some strata, and those strata are poorer anyway
    strong = rng.random((T, N)) < 0.2 + 0.08 * stratum
    group = np.where(strong, 2, 0)
    A = -0.1 * stratum + effect * strong + rng.normal(0, 0.3, (T, N))
    s, w = E.heat_sums(A, group, np.ones((T, N), bool), np.ones(N), year, stratum, years)
    r = C.summary(E.between(s, w, C.year_weights(years, 400), 2, 0))
    assert r["estimate"] == pytest.approx(effect, abs=0.015)
    assert (r["hi"] < 0) == (effect < 0)


def test_storm_measures_use_only_the_usable_discs():
    pts = pd.DataFrame({"wind": [50, 120, 60], "speed_kmh": [10, 90, 20], "ssha_cm": [1, 9, 3]})
    out = E.per_storm(pts, np.array([0, 0, 0]), np.array([True, False, True]), 2)
    assert out["wind"][0] == 60 and out["speed_kmh"][0] == 15 and out["ssha_cm"][0] == 2
    assert np.isnan(out["wind"][1])


def test_break_even_turns_the_interval_round():
    r = E.break_even({"estimate": 0.2, "lo": 0.1, "hi": 0.5})
    assert (r["estimate"], r["lo"], r["hi"]) == (5.0, 2.0, 10.0)


def test_poor_years_do_not_pass_for_strong_heatwaves():
    rng = np.random.default_rng(2)
    T, N, years = 300, 80, 10
    year = np.arange(T) * years // T
    strong = rng.random((T, N)) < 0.1 + 0.08 * year[:, None]                      # strong ones are common in late years,
    A = -0.05 * year[:, None] + rng.normal(0, 0.3, (T, N))                        # which are poorer for another reason
    s, w = E.heat_sums(A, np.where(strong, 2, 0), np.ones((T, N), bool), np.ones(N), year, np.zeros((T, N), int), years)
    W = C.year_weights(years, 200)
    assert E.between(s, w, W, 2, 0)[0] < -0.05
    assert E.same_year(s, w, W, 2, 0)[0] == pytest.approx(0, abs=0.015)


def test_moving_by_years_keeps_the_heatwaves_whole():
    g = np.arange(138).reshape(138, 1)
    np.testing.assert_array_equal(np.sort(E.moved(g, 1), axis=0), g)
    assert E.moved(g, 1)[46, 0] == 0
