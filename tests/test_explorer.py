"""PicoPast Explorer: the data layer and the app, on the synthetic fixture (no real data, no network).

Each test names the acceptance criterion (AC) of the Sprint 1 user stories it checks (docs/review1/).
"""

import numpy as np
import pandas as pd
import pytest

from picopast.explorer import data as xd


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    return xd.synthetic(tmp_path_factory.mktemp("explorer"))


def test_ac1_group_month_map_and_tier(demo):
    D = xd.ExplorerData(demo)
    assert D.synthetic and len(D.months) == 24
    f = D.field("peuk", D.months[5])
    assert f.values.shape == (10, 20) and np.isnan(f.values[0, 0]) and np.isfinite(f.values[1, 1])
    assert D.tiers["peuk"] == "relative index" and D.tiers["pro"] == "EXPLORATORY"


def test_ac2_interval_layers(demo):
    D = xd.ExplorerData(demo)
    m = D.months[3]
    lo, med, hi = (D.field("syn", m, k).values for k in ("5%", "median", "95%"))
    ok = np.isfinite(med)
    assert np.all(lo[ok] <= med[ok]) and np.all(med[ok] <= hi[ok])
    assert np.allclose(D.field("syn", m, "interval width").values[ok], (hi - lo)[ok], atol=2e-3)


def test_ac3_out_of_range_share(demo):
    D = xd.ExplorerData(demo)
    s = D.out_of_range_share("pro", D.months[0])
    assert 0 <= s <= 0.3


def test_ac4_shap_panel(demo):
    top = xd.ExplorerData(demo).shap_top("peuk")
    assert top.index[0] == "r486_551" and top.iloc[0] == pytest.approx(0.43)


def test_ac5_storm_before_after(demo):
    D = xd.ExplorerData(demo)
    s = D.storm_list()
    assert list(s["sid"]) == ["S1", "S2"]
    ba = D.before_after("peuk", "S1")
    assert ba["before_period"] + pd.Timedelta(days=7) < ba["d0"] < ba["after_period"]
    assert np.allclose(np.nan_to_num(ba["diff"].values), np.nan_to_num(ba["after"].values - ba["before"].values))
    assert ba["n_cells"] > 0 and np.isfinite(ba["mean_change_near_track"])


def test_ac6_app_runs_headless_on_demo_data(demo, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_EXPLORER_DATA", str(demo))
    app = AppTest.from_file(str(xd.Path(xd.__file__).with_name("app.py")), default_timeout=60)
    app.run()
    assert not app.exception
    assert any("DEMO MODE" in w.value for w in app.warning)
    assert "picoeukaryotes" in app.subheader[0].value and "relative index" in app.subheader[0].value
    app.selectbox(key="group").set_value("pro").run()
    assert not app.exception and "EXPLORATORY" in app.subheader[0].value
    app.radio(key="layer").set_value("interval width").run()
    app.selectbox(key="storm").set_value("S2").run()
    assert not app.exception
