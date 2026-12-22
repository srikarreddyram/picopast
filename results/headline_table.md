# PicoPast headline results

Built 2026-12-22 by `picopast headline` from the analyses' own score files (`data/interim/reconstruct/validation_*.csv`, `data/interim/harmonise/results.json`, `data/interim/rq2/scores.csv`, `data/interim/route_d/results.json`). No number here is typed by hand.

**What the numbers mean.** Skill = 1 − RMSE_model / RMSE_seasonal climatology on held-out data (0 = no better than the climatology). Spatial: 2° blocks in 5 folds; temporal: the last 6 months of the PACE era. ρ = Spearman. 90% coverage: share of held-out values inside the 5–95% interval (target 85–95%). Targets are MOANA estimates, so these scores say how well MOANA is reproduced, not how true MOANA is.

## picoeukaryotes

| route | kind | spatial skill | temporal skill | ρ (spatial / temporal) | 90% coverage (spatial / temporal) | tier |
| --- | --- | --- | --- | --- | --- | --- |
| seasonal climatology (baseline), real VIIRS SNPP | baseline | 0.00 | 0.00 | 0.80 / 0.65 | – / – |  |
| ridge (baseline), real VIIRS SNPP | baseline | 0.27 | 0.34 | 0.88 / 0.80 | – / – |  |
| Route A (LightGBM), real VIIRS SNPP | product | 0.39 | 0.39 | 0.91 / 0.83 | 89% / 89% | relative index |
| Route A (LightGBM), real VIIRS NOAA-20 | product | 0.40 | 0.41 | 0.91 / 0.84 | 89% / 89% | relative index |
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

## Against real cell counts (check C: 1991–2005 Indian Ocean ship stations, same-month pattern)

| group | MOANA ρ [95%] | MOANA verdict | Route D ρ [95%] | Route D verdict | stations (cruises) |
| --- | --- | --- | --- | --- | --- |
| picoeukaryotes | 0.51 [0.24, 0.64] | pattern consistent | 0.52 [0.24, 0.66] | pattern consistent | 181 (13) |
| Synechococcus | 0.18 [-0.09, 0.38] | inconclusive | 0.50 [0.31, 0.64] | pattern consistent | 197 (16) |
| Prochlorococcus | 0.09 [-0.21, 0.36] | inconclusive | 0.45 [0.25, 0.63] | pattern consistent | 179 (14) |

Tiers come from the pre-registered tests: trust gate, check C, Route D and check E. * Synechococcus's Route D record holds "relative index (Route D)" under the Route D rule (check E could not score it: zeaxanthin is shared with Prochlorococcus). The team must confirm whether this label stands; see `docs/open_items.md`.
