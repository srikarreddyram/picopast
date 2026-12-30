"""Ship counts of the Bay of Bengal (rules: docs/accuracy_preregistration.md, Part A7). Made-up tables shaped like the publisher's."""

import numpy as np
import pandas as pd
import pytest

from picopast import bay_counts as B
from picopast import ship_checks as S
from picopast.insitu import new_counts as N


def _tables():
    a = pd.DataFrame({"CTD cast": [2, 2, 3, 3], "Date (local)": pd.to_datetime(["2018-06-06"] * 2 + ["2018-06-07"] * 2), "˚ Latitude": [15.0, 15.0, 14.0, 14.0],
                      "˚ Longitude": [87.0] * 4, "Depth (m)": [10, 40, 2, 5], "Prochlorococcus (cells/ml)": [1, 2, 3, 4],
                      "Synechococcus (cells/ml)": [5, 6, 7, 8], "Picoeukaryotic phytoplankton (cells/ml)": [9, 10, 11, 12]})
    b = pd.DataFrame({"Sample": ["bengal_b01", "bengal_c01n23", "misobob_c02n11", "misobob_c03n22"], "Layer": ["SUR"] * 4, "Year": [2015, 2015, 2018, 2018],
                      "Latitude": [17.0, 13.0, 15.0, 14.0], "Longitude": [89.0, 84.0, 87.0, 87.0], "Depth (m)": [2, 1, 10, 2],
                      "Fluorescence": [0.1, 0.2, 0.3, "NA"], "Prochlorococcus (cells ml-1)": [1, 2, 3, 4], "Synechococcus (cells ml-1)": [5, 6, 7, 8]})
    return a, b


def test_one_row_per_station_from_its_shallowest_bottle():
    s = B.tidy(*_tables())
    new, old = s[s["cruise"] == N.BOB2018], s[s["cruise"] == N.BOB2015]
    assert new[N.CELLS["peuk"]].tolist() == [9, 11] and new["fluorescence"].iloc[0] == 0.3 and np.isnan(new["fluorescence"].iloc[1])
    assert old["station"].tolist() == ["bengal_b01", "bengal_c01n23"] and old[N.CELLS["peuk"]].isna().all()
    assert old["time_utc"].isna().all() and N.BOB2015 in N.WINDOWS and N.BOB2018 not in N.WINDOWS


def test_a_missing_or_doubled_heading_stops_the_reader():
    a, b = _tables()
    with pytest.raises(ValueError):
        B.tidy(a.drop(columns="Picoeukaryotic phytoplankton (cells/ml)"), b)


def test_neighbours_that_are_alike_widen_the_interval():
    rng = np.random.default_rng(4)
    x, y = (np.repeat(rng.normal(size=12), 5) + rng.normal(0, 0.05, 60) for _ in range(2))
    one, runs = S.within_cruises(x, y, ["a"] * 60), B.by_runs(x, y, ["a"] * 60)
    assert runs["hi"] - runs["lo"] > 1.3 * (one["hi"] - one["lo"])


def test_the_wider_interval_is_quoted_when_the_two_disagree(monkeypatch):
    x = np.arange(20.0)
    monkeypatch.setattr(B, "by_runs", lambda *a: {"lo": -0.5, "hi": 1.0})
    assert B.agreement(x, x, ["a"] * 20)["quoted"] == {"lo": -0.5, "hi": 1.0}
