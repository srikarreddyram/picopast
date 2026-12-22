import numpy as np
import pandas as pd

from picopast import stress_storms as ss


def test_windows_follow_storm_table_rule():
    starts = pd.DatetimeIndex(pd.date_range("2020-01-01", periods=20, freq="8D"))
    ends = starts + pd.Timedelta(days=7)
    pre, post = ss.windows(starts, ends, pd.Timestamp("2020-02-05"))
    assert pre == 3 and post[:2] == [5, 6] and len(post) == 8


def test_change_decomposes_exactly():
    pre = ss.state(0.5, -0.1, -0.2, 2.0)
    post = ss.post_mean([ss.state(-1.0, 0.1, 0.0, 2.0), ss.state(-0.5, np.nan, 0.1, 2.0)])
    ch = ss.change(pre, post)
    assert np.isclose(ch["dQ"], ch["dlnD"] - ch["dlnS"])
    # the second post period has no supply, so it is left out of every component
    assert np.isclose(post["lnD"], ss.state(-1.0, 0.1, 0.0, 2.0)["lnD"])


def test_km_median():
    assert ss.km_median(np.array([8, 16, 24, 32]), np.array([True, True, True, True])) == 16
    assert np.isnan(ss.km_median(np.array([8, 16]), np.array([False, False])))


def test_recovery_and_h3_share():
    d = pd.DataFrame({"sid": ["a", "b", "c"], "heatwave": [1, 0, 0], "Q_pre_q2": [1.0, 1.0, 1.0]})
    for i in range(1, ss.N_POST + 1):
        d[f"post{i}_day_q2"] = 8 * i
    d["Q_post1_q2"] = [0.5, 0.5, 2.0]          # c is not relieved
    d["Q_post2_q2"] = [0.8, 1.2, 2.0]          # a still relieved, b recovered at post2
    for i in range(3, ss.N_POST + 1):
        d[f"Q_post{i}_q2"] = [1.5, 1.5, 2.0]
    rec = ss.recovery(d)
    assert list(rec["days"]) == [24, 16] and list(rec["event"]) == [True, True]
    out = ss.h3(d, n_boot=50)
    assert out["points"] == 2 and out["effect"] == 0.5


def test_diff_test_sign():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"sid": np.repeat(np.arange(60), 4), "heatwave": np.repeat(rng.integers(0, 2, 60), 4)})
    d["y"] = np.where(d["heatwave"] == 1, -1.0, 0.0) + rng.normal(0, 0.2, len(d))
    r = ss.diff_test(d, "y", n_boot=200)
    assert r["hi"] < 0 and abs(r["effect"] + 1) < 0.2
