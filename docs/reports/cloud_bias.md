# Cloud selection bias in post-storm chlorophyll (WP5.1)

Generated 2026-12-22 by `picopast cloud-bias`. Rules: `docs/cloud_bias_preregistration.md` (committed before any value here was computed). Robustness check: the final heatwave-bloom verdict stands by its own rule.

## Q1: who loses a usable bloom

Pooled final-test points with heatwave class 0 or 1: 6740 points, 484 storms.

| split | group | missing share | points |
| --- | --- | --- | --- |
| hw | heatwave | 15% | 1066 |
| hw | normal | 10% | 5674 |
| wind_band | 34-63 kt | 12% | 4381 |
| wind_band | >= 64 kt | 9% | 2359 |
| season | SIO early | 9% | 2274 |
| season | SIO late | 3% | 2971 |
| season | SIO other | 10% | 331 |
| season | other | 61% | 41 |
| season | post-monsoon | 19% | 740 |
| season | pre-monsoon | 65% | 383 |
| basin | Arabian Sea | 47% | 493 |
| basin | Bay of Bengal | 26% | 671 |
| basin | South Indian Ocean | 6% | 5576 |
| era | modis | 12% | 2471 |
| era | viirs | 10% | 4269 |

- **Missing share, heatwave minus normal:** +5.5 points [-1.5, +13.2] (95%, storms resampled). Heatwave 15%, normal 10%.
- **Adjusted** (wind, speed, |lat|, basin, era, season): -0.6 points [-5.2, +4.5].
- **Reading (pre-registered):** missingness does not detectably differ by heatwave class.

## Q2: relaxed window (pre searched back up to 24 days; post = first three periods)

| | usable points | usable storms | T1 heatwave effect (log10, 99%) | verdict |
| --- | --- | --- | --- | --- |
| original window | 6013 | 451 | -0.008 [-0.030, +0.014] | no meaningful effect |
| relaxed window | 6463 | 464 | -0.007 [-0.026, +0.011] | no meaningful effect |
| relaxed, North Indian Ocean VIIRS only | 590 | | -0.057 [-0.136, +0.017] | inconclusive |

- The relaxed window's missing share, heatwave minus normal: +8.3 points [+1.9, +15.7].
- **Verdict unchanged** under the relaxed window.
- The original-window row is recomputed with this script's pooled table and matches the final test's T1. Usable points include rows the T1 fit later drops for missing covariates.
- Self-check: this code with the original windows reproduces the stored bloom on 551 North VIIRS primary points (largest difference 0.0; rows valid in only one: 0).

Not rerun: T4 (storm minus no-storm control), whose control uses the fixed windows.
