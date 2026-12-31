"""Old refuges (rules: docs/accuracy_preregistration.md, Part W). A made-up sea in which it is known whether the old years had the same refuges."""

import numpy as np
import pytest

from picopast import old_refuges as O


def the_map(B=60):
    third = np.where(np.arange(B) % 3 == 0, 2, np.arange(B) % 3 - 1)
    sea = (np.arange(B) >= B // 2).astype(int)
    return {"loss": np.where(third == 2, 0.0, -0.4) + np.arange(B) * 1e-4, "third": third, "who": np.ones(B, bool), "sea": sea, "good": np.zeros(B, int)}


def era(refuge_loss: float, other_loss: float, seed: int, years: int = 10, step: float = 0.0, B: int = 60, m: int = 6):
    """Heatwaves take ``refuge_loss`` and ``other_loss`` in the squares of the map."""
    rng = np.random.default_rng(seed)
    per, T, N = 46, 46 * years, B * m
    year, place = np.repeat(np.arange(years), per), np.repeat(np.arange(B), m)
    hot = rng.random((T // 2, N)).repeat(2, axis=0) < 0.3
    p = 0.7 - hot * np.where(place % 3 == 0, refuge_loss, other_loss) + step * (year[:, None] >= years // 2)
    k = {"free": np.ones((T, N), bool), "area": np.ones(N), "year": year, "years": 1997 + np.arange(years), "n_years": years, "season": np.arange(T) % per * 4 // per,
         "place": place, "n_places": B, "place_sea": (np.arange(B) >= B // 2).astype(int)}
    return (rng.random((T, N)) < p).astype(float), hot, ~hot, k


def test_refuges_that_were_there_are_seen():
    r, _, _ = O.looked_at(the_map(), *era(0.05, 0.3, 1), shifts=range(1, 8), n_boot=200)
    assert r["gap"]["estimate"] == pytest.approx(0.25, abs=0.03) and r["gap"]["lo"] > 0 and r["rank"]["lo"] > 0
    assert r["refuges"]["estimate"] == pytest.approx(-0.05, abs=0.03) and r["places"] == 60


def test_refuges_that_were_not_there_are_not_seen():
    r, _, _ = O.looked_at(the_map(), *era(0.2, 0.2, 2), shifts=range(1, 8), n_boot=200)
    assert abs(r["gap"]["estimate"]) < 0.03 and r["gap"]["lo"] < 0 < r["gap"]["hi"]


def test_wearing_out_is_the_later_loss_minus_the_earlier():
    a = O.looked_at(the_map(), *era(0.05, 0.3, 3), shifts=range(1, 8), n_boot=200)
    b = O.looked_at(the_map(), *era(0.25, 0.5, 4), shifts=range(1, 8), n_boot=200, seed=1)
    t = O.later(a, b, "refuges")
    assert t["estimate"] == pytest.approx(-0.2, abs=0.04) and t["hi"] < 0
    assert O.gap_of(a, b)["estimate"] == pytest.approx(0, abs=0.04)


def test_left_out_years_and_periods_do_not_count():
    A, hot, normal, k = era(0.05, 0.3, 5)
    use, periods = k["years"] != 1998, k["year"] >= 3
    spoiled = np.where((k["year"][:, None] == 1) | ~periods[:, None], 99.0, A)
    x = [O.looked_at(the_map(), v, hot, normal, k, range(1, 3), use=use, periods=periods, n_boot=100)[0]["gap"]["estimate"] for v in (A, spoiled)]
    assert x[0] == pytest.approx(x[1])


def test_stronger_heatwaves_are_not_taken_for_worn_refuges():
    """The loss depends on strength alone; the later era only has more strong heatwaves."""
    eras = []
    for i, strong in enumerate((0.2, 0.8)):
        A, hot, normal, k = era(0.0, 0.0, 6 + i)
        rng = np.random.default_rng(i)
        warm = np.where(rng.random(hot.shape) < strong, 2.0, 1.0)
        A = A - np.where(hot, 0.2 * warm, 0)
        eras.append({"A": A, "hot": hot, "normal": normal, "k": k, "warm": warm, "use": np.ones(10, bool)})
    plain = [O.looked_at(the_map(), e["A"], e["hot"], e["normal"], e["k"], range(1, 5), n_boot=100) for e in eras]
    assert O.later(*plain, "refuges")["estimate"] == pytest.approx(-0.12, abs=0.03)
    assert O.equally_strong(the_map(), eras, np.array([1.5]), 100)["estimate"] == pytest.approx(0, abs=0.03)


@pytest.mark.parametrize("lo, w2, w3, words", [
    (-0.1, (1, True), (1, True), "no reading"), (0.1, (1, True), (1, True), "more than good places"), (0.1, (1, True), (1, False), "older than the map"),
    (0.1, (1, False), (1, True), "cannot be shown"), (0.1, (-1, True), (1, False), "does not hold")])
def test_the_readings_of_the_rule(lo, w2, w3, words):
    T = {n: {"estimate": e, "clear": c} for n, (e, c) in (("W2", w2), ("W3", w3))}
    assert words in O.reading({"gap": {"lo": lo}}, T)


def test_no_wearing_out_is_said_only_when_it_cannot_be_shown():
    assert O.reading_now({"estimate": -0.1, "clear": True}) == "refuges lose more than they did"
    assert O.reading_now({"estimate": -0.1, "clear": False}) == O.reading_now({"estimate": 0.1, "clear": True}) == "no wearing out can be shown"


def test_the_saved_map_is_taken_as_it_is():
    res = {"map": {"third": [2, 0, 1, -1], "usual": [0.9, 0.5, 0.6, float("nan")], "first": [0, -0.2, -0.1, float("nan")]}, "place_sea": [0, 0, 0, 0],
           "salinity": [33, 35, 34, float("nan")], "corner": [[5, 80]] * 4}
    m = O.saved_map(res)
    assert m["who"].tolist() == [True, True, True, False] and m["good"].tolist() == [2, 0, 1, -1] and m["fresh"].tolist() == [True, False, False, False]


def test_the_colour_ratio_rises_with_chlorophyll():
    clear_water = {"Rrs_443": np.array([0.010]), "Rrs_490": np.array([0.007]), "Rrs_510": np.array([0.004]), "Rrs_560": np.array([0.0015])}
    green_water = {"Rrs_443": np.array([0.002]), "Rrs_490": np.array([0.003]), "Rrs_510": np.array([0.0035]), "Rrs_560": np.array([0.003])}
    assert O.ratio(green_water)[0] > O.ratio(clear_water)[0] == pytest.approx(-np.log10(0.010 / 0.0015))


def test_made_up_maps_are_as_clumpy_as_asked():
    lat, lon = np.meshgrid(np.arange(16.0), np.arange(16.0), indexing="ij")
    xy = np.stack([lat.ravel(), lon.ravel()], axis=1)
    dist = np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(-1))
    x = np.linalg.cholesky(np.exp(-dist / 3) + 1e-9 * np.eye(256)) @ np.random.default_rng(0).standard_normal((256, 40))
    fit = np.array([O.clumps(x[:, i], xy, np.zeros(256, int)) for i in range(40)])
    alone = O.clumps(np.random.default_rng(1).standard_normal(256), xy, np.zeros(256, int))
    assert 1.5 < np.median(fit[:, 1]) < 4 and np.median(fit[:, 0]) > 0.7 and (alone[0] < 0.3 or alone[1] < 1)


def test_a_map_that_only_shares_its_clumps_is_found_out():
    m = the_map() | {"corner": np.stack([np.arange(60) // 10, np.arange(60) % 10], axis=1).astype(float)}
    maps, _ = O.clumpy_maps(m, 200)
    use = np.ones(10, bool)
    true, none = (O.by_luck(m, *era(a, b, 8), use, maps)["gap"]["as_good"] for a, b in ((0.05, 0.3), (0.2, 0.2)))
    assert true == 0 and none > 0.05
