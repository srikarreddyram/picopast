import numpy as np
import pandas as pd
import pytest

from picopast import stress_model as sm


def test_no_post_storm_predictors():
    sm.check_no_leak(sm.features())
    with pytest.raises(ValueError):
        sm.check_no_leak(sm.features() + ["cooling"])
    with pytest.raises(ValueError):
        sm.check_no_leak(["Q_post"])


def test_ridge_fill_uses_training_medians_only():
    tr = pd.DataFrame({"x": [1.0, 2.0, 3.0], "h": [10.0, np.nan, 30.0]})
    te = pd.DataFrame({"x": [100.0], "h": [np.nan]})
    a, b = sm.ridge_matrices(tr, te, ["x", "h"])
    # h filled with the training median (20) -> standardised value equals that of the filled training row
    assert np.isclose(b[0, 1], a[1, 1])
    assert a.shape[1] == 3                     # x, h, h_missing


def test_skill_table_and_gate():
    rng = np.random.default_rng(0)
    n = 300
    sid = np.repeat(np.arange(60), 5)
    y = rng.normal(0, 1, n)
    preds = {"lgbm": y + rng.normal(0, 0.3, n), "ridge": y + rng.normal(0, 0.6, n),
             "climatology": np.zeros(n), "persistence": y + rng.normal(0, 1.0, n)}
    t = sm.skill_table(y, preds, sid, n_boot=200)
    assert t["skill"]["lgbm vs climatology"]["lo"] > 0
    assert t["skill"]["lgbm vs persistence"]["lo"] > 0
    assert sm.gate(t, t)["passes"]


def test_temporal_split_runs_on_synthetic_storms():
    rng = np.random.default_rng(1)
    rows = []
    for s in range(40):
        year = 2012 + s % 15
        for _ in range(6):
            r = {c: rng.normal() for c in sm.features()}
            r.update(sid=f"s{s}", year=year)
            r["Q_post"] = 0.5 * r["Q_pre"] - 0.3 * r["wind"] + rng.normal(0, 0.1)
            rows.append(r)
    d = pd.DataFrame(rows)
    res, model, te = sm.temporal(d, "Q_post", "Q_pre", sm.features(), n_boot=50)
    assert res["skill"]["lgbm vs climatology"]["skill"] > 0
    imp = sm.shap_importance(model, te, sm.features())
    assert abs(sum(imp["by_feature"].values()) - 1) < 1e-6
