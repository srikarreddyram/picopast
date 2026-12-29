"""The comparison with deep networks (docs/accuracy_preregistration.md, Part L). What needs PyTorch is in ``networks_alone.py``."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from picopast import forecast_deep as D
from picopast import forecast_deep_report as R
from picopast import habitat_forecast as F


@pytest.mark.skipif(importlib.util.find_spec("torch") is None, reason="needs PyTorch: the project's `deep` extra")
def test_the_networks_in_a_process_of_their_own():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(Path(__file__).with_name("networks_alone.py"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]


def test_inputs_are_those_of_the_published_model_without_the_neighbour_means():
    history, everything = D.inputs_of("unet", "history"), D.inputs_of("unet", "all")
    assert set(everything) == set(F.columns()) - set(D.NEIGHBOURS)
    assert set(history) == set(F.columns(F.HISTORY)) - set(D.NEIGHBOURS)
    assert "last_anom" not in D.inputs_of("lstm", "history") and set(D.LAGS) <= set(D.inputs_of("lstm", "history"))


def test_years_aside_are_different_and_spread():
    assert D.aside(np.repeat([2012, 2013, 2016, 2017, 2018, 2019], 3), 3) == [2012, 2016, 2019]
    assert len(set(D.aside(range(2012, 2020), 5))) == 5


def test_choice_is_the_lowest_error_against_the_published_settings():
    present = {f"{h}|{p}|present settings": {"sse": 10.0, "right": 80.0, "n": 100} for h in (1, 2) for p in ("a", "b")}
    done = {f"{h}|{p}|{n}": {"sse": e, "right": 81.0, "n": 100} for h in (1, 2) for p in ("a", "b") for n, e in (("good", 9.0), ("bad", 11.0))}
    done["2|b|good"]["sse"] = 10.5
    r = D.table(done, present)
    assert [x["name"] for x in r] == ["good", "bad"]
    assert r[0]["h1"]["ratio"] == pytest.approx(0.9) and r[0]["h2"]["parts_better"] == 1 and r[0]["h2"]["parts"] == 2
    assert r[0]["score"] == pytest.approx((0.9 + 19.5 / 20) / 2)


def test_verdict_follows_the_interval():
    assert D.verdict({"lo": 0.001, "hi": 0.03}) == "better"
    assert D.verdict({"lo": -0.02, "hi": -0.001}) == "worse"
    assert D.verdict({"lo": -0.01, "hi": 0.01}) == "no clear difference"


def test_scores_leave_out_what_no_satellite_saw():
    s = D.scores(np.array([[0.9, 0.2, 0.6]]), np.array([[1.0, np.nan, 0.0]]))
    assert s == {"sse": pytest.approx(0.01 + 0.36), "right": 1.0, "n": 2}


@pytest.mark.parametrize("lead", F.LEADS)
def test_maps_hold_the_published_models_numbers_and_never_the_future(lead):
    from test_habitat_forecast import VARS, _inputs

    d = _inputs()
    t = np.flatnonzero(d["starts"] >= F.TEST_FROM)[40:43]
    m, r = D.maps(d, lead, t, None), F.rows(d, lead, t, None, need_truth=False)
    i = np.searchsorted(t, r["target"])
    np.testing.assert_array_equal(m["x"][i, :len(r["names"]), r["cell"]], r["X"])
    np.testing.assert_array_equal(m["truth"][i, r["cell"]], r["y"])
    earlier = D.maps(d, lead, t - 2, None)                    # what was "now" two periods ago is the lag of two
    now, lag = m["names"].index("anom_k"), m["names"].index("anom_k2")
    np.testing.assert_allclose(m["x"][:, lag], earlier["x"][:, now], atol=1e-5)
    e = {**d, **{v: d[v].copy() for v in VARS}}
    for v in VARS:
        e[v][t[0] - lead + 1:] += 7.0
    np.testing.assert_array_equal(D.maps(e, lead, t[:1], None)["x"], D.maps(d, lead, t[:1], None)["x"])


def _result(first: float, second: float, half: float = 0.01) -> dict:
    """A made-up outcome: the network's Brier skill over the published model at the two leads, with intervals of this half width."""
    def ci(x, w=half):
        return {"estimate": x, "lo": x - w, "hi": x + w, "p": 0.5}

    def lead(x):
        over = {"brier_skill": ci(x), "right_gain": ci(x / 5, 0.002)}
        level = {k: {"right": ci(0.88), "brier": ci(0.084)} for k in R.MODELS}
        part = {"cells": 1000, "level": level, "network_over": {k: over for k in ("published", "climatology", "persistence")}, "both_over_published": over}
        return {"cells": 1000, "passes": [20, 31, 25, 22, 40], **{w: part for w in R.WHERE}, "verdict": D.verdict(over["brier_skill"])}
    choice = [{"name": n, "score": 0.98 + 0.01 * i, **{h: {"brier": 0.083, "right": 0.88, "ratio": 0.98 + 0.01 * i, "parts_better": 3, "parts": 4, "present_brier": 0.0825,
                                                          "present_right": 0.88} for h in ("h1", "h2")}} for i, n in enumerate(["U-Net", *[c for c in D.CANDIDATES if c != "U-Net"]])]
    own = {"brier": {"trees": 0.0825, "best": 0.081, "twin": 0.0815, "control": 0.0821}, "ratio": {"trees": 1.0, "best": 0.982, "twin": 0.988, "control": 0.995}, "reached": 0.27, "behind_in": 4, "parts": 4,
           "reading": "the map"}
    return {"choice": choice, "final": {"best": "U-Net", "h1": lead(first), "h2": lead(second)}, "weights": {c: 100_000 for c in D.CANDIDATES}, "control": {"h1": own, "h2": own}}


