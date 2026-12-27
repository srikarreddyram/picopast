"""Reach since 1982: arithmetic on a small made-up sea, and the wording of its report section."""

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import habitat_history as HH
from picopast import habitat_report as R

LAT, LON = np.arange(8.125, 12.0, 0.25), np.arange(60.125, 64.0, 0.25)
DAYS = pd.date_range("2020-01-01", "2021-12-31")


def test_heatwave_reach_is_an_area_weighted_share_of_days():
    hot = np.zeros((len(DAYS), LAT.size, LON.size), np.uint8)
    hot[:73, :, :8] = 1                                          # 73 of 366 days over half the columns, 2020 only
    w = np.ones((LAT.size, LON.size))
    w[:, :8] = 3.0                                               # those columns hold three quarters of the area
    r = HH.heatwave_reach(hot, DAYS, w, chunk=50)
    assert np.isclose(r[2020], 0.75 * 73 / 366) and r[2021] == 0.0


def test_cyclone_reach_counts_each_storms_area_once():
    w = H.cell_area_km2(LAT, LON)
    t = pd.Timestamp("2020-12-30")
    one = pd.DataFrame({"sid": ["a", "a"], "time": [t, t + pd.Timedelta(days=3)], "lat": [10.0, 10.0], "lon": [62.0, 62.0]})
    r = HH.cyclone_reach(one, LAT, LON, w, DAYS, r_km=100.0, lift_days=64)
    la, lo = np.meshgrid(LAT, LON, indexing="ij")
    share = w.ravel()[H.near_any(la, lo, [10.0], [62.0], 100.0)].sum() / w.sum()
    assert 0.05 < share < 0.5
    assert np.isclose(r[2020], share * 64 / 366) and r[2021] == 0.0    # same place twice: once, in its first year
    two = pd.concat([one, one.assign(sid="b")])
    assert np.isclose(HH.cyclone_reach(two, LAT, LON, w, DAYS, 100.0, 64)[2020], 2 * r[2020])
    after = one.assign(time=pd.Timestamp("2022-03-01"))                # outside the record: not counted
    assert HH.cyclone_reach(after, LAT, LON, w, DAYS, 100.0, 64).sum() == 0.0


def _history():
    years = np.arange(1982, 2027)
    rng = np.random.default_rng(0)
    hw = pd.Series(np.where(years < 2012, 0.03, 0.18) * rng.uniform(0.7, 1.3, years.size), index=years)
    cy = pd.Series(0.03 * rng.uniform(0.7, 1.3, years.size), index=years)
    n = pd.Series(365, index=years)
    b = HH.blocks(hw, cy, n, n_boot=300)
    y = [{"year": int(k), "heatwave": hw[k], "cyclone": cy[k]} for k in years]
    return {"record": ["1982-01-01", "2026-11-14"], "area_km2": 8.1e6, "storms": 200,
            "sea": {"blocks": b, "yearly": y}, "study_waters": {"blocks": b, "yearly": y}}


def test_blocks_weigh_years_by_their_days_and_find_the_planted_change():
    h = _history()["sea"]["blocks"]
    assert [b["years"] for b in h] == [15, 15, 15] and h[0]["to"] + 1 == h[1]["from"]
    assert h[0]["times"]["lo"] <= 1.05 and h[2]["times"]["lo"] > 3
    hw, cy = pd.Series([0.2, 0.0], index=[2025, 2026]), pd.Series([0.1, 0.1], index=[2025, 2026])
    part = HH.blocks(hw, cy, pd.Series([300, 100], index=[2025, 2026]), which=((2025, 2026),), n_boot=50)[0]
    assert np.isclose(part["heatwave"]["estimate"], 0.15)              # a short last year counts for less


def test_history_section_says_what_it_is():
    text = "\n".join(R.history_lines(_history()))
    assert "post-hoc" in text and "fixed 1991–2020 normal" in text and "14 November 2026" in text
    assert "about the same share of the sea" in text and "was not measured" in text
