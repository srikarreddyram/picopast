"""The "Hospitable water" view: data layer and page on the made-up set (no real data, no network).

Each test names the acceptance criterion (AC) of user story US21 (docs/review1/) where it checks one.
"""

import datetime as dt

import numpy as np
import pandas as pd
import pytest

from picopast.explorer import zone_data as zd


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    return zd.synthetic(tmp_path_factory.mktemp("zone"))


@pytest.fixture(scope="module")
def D(demo):
    return zd.ZoneData(demo)


def _period(D, day):
    return int(D.starts.searchsorted(pd.Timestamp(day), side="right") - 1)


def test_pack_keeps_whole_percentages_and_gaps():
    x = np.array([0.0, 0.004, 0.5, 0.996, 1.0, np.nan])
    b = zd.pack(x)
    assert b.dtype == np.uint8 and b.tolist() == [0, 0, 50, 100, 100, zd.NONE]
    assert np.isnan(zd.unpack(b)[-1]) and zd.unpack(b)[:5].tolist() == [0, 0, 50, 100, 100]


def test_water_is_compared_with_itself_before_the_cyclone():
    r = pd.DataFrame({"cell": [0, 0, 1], "pre": [2, 5, 3], "post1": [4, 7, 5], "next_pre": [5, 30, 30]})
    anomaly = np.zeros((20, 2))
    anomaly[2, 0], anomaly[5, 0], anomaly[3, 1] = -0.4, 0.25, np.nan
    mask = np.zeros((20, 2), bool)
    mask[4:15, 0] = mask[5:13, 1] = True
    b = zd.before_cyclone(r, anomaly, mask, lags=8)
    assert b[4:6, 0].tolist() == [-40, -40]                                 # the first cyclone, until the second one
    assert set(b[6:15, 0]) == {25} and (b[~mask] == zd.NO_DIFF).all()
    assert (b[:, 1] == zd.NO_DIFF).all()                                    # not seen before the cyclone: no comparison


def test_maps_hold_one_period(D):                                                    # AC: forecast and observation
    k = _period(D, "2021-06-01")
    for lead in zd.LEADS:
        m = D.maps(k, lead)
        assert all(v.shape == D.cells.shape for v in m.values())
        assert np.nanmin(m["forecast"]) >= 0 and np.nanmax(m["forecast"]) <= 100
        assert not np.isfinite(m["forecast"][D.land]).any()
    assert set(np.unique(m["observed"][np.isfinite(m["observed"])])) <= {0.0, 100.0}
    ok = np.isfinite(m["change"])
    assert np.allclose(m["change"][ok], (m["observed"] - m["normal"])[ok])


def test_numbers_match_a_direct_count(D):
    k = _period(D, "2021-06-01")
    n, m = D.numbers(k), D.maps(k)
    seen = D.cells & np.isfinite(m["observed"])
    w = D.area[seen]
    assert np.isclose(n["hospitable"], (m["observed"][seen] * w).sum() / w.sum(), atol=1e-3)
    hit = (m["forecast"][seen] >= 50) == (m["observed"][seen] >= 50)
    assert np.isclose(n["right"], 100 * hit.mean()) and n["cells"] == seen.sum()
    assert np.isclose(n["seen"], 100 * D.area[seen].sum() / D.area[D.cells].sum(), atol=1e-3)


def test_waters_add_up_and_a_cyclone_counts_first(D):                                # AC: heatwaves and cyclones
    k = _period(D, "2021-04-10")
    W = D.by_water(k)
    assert np.isclose(W["share of the sea"].sum(), 100) and list(W["water"]) == list(zd.WATERS)
    both = zd.ZoneData.__new__(zd.ZoneData)
    both.__dict__ = dict(D.__dict__, _ds=D._ds.copy(deep=True))
    both._ds["cyclone"].values[k] = D.cells
    assert np.allclose(both.by_water(k)["share of the sea"], [100, 0, 0])


def test_made_up_effects_show_with_the_right_sign(D):
    hot = D.by_water(_period(D, "2021-04-10")).set_index("water")
    assert hot.loc["in a heatwave", "now"] < -10 and np.isnan(hot.loc["in a heatwave", "before the cyclone"])
    k = _period(D, "2021-05-25")
    storm = D.by_water(k).set_index("water").loc["after a cyclone"]
    assert storm["now"] > 10 > storm["before the cyclone"]
    m = D.maps(k)
    both = m["cyclone"] & np.isfinite(m["change"]) & np.isfinite(m["before"])
    assert storm["cells seen"] == both.sum()                                # the same cells before and now
    assert np.isclose(storm["now"], np.average(m["change"][both], weights=D.area[both]))
    assert "below normal" in D.reading(_period(D, "2021-04-10")) and "Almost no water" in D.reading(0)
    assert "before them to" in D.reading(k)


