# Sensor harmonisation (WP1): can real VIIRS be mapped onto virtual bands?

Generated 2026-12-22 by `picopast harmonise`. Rules fixed before any harmoniser was fitted: [docs/harmonisation_preregistration.md](../harmonisation_preregistration.md) (22 December 2026). Targets are MOANA (operational mapping); skill measures how well MOANA is reproduced, not the ocean.

- Matched pairs: 471,052 pixels in 115 PACE-era 8-day periods with real SNPP bands (425,240 also with real NOAA-20).
- Skill = 1 − RMSE_model / RMSE_climatology (seasonal climatology fitted in each training part). Spatial: 2° blocks in 5 folds, pooled. Temporal: the last 6 months held out.
- Gate, per group: a harmoniser passes only if, on **both** splits, its skill gain over R is at least +0.05 and the 98.33% paired interval (Bonferroni over three harmonisers) excludes 0.

## The answer

- **Prochlorococcus: harmonisation does not beat direct training.**
- **Synechococcus: harmonisation does not beat direct training.**
- **picoeukaryotes: harmonisation does not beat direct training.**

## Gate: skill gain over the model trained on real VIIRS (R)

Paired difference in skill on the same rows, with the 98.33% bootstrap interval (spatial: 2° blocks resampled; temporal: held-out 8-day periods resampled).

| group | harmoniser | spatial Δ | temporal Δ | passes |
| --- | --- | --- | --- | --- |
| Prochlorococcus | none (V0) | -0.240 [-0.262, -0.215] | -0.178 [-0.221, -0.133] |  |
| Prochlorococcus | H1 | -0.168 [-0.180, -0.154] | -0.160 [-0.201, -0.117] | no |
| Prochlorococcus | H2 | -0.186 [-0.198, -0.174] | -0.132 [-0.173, -0.089] | no |
| Prochlorococcus | H3 | -0.075 [-0.083, -0.065] | -0.013 [-0.048, +0.025] | no |
| Synechococcus | none (V0) | -0.346 [-0.382, -0.307] | -0.390 [-0.497, -0.296] |  |
| Synechococcus | H1 | -0.198 [-0.216, -0.180] | -0.179 [-0.291, -0.102] | no |
| Synechococcus | H2 | -0.208 [-0.229, -0.190] | -0.230 [-0.322, -0.144] | no |
| Synechococcus | H3 | -0.085 [-0.095, -0.074] | -0.002 [-0.051, +0.050] | no |
| picoeukaryotes | none (V0) | -0.074 [-0.080, -0.069] | -0.058 [-0.070, -0.047] |  |
| picoeukaryotes | H1 | -0.138 [-0.150, -0.127] | -0.158 [-0.197, -0.121] | no |
| picoeukaryotes | H2 | -0.064 [-0.070, -0.060] | -0.049 [-0.066, -0.032] | no |
| picoeukaryotes | H3 | -0.029 [-0.032, -0.026] | -0.036 [-0.054, -0.021] | no |

## All models (out of sample)

