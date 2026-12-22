# Pre-registration: sensor harmonisation, the first stage of a two-stage back-extension (WP1)

Written 22 December 2026, before any harmoniser was fitted or any result in this file was computed. Binding once committed. Later changes go in the change log at the end, labelled post-hoc.

## Question

Models trained on simulated ("virtual") VIIRS bands keep most of MOANA's group signal (cyanobacteria skill 0.56–0.64; `docs/reports/rq2_information.md`). Applied to real VIIRS, the skill falls to 0.11–0.20, a loss of 0.39–0.49 ("sensor mismatch").

Does a harmoniser that maps real VIIRS bands onto virtual bands, followed by the virtual-band model, recover enough skill to beat a model trained on real VIIRS directly?

## What is already known (disclosed)

- **Same-day band agreement** (`docs/reports/virtual_viirs.md`, January 2025): virtual vs real SNPP bands agree closely.
  - Correlation r is 0.87–0.98; the bias is under 3% in M1–M4 and +34% at 671 nm.
  - The blue-green ratio has r 0.93.
- **8-day skill**, all from the RQ2 and reconstruction reports:
  - virtual-band LightGBM: 0.56–0.64;
  - Route A on real VIIRS: 0.11–0.39.
- **Expectation, stated in advance.** A model trained directly on real bands already learns the best mapping from real inputs to the target, given enough data. A harmoniser followed by the virtual model is a constrained version of that mapping. **The most likely outcome is that harmonisation fails the gate.** If it does, the headline is the honest evaluation plus the sensor-mismatch decomposition (D1–D3 below).

## Data

- **Matched pairs:** the RQ2 table (`data/interim/rq2/table.parquet`).
  - 118 PACE-era 8-day periods, 5,000 sampled offshore pixels each.
  - Each pixel has the PACE spectrum band-averaged through SNPP's M1–M5 responses (`v410…v671`) and the real SNPP 8-day L3m Rrs on the same 4.6 km pixel and period (`r410…r671`).
  - Rows without real SNPP values are dropped.
  - Targets: MOANA operational-mapping groups (the RQ2 units).
- **Ancillaries,** the same for every model: CMC SST, lat, lon, doy_sin, doy_cos.
  - PAR is not in this table, so every model here lacks it. The official Route A numbers (which use OISST and PAR) are quoted beside the results for reference, not as the paired comparator.
- **NOAA-20:** the real NOAA-20 8-day Rrs (411, 445, 489, 556, 667 nm) is read for the same pixels and periods from the box files on disk.
- **Daily diagnostic (D2):** January 2025, the only month with daily VIIRS on disk, using PACE daily Rrs band-averaged against SNPP daily Rrs.

## Features

The five bands plus the four log-ratios and the maximum band ratio used by Route A:
- r443/551, r486/551, r410/443, r671/551;
- mbr = max(443, 486)/551.

Ratios are always recomputed from whatever bands a model receives (real, virtual or harmonised).

## Models (identical LightGBM settings: `picopast.reconstruct._lgbm`)

| Name | Trained on | Applied to |
| --- | --- | --- |
| **R** (comparator a: Route A-equivalent) | real bands | real bands |
| **V0** (comparator b: no harmonisation) | virtual bands | raw real bands |
| **V1** | virtual bands | real bands after H1 |
| **V2** | virtual bands | real bands after H2 |
| **V3** | virtual bands | real bands after H3 |
| **V\*** (ceiling, not a candidate) | virtual bands | virtual bands |

Harmonisers map each real band onto its virtual counterpart:
- **H1, per-band linear:** OLS of virtual on real, one band at a time.
- **H2, per-band quantile mapping:** 1,001 empirical quantiles of the real and the virtual band, linearly interpolated, flat beyond the ends.
- **H3, H1 plus a gradient-boosted residual:** one LightGBM per band (200 trees, otherwise `_lgbm` settings) predicts virtual − H1(real) from:
  - all five real bands;
  - doy_sin, doy_cos, lat, lon.

**No leakage.** Every harmoniser, the climatology and every model are fitted on the training part of each split only.

## Splits and scores

- **Spatial:** the existing 2° blocks in 5 folds (`picopast.splits.spatial_block_folds`, seed 0), predictions pooled.
- **Temporal:** the last 6 months held out (`temporal_holdout`).
- **Skill** = 1 − RMSE_model / RMSE_climatology, with the climatology being `SeasonalClimatology` fitted on the training part.
- **Also reported:** Spearman ρ, and 90% interval coverage. Coverage uses 5% and 95% quantile LightGBMs trained the same way as each median model, so each has its own interval; the target is 85–95%.
- **Ridge baseline** (`_ridge`) on real bands, for the table.

## The gate (decides "harmonisation succeeds" per group)

**Quantity.** For each group, each harmoniser k ∈ {H1, H2, H3} and each split: Δ_k = skill(V_k) − skill(R), on the same rows.

**Interval.** Paired bootstrap, 2,000 draws, seed 0:
- spatial split: resample 2° blocks;
- temporal split: resample the held-out 8-day periods.

Each draw recomputes both RMSEs and the climatology RMSE on the resampled rows. Because three harmonisers are tried, the interval is two-sided at **98.33%** (Bonferroni, 0.05/3).

**Pass.** A group passes with harmoniser k only if **on both splits** Δ_k ≥ +0.05 and the 98.33% interval excludes 0.

**Verdicts (per group):**
- *harmonisation succeeds (H_k)*: at least one k passes. If more than one passes, the winner is the one with the larger mean Δ over the two splits.
- *harmonisation does not beat direct training*: no k passes.

**Consequence.**
- If a group passes, the reconstruction for that group is rebuilt with the winner (stage 1 = H_k, stage 2 = the virtual-band model, with its intervals and out-of-range flags), and the report states the new skill.
- If no group passes, the reconstruction is unchanged, and the report leads with D1–D3.

## Also reported (descriptive, no verdict)

- **D1, decomposition.** Per group and split, the skill path V\* → V0 → best V_k → R. It separates:
  - the loss caused by feeding real bands to a virtual-band model (V\* − V0);
  - the part a harmoniser removes (V_k − V0);
  - what direct training gets back (R − V0).
- **D2, same-day vs 8-day band mismatch.** Per band, the RMSD and r between virtual and real values are compared at two time scales:
  - daily pairs (January 2025);
  - 8-day pairs, from the RQ2 table.

  If the 8-day mismatch is much larger than the daily one, the loss comes mainly from compositing (different cloud-free days inside the 8 days), not from calibration.
- **D3, noise ceiling.** V\* applied to virtual bands plus Gaussian noise with the per-band SD of (real − H1(real)) − virtual measured in the training part. This shows how much of the loss pixel noise alone explains.
- **NOAA-20 transfer.** On the same rows, with real NOAA-20 bands in place of SNPP, three things are reported:
  - R trained on NOAA-20;
  - V0;
  - V_k with harmonisers fitted on NOAA-20 pairs (method transfer), and with the SNPP-fitted harmonisers applied to NOAA-20 (map transfer).

  NOAA-20 is reported with the same Δ and interval, but it does not decide the gate.

## Limits

- **MOANA, not cell counts.** The targets are MOANA estimates; skill measures how well MOANA is reproduced.
- **Approximate band simulation.** The virtual bands come from simple RSR weighting (`docs/reports/virtual_viirs.md`).
- **No PAR.** The comparator here lacks PAR, so its numbers differ slightly from the published Route A.
- **One sampling seed.** The 8-day sample is fixed by the RQ2 table (seed 0).

## Change log

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-22 | First version, binding | Written before any harmoniser was fitted. |
