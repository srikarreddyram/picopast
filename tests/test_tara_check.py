"""The colour rule along the Tara Pacific voyage: the table, the order of the periods, the pixels and the runs of stations."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import reconstruct as R
from picopast import tara_check as C
from picopast.insitu import new_counts as N
from picopast.moana import track_run as T

TABLE = """/* DATA DESCRIPTION:
Event(s):	E1 * LATITUDE: 10.000000 * LONGITUDE: -150.000000 * DATE/TIME: 2017-01-05T10:00:00 * METHOD/DEVICE: Carboy
	E2 * LATITUDE START: 45.000000 * LONGITUDE START: 160.500000 * LATITUDE END: 45.1 * LONGITUDE END: 160.6 * DATE/TIME START: 2017-02-05T10:00:00
	E3 * LATITUDE: -5.500000 * LONGITUDE: 170.250000 * DATE/TIME: 2017-03-05T10:00:00 * METHOD/DEVICE: Carboy
*/
"""


def _table(rows) -> str:
    head = ["Event", "Env feature", "Quality", "Prochlorococcus [#/ml]", "Synechococcus [#/ml]", "PEuk [#/ml]"]
    return TABLE + "\n".join("\t".join(map(str, r)) for r in [head, *rows]) + "\n"


def test_the_table_keeps_open_ocean_samples_the_authors_did_not_discard(tmp_path, monkeypatch):
    f = tmp_path / "t.tab"
    sea, reef = "[O-SRF] marine surface layer", "[C-SRF] coral"
    f.write_text(_table([("E1", sea, "[5] OK", 10, 20, 100), ("E1", sea, "[3] doubtful", 30, 40, 300), ("E1", sea, "[2] discard", 9, 9, 9000),
                         ("E1", reef, "[5] OK", 9, 9, 9000), ("E2", sea, "[5] OK", 1, 1, 1), ("E3", sea, "[4] OK", "", 5, 50)]))
    monkeypatch.setattr(N, "fetch", lambda cfg, names=None: {"tara_pacific": f})
    d = N.tara_pacific(None).set_index("station")
    assert list(d.index) == ["E1", "E3"]                          # E2 lies north of 40 degrees
    assert d.loc["E1", "peuk_cells_ml"] == 200 and d.loc["E1", "syn_cells_ml"] == 30          # the median of its two good samples
    assert (d.loc["E1", "lat"], d.loc["E1", "lon"]) == (10.0, -150.0) and d.loc["E1", "time_utc"] == pd.Timestamp("2017-01-05 10:00")
    assert np.isnan(d.loc["E3", "pro_cells_ml"]) and d.loc["E3", "lon"] == 170.25
    assert N.tara_pacific(None, 4).set_index("station").loc["E1", "peuk_cells_ml"] == 100


class _Cfg(dict):
    def __init__(self, root):
        super().__init__(matchup={"window_px": 3, "min_valid_px": 5}, grid={"coast_mask_km": 25, "resolution_deg": 1 / 24})
        self.root = root

    def path(self, name):
        return self.root / name


class _Reads:
    """A stand-in for a model: returns one of its inputs."""

    def predict(self, X):
        return X["rrs443"].to_numpy(float)


def _window(cfg, own, part, k, box, value, hidden=0.0):
    lat, lon = np.arange(box.lat_max, box.lat_min, -1 / 24), np.arange(box.lon_min, box.lon_max, 1 / 24)
    full = np.full((lat.size, lon.size), value)
    full[lat > 90 - hidden] = np.nan
    ds = xr.Dataset({n: (("lat", "lon"), full if n.startswith("rrs") else np.full(full.shape, 40.0 if n == "par" else 0.1)) for n in C.FILES},
                    coords={"lat": lat, "lon": lon})
    ds["offshore"] = (("lat", "lon"), np.ones(full.shape, np.uint8))
    f = C.path(cfg, own, part, k)
    f.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(f)


def test_its_own_period_comes_before_the_neighbours_and_chlorophyll_uses_the_same_pixels(tmp_path):
    cfg, own = _Cfg(tmp_path), pd.Timestamp("2017-01-01")
    s = pd.DataFrame({"cruise": N.TARA, "date": own, "time_utc": own, "lat": [10.1, 10.6], "lon": [140.1, 140.6]})
    (_, _, part, box), = T.windows(s)
    _window(cfg, own, part, 0, box, 0.005, hidden=90 - 10.4)      # the northern station is under cloud in its own period
    _window(cfg, own, part, 1, box, 0.007)
    _window(cfg, own, part, 2, box, 0.009)
    m = C.matchups(cfg, s, {"peuk": _Reads()}, {"rrs443": (0.0, 0.006)})
    assert m["peuk"].tolist() == pytest.approx([0.005, 0.007]) and m["period"].tolist() == [0, 1]
    assert m["n_valid"].tolist() == [9, 9] and m["n_inside"].tolist() == [9, 0]               # 0.007 was never seen in training
    assert m["chl"].tolist() == pytest.approx([-1.0, -1.0])
    assert set(C.COLOUR) >= {f"rrs{b}" for b in R.BANDS} and not {"lat", "lon", "doy_sin", "doy_cos"} & set(C.COLOUR)


def test_runs_of_ten_stations_are_redrawn_together():
    n = 45
    rng = np.random.default_rng(1)
    t = pd.date_range("2016-06-01", periods=n, freq="7D")
    count = np.exp(rng.normal(size=n))
    m = pd.DataFrame({"time_utc": t, "peuk": np.log(count), "chl": rng.normal(size=n), "peuk_cells_ml": count}).sample(frac=1, random_state=0)
    r = C.score(m, "peuk")
    assert r["index"]["rho"] == pytest.approx(1) and r["index"]["n_clusters"] == 5 and r["index"]["n"] == n
    assert r["difference"]["diff"] == pytest.approx(1 - r["chl"]["rho"])
    assert {x["n_blocks"] for x in C.matrices(m.assign(syn=m["peuk"], pro=m["peuk"], syn_cells_ml=count, pro_cells_ml=count))} == {5}
