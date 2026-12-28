"""The second record: which candidates get one, what steady means, and the choice."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import new_inputs as N
from picopast import second_record as S
from picopast.habitat import calendar


def _record(step=0.0, year=2020, season=0.0, months=(1, 12), last_month=9):
    """Sum and count of new minus present on the calendar: a constant 0.05, a step in one year, a bump in some months."""
    starts, _ = calendar("2012-01-01", f"2026-{last_month:02d}-22")
    d = np.full(len(starts), 0.05) + np.where(starts.year == year, step, 0.0)
    d += np.where((starts.month >= months[0]) & (starts.month <= months[1]), season, 0.0)
    count = np.where(starts.month.isin((6, 7, 8)), 200.0, 1000.0)                    # fewer pixels in the monsoon
    return d * count, count, starts


def test_a_constant_difference_is_steady_and_a_step_is_not():
    r = S.steadiness(*_record())
    assert r["steady"] and r["largest"] == pytest.approx(0, abs=1e-12) and r["mean"] == pytest.approx(0.05)
    r = S.steadiness(*_record(step=0.15))
    assert not r["steady"] and r["worst"] == 2020 and r["distance"][2020] == pytest.approx(0.15 * 13 / 14)
    assert S.steadiness(*_record(step=0.10))["steady"]


def test_the_unfinished_year_is_compared_with_the_same_months():
    r = S.steadiness(*_record(season=1.0, months=(10, 12)))       # a difference that only exists in autumn is no step in 2026
    assert r["steady"] and r["distance"][2026] == pytest.approx(0, abs=1e-12)
    r = S.steadiness(*_record(step=-0.2, year=2026, season=1.0, months=(10, 12)))
    assert r["worst"] == 2026 and r["distance"][2026] == pytest.approx(-0.2) and not r["steady"]


def _scores(tmp_path, monkeypatch, errors):
    monkeypatch.setattr(N, "OUT", tmp_path)
    c = {k: {"passes": True, "places": {"rmse": e}, "times": {"rmse": e}} for k, e in errors.items()}
    (tmp_path / "results_peuk.json").write_text(json.dumps({"candidates": c}))


def test_the_choice_needs_accuracy_and_steadiness(tmp_path, monkeypatch):
    _scores(tmp_path, monkeypatch, {"occci": 0.128, "all": 0.126, "noaa20": 0.120})
    assert S.candidates() == ["occci", "all"]                     # NOAA-20 starts in 2018 and is information only
    flat, step = _record(), _record(step=0.3)

    def record(which):
        pair = {"occci": step if "occci" in which else flat, "all": step if "all" in which else flat}
        d = np.stack([np.stack([pair[n][0]] * 2, axis=1) for n in ("occci", "all")])
        return xr.Dataset({"difference": (("candidate", "time", "sea"), d), "pixels": (("time", "sea"), np.stack([flat[1]] * 2, axis=1)),
                           "has_aqua": (("time",), np.arange(len(flat[2])) > 2)},
                          coords={"time": flat[2], "candidate": ["occci", "all"], "sea": list(S.SEAS)})

    r = S.judge(record(()))
    assert r["steady"] == ["occci", "all"] and r["chosen"] == "all" and r["missing_inputs"] == {"aqua": 3}
    assert S.judge(record(("all",)))["chosen"] == "occci"         # the more accurate one is not steady
    assert S.judge(record(("all", "occci")))["chosen"] is None
    _scores(tmp_path, monkeypatch, {"occci": 0.1265, "all": 0.126})
    assert S.judge(record(()))["chosen"] == "occci"               # within 1% of the best, and simpler


def test_the_mean_of_a_year_counts_pixels_not_periods():
    starts = pd.DatetimeIndex(["2012-01-01", "2012-01-09", "2013-01-01"])
    r = S.steadiness(np.array([10.0, 0.0, 5.0]), np.array([10.0, 90.0, 10.0]), starts)
    assert r["years"][2012] == pytest.approx(0.1) and r["distance"][2013] == pytest.approx(0.4)


def test_cells_must_lie_where_the_story_expects_them():
    starts, _ = calendar("2024-01-01", "2024-02-01")
    lat, lon = np.arange(0.125, 1, 0.25), np.arange(50.125, 51, 0.25)
    v = np.arange(len(starts) * 16, dtype=np.float32).reshape(len(starts), 4, 4)
    ds = xr.Dataset({"cells_all": (("time", "lat", "lon"), v)}, coords={"time": starts, "lat": lat, "lon": lon})
    assert (S.cells_of(ds, "all", starts, lat, lon) == v).all()
    with pytest.raises(ValueError, match="share their cells"):
        S.cells_of(ds, "all", starts, lat[::-1], lon)             # north to south would mirror the sea


def _tests(reading="as expected"):
    """The story's tests on both records; ``reading`` is what the second one says about Q1."""
    def one(share, first):
        q = {"estimate": share, "lo": share - 0.05, "hi": share + 0.1}
        change = {"estimate": -0.15, "lo": -0.2, "hi": -0.1}
        return {"Q1": change, "Q2": change, "Q3": change, "Q4": q, "cell_by_cell": {"change": {"ratio": q}},
                "verdicts": {k: {"reading": first if k == "Q1" else "as expected"} for k in ("Q1", "Q2", "Q3", "Q4")}}
    return {"present": one(0.15, "as expected"), "second": one(0.14, reading), "agreement": {s: {"share": 0.96} for s in S.SEAS}}


@pytest.mark.parametrize(("reading", "short", "long", "table"), [
    ("as expected", "The story holds on a full record", "**The story holds.**", "| −15 [−20, −10] | −15 [−20, −10] | yes |"),
    ("unclear", "The story does not hold in every point", 'Q1: "as expected" becomes "unclear"', "| −15 [−20, −10] | −15 [−20, −10] | no |")])
def test_what_is_said_about_the_story_follows_the_tests(tmp_path, reading, short, long, table):
    from picopast import accuracy_report as A
    from picopast import headline

    steps = {s: {"distance": {"2012": 0.04}, "worst": 2012, "steady": True} for s in S.SEAS}
    res = {"candidates": {"all": steps}, "periods": 674, "missing_inputs": {"aqua": 13}, "steady": ["all"], "chosen": "all", "tests": _tests(reading)}
    said = "\n".join(A.second_in_short(res))
    assert short in said and "14% [9–24%]" in said and "15% [10–25%]" in said
    assert long in "\n".join(A.second_record_section(res))
    (tmp_path / "second_record").mkdir()
    (tmp_path / "second_record" / "second_record.json").write_text(json.dumps(res))
    assert table in "\n".join(headline.accuracy_lines(tmp_path))
    none = res | {"chosen": None}
    assert "No record made with more satellites is steady" in A.second_in_short(none)[0]
    (tmp_path / "second_record" / "second_record.json").write_text(json.dumps(none))
    assert headline.accuracy_lines(tmp_path) == []
