import numpy as np
import pandas as pd

from picopast import cloud_bias


def test_windows_pick_latest_pre_and_first_posts():
    starts = pd.date_range("2020-01-01", periods=10, freq="8D")
    ends = starts + pd.Timedelta(days=7)
    pre, post = cloud_bias.windows(pd.DatetimeIndex(starts), pd.DatetimeIndex(ends), pd.Timestamp("2020-02-05"))
    # D0 - 2 = 2020-02-03: periods ending on or before it are 0..3 (period 3 ends 2020-02-01)
    assert pre == [3, 2, 1]
    # first periods starting on or after 2020-02-06: period 5 starts 2020-02-10
    assert post == [5, 6, 7]


def test_combine_uses_first_valid_pre_and_mean_of_valid_posts():
    assert cloud_bias.combine([np.nan, 0.1, 0.5], [0.3, np.nan, 0.5]) == 0.4 - 0.1
    assert np.isnan(cloud_bias.combine([np.nan], [0.2]))
    assert np.isnan(cloud_bias.combine([0.1], [np.nan, np.nan]))


def test_boot_diff_recovers_share_difference():
    rng = np.random.default_rng(0)
    n = 400
    d = pd.DataFrame({"sid": np.repeat(np.arange(80), 5), "heatwave": np.repeat(rng.integers(0, 2, 80), 5)})
    d["missing"] = (rng.random(n) < np.where(d["heatwave"] == 1, 0.6, 0.3)).astype(float)
    r = cloud_bias.boot_diff(d, "missing", n_boot=200)
    assert r["lo"] < r["effect"] < r["hi"]
    assert 0.15 < r["effect"] < 0.45
