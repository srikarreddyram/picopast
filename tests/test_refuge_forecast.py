"""Refuges and the forecast (rules: docs/accuracy_preregistration.md, Part V), on made-up seas."""

import numpy as np
import pytest

from picopast import habitat_forecast as F
from picopast import refuge_forecast as V


def test_a_map_is_made_from_the_years_it_is_given_and_filled_with_its_sea():
    s, w = np.zeros((3, 2, 3, 4)), np.zeros((3, 2, 3, 4))
    w[:, :, :2] = 1
    s[0, 1, 0], s[1, 1, 0], s[2, 1, 0] = -0.1, -0.3, -0.9                 # place 0: loses 0.1, 0.3 and 0.9; place 1 nothing; place 2 was never seen
    years = np.array([2012, 2013, 2014])
    got = V.loss_without(s, w, years, np.array([2012, 2013]), np.zeros(3, int))
    assert got == pytest.approx([-0.2, 0.0, -0.1])


def rows(tied: bool, seed: int = 0):
    """Four years; the first input is noise, the second the share of heatwave days. In half of the places heatwaves take the good water."""
    rng = np.random.default_rng(seed)
    loss, parts = np.where(np.arange(20) % 2, -0.6, 0.0), {}
    for y in range(4):
        n = 6000
        cell, hot = rng.integers(0, 20, n), rng.random(n).astype(np.float32)
        p = 0.8 + (loss[cell] * hot if tied else 0)
        parts[y] = {"X": np.column_stack([rng.random(n), hot]).astype(np.float32), "y": (rng.random(n) < p).astype(np.float32), "cell": cell}
    return parts, loss


def gain(tied: bool) -> tuple[float, list]:
    parts, loss = rows(tied)
    asked = []

    def maps(out):
        asked.append(tuple(sorted(out)))
        return loss

    plain, mapped = V.fold(parts, 2, maps, np.arange(20), 1, rows=9000, jobs=2)
    y = parts[2]["y"]
    return 1 - ((mapped - y) ** 2).mean() / ((plain - y) ** 2).mean(), asked


def test_a_map_that_matters_helps_and_never_saw_the_held_out_year():
    g, asked = gain(True)
    assert g > 0.05 and all(2 in a for a in asked) and {(0, 2), (1, 2), (2, 3), (2,)} == set(asked)


def test_a_map_that_does_not_matter_does_not_help():
    assert gain(False)[0] < 0.01


def test_refuges_are_compared_within_each_sea():
    right, sea, group = np.array([1, 0, 1, 1, 1.0]), np.array([0, 0, 1, 1, 1]), np.array([0, 1, 0, 1, -1])
    s, w = V.in_sea(right, sea, group, np.zeros(5, int), 1)
    assert V.refuges_minus_others(s, w, np.ones((1, 1)))[0] == pytest.approx(0.5)


def test_skill_and_rule_of_thumb():
    y, t = np.array([1.0, 0.0]), np.zeros(2, int)
    a, b = F.period_scores(np.array([0.9, 0.1]), y, t, 0, 1), F.period_scores(np.array([0.8, 0.2]), y, t, 0, 1)
    assert V.skill(a, b, np.ones((1, 1)))[0] == pytest.approx(1 - 0.01 / 0.04)
    assert V.rule_of_thumb(np.array([0.1, 0.9]), np.array([-0.2, -0.2])).tolist() == pytest.approx([0.0, 0.7])
