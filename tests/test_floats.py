"""Floats in the water: one profile worked out by hand, and both effects recovered from made-up floats."""

import numpy as np
import pandas as pd
import pytest

from picopast import floats as F
from picopast import habitat as H

DEPTH = np.arange(0.0, 205, 5)


def test_strong_sun_is_undone_only_above_the_largest_value_in_the_mixed_layer():
    c = np.where(DEPTH < 20, 0.1, 0.4)
    c[DEPTH == 30] = 0.5
    out = F.undo_quenching(DEPTH, c, 40.0)
    assert (out[DEPTH <= 30] == 0.5).all() and (out[DEPTH > 30] == 0.4).all()
    assert (F.undo_quenching(DEPTH, c, -1.0) == c).all()                       # no value inside the mixed layer: nothing changes


def test_mean_of_the_upper_100_m():
    assert F.upper_mean(DEPTH, np.full(DEPTH.size, 0.3)) == pytest.approx(0.3)
    assert F.upper_mean(DEPTH, 0.002 * DEPTH) == pytest.approx(0.1)
    gap = np.where((DEPTH > 30) & (DEPTH < 70), np.nan, 0.3)
    assert np.isnan(F.upper_mean(DEPTH, gap))                                  # 40 m without a value
    assert np.isnan(F.upper_mean(DEPTH[:4], np.full(4, 0.3)))                  # too few values


def test_mixed_layer_ends_where_the_water_gets_denser():
    t = np.where(DEPTH <= 45, 29.0, 24.0)
    assert 45 <= F.mixed_layer(DEPTH, t, np.full(DEPTH.size, 35.0)) <= 50
    assert np.isnan(F.mixed_layer(DEPTH, np.full(DEPTH.size, 29.0), np.full(DEPTH.size, 35.0)))


def test_height_of_the_sun():
    t = pd.DatetimeIndex(["2020-03-20 12:00", "2020-03-20 00:00", "2020-06-21 12:00"])
    h = F.sun_height(t, [0.0, 0.0, 23.4], [0.0, 0.0, 0.0])
    assert h[0] > 87 and h[1] < -87 and h[2] > 88


def test_low_and_daytime_values():
    c = np.full(DEPTH.size, 0.002)
    v = F.values_of(DEPTH, np.where(DEPTH <= 45, 29.0, 24.0), np.full(DEPTH.size, 35.0), c, np.full(DEPTH.size, 1e-3), day=False)
    assert v["chl20"] == F.LIMIT and v["bbp20"] == 1e-3                        # below the sensor's limit
    flat = F.values_of(DEPTH, np.full(DEPTH.size, 29.0), np.full(DEPTH.size, 35.0), np.full(DEPTH.size, 0.2), c, day=True)
    assert np.isnan(flat["chl20"])                                             # by day without a mixed layer there is no value


def made_up(effect: float = -0.2) -> pd.DataFrame:
    """Six floats with their own levels, a season, and one change in heatwave water."""
    rng, rows = np.random.default_rng(0), []
    for w in range(6):
        for t in pd.date_range("2013-01-03", "2019-12-20", freq="9D"):
            hot = float(rng.random() < 0.3)
            rows.append({"wmo": str(w), "time": t, "lat": 15.0, "lon": 65.0 if w % 2 else 88.0, "heat": hot, "free": True, "calm": True, "usual": 0.1 * np.sin(t.month)})
    d = pd.DataFrame(rows)
    d["sea"], d["month"], d["year"] = H.sea_of(d["lon"]), d["time"].dt.month, d["time"].dt.year
    d["season"] = H.four_seasons(d["month"])
    d["sat_chl_usual"] = d["usual"]
    d["chl20"] = -0.6 + 0.2 * d["wmo"].astype(int) + 0.5 * d["usual"] + effect * d["heat"] + rng.normal(0, 0.05, len(d))
    return d


