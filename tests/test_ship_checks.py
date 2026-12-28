"""New ship counts: the file check, station-days, ranks inside cruises, periods and the windows along a track."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from scipy.stats import spearmanr

from picopast import ship_checks as S
from picopast.insitu import new_counts as N
from picopast.matchup import match
from picopast.moana import track_run as T


class _Cfg(dict):
    def __init__(self, root):
        super().__init__(grid={"coast_mask_km": 25})
        self.root = root

    def path(self, name):
        return self.root / name


def test_a_changed_file_is_refused(tmp_path):
    cfg = _Cfg(tmp_path)
    f = N.folder(cfg) / N.FILES["i09n"][0]
    f.parent.mkdir(parents=True)
    f.write_text("station,latitude\n1,2\n")
    with pytest.raises(ValueError, match="SHA-256"):
        N.fetch(cfg, ["i09n"])


def _samples(**kw):
    n = len(kw["lat"])
    base = {"cruise": ["A"] * n, "time_utc": pd.to_datetime(["2025-06-01 01:00"] * n), "lon": [88.01] * n, "depth_m": [5.0] * n,
            "pro_cells_ml": [1.0] * n, "syn_cells_ml": [1.0] * n, "peuk_cells_ml": [1.0] * n}
    return pd.DataFrame(base | kw)


def test_station_day_is_one_date_in_one_pixel_without_zero_counts():
    t = pd.to_datetime(["2025-06-01 01:00", "2025-06-01 02:00", "2025-06-01 03:00", "2025-06-02 01:00", "2025-06-01 04:00"])
    d = S.station_days(_samples(time_utc=t, lat=[10.01, 10.02, 10.03, 10.01, 10.06], syn_cells_ml=[0.0, 10.0, 30.0, 0.0, 7.0]))
    assert len(d) == 3                                            # the second date and the second pixel are their own station-days
    first = d[(d["date"] == "2025-06-01") & (d["lat"] < 10.04)].iloc[0]
    assert first["syn_cells_ml"] == 20.0 and first["n_samples"] == 3
    assert np.isnan(d.loc[d["date"] == "2025-06-02", "syn_cells_ml"].iloc[0])


def test_ranks_inside_cruises():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=40), rng.normal(size=40)
    one = S.within_cruises(x, y, np.zeros(40), n_boot=200)
    assert one["rho"] == pytest.approx(spearmanr(x, y)[0])
    # two cruises whose instruments differ by a factor of ten: no agreement inside either must stay no agreement
    cruise = np.repeat(["A", "B"], 20)
    shifted = S.within_cruises(np.r_[x[:20], x[20:] + 100], np.r_[y[:20], y[20:] * 0.1 + 100], cruise, n_boot=200)
    plain = S.within_cruises(x, y, cruise, n_boot=200)
    assert shifted["rho"] == pytest.approx(plain["rho"]) and shifted["lo"] == pytest.approx(plain["lo"])
    assert shifted["n_clusters"] == 2 and shifted["each"]["A"]["n"] == 20
    assert spearmanr(np.r_[x[:20], x[20:] + 100], np.r_[y[:20], y[20:] * 0.1 + 100])[0] > 0.7      # pooled ranks would be fooled
    perfect = S.within_cruises(x, np.exp(x), cruise, n_boot=200)
    assert perfect["rho"] == pytest.approx(1) and perfect["lo"] == pytest.approx(1)


def test_a_period_belongs_to_a_cruise_by_its_middle_day():
    starts = pd.DatetimeIndex(["2015-03-06", "2015-03-14", "2015-05-09", "2015-05-17"])
    got = S.periods_of(starts, "2015-03-15", "2015-05-18")        # middles: 9 March, 17 March, 12 May, 20 May
    assert list(got) == list(starts[1:3])


def test_a_station_on_the_edge_of_the_map_uses_the_pixels_that_exist():
    f = S.Fields.__new__(S.Fields)
    f.lat, f.lon = 0.5 / 24 + np.arange(5)[::-1] / 24, 80 + 0.5 / 24 + np.arange(6) / 24
    m = np.arange(30, dtype=float).reshape(5, 6)
    at = pd.DataFrame({"time_utc": pd.to_datetime(["2015-03-14"]), "lat": [S.EDGE], "lon": [80.1]})
    got = match(at, f.frame([m], ["2015-03-14"]), 3, 5, (0,))
    assert got["sat_n_valid"].iloc[0] == 6 and got["sat_value"].iloc[0] == np.median(m[3:5, 1:4])
    m[4, 1:3] = np.nan
    assert np.isnan(match(at, f.frame([m], ["2015-03-14"]), 3, 5, (0,))["sat_value"].iloc[0])      # four of nine are not enough


def test_high_is_judged_inside_each_cruise():
    v, by = pd.Series([1, 2, 3, 100, 200, 300.0]), pd.Series(list("AAABBB"))
    assert S.high(v, by).tolist() == [False, False, True, False, False, True]


def test_windows_split_at_the_date_line():
    s = _samples(lat=[9.0, 9.2, 9.1], lon=[179.9, -179.95, -179.8]).assign(date=pd.Timestamp("2026-03-09"))
    w = T.windows(s)
    assert len(w) == 2 and {k for _, _, k, _ in w} == {0, 1}
    west, east = w[0][3], w[1][3]
    assert (west.lon_min, west.lon_max) == (-180.0, pytest.approx(-179.6)) and east.lon_max == 180.0
    assert west.lat_min == pytest.approx(8.9) and east.lat_max == pytest.approx(9.2)
    assert len(T.windows(s[s["lon"] < 0])) == 1


def test_land_just_outside_a_window_still_counts():
    axis = np.arange(0, 40.05, 0.1)
    water = xr.DataArray(np.ones((axis.size, axis.size), bool), dims=("lat", "lon"), coords={"lat": axis, "lon": axis})
    water = water.where(water["lon"] > 20.0, False)               # land west of 20 E
    lat = 10 + (np.arange(6) + 0.5) / 24
    lon = 20 + (np.arange(3, 15) + 0.5) / 24                      # the window itself holds no land
    far = T.offshore_mask(water, lat[::-1], lon, 25.0)
    km = (lon - 20.05) * 111.2 * np.cos(np.radians(10))
    assert not far[:, km < 18].any() and far[:, km > 32].all()


def test_the_same_day_comes_before_the_day_before(tmp_path):
    cfg, day = _Cfg(tmp_path), pd.Timestamp("2026-01-10")
    s = pd.DataFrame({"cruise": "A", "date": day, "time_utc": day, "lat": [10.1, 10.6], "lon": [140.1, 140.6]})
    (_, _, part, box), = T.windows(s)
    lat = np.arange(box.lat_max, box.lat_min, -1 / 24)
    lon = np.arange(box.lon_min, box.lon_max, 1 / 24)
    for off, value in ((0, 5.0), (-1, 7.0), (1, 9.0)):
        v = np.full((lat.size, lon.size), value)
        flags = np.zeros(v.shape, np.uint8)
        if off == 0:
            flags[lat > 10.4] = 1                                 # the northern station is hidden on the day itself
        f = T.path(cfg, "A", day, part, off)
        f.parent.mkdir(parents=True, exist_ok=True)
        xr.Dataset({"peuk": (("lat", "lon"), v), "flags": (("lat", "lon"), flags), "offshore": (("lat", "lon"), np.ones(v.shape, np.uint8))},
                   coords={"lat": lat, "lon": lon}).to_netcdf(f)
    m = T.match_tracks(cfg, s, "peuk")
    assert m["sat_value"].tolist() == [5.0, 7.0] and m["sat_day_offset"].tolist() == [0, -1] and m["offshore"].all()
