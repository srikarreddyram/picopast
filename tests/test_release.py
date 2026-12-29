"""The files for an archive (``picopast release``): what stands in them, and the small program that goes with them, on a made-up ocean."""

import copy

import numpy as np
import pytest
import xarray as xr
from test_habitat import LAT, LON, _world

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import release as R


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """(what the project's own functions say, the file)."""
    sc, field, hw = _world()
    rng = np.random.default_rng(3)
    values = np.where(np.isfinite(field), field + rng.normal(0, 0.2, field.shape), np.nan).astype(np.float32)
    values[5] = np.nan                                                          # a period without a map
    hw = hw.copy()
    hw[:, 0, :3] = np.nan                                                       # land in the temperatures
    sc["hw_cells"] = hw[:, sc["cells"]]
    d = {"starts": sc["starts"], "ends": sc["ends"], "lat": LAT, "lon": LON, "cells": sc["cells"], "values": values, "fixes": sc["fixes"], "pts": sc["pts"],
         "hw": hw, "base": H.baseline_mask(sc["starts"])}
    flat = np.where(np.arange(len(sc["starts"]))[:, None, None] % 2 == 0, hw, 0.0)       # every second period: fewer heatwaves
    ds = R.dataset(d, flat)
    return d, sc, flat, ds, R.save(ds, tmp_path_factory.mktemp("release") / R.COARSE)


def _told(d, sc, hw):
    z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
    lost = C.loss(z["A"], z["F"], {**sc, "hw_cells": hw[:, sc["cells"]]}, C.year_weights(15, 2))
    waters = sc["area"][sc["cells"]].sum() * 365.25
    return {"Q4": {"loss": {"estimate": lost["per_year"][0]}, "reach": {"heatwave": {"estimate": lost["exposure_per_year"][0] / waters}}}}


def test_the_small_program_gives_the_same_loss_as_the_project(made):
    d, sc, flat, _, path = made
    published, without = _told(d, sc, d["hw"]), _told(d, sc, flat)
    c = R.check(path, published, without)
    (reach, _), (km2, _) = c["fixed normal"]["reach"], c["fixed normal"]["missing_km2"]
    assert km2 > 0 and 0.15 < reach < 0.35 and c["without the trend"]["reach"][0] < 0.7 * reach
    assert c["periods with data"] == len(d["starts"]) - 1
    wrong = copy.deepcopy(published)
    wrong["Q4"]["loss"]["estimate"] *= 1.001
    with pytest.raises(ValueError, match="does not give the published number"):
        R.check(path, wrong, without)


def test_the_file_explains_itself_and_keeps_what_was_put_in(made):
    d, sc, _, ds, path = made
    with xr.open_dataset(path) as f:
        assert np.nanmax(np.abs(f["index"].values - d["values"])) <= 0.00051 and np.array_equal(np.isnan(f["index"].values), np.isnan(d["values"]))
        z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
        water = f["study_water"].values == 1
        assert np.array_equal(f["hospitable"].values[:, water], z["I"][:, water], equal_nan=True)
        assert np.allclose(f["usual_share"].values[:, water], z["F"][:, water], equal_nan=True)
        days = f["heatwave_days"].values
        assert set(np.unique(days[np.isfinite(days)])) <= set(range(9)) and np.isnan(days[:, 0, :3]).all()
        length = f["period_days"].values
        assert set(length) == {5, 6, 8} and (np.diff(f["time_bnds"].values, axis=1)[:, 0] / np.timedelta64(1, "D") == length).all()
        free = f["storm_free"].values[:, water]
        assert np.isnan(free[:2]).all() and np.array_equal(free[2:] == 1, sc["cell_free"][2:])
        behind = f["after_cyclone"].values[:, water] == 1
        assert np.array_equal(behind, C.lift_periods(sc)[:, water]) and 0.01 < behind.mean() < 0.9
        assert all(f[v].attrs.get("long_name") for v in f.data_vars if v != "time_bnds") and f.attrs["Conventions"] == "CF-1.8"


def test_shares_that_are_not_whole_days_are_refused(made):
    d, _, flat, _, _ = made
    with pytest.raises(AssertionError, match="whole days"):
        R.dataset({**d, "hw": d["hw"] * 0.9}, flat)


def test_the_readme_says_what_the_index_is_not(made, tmp_path):
    d, sc, flat, _, path = made
    c = R.check(path, _told(d, sc, d["hw"]), _told(d, sc, flat))
    N = {"record_months": {"better": "38%", "side": "88%", "side_season": "80%"}, "ship_arabian": 165, "gate_arabian": "0.45 [0.20, 0.56]", "ship_new_n": 76,
         "ship_new": "−0.06 [−0.28, 0.18]", "same_as_chlorophyll": "90%"}
    text = R.readme(N, c, [path])
    assert "**The index is not a number of cells.**" in text and "**does not** rank 76 stations" in text and R.FINE not in text
    assert text.count("[Authors: ") == 3 and "{" not in text and "None" not in text
    fine = tmp_path / R.FINE
    fine.write_bytes(b"x")
    assert R.FINE in R.readme(N, c, [path, fine])
    assert R.digest(fine) == "2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"           # sha256 of "x"
