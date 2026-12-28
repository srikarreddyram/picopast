# PicoPast headline results

Built 2026-12-28 by `picopast headline` from the analyses' own score files (`data/interim/reconstruct/validation_*.csv`, `data/interim/harmonise/results.json`, `data/interim/rq2/scores.csv`, `data/interim/route_d/results.json`, `data/interim/stress/*.json`, `data/interim/habitat/*.json`, `data/interim/heatwave_end/results.json`, `data/interim/accuracy/**/*.json`). No number here is typed by hand. The story they tell: `docs/storyline.md`.

## Hospitable water: what heatwaves take and cyclones give back (pre-registered)

Hospitable: the picoeukaryote relative index is above its sea's 2012–2019 median. Points are percentage points of area. 95% intervals resample whole years; Holm across the four tests.

| test | statistic | estimate [95%] | Holm p | reading |
| --- | --- | --- | --- | --- |
| Q1 | hospitable water before any storm, heatwave minus normal (points) | −15.1 [−17.4, −12.1] | 0.002 | as expected |
| Q2 | change after a cyclone over normal water, against no cyclone (points) | +18.0 [+11.9, +27.3] | 0.002 | as expected |
| Q3 | change after a cyclone over heatwave water, against no cyclone (points) | +19.0 [+9.2, +27.6] | 0.002 | as expected |
| Q4 | share of what heatwaves take that cyclones give back | 0.15 [0.05, 0.32] | 0.002 | cyclones give back only part of what heatwaves take |

| the balance | heatwaves | cyclones |
| --- | --- | --- |
| strength where it happens (points) | −12.9 [−14.5, −10.8] | +9.8 [+3.0, +16.6] |
| reach: share of the study waters on an average day | 17.8% [12.3, 24.5] | 3.6% [2.7, 4.6] |
| hospitable water on an average day (km²) | −163,000 | +25,000 |

Reach since 1982, all sea in the box north of 5°N (descriptive, post-hoc):

| years | in a heatwave | within 64 days of a cyclone | heatwaves ÷ cyclones |
| --- | --- | --- | --- |
| 1982–1996 | 2.1% [1.2, 3.1] | 2.8% [2.1, 3.7] | 0.7 [0.4, 1.2] |
| 1997–2011 | 4.8% [3.1, 7.1] | 2.6% [2.2, 3.1] | 1.8 [1.3, 2.5] |
| 2012–2026 | 17.0% [11.5, 23.5] | 3.3% [2.5, 4.2] | 5.2 [3.2, 8.3] |

## Do storms end heatwaves? 1982–2026 (pre-registered)

| region | ending rate under a storm ÷ elsewhere | share of all endings due to storms |
| --- | --- | --- |
| North Indian Ocean | 4.0 [3.3, 4.8] | 0.5% [0.4, 0.6] |
| whole Indian Ocean | 3.5 [3.1, 3.8] | 0.4% [0.3, 0.5] |

## Forecast of hospitable water (pre-registered gates)

Trained on 2012–2019, scored once on 2020–2026: 1,677,322 cell-periods. Brier skill: 0 = no better than the rule.

| forecast for | cells right | season alone | stays as it was | skill over season | skill over stays | F1: usable | F2: ocean state helps |
| --- | --- | --- | --- | --- | --- | --- | --- |
| next 8 days | 88.2% | 83.1% | 85.3% | +0.30 [+0.26, +0.33] | +0.43 [+0.40, +0.45] | passes | fails |
| days 9 to 16 | 86.0% | 83.1% | 80.6% | +0.16 [+0.13, +0.20] | +0.48 [+0.44, +0.52] | passes | fails |

## Storms, marine heatwaves and hypothesised ecosystem energy stress (WP3, pre-registered)

896 storm points, 83 storms, North Indian Ocean 2012-2026. 95% intervals resample storms; Holm across the four tests. Natural log units.

| test | statistic | estimate [95%] (Q10 = 2) | Holm p | passes (Q10 = 2 / 3) |
| --- | --- | --- | --- | --- |
| H1-S | pre-storm supply ln S, heatwave minus normal (< 0) | −0.116 [−0.189, −0.037] | 0.012 | yes / yes |
| H2a | storm minus no-storm control change in the squeeze Q (< 0) | −0.403 [−0.510, −0.289] | 0.002 | yes / yes |
| H2b | that change, heatwave minus normal (< 0) | +0.034 [−0.154, +0.213] | 0.760 | no / no |
| H3 | share of relieved points still relieved one period later (> 0.5) | +0.87 [+0.81, +0.93] | 0.002 | yes / yes |

## Predicting the post-storm squeeze (WP4): gate FAILED

Held-out RMSE of Q_post (lower is better) and skill = 1 - RMSE_model / RMSE_baseline.

| validation | points / storms | climatology | persistence | ridge | LightGBM | LightGBM vs climatology | LightGBM vs persistence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temporal (primary) | 163 / 25 | 0.407 | 0.536 | 0.303 | 0.320 | +0.21 [−0.04, +0.35] | +0.40 [+0.24, +0.54] |
| leave one storm out | 560 / 65 | 0.455 | 0.500 | 0.358 | 0.325 | +0.29 [+0.19, +0.35] | +0.35 [+0.26, +0.42] |

