# Forecast of the picoeukaryote relative index (WP3): gated

Generated 2026-12-22 by `picopast forecast`. Rules fixed before any model was fitted: [docs/forecast_preregistration.md](../forecast_preregistration.md) (22 December 2026, with two pre-run corrections in its change log). Target: the monthly anomaly of the Route A picoeukaryote record (relative-index tier; a model of MOANA, not cell counts). Candidate: ridge on its own lags, ONI, DMI, the study-box OISST anomaly and season. Skill = 1 − MSE_ridge / MSE_baseline.

## The answer: the forecast stage fails the gate and is dropped

Study box, 1-month lead, held-out months 2025-10-01 to 2026-09-01 (12 observed months; 95% moving-block bootstrap, 3-month blocks):

| against | skill [95%] |
| --- | --- |
| climatology | +0.05 [-1.49, +0.33] |
| persistence | +0.27 [-0.55, +0.42] |
| damped persistence | +0.09 [-0.95, +0.25] |

The gate needs skill above 0 with the interval excluding 0 against both climatology and persistence.

## Every region and lead (descriptive)

| region | lead (months) | CV months | CV vs climatology | CV vs persistence | CV vs damped | damped vs climatology | held-out vs climatology | held-out vs persistence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| study_box | 1 | 93 | +0.53 | +0.17 | +0.11 | +0.48 | +0.05 [-1.49, +0.33] | +0.27 [-0.55, +0.42] |
| study_box | 2 | 93 | +0.29 | +0.19 | +0.04 | +0.26 | -0.33 [-3.35, +0.10] | +0.38 [-0.03, +0.55] |
| study_box | 3 | 93 | +0.11 | +0.07 | -0.10 | +0.19 | -0.51 [-3.46, -0.05] | +0.43 [+0.31, +0.50] |
| bay_of_bengal | 1 | 93 | +0.23 | +0.05 | -0.11 | +0.30 | +0.20 [+0.11, +0.30] | +0.29 [+0.08, +0.52] |
| bay_of_bengal | 2 | 93 | -0.04 | +0.13 | -0.15 | +0.10 | +0.20 [-0.16, +0.49] | +0.46 [+0.15, +0.62] |
| bay_of_bengal | 3 | 93 | -0.11 | +0.12 | -0.19 | +0.07 | +0.24 [+0.06, +0.44] | +0.08 [-6.72, +0.32] |
| arabian_sea_central_east | 1 | 93 | +0.43 | +0.13 | +0.03 | +0.41 | +0.59 [-0.39, +0.69] | -0.10 [-0.42, +0.35] |
| arabian_sea_central_east | 2 | 93 | +0.11 | +0.23 | -0.03 | +0.14 | +0.30 [-0.77, +0.39] | +0.24 [+0.02, +0.65] |
| arabian_sea_central_east | 3 | 93 | -0.04 | +0.19 | -0.13 | +0.08 | +0.06 [-0.66, +0.25] | +0.34 [+0.02, +0.78] |
| arabian_sea_west_upwelling | 1 | 93 | +0.22 | +0.22 | +0.04 | +0.19 | +0.22 [-0.12, +0.66] | +0.24 [-0.15, +0.75] |
| arabian_sea_west_upwelling | 2 | 93 | +0.10 | +0.38 | +0.06 | +0.04 | +0.00 [-0.93, +0.26] | +0.41 [+0.04, +0.77] |
| arabian_sea_west_upwelling | 3 | 93 | +0.05 | +0.41 | +0.04 | +0.01 | -0.07 [-1.14, +0.09] | +0.38 [-0.17, +0.75] |
| equatorial_band | 1 | 93 | +0.50 | +0.12 | +0.05 | +0.48 | +0.33 [-0.40, +0.52] | -0.07 [-0.74, +0.24] |
| equatorial_band | 2 | 93 | +0.24 | +0.22 | +0.04 | +0.21 | -0.01 [-1.79, +0.33] | -0.08 [-0.37, +0.42] |
| equatorial_band | 3 | 93 | +0.09 | +0.22 | -0.04 | +0.12 | -0.27 [-2.17, +0.15] | +0.12 [-0.11, +0.53] |

Without DMI (study box, lead 1, held out): vs climatology +0.02 [-0.76, +0.45], vs persistence +0.25 [-0.25, +0.38].

## Limits

- The target is a reconstruction of MOANA, not an observation of cells.
- Monsoon cloud leaves June–September means on few pixels, and some months empty.
- Twelve held-out months give wide intervals; a real but small skill may not pass.
- DMI ends in May 2026; later origins carry the last published value forward (pre-registered).