| group | split | model | skill | ρ | 90% coverage |
| --- | --- | --- | --- | --- | --- |
| Prochlorococcus | spatial | ridge (real) | 0.00 | 0.61 | n/a |
| Prochlorococcus | spatial | R: trained on real (comparator a) | 0.18 | 0.74 | 89% |
| Prochlorococcus | spatial | V0: virtual model on raw real (comparator b) | -0.06 | 0.65 | 65% |
| Prochlorococcus | spatial | V1: H1 linear | 0.01 | 0.66 | 56% |
| Prochlorococcus | spatial | V2: H2 quantile | -0.01 | 0.66 | 61% |
| Prochlorococcus | spatial | V3: H3 linear + boosted residual | 0.10 | 0.71 | 63% |
| Prochlorococcus | spatial | V*: virtual on virtual (ceiling) | 0.60 | 0.93 | 89% |
| Prochlorococcus | spatial | D3: virtual + real-sized noise | -0.78 | 0.28 | n/a |
| Prochlorococcus | temporal | ridge (real) | 0.08 | 0.66 | n/a |
| Prochlorococcus | temporal | R: trained on real (comparator a) | 0.19 | 0.71 | 87% |
| Prochlorococcus | temporal | V0: virtual model on raw real (comparator b) | 0.01 | 0.68 | 65% |
| Prochlorococcus | temporal | V1: H1 linear | 0.03 | 0.68 | 47% |
| Prochlorococcus | temporal | V2: H2 quantile | 0.06 | 0.68 | 59% |
| Prochlorococcus | temporal | V3: H3 linear + boosted residual | 0.17 | 0.72 | 59% |
| Prochlorococcus | temporal | V*: virtual on virtual (ceiling) | 0.58 | 0.92 | 85% |
| Prochlorococcus | temporal | D3: virtual + real-sized noise | -0.60 | 0.30 | n/a |
| Synechococcus | spatial | ridge (real) | 0.00 | 0.49 | n/a |
| Synechococcus | spatial | R: trained on real (comparator a) | 0.20 | 0.67 | 89% |
| Synechococcus | spatial | V0: virtual model on raw real (comparator b) | -0.15 | 0.58 | 66% |
| Synechococcus | spatial | V1: H1 linear | -0.00 | 0.59 | 68% |
| Synechococcus | spatial | V2: H2 quantile | -0.01 | 0.60 | 66% |
| Synechococcus | spatial | V3: H3 linear + boosted residual | 0.11 | 0.64 | 68% |
| Synechococcus | spatial | V*: virtual on virtual (ceiling) | 0.64 | 0.90 | 89% |
| Synechococcus | spatial | D3: virtual + real-sized noise | -0.85 | 0.28 | n/a |
| Synechococcus | temporal | ridge (real) | -0.01 | 0.27 | n/a |
| Synechococcus | temporal | R: trained on real (comparator a) | 0.12 | 0.47 | 90% |
| Synechococcus | temporal | V0: virtual model on raw real (comparator b) | -0.27 | 0.43 | 69% |
| Synechococcus | temporal | V1: H1 linear | -0.06 | 0.46 | 70% |
| Synechococcus | temporal | V2: H2 quantile | -0.11 | 0.48 | 68% |
| Synechococcus | temporal | V3: H3 linear + boosted residual | 0.12 | 0.49 | 69% |
| Synechococcus | temporal | V*: virtual on virtual (ceiling) | 0.59 | 0.82 | 86% |
| Synechococcus | temporal | D3: virtual + real-sized noise | -0.83 | 0.20 | n/a |
| picoeukaryotes | spatial | ridge (real) | 0.26 | 0.89 | n/a |
| picoeukaryotes | spatial | R: trained on real (comparator a) | 0.39 | 0.91 | 89% |
| picoeukaryotes | spatial | V0: virtual model on raw real (comparator b) | 0.32 | 0.88 | 73% |
| picoeukaryotes | spatial | V1: H1 linear | 0.26 | 0.88 | 65% |
| picoeukaryotes | spatial | V2: H2 quantile | 0.33 | 0.89 | 72% |
| picoeukaryotes | spatial | V3: H3 linear + boosted residual | 0.36 | 0.90 | 72% |
| picoeukaryotes | spatial | V*: virtual on virtual (ceiling) | 0.57 | 0.96 | 89% |
| picoeukaryotes | spatial | D3: virtual + real-sized noise | -0.43 | 0.64 | n/a |
| picoeukaryotes | temporal | ridge (real) | 0.34 | 0.81 | n/a |
| picoeukaryotes | temporal | R: trained on real (comparator a) | 0.40 | 0.83 | 90% |
| picoeukaryotes | temporal | V0: virtual model on raw real (comparator b) | 0.34 | 0.80 | 75% |
| picoeukaryotes | temporal | V1: H1 linear | 0.24 | 0.79 | 62% |
| picoeukaryotes | temporal | V2: H2 quantile | 0.35 | 0.82 | 71% |
| picoeukaryotes | temporal | V3: H3 linear + boosted residual | 0.37 | 0.82 | 71% |
| picoeukaryotes | temporal | V*: virtual on virtual (ceiling) | 0.57 | 0.92 | 87% |
| picoeukaryotes | temporal | D3: virtual + real-sized noise | -0.33 | 0.50 | n/a |

For reference (not paired: different pixel sample, OISST and PAR): the published Route A on real SNPP (`docs/reports/reconstruction.md`).

| group | split | skill | ρ | 90% coverage |
| --- | --- | --- | --- | --- |
| Prochlorococcus | spatial | 0.18 | 0.74 | 89% |
| Prochlorococcus | temporal | 0.18 | 0.70 | 87% |
| Synechococcus | spatial | 0.20 | 0.67 | 89% |
| Synechococcus | temporal | 0.11 | 0.46 | 89% |
| picoeukaryotes | spatial | 0.39 | 0.91 | 89% |
| picoeukaryotes | temporal | 0.39 | 0.83 | 89% |

## D1: where the skill goes

Skill path on the same rows: the ceiling (virtual model on virtual bands), the same model fed raw real bands, the best harmoniser, and direct training on real bands.

| group | split | V* ceiling | V0 raw real | best harmonised | R direct | lost by feeding real bands (V* − V0) | regained by harmonising | regained by direct training (R − V0) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prochlorococcus | spatial | 0.60 | -0.06 | 0.10 (H3) | 0.18 | 0.66 | +0.17 | +0.24 |
| Prochlorococcus | temporal | 0.58 | 0.01 | 0.17 (H3) | 0.19 | 0.57 | +0.16 | +0.18 |
| Synechococcus | spatial | 0.64 | -0.15 | 0.11 (H3) | 0.20 | 0.79 | +0.26 | +0.35 |
| Synechococcus | temporal | 0.59 | -0.27 | 0.12 (H3) | 0.12 | 0.86 | +0.39 | +0.39 |
| picoeukaryotes | spatial | 0.57 | 0.32 | 0.36 (H3) | 0.39 | 0.25 | +0.05 | +0.07 |
| picoeukaryotes | temporal | 0.57 | 0.34 | 0.37 (H3) | 0.40 | 0.23 | +0.02 | +0.06 |

