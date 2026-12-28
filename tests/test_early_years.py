"""The early years: how the control, the tests and the prediction are read, and files whose label is not the first day."""

import numpy as np
import pandas as pd
import pytest

from picopast import early_years as Y
from picopast import wrong_years as W
from picopast.config import load_config
from picopast.ingest import occci


def test(e, lo, hi, p=0.001):
    return {"estimate": e, "lo": lo, "hi": hi, "p": p}


test.__test__ = False                                # a small helper, not a test


def result(q1, q2, q3, storms=20, readable=True, back=0.4):
    return {"Q1": q1, "Q2": q2, "Q3": q3, "Q4": {**test(back, 0.2, 0.7), "readable": readable}, "counts": {"B": {"storms": storms}}}


STORY = {"Q1": {"estimate": -0.15}, "Q2": {"estimate": 0.18}, "Q3": {"estimate": 0.19},
         "Q4": {"estimate": 0.15, "strength": {"heatwave": {"estimate": -0.13}, "cyclone": {"estimate": 0.10}}}}


def test_each_test_gets_its_word():
    r = Y.read(result(test(-0.1, -0.2, -0.05), test(-0.1, -0.2, -0.01), test(0.1, -0.1, 0.3, 0.3)), STORY)
    assert [r[q]["reading"] for q in ("Q1", "Q2", "Q3")] == ["holds", "contradicts the story", "cannot tell"]
    assert r["Q1"]["story_inside"] and not r["Q2"]["story_inside"]
    few = Y.read(result(test(-0.1, -0.2, -0.05), test(0.1, 0.05, 0.2), test(0.1, 0.05, 0.3), storms=11, readable=False), STORY)
    assert few["Q3"] == {"reading": "not enough data"} and "cannot be read" in few["Q4"]["reading"] and "holm_p" not in few["Q4"]


def test_control_must_see_both_steps():
    assert Y.fit_to_test(result(test(-0.1, -0.2, -0.05), test(0.1, 0.05, 0.2), None))
    assert not Y.fit_to_test(result(test(-0.1, -0.2, 0.05), test(0.1, 0.05, 0.2), None))


def test_prediction_uses_the_storys_strengths_and_the_other_reach():
    reach = {"heatwave": {"estimate": 0.05}, "cyclone": {"estimate": 0.026}}
    assert Y.expected_share(STORY, reach) == pytest.approx(0.10 * 0.026 / (0.13 * 0.05))
    yes = Y.prediction(result(None, None, None, back=0.31), STORY, reach)
    assert yes["borne_out"] is True and Y.prediction(result(None, None, None, back=0.29), STORY, reach)["borne_out"] is False
    assert Y.prediction(result(None, None, None, readable=False), STORY, reach)["borne_out"] is None


def test_file_whose_label_is_the_first_day_with_data(tmp_path, monkeypatch):
    cfg = load_config(None)
    monkeypatch.setattr(type(cfg), "path", lambda self, key: tmp_path)
    assert occci.file_of(cfg, pd.Timestamp("1997-08-29")) is None
    f = occci.out_path(cfg, pd.Timestamp("1997-09-04"))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.touch()
    assert occci.file_of(cfg, pd.Timestamp("1997-08-29")) == f               # 4 September lies inside the period of 29 August
    assert occci.file_of(cfg, pd.Timestamp("1997-09-06")) is None


def test_dates_from_the_wrong_year_keep_their_place_in_the_year():
    d = pd.date_range("2011-11-01", "2026-11-14")
    assert (W.moved(d, 0, d[-1]) == d).all()
    for k in (1, 14):
        m = W.moved(d, k, d[-1])
        assert ((m.month == d.month) & ((m.day == d.day) | (d.day == 29))).all() and (m.year != d.year).all()
        assert m.max() <= d[-1] and np.unique(m[(d.year >= 2012) & (d.month < 11)]).size >= 15 * 304 - 15


def test_a_step_stands_only_below_every_wrong_year():
    wrong = {k: {"Q1": {"estimate": x}, "same_year_Q1": {"estimate": x}} for k, x in enumerate((-0.05, 0.0, 0.05, 0.01))}
    real = {"Q1": test(-0.15, -0.17, -0.13), "same_year_Q1": test(-0.04, -0.06, -0.02)}
    r = W.read(real, wrong)
    assert r["Q1"]["stands"] and not r["same_year_Q1"]["stands"] and r["Q1"]["wider"]
    assert r["Q1"]["interval"]["hi"] == pytest.approx(-0.15 + 1.96 * np.std([-0.05, 0.0, 0.05, 0.01], ddof=1))
