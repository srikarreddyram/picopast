"""The zone forecast: no leakage, cyclone inputs, scoring and gates."""

import numpy as np
import pandas as pd
import pytest

from picopast import habitat as H
from picopast import habitat_forecast as HF


def _inputs(seed=0, rho=0.8):
    """A small sea whose index follows a slow random walk around a seasonal cycle, with clouds."""
    rng = np.random.default_rng(seed)
    starts, ends = H.calendar()
    T, cells = len(starts), np.ones((6, 10), bool)
    cells[0, 0] = False
    C = int(cells.sum())
    e = np.zeros((T, C))
    for t in range(1, T):
        e[t] = rho * e[t - 1] + rng.normal(0, 0.6, C)
    season = np.sin(2 * np.pi * starts.dayofyear.to_numpy() / 365)[:, None]
    x = (e + 0.5 * season).astype(np.float32)
    x[rng.random(x.shape) < 0.35] = np.nan
    lon = np.linspace(72, 84, 10)
    la, lo = np.meshgrid(np.linspace(8, 10, 6), lon, indexing="ij")
    d = {"starts": starts, "ends": ends, "base": H.baseline_mask(starts), "cells": cells, "lat": la[cells],
         "lon": lo[cells], "grid_lat": la[:, 0], "grid_lon": lon, "threshold": np.zeros(C), "index": x,
         "state": np.where(np.isfinite(x), (x > 0).astype(np.float32), np.nan)}
    for n in ("sst", "mld", "t100", "sss", "hw", "wind150", "wind300", "since"):
        d[n] = rng.normal(0, 1, (T, C)).astype(np.float32)
    return d


VARS = ("index", "state", "sst", "mld", "t100", "sss", "hw", "wind150", "wind300", "since")


@pytest.mark.parametrize("lead", HF.LEADS)
def test_predictors_never_see_the_future(lead):
    d = _inputs()
    t = np.flatnonzero(d["starts"] >= HF.TEST_FROM)[40:43]
    before = HF.rows(d, lead, t[:1], None)
    e = {**d, **{v: d[v].copy() for v in VARS}}
    for v in VARS:                                       # garbage in everything after period k, gaps left as they were
        e[v][t[0] - lead + 1:] += 7.0
    after = HF.rows(e, lead, t[:1], None)
    assert np.array_equal(before["X"], after["X"], equal_nan=True) and len(before["y"]) > 20
    assert np.array_equal(before["climatology"], after["climatology"])
    assert np.array_equal(before["persistence"], after["persistence"])


def test_a_training_row_never_sees_its_own_year():
    d, lead = _inputs(), 1
    t = np.flatnonzero(d["starts"].year == 2015)[20:21]
    e = {**d, **{v: d[v].copy() for v in VARS}}
    own = np.flatnonzero(d["starts"].year == 2015)
    hide = own[(own > t[0] - lead) | (own < t[0] - lead - HF.MEMORY)]        # its own year, except what it may use
    for v in VARS:
        e[v][hide] += 7.0
    a, b = HF.rows(d, lead, t, 2015), HF.rows(e, lead, t, 2015)
    assert np.array_equal(a["X"], b["X"], equal_nan=True) and np.array_equal(a["climatology"], b["climatology"])
    c = HF.rows(e, lead, t, None)                                            # without the guard it would leak
    assert not np.array_equal(a["climatology"], c["climatology"])


def test_training_and_test_targets_do_not_mix():
    d = _inputs()
    tr, te = HF.training(d, 2), HF.testing(d, 2)
    y = d["starts"].year.to_numpy()
    assert y[tr["target"]].max() == 2019 and y[te["target"]].min() == 2020 and tr["target"].min() == 2
    assert tr["names"] == HF.columns() and tr["X"].shape[1] == 24
    assert set(np.unique(te["persistence"][(te["persistence"] == 0) | (te["persistence"] == 1)])) == {0.0, 1.0}


