# Ecosystem energy stress index (WP2)

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-22 by `picopast stress-index`. Rules: `docs/stress_index_preregistration.md` (committed before any value here was computed).

**What this is.** Hypothesised ecosystem energy stress: demand (SST through the Q10 rule) against supply (chlorophyll-a and POC), each against its own 2012-2019 seasonal climatology. No fauna data are used; nothing here measures an effect on animals.

**Circularity.** Heatwaves are defined from SST and demand is built from SST, so demand is high in heatwaves by construction. Supply and the net change are the informative parts.

## Data

- 674 VIIRS SNPP 8-day periods (2012-01 to 2026-09): 368 baseline (2012-2019, every climatology and threshold), 306 test (2020-2026).
- Valid share of ocean cell-periods (0.25°): sst 100%, chl 72%, poc 72%, kd 72%, par 100%.

## Redundancy (baseline cell-periods)

| | sst | chl | poc | kd | par |
| --- | --- | --- | --- | --- | --- |
| sst | +1.00 | -0.36 | -0.34 | -0.34 | +0.01 |
| chl | -0.36 | +1.00 | +0.91 | +0.91 | +0.04 |
| poc | -0.34 | +0.91 | +1.00 | +0.94 | +0.01 |
| kd | -0.34 | +0.91 | +0.94 | +1.00 | -0.01 |
| par | +0.01 | +0.04 | +0.01 | -0.01 | +1.00 |

- Rows with all five valid: 3,708,417.
- PCA explained variance: 60%, 20%, 16%, 2%, 1%.
- PC1 loadings: sst -0.29, chl +0.55, poc +0.56, kd +0.55, par +0.01.
- Pre-registered rule: Kd490 is redundant with chlorophyll if |r| > 0.8: **redundant** (r = +0.91). Supply uses chl and POC only, as fixed in advance.
- chl and POC: r = +0.91. Supply is their mean, so they are not counted twice.

## Thresholds (baseline 150 km reference discs, per region)

| setting (P_d / P_s) | region | SST' above (°C) | S' below (log10) |
| --- | --- | --- | --- |
| 90/20 (primary) | Bay of Bengal | +0.51 | -0.053 |
| 90/20 (primary) | central/eastern Arabian Sea | +0.60 | -0.069 |
| 90/20 (primary) | rest of box | +0.62 | -0.060 |
| 80/20 | Bay of Bengal | +0.33 | -0.053 |
| 80/20 | central/eastern Arabian Sea | +0.41 | -0.069 |
| 80/20 | rest of box | +0.39 | -0.060 |
| 95/20 | Bay of Bengal | +0.67 | -0.053 |
| 95/20 | central/eastern Arabian Sea | +0.76 | -0.069 |
| 95/20 | rest of box | +0.81 | -0.060 |
| 90/10 | Bay of Bengal | +0.51 | -0.085 |
| 90/10 | central/eastern Arabian Sea | +0.60 | -0.104 |
| 90/10 | rest of box | +0.62 | -0.093 |
| 90/30 | Bay of Bengal | +0.51 | -0.034 |
| 90/30 | central/eastern Arabian Sea | +0.60 | -0.044 |
| 90/30 | rest of box | +0.62 | -0.038 |

## Regime frequencies (reference discs)

| setting | region | period | neutral | supply-stressed | demand-stressed | squeezed |
| --- | --- | --- | --- | --- | --- | --- |
| 90/20 | Bay of Bengal | baseline | 74.1% | 15.0% | 5.9% | 5.0% |
| 90/20 | Bay of Bengal | test | 52.9% | 18.0% | 16.0% | 13.0% |
| 90/20 | central/eastern Arabian Sea | baseline | 74.8% | 14.9% | 5.2% | 5.1% |
| 90/20 | central/eastern Arabian Sea | test | 56.5% | 15.4% | 13.9% | 14.2% |
| 90/20 | rest of box | baseline | 75.1% | 15.2% | 4.9% | 4.8% |
| 90/20 | rest of box | test | 65.0% | 16.6% | 8.2% | 10.2% |
| 90/20 | all | baseline | 74.8% | 15.1% | 5.2% | 4.9% |
| 90/20 | all | test | 61.2% | 16.7% | 10.7% | 11.4% |
| 80/20 | all | baseline | 68.1% | 11.6% | 11.9% | 8.4% |
| 80/20 | all | test | 52.3% | 11.4% | 19.6% | 16.8% |
| 95/20 | all | baseline | 77.7% | 17.3% | 2.3% | 2.7% |
| 95/20 | all | test | 66.1% | 20.6% | 5.8% | 7.6% |
| 90/10 | all | baseline | 83.1% | 6.8% | 6.9% | 3.2% |
| 90/10 | all | test | 69.5% | 8.4% | 14.1% | 8.0% |
| 90/30 | all | baseline | 66.0% | 23.9% | 4.0% | 6.1% |
| 90/30 | all | test | 53.7% | 24.2% | 8.5% | 13.6% |

Baseline frequencies follow from the percentile rule (about 10% demand-high, 20% supply-low); the test-period rows show how often the same thresholds are crossed after 2019. That rise is descriptive and mixes the warming trend (demand) with any drift in VIIRS SNPP chlorophyll-a and POC (supply); sensor drift was found earlier in the SNPP cyanobacteria records, so it cannot be ruled out here. The storm tests do not depend on it: they compare each storm with controls from the same calendar periods.

## Maps and seasonal cycle

![maps](figures/stress_index_maps.png)

![seasonal cycle](figures/stress_index_seasonal.png)

Seasonal cycles are of anomalies, so a flat line near zero is expected in the baseline years; the test years show departures from 2012-2019.
