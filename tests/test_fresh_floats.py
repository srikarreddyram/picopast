"""Floats and the fresh lid of the Bay (rules: docs/accuracy_preregistration.md, Part P). Made-up floats with a known answer."""

import numpy as np
import pandas as pd
import pytest

from picopast import fresh_floats as P


@pytest.fixture(scope="module")
def sea():
    rng = np.random.default_rng(6)
    n = 3000
    wmo = rng.integers(0, 20, n)
    q = pd.DataFrame({"wmo": wmo.astype(str), "month": rng.integers(1, 13, n), "year": 2012 + rng.integers(0, 14, n), "third": np.clip(wmo % 3 + rng.integers(-1, 2, n), 0, 2),
                      "heat": (rng.random(n) < 0.25).astype(float), "sat_chl_usual": rng.normal(-0.8, 0.1, n)})
    level = rng.normal(0, 0.2, 20)[wmo] + 0.1 * np.cos(q["month"]) + q["sat_chl_usual"] + 0.15 * (q["third"] == 0)
    return q, level + rng.normal(0, 0.1, n)


@pytest.mark.parametrize("planted", [(-0.2, -0.2, -0.2), (0.0, -0.1, -0.2)])
def test_the_step_of_each_third_is_found(sea, planted):
    q, level = sea
    y = level + np.array(planted)[q["third"]] * q["heat"]
    got = P.steps(q, y, 200)
    np.testing.assert_allclose(got[0], planted, atol=0.03)
    assert np.isfinite(got).all()


def test_the_wider_interval_is_the_one_that_is_read():
    d = np.concatenate([[0.1], np.linspace(0.05, 0.15, 500)])
    assert P.quoted(d, [-0.2, 0.2, -0.1, 0.1])["lo"] < 0
    assert P.quoted(d, [-0.001, 0.001])["lo"] > 0


def test_the_reading_follows_the_rule():
    up, down, open_ = ({"lo": a, "hi": b} for a, b in ((0.1, 0.2), (-0.2, -0.1), (-0.1, 0.1)))
    assert P.reading(up, open_, open_) == "the floats see the shelter"
    assert P.reading(open_, down, down) == "the satellite hides a loss"
    assert P.reading(open_, down, open_) == P.reading(open_, open_, open_) == "the floats cannot tell"
    assert P.reading(up, down, down) == "both"
