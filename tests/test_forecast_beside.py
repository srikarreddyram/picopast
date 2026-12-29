"""The network's live forecast beside the published one (docs/habitat_preregistration.md, Part C8). What needs PyTorch is in ``networks_alone.py``."""

import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import forecast_beside as B
from picopast import forecast_deep as D
from picopast import forecast_now as N
from picopast import habitat as H

CELLS = np.ones((6, 10), bool)
CELLS[0, 0] = False
STARTS, ENDS = H.calendar("2026-09-30", "2027-06-09")


def final(best="U-Net", first="better", second="better"):
    return {"best": best, "h1": {"verdict": first}, "h2": {"verdict": second}}


def test_the_rule_comes_into_force_only_for_a_winner_that_needs_nothing_but_the_index():
    assert B.why_not(final()) is None and B.why_not(final(first="no clear difference")) is None           # only days 9 to 16 count
    assert "not better for days 9 to 16 (no clear difference)" in B.why_not(final(second="no clear difference"))
    assert "(worse)" in B.why_not(final(second="worse"))
    assert "needs more than the index" in B.why_not(final("U-Net, all inputs"))
    assert set(D.CANDIDATES) >= {"U-Net", "U-Net, all inputs"}


def truth(seed=0):
    rng = np.random.default_rng(seed)
    y = (rng.random((len(STARTS), int(CELLS.sum()))) < 0.5).astype(np.float32)
    y[rng.random(y.shape) < 0.3] = np.nan
    return y


def sea(y, until):
    """What the satellite knows once the period that ends on `until` is over."""
    y = y.copy()
    y[ENDS > pd.Timestamp(until)] = np.nan
    return {"starts": STARTS, "ends": ENDS, "cells": CELLS, "state": y}


def write(folder, y, k, sharp, made="2026-12-29 15:00", shift=0):
    """A forecast from period k: the right answer, `sharp` of the way from 0.5; NaN in one cell."""
    folder.mkdir(parents=True, exist_ok=True)
    g = np.full((2, *CELLS.shape), np.nan, np.float32)
    for j, h in enumerate((1, 2)):
        g[j][CELLS] = 0.5 + sharp * (np.nan_to_num(y[k + h], nan=0.5) - 0.5)
    g[:, 5, 9] = np.nan
    half = np.where(CELLS, 0.5, np.nan).astype(np.float32)[None].repeat(2, 0)
    name = f"forecast_from_{ENDS[k]:%Y-%m-%d}.nc"
    xr.Dataset({v: (("lead", "lat", "lon"), g if v == "chance" else half) for v in ("chance", "season", "stays")},
               coords={"lead": [1, 2], "start": ("lead", STARTS[k + 1 + shift:k + 3 + shift]), "end": ("lead", ENDS[k + 1 + shift:k + 3 + shift])},
               attrs={"made_at_utc": made, "data_until": str(ENDS[k].date())}).to_netcdf(folder / name)
    return name


@pytest.fixture
def issues(tmp_path, monkeypatch):
    monkeypatch.setattr(N, "ISSUES", tmp_path / "forecasts")
    return tmp_path / "forecasts"


def test_both_forecasts_are_scored_on_the_same_cells_and_only_when_the_days_were_seen(issues):
    y, k = truth(), int(STARTS.get_loc("2026-12-19"))
    name = write(issues, y, k, 0.4)
    assert B.score(sea(y, "2026-12-31")) == []                                                            # no network forecast, nothing to compare
    write(issues / "network", y, k, 0.8)
    a, b = B.score(sea(y, "2026-12-31"))
    assert (a["file"], a["lead"], a["start"], a["end"], a["before_it_began"]) == (name, 1, "2026-12-27", "2026-12-31", False)
    assert (b["start"], b["before_it_began"], b["score"]) == ("2027-01-01", True, None)
    seen = np.isfinite(y[k + 1]) & np.isfinite(np.where(np.arange(CELLS.size).reshape(CELLS.shape) == 59, np.nan, 1.0)[CELLS])
    assert a["score"]["cells"] == int(seen.sum())
    assert a["score"]["network"] == {"right": 1.0, "brier": pytest.approx(0.01)} and a["score"]["published"]["brier"] == pytest.approx(0.09)
    assert a["score"]["season"]["brier"] == pytest.approx(0.25)
    assert B.score(sea(y, "2027-01-08"))[1]["score"]["network"]["right"] == 1.0


