"""The fresh Bay in 1997 to 2011 (rules: docs/accuracy_preregistration.md, Part Q)."""

import numpy as np
import pandas as pd

from picopast import fresh_early as Q


def test_usual_salinity_is_one_mean_per_place_and_season():
    starts = pd.to_datetime(["2012-01-01", "2013-01-01", "2012-04-01", "2012-07-03", "2012-10-01"])
    x = np.array([30.0, 34.0, 33.0, 31.0, np.nan])[:, None, None] * np.ones((5, 1, 2))
    x[4] = 32
    np.testing.assert_allclose(Q.usual_salinity(x, starts)[:, 0, 0], [32, 33, 31, 32])


def test_the_reading_needs_the_control_first():
    up, down, open_ = ({"difference": {"lo": a, "hi": b}} for a, b in ((0.1, 0.2), (-0.2, -0.1), (-0.1, 0.1)))
    assert [Q.reading(e, up) for e in (up, down, open_)] == ["holds", "contradicts", "cannot tell"]
    assert Q.reading(up, open_).startswith("no reading")
