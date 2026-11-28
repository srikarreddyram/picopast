"""Heatwave-depth bookkeeping on made-up profiles: these check the arithmetic and the rules, not results."""

import numpy as np
import pandas as pd
import pytest

from picopast import heatwave_depth as hd


def _profile(top=5.0, bottom=1000.0, step=5.0, mld=40.0):
    p = np.arange(top, bottom + 0.1, step)
    t = np.where(p <= mld, 29.0, 29.0 - 0.1 * (p - mld))            # 0.1 C per m below the warm layer
    s = np.where(p <= mld, 34.0, 34.0 + 0.01 * (p - mld))
    return {"p": p, "t": t, "s": s, "pos_qc": "1", "juld_qc": "1", "mode": "D"}


def test_isothermal_layer_depth_and_26c():
    pr = _profile()
    assert hd.ild(pr["p"], pr["t"]) == pytest.approx(45.0)        # 0.5 C below T(10 m) at 40 + 5 m
    assert hd.d26(pr["p"], pr["t"]) == pytest.approx(70.0)        # 29 - 0.1 (z - 40) = 26
    m = hd.mld_density(pr["p"], pr["t"], pr["s"])
    assert 40.0 < m < 45.0                                         # salinity makes density rise first
    assert hd.rho0(np.array([35.0]), np.array([25.0]))[0] == pytest.approx(1023.343, abs=0.01)


def test_shallowest_level_stands_in_for_10m():
    pr = _profile(top=11.0, step=1.0)
    assert hd.value_at(pr["p"], pr["t"], 10.0) == pytest.approx(29.0)
    assert hd.ild(pr["p"], pr["t"]) == pytest.approx(45.0)
    assert np.isnan(hd.value_at(np.array([13.0, 20.0]), np.array([29.0, 28.0]), 10.0))


def test_profile_rule():
    assert hd.passes(_profile()) == (True, "ok")
    assert not hd.passes(_profile(top=13.0))[0]
    assert not hd.passes(_profile(bottom=150.0))[0]
    gap = _profile(step=40.0)
    assert hd.passes(gap) == (False, "gap over 30 dbar above 200 dbar")
    bad = _profile() | {"pos_qc": "4"}
    assert hd.passes(bad) == (False, "position or date QC")


def test_choose_latest_passing_pre_and_same_float_post():
    cand = pd.DataFrame({
        "pid": [0, 0, 0, 0, 0],
        "file": ["a1", "a2", "b1", "a3", "b2"],
        "float": ["A", "A", "B", "A", "B"],
        "t": pd.to_datetime(["2020-01-01", "2020-01-05", "2020-01-08", "2020-01-14", "2020-01-12"]),
        "lag": [-9, -5, -2, 4, 2],
        "dist_km": [50.0, 60.0, 140.0, 80.0, 100.0]})
    prof = pd.DataFrame({"file": ["a1", "a2", "b1", "a3", "b2"], "ok": [True, True, False, True, True],
                         "h": [30.0, 35.0, 99.0, 50.0, 70.0]})
    c = hd.choose(cand, prof, 150.0)
    assert c.loc[0, "file_pre"] == "a2"                            # b1 is later but fails QC
    assert c.loc[0, "file_post"] == "a3"                           # the same float, not the nearer b2
    assert c.loc[0, "h_post"] - c.loc[0, "h"] == pytest.approx(15.0)
    c75 = hd.choose(cand, prof, 55.0)
    assert c75.loc[0, "file_pre"] == "a1"


def test_anomaly_depth():
    pr = _profile()
    z = np.array([0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 80.0, 100.0, 200.0, 1000.0])
    clim = np.where(z <= 60.0, 28.0, 28.0 - 0.1 * (z - 60.0))      # one degree cooler at the top, deeper layer
    a0, ha = hd.anomaly_depth(pr["p"], pr["t"], clim, z)
    assert a0 == pytest.approx(1.0)
    assert ha == pytest.approx(45.0)                               # anomaly 1 - 0.1 (z - 40) halves at 45 m
    a0c, hac = hd.anomaly_depth(pr["p"], pr["t"], pr["t"][0] + 0 * z, z)
    assert a0c == pytest.approx(0.0) and np.isnan(hac)


def test_verdicts():
    assert hd.h1_verdict({"lo": 1.0, "hi": 4.0}) == "deeper heatwaves survive storms more often (by less than 5 " \
                                                    "points per doubling)"
    assert hd.h1_verdict({"lo": 2.0, "hi": 9.0}) == "deeper heatwaves survive storms more often"
    assert hd.h1_verdict({"lo": -3.0, "hi": 4.0}) == "no meaningful dependence on depth"
    assert hd.h1_verdict({"lo": -3.0, "hi": 7.0}) == "inconclusive"
    assert hd.h4_verdict({"lo": -6.0, "hi": -1.0}) == "storms mix heatwave water less deeply"
    assert hd.interaction_verdict({"lo": -0.2, "hi": 0.3}, 0.1, "m", "l") == "no detectable dependence on depth"


def test_secondary_direction_needs_holm(monkeypatch):
    def fake_fit(d, response, terms, covs, n_boot=0, seed=0):
        return {"response": response, "n_points": 100, "n_storms": 60, "storms_heatwave": 20, "storms_normal": 40}

    lohi = {"bloom": (-0.01, 0.01, 0.9), "cooling": (0.03, 0.4, 0.027), "dh": (1.3, 7.0, 0.003)}

    def fake_summary(f, term):
        lo, hi, p = lohi[f["response"]]
        return {k: v for k, v in f.items()} | {"effect": (lo + hi) / 2, "lo": lo, "hi": hi, "p": p}

    monkeypatch.setattr(hd, "fit", fake_fit)
    monkeypatch.setattr(hd, "summarise", fake_summary)
    t = hd.secondary(pd.DataFrame({"x": [1]}), 10)
    assert t["H3 cooling x depth"]["p_holm"] == pytest.approx(0.054)
    assert t["H3 cooling x depth"]["verdict"] == "no detectable dependence on depth"
    assert t["H4 storm deepening of the warm layer"]["verdict"] == "storms mix heatwave water more deeply"
    assert t["H2 bloom x depth"]["verdict"] == "no meaningful dependence on depth"
