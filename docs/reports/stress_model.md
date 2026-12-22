# Predicting the post-storm stress state (WP4)

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-22 by `picopast stress-model`. Rules: `docs/stress_model_preregistration.md` (committed before any value here was computed). Settings fixed in advance; nothing tuned.

**Gate: FAILED.**

- temporal vs climatology > 0, interval excludes 0: no
- temporal vs persistence > 0, interval excludes 0: yes
- leave-one-storm-out vs climatology > 0: yes
- leave-one-storm-out vs persistence > 0: yes

**Null result.** On storms from 2020-2026 that it never saw, the model is not reliably better than the seasonal climatology (skill +0.21 [-0.04, +0.35]), so the pre-registered gate fails and no prediction claim is made. It does beat persistence, which only says that a storm resets the pre-storm state. Ridge (RMSE 0.303) is no worse than LightGBM (0.320). Per the brief's fallback, the headline rests on the storm tests (WP3) and the earlier results. The model is still shown in the Storm Explorer as a held-out illustration, labelled as failing its gate.

Sample: 560 storm points with a valid pre- and post-storm squeeze (65 storms); temporal split trains on 40 storms (2012-2019) and tests on 25 storms (2020-2026). Argo warm-layer depth available for 284 points (missing values left to LightGBM; ridge uses a missing flag).

Target: Q_post, the post-storm squeeze (natural log units, Q10 = 2). Climatology predicts 0; persistence predicts the pre-storm squeeze. Skill = 1 - RMSE_model / RMSE_baseline; 95% intervals resample storms.

| validation | points / storms | RMSE climatology | RMSE persistence | RMSE ridge | RMSE LightGBM | LightGBM vs climatology | LightGBM vs persistence | ridge vs persistence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| temporal (primary) | 163 / 25 | 0.407 | 0.536 | 0.303 | 0.320 | +0.21 [-0.04, +0.35] | +0.40 [+0.24, +0.54] | +0.43 [+0.23, +0.58] |
| leave one storm out | 560 / 65 | 0.455 | 0.500 | 0.358 | 0.325 | +0.29 [+0.19, +0.35] | +0.35 [+0.26, +0.42] | +0.28 [+0.17, +0.39] |
| leave one year out | 560 / 65 | 0.455 | 0.500 | 0.359 | 0.339 | +0.26 [+0.15, +0.33] | +0.32 [+0.22, +0.41] | +0.28 [+0.17, +0.38] |

Leave-one-out rows train on storms from 2012-2019 whose own year is inside the climatology (mild normalisation leakage), which is why the temporal split is primary.

## Where the skill comes from (secondary targets, temporal split)

| target | points / storms | RMSE climatology | RMSE persistence | RMSE ridge | RMSE LightGBM | LightGBM vs climatology | LightGBM vs persistence | ridge vs persistence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| demand ln D after the storm | 163 / 25 | 0.039 | 0.063 | 0.035 | 0.034 | +0.13 [-0.15, +0.34] | +0.45 [+0.12, +0.62] | +0.44 [+0.13, +0.60] |
| supply ln S after the storm | 163 / 25 | 0.386 | 0.487 | 0.292 | 0.303 | +0.21 [-0.04, +0.35] | +0.38 [+0.21, +0.53] | +0.40 [+0.21, +0.54] |
| Q_post with Q10 = 3 | 163 / 25 | 0.421 | 0.566 | 0.312 | 0.330 | +0.22 [-0.04, +0.36] | +0.42 [+0.26, +0.55] | +0.45 [+0.23, +0.59] |

Post-storm regime demand-stressed or squeezed (base rate 13%, 163 test points): AUC LightGBM 0.60 [0.37, 0.92], logistic 0.70, persistence 0.61; F1 LightGBM 0.00, persistence 0.29.

## SHAP (temporal model, test points; share of mean |SHAP|)

| predictor group | share |
| --- | --- |
| storm | 46% |
| season | 14% |
| pre-storm ocean | 37% |
| warm layer | 3% |

| predictor | share |
| --- | --- |
| wind | 17% |
| speed_kmh | 10% |
| a_par_pre | 10% |
| lon | 9% |
| doy_sin | 9% |
| a_chl_pre | 5% |
| lat | 5% |
| doy_cos | 5% |
| a_poc_pre | 4% |
| E | 4% |

Hypothesised ecosystem energy stress, not a measured effect on animals; SHAP explains the model, not the ocean.
