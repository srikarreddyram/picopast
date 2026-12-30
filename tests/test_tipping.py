"""Tipped over or held down? (rules: docs/accuracy_preregistration.md, Part S). A made-up sea whose two rates are known."""

import numpy as np
import pandas as pd
import pytest

from picopast import habitat_compare as C
from picopast import tipping as T


def test_a_change_needs_both_looks():
    before, after = np.array([1, 1, 0, 0, np.nan, 1.0]), np.array([0, 1, 1, 0, 1, np.nan])
    t = T.turns(before, after)
    np.testing.assert_array_equal(t[T.LOSE], [1, 0, np.nan, np.nan, np.nan, np.nan])
    np.testing.assert_array_equal(t[T.GAIN], [np.nan, np.nan, 1, 0, np.nan, np.nan])


@pytest.fixture(scope="module")
def sea():
    """Heatwaves only hold poor water down (0.3 -> 0.1); storms only rescue it (to 0.8). Water turns poor at 0.3 always."""
    rng = np.random.default_rng(7)
    P, N, Y = 460, 300, 10
    hot = np.repeat(rng.random((P // 5, N)) < 0.25, 5, axis=0)
    state, rows = np.zeros((P, N)), []
    hit = np.zeros((P, N), bool)
    for t in range(5, P - 3, 23):
        c = rng.choice(N, 80, replace=False)
        hit[t, c] = True
        rows += [{"pre": t - 1, "post1": t + 1, "cell": int(i)} for i in c]
    for t in range(1, P):
        u, s = rng.random(N), state[t - 1]
        gain = np.where(hot[t], 0.1, 0.3)
        state[t] = np.where(s == 1, u > 0.3, u < gain)
        state[t] = np.where(hit[t] & (s == 0), rng.random(N) < 0.8, state[t])
    seen = np.where(rng.random((P, N)) < 0.3, np.nan, state)
    far = ~(hit | np.roll(hit, -1, axis=0) | np.roll(hit, 1, axis=0))
    free = far & np.roll(far, 1, axis=0)
    k = {"I": seen, "free": free, "area": np.ones(N), "year": np.arange(P) * Y // P, "n_years": Y, "stratum": np.zeros((P, N), int)}
    return k, hot, pd.DataFrame(rows), far, C.year_weights(Y, 200)


def test_heatwaves_that_only_hold_down_are_told_from_ones_that_tip_over(sea):
    k, hot, _, _, W = sea
    r = T.in_heatwaves(k, hot, ~hot, W)
    lose, gain = (T.words(r[w]) for w in (T.LOSE, T.GAIN))
    assert lose["event"]["estimate"] == pytest.approx(0.3, abs=0.02) and abs(lose["difference"]["estimate"]) < 0.02
    assert gain["event"]["estimate"] == pytest.approx(0.1, abs=0.02) and gain["without"]["estimate"] == pytest.approx(0.3, abs=0.02)
    assert gain["difference"]["hi"] < 0


def test_a_storm_that_rescues_is_seen(sea):
    k, _, rows, far, W = sea
    r = T.words(T.after_storms(k, rows, far, W)[T.GAIN])
    assert r["difference"]["lo"] > 0.1 and r["cell_periods"] > 200


def test_the_long_run_share_is_where_the_two_cancel():
    x = 0.5
    for _ in range(200):
        x += (1 - x) * 0.2 - x * 0.3
    assert T.long_run(0.3, 0.2) == pytest.approx(x)


def test_how_often_water_is_normally_hospitable():
    assert T.usual_class(np.array([0.0, 0.3, 0.5, 0.66, 0.7, 1.0, np.nan])).tolist() == [0, 0, 1, 1, 2, 2, -1]


def test_storms_laid_over_wrong_years_do_nothing(sea):
    k, _, rows, far, W = sea
    r = T.wrong_years(k, rows, far, W, range(1, 6))
    assert abs(np.mean(r[T.GAIN])) < 0.03 and abs(np.mean(r[T.LOSE])) < 0.03


def test_holding_a_comparison_within_years_keeps_a_true_effect(sea):
    k, hot, _, _, W = sea
    r = T.words(T.in_heatwaves(T.within_years(k), hot, ~hot, W)[T.GAIN])
    assert r["difference"]["estimate"] == pytest.approx(-0.2, abs=0.03)


def test_begun_and_going_on_share_the_heatwave_water(sea):
    k, hot, _, _, W = sea
    whole, parts = T.in_heatwaves(k, hot, ~hot, W), T.by_onset(k, hot, ~hot, W)
    assert sum(p[T.GAIN][2] for p in parts.values()) == whole[T.GAIN][2]


def test_water_whose_usual_share_is_not_known_is_left_out(sea):
    """The slip that the second program found on 30 December 2026: such water was counted as seldom good."""
    k, _, rows, far, W = sea
    known = np.ones(k["I"].shape, bool)
    known[:, :150] = False
    some, all_ = (T.after_storms(q, rows, far, W)[T.GAIN][2] for q in ({**k, "known": known}, k))
    right = rows[rows["cell"] >= 150]
    assert some == T.after_storms(k, right, far, W)[T.GAIN][2] < all_
