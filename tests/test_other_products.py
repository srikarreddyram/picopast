"""Other teams' maps beside ours: cells from pixels, runs of hot days, weeks of daily maps, and how a comparison is read."""

import h5py
import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import mhw
from picopast import other_products as O
from picopast.ingest import coral_reef_watch as W


def test_a_cell_is_hot_if_half_of_its_water_is():
    a = np.zeros((10, 10), np.int8)
    a[:5, :5] = -1                                   # land
    a[:5, 5:] = [[1, 1, 1, 0, 0]] * 5                # 15 of 25 pixels
    a[5:, :5] = -1
    a[5, 0], a[6, 0] = 2, 0                          # two water pixels, one of them hot
    a[5:, 5:] = [[1, 1, 0, 0, 0]] * 5                # 10 of 25
    hot, water = O.cell_flags(a)
    assert hot.tolist() == [[False, True], [True, False]] and water.tolist() == [[False, True], [True, True]]


def test_five_day_rule_is_the_one_of_our_own_flags():
    rng = np.random.default_rng(1)
    x = rng.random((400, 3, 4)) < 0.6
    time = pd.date_range("2013-01-01", periods=400)
    ours = mhw.heatwave_days(np.where(x, 30.0, 20.0), time, np.full((366, 3, 4), 25.0))
    assert (mhw.event_days(x) == ours).all() and ours.any() and (ours != x).any()


def test_a_week_ends_with_the_year():
    assert O.week("2015-12-27") == (pd.Timestamp("2015-12-27"), pd.Timestamp("2015-12-31"))
    assert O.week("2016-04-06")[1] == pd.Timestamp("2016-04-13")


def test_weekly_mean_is_taken_before_the_logarithm():
    v = np.full((9, 1, 2), np.nan)
    v[0, 0, 0], v[3, 0, 0], v[8, 0, 0] = 0.1, 0.3, 50.0             # the ninth day belongs to the next period
    ds = xr.Dataset({"GREEN": (("time", "lat", "lon"), v)}, coords={"time": pd.date_range("2016-04-06", periods=9)})
    w = O.weekly(ds, "GREEN", [pd.Timestamp("2016-04-06"), pd.Timestamp("2016-04-22")])
    assert w[0, 0, 0] == pytest.approx(np.log10(0.2)) and np.isnan(w[0, 0, 1]) and np.isnan(w[1]).all()


def test_better_and_worse_need_a_clear_difference():
    rng = np.random.default_rng(0)
    y = np.arange(60.0)
    base = pd.DataFrame({"cruise": np.repeat(["a", "b"], 30), "count": y})
    good, bad = y + rng.normal(0, 2, 60), rng.normal(0, 1, 60)
    run = np.arange(60)
    assert O.side_by_side(base.assign(ours=good, GREEN=bad, PICO=rng.permutation(bad)), run, 200)["reading"] == "better"
    r = O.side_by_side(base.assign(ours=bad, GREEN=good, PICO=bad), run, 200)
    assert r["reading"] == "worse" and r["GREEN"]["estimate"] > 0.9 and r["minus"]["PICO"]["estimate"] == 0
    assert O.side_by_side(base.assign(ours=good, GREEN=good, PICO=bad), run, 200)["reading"] == "no clear difference"
    assert O.side_by_side(base.assign(ours=good, GREEN=good, PICO=np.nan), run, 200) == {"n": 0}


def test_flags_are_counted_over_every_sea_cell_and_day():
    ours, noaa = np.zeros((4, 1, 2), np.uint8), np.zeros((4, 1, 2), np.uint8)
    ours[:2], noaa[1:3] = 1, 1
    m = O.flags_matrix("x", ours, noaa, np.array([[True, False]]), np.array([2012, 2012, 2013, 2013]))
    assert m.counts == [1.0, 1.0, 1.0, 1.0] and m.score["right"]["estimate"] == 0.5 and m.n_blocks == 2


def test_noaa_box_runs_south_to_north_with_land_marked(tmp_path):
    from picopast.config import load_config

    cfg = load_config(None)
    lat, lon = np.arange(60, -60, -5.0), np.arange(0.0, 180, 10)
    v = np.zeros((1, lat.size, lon.size), np.int16)
    v[0, lat == 20, lon == 60], v[0, lat == 5, lon == 90] = 3, -5
    with h5py.File(tmp_path / "a.nc", "w") as h:
        h["lat"], h["lon"], h["heatwave_category"] = lat, lon, v
    with h5py.File(tmp_path / "a.nc", "r") as h:
        a = W.cut(cfg, h)
    y = lat[(lat >= cfg.box.lat_min) & (lat <= cfg.box.lat_max)][::-1]
    x = lon[(lon >= cfg.box.lon_min) & (lon <= cfg.box.lon_max)]
    assert a[y == 20, x == 60] == 3 and a[y == 5, x == 90] == -1 and (a != 0).sum() == 2


def test_noaa_land_is_land_in_both_file_formats(tmp_path):
    """Up to June 2024 land is -127, afterwards 251 in unsigned bytes: read as a category it would be the hottest heatwave of all."""
    from picopast.config import load_config

    cfg = load_config(None)
    lat, lon = np.arange(-89.5, 90, 1.0), np.arange(-179.5, 180, 1.0)
    truth = np.zeros((lat.size, lon.size), int)
    truth[(lat > 10) & (lat < 12)] = 2
    truth[:, (lon > 70) & (lon < 73)] = -1
    got = []
    for kind, land, attrs in ((np.int8, -127, {}), (np.uint8, 251, {"scale_factor": [1]})):
        f = tmp_path / f"{np.dtype(kind).name}.nc"
        with h5py.File(f, "w") as h:
            h["lat"], h["lon"] = lat, lon
            v = h.create_dataset("heatwave_category", data=np.where(truth < 0, land, truth).astype(kind)[None])
            v.attrs.update(attrs)
        with h5py.File(f) as h:
            got.append(W.cut(cfg, h))
    assert (got[0] == got[1]).all() and set(np.unique(got[1])) == {-1, 0, 2}
    with h5py.File(tmp_path / "packed.nc", "w") as h:
        h["lat"], h["lon"] = lat, lon
        h.create_dataset("heatwave_category", data=truth.astype(np.int8)[None]).attrs["scale_factor"] = 0.1
    with h5py.File(tmp_path / "packed.nc") as h, pytest.raises(ValueError):
        W.cut(cfg, h)
