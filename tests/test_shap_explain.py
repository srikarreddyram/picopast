"""SHAP plumbing on made-up data: contributions add up to the prediction, shares and the sanity check."""

import numpy as np
import pandas as pd
import pytest

from picopast import shap_explain as se


def test_contributions_add_up_and_rank_the_true_driver():
    from lightgbm import LGBMRegressor

    rng = np.random.default_rng(0)
    X = pd.DataFrame({"r443_551": rng.normal(size=3000), "sst": rng.normal(size=3000), "lat": rng.normal(size=3000)})
    y = 2.0 * X["r443_551"] + 0.1 * X["sst"] + rng.normal(scale=0.05, size=3000)
    m = LGBMRegressor(n_estimators=100, verbose=-1, random_state=0).fit(X, y)
    sh = se.contributions(m, X.iloc[:500])
    assert np.allclose(sh.sum(axis=1), m.predict(X.iloc[:500]), atol=1e-6)
    imp = se.importance(sh)
    assert imp.index[0] == "r443_551" and imp["share"].sum() == pytest.approx(1.0)
    s = se.sanity(imp, "syn")
    assert s["best_green_blue_feature"] == "r443_551" and s["its_rank"] == 1
