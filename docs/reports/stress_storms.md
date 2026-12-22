# Storms, marine heatwaves and ecosystem energy stress (WP3)

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-22 by `picopast stress-storms`. Rules: `docs/stress_index_preregistration.md`, section 4 (committed before any value here was computed).

Hypothesised ecosystem energy stress, not a measured effect on animals. Associations, not causes. Demand is built from SST and heatwaves are defined from SST, so the demand rows are partly true by construction; supply and the net change carry the information.

Sample: 896 primary storm points (83 storms, North Indian Ocean 2012-2026); 267 heatwave and 482 normal points. Valid pre-storm squeeze: 707; valid change: 560; with a no-storm control: 520. Intervals: 95%, storms resampled. Units: natural log (Q10 = 2 unless stated).

## Confirmatory tests (Holm across four)

| test | statistic | estimate [95%] | Holm p | passes (Q10 = 2) | passes (Q10 = 3) |
| --- | --- | --- | --- | --- | --- |
| H1-S | pre-storm ln S, heatwave minus normal (< 0) | -0.116 [-0.189, -0.037] | 0.012 | yes | yes |
| H2a | storm minus control change in Q (< 0) | -0.403 [-0.510, -0.289] | 0.002 | yes | yes |
| H2b | that change, heatwave minus normal (< 0) | +0.034 [-0.154, +0.213] | 0.760 | no | no |
| H3 | share of relieved points still relieved at post2 (> 0.5) | +0.87 [+0.81, +0.93] | 0.002 | yes | yes |

## H1: the pre-storm state

| | heatwave | normal | heatwave minus normal |
| --- | --- | --- | --- |
| squeeze Q | +0.163 | -0.015 | +0.178 [+0.095, +0.255] |
| demand ln D (by construction) | +0.061 | -0.001 | +0.061 [+0.049, +0.072] |
| supply ln S | -0.102 | +0.014 | -0.116 [-0.189, -0.037] |

Adjusted for wind, speed, |lat|, basin and season, ln S heatwave minus normal: -0.115 [-0.188, -0.022].

## H2: change after the storm (post minus pre)

| component | storm | no-storm control | storm minus control (H2a) | heatwave minus normal (H2b) |
| --- | --- | --- | --- | --- |
| squeeze Q | -0.358 [-0.445, -0.269] | +0.038 [+0.004, +0.072] | -0.403 [-0.510, -0.289] | +0.034 [-0.154, +0.213] |
| demand ln D | -0.040 [-0.052, -0.028] | +0.007 [+0.003, +0.011] | -0.042 [-0.056, -0.028] | -0.010 [-0.031, +0.010] |
| supply ln S | +0.318 [+0.235, +0.398] | -0.031 [-0.063, -0.000] | +0.361 [+0.255, +0.459] | -0.044 [-0.214, +0.137] |

Adjusted H2b (squeeze): +0.112 [-0.066, +0.284]. The supply row's chlorophyll half restates the storm table's bloom; it is not a new test of the final heatwave-bloom verdict, which stands.

## H3: how long the relief lasts

- Relieved at post1 and still relieved at post2: 87% [81%, 93%] of 418 points.
- Recovery time (days from D0 to the first valid period with Q back to its pre-storm value; Kaplan-Meier median):
  - all: not reached (250 of 522 recovered within the window).
  - heatwave: not reached (56 of 160 recovered within the window).
  - normal: 50 days (166 of 290 recovered within the window).

Reading (written after the run, not a test): heatwave points start from a raised squeeze, so a return to that pre-storm level is not expected once the heatwave has ended. The longer recovery over heatwaves is descriptive only.

## Regime transitions (descriptive, primary thresholds)

**heatwave** (148 points; rows pre-storm, columns post-storm)

| pre \ post | neutral | supply-stressed | demand-stressed | squeezed |
| --- | --- | --- | --- | --- |
| neutral | 15 | 0 | 0 | 1 |
| supply-stressed | 12 | 1 | 0 | 0 |
| demand-stressed | 47 | 0 | 2 | 0 |
| squeezed | 55 | 9 | 5 | 1 |

**normal** (339 points; rows pre-storm, columns post-storm)

| pre \ post | neutral | supply-stressed | demand-stressed | squeezed |
| --- | --- | --- | --- | --- |
| neutral | 242 | 11 | 4 | 0 |
| supply-stressed | 55 | 6 | 0 | 1 |
| demand-stressed | 15 | 0 | 3 | 0 |
| squeezed | 2 | 0 | 0 | 0 |

Share of points demand-stressed or squeezed after the storm: storm +0.05 [+0.02, +0.09], control +0.16 [+0.12, +0.21], storm minus control -0.11 [-0.16, -0.06]; heatwave minus normal -0.30 [-0.48, -0.14].

Reading (written after the run, not a test): points selected as squeezed or demand-stressed before the storm tend to leave those states anyway (regression to the mean, and heatwaves end). The control column, from the same discs and calendar periods with the same heatwave class, carries part of that; the transitions are descriptive.

## H4 (exploratory): groups

| record | Spearman ρ [95%] | points |
| --- | --- | --- |
| picoeukaryotes (relative index) VIIRS record vs dQ_q2 | -0.73 [-0.84, -0.59] | 536 |
| picoeukaryotes (relative index) PACE MOANA vs dQ_q2 | -0.70 [-0.81, -0.23] | 33 |
| picoeukaryotes (relative index) VIIRS record vs dlnS_q2 | +0.74 [+0.60, +0.85] | 536 |
| picoeukaryotes (relative index) PACE MOANA vs dlnS_q2 | +0.70 [+0.19, +0.82] | 33 |
| Synechococcus (EXPLORATORY) VIIRS record vs dQ_q2 | -0.41 [-0.58, -0.22] | 536 |
| Synechococcus (EXPLORATORY) PACE MOANA vs dQ_q2 | -0.12 [-0.65, +0.65] | 33 |
| Synechococcus (EXPLORATORY) VIIRS record vs dlnS_q2 | +0.45 [+0.27, +0.60] | 536 |
| Synechococcus (EXPLORATORY) PACE MOANA vs dlnS_q2 | +0.10 [-0.63, +0.62] | 33 |
| Prochlorococcus (EXPLORATORY) VIIRS record vs dQ_q2 | +0.62 [+0.49, +0.73] | 536 |
| Prochlorococcus (EXPLORATORY) PACE MOANA vs dQ_q2 | -0.47 [-0.77, +0.33] | 33 |
| Prochlorococcus (EXPLORATORY) VIIRS record vs dlnS_q2 | -0.63 [-0.74, -0.50] | 536 |
| Prochlorococcus (EXPLORATORY) PACE MOANA vs dlnS_q2 | +0.48 [-0.15, +0.80] | 33 |

Tier labels are binding: only picoeukaryotes are a relative index.

Reading (written after the run): the VIIRS group records are computed from the same VIIRS reflectances as chlorophyll-a, so their correlation with the supply change is partly shared input, not independent evidence. The PACE MOANA rows are independent of VIIRS but cover only the storms since 2024.
