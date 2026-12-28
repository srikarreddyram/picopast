"""The forecast of days that have not happened yet: which files it reads, what it may know, and that an issue is never rewritten."""

import json

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import forecast_now as N
from picopast import forecast_now_report as NR
from picopast import habitat as H
from picopast import habitat_forecast as F
from picopast import reconstruct as R
from picopast import stress
from picopast.config import Config

LAST = "2027-01-09"                       # two periods past the newest one in the made-up sea


def _sea(rho=0.6, seed=0):
    """A small sea on both sides of India: a strong season plus slow weather, with clouds. The season and the last state both help."""
    rng = np.random.default_rng(seed)
    starts, ends = H.calendar(last=LAST)
    T, cells = len(starts), np.ones((6, 10), bool)
    cells[0, 0] = False
    C = int(cells.sum())
    e = np.zeros((T, C))
    for t in range(1, T):
        e[t] = rho * e[t - 1] + rng.normal(0, 0.6, C)
    x = (e + 1.0 * np.sin(2 * np.pi * starts.dayofyear.to_numpy() / 365)[:, None]).astype(np.float32)
    x[rng.random(x.shape) < 0.3] = np.nan
    lon, lat = np.linspace(72, 84, 10), np.linspace(8, 10, 6)
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    blank = np.broadcast_to(np.float32(np.nan), x.shape)
    d = {"starts": starts, "ends": ends, "base": H.baseline_mask(starts), "cells": cells, "lat": la[cells], "lon": lo[cells],
         "grid_lat": lat, "grid_lon": lon, "threshold": np.zeros(C), "thresholds": dict.fromkeys(H.SEAS, 0.0), "index": x,
         "state": N.state(x, np.zeros(C)), **{n: blank for n in ("sst", "hw", "mld", "t100", "sss", "wind150", "wind300", "since")}}
    slot = stress.slots(starts)
    d["normal"] = {n: stress.climatology(d[n], slot, d["base"], H.MIN_CLIM) for n in ("index", "state", "sst", "mld", "t100", "sss")}
    return d


@pytest.fixture(scope="module")
def sea(tmp_path_factory):
    """The made-up sea and history models trained on its first years, in a folder of their own."""
    from lightgbm import LGBMClassifier

    d, out = _sea(), tmp_path_factory.mktemp("habitat")
    for h in F.LEADS:
        tr = F.training(d, h)
        hist = [tr["names"].index(c) for c in F.columns(F.HISTORY)]
        m = LGBMClassifier(n_estimators=40, num_leaves=15, min_child_samples=100, n_jobs=2, verbose=-1, random_state=0).fit(tr["X"][:, hist], tr["y"])
        m.booster_.save_model(str(out / f"zone_history_model_h{h}.txt"))
    return d, out


@pytest.fixture
def world(sea, tmp_path, monkeypatch):
    d, out = sea
    monkeypatch.setattr(H, "OUT", out)
    monkeypatch.setattr(N, "ISSUES", tmp_path / "forecasts")
    return d


def _upto(d, last):
    """The sea as a satellite knows it at the end of the period that starts on `last`."""
    x = d["index"].copy()
    x[d["starts"] > pd.Timestamp(last)] = np.nan
    return d | {"index": x, "state": N.state(x, d["threshold"])}


def test_the_standard_file_wins_and_periods_come_in_order():
    t = pd.to_datetime(["2026-10-08", "2026-09-30", "2026-09-30", "2026-12-19"])
    m = xr.Dataset({"peuk": (("item", "lat", "lon"), np.arange(4, dtype=float).reshape(4, 1, 1))},
                   coords={"time": ("item", t), "nrt": ("item", [0, 0, 1, 1])})
    v, times, quick = N.choose(m)
    assert list(times) == list(pd.to_datetime(["2026-09-30", "2026-10-08", "2026-12-19"])) and list(quick) == [False, False, True]
    assert v[:, 0, 0].tolist() == [1.0, 0.0, 3.0]                         # 2.0, the quick file of a period with a standard one, is not used
    assert N.choose(m, True)[0][:, 0, 0].tolist() == [2.0, 3.0]


