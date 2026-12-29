"""The tests of the comparison with deep networks that need PyTorch. ``test_forecast_deep.py`` runs them in a process of their own, because on a Mac
PyTorch and LightGBM crash or hang when they share one. By hand: ``pytest tests/networks_alone.py``."""

import json
import subprocess
import sys
from datetime import date

import numpy as np
import pandas as pd
import pytest
import torch
import xarray as xr

from picopast import forecast_beside as B
from picopast import forecast_deep as D
from picopast import forecast_now as N20
from picopast import habitat_forecast as F
from picopast import networks as N


def cells(h=20, w=24):
    c = np.zeros((h, w), bool)
    c[3:17, 2:20] = True
    return c


def made_up(periods=24, seed=0, lead_signal=True):
    """Maps in which tomorrow's truth is today's sign, so that a network has something to learn."""
    rng = np.random.default_rng(seed)
    n = int(cells().sum())
    names = [*F.columns(), *D.LAGS]
    x = rng.normal(size=(periods, len(names), n)).astype(np.float32)
    truth = (x[:, names.index("anom_k")] > 0).astype(np.float32) if lead_signal else (rng.random((periods, n)) > 0.5).astype(np.float32)
    x[:, names.index("anom_k")][rng.random((periods, n)) < 0.1] = np.nan
    truth[rng.random((periods, n)) < 0.2] = np.nan
    return {"x": x, "names": names, "truth": truth, "year": np.repeat(np.arange(2012, 2012 + periods // 4), 4), "target": np.arange(periods)}


@pytest.mark.parametrize("shape", [(100, 200), (20, 24), (17, 31)])
def test_every_network_gives_one_map_of_the_size_it_was_given(shape):
    names = ["anom_k", "anom_k1", "F_target", "anom_k2", "anom_k3", "anom_k there", "anom_k1 there", "anom_k2 there", "anom_k3 there", "sea there"]
    for kind in ("unet", "lstm", "plain"):
        net = D.make(kind, 16, names)
        assert net(torch.zeros(2, len(names), *shape)).shape == (2, *shape)
        assert N.size(net) > 1000


def test_the_control_sees_its_own_cell_and_nothing_of_the_map():
    """One cell changes: the control changes its answer there and nowhere else, the plain network also around it."""
    names = ["anom_k", "F_target", "sea there"]
    x = torch.randn(1, 3, 20, 24)
    y = x.clone()
    y[0, 0, 10, 12] += 3
    for kind, filters, reach in (("cell", 96, 0), ("plain", 32, 5)):
        net = D.make(kind, filters, names).eval()
        if kind == "plain":                                                                  # without its normalisation, which reads the whole map
            for m in net.modules():
                if isinstance(m, torch.nn.GroupNorm):
                    m.forward = lambda z: z
        with torch.no_grad():
            changed = (net(x) - net(y)).abs()[0] > 1e-6
        rows, columns = torch.nonzero(changed, as_tuple=True)
        assert changed[10, 12] and int((rows - 10).abs().max()) == int((columns - 12).abs().max()) == reach
    cell, plain = (N.size(D.make(k, f, names)) for k, f in (("cell", 96), ("plain", 32)))
    assert 0.9 < cell / plain < 1.1                                                          # as many weights


def test_the_lstm_reads_the_oldest_period_first_and_keeps_the_rest_as_fixed_maps():
    names = ["anom_k", "F_target", "anom_k1", "anom_k2", "anom_k3", "anom_k there", "anom_k1 there", "anom_k2 there", "anom_k3 there", "sea there"]
    assert D.steps_of(names) == [[4, 8], [3, 7], [2, 6], [0, 5]]
    assert D.make("lstm", 16, names).fixed == [1, 9]


def test_maps_go_back_to_where_they_came_from():
    c, x = cells(), torch.arange(2 * 3 * int(cells().sum()), dtype=torch.float32).reshape(2, 3, -1)
    g = D.on_grid(x, c)
    iy, ix = np.nonzero(c)
    assert torch.equal(g[:, :, iy, ix], x)
    assert float(g[:, :, ~torch.as_tensor(c)].abs().sum()) == 0


def test_a_hidden_rectangle_takes_only_what_the_satellite_saw():
    names = ["anom_k", "F_target", "last_age", "anom_k there", "sea there"]
    g = D.hide(torch.ones(200, len(names), 20, 24), names, np.random.default_rng(0))
    assert (g[:, [1, 4]] == 1).all()
    lost = (g[:, 0] == 0).flatten(1).sum(1)
    assert torch.equal(g[:, 0], g[:, 3]) and torch.equal(g[:, 0], g[:, 2])
    assert 70 < int((lost > 0).sum()) < 130 and int(lost.max()) <= 10 * 12


def test_a_network_learns_never_sees_the_year_aside_and_stops_on_it():
    m, c = made_up(), cells()
    use = D.inputs_of("unet", "history")
    s = D.Scale(m["x"], m["names"], use)
    x = torch.as_tensor(s(m["x"]))
    learn, stop = np.flatnonzero(m["year"] != 2017), np.flatnonzero(m["year"] == 2017)
    net, at = D.fit("plain", 16, s.names, x, m["truth"], learn, stop, c, 0)
    p = D.predict(net, x[torch.as_tensor(stop)], c)
    seen = np.isfinite(m["truth"][stop])
    assert 1 <= at <= D.PASSES and ((p >= 0.5) == (m["truth"][stop] == 1))[seen].mean() > 0.8
    with pytest.raises(AssertionError):
        D.fit("plain", 16, s.names, x, m["truth"], learn, learn[:4], c, 0)


def test_scale_uses_the_training_years_only_and_marks_the_gaps():
    m = made_up()
    learn = m["year"] < 2016
    use = D.inputs_of("unet", "history")
    s = D.Scale(m["x"][learn], m["names"], use)
    z = s(m["x"])
    j, a = m["names"].index("F_target"), s.names.index("F_target")
    want = (m["x"][:, j] - m["x"][learn, j].mean()) / m["x"][learn, j].std()
    np.testing.assert_allclose(z[:, a], want, atol=1e-4)
    gap = np.isnan(m["x"][:, m["names"].index("anom_k")])
    assert (z[:, s.names.index("anom_k")][gap] == 0).all()
    np.testing.assert_array_equal(z[:, s.names.index("anom_k there")], ~gap)
    assert "F_target there" not in s.names and s.names[-1] == "sea there"
    assert np.isfinite(z).all()


def test_the_final_test_scores_both_models_on_the_same_cells(tmp_path, monkeypatch):
    """The whole final test on a made-up sea, with a small "published" model whose published score it has to find again."""
    from test_habitat_forecast import _inputs

    d, lead = _inputs(), 1
    te = F.testing(d, lead)
    np.savez(tmp_path / "test.npz", X=te["X"], y=te["y"])
    code = ("import sys, json, numpy as np, lightgbm as lgb; t = sys.argv[1]; q = np.load(t + '/test.npz')\n"
            "m = lgb.train({'objective': 'binary', 'verbosity': -1, 'num_leaves': 7}, lgb.Dataset(q['X'], q['y']), 10); m.save_model(t + '/zone_model_h1.txt')\n"
            "json.dump({'levels': {'full model': {'brier': {'estimate': float(np.mean((m.predict(q['X']) - q['y']) ** 2))}}}}, open(t + '/forecast_h1.json', 'w'))")
    subprocess.run([sys.executable, "-c", code, str(tmp_path)], check=True)
    monkeypatch.setattr(D.H, "OUT", tmp_path)
    for name, value in (("FINAL_MEMBERS", 2), ("PASSES", 2), ("OUT", tmp_path)):
        monkeypatch.setattr(D, name, value)
    monkeypatch.setattr(D, "device", lambda: torch.device("cpu"))
    r = D.final_lead(d, lead, "plain network")
    known = json.loads((tmp_path / "forecast_h1.json").read_text())
    everywhere = r["everywhere"]
    assert r["cells"] == everywhere["cells"] == len(te["y"]) > r["in heatwaves"]["cells"] and len(r["passes"]) == 2
    assert everywhere["level"]["published"]["brier"]["estimate"] == pytest.approx(known["levels"]["full model"]["brier"]["estimate"])
    skill = everywhere["network_over"]["published"]["brier_skill"]
    assert skill["estimate"] == pytest.approx(1 - everywhere["level"]["network"]["brier"]["estimate"] / everywhere["level"]["published"]["brier"]["estimate"])
    assert r["verdict"] == D.verdict(skill) and skill["lo"] <= skill["estimate"] <= skill["hi"]
    new = D.test_maps(d, lead)                                                               # the stored networks give the same chances again
    np.testing.assert_allclose(D.stored(tmp_path / "networks_h1.pt", new["x"], new["names"], d["cells"]), np.load(tmp_path / "final_h1.npz")["chance"], atol=1e-6)
    turned = list(range(len(new["names"])))[::-1]                                            # inputs are found by name, not by place
    np.testing.assert_allclose(D.stored(tmp_path / "networks_h1.pt", new["x"][:, turned], [new["names"][i] for i in turned], d["cells"]), np.load(tmp_path / "final_h1.npz")["chance"], atol=1e-6)
    monkeypatch.setattr(D, "average", None)                                                  # trained once: from here on the stored chances are used
    assert D.final_lead(d, lead, "plain network") == r
    with pytest.raises(SystemExit, match="holds plain network"):
        D.final_lead(d, lead, "U-Net")
    known["levels"]["full model"]["brier"]["estimate"] += 0.001                              # another model than the published one is noticed
    (tmp_path / "forecast_h1.json").write_text(json.dumps(known))
    with pytest.raises(AssertionError, match="published score"):
        D.final_lead(d, lead, "plain network")


# ---------------------------------------------------------------- the live forecast beside the published one (forecast_beside)

@pytest.fixture
def live(tmp_path, monkeypatch):
    """A small sea up to January 2027, two tiny networks per lead stored as the final test stores them, and what was known on 26 December 2026."""
    from test_forecast_now import _sea, _upto

    d = _sea()
    for name, value in (("PASSES", 2), ("OUT", tmp_path)):
        monkeypatch.setattr(D, name, value)
    monkeypatch.setattr(D, "device", lambda: torch.device("cpu"))
    monkeypatch.setattr(N20, "ISSUES", tmp_path / "forecasts")
    for h in F.LEADS:
        m = D.training_maps(d, h)
        D.average("plain network", m, np.unique(m["year"]), m["x"][:1], d["cells"], 2, keep=tmp_path / f"networks_h{h}.pt")
    return d, _upto(d, "2026-12-19"), tmp_path


def test_a_live_network_forecast_knows_nothing_after_its_last_day(live):
    d, known, _ = live
    k = int(d["starts"].get_loc(pd.Timestamp("2026-12-19")))
    for h in F.LEADS:
        assert np.isfinite(d["index"][k + h]).any() and not np.isfinite(known["index"][k + h]).any()
        a, b = B.chances(d, h, [k + h]), B.chances(known, h, k + h)
        assert np.array_equal(a, b) and np.isfinite(a).all() and a.shape == (1, d["cells"].sum()) and 0 <= a.min() < a.max() <= 1
    assert "lightgbm" not in sys.modules


def test_the_network_writes_its_forecast_once_and_never_late(live):
    d, known, folder = live
    times = d["starts"][d["starts"] <= "2026-12-19"]
    quick = np.arange(len(times)) == len(times) - 1
    assert B.issue(known, times, quick, today=date(2027, 1, 1)) is None and not (folder / "forecasts").exists()                       # its days 9 to 16 have begun
    path = B.issue(known, times, quick, today=date(2026, 12, 31))
    assert path == folder / "forecasts" / "network" / "forecast_from_2026-12-26.nc"
    with xr.open_dataset(path) as ds:
        assert [str(v)[:10] for v in ds["start"].values] == ["2026-12-27", "2027-01-01"] and [str(v)[:10] for v in ds["end"].values] == ["2026-12-31", "2027-01-08"]
        k = int(d["starts"].get_loc(pd.Timestamp("2026-12-19")))
        np.testing.assert_allclose(ds["chance"].values[1][d["cells"]], B.chances(known, 2, [k + 2])[0], atol=1e-6)
        assert np.isnan(ds["chance"].values[:, ~d["cells"]]).all() and ds.attrs["data_until"] == "2026-12-26" and "2026-12-19 (near real time)" in ds.attrs["periods_used"]
    before = path.read_bytes()
    assert B.issue(known | {"index": -known["index"]}, times, quick, today=date(2026, 12, 31)) == path and path.read_bytes() == before     # never written again
    path.unlink()
    assert B.issue(known, times, quick, today=date(2026, 12, 30)) == path


def test_no_network_forecast_after_the_series_has_ended(live, monkeypatch):
    d, known, folder = live
    monkeypatch.setattr(N20, "LAST_ISSUE", "2026-12-18")
    times = d["starts"][d["starts"] <= "2026-12-19"]
    assert B.issue(known, times, np.zeros(len(times), bool), today=date(2026, 12, 27)) is None and not (folder / "forecasts").exists()


def test_the_check_with_the_twin_satellite_scores_every_forecast_on_the_same_cells(live, monkeypatch):
    d, _, folder = live
    monkeypatch.setattr(B.H, "OUT", folder)
    tr = F.training(d, 2)
    np.savez(folder / "train.npz", X=tr["X"][:, [tr["names"].index(c) for c in F.columns(F.HISTORY)]], y=tr["y"])
    code = ("import sys, numpy as np, lightgbm as lgb; t = sys.argv[1]; q = np.load(t + '/train.npz')\n"
            "lgb.train({'objective': 'binary', 'verbosity': -1, 'num_leaves': 7}, lgb.Dataset(q['X'], q['y']), 20).save_model(t + '/zone_history_model_h2.txt')")
    subprocess.run([sys.executable, "-c", code, str(folder)], check=True)
    r = B.stand_in(d, d, 2)
    assert r["periods"] == int(((d["starts"] >= F.TEST_FROM) & (d["starts"] <= N20.STUDY_LAST)).sum())
    y = d["state"][(d["starts"] >= F.TEST_FROM) & (d["starts"] <= N20.STUDY_LAST)]
    assert r["cells"] == int(np.isfinite(y).sum()) and set(r["level"]) == set(B.WHO) and set(r["versus"]) == set(B.WHO) - {"network"}
    n, p = (r["level"][k]["brier"]["estimate"] for k in ("network", "published"))
    assert r["versus"]["published"]["brier_skill"]["estimate"] == pytest.approx(1 - n / p)
    assert r["passes"] == all(r["versus"][k][m]["lo"] > 0 for k in ("season", "stays") for m in ("brier_skill", "right_gain"))
    m = B.months(d, 2)
    own = (d["starts"] >= B.MONTHS[0]) & (d["ends"] <= B.MONTHS[1])
    assert m["periods"] == len(m["by_period"]) == int(own.sum()) == 11 and m["all"]["cells"] == sum(r["score"]["cells"] for r in m["by_period"]) == int(np.isfinite(d["state"][own]).sum())
