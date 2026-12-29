"""The "coming days" view: data layer and page on the made-up set (no real data, no network).

Each test names the acceptance criterion (AC) of user story US31 (docs/review1/) where it checks one.
"""

import json

import numpy as np
import pytest

from picopast.explorer import coming_data as cd
from picopast.explorer import zone_data as zd


@pytest.fixture(scope="module")
def folders(tmp_path_factory):
    zone = zd.synthetic(tmp_path_factory.mktemp("zone"))
    return cd.synthetic(zone / "forecasts", zone), zone


@pytest.fixture(scope="module")
def F(folders):
    return cd.Forecasts(*folders)


def test_days_read_naturally():
    assert zd.days("2027-01-01", "2027-01-08") == "1 to 8 January 2027"
    assert zd.days("2026-11-25", "2026-12-02") == "25 November to 2 December 2026"
    assert zd.days("2026-12-27", "2027-01-03") == "27 December 2026 to 3 January 2027"


def test_the_newest_days_come_first_and_maps_match_their_numbers(F):
    assert [F.label(k) for k in range(4)] == ["9 to 16 January 2023", "1 to 8 January 2023", "27 to 31 December 2022", "19 to 26 December 2022"]
    sea = np.broadcast_to(cd.sea_of(F.lon), F.land.shape)
    for r in F.items:
        assert r["chance"].shape == r["usual"].shape == F.land.shape and not np.isfinite(r["chance"][F.land]).any()
        for s in cd.SEAS:
            assert np.isclose(np.nanmean(r["chance"][sea == s]), 100 * r["expected"][s], atol=0.01)


def test_the_same_days_forecast_twice_are_told_apart(folders, tmp_path):
    import shutil

    folder = tmp_path / "forecasts"
    shutil.copytree(folders[0], folder)
    kept = json.loads((folder / "scores.json").read_text())
    kept["issues"].append(kept["issues"][-1] | {"made_at_utc": "2023-01-09 08:00", "lead": 1})
    (folder / "scores.json").write_text(json.dumps(kept))
    F = cd.Forecasts(folder, folders[1])
    assert F.label(0) == "9 to 16 January 2023 (written down 9 Jan 2023)" and F.label(1) == "9 to 16 January 2023 (written down 1 Jan 2023)"


def test_the_record_and_the_table_say_what_was_scored(F):                            # AC: scored, whatever the score
    said = " ".join(F.record())
    assert "86% of the water right for the next 8 days" in said and "84%" in said and "8 October to 18 December 2022" in said
    assert not F.series and "Live" not in said
    F.series = {"scored": 3, "periods": 20, "right": {"p": 0.87, "season": 0.82}}
    assert F.record()[0] == "**Live, written down before the days began** (3 of 20 periods so far): 87% right. The season alone got 82%."
    F.series = {}
    T = F.table()
    assert T["called right"].tolist() == ["not seen yet", "not seen yet", "85%", "85%"] and "normal" in T.columns[3]


def test_the_page_shows_the_forecast_beside_what_is_normal(folders, monkeypatch):     # AC: the newest forecast, its date and its score
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_FORECASTS", str(folders[0]))
    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(folders[1]))
    at = AppTest.from_file(str(cd.Path(cd.__file__).with_name("coming_app.py")), default_timeout=60).run()
    assert not at.exception and any("DEMO MODE" in w.value for w in at.warning)
    tiles = {m.label: m.value for m in at.metric}
    assert tiles["Written down"] == "1 Jan 2023" and tiles["Called right"] == "not yet" and set(cd.SEAS) < set(tiles)
    at.radio(key="coming_second").set_value("difference from normal").run()
    at.radio(key="coming_second").set_value("what a deep network says").run()
    assert not at.exception
    at.radio(key="coming_k").set_value(2).run()                                       # days the satellite has seen since
    assert not at.exception and {m.label: m.value for m in at.metric}["Called right"] == "85%"
    assert at.radio(key="coming_second_seen").value == "what the satellite then saw"
    at.radio(key="coming_second_seen").set_value("where the forecast was wrong").run()
    assert not at.exception


