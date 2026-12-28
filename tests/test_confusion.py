"""Confusion matrices: counts, scores, intervals and thirds on small hand-made cases."""

from __future__ import annotations

import numpy as np
import pytest

from picopast import confusion as C


def test_tally_and_scores_by_hand():
    truth = np.array([1, 1, 1, 0, 0, 0, 0, np.nan, 1])
    guess = np.array([1, 1, 0, 1, 0, 0, 0, 1, np.nan])
    c = C.tally(truth, guess)
    assert c.tolist() == [[2, 1, 1, 3]]                          # true yes, false yes, missed yes, true no
    s = C.scores(c[0])
    assert s["right"] == pytest.approx(5 / 7)
    assert s["hit"] == pytest.approx(2 / 3) and s["no_caught"] == pytest.approx(3 / 4)
    assert s["balanced"] == pytest.approx((2 / 3 + 3 / 4) / 2)
    assert s["precision"] == pytest.approx(2 / 3) and s["f1"] == pytest.approx(2 / 3)
    assert s["mcc"] == pytest.approx((2 * 3 - 1 * 1) / np.sqrt(3 * 3 * 4 * 4))


def test_a_guess_that_never_says_yes_looks_right_but_scores_nothing():
    truth = np.r_[np.ones(5), np.zeros(95)]
    m = C.matrix("x", "p", truth, np.zeros(100), np.arange(100) // 5, yes="y", truth="t", guess="g", unit="u", blocks="b", n_boot=200)
    assert m.score["right"]["estimate"] == pytest.approx(0.95) == pytest.approx(m.constant)
    assert m.score["balanced"]["estimate"] == pytest.approx(0.5) and m.score["hit"]["estimate"] == 0
    assert np.isnan(m.score["mcc"]["estimate"]) and np.isnan(m.score["precision"]["estimate"])


def test_blocks_are_redrawn_whole_and_rivals_use_the_same_cases():
    rng = np.random.default_rng(1)
    block = np.repeat(np.arange(20), 50)
    truth = rng.random(1000) < 0.4
    good = rng.random(20)[block] > 0.2                           # whole blocks are right or wrong together
    guess = np.where(good, truth, ~truth).astype(float)
    guess[:10] = np.nan
    kw = dict(yes="y", truth="t", guess="g", unit="u", blocks="b", n_boot=500)
    whole = C.matrix("x", "p", truth, guess, block, rivals={"always no": np.zeros(1000)}, **kw)
    alone = C.matrix("x", "p", truth, guess, np.arange(1000), **kw)
    r, q = whole.score["right"], alone.score["right"]
    assert r["lo"] < r["estimate"] < r["hi"] and (r["hi"] - r["lo"]) > 3 * (q["hi"] - q["lo"])
    assert whole.n == 990 and whole.n_blocks == 20
    assert whole.rivals["always no"]["right"] == pytest.approx(1 - truth[10:].mean())


def test_strata_keep_their_own_number_of_blocks():
    strata = np.array([0, 0, 0, 1, 1])
    W = C.draws(5, 300, strata=strata)
    assert W[0].tolist() == [1] * 5
    assert (W[:, :3].sum(axis=1) == 3).all() and (W[:, 3:].sum(axis=1) == 2).all()


def test_strata_follow_the_blocks_through_missing_values():
    truth, guess = np.array([1, 0, 1, 0, 1, 0.0]), np.array([1, 0, np.nan, 1, 1, 0.0])
    m = C.matrix("x", "p", truth, guess, np.arange(6), yes="y", truth="t", guess="g", unit="u", blocks="stations", n_boot=300,
                 strata=np.array(["a", "a", "a", "b", "b", "b"]))
    assert m.n == 5 and m.n_blocks == 5 and m.score["right"]["estimate"] == pytest.approx(0.8)
    assert m.score["right"]["lo"] >= 0.4 - 1e-9                    # cruise "a" is always right, so 2 of 5 at the least


def test_thirds_puts_low_middle_high_in_order():
    n = C.thirds([0, 1, 2, 3, np.nan], [0, 5, 2, 0, 1], (0.5, 2.5), (0.5, 2.5))
    assert n.tolist() == [[1, 0, 0], [0, 1, 1], [1, 0, 0]]


def test_counts_from_other_waters_are_told_beside_chlorophyll():
    from picopast.confusion_report import other_waters

    def m(right, chl):
        return {"score": {"right": {"estimate": right, "lo": right - 0.1, "hi": right + 0.05}}, "rivals": {"chlorophyll alone": {"right": chl}}}
    by = {"Tara Pacific, 2016–2018, picoeukaryotes": m(0.85, 0.79)}
    assert other_waters({}) == []
    assert other_waters(by) == ["- Learned in our two seas and tried elsewhere, the colour rule puts 85% [75–90%] of the stations in the Pacific on the right "
                                "side. Plain chlorophyll gets 79%."]
    by["South China Sea, 2006–2012, picoeukaryotes"] = m(0.68, 0.62)
    assert "68% [58–73%] of the stations in the South China Sea" in other_waters(by)[0] and "gets 79% and 62%." in other_waters(by)[0]
