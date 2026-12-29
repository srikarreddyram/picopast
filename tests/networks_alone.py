"""The tests of the comparison with deep networks that need PyTorch. ``test_forecast_deep.py`` runs them in a process of their own, because on a Mac
PyTorch and LightGBM crash or hang when they share one. By hand: ``pytest tests/networks_alone.py``."""

import json
import subprocess
import sys

import numpy as np
import pytest
import torch

from picopast import forecast_deep as D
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
