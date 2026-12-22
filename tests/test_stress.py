import numpy as np
import pandas as pd

from picopast import stress


def test_coarsen_mean_and_min_share():
    x = np.full((12, 12), np.nan)
    x[:6, :6] = 1.0                      # full tile
    x[:6, 6:] = np.nan
    x[0, 6] = 5.0                        # 1 of 36 valid: below 20%
    x[6:, :6] = 2.0
    x[6:, 6:] = 3.0
    c = stress.coarsen(x)
    assert c[0, 0] == 1.0 and np.isnan(c[0, 1]) and c[1, 0] == 2.0 and c[1, 1] == 3.0


def test_climatology_uses_baseline_and_neighbour_slots():
    starts = pd.date_range("2012-01-01", "2021-12-31", freq="8D")
    sl = stress.slots(starts)
    base = stress.baseline_mask(starts)
    x = np.where(base, 1.0, 100.0)[:, None, None] * np.ones((len(starts), 1, 1))
    clim = stress.climatology(x, sl, base)
    assert np.allclose(clim[np.isfinite(clim)], 1.0)    # test-period values never enter


def test_index_algebra_and_q10():
    sst, chl, poc = np.array([1.0]), np.array([-0.1]), np.array([-0.3])
    q2 = stress.squeeze(sst, chl, poc, 2.0)
    expected = 0.1 * np.log(2.0) - np.log(10.0) * (-0.2)
    assert np.allclose(q2, expected)
    assert stress.squeeze(sst, chl, poc, 3.0) > q2      # warmer than climatology: more demand at higher Q10
    assert np.isnan(stress.ln_supply(np.array([0.1]), np.array([np.nan]))[0])


def test_classify_regimes():
    sst = np.array([2.0, 2.0, 0.0, 0.0, np.nan])
    s = np.array([-0.5, 0.0, -0.5, 0.0, 0.0])
    code = stress.classify(sst, s, 1.0, -0.2)
    assert [stress.REGIMES[c] for c in code[:4]] == ["squeezed", "demand-stressed", "supply-stressed", "neutral"]
    assert code[4] == -1


def test_disc_means_min_share():
    field = np.zeros((2, 3, 3))
    field[1, :, :] = np.nan
    field[1, 0, 0] = 4.0
    idx = [np.arange(9)]
    m = stress.disc_means(field, idx)
    assert m[0, 0] == 0.0 and np.isnan(m[1, 0])          # 1 of 9 valid < 20%


def test_region_of():
    r = stress.region_of([10.0, 15.0, 2.0], [85.0, 70.0, 55.0], _Cfg())
    assert list(r) == ["Bay of Bengal", "central/eastern Arabian Sea", "rest of box"]


class _Cfg(dict):
    def __init__(self):
        super().__init__(regions={"bay_of_bengal": {"lat_min": 5, "lat_max": 22, "lon_min": 80, "lon_max": 95},
                                  "arabian_sea_central_east": {"lat_min": 8, "lat_max": 22, "lon_min": 62,
                                                               "lon_max": 75}})
