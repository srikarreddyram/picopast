"""Places that cyclones bring back (rules: docs/accuracy_preregistration.md, Part U). Made-up storms over places whose answer is known."""

import numpy as np
import pandas as pd
import pytest

from picopast import habitat_compare as C
from picopast import rescued as S


def storms(tied: bool, seed: int = 4) -> pd.DataFrame:
    """60 storms of 15 years, each over 8 of 30 squares in a row; storms differ in strength, places too if ``tied``."""
    rng = np.random.default_rng(seed)
    place_effect, rows = rng.normal(0, 1, 30) * tied, []
    for i in range(60):
        a = rng.integers(0, 23)
        for j, q in enumerate(range(a, a + 8)):
            rows.append({"sid": f"s{i}", "place": q, "year": i % 15, "order": j, "x": place_effect[q] + rng.normal(0, 0.5), "sea": 0})
        for r in rows[-8:]:
            r["x"] += 0.7 * (i % 3 - 1)
    return pd.DataFrame(rows)


def test_a_tie_to_the_place_is_found():
    r = S.same_place(storms(True), 30, 15, 300)
    assert r["estimate"] > 0.35 and r["lo"] > 0 and r["p"] < 0.02 and r["estimate"] > r["could_see"]


def test_strong_and_weak_storms_alone_make_no_tie():
    p = [S.same_place(storms(False, s), 30, 15, 200)["p"] for s in range(12)]
    assert sum(x < 0.05 for x in p) <= 2


def test_pairs_are_taken_from_different_years_only():
    x, place, year = np.array([1.0, 2, 3]), np.zeros(3, int), np.array([0, 0, 1])
    got = S.likeness(x, place, year, 1, 2, np.ones((1, 2)))[0]
    assert got == pytest.approx(((1 * 3 + 2 * 3) / 2) / (14 / 3))
    twice = S.likeness(x, place, year, 1, 2, np.array([[2.0, 0]]))[0]
    assert np.isnan(twice)                                              # one year drawn twice makes no pair with itself


def test_water_that_would_have_recovered_anyway_is_no_rescue():
    rng = np.random.default_rng(1)
    T, M = 400, 200
    state = np.zeros((T, M))
    for t in range(1, T):
        state[t] = np.where(state[t - 1] == 1, rng.random(M) > 0.2, rng.random(M) < 0.2)
    kind, far, area = np.zeros((T, M), int), np.ones((T, M), bool), np.ones(M)
    rows = pd.DataFrame({"sid": "a", "pre": rng.integers(0, T - 3, 4000), "cell": rng.integers(0, M, 4000)})
    rows["post1"] = rows["pre"] + 2
    should = S.expected(state, kind, far, area)
    assert abs(S.added(rows, state, kind, should)["x"].mean()) < 0.03
    r = rows.drop_duplicates("cell")
    state[r["post1"], r["cell"]] = 1
    assert S.added(r, state, kind, should)["x"].mean() == pytest.approx(0.5, abs=0.05)


def test_refuges_against_other_water_within_each_sea():
    g = pd.DataFrame({"cell": [0, 1, 2, 3, 4], "at": 0, "x": [0.1, 0.3, 0.5, 0.9, 9.0]})
    s, w = S.by_group(g, np.array([0, 1, 0, 1, -1]), np.ones(5), np.array([0]), np.array([0, 0, 1, 1, 1]), 1)
    assert C.summary(np.repeat(S.R.E.between(s, w, np.ones((1, 1)), 1, 0), 200))["estimate"] == pytest.approx(0.3)


def test_three_kinds_of_water():
    k = S.kinds_of_water(np.array([2, 0, 1, -1]), np.array([0.5, 0.4, 0.1, 0.9]), np.zeros(4), np.zeros(4), np.zeros(4), np.ones(4))
    assert [k[n]["squares"] for n in ("refuge", "often reached", "seldom reached")] == [1, 1, 1]


def test_a_comparison_may_be_held_within_any_kind_of_crossing():
    g = pd.DataFrame({"cell": [0, 1, 0, 1], "at": 0, "x": [0.0, 0.2, 1.0, 1.2]})
    s, w = S.by_group(g, np.array([0, 1]), np.ones(2), np.array([0]), np.zeros(2, int), 1, np.array([0, 0, 3, 3]))
    assert s.shape == (1, 2, 4) and S.R.E.between(s, w, np.ones((1, 1)), 1, 0)[0] == pytest.approx(0.2)


def test_water_without_a_kind_has_nothing_to_be_compared_with():
    state, kind = np.ones((6, 2)), np.array([[0, -1]] * 6)
    should = S.expected(state, kind, np.ones((6, 2), bool), np.ones(2))
    rows = pd.DataFrame({"sid": "a", "pre": [0, 0], "post1": [2, 2], "cell": [0, 1]})
    assert S.added(rows, state, kind, should)["cell"].tolist() == [0]