D3 (noise ceiling): the virtual model applied to virtual bands plus Gaussian noise the size of the real-minus-harmonised residual. Its skill is in the table above (row D3).

## D2: same-day against 8-day band mismatch (virtual − real, SNPP)

| band (nm) | daily RMSD / median | daily r | 8-day RMSD / median | 8-day r |
| --- | --- | --- | --- | --- |
| 410 | 29% | 0.87 | 18% | 0.88 |
| 443 | 24% | 0.88 | 16% | 0.86 |
| 486 | 19% | 0.92 | 14% | 0.80 |
| 551 | 28% | 0.96 | 21% | 0.44 |
| 671 | 86% | 0.98 | 70% | 0.53 |

Daily: January 2025, 1,316,982 same-day pixel pairs. 8-day: the matched pairs above. Caveat: the daily pairs cover one winter month only, while the 8-day pairs span every season, so part of the 8-day drop in r may be seasonal range rather than compositing.

## NOAA-20: does it transfer?

Same rows where real NOAA-20 exists; skill against a climatology fitted on those rows. 'Fitted on NOAA-20' refits each harmoniser on NOAA-20 pairs (method transfer); 'SNPP map' applies the SNPP-fitted harmoniser to NOAA-20 bands (map transfer). Δ is against R trained on NOAA-20 (98.33% interval). Descriptive only.

| group | split | R (NOAA-20) skill | V0 skill | harmoniser | fitted on NOAA-20: Δ | SNPP map: Δ |
| --- | --- | --- | --- | --- | --- | --- |
| Prochlorococcus | spatial | 0.18 | -0.42 | H1 | -0.171 [-0.186, -0.156] | -0.306 [-0.337, -0.270] |
| Prochlorococcus | spatial | 0.18 | -0.42 | H2 | -0.177 [-0.189, -0.165] | -0.396 [-0.419, -0.371] |
| Prochlorococcus | spatial | 0.18 | -0.42 | H3 | -0.068 [-0.077, -0.059] | -0.198 [-0.211, -0.185] |
| Prochlorococcus | temporal | 0.21 | -0.13 | H1 | -0.119 [-0.157, -0.086] | -0.141 [-0.191, -0.095] |
| Prochlorococcus | temporal | 0.21 | -0.13 | H2 | -0.100 [-0.133, -0.067] | -0.218 [-0.264, -0.169] |
| Prochlorococcus | temporal | 0.21 | -0.13 | H3 | -0.014 [-0.034, +0.006] | -0.134 [-0.158, -0.112] |
| Synechococcus | spatial | 0.20 | -0.43 | H1 | -0.204 [-0.227, -0.182] | -0.300 [-0.326, -0.272] |
| Synechococcus | spatial | 0.20 | -0.43 | H2 | -0.201 [-0.222, -0.181] | -0.443 [-0.473, -0.415] |
| Synechococcus | spatial | 0.20 | -0.43 | H3 | -0.074 [-0.083, -0.065] | -0.151 [-0.163, -0.139] |
| Synechococcus | temporal | 0.17 | -0.39 | H1 | -0.161 [-0.250, -0.089] | -0.247 [-0.320, -0.183] |
| Synechococcus | temporal | 0.17 | -0.39 | H2 | -0.175 [-0.232, -0.107] | -0.425 [-0.492, -0.351] |
| Synechococcus | temporal | 0.17 | -0.39 | H3 | -0.022 [-0.053, +0.008] | -0.119 [-0.150, -0.090] |
| picoeukaryotes | spatial | 0.40 | 0.27 | H1 | -0.127 [-0.138, -0.116] | -0.148 [-0.161, -0.134] |
| picoeukaryotes | spatial | 0.40 | 0.27 | H2 | -0.049 [-0.053, -0.045] | -0.096 [-0.104, -0.090] |
| picoeukaryotes | spatial | 0.40 | 0.27 | H3 | -0.024 [-0.027, -0.021] | -0.106 [-0.114, -0.098] |
| picoeukaryotes | temporal | 0.41 | 0.29 | H1 | -0.110 [-0.138, -0.087] | -0.111 [-0.137, -0.089] |
| picoeukaryotes | temporal | 0.41 | 0.29 | H2 | -0.035 [-0.051, -0.022] | -0.073 [-0.092, -0.055] |
| picoeukaryotes | temporal | 0.41 | 0.29 | H3 | -0.018 [-0.025, -0.011] | -0.106 [-0.134, -0.080] |

## Limits

- Targets are MOANA estimates, not cell counts.
- Virtual bands are simple RSR weighting of the PACE spectrum (`docs/reports/virtual_viirs.md`).
- No PAR in this table, so R differs slightly from the published Route A.
- One pixel sample (the RQ2 table, seed 0).