def test_quick_files_are_read_from_their_own_folder(tmp_path):
    def put(folder, name, var, value):
        (tmp_path / folder).mkdir(exist_ok=True)
        xr.Dataset({var: (("lat", "lon"), np.full((2, 2), value))}).to_netcdf(tmp_path / folder / f"JPSS1_VIIRS.20261219_20261226.L3m.8D.{name}.box.nc")

    cfg = Config(paths={"raw": str(tmp_path)})
    for b in R.SENSOR_BANDS["noaa20"]:
        put("viirs_noaa20_rrs_nrt", f"RRS.Rrs_{b}.4km.NRT", f"Rrs_{b}", 0.004)
    assert R.viirs_periods(cfg, "noaa20", nrt=True).empty                 # no sunlight file yet: the period is not complete
    put("viirs_noaa20_par_nrt", "PAR.par.4km.NRT", "par", 40.0)
    p = R.viirs_periods(cfg, "noaa20", nrt=True)
    assert list(p["end"]) == [pd.Timestamp("2026-12-26")] and R.viirs_periods(cfg, "noaa20").empty
    v = R.load_viirs(cfg, "noaa20", p["start"][0], nrt=True)
    assert v["par"][0, 0] == 40.0 and v["rrs443"][0, 0] == np.float32(0.004)


def test_ready_climatologies_change_nothing(world):
    t = np.flatnonzero(world["starts"] >= F.TEST_FROM)[30:33]
    a, b = F.rows(world, 1, t, None), F.rows(world, 1, t, None, clim=world["normal"])
    assert np.array_equal(a["X"], b["X"], equal_nan=True) and np.array_equal(a["climatology"], b["climatology"]) and len(a["y"]) > 50


@pytest.mark.parametrize("lead", F.LEADS)
def test_the_forecast_knows_nothing_after_its_last_day(world, lead):
    k = int(world["starts"].get_loc(pd.Timestamp("2026-12-19")))
    known = _upto(world, "2026-12-19")
    a, b = N.forecast(world, lead, [k + lead]), N.forecast(known, lead, [k + lead])
    assert np.isfinite(world["index"][k + lead]).any() and not np.isfinite(known["index"][k + lead]).any()
    assert np.array_equal(a["p"], b["p"]) and np.array_equal(a["stays"], b["stays"]) and len(a["p"]) == world["cells"].sum()


def test_a_twin_satellite_can_stand_in_and_a_broken_one_cannot(world):
    rng = np.random.default_rng(3)
    x = world["index"]
    twin = (x + rng.normal(0, 0.15, x.shape)).astype(np.float32)
    broken = np.where(np.isfinite(x), rng.normal(0, 1, x.shape), np.nan).astype(np.float32)
    good, bad = (N.stand_in(world, world | {"index": v, "state": N.state(v, world["threshold"])}, 1) for v in (twin, broken))
    assert good["passes"] and not bad["passes"]
    assert good["periods"] == int(((world["starts"] >= F.TEST_FROM) & (world["starts"] <= N.STUDY_LAST)).sum())
    assert good["level"]["NOAA-20"]["right"]["estimate"] <= good["level"]["Suomi NPP"]["right"]["estimate"] + 0.01


def test_quick_files_that_differ_are_called_so(world):
    grid = np.full((1,) + world["cells"].shape, np.nan, np.float32)
    grid[0][world["cells"]] = np.linspace(-1, 1, world["cells"].sum())

    def both(second):
        return xr.Dataset({"peuk": (("item", "lat", "lon"), np.concatenate([grid, second]))},
                          coords={"time": ("item", pd.to_datetime(["2026-10-08"] * 2)), "nrt": ("item", [0, 1])})
    same, turned = N.quick_files(world, both(grid + 1e-4)), N.quick_files(world, both(-grid))
    assert same["enough"] and same["same_call"] > 0.97 and same["periods"] == 1 and same["from"] == "2026-10-08"
    assert not turned["enough"] and turned["same_call"] < 0.1