def test_cyclone_fields():
    s, e = H.calendar("2012-01-01", "2012-06-30")
    f = pd.DataFrame({"time": [s[5] + pd.Timedelta(days=2), s[5] + pd.Timedelta(days=3), s[9]],
                      "lat": [10.0, 10.0, 10.0], "lon": [80.0, 80.5, 80.0], "wind": [30.0, 60.0, np.nan]})
    c = HF.cyclone_fields(f, np.array([10.0, 10.0, 10.0]), np.array([80.0, 82.5, 95.0]), s, e)
    assert c["wind150"][5, 0] == 60 and c["wind150"][5, 1] == 0 and c["wind300"][5, 1] == 60
    assert (c["wind300"][:, 2] == 0).all() and (c["since"][:, 2] == HF.CAP_DAYS).all()
    assert c["since"][4, 0] == HF.CAP_DAYS and c["since"][5, 0] == 4 and c["since"][6, 0] == 12
    assert (c["wind150"][6:] == 0).all() and c["since"][-1, 0] == HF.CAP_DAYS


def test_neighbourhood_uses_valid_study_cells_only():
    cells = np.ones((3, 3), bool)
    cells[2, 2] = False
    a = np.arange(8, dtype=float)[None]
    a[0, 0] = np.nan
    n = HF.neighbourhood(a, cells, 3)
    assert np.isclose(n[0, 4], np.mean([1, 2, 3, 4, 5, 6, 7])) and np.isclose(n[0, 0], np.mean([1, 3, 4]))


def test_last_valid_value_and_age():
    x = np.array([[1.0, np.nan], [np.nan, np.nan], [3.0, np.nan], [np.nan, 5.0]])
    v, a = HF.last_valid(x, np.array([3]))
    assert v.tolist() == [[3.0, 5.0]] and a.tolist() == [[1.0, 0.0]]
    v, _ = HF.last_valid(x, np.array([1]), memory=1)
    assert np.isnan(v).all()


def test_scores_and_gates():
    rng = np.random.default_rng(0)
    y = (rng.random(30000) < 0.5).astype(float)
    t = np.repeat(np.arange(300), 100) + 10
    good, poor = np.where(y == 1, 0.8, 0.2), np.full(y.size, 0.5)
    W = HF.block_weights(300, 200)
    assert W.shape == (201, 300) and np.ptp(W[1][:8]) == 0
    a, b = (HF.period_scores(p, y, t, 10, 300) for p in (good, poor))
    c = HF.compare(a, b, W)
    assert np.isclose(c["brier_skill"]["estimate"], 1 - 0.04 / 0.25) and c["brier_skill"]["lo"] > 0.8
    ok = {"brier_skill": {"lo": .1}, "right_gain": {"lo": .1}}
    bad = {"brier_skill": {"lo": .1}, "right_gain": {"lo": -.1}}
    assert HF.gates({"climatology": ok, "persistence": ok, "history model": ok})["F1"]
    g = HF.gates({"climatology": ok, "persistence": bad, "history model": ok})
    assert not g["F1"] and g["use"] == "no forecast product at this lead"
    g = HF.gates({"climatology": ok, "persistence": ok, "history model": {"brier_skill": {"lo": -.01}}})
    assert g["F1"] and not g["F2"] and g["use"] == "offered as recent state plus season"


def test_a_persistent_sea_is_predictable_and_pure_noise_is_not():
    for rho, wins in ((0.85, True), (0.0, False)):
        d = _inputs(1, rho)
        tr, te = HF.training(d, 1), HF.testing(d, 1)
        p = HF.classifier(2).set_params(n_estimators=60).fit(tr["X"], tr["y"]).predict_proba(te["X"])[:, 1]
        first, n = int(te["target"].min()), int(te["target"].max() - te["target"].min() + 1)
        W = HF.block_weights(n, 200)
        c = HF.compare(HF.period_scores(p, te["y"], te["target"], first, n),
                       HF.period_scores(te["climatology"], te["y"], te["target"], first, n), W)
        assert (c["brier_skill"]["lo"] > 0.1) == wins