## Heatwave effect on the post-cyclone bloom (final, pre-registered; not reopened)

Heatwave minus normal storm bloom: −0.008 [−0.030, +0.014] log10 chlorophyll-a, 448 storms: no meaningful effect.

## The picophytoplankton records behind it (Review 0 work)

**What the numbers mean.** Skill = 1 − RMSE_model / RMSE_seasonal climatology on held-out data (0 = no better than the climatology). Spatial: 2° blocks in 5 folds; temporal: the last 6 months of the PACE era. ρ = Spearman. 90% coverage: share of held-out values inside the 5–95% interval (target 85–95%). Targets are MOANA estimates, so these scores say how well MOANA is reproduced, not how true MOANA is.

## picoeukaryotes

| route | kind | spatial skill | temporal skill | ρ (spatial / temporal) | 90% coverage (spatial / temporal) | tier |
| --- | --- | --- | --- | --- | --- | --- |
| seasonal climatology (baseline), real VIIRS SNPP | baseline | 0.00 | 0.00 | 0.80 / 0.65 | – / – |  |
| ridge (baseline), real VIIRS SNPP | baseline | 0.27 | 0.34 | 0.88 / 0.80 | – / – |  |
| Route A (LightGBM), real VIIRS SNPP | product | 0.39 | 0.39 | 0.91 / 0.83 | 89% / 89% | relative index |
| Route A (LightGBM), real VIIRS NOAA-20 | product | 0.40 | 0.41 | 0.91 / 0.84 | 89% / 89% | relative index |
| Route A without sea temperature, real VIIRS SNPP: the index of the story | product | 0.38 | 0.38 | 0.91 / 0.83 | – / – | relative index |
| two-stage: harmonised (H3) + virtual-band model, real SNPP | failed gate (WP1) | 0.36 | 0.37 | 0.90 / 0.82 | 72% / 71% | not used |
| ceiling: full PACE spectrum (not a product) | upper bound | 0.72 | 0.75 | 0.99 / 0.98 | – / – |  |
| ceiling: VIIRS bands simulated from PACE (not a product) | upper bound | 0.56 | 0.56 | 0.96 / 0.93 | – / – |  |

## Synechococcus

| route | kind | spatial skill | temporal skill | ρ (spatial / temporal) | 90% coverage (spatial / temporal) | tier |
| --- | --- | --- | --- | --- | --- | --- |
| seasonal climatology (baseline), real VIIRS SNPP | baseline | 0.00 | 0.00 | 0.51 / 0.31 | – / – |  |
| ridge (baseline), real VIIRS SNPP | baseline | 0.02 | -0.02 | 0.49 / 0.27 | – / – |  |
| Route A (LightGBM), real VIIRS SNPP | product | 0.20 | 0.11 | 0.67 / 0.46 | 89% / 89% | EXPLORATORY |
| Route A (LightGBM), real VIIRS NOAA-20 | product | 0.20 | 0.17 | 0.66 / 0.50 | 89% / 88% | EXPLORATORY |
| two-stage: harmonised (H3) + virtual-band model, real SNPP | failed gate (WP1) | 0.11 | 0.12 | 0.64 / 0.49 | 68% / 69% | not used |
| ceiling: full PACE spectrum (not a product) | upper bound | 0.77 | 0.77 | 0.97 / 0.96 | – / – |  |
| ceiling: VIIRS bands simulated from PACE (not a product) | upper bound | 0.64 | 0.61 | 0.90 / 0.83 | – / – |  |

## Prochlorococcus

| route | kind | spatial skill | temporal skill | ρ (spatial / temporal) | 90% coverage (spatial / temporal) | tier |
| --- | --- | --- | --- | --- | --- | --- |
| seasonal climatology (baseline), real VIIRS SNPP | baseline | 0.00 | 0.00 | 0.55 / 0.43 | – / – |  |
| ridge (baseline), real VIIRS SNPP | baseline | 0.01 | 0.07 | 0.63 / 0.66 | – / – |  |
| Route A (LightGBM), real VIIRS SNPP | product | 0.18 | 0.18 | 0.74 / 0.70 | 89% / 87% | EXPLORATORY |
| Route A (LightGBM), real VIIRS NOAA-20 | product | 0.18 | 0.20 | 0.73 / 0.70 | 89% / 87% | EXPLORATORY |
| two-stage: harmonised (H3) + virtual-band model, real SNPP | failed gate (WP1) | 0.10 | 0.17 | 0.71 / 0.72 | 63% / 59% | not used |
| ceiling: full PACE spectrum (not a product) | upper bound | 0.72 | 0.71 | 0.97 / 0.96 | – / – |  |
| ceiling: VIIRS bands simulated from PACE (not a product) | upper bound | 0.59 | 0.57 | 0.93 / 0.92 | – / – |  |

