"""Hospitable zones: geometry, zone definition, and recovery of known effects from a made-up ocean."""

import numpy as np
import pandas as pd
import pytest

from picopast import habitat as H
from picopast import habitat_compare as HC
from picopast import storms

LAT = np.arange(5.125, 17.0, 0.25)
LON = np.arange(66.125, 90.0, 0.25)
TAKE = -0.10                                             # what a heatwave takes from the anomaly
GIVE = np.array([.08, .08, .06, .04, .02, .0, .0, .0])   # what a storm gives at lags 1 to 8


def _world(take=TAKE, give=GIVE, seed=1, noise=0.05):
    """A small two-sea ocean with heatwave tiles and storms; returns the scene and the anomaly field."""
    rng = np.random.default_rng(seed)
    starts, ends = H.calendar()
    T, shape = len(starts), (len(LAT), len(LON))
    tiles = rng.random((T // 3 + 1, 4, 8)) < 0.25        # heatwaves last three periods on 3 degree tiles
    hw = np.repeat(np.repeat(np.repeat(tiles, 3, 0)[:T], 12, 1), 12, 2)[:, :shape[0], :shape[1]].astype(np.float32)
    days = pd.date_range(starts[0], ends[-1])
    hot = hw[H.period_index(days, starts, ends)].astype(np.uint8)
    rows = []
    for y in range(2012, 2027):
        for i in range(8):
            m = int(rng.choice([4, 5, 6, 10, 11, 12] if y < 2026 else [4, 5, 6]))
            d0 = pd.Timestamp(y, m, int(rng.integers(1, 28)))
            la, lo = rng.uniform(7, 15), rng.uniform(68, 88)
            for j in range(3):                            # three points, half a day and about 80 km apart
                rows.append((f"{y}{i:02d}", d0 + pd.Timedelta(hours=12 * j), la + 0.7 * j / 2, lo + 0.4 * j))
    fixes = pd.DataFrame(rows, columns=["sid", "time", "lat", "lon"])
    pts = fixes.assign(d0=fixes["time"].dt.normalize(), season=storms.season(fixes["time"].dt.month))
    cells = H.study_cells(LAT, LON, np.ones(shape, bool), pts)
    ocean = np.ones(shape, bool)
    day = {d: i for i, d in enumerate(days)}
    pts["E"] = [hot[day[p.d0 - pd.Timedelta(days=3)]][storms.disc(LAT, LON, p.lat, p.lon, H.R_KM, ocean)].mean()
                for p in pts.itertuples()]
    field = rng.normal(0, noise, (T,) + shape).astype(np.float32) + take * hw
    lift = np.zeros_like(field)
    for _, g in pts.groupby("sid"):                      # every storm lifts its footprint once per period
        p1 = storms.pre_post(starts, ends, g["d0"].iloc[-1])[1]
        mask = np.zeros(shape, bool)
        for p in g.itertuples():
            mask[storms.disc(LAT, LON, p.lat, p.lon, H.R_KM, ocean)] = True
        for n, e in enumerate(give):
            if 0 <= p1 + n < T:
                lift[p1 + n][mask] = np.maximum(lift[p1 + n][mask], e)
    field = np.where(cells, field + lift, np.nan)
    field[rng.random(field.shape) < 0.3] = np.nan        # clouds
    sc = HC.scene(starts, ends, LAT, LON, cells, pts, fixes, hot, days, ocean, hw)
    return sc, field, hw


@pytest.fixture(scope="module")
def world():
    return _world()


W = HC.year_weights(15, 400)


def test_calendar_and_missing_periods():
    s, e = H.calendar("2012-01-01", "2013-12-31")
    assert len(s) == 92 and e[45] == pd.Timestamp("2012-12-31") and s[46] == pd.Timestamp("2013-01-01")
    x = H.on_calendar(np.ones((2, 1, 1)), [s[0], s[2]], s)
    assert np.isnan(x[1, 0, 0]) and x[2, 0, 0] == 1.0 and np.isnan(x[3:]).all()
    assert list(H.period_index([s[1], e[1], pd.Timestamp("2011-12-31")], s, e)) == [1, 1, -1]


def test_zone_is_half_the_sea_and_its_anomaly_averages_zero():
    s, _ = H.calendar()
    rng = np.random.default_rng(0)
    base = H.baseline_mask(s)
    vals = rng.normal(0, 1, (len(s), 6, 12)).astype(np.float32)
    lon = np.linspace(70, 85, 12)
    vals[:, :, lon >= storms.SPLIT_LON] += 5.0                        # one sea is always richer
    cells = np.ones((6, 12), bool)
    cells[0] = False
    z = H.zone(vals, cells, lon, s, base)
    assert z["thresholds"]["Bay of Bengal"] > z["thresholds"]["Arabian Sea"] + 4
    for sea in (lon < storms.SPLIT_LON, lon >= storms.SPLIT_LON):
        assert abs(np.nanmean(z["I"][base][:, 1:, sea]) - 0.5) < 0.01
    assert np.isnan(z["I"][:, 0]).all() and abs(np.nanmean(z["A"][base])) < 1e-6
    assert set(np.unique(z["I"][np.isfinite(z["I"])])) == {0.0, 1.0}


def test_free_window_and_distance():
    s, e = H.calendar("2012-01-01", "2012-12-31")
    fx = pd.DataFrame({"time": [s[10] + pd.Timedelta(days=3)], "lat": [10.0], "lon": [70.0]})
    d = H.nearest_fix_km([10.0, 10.0], [70.5, 80.0], fx, s, e)
    assert d[10, 0] < 60 and d[10, 1] > 1000 and np.isinf(d[9]).all()
    f = H.free_window(d, 1, 2)
    assert not f[8:12, 0].any() and f[7, 0] and f[12, 0] and f[8:12, 1].all()
    assert not f[0].any() and not f[-2:].any()                        # the window leaves the calendar


def test_next_storm_ends_the_follow_up():
    p = pd.DataFrame({"sid": ["a", "b", "c"], "lat": [10.0, 10.5, 10.0], "lon": [70.0, 70.0, 80.0],
                      "d0": pd.to_datetime(["2012-05-01", "2012-05-20", "2012-05-10"])})
    n = HC.next_storm(p, 150.0)
    assert n[0] == np.datetime64("2012-05-20") and np.isnat(n[1]) and np.isnat(n[2])


def _expected_q1(sc, hw):
    """The true gap, disc by disc from the heatwave map alone: classes are set on day 1 of period k, levels are read
    in period k - 1, so a heatwave that began or ended in between dilutes the gap."""
    share = {0.0: [], 1.0: []}
    for j, r in enumerate(sc["refs"].itertuples()):
        iy, ix = storms.disc(LAT, LON, r.lat, r.lon, H.R_KM, sc["cells"])
        for k in range(1, len(sc["starts"]) - 2):
            c = sc["ref"]["cls"][k, j]
            if np.isfinite(c) and sc["ref"]["free"][2][k, j] and sc["ref"]["stratum"][k, j] >= 0:
                share[c].append(hw[k - 1][iy, ix].mean())
    return TAKE * (np.mean(share[1.0]) - np.mean(share[0.0]))


def test_known_effects_are_recovered(world):
    sc, field, hw = world
    t = HC.tests(field, None, sc, W)
    assert abs(t["Q1"]["estimate"] - _expected_q1(sc, hw)) < 0.005 and t["Q1"]["hi"] < 0
    want = GIVE[:2].mean()
    assert abs(t["Q2"]["estimate"] - want) < 0.02 and t["Q2"]["lo"] > 0
    assert abs(t["Q3"]["estimate"] - want) < 0.03
    lags = [x["estimate"] for x in t["Q4"]["lags"]]
    assert np.allclose(lags, GIVE, atol=0.02)
    assert t["counts"]["C"]["storms"] > 40


def test_balance_matches_the_areas_put_in(world):
    sc, field, hw = world
    q = HC.balance(field, None, HC.disc_values(field, sc), sc, W)
    years = sc["days"].sum() / 365.25
    area = sc["area"][sc["cells"]]
    lost = TAKE * ((hw[:, sc["cells"]] >= 0.5) * area * sc["days"][:, None]).sum() / years
    given = GIVE.sum() * 8 * sc["footprint_km2"].sum() / years
    assert abs(q["loss"]["estimate"] / lost - 1) < 0.05
    assert abs(q["gain"]["estimate"] / given - 1) < 0.15
    assert abs(q["ratio"]["estimate"] / (given / -lost) - 1) < 0.15 and q["readable"]


def test_cell_by_cell_gain_recovers_what_was_put_in(world):
    sc, field, hw = world
    c = HC.cell_by_cell(field, sc, W)
    q = HC.balance(field, None, HC.disc_values(field, sc), sc, W)
    for m in HC.MEASURES:
        assert abs(c[m]["first_two"]["estimate"] - GIVE[:2].mean()) < 0.015, m
        assert abs(c[m]["strength"]["estimate"] - GIVE.mean()) < 0.01, m
        assert abs(c[m]["ratio"]["estimate"] / q["ratio"]["estimate"] - 1) < 0.2, m
    h = HC.halves(HC.disc_values(field, sc), sc, HC.cell_sums(field, sc, 2), 200)
    assert list(h) == ["2012–2019", "2020–2026"]
    assert all(abs(x["cells"]["estimate"] - GIVE[:2].mean()) < 0.02 and x["Q1"]["hi"] < 0 for x in h.values())


def test_crossed_cells_count_once_per_storm(world):
    sc, _, _ = world
    r, s = HC.crossed(sc), sc["storm"]
    assert not r.duplicated(["sid", "cell"]).any() and (r["pre"] < r["post1"]).all()
    area = sc["area"][sc["cells"]][r["cell"]].sum()
    assert np.isclose(area, sc["footprint_km2"].sum(), rtol=1e-6)               # the same water the balance counts
    i = r["sid"].iloc[0]
    mine = s["sid"] == i
    assert r.loc[r["sid"] == i, "pre"].min() == s["pre"][mine].min()
    again = r[r["next_pre"] < len(sc["starts"])]
    after = r.set_index(["cell", "pre"]).index
    assert all((c, p) in after for c, p in zip(again["cell"][:50], again["next_pre"][:50]))


def test_the_change_ignores_where_the_water_started():
    """Storms that prefer poor water: the level is pulled down, the change is not."""
    sc, field, hw = _world(take=0.0, noise=0.03)
    poor = np.zeros_like(field)
    for x in HC.crossed(sc).itertuples():
        iy, ix = np.unravel_index(np.flatnonzero(sc["cells"].ravel())[x.cell], sc["cells"].shape)
        poor[max(x.pre - 1, 0):x.post1 + HC.LAGS, iy, ix] = -0.05
    c = HC.cell_by_cell(field + poor, sc, W)
    assert abs(c["change"]["first_two"]["estimate"] - 0.08) < 0.02
    assert abs(c["level"]["first_two"]["estimate"] - 0.03) < 0.02


def test_nothing_is_found_when_nothing_is_there():
    sc, field, _ = _world(take=0.0, give=np.zeros(8), seed=3)
    t = HC.tests(field, None, sc, W)
    assert all(abs(t[q]["estimate"]) < 0.01 for q in ("Q1", "Q2", "Q3"))
    c = HC.confirm(t)
    assert not t["Q4"]["readable"] and c["Q4"]["reading"] == "the balance could not be estimated"
    assert t["Q4"]["p"] == 1.0 and not c["Q4"]["clear"]


def test_placebo_is_near_zero_and_same_year_agrees(world):
    sc, field, hw = world
    v = HC.disc_values(field, sc)
    p = HC.placebo(v, sc, W)
    assert abs(p["Q2"]["estimate"]) < 0.012 and p["Q2"]["discs"] > 500
    s = HC.summary(HC.same_year_q1(v, sc, W))
    assert abs(s["estimate"] - _expected_q1(sc, hw)) < 0.006


def test_storm_resampling_keeps_the_estimate(world):
    sc, field, _ = world
    v = HC.disc_values(field, sc)
    Ws = HC.year_weights(len(sc["storm"]["sids"]), 300)
    a = HC.summary(HC.storm_minus_free(v, sc, W, 0))
    b = HC.summary(HC.storm_minus_free(v, sc, Ws, 0, by="sid"))
    assert np.isclose(a["estimate"], b["estimate"]) and b["lo"] < b["estimate"] < b["hi"]


def test_reading_of_the_tests():
    r = {"estimate": -0.1, "lo": -0.2, "hi": -0.05, "p": 0.001}
    t = {"Q1": r, "Q2": {"estimate": .1, "lo": .05, "hi": .2, "p": .001}, "Q3": {"estimate": .1, "lo": -.01, "hi": .2,
         "p": .07}, "Q4": {"estimate": .3, "lo": .1, "hi": .6, "p": .001, "readable": True}}
    c = HC.confirm(t)
    assert c["Q1"]["reading"] == c["Q2"]["reading"] == "as expected"
    assert c["Q3"]["reading"] == "no detectable effect"
    assert c["Q4"]["reading"] == "cyclones give back only part of what heatwaves take"
    t["Q4"].update(lo=0.6, hi=1.8, p=.4)
    assert HC.confirm(t)["Q4"]["reading"] == "we cannot tell which is larger"


def test_year_weights_are_whole_years():
    w = HC.year_weights(15, 50)
    assert w.shape == (51, 15) and (w[0] == 1).all() and (w[1:].sum(axis=1) == 15).all()


# ---------------------------------------------------------------- the water column

def test_ocean_grid_and_near_real_time_shift():
    from picopast import habitat_ocean as O

    x = np.arange(16, dtype=float).reshape(1, 4, 4)
    x[0, 0, 0] = np.nan
    x[0, 2:, 2:] = np.nan
    x[0, 2, 2] = 7.0                                                # one valid cell of four is not enough
    g = O.to_grid(x)
    assert np.isclose(g[0, 0, 0], (1 + 4 + 5) / 3) and np.isnan(g[0, 1, 1])

    starts, ends = H.calendar("2024-01-01", "2025-12-31")
    early = pd.date_range("2024-01-01", "2025-06-30")
    late = pd.date_range("2024-09-08", "2025-12-31")

    def truth(d):
        return np.full((len(d), 1, 1), 20.0) + 0.01 * d.dayofyear.to_numpy()[:, None, None]

    my = [(early[:300], truth(early[:300])), (early[290:], truth(early[290:]))]           # overlapping files
    nrt = [(late, truth(late) + 1.5)]                                                      # a constant bias
    v, shift, facts = O.combine(my, nrt, starts, ends, (1, 1))
    assert np.isclose(shift[0, 0], 1.5) and facts["overlap_days"] == 296
    want = [truth(pd.date_range(a, b)).mean() for a, b in zip(starts, ends)]
    assert np.allclose(v[:, 0, 0], want)                                                   # no step at 1 July 2025


def test_report_says_how_good_the_record_itself_is(tmp_path):
    from picopast.habitat_report import record_check

    f = tmp_path / "v.csv"
    assert record_check(f) == []                         # not computed: nothing is said, and nothing is made up
    f.write_text("split,skill,spearman,right_side,right_side_season\nspatial,0.40,0.91,0.88,0.81\ntemporal,0.35,0.83,0.87,0.80\n")
    line, = record_check(f)
    for words in ("error is 35% below", "(ρ 0.83)", "places held back, 40%", "87% of the held-back", "season alone 80%", "not a cell count"):
        assert words in line, words


def test_a_number_that_rounds_to_zero_has_no_sign():
    from picopast.habitat_report import num, pts

    assert num({"estimate": -0.001, "lo": -0.004, "hi": 0.012}) == "0.00 [0.00, +0.01]"
    assert pts({"estimate": -0.1512, "lo": -0.2, "hi": 0.0004}) == "\u221215.1 [\u221220.0, 0.0]"
    assert num({"estimate": 0.0004, "lo": 0.0, "hi": 0.2}, sign=False) == "0.00 [0.00, 0.20]"
