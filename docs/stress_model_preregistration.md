# Pre-registration: predicting the post-storm stress state (WP4)

Written 22 December 2026. Committed **before** any index value, any model and any score exists. It uses the index,
windows and regimes fixed in `docs/stress_index_preregistration.md`. Later changes go in the change log, dated and
labelled post-hoc.

## Question

Can pre-storm ocean conditions and storm traits predict the post-storm squeeze better than climatology and
persistence, on storms the model has never seen?

## Data

North Indian Ocean primary storm points (2012–2026) with valid Q_pre and Q_post (Q10 = 2). The unit of resampling
is the storm.

## Targets

- **Primary:** Q_post. This is the post-storm squeeze: the mean of the valid post1 and post2 disc values.
- **Secondary (reported, not gated):**
  - Δln D and Δln S separately (RMSE skill);
  - whether the post-storm regime is squeezed or demand-stressed (AUC, F1 at 0.5);
  - the Q10 = 3 version of the primary target.
- Recovery time is described in WP3 and is not modelled here.

## Predictors (pre-storm and storm traits only; none contains a post-storm value)

| Group | Variables |
| --- | --- |
| Storm | wind (kt), translation speed (km/h), latitude, \|latitude\|, longitude, basin (Bay of Bengal = 1), distance to land |
| Season | day-of-year sine and cosine |
| Pre-storm ocean | SST′, chl′, POC′, PAR′ and Kd490′ in the pre period; ln D_pre, ln S_pre and Q_pre; heatwave share of the disc at D0 − 3 (`E`); sea level anomaly (on or before D0 − 3) |
| Warm layer | Argo warm-layer depth `h` where a profile exists (the existing heatwave-depth table); missing otherwise |

The following are excluded because they are post-storm: cooling, survival, rewarming, chl_post, bloom, group changes,
and any post-period index value.

## Models (settings fixed now; no tuning)

- **LightGBM regressor:** 300 trees, learning rate 0.03, 7 leaves, min_child_samples 20, subsample 0.8 (every
  tree), colsample 0.8, seed 0. Missing values are left to LightGBM.
- **Ridge:** standardised predictors, α = 1. Missing values are filled with training-fold medians, and missing
  indicators are added for `h` and sea level. This is the simple-model baseline and is reported, not gated.
- **Baselines:**
  - **climatology**, which predicts Q_post = 0 (the 2012–2019 seasonal climatology in anomaly space);
  - **persistence**, which predicts Q_post = Q_pre.
- For the secondary classification target the baselines are:
  - the training base rate (climatology);
  - the pre-storm regime (persistence);
  - logistic regression on the same predictors, filled as for ridge.

## Validation

- **Primary: temporal.** Train on storms with D0 in 2012–2019 and test on storms with D0 in 2020–2026. Every
  scaler, median and model is fitted on the training storms only.
- **Secondary:**
  - leave one storm out over 2012–2026;
  - leave one year out.
  For training storms from 2012–2019, the climatology includes their own year; this is stated as a mild leakage of
  the normalisation and is why the temporal split is primary.
- **Skill against a baseline:** 1 − RMSE_model / RMSE_baseline, computed on test points.
- **Intervals:** 95%, paired, from a bootstrap that resamples test storms (2,000 resamples, seed 0).

## Gate (the brief's rule)

LightGBM passes only if both conditions hold:
- on the temporal test, its skill against **climatology** and against **persistence** are both above 0 with 95%
  intervals excluding 0;
- the leave-one-storm-out skill against both baselines is above 0 (point estimate).

If the gate fails:
- a short null report is written;
- the headline falls back to the WP3 findings and the existing pre-registered results;
- nothing is tuned.

## Explanation

Exact TreeSHAP on the temporal-split model over the test points: mean |SHAP| by predictor and by group (storm,
season, pre-storm ocean, warm layer).
- The report must state how much of the skill comes from the demand part (post-storm cooling, which is known to
  depend on wind and speed) and how much from supply, using the secondary targets.

## Outputs

- `docs/reports/stress_model.md`;
- `data/interim/stress/model_results.json`;
- the stress rows of `results/headline_table.md`, built by script.

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-22 | First version, before any computation | pre-registered |
