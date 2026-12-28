"""Storm Explorer: data layer and app on the synthetic fixture (no real data, no network).

Each test names the acceptance criterion (AC) of the Storm Explorer user stories (docs/review1/).
"""

import numpy as np
import pytest

from picopast.explorer import storm_data as sd


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    return sd.synthetic(tmp_path_factory.mktemp("storm"))


def test_s1_storm_list_and_track(demo):
    D = sd.StormData(demo)
    s = D.storm_list()
    assert D.synthetic and len(s) == 3 and s["d0"].is_monotonic_decreasing
    assert len(D.track(s["sid"].iloc[0])) == 4


def test_s2_maps_for_every_phase_and_variable(demo):
    D = sd.StormData(demo)
    sid = D.storm_list()["sid"].iloc[0]
    for ph in sd.PHASES:
        for v in sd.VARS:
            f = D.field(sid, ph, v)
            assert f.shape == (2 * sd.HALF + 1, 2 * sd.HALF + 1)
            assert np.isclose(float(f["lat"].values[sd.HALF]), float(D.fields["lat0"].sel(storm=sid)))
    assert D.period(sid, "pre") < D.period(sid, "post1") < D.period(sid, "post2")


def test_s3_stress_state_and_regimes(demo):
    D = sd.StormData(demo)
    p = D.storm_points("SYN01")
    assert set(p["regime_pre"]) <= set(range(4)) and p["heatwave"].eq(1).all()
    td, ts = D.thresholds_ln("rest of box")
    assert np.isclose(td, 0.1 * np.log(2)) and np.isclose(ts, np.log(10) * -0.1)
    s = D.summary("SYN01")
    assert s["heatwave_points"] == 4 and s["peak_wind"] == 95.0


def test_s4_model_prediction_and_shap(demo):
    D = sd.StormData(demo)
    p = D.storm_points("SYN02")
    assert p["pred_lgbm"].notna().all()
    sh = D.shap(int(p["point"].iloc[0]))
    assert len(sh) == len(D.meta["features"]) and sh.abs().is_monotonic_decreasing


def test_s5_groups_carry_tiers(demo):
    g = sd.StormData(demo).group_changes("SYN03")
    assert list(g["tier"]) == ["relative index", "EXPLORATORY", "EXPLORATORY"]


def test_crop_pads_at_edges():
    f = np.arange(100, dtype=float).reshape(10, 10)
    c = sd.crop(f, 0, 0, half=2)
    assert np.isnan(c[0, 0]) and c[2, 2] == 0.0 and c[4, 4] == 22.0


def test_s6_app_runs_headless(demo, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_STORM_DATA", str(demo))
    at = AppTest.from_file(str(sd.Path(sd.__file__).with_name("storm_app.py")), default_timeout=60).run()
    assert not at.exception
    assert any("DEMO MODE" in w.value for w in at.warning)
    at.selectbox(key="storm_sid").select("SYN02").run()
    at.radio(key="storm_var").set_value("chl").run()
    assert not at.exception


def test_s7_home_switches_views(demo, tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from picopast.explorer import coming_data as cd
    from picopast.explorer import data as xd
    from picopast.explorer import zone_data as zd

    monkeypatch.setenv("PICOPAST_STORM_DATA", str(demo))
    monkeypatch.setenv("PICOPAST_EXPLORER_DATA", str(xd.synthetic(tmp_path / "ex")))
    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(zd.synthetic(tmp_path / "zone")))
    monkeypatch.setenv("PICOPAST_FORECASTS", str(cd.synthetic(tmp_path / "forecasts", tmp_path / "zone")))
    at = AppTest.from_file(str(sd.Path(sd.__file__).with_name("home.py")), default_timeout=60).run()
    assert not at.exception and any(t.value == "Hospitable water" for t in at.title)      # the story opens the app
    for view, title in (("The coming days", "The coming days"), ("Storm Explorer", "Storm Explorer"), ("Picophytoplankton records", "PicoPast Explorer"),
                        ("Hospitable water", "Hospitable water")):
        at.radio(key="view").set_value(view).run()
        assert not at.exception and any(t.value == title for t in at.title), view


def test_default_storm_has_post_storm_data(tmp_path):
    import pandas as pd

    from picopast.explorer import storm_data as sd

    sd.synthetic(tmp_path)
    p = pd.read_parquet(tmp_path / "points.parquet")
    newest = p.loc[p["d0"].idxmax(), "sid"]
    p.loc[p["sid"] == newest, "dQ_q2"] = float("nan")      # newest storm beyond the data: no change
    p.to_parquet(tmp_path / "points.parquet", index=False)
    L = sd.StormData(tmp_path).storm_list()
    assert L.loc[0, "sid"] == newest and L.loc[0, "with_dQ"] == 0
    assert (L["with_dQ"] > 0).idxmax() == 1                 # the app's default index
