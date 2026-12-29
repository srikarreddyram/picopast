"""The comparison with deep networks (docs/accuracy_preregistration.md, Part L). What needs PyTorch is in ``networks_alone.py``."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from picopast import forecast_deep as D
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
