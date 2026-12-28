"""The 4.6 km zone file: what is written is what was given, with each sea's own threshold."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from picopast import coast
from picopast import habitat as H
from picopast import zone_hd as Z

THR = {H.SEAS[0]: 0.5, H.SEAS[1]: -0.2}


@pytest.fixture
def zones(tmp_path):
    lat, lon = np.array([10.0, 9.0, 8.0]), np.array([70.0, 77.0, 78.0, 90.0])
    rng = np.random.default_rng(0)
    maps = []
    for d in ("2012-01-01", "2012-01-09", "2013-01-01"):
        z = rng.normal(size=(3, 4)).astype(np.float32)
        z[0, 0] = np.nan
        maps.append((pd.Timestamp(d), z, lat, lon))
    out = Z.build(None, maps=iter(maps), thr=THR, out=tmp_path / "z.nc")
    return maps, xr.open_dataset(out)


def test_index_zone_and_calendar_survive_the_round_trip(zones):
    maps, ds = zones
    assert [pd.Timestamp(t) for t in ds["time"].values] == [m[0] for m in maps]
    for t, (_, z, _, lon) in enumerate(maps):
        got = ds["index"][t].values
        assert np.isnan(got[0, 0]) and np.nanmax(np.abs(got - z)) <= Z.SCALE / 2 + 1e-6
        want = np.where(np.isfinite(z), z > np.where(lon < 77.5, 0.5, -0.2)[None], np.nan)
        assert np.array_equal(ds["hospitable"][t].values, want, equal_nan=True)
    assert Z.thresholds_of(ds) == THR


def test_frequency_counts_seen_periods_only(zones):
    maps, ds = zones
    share, seen = Z.frequency(ds, (1,), (2012, 2012))
    want = np.mean([(m[1] > np.where(m[3] < 77.5, 0.5, -0.2)[None])[1:] for m in maps[:2]], axis=0)
    assert np.allclose(share[1:], want) and np.isnan(share[0, 0]) and seen[0, 0] == 0 and seen[1, 1] == 2


def test_coastline_is_packaged_and_covers_the_three_seas():
    points = np.concatenate([p for p, _ in coast.rings()])
    assert points[:, 0].min() < 50 and points[:, 0].max() > 121 and points[:, 1].min() < 0 and points[:, 1].max() > 25
