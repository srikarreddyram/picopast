"""The fresh lid of the Bay (rules: docs/accuracy_preregistration.md, Part O). A made-up sea with a known answer."""

import numpy as np
import pytest

from picopast import event_size as E
from picopast import fresh_lid as F
from picopast import habitat_compare as C


def test_thirds_are_made_inside_each_season_and_only_in_the_given_cells():
    season = np.repeat(np.arange(4), 3)
    x = np.random.default_rng(0).normal(size=(12, 40)) + 5 * season[:, None]
    cells = np.arange(40) < 30
    g, cuts = F.thirds_by_season(x, season, cells)
    assert (g[:, 30:] == -1).all() and len(cuts) == 4
    for s in range(4):
        assert [int((g[season == s] == i).sum()) for i in range(3)] == [30, 30, 30]


@pytest.mark.parametrize("spare", [0.0, 0.15])
def test_a_planted_shelter_is_found_and_poor_fresh_water_is_not_taken_for_one(spare):
    rng = np.random.default_rng(5)
    T, N, Y = 240, 90, 12
    season, year = np.arange(T) % 4, np.arange(T) * Y // T
    third = np.tile(np.arange(N) % 3, (T, 1))
    hot = rng.random((T, N)) < 0.2 + 0.1 * third                                # salty water has more heatwaves
    A = -0.2 * hot + spare * hot * (third == 0) - 0.1 * (third == 0) + rng.normal(0, 0.3, (T, N))
    s, w = E.heat_sums(A, 2 * third + hot, np.ones((T, N), bool), np.ones(N), year, np.tile(season[:, None], (1, N)), Y, 4, 6)
    W = C.year_weights(Y, 400)
    r = C.summary(F.fresh_minus_salty(s, w, W))
    assert r["estimate"] == pytest.approx(spare, abs=0.03)
    assert (r["lo"] > 0) == (spare > 0)
    assert [k[0] for k in F.steps(s, w, W)] == pytest.approx([-0.2 + spare, -0.2, -0.2], abs=0.03)
