"""Heatwaves against a normal that moves with the climate (rules: docs/accuracy_preregistration.md, Part M). Made-up seas with a known answer."""

import numpy as np
import pandas as pd
import pytest

from picopast import mhw
from picopast import moving_normal as M


@pytest.fixture(scope="module")
def sea():
    """Forty-four years of daily temperatures at four cells; two of them warm by 0.4 degrees per decade."""
    days = pd.date_range("1982-01-01", "2025-12-31")
    rng = np.random.default_rng(3)
    x = np.zeros((len(days), 4))
    for i in range(1, len(days)):
        x[i] = 0.9 * x[i - 1] + rng.normal(0, 0.3, 4)
    x += 28 + 1.5 * np.sin(2 * np.pi * days.dayofyear.to_numpy() / 365.25)[:, None]
    x += np.array([0, 0, 0.4, 0.4]) * ((days - days[0]).days.to_numpy() / 3652.5)[:, None]
    return days, x.astype(np.float32)


@pytest.fixture(scope="module")
def made(sea):
    return M.flags(sea[1], sea[0])


def test_the_quick_normal_is_the_one_of_the_story(sea):
    days, x = sea
    mean, high = mhw.climatology(x, days)
    base = (days.year >= 1991) & (days.year <= 2020)
    mine = M.normal(x[base], mhw.day_of_year_366(days)[base])
    np.testing.assert_allclose(mine[0], mean, atol=1e-5)
    np.testing.assert_array_equal(mine[1], high)


def test_the_fixed_normal_gives_the_flags_of_the_story(sea, made):
    days, x = sea
    np.testing.assert_array_equal(made["fixed"], mhw.heatwave_days(x, days, mhw.climatology(x, days)[1]))


def test_a_warming_sea_has_more_heatwaves_only_against_a_fixed_normal(sea, made):
    year = sea[0].year
    share = {k: [made[k][(year >= a) & (year <= b)].mean(axis=0) for a, b in ((1982, 1996), (2012, 2025))] for k in M.KINDS}
    assert (share["fixed"][1][2:] > 4 * share["fixed"][0][2:]).all()                             # warming cells: far more in the late years
    assert (share["flat"][1][2:] < 2.5 * np.maximum(share["flat"][0][2:], 0.01)).all()           # without the trend they are alike
    early, late = [{k: made[k][(year >= a) & (year <= b)][:, 2:].mean() for k in ("fixed", "moving")} for a, b in ((2012, 2018), (2023, 2025))]
    assert early["moving"] > early["fixed"] and late["moving"] < late["fixed"]                   # the 30 years before 2012 are older than 1991-2020
    np.testing.assert_allclose(made["slope"], [0, 0, 0.4, 0.4], atol=0.06)
    assert np.abs(share["fixed"][1][:2] - share["flat"][1][:2]).max() < 0.03                     # a sea without warming: no matter


def test_each_year_sees_only_the_thirty_years_before_it(sea):
    days, x = sea
    changed = x.copy()
    changed[days.year == 2024] += 5                                                              # a very warm 2024
    a, b = M.flags(x, days)["moving"], M.flags(changed, days)["moving"]
    until = days < "2023-12-25"
    np.testing.assert_array_equal(a[until], b[until])                                            # nothing before it changes
    assert b[days.year == 2024].mean() > 0.99
    assert b[days.year == 2025].mean() < a[days.year == 2025].mean()                             # and 2025 is counted against a warmer normal


def test_the_reading_follows_the_rule():
    def t(q1, lo, hi, readable=True):
        return {"Q1": {"hi": q1}, "Q4": {"lo": lo, "hi": hi, "readable": readable}}
    assert M.verdict(t(-0.05, 0.1, 0.8)) == "holds"
    assert M.verdict(t(-0.05, 0.1, 1.2)) == "open" and M.verdict(t(0.01, 0.1, 0.8)) == "open" and M.verdict(t(-0.05, 0.1, 0.8, False)) == "open"
    assert M.verdict(t(-0.05, 1.1, 2.0)) == "falls"


def test_other_flags_reach_every_part_of_the_tests():
    days = pd.date_range("2012-01-01", periods=40)
    starts = pd.DatetimeIndex(["2012-01-09", "2012-01-17"])
    lat, lon = np.arange(10, 12, 0.25), np.arange(60, 62, 0.25)
    hot = np.zeros((40, lat.size, lon.size), np.uint8)
    hot[8:12] = 1                                                                                # 9 to 12 January: half of the first period
    d = {"hot_days": days, "starts": starts, "ends": starts + pd.Timedelta(days=7), "hw": np.zeros((2, lat.size, lon.size)), "lat": lat, "lon": lon,
         "is_ocean": np.ones((lat.size, lon.size), bool), "pts": pd.DataFrame({"lat": [11.0, 11.0], "lon": [61.0, 61.0],
                                                                              "d0": [pd.Timestamp("2012-01-13"), pd.Timestamp("2012-01-30")]})}
    out = M.with_flags(d, hot, days)
    assert np.allclose(out["hw"][0], 0.5) and np.allclose(out["hw"][1], 0)
    assert out["pts"]["E"].tolist() == [1.0, 0.0]                                                # hot three days before the first storm, not before the second
    with pytest.raises(ValueError):
        M.with_flags(d, hot[:20], days[:20])
