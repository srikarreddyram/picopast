"""Harmonisation bookkeeping on made-up data: checks the arithmetic and the leakage-safe plumbing, not results."""

import numpy as np
import pandas as pd
import pytest

from picopast import harmonise as hm


def _aux(n, rng):
    lat = rng.uniform(0, 25, n)
    lon = rng.uniform(50, 100, n)
    doy = rng.uniform(0, 2 * np.pi, n)
    return pd.DataFrame({"sst": rng.normal(28, 1, n), "lat": lat, "lon": lon, "doy_sin": np.sin(doy),
                         "doy_cos": np.cos(doy), "month": rng.integers(1, 13, n)})


def test_linear_and_quantile_recover_a_known_map():
    rng = np.random.default_rng(0)
    real = rng.uniform(0.001, 0.008, (5000, 5)).astype(np.float32)
    virt = 1.1 * real + 0.0002
    lin = hm.Linear().fit(real, virt)
    assert lin.coef[0][0] == pytest.approx(1.1, rel=1e-4) and lin.coef[0][1] == pytest.approx(0.0002, abs=1e-6)
    q = hm.Quantile().fit(real, virt)
    out = q.transform(real)
    assert np.allclose(out, virt, atol=2e-5)
    beyond = q.transform(np.full((1, 5), 1.0, np.float32))          # flat beyond the ends
    assert np.allclose(beyond, virt.max(0), atol=1e-6)


def test_residual_learns_a_position_dependent_offset():
    rng = np.random.default_rng(1)
    n = 8000
    aux = _aux(n, rng)
    real = rng.uniform(0.001, 0.008, (n, 5)).astype(np.float32)
    virt = real + np.where(aux["lat"].to_numpy() > 12, 0.001, -0.001)[:, None].astype(np.float32)
    h1 = hm.Linear().fit(real, virt)
    h3 = hm.Residual().fit(real, virt, aux)
    err1 = np.abs(h1.transform(real) - virt).mean()
    err3 = np.abs(h3.transform(real, aux) - virt).mean()
    assert err3 < 0.3 * err1


def test_features_recompute_ratios():
    rng = np.random.default_rng(2)
    aux = _aux(3, rng)
    b = np.array([[0.004, 0.004, 0.0035, 0.002, 0.0003]] * 3, np.float32)
    f = hm.features(b, aux)
    assert f["r443_551"].iloc[0] == pytest.approx(np.log10(2.0), rel=1e-5)
    assert f["mbr"].iloc[0] == pytest.approx(np.log10(2.0), rel=1e-5)
    assert list(f.columns[-5:]) == hm.AUX


def test_paired_bootstrap_and_gate():
    rng = np.random.default_rng(3)
    y = rng.normal(size=4000)
    clim = np.zeros_like(y)
    units = rng.integers(0, 40, y.size)
    good = y + rng.normal(scale=0.5, size=y.size)
    d = hm.paired_skill_diff(y, good, good, clim, units, n_boot=200)
    assert d["diff"] == 0 and d["lo"] == 0 and d["hi"] == 0
    better = y + rng.normal(scale=0.2, size=y.size)
    d = hm.paired_skill_diff(y, better, good, clim, units, n_boot=200)
    assert d["lo"] > 0 and d["diff"] > 0.2
    diffs = {s: {k: {"diff": 0.06, "lo": 0.01} for k in hm.HARMONISERS} for s in ("spatial", "temporal")}
    diffs["temporal"]["H1"] = {"diff": 0.04, "lo": 0.01}
    diffs["spatial"]["H3"] = {"diff": 0.08, "lo": 0.02}
    g = hm.gate(diffs)
    assert not g["H1"]["passes"] and g["H2"]["passes"] and g["winner"] == "H3"
    none = hm.gate({s: {k: {"diff": 0.06, "lo": -0.01} for k in hm.HARMONISERS} for s in ("spatial", "temporal")})
    assert none["winner"] is None and none["verdict"] == "harmonisation does not beat direct training"


def test_run_split_fills_only_test_rows():
    rng = np.random.default_rng(4)
    n = 1200
    t = _aux(n, rng)
    real = rng.uniform(0.001, 0.008, (n, 5)).astype(np.float32)
    virt = 1.05 * real
    for k, b in enumerate(hm.BANDS):
        t[f"r{b}"], t[f"v{b}"] = real[:, k], virt[:, k]
    for k, b in enumerate(hm.N20_BANDS):
        t[f"n{b}"] = real[:, k] * 0.98
    t.loc[:99, "n411"] = np.nan
    for g in ("pro", "syn", "peuk"):
        t[g] = np.log10(real[:, 1] / real[:, 3]) + rng.normal(scale=0.05, size=n)
    idx = np.arange(n)
    folds = [(idx[idx % 2 == 0], idx[idx % 2 == 1])]
    pred = hm.run_split(t, folds, groups=("peuk",))
    P = pred["peuk"]
    assert np.isnan(P["R"][::2]).all() and np.isfinite(P["R"][1::2]).all()
    assert np.isnan(P["R_n20"][1:100:2]).all() and np.isfinite(P["R_n20"][101::2]).all()
    assert np.isfinite(P["V3"][1::2]).all() and np.isfinite(P["D3"][1::2]).all()