## Against real cell counts (check C: 1993–2005 Indian Ocean ship stations, same-month pattern)

| group | MOANA ρ [95%] | MOANA verdict | Route D ρ [95%] | Route D verdict | stations (cruises) |
| --- | --- | --- | --- | --- | --- |
| picoeukaryotes | 0.51 [0.24, 0.64] | pattern consistent | 0.52 [0.24, 0.66] | pattern consistent | 181 (13) |
| Synechococcus | 0.18 [-0.09, 0.38] | inconclusive | 0.50 [0.31, 0.64] | pattern consistent | 197 (16) |
| Prochlorococcus | 0.09 [-0.21, 0.36] | inconclusive | 0.45 [0.25, 0.63] | pattern consistent | 179 (14) |

Tiers come from the pre-registered tests: trust gate, check C, Route D and check E. * Synechococcus's Route D record holds "relative index (Route D)" under the Route D rule (check E could not score it: zeaxanthin is shared with Prochlorococcus). The team must confirm whether this label stands; see `docs/open_items.md`.

## Against newer cell counts (2015–2019, in the east of the box; pre-registered)

| counted on the ship | estimate beside it | ρ inside cruises [95%] | stations (cruises) | verdict |
| --- | --- | --- | --- | --- |
| picoeukaryotes | record without sea temperature (the story's index) | −0.06 [−0.28, 0.18] | 76 (4) | not consistent |
| picoeukaryotes | main record (with sea temperature) | −0.02 [−0.24, 0.21] | 76 (4) |  |
| picoeukaryotes | VIIRS chlorophyll alone | −0.07 [−0.29, 0.18] | 76 (4) |  |
| Synechococcus | record learned from PACE | 0.28 [0.02, 0.49] | 76 (4) |  |
| Synechococcus | Route D | 0.03 [−0.20, 0.24] | 76 (4) |  |
| Prochlorococcus | record learned from PACE | 0.31 [0.07, 0.49] | 76 (4) |  |
| Prochlorococcus | Route D | 0.00 [−0.22, 0.24] | 76 (4) |  |

## The colour rule against cell counts in other waters (picoeukaryotes, learned in our two seas only; pre-registered)

| counts | ρ, colour rule [95%] | ρ, plain chlorophyll [95%] | stations | verdict on the colour rule |
| --- | --- | --- | --- | --- |
| Pacific, 2016–2018 (Tara Pacific) | 0.82 [0.63, 0.89] | 0.83 [0.63, 0.86] | 78 | consistent |
| South China Sea, 2006–2012 | 0.48 [0.36, 0.56] | 0.37 [0.25, 0.48] | 336 | consistent |
| … of these, where the sea is deeper than 200 m | 0.28 [0.12, 0.37] | 0.28 [0.17, 0.37] | 183 | not judged on its own |

## Would more satellites help? (picoeukaryotes, pre-registered: 3% lower error in both)

| added input | error on new places lower by [95%] | error on new times lower by [95%] | reading |
| --- | --- | --- | --- |
| neighbouring pixels | 1.6% [1.4, 1.9] | 3.0% [2.5, 3.6] | fails |
| MODIS-Aqua | 1.8% [1.6, 2.0] | 2.8% [1.8, 3.7] | fails |
| OC-CCI | 3.9% [3.6, 4.2] | 5.6% [4.6, 6.6] | passes |
| all three | 5.2% [4.9, 5.5] | 7.3% [6.0, 8.6] | passes |
| OC-CCI in place of Suomi NPP | −2.5% [−3.1, −1.8] | −1.4% [−2.9, 0.3] | fails |
| NOAA-20 | 4.2% [3.9, 4.5] | 5.5% [4.7, 6.4] | information only |

## Does the story hold on a record made with more satellites? (pre-registered)

| question | record of the story [95%] | second record [95%] | same answer |
| --- | --- | --- | --- |
| heatwave water against normal water, points of area | −15 [−17, −12] | −16 [−19, −13] | yes |
| after a cyclone, over normal water, points | 18 [12, 27] | 18 [12, 26] | yes |
| after a cyclone, over heatwave water, points | 19 [9, 28] | 23 [12, 32] | yes |
| share of the loss that cyclones give back | 15% [5, 32] | 14% [4, 29] | yes |

## Does the index work in another sea? (against PACE, months it never saw; pre-registered)

| sea | ρ [95%] | right side of the middle [95%] | that sea's own season | carries over |
| --- | --- | --- | --- | --- |
| Arabian Sea | 0.92 [0.91, 0.93] | 92% [91, 93] | 84% | yes |
| Bay of Bengal | 0.79 [0.76, 0.81] | 81% [79, 83] | 72% | yes |
| South China Sea | 0.77 [0.73, 0.79] | 81% [79, 83] | 74% | yes |

## Are the settings right? (pre-registered)

16 alternatives to the record's model. Best: 255 leaves, average error 1.1% lower in the comparison. On data kept aside it does not pass the rule, so the settings stay.