def test_a_forecast_written_after_its_days_began_does_not_count(issues):
    y, k = truth(), int(STARTS.get_loc("2026-12-19"))
    write(issues, y, k, 0.4)
    write(issues / "network", y, k, 0.8, made="2027-01-01 03:00")
    rows = B.score(sea(y, "2027-01-08"))
    assert not rows[1]["before_it_began"] and rows[1]["score"]
    s = B.series(rows, "2027-01-08")
    assert (s["periods"], s["made"], s["scored"], s["over"]) == (20, 0, 0, False)


def test_two_forecasts_for_different_days_are_never_compared(issues):
    y, k = truth(), int(STARTS.get_loc("2026-12-19"))
    write(issues, y, k, 0.4)
    write(issues / "network", y, k, 0.8, shift=1)
    with pytest.raises(AssertionError, match="different days"):
        B.score(sea(y, "2027-01-08"))


@pytest.mark.parametrize(("network", "published", "word"), [(0.8, 0.4, "better"), (0.4, 0.8, "worse")])
def test_the_one_comparison_waits_for_the_end_and_needs_twelve_periods(issues, network, published, word):
    y, first = truth(), int(STARTS.get_loc("2026-12-19"))
    for k in range(first, first + 20):
        write(issues, y, k, published, made=f"{ENDS[k]:%Y-%m-%d} 09:00")
        write(issues / "network", y, k, network, made=f"{ENDS[k]:%Y-%m-%d} 09:05")
    middle, end = "2027-03-05", "2027-06-09"
    s = B.series(B.score(sea(y, middle)), middle)
    assert (s["made"], s["scored"], s["over"]) == (20, 8, False) and "verdict" not in s
    s = B.series(rows := B.score(sea(y, end)), end)
    assert (s["scored"], s["over"], s["verdict"]) == (20, True, word) and s["lower_brier_in"] == (20 if word == "better" else 0)
    assert s["versus"]["brier_skill"]["estimate"] == pytest.approx(1 - (1 - network) ** 2 / (1 - published) ** 2, abs=1e-5)
    few = [r | ({"score": None} if r["start"] >= "2027-04-01" else {}) for r in rows]
    s = B.series(few, end)
    assert s["scored"] == 12 and s["verdict"] == word
    few = [r | ({"score": None} if r["start"] >= "2027-03-25" else {}) for r in rows]
    s = B.series(few, end)
    assert s["scored"] == 11 and s["verdict"] is None


def test_the_page_says_what_is_known_and_no_more(issues, tmp_path, monkeypatch):
    monkeypatch.setattr(B, "PAGE", tmp_path / "page.md")
    y, k = truth(), int(STARTS.get_loc("2026-12-19"))
    v = {"estimate": 0.05, "lo": 0.02, "hi": 0.08}
    c = {"cells": 1000, "periods": 310, "passes": True, "level": {w: {"right": {"estimate": 0.87, "lo": 0.86, "hi": 0.88}, "brier": v} for w in B.WHO},
         "versus": {w: {"brier_skill": v, "right_gain": v} for w in ("published", "season", "stays")}}
    write(issues, y, k, 0.4)
    write(issues / "network", y, k, 0.8)
    rows = B.score(sea(y, "2026-12-26"))
    tallied = {"cells": 1000, **{w: {"right": 0.8, "brier": 0.12 if w == "network" else 0.13} for w in B.WHO}}
    m = {"periods": 2, "all": tallied, "by_period": [{"score": tallied}, {"score": tallied}]}
    res = {"newest": "2026-12-26", "check": {"best": "U-Net", "h1": c, "h2": c, "months": {"h1": m, "h2": m}}, "series": B.series(rows, "2026-12-26"), "issues": rows}
    page = B.report(json.loads(json.dumps(res))).read_text()
    assert "Stored so far: 1; seen by the satellite: 0." in page and "| 2027-01-01 to 2027-01-08 | 9 to 16 | 2026-12-29 15:00 | yes | not seen yet |" in page
    assert "no verdict before the last of these days" in page and "Result" not in page and "**It can.**" in page
    assert "| 9 to 16 | 1,000 | 80.0% | 80.0% | 80.0% | 80.0% | 0.1200 | 0.1300 | 0.1300 | in 2 of 2 periods |" in page