def test_an_issue_is_written_once_and_scored_when_the_days_were_seen(world):
    now = _upto(world, "2026-12-19")
    times, kind = world["starts"][world["starts"] <= "2026-12-19"], np.zeros(int((world["starts"] <= "2026-12-19").sum()), bool)
    kind[-1] = True
    path = N.issue(None, now, kind, times, [1, 2])
    first = path.read_bytes()
    with xr.open_dataset(path) as ds:
        assert [str(s)[:10] for s in ds["start"].values] == ["2026-12-27", "2027-01-01"]
        assert [str(s)[:10] for s in ds["end"].values] == ["2026-12-31", "2027-01-08"] and ds.attrs["data_until"] == "2026-12-26"
        assert "2026-12-19 (near real time)" in ds.attrs["periods_used"] and "2026-12-11 (standard)" in ds.attrs["periods_used"]
        assert float(ds["chance"].min()) >= 0 and float(ds["chance"].max()) <= 1
    assert all(r["score"] is None for r in N.score_issues(now))
    changed = now | {"index": now["index"] + 5, "state": np.where(np.isfinite(now["state"]), 1.0, np.nan)}
    assert N.issue(None, changed, kind, times, [1, 2]) == path and path.read_bytes() == first           # never written again
    row = N.score_issues(world)[0]                                                                      # the days have been seen
    assert row["score"]["cells"] == int(np.isfinite(world["state"][world["starts"] == "2026-12-27"]).sum())
    assert 0 <= row["score"]["p"]["right"] <= 1 and row["start"] == "2026-12-27"


def test_the_page_says_what_was_found(world, monkeypatch, tmp_path):
    now = _upto(world, "2026-12-19")
    times = world["starts"][world["starts"] <= "2026-12-19"]
    N.issue(None, now, np.zeros(len(times), bool), times, [1, 2])
    S = {f"h{h}": N.stand_in(world, world, h) for h in F.LEADS}
    res = {"stand_in": S, "after": {f"h{h}": N.after_study(now, h) for h in F.LEADS}, "issues": N.score_issues(now), "missing_periods": [],
           "quick_files": {"periods": 7, "cells": 1000, "same_call": 0.981, "enough": True, "difference": -0.01, "from": "2026-09-30", "to": "2026-11-24"}}
    text = "\n".join(NR.lines(res))
    assert "1 to 8 January 2027" in text and "not seen yet" in text and "Experimental" not in text and "30 September to 26 December 2026" in text
    assert res["after"]["h1"]["periods"] == 11 and "NOAA-20" in text and "nan" not in text
    res["quick_files"] |= {"enough": False, "same_call": 0.9}
    S["h1"]["passes"] = False
    worse = "\n".join(NR.lines(res))
    assert "**Experimental.**" in worse and "it cannot" in worse


def test_the_scores_are_kept_beside_the_forecasts(world):
    now = _upto(world, "2026-12-19")
    times = world["starts"][world["starts"] <= "2026-12-19"]
    N.issue(None, now, np.zeros(len(times), bool), times, [1, 2])
    res = {"stand_in": {f"h{h}": N.stand_in(world, world, h) for h in F.LEADS}, "after": {f"h{h}": N.after_study(now, h) for h in F.LEADS},
           "issues": N.score_issues(world)}
    kept = json.loads(N.publish(res).read_text())
    assert kept["source"] == "real" and [r["start"] for r in kept["issues"]] == ["2026-12-27", "2027-01-01"]
    assert all(r["score"]["cells"] > 0 and 0 < r["expected"][s] < 1 for r in kept["issues"] for s in H.SEAS)
    assert kept["leads"]["1"]["after_study"]["periods"] == 11 and set(kept["leads"]) == {"1", "2"}