@pytest.mark.parametrize("first, second, said, follows", [
    (0.02, 0.025, ("is **better** than the published model for the next 8 days", "is **better** than the published model for days 9 to 16", "was right"), "The next version of the forecast should use the network"),
    (0.02, 0.001, ("is **better**", "shows **no clear difference**", "was right"), "there is one at only one of them"),
    (0.05, 0.04, ("is **better**", "was wrong"), "The next version of the forecast should use the network"),
    (-0.03, -0.02, ("is **worse** than the published model for the next 8 days", "was right"), "Seeing the whole map does not help here")])
def test_the_page_says_what_came_out(first, second, said, follows, tmp_path, monkeypatch):
    res = _result(first, second)
    text = "\n".join(R.lines(res))
    assert all(s in text for s in said) and follows in text and "nan" not in text and "a Brier score 2.0% lower than that of the published settings" in text
    assert text.count("stay as they are, as the rule says") == 1 and "20, 31, 25, 22 and 40" in text
    monkeypatch.setattr(R, "PAGE", tmp_path / "page.md")
    monkeypatch.setattr(R, "_save", lambda fig, name: tmp_path / name)
    assert R.report(res).read_text().startswith("# Would a deep network")


def _control(errors: dict[str, list[float]]) -> dict:
    """The reading of L7 for made-up errors in four parts; the same at both leads."""
    parts = [f"{h}|{p}" for h in F.LEADS for p in "abcd"]
    def told(who, name):
        return {f"{p}|{name}": {"sse": errors[who][i % 4], "right": 80.0, "n": 100} for i, p in enumerate(parts)}
    r = D.control(told("best", "U-Net") | told("twin", D.TWIN), told("control", "own cell only"), told("trees", "present settings"), "U-Net")
    assert r["h1"] == r["h2"]
    return r["h2"]


