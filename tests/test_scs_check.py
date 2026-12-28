"""The colour rule in the South China Sea: which profiles count, which map stands beside them, and the ranks inside cruises."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from picopast import scs_check as C
from picopast.check_e import beside
from picopast.config import load_config
from picopast.ingest import occci
from picopast.insitu import new_counts as N

LAT, LON = occci.box_index(load_config(C.SCS_CONFIG))[2:]


def _profiles(rows) -> pd.DataFrame:
    d = pd.DataFrame(rows, columns=["cruise", "time_utc", "lat", "lon", "peuk_cells_ml"])
    return d.assign(time_utc=pd.to_datetime(d["time_utc"]), station="s", syn_cells_ml=1.0, pro_cells_ml=1.0, bottom_m=3000.0, chl_ship=0.1)


def test_the_table_gives_one_row_per_profile_with_its_own_depth_and_chlorophyll(tmp_path, monkeypatch):
    f = tmp_path / "t.csv"
    head = "Cruise,Station,Date,Year,Month,Day,Time,lon,lat,Bot_Depth,Depth,Temp,Sal,Chl,NO3,PO4,Pro,Syn,Peuk,HB,DOY,ID,Chl0,T0,I0sat"
    row = "{},{},x,2009,8,{},1,{},18,{},{},28,33,0.1,0,0,{},5,{},1,1,{},{},28,50"
    f.write_text("\n".join([head, row.format("Summer", "B", 12, 118, 3885, 5, 10, 300, 1, 0.09), row.format("Summer", "B", 12, 118, 3885, 0, 30, 100, 1, 0.09),
                            row.format("Summer", "B", 12, 118, 3885, 25, 99, 9999, 1, 0.09), row.format("Winter", "A", 2, 110, 60, 0, 7, 50, 2, 0.8),
                            row.format("Winter", "C", 3, 111, 61, 0, 7, "NA", 3, 0.7)]) + "\n")
    monkeypatch.setattr(N, "fetch", lambda cfg, names=None: {"south_china_sea": f})
    d = N.south_china_sea(None)
    assert d["station"].tolist() == ["A", "B"]                    # in order of time; C has no picoeukaryote count
    assert d["peuk_cells_ml"].tolist() == [50, 200] and d["pro_cells_ml"].tolist() == [7, 20]             # 25 m is not the surface
    assert d["bottom_m"].tolist() == [60, 3885] and d["chl_ship"].tolist() == [0.8, 0.09]
    assert d["cruise"].tolist() == ["January 2010", "July–August 2009"]


def test_profiles_in_one_pixel_and_period_are_one_station(monkeypatch):
    y, x, near = float(LAT[200]), float(LON[250]), float(LAT[300])
    monkeypatch.setattr(N, "south_china_sea", lambda cfg: _profiles([
        ("A", "2009-07-20", y, x, 100), ("A", "2009-07-21", y + 0.01, x, 300), ("A", "2009-07-29", y, x, 700),      # another period
        ("A", "2009-07-20", near, x, 5), ("A", "2009-07-20", 26.0, x, 5), ("A", "2009-07-20", y, 121.5, 5)]))
    monkeypatch.setattr(C, "scs_offshore", lambda cfg, lat, lon: np.broadcast_to((lat != LAT[300])[:, None], (lat.size, lon.size)))
    s = C.stations(None)
    assert s["peuk_cells_ml"].tolist() == [200, 700] and s["profiles"].tolist() == [2, 1]     # near land, too far north and too far east are out
    assert s["date"].tolist() == [pd.Timestamp("2009-07-20"), pd.Timestamp("2009-07-28")]
    assert C.periods(s) == [pd.Timestamp(t) for t in ("2009-07-12", "2009-07-20", "2009-07-28", "2009-08-05")]


class _Reads:
    """A stand-in for a model: returns one of its inputs."""

    def predict(self, X):
        return X["occci_443"].to_numpy(float)


def test_a_station_takes_its_own_period_first_and_chlorophyll_from_the_same_pixels(monkeypatch):
    own = pd.Timestamp("2010-01-01")
    before, after = beside(own)[1:]
    assert before == pd.Timestamp("2009-12-27")                   # the calendar restarts on 1 January
    s = pd.DataFrame({"cruise": "A", "date": own, "time_utc": own, "lat": [LAT[100], LAT[200], LAT[300]], "lon": float(LON[250])})
    monkeypatch.setattr(C, "scs_offshore", lambda cfg, lat, lon: np.ones((lat.size, lon.size), bool))

    def seen(scs, start, offshore, lat, lon):
        ok = offshore.copy()
        if start == own:
            ok[150:] = False                                       # cloud over the two southern stations
        elif start == before:
            ok[250:] = False
        value = {own: 0.005, before: 0.007, after: 0.009}[start]
        n = int(ok.sum())
        return {"ok": ok, "X": pd.DataFrame({"occci_443": np.full(n, value)}), "chl": np.full(n, 0.1), "lat": lat, "lon": lon}

    m = C.matchups({"matchup": {"window_px": 3, "min_valid_px": 5}}, s, {"peuk": _Reads()}, {"occci_443": (0.0, 0.006)}, seen)
    assert m["peuk"].tolist() == pytest.approx([0.005, 0.007, 0.009]) and m["period"].tolist() == [0, 1, 2]
    assert m["n_inside"].tolist() == [9, 0, 0] and m["chl"].tolist() == pytest.approx([-1, -1, -1])
    assert not {"par", "lat", "lon", "doy_sin", "doy_cos"} & set(C.INPUTS) and len(C.INPUTS) == 11       # colour only


def test_ranks_are_taken_inside_each_cruise_and_whole_runs_are_redrawn():
    rng = np.random.default_rng(3)
    cruise = np.repeat(["A", "B", "C"], [25, 12, 8])
    y = np.exp(rng.normal(size=45))
    x = np.log(y) + np.where(cruise == "B", 100, 0)                # another instrument: a shift between cruises changes nothing
    r = C.inside_cruises((x, -x), y, cruise)
    assert r["index"]["rho"] == pytest.approx(1) and r["chl"]["rho"] == pytest.approx(-1) and r["difference"]["diff"] == pytest.approx(2)
    assert (r["index"]["n"], r["index"]["n_clusters"], r["index"]["runs"]) == (45, 3, 3 + 2 + 1)
    assert {c: e["n"] for c, e in r["index"]["each"].items()} == {"A": 25, "B": 12, "C": 8}
    noisy = C.inside_cruises((x + rng.normal(scale=1.5, size=45),), y, cruise)["index"]
    assert noisy["lo"] < noisy["rho"] < noisy["hi"] and noisy["hi"] - noisy["lo"] > 0.1
    assert C.runs_of(np.array(["A"] * 11 + ["B"])).tolist() == [0] * 10 + [1, 2]


def test_the_prediction_can_fail():
    n = np.arange(20)

    def cruise(name, spread, order):
        return pd.DataFrame({"cruise": name, "peuk": 3 + spread * n / 19, "peuk_cells_ml": 100.0 + order * n})
    good = C.prediction(pd.concat([cruise("wide", 1.0, 1), cruise("narrow", 0.1, -1)]))
    assert good["wide"] == pytest.approx(1) and good["narrow"] == pytest.approx(-1) and good["borne_out"] is True
    assert C.prediction(pd.concat([cruise("wide", 1.0, -1), cruise("narrow", 0.1, 1)]))["borne_out"] is False
    assert C.prediction(cruise("narrow", 0.1, 1))["borne_out"] is None                         # nothing to test it on
    small = C.prediction(pd.concat([cruise("wide", 1.0, 1), cruise("few", 1.0, -1).head(5)]))
    assert small["n_wide"] == 1 and len(small["cruises"]) == 2


def test_it_waits_for_all_maps(monkeypatch):
    s = pd.DataFrame({"date": [pd.Timestamp("2009-07-20")]})
    monkeypatch.setattr(C, "stations", lambda cfg: s)
    monkeypatch.setattr(C, "missing", lambda cfg, s: ["one.nc"])
    assert C.run(None) is None
