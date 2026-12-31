"""The second program: it stays on its own, its building blocks agree with ours on made-up data, and its results with the published ones."""

import ast
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from picopast import mhw, moving_normal, moving_normal_report, second_look, storms, story

FOLDER = Path(__file__).parent.parent / "scripts/second_program"
ALLOWED = {"json", "sys", "pathlib", "concurrent", "numpy", "pandas", "xarray", "lightgbm", "balance", "forecast", "extremes", "record"}                # the last four: its own files


def part(name):
    sys.path.insert(0, str(FOLDER))
    try:
        spec = importlib.util.spec_from_file_location(f"second_{name}", FOLDER / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(FOLDER))
        for used in ("balance", "forecast"):
            sys.modules.pop(used, None)
    return module


def test_it_shares_no_code_with_the_package():
    files = sorted(FOLDER.glob("*.py"))
    assert [f.stem for f in files] == ["balance", "extremes", "forecast", "network", "old_refuges", "record", "ships", "stress"]
    for f in files:
        for node in ast.walk(ast.parse(f.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
            assert {n.split(".")[0] for n in names} <= ALLOWED, f"{f.name} imports {names}"


def test_both_find_the_same_heatwaves_in_made_up_seas():
    """Thirty-six years of weather that remembers yesterday, over a season, in six cells."""
    days = pd.date_range("1991-01-01", "2026-12-31")
    rng = np.random.default_rng(3)
    x = np.zeros((len(days), 6))
    for i in range(1, len(days)):
        x[i] = 0.93 * x[i - 1] + rng.normal(0, 0.3, 6)
    t = (28 + 2 * np.sin(2 * np.pi * days.dayofyear.to_numpy() / 365.25)[:, None] + x).astype("float32")
    B = part("balance")
    limit, number = B.warm_limit(days, t)
    theirs = B.spells(t > limit[number - 1])
    _, thresh = mhw.climatology(t, days)
    ours = mhw.heatwave_days(t, days, thresh)
    assert 0.03 < ours.mean() < 0.2
    assert (ours == theirs).mean() > 0.998
    np.testing.assert_allclose(limit, thresh, atol=0.03)


def test_both_take_the_same_trend_out():
    """Four cells that warm by 0, 0.1, 0.2 and 0.4 °C per decade, with seasons and weather."""
    days = pd.date_range("1982-01-01", "2026-09-30")
    rng, rate = np.random.default_rng(6), np.array([0, 0.1, 0.2, 0.4])
    decades = (days - days[0]).days.to_numpy() / 3652.5
    season = 2 * np.sin(2 * np.pi * days.dayofyear.to_numpy() / 365.25)[:, None]
    t = (28 + season + decades[:, None] * rate + rng.normal(0, 0.5, (len(days), 4))).astype("float32")
    late, flat, warming = part("balance").without_the_trend(days, t.copy())
    np.testing.assert_allclose(warming, rate, atol=0.02)
    np.testing.assert_allclose(warming, moving_normal.flags(t, days)["slope"], atol=0.002)
    assert late[0] == pd.Timestamp("1991-01-01") and len(late) == len(flat)
    left = np.polyfit((late - late[0]).days.to_numpy() / 3652.5, flat - season[-len(late):], 1)[0]
    np.testing.assert_allclose(left, 0, atol=0.03)


def test_spells_need_five_days_and_bridge_two():
    B = part("balance")
    hot = np.array([1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1], bool)[:, None]
    want = np.array([0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1], bool)[:, None]
    np.testing.assert_array_equal(B.spells(hot), want)
    np.testing.assert_array_equal(mhw.event_days(hot), want)


def test_both_measure_the_same_distances():
    B, rng = part("balance"), np.random.default_rng(4)
    a, b, c, d = rng.uniform(0, 25, 200), rng.uniform(50, 100, 200), rng.uniform(0, 25, 200), rng.uniform(50, 100, 200)
    np.testing.assert_allclose(B.km(a, b, c, d), storms.haversine_km(a, b, c, d), rtol=1e-3)


@pytest.mark.parametrize("name, call", [("stress", "offshore"), ("ships", "far_from_land"), ("record", "far_from_land")])
def test_the_coast_is_25_km_wide(name, call):
    water = np.ones((600, 1200), bool)
    water[300, 600] = False
    lat = 25 - (np.arange(600) + 0.5) * 25 / 600
    f = getattr(part(name), call)
    sea = f(water, lat) if name == "ships" else f(water)
    i, j = np.nonzero(~sea)
    away = np.hypot((i - 300) * 25 / 600, (j - 600) * 25 / 600 * np.cos(np.radians(12.5))) * 111.195
    assert 22 < away.max() < 25.5 and 80 < len(i) < 110                          # a disc of 25 km holds about 93 pixels


def test_neighbours_are_averaged_without_the_clouds():
    F, rng = part("forecast"), np.random.default_rng(5)
    m = rng.normal(size=(2, 9, 11)).astype("float32")
    m[rng.random(m.shape) < 0.3] = np.nan
    for half in (1, 3):
        got = F.mean_around(m, half)
        for k, i, j in ((0, 0, 0), (1, 4, 5), (0, 8, 10), (1, 2, 9)):
            want = np.nanmean(m[k, max(i - half, 0):i + half + 1, max(j - half, 0):j + half + 1])
            np.testing.assert_allclose(got[k, i, j], want, rtol=1e-4)


def test_the_network_is_scored_where_the_satellite_saw(tmp_path, monkeypatch, capsys):
    """Made-up chances for made-up water: the scores can be counted by hand, and a missing chance stops the program."""
    N, rng = part("network"), np.random.default_rng(8)
    year, slot = np.repeat(np.arange(2012, 2022), 46), np.tile(np.arange(46), 10)
    zone = (rng.random((460, 5)) < 0.7).astype("float32")
    zone[rng.random(zone.shape) < 0.2] = np.nan
    monkeypatch.setattr(N, "truth", lambda root: {"year": year, "slot": slot, "base": year < 2020, "zone": zone, "study": np.arange(5)})
    y, p = zone[year >= 2020], rng.random((92, 5)).astype("float32")
    folder = tmp_path / "data/interim/accuracy/deep"
    folder.mkdir(parents=True)
    np.savez(folder / "final_h1.npz", chance=p, network="made up")
    N.main(tmp_path, 1)
    out, seen = json.loads(capsys.readouterr().out), np.isfinite(y)
    assert out["cells scored"] == seen.sum() and out["periods"] == 92 and out["network"] == "made up"
    np.testing.assert_allclose(out["chances"]["brier"], ((p - y)[seen] ** 2).mean(), atol=1e-6)
    np.testing.assert_allclose(out["chances"]["right"], 100 * ((p >= 0.5) == (y == 1))[seen].mean(), atol=1e-4)
    assert out["chances"]["brier"] > out["season"]["brier"] and out["skill over season"][2] < 0
    p[np.nonzero(seen)[0][0], np.nonzero(seen)[1][0]] = np.nan
    np.savez(folder / "final_h1.npz", chance=p, network="made up")
    with pytest.raises(SystemExit, match="no chance"):
        N.main(tmp_path, 1)


def test_nothing_is_said_where_it_has_not_been_run(tmp_path):
    assert second_look.load(tmp_path) is None
    (tmp_path / "balance.json").write_text("{}")
    assert second_look.load(tmp_path) is None


def test_the_documents_get_both_shares_or_nothing(tmp_path):
    assert second_look.told(tmp_path) is None
    for name in ("forecast_1", "forecast_2", "ships", "stress"):
        (tmp_path / f"{name}.json").write_text("{}")
    (tmp_path / "balance.json").write_text(json.dumps({"Q4 share given back": [15.4, 4.4, 32.5]}))
    assert second_look.told(tmp_path) is None                                       # the record from the raw files is missing
    (tmp_path / "balance_own_record.json").write_text(json.dumps({"Q4 share given back": [16.51, 5.02, 34.3]}))
    (tmp_path / "record.json").write_text(json.dumps({"correlation with the first record": 0.9977}))
    assert second_look.told(tmp_path) == {"same": "15% [4–32%]", "own": "17% [5–34%]", "alike": "0.998"}


def test_words():
    assert second_look.worded([-15.13, -17.4, -12.07], 1, True) == "−15.1 [−17.4, −12.1]"
    assert second_look.worded([88.1], 1, False) == "88.1"


@pytest.mark.skipif(second_look.load() is None or not (story.ROOT / "habitat/comparison.json").exists(), reason="needs the results of both programs")
def test_the_two_programs_agree():
    second, flat, deep = second_look.load(), moving_normal_report.load(), second_look.final_test()
    rows = second_look.compare(second, story.facts()["raw"], flat, deep)
    assert len(rows) == 23 + 5 * ("balance_flat" in second and bool(flat)) + 6 * ("network_2" in second and bool(deep))
    for r in rows:
        if len(r["first"]) == 3:
            assert second_look.apart(r) < 0.05, r["what"]                         # the estimates: within a twentieth of the published interval
        else:
            close = 0.001 if "Brier" in r["what"] else 0.01 if "Warming" in r["what"] else 0.15
            assert abs(r["first"][0] - r["second"][0]) < close, r["what"]


def test_the_page_follows_the_results(tmp_path, monkeypatch):
    """With an own record the page says what came out, whatever it is; without one it leaves the part out."""
    second = second_look.load()
    if second is None or not (story.ROOT / "habitat/comparison.json").exists():
        pytest.skip("needs the results of both programs")
    second = json.loads(json.dumps(second))
    monkeypatch.setattr(second_look, "REPORT", tmp_path / "page.md")
    second["balance"]["Q1 heatwaves take"][0] = -9.9
    page = second_look.report(second).read_text()
    assert "Hospitable water in heatwaves, points" in page.split("furthest apart in")[1].split(":")[0] and "−9.9" in page
    assert ("network.py" in page) == ("network_1" in second and second_look.final_test() is not None)
    if "network_1" in second:
        assert "They are the same." in page
        second["network_1"]["chances"]["brier"] += 0.001
        assert "They are the same." not in second_look.report(second).read_text()
    second.pop("network_1", None)
    assert "deep network" not in second_look.report(second).read_text() and "seven short programs" in (tmp_path / "page.md").read_text()
    second.pop("balance_own_record", None)
    second.pop("extremes_own_record", None)
    assert "own record" not in second_look.report(second).read_text().split("## The programs")[0]


def test_the_later_results_agree_too():
    """Parts N, O, S and T on the same record: every estimate within a tenth of the width of its published interval, and the same refuges."""
    second, published = second_look.load(), second_look.newer()
    if second is None or "extremes" not in second or published is None:
        pytest.skip("not run on this computer")
    mine = second["extremes"]
    for name, (mid, lo, hi) in published["results"].items():
        assert abs(mine[name][0] - mid) < 0.1 * (hi - lo), name
    ours = {tuple(x) for x in published["squares"]}
    assert len(ours & {tuple(x) for x in mine["squares"]}) >= 0.95 * len(ours)


def test_the_old_refuges_agree_too():
    """Part W: every estimate within a tenth of the width of its published interval."""
    import json

    second = second_look.load()
    if second is None or "old_refuges" not in second or not second_look.OLD.exists():
        pytest.skip("not run on this computer")
    ours, theirs = json.loads(second_look.OLD.read_text())["tests"], second["old_refuges"]
    for name, t in ours.items():
        found = next(v for k, v in theirs.items() if k.startswith(name))
        assert abs(found[0] - t["estimate"]) < 0.1 * (t["hi"] - t["lo"]), name


def test_its_step_between_heatwave_and_normal_water_agrees_with_ours():
    from picopast import event_size

    rng, n = np.random.default_rng(2), 4000
    f = pd.DataFrame({"y": rng.integers(0, 15, n), "k": rng.integers(0, 3, n), "g": rng.integers(0, 2, n), "area": rng.random(n), "v": rng.random(n)})
    theirs = part("extremes")
    t = theirs.tally(f, "v", "k", "g", 3)
    W = np.ones((1, 15))
    s, w = (np.moveaxis(t[..., i], 1, 2) for i in (1, 0))
    assert theirs.pooled(*theirs.step(t, W))[0] == pytest.approx(event_size.between(s, w, W, 1, 0)[0])