def test_tracks_are_the_last_64_days(D):
    s = D.storm_list()
    assert list(s["name"]) == ["BETA", "ALPHA"] and (D.starts[s["period"]] > s["last"]).all()
    assert s["seen"].tolist() == [D.by_water(p)["cells seen"].iloc[0] for p in s["period"]]
    k = int(s["period"].iloc[1])
    t = D.recent_tracks(k)
    assert set(t["name"]) == {"ALPHA"} and (t["wind"] >= 34).all()
    assert D.recent_tracks(k + 9).empty


def test_reading_when_clouds_hide_everything(D):
    k = _period(D, "2021-05-25")
    dark = zd.ZoneData.__new__(zd.ZoneData)
    dark.__dict__ = dict(D.__dict__, _ds=D._ds.copy(deep=True))
    dark._ds["observed"].values[k] = zd.NONE
    dark._ds["heatwave"].values[k][D.cells] = 100
    assert dark.reading(k).count("Clouds hid most") == 2
    assert not np.isfinite(dark.numbers(k)["hospitable"]) and dark.numbers(k)["cells"] == 0


def test_span_and_opening(D):
    assert D.span(0) == "1 to 8 January 2021"
    across = next(k for k in range(len(D.starts)) if D.starts[k].month != D.ends[k].month)
    assert D.span(across).count(" ") == 5
    assert 0 <= D.opening() < len(D.starts)


def test_balance_table_carries_every_interval(D):                                    # AC: the numbers, not only bars
    T = D.balance_table()
    assert len(T) == 7 and (T["low"] <= T["estimate"]).all() and (T["estimate"] <= T["high"]).all()


def test_balance_meta_from_the_comparison(results_root):
    from picopast import story

    b = zd.balance_meta(story.facts(results_root)["raw"]["zone"])
    assert b["strength"][0][0] < 0 < b["strength"][1][0] and b["water"][0][0] < 0 < b["water"][1][0]
    assert all(lo <= v <= hi for key in ("strength", "reach", "water") for v, lo, hi in b[key])
    assert b["share_back"][0] == pytest.approx(-100 * b["water"][1][0] / b["water"][0][0], rel=0.2)


def test_page_runs_and_moves_through_time(demo, D, monkeypatch):                      # AC: any 8 days, by date or storm
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(demo))
    at = AppTest.from_file(str(zd.Path(zd.__file__).with_name("zone_app.py")), default_timeout=60).run()
    assert not at.exception and any("DEMO MODE" in w.value for w in at.warning)
    assert at.session_state["zone_k"] == D.opening()
    at.selectbox(key="zone_storm").select("DEMO1").run()
    k = at.session_state["zone_k"]
    assert not at.exception and D.starts[k] == pd.Timestamp("2021-05-17")
    at.button(key="zone_on").click().run()
    assert at.session_state["zone_k"] == k + 1 and at.selectbox(key="zone_storm").value is None
    at.date_input(key="zone_date").set_value(dt.date(2022, 3, 3)).run()
    assert D.starts[at.session_state["zone_k"]] <= pd.Timestamp("2022-03-03") <= D.ends[at.session_state["zone_k"]]
    at.date_input(key="zone_date").set_value(dt.date(2021, 1, 1)).run()
    assert not at.exception and at.button(key="zone_back").disabled                  # nothing before the first period
    for layer in ("difference from normal", "relative index"):
        at.radio(key="zone_layer").set_value(layer).run()
        assert not at.exception, layer
    at.radio(key="zone_lead").set_value(2).run()
    at.checkbox(key="zone_heat").uncheck().run()
    at.checkbox(key="zone_cyclones").uncheck().run()
    assert not at.exception


def test_page_says_how_to_build_missing_data(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(tmp_path / "nothing"))
    at = AppTest.from_file(str(zd.Path(zd.__file__).with_name("zone_app.py")), default_timeout=60).run()
    assert not at.exception and "zone-explorer-build" in at.error[0].value


def test_recent_days_match_the_comparison():
    from picopast.habitat_compare import LAGS

    assert zd.RECENT_DAYS == 8 * LAGS
