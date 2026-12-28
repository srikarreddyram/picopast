"""More satellites, other seas and model settings: the parts that decide something, on small made-up cases."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from picopast import accuracy_report as A
from picopast import model_settings as S
from picopast import new_inputs as N
from picopast import other_seas as C
from picopast import reconstruct as R
from picopast.confusion import draws

STARTS = pd.date_range("2024-03-05", periods=20, freq="8D")


# ---------------------------------------------------------------- Part B

def test_window_mean_uses_the_valid_pixels_only():
    a = np.arange(25, dtype=float).reshape(5, 5)
    a[2, 2] = np.nan
    m = N.window_mean(a, 3)
    assert m[2, 2] == pytest.approx(np.mean([6, 7, 8, 11, 13, 16, 17, 18]))      # the pixel itself is missing
    assert m[0, 0] == pytest.approx(np.mean([0, 1, 5, 6]))                       # the edge has fewer neighbours
    assert np.isnan(N.window_mean(np.full((5, 5), np.nan), 3)).all()


def test_time_parts_test_every_period_once_and_leave_a_gap():
    time = np.repeat(STARTS.to_numpy(), 3)
    tested = np.zeros(time.size, int)
    for tr, te in N.time_parts(time, 5):
        a, b = time[te].min() - np.timedelta64(8, "D"), time[te].max() + np.timedelta64(8, "D")
        assert not ((time[tr] >= a) & (time[tr] <= b)).any()                     # neither the part nor the period beside it
        tested[te] += 1
    assert (tested == 1).all()


def test_a_candidate_must_win_in_both_tests_and_clearly():
    rng = np.random.default_rng(0)
    y, block = rng.normal(size=4000), np.repeat(np.arange(40), 100)
    noise, W, middle = rng.normal(size=4000), draws(40, 300), np.zeros(4000)
    base, better, season = y + 0.50 * noise, y + 0.45 * noise, np.zeros(4000)
    same = N.compare(y, base, base, season, middle, block, W)
    good = N.compare(y, base, better, season, middle, block, W)
    assert same["error_cut"]["estimate"] == 0 and good["error_cut"]["estimate"] == pytest.approx(0.10)
    assert good["error_cut"]["lo"] > 0 and good["right"]["estimate"] > same["right"]["estimate"]
    assert N.passes({"places": good, "times": good}) and not N.passes({"places": good, "times": same})
    small = {**good, "error_cut": {"estimate": 0.029, "lo": 0.02, "hi": 0.04}}
    assert not N.passes({"places": good, "times": small})                        # 2.9% is not 3%


def test_the_simplest_of_the_equally_good_candidates_is_taken():
    def r(error, ok=True):
        return {"places": {"rmse": error}, "times": {"rmse": error}, "passes": ok}
    assert N.choose({"neighbours": r(0.1005), "aqua": r(0.1100), "all": r(0.1000)}) == "neighbours"
    assert N.choose({"neighbours": r(0.1050), "aqua": r(0.1100), "all": r(0.1000)}) == "all"
    assert N.choose({"neighbours": r(0.09, ok=False), "noaa20": r(0.08)}) is None      # NOAA-20 is information only


def test_an_archive_that_ends_early_counts_as_complete():
    starts = pd.date_range("2026-04-07", periods=10, freq="8D")
    inside = int((starts <= N.LAST["aqua"]).sum())
    ready, exists = N.complete({"neighbours": 10, "aqua": inside, "occci": 4, "noaa20": 10}, starts)
    assert exists["aqua"] == inside < 10 and "aqua" in ready
    assert "occci" not in ready and "all" not in ready


# ---------------------------------------------------------------- Part C

def test_the_south_china_sea_mask():
    lat, lon = np.array([3.0, 8.5, 10.0, 15.0, 22.0]), np.array([102.0, 112.0, 115.0, 118.0, 120.5])
    m = pd.DataFrame(C.scs_mask(lat, lon), index=lat, columns=lon)
    assert m.loc[15.0, 115.0] and m.loc[15.0, 118.0] and m.loc[22.0, 118.0] and m.loc[3.0, 112.0]
    assert not m.loc[8.5, 120.5] and not m.loc[3.0, 118.0]                       # Sulu Sea, Celebes Sea
    assert not m[102.0].any()                                                    # Gulf of Thailand


def seas_table(link: float, n: int = 60) -> pd.DataFrame:
    """Three seas whose target follows one colour ratio with strength `link`; each sea has its own level."""
    rng = np.random.default_rng(3)
    parts = []
    for k, sea in enumerate(C.SEAS):
        for t in STARTS:
            v = {f"rrs{b}": rng.uniform(1e-3, 1e-2, n).astype(np.float32) for b in R.BANDS} | {"par": rng.uniform(30, 55, n).astype(np.float32)}
            d = R.features(v, np.zeros(n, np.float32), rng.uniform(5, 20, n), rng.uniform(60 + 20 * k, 70 + 20 * k, n), t)
            parts.append(d.assign(peuk=link * d["r486_551"] + k + rng.normal(0, 0.05, n), sea=sea, time=t, month=t.month, seen=n))
    return pd.concat(parts, ignore_index=True)


@pytest.fixture
def small_models(monkeypatch):
    lgbm = R._lgbm
    monkeypatch.setattr(R, "_lgbm", lambda *a, **k: lgbm(n_estimators=40).set_params(num_leaves=8, min_child_samples=20, n_jobs=1, learning_rate=0.2))


def test_an_index_carries_over_only_where_there_is_something_to_carry(small_models):
    e = C.estimates(seas_table(-1.0))
    away = C.score(e, "colour, Arabian Sea", C.AWAY, 300)
    assert away["carries_over"] and away["rho"]["estimate"] > 0.8
    assert away["bias"] == pytest.approx(-2.0, abs=0.2)                          # the level is wrong, the ranking is not
    assert away["fixed_balanced"]["estimate"] < 0.6 < away["balanced"]["estimate"]
    none = C.score(C.estimates(seas_table(0.0)), "colour, Arabian Sea", C.AWAY, 300)
    assert not none["carries_over"]


def test_no_model_learns_from_the_tested_months_or_from_the_wrong_sea(monkeypatch):
    t, seen = seas_table(-1.0, n=5), []

    class Spy:
        def fit(self, X, y):
            seen.append(X.index)
            self.mean = float(np.mean(y))
            return self

        def predict(self, X):
            return np.full(len(X), self.mean)

    monkeypatch.setattr(R, "_lgbm", Spy)
    C.estimates(t)
    folds = list(N.time_parts(t["time"].values))
    assert len(seen) == len(folds) * len(C.MODELS)
    for k, rows in enumerate(seen):
        teachers, _ = list(C.MODELS.values())[k % len(C.MODELS)]
        assert set(t.loc[rows, "sea"]) == set(teachers)
        assert not set(t.loc[rows, "time"]) & set(t.iloc[folds[k // len(C.MODELS)][1]]["time"])


def test_rho_interval_starts_from_spearmans_rho():
    from scipy.stats import spearmanr

    rng = np.random.default_rng(5)
    x = rng.normal(size=600)
    y = x + rng.normal(size=600)
    r = C.rho_interval(x, y, np.repeat(np.arange(12), 50), draws(12, 200))
    assert r["estimate"] == pytest.approx(spearmanr(x, y)[0]) and r["lo"] < r["estimate"] < r["hi"]


# ---------------------------------------------------------------- Part E

def test_values_between_cells_are_exact_on_a_plane_and_skip_missing_cells():
    glat, glon = np.arange(-89.5, 90), np.arange(-179.5, 180)
    plane = 2 * glat[:, None] + 3 * glon[None, :]
    assert S.between(plane, glat, glon, [10.0, 12.3], [60.0, 88.8]) == pytest.approx([200.0, 291.0])
    plane[glat == 10.5, :] = np.nan                                              # land to the north: the value comes from the south
    assert S.between(plane, glat, glon, [10.0], [60.0]) == pytest.approx([2 * 9.5 + 180])
    assert np.isnan(S.between(np.full((180, 360), np.nan), glat, glon, [0.0], [0.0])).all()


def test_edge_jump_sees_tiles():
    lon = np.arange(50 + 1 / 48, 60, 1 / 24)
    rng = np.random.default_rng(0)
    slope = np.tile(lon, (20, 1)) + 1e-3 * rng.random((20, lon.size))
    assert S.edge_jump(slope, lon) == pytest.approx(1.0, abs=0.05)
    assert S.edge_jump(slope + 5 * np.floor(lon), lon) > 50


@pytest.mark.parametrize("name", [S.PRESENT, "small", *S.OTHERS])
def test_every_kind_of_model_can_be_fitted(name):
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.random((600, 4)), columns=list("abcd"))
    y = 3 * X["a"].to_numpy() + 0.05 * rng.normal(size=600)
    X.iloc[::50, 1] = np.nan                                                     # some ratios cannot be formed
    p = S.make(name).fit(X.iloc[:500], y[:500]).predict(X.iloc[500:])
    assert p.shape == (100,) and np.isfinite(p).all()


def test_ranking_and_forecast_table():
    done = {S.PRESENT: {"places": 0.10, "times": 0.20}, "a": {"places": 0.09, "times": 0.20}, "b": {"places": 0.12, "times": 0.20}}
    order = S.ranking(done)
    assert list(order.index) == ["a", S.PRESENT, "b"] and order["a"] == pytest.approx(0.95)
    one = {"right": 80, "n": 100, "season_sse": 14.0, "season_right": 70}
    f = S.forecast_table({f"1|{p}|{n}": {"sse": s, **one} for p, n, s in (("x", S.PRESENT, 10), ("y", S.PRESENT, 10), ("x", "a", 9), ("y", "a", 10.5))})
    a = f.set_index("name").loc["a"]
    assert a["cut"] == pytest.approx(1 - 19.5 / 20) and a["parts_better"] == 1 and a["brier"] == pytest.approx(19.5 / 200)


# ---------------------------------------------------------------- what the reports say

def result(cut: float, lo: float) -> dict:
    x = {"rmse": 0.13, "error_cut": {"estimate": cut, "lo": lo, "hi": cut + 0.01}, "right": {"estimate": 0.88, "lo": 0.87, "hi": 0.89}, "right_season": 0.8}
    return {"places": x, "times": x, "seen": {"neighbours": 1.0}}


def test_the_summary_follows_the_result(tmp_path, monkeypatch):
    base = {"group": "peuk", "pixels": 100, "periods": 115, "coverage": {"neighbours": 115}, "exists": {"neighbours": 115}, "missing": []}
    for cut, chosen, word in ((0.05, "neighbours", "**Yes.** With neighbouring pixels"), (0.02, None, "None of the 1 candidates")):
        res = base | {"chosen": chosen, "candidates": {"present": result(0, 0) | {"seen": {}}, "neighbours": result(cut, cut - 0.01) | {"passes": bool(chosen)}}}
        assert word in "\n".join(A.new_inputs_lines(res))
    monkeypatch.setattr(N, "OUT", tmp_path)
    monkeypatch.setattr(A, "NEW_INPUTS", tmp_path / "new_inputs.md")
    monkeypatch.setattr("picopast.habitat_report.FIG", tmp_path)
    (tmp_path / "results_peuk.json").write_text(json.dumps(res))
    text = A.report_new_inputs(None).read_text()
    assert "less than 3% lower: 2.0% on places and 2.0% on times" in text and (tmp_path / "new_inputs.png").exists()


def test_the_other_seas_sentence_follows_the_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "OUT", tmp_path)

    def x(ok):
        r = {"estimate": 0.7, "lo": 0.65, "hi": 0.75}
        return {"rho": r, "right": r, "balanced": r if ok else {"estimate": 0.55, "lo": 0.45, "hi": 0.6}, "season_balanced": 0.6, "season_right": 0.6,
                "carries_over": ok}
    for ok, word in ((True, "**The index carries over to the South China Sea.**"), (False, "**The index does not carry over")):
        res = {"scores": {m: {s: x(ok) for s in C.SEAS} for m in C.MODELS}}
        text = "\n".join(A.other_seas_lines(res))
        assert word in text and "a model and not a count" in text and "a check of their own" in text
    r = {"rho": 0.5, "lo": 0.3, "hi": 0.7, "n": 200}
    for verdict, word in (("consistent", "they agree with the colour rule"), ("not consistent", "they do not agree"), ("inconclusive", "they cannot settle it")):
        group = {"verdict": verdict, "all": {"index": r, "chl": r}, "deep": {"index": r | {"rho": 0.31}, "chl": r | {"rho": 0.29}}}
        (tmp_path / "ship_checks_new.json").write_text(json.dumps({"south": {"groups": {"peuk": group}}}))
        text = "\n".join(A.other_seas_lines(res))
        assert word in text and "200 stations; plain chlorophyll 0.50 [0.30, 0.70]; where the sea is deeper than 200 m, 0.31 and 0.29;" in text