def test_heatwave_effect_is_found_although_floats_differ():
    r = F.heat_effect(made_up(), "chl20", n_boot=200)
    assert r["estimate"] == pytest.approx(-0.2, abs=0.01) and r["hi"] < -0.18 and r["floats"] == 6 and r["years"] == 7
    each = F.heat_effect(made_up(), "chl20", by_sea=True, n_boot=50)
    assert all(each[s]["estimate"] == pytest.approx(-0.2, abs=0.02) for s in H.SEAS)
    assert abs(F.heat_effect(made_up(0.0), "chl20", n_boot=50)["estimate"]) < 0.01


def with_storms(d: pd.DataFrame) -> pd.DataFrame:
    """Eighteen storms that raise chlorophyll by 0.3 for 18 days; written into ``d``."""
    storms = pd.DataFrame([{"sid": f"s{i}", "wmo": str(i % 6), "d0": np.datetime64(f"201{4 + i % 5}-0{3 + i % 6}-10"), "sea": H.SEAS[0] if i % 2 else H.SEAS[1]} for i in range(18)])
    storms["season"] = [str(H.four_seasons([pd.Timestamp(x).month])[0]) for x in storms["d0"]]
    for s in storms.itertuples():
        after = (d["wmo"] == s.wmo) & (d["time"] > s.d0) & (d["time"] <= s.d0 + np.timedelta64(18, "D"))
        d.loc[after, "chl20"] += 0.3
        d.loc[(d["wmo"] == s.wmo) & ((d["time"] - s.d0).abs() < pd.Timedelta(days=40)), "calm"] = False
    return storms


def test_two_measures_are_compared_on_the_same_profiles():
    """Light scatter from half of the floats, changing a third as much: chlorophyll is taken from the same half."""
    d = made_up()
    d["sat_chl_usual"] = 0.0
    storms = with_storms(d)
    d["bbp20"] = (0.3 * d["chl20"]).where(d["wmo"].isin(["0", "1", "2"]))
    r, every = F.same_profiles(d, storms), F.heat_effect(d, "chl20", n_boot=20)
    h, c = r["heatwaves"], r["cyclones"]
    assert h["chl20"]["floats"] == h["bbp20"]["floats"] == 3 and every["floats"] == 6 and h["chl20"]["profiles_normal"] == h["bbp20"]["profiles_normal"]
    assert h["bbp20"]["estimate"] == pytest.approx(0.3 * h["chl20"]["estimate"]) and c["bbp20"]["estimate"] == pytest.approx(0.3 * c["chl20"]["estimate"])
    assert c["chl20"]["storms"] == c["bbp20"]["storms"] < 18


def test_cyclone_effect_is_the_change_beyond_the_calm_one():
    d = made_up(0.0)
    d["sat_chl_usual"] = 0.0
    storms = with_storms(d)
    r = F.storm_effect(d, storms, "chl20", n_boot=200)
    assert r["storms"] == 18 and r["estimate"] == pytest.approx(0.3, abs=0.06) and r["lo"] > 0.15
    chance = F.calm_moments(d, storms, 300)
    assert abs(chance["mean"]) < 0.02 and chance["highest"] < r["estimate"]
    assert np.isnan(F.change_around(d, "nobody", storms["d0"][0], d["chl20"].to_numpy(), {})[0])


def test_reading_of_the_two_tests():
    take, give, flat = {"lo": -0.3, "hi": -0.1, "p": 0.001}, {"lo": 0.1, "hi": 0.3, "p": 0.001}, {"lo": -0.1, "hi": 0.2, "p": 0.4}
    assert [v["reading"] for v in F.read(take, give).values()] == ["the floats agree"] * 2
    assert F.read(give, flat)["heatwaves"]["reading"] == "the floats disagree" and F.read(give, flat)["cyclones"]["reading"] == "cannot tell"
    wide = F.with_chance({"estimate": -0.2}, {"sd": 0.05})
    assert wide["lo"] == pytest.approx(-0.298) and wide["hi"] == pytest.approx(-0.102)