def test_the_control_is_read_as_its_rule_says():
    trees, best, twin = [10.0] * 4, [9.6, 9.5, 9.6, 9.5], [9.7] * 4
    r = _control({"trees": trees, "best": best, "twin": twin, "control": [9.9, 9.9, 9.8, 9.8]})
    assert r["reading"] == "the map" and r["reached"] == pytest.approx(0.6 / 1.8) and r["behind_in"] == 4 and r["ratio"]["control"] == pytest.approx(39.4 / 40) and r["brier"]["trees"] == pytest.approx(0.1)
    assert _control({"trees": trees, "best": best, "twin": twin, "control": [9.7, 9.6, 9.7, 9.6]})["reading"] == "not the map"
    assert _control({"trees": trees, "best": best, "twin": twin, "control": [9.5, 10.1, 9.9, 9.9]})["reading"] == "not settled"                 # less than half, but ahead in one part
    r = _control({"trees": trees, "best": [10.1] * 4, "twin": twin, "control": [9.9] * 4})
    assert r["reading"] == "no gain to explain" and r["reached"] is None
    assert "own cell only" not in D.CANDIDATES and D.KINDS["own cell only"][2] == "history"


def test_the_control_gets_what_the_trees_get():
    assert D.inputs_of("cell", "history") == F.columns(F.HISTORY) and set(D.NEIGHBOURS) <= set(D.SEEN)


def test_the_page_says_how_the_control_was_read():
    res = _result(0.02, 0.025)
    assert "reaches 27% of the best network's gain over the trees for the next 8 days and 27% for days 9 to 16" in (text := "\n".join(R.lines(res)))
    assert "At both leads most of the gain comes from seeing the map." in text and "| **own cell only** | 0.0821 | −0.5% | 0.0821 | −0.5% |" in text
    res["control"]["h1"] = res["control"]["h1"] | {"reached": -0.1, "reading": "not settled"}
    text = "\n".join(R.lines(res))
    assert "reaches nothing of the best network's gain" in text and "For the next 8 days, the parts of 2012–2019 disagree" in text and "close to the half" not in text
    res["control"]["h2"] = res["control"]["h2"] | {"reached": 0.48}
    said = "For days 9 to 16 this is close to the half at which the rule draws its line: there about half of the gain comes from seeing the map and half from the way networks learn."
    assert "\n".join(R.lines(res)).count(said) == 2


def test_the_years_add_up_and_one_good_year_is_told_apart_from_seven():
    rng = np.random.default_rng(0)
    year = np.repeat(np.arange(2020, 2027), 4000)
    y = (rng.random(year.size) < 0.5).astype(float)
    trees = np.where(y == 1, 0.6, 0.4)
    everywhere = D.each_year(year, y, np.where(y == 1, 0.65, 0.35), trees)
    assert everywhere["better_in"] == 7 and everywhere["whole_years"]["lo"] > 0
    assert everywhere["whole_years"]["estimate"] == pytest.approx(1 - 0.35 ** 2 / 0.4 ** 2) and [r["cells"] for r in everywhere["years"]] == [4000] * 7
    one = D.each_year(year, y, np.where(year == 2024, np.where(y == 1, 0.9, 0.1), np.where(y == 1, 0.59, 0.41)), trees)
    assert one["better_in"] == 1 and one["whole_years"]["estimate"] > 0 > one["whole_years"]["lo"]                          # one year carries it: the interval says so


def test_the_page_shows_the_years_only_where_they_were_looked_at():
    res = _result(0.02, 0.025)
    assert "Does one year carry the gain?" not in "\n".join(R.lines(res))
    part = {"years": [{"year": 2020, "cells": 5000, "network": 0.081, "published": 0.090}, {"year": 2021, "cells": 4000, "network": 0.085, "published": 0.084}], "better_in": 1,
            "whole_years": {"estimate": 0.02, "lo": -0.01, "hi": 0.05}}
    text = "\n".join(R.lines(res | {"years": {"h1": part, "h2": part}}))
    assert "the lower Brier score in 1 of 2 years for the next 8 days and in 1 of 2 for days 9 to 16" in text and "| 2020 | 5,000 | 0.0900 | 0.0810 | −10.0% |" in text


def test_a_test_with_another_network_than_the_chosen_one_stops_the_page():
    res = _result(0.0, 0.0)
    res["final"]["best"] = "ConvLSTM"
    with pytest.raises(ValueError, match="ConvLSTM"):
        R.lines(res)