def test_the_forecast_can_be_laid_beside_what_was_seen(F):
    seen = [r["seen"] is not None for r in F.items]
    assert seen == [False, False, True, True]
    r = F.items[2]
    assert set(np.unique(r["seen"][np.isfinite(r["seen"])])) == {0.0, 1.0} and not np.isfinite(r["seen"][F.land]).any()


def test_the_running_score_keeps_practice_and_live_apart(folders, tmp_path):
    F = cd.Forecasts(*folders)
    T = F.running()                                                                   # the made-up set: one period was forecast before it began and has been seen
    assert T["live"].tolist() == 9 * [False] + 2 * [True] and T["forecast"].notna().tolist() == 10 * [True] + [False]
    F.series = {"scored": 0, "periods": 20}                                           # a real series shows all of its periods from the start
    T = F.running()
    assert len(T[T["live"]]) == 20 and T["start"].iloc[-1] == "2027-06-02" and T[T["live"]]["forecast"].isna().all() and T["start"].is_monotonic_increasing


def test_the_deep_network_stands_beside_the_forecast(F):
    for r in F.items:
        assert r["network"].shape == r["chance"].shape and (np.isfinite(r["network"]) == np.isfinite(r["chance"])).all() and not np.allclose(r["network"], r["chance"], equal_nan=True)
    T, table = F.running(), F.table()
    assert T["network"].notna().tolist() == 10 * [True] + [False] and np.allclose((T["network"] - T["forecast"])[:9], 1)
    assert np.isclose(T["network"].iloc[9], 87) and table["a deep network"].tolist() == ["", "", "87%", "87%"]
    assert "87.3% and 87.3% right, this forecast 86.0% and 86.0%" in F.record()[-1] and "June 2027" in F.record()[-1]


def test_the_page_works_without_a_deep_network(folders, tmp_path, monkeypatch):
    import shutil

    from streamlit.testing.v1 import AppTest

    folder = tmp_path / "forecasts"
    shutil.copytree(folders[0], folder)
    kept = json.loads((folder / "network/scores.json").read_text())
    kept["issues"] = [r for r in kept["issues"] if r["start"] < "2023"]               # the network's part of the job failed once: the forecast goes out without it
    (folder / "network/scores.json").write_text(json.dumps(kept))
    F = cd.Forecasts(folder, folders[1])
    assert [r["network"] is None for r in F.items] == [True, True, False, False]
    shutil.rmtree(folder / "network")
    F = cd.Forecasts(folder, folders[1])
    assert F.beside is None and F.running()["network"].isna().all() and "a deep network" not in F.table() and "network" not in " ".join(F.record())
    monkeypatch.setenv("PICOPAST_FORECASTS", str(folder))
    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(folders[1]))
    at = AppTest.from_file(str(cd.Path(cd.__file__).with_name("coming_app.py")), default_timeout=60).run()
    assert not at.exception and "what a deep network says" not in at.radio(key="coming_second").options


def test_the_page_says_how_to_make_a_forecast(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("PICOPAST_FORECASTS", str(tmp_path / "nothing"))
    at = AppTest.from_file(str(cd.Path(cd.__file__).with_name("coming_app.py")), default_timeout=60).run()
    assert not at.exception and "forecast-now --fetch" in at.error[0].value


def test_a_long_series_is_picked_from_a_list(folders, tmp_path, monkeypatch):
    import shutil

    from streamlit.testing.v1 import AppTest

    folder = tmp_path / "forecasts"
    shutil.copytree(folders[0], folder)
    kept = json.loads((folder / "scores.json").read_text())
    (folder / "scores.json").write_text(json.dumps(kept | {"issues": kept["issues"] * 2}))
    monkeypatch.setenv("PICOPAST_FORECASTS", str(folder))
    monkeypatch.setenv("PICOPAST_ZONE_DATA", str(folders[1]))
    at = AppTest.from_file(str(cd.Path(cd.__file__).with_name("coming_app.py")), default_timeout=60).run()
    at.selectbox(key="coming_k").set_value(5).run()
    assert not at.exception and {m.label: m.value for m in at.metric}["Called right"] == "85%"
