"""Forecast plumbing on made-up series: no future information, and the scoring arithmetic."""

import numpy as np
import pandas as pd
import pytest

from picopast import forecast as fc


def _inputs(n=120, seed=0):
    rng = np.random.default_rng(seed)
    t = pd.date_range("2012-01-01", periods=n, freq="MS")
    season = np.sin(2 * np.pi * t.month / 12)
    a = np.zeros(n)
    for i in range(1, n):
        a[i] = 0.6 * a[i - 1] + rng.normal(scale=0.5)
    y = pd.Series(3.0 + 0.3 * season + 0.2 * a, index=t)
    idx = pd.DataFrame({"oni": rng.normal(size=n), "dmi": rng.normal(size=n)}, index=t)
    ssta = pd.Series(rng.normal(size=n), index=t)
    return y, idx, ssta


def test_forecast_ignores_everything_after_the_origin():
    y, idx, ssta = _inputs()
    t = pd.Timestamp("2018-06-01")
    f1 = fc.forecast_one(y, t, 2, idx, ssta)
    y2, idx2, ssta2 = y.copy(), idx.copy(), ssta.copy()
    later = y.index > t
    y2[later & (y.index != t + pd.DateOffset(months=2))] += 50.0   # change the future except the scored target
    idx2.loc[idx.index >= t, :] = 99.0
    ssta2[ssta.index > t] = -99.0
    f2 = fc.forecast_one(y2, t, 2, idx2, ssta2)
    assert f1["ridge"] == pytest.approx(f2["ridge"]) and f1["pers"] == pytest.approx(f2["pers"])
    assert f1["target"] == pd.Timestamp("2018-08-01")


def test_dmi_is_carried_forward_when_missing():
    y, idx, ssta = _inputs()
    idx.loc[idx.index >= "2017-01-01", "dmi"] = np.nan
    a, _ = fc.anomalies(y, pd.Timestamp("2018-01-01"))
    r = fc.predictors(a, pd.Timestamp("2018-01-01"), 1, idx, ssta)
    assert r["dmi"] == pytest.approx(idx["dmi"].dropna().iloc[-1])


def test_skill_and_block_bootstrap():
    obs = np.linspace(-1, 1, 12)
    assert fc.mse_skill(obs, obs, np.zeros(12)) == 1.0
    lo, hi = fc.block_boot(obs, obs * 0.5, np.zeros(12), n_boot=300)
    assert 0 < lo <= hi <= 1
    held = pd.DataFrame({"obs": obs, "ridge": obs * 0.9, "clim": np.zeros(12), "pers": -obs, "damped": -0.5 * obs})
    g = fc.gate(held)
    assert g["passes"] and g["clim"]["skill"] > 0.9
    held["ridge"] = np.zeros(12)
    assert not fc.gate(held)["passes"]
