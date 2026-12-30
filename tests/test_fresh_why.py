"""Lid or cool water below? (rules: docs/accuracy_preregistration.md, Part R). Made-up water columns with a known answer."""

import numpy as np

from picopast import fresh_why as R


def _column(fresh: float, warm: float = 0.0):
    p = np.arange(2.0, 121.0, 2.0)
    s = 34.5 - fresh * (p < 20)
    t = np.where(p < 50, 29.0 + warm * (p < 20), 29.0 - 0.1 * (p - 50))
    return p, t, s


def test_fresh_water_on_top_makes_layers_and_a_barrier():
    salty, fresh = R.layers(*_column(0)), R.layers(*_column(2))
    assert fresh["layering"] > salty["layering"] + 0.3
    assert fresh["barrier"] > 25 and abs(salty["barrier"]) < 10


def test_the_same_warmth_changes_strong_layers_less():
    change = [R.layers(*_column(f, 1.0))["layering"] - R.layers(*_column(f))["layering"] for f in (0.0, 2.0)]
    assert change[0] > 2 * change[1] > 0


def test_a_profile_with_a_hole_or_too_short_is_left_out():
    p, t, s = _column(1)
    keep = (p < 15) | (p > 45)
    assert np.isnan(R.layers(p[keep], t[keep], s[keep])["layering"])
    assert np.isnan(R.layers(p[p < 50], t[p < 50], s[p < 50])["layering"])


def test_either_explanation_can_win():
    below, open_, above = ({"clear": c, "estimate": e} for c, e in ((True, -1), (False, -1), (True, 1)))
    assert R.reading(below, open_).startswith("the lid fits, the rival")
    assert R.reading(open_, below).startswith("the rival fits")
    assert R.reading(below, below) == "both fit"
    assert R.reading(above, open_) == R.reading(open_, open_) == "no explanation is shown"
