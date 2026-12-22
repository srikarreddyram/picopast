# Pre-registration: Indian Ocean ecosystem energy stress index, and storms (WP2 and WP3)

Written 22 December 2026 and committed **before** any index, threshold, climatology or storm value in this file has
been computed.
- Inputs already on disk or downloading (POC and 8-day Kd490 are being fetched): VIIRS SNPP 8-day chlorophyll-a, POC,
  Kd490 and PAR, and NOAA OISST v2.1 daily SST.
- Existing products reused unchanged: the storm table (`data/interim/storms/storm_table.parquet`), its heatwave
  flags, and the daily heatwave cube.
- Later changes go in the change log at the end, dated and labelled post-hoc.

**What the index is.** "Hypothesised ecosystem energy stress": energy demand (temperature through the Q10 rule) set
against energy supply (phytoplankton biomass). It is BlueEco's "metabolic squeeze", with the hand-picked Great
Barrier Reef thresholds replaced by thresholds learnt from Indian Ocean data. No fauna data are used or claimed.
All results are associations.

**Circularity, stated in advance.**
- Heatwaves are defined from SST, and demand is built from SST, so higher demand during heatwaves is true by
  construction.
- The informative tests are on **supply** and on the **net change** after storms, and the report must say this.

## 1. Grid, periods and baseline

- **Grid:** 0.25°, the OISST grid inside 0–25°N, 50–100°E (100 × 200 cells).
  - 4 km VIIRS fields are reduced to it by the mean of log10 values over the valid offshore pixels (PicoPast's 25 km
    coast mask) of each 6 × 6 block.
  - A cell is valid when at least 20% of its 36 pixels are valid.
- **Periods:** the VIIRS SNPP 8-day periods, 2012-01-01 to 2026-09-29. SST is the mean of the OISST days inside each
  period.
- **Baseline (training) period: 2012-01-01 to 2019-12-31.** Every climatology, percentile, scaler and threshold is
  fitted on baseline periods only. **Test period: 2020-01-01 to 2026-09-29.**
- **Climatology:** per cell and 8-day slot *s* (0–45, from the period start), the mean over baseline periods in slots
  *s* − 1, *s* and *s* + 1 (circular). At least 6 valid values are needed, otherwise the value is missing.
- **Anomalies:**
  - x′ = log10 x − climatology, for chlorophyll-a (chl), POC, Kd490 and PAR;
  - SST′ = SST − T_clim (°C).

## 2. Index (WP2)

- **Demand:** ln D = (SST′ / 10) · ln Q10. Q10 = 2 is primary; Q10 = 3 is always reported. A verdict that differs
  between the two is reported as Q10-sensitive.
- **Supply:** ln S = ln 10 · mean(chl′, POC′). Both must be valid.
  - The mean (not the sum) keeps two redundant variables from being counted twice.
  - chl′ and POC′ are also reported separately.
  - **Chl:POC** (log10 chl − log10 POC, as an anomaly) is reported as a descriptive physiological-state indicator.
- **Squeeze:** Q = ln D − ln S. The two-axis version is (ln D, ln S).
- **Light.** Kd490 and PAR do not enter the squeeze.
  - With no mixed-layer depth there is no defensible functional form for light limitation.
  - Kd490 is derived from the same blue/green reflectance ratio as chlorophyll and is expected to be redundant with it.
  - Both are reported in the redundancy diagnostics, used as WP4 predictors, and mapped.
- **Redundancy diagnostics (reported, not used to pick variables after the fact):**
  - the correlation matrix and PCA of (SST′, chl′, POC′, Kd490′, PAR′) over baseline cell-periods;
  - rule: if |r(Kd490′, chl′)| > 0.8, Kd490 is redundant with supply and stays out of any supply variant.

## 3. Regimes and thresholds (WP2)

Storms are analysed on 150 km discs, so regimes are defined on the same scale.
- **Disc anomalies:**
  - the mean of valid cell anomalies within 150 km of a centre;
  - at least 20% of the disc's ocean cells must be valid.
- **Reference discs:** centres on a 1° grid (0.5°N … 24.5°N, 50.5°E … 99.5°E), all baseline periods.
- **Regions:**
  - Bay of Bengal (5–22°N, 80–95°E);
  - central and eastern Arabian Sea (8–22°N, 62–75°E);
  - the rest of the box.
  A storm point takes the region of its disc centre.
- **Thresholds per region, from baseline reference discs:**
  - demand high: SST′ above its P_d percentile;
  - supply low: S′ = mean(chl′, POC′) below its P_s percentile.
  - Primary: **P_d = 90, P_s = 20.**
  - Sensitivity: (80, 20), (95, 20), (90, 10), (90, 30).
- **Regimes:**
  - **squeezed:** demand high and supply low;
  - **demand-stressed:** demand high only;
  - **supply-stressed:** supply low only;
  - **neutral:** neither.
- Thresholds are fixed by this rule. They are never chosen by looking at the storm results.
- **Exploratory, if time allows:** a Gaussian mixture (2–6 components, chosen by BIC) on standardised (SST′, chl′,
  POC′, PAR′) baseline reference discs. It is exploratory; no verdict depends on it.

**WP2 report** (`docs/reports/stress_index.md`):
- maps of mean Q and regime frequency;
- seasonal cycles of ln D, ln S and Q for the two named regions;
- threshold sensitivity (regime frequencies, baseline and test periods);
- the redundancy diagnostics.

## 4. Storms (WP3)

**Points.** Primary points of the existing North Indian Ocean storm table (IBTrACS, JTWC ≥ 34 kt, ≥ 50 km from land,
2012–2026), using the existing heatwave flag:
- heatwave: ≥ 50% of the 150 km disc in a Hobday heatwave at D0 − 3;
- normal: < 10%;
- points in between are excluded from heatwave comparisons.

**Windows** (the existing bloom rule):
- pre = the latest 8-day period ending on or before D0 − 2;
- post1, post2 = the first two periods starting on or after D0 + 1;
- a post value is the mean of the valid post1 and post2 disc values;
- recovery uses post1 to post8 (about 64 days).

**Control** (the existing T4 rule):
- the same disc and the same calendar 8-day periods, in other years of 2012–2026;
- no storm fix (any strength) within 500 km between the start of the pre period and the end of post2;
- the same heatwave class on the same calendar day (D0 − 3).

The control change is the mean over qualifying years.

**Statistics:**
- Effects are differences in means.
- 95% intervals and two-sided p-values come from a bootstrap that resamples storms, not points (2,000 resamples,
  seed 0).
- **Holm correction across the four confirmatory tests** (H1-S, H2a, H2b, H3) at α = 0.05, with Q10 = 2.
- A covariate-adjusted version is reported as robustness: OLS with wind, translation speed, |lat|, basin and season,
  and the same bootstrap.

**Hypotheses:**

- **H1: heatwaves raise the pre-storm squeeze, mostly through demand.**
  - Reported: Q_pre, ln D_pre and ln S_pre, heatwave minus normal. The demand part is by construction.
  - **Confirmatory test H1-S:** pre-storm supply is lower over heatwaves (ln S_pre difference < 0).
- **H2: storms relieve the squeeze, more so over heatwave water.** ΔQ = Q_post − Q_pre.
  - **H2a (confirmatory):** storm ΔQ minus control ΔQ < 0, all points with heatwave ∈ {0, 1}.
  - **H2b (confirmatory):** that storm-minus-control ΔQ is more negative over heatwaves (heatwave minus normal < 0).
  - Both are reported with their demand and supply components. The chlorophyll half of the supply component restates
    the existing bloom measure; it is not a new test of the final heatwave-bloom verdict, which stands.
- **H3: the relief persists.**
  - Relief at a post period means Q_k < Q_pre.
  - **Confirmatory test:** among points relieved at their first valid post period, the share still relieved at
    post2 is above 50%, with the 95% interval above 50%.
  - Reported: recovery time, meaning days from D0 to the start of the first valid post period with Q_k ≥ Q_pre. It
    is censored at post8 and summarised with a Kaplan–Meier median, heatwave against normal (descriptive).
- **H4 (exploratory): groups respond differently.**
  - Spearman correlations of the existing post-storm group changes (`d_peuk`, `d_syn`, `d_pro`, PACE era) and of
    the VIIRS records (`rec_*_nosst` minus `recpre_*_nosst`) with ΔQ and Δln S, by heatwave class.
  - Tier labels are carried: picoeukaryotes are a relative index; *Synechococcus* and *Prochlorococcus* are
    EXPLORATORY.

**Transitions (descriptive):**
- 4 × 4 pre → post regime matrices, heatwave and normal;
- P(post regime is squeezed or demand-stressed), storm minus control;
- storm bootstrap intervals.

**Fallback rule (fixed now).** If H1-S, H2a, H2b and H3 all fail, `docs/storyline.md` leads with the existing
pre-registered results and the cloud-bias check, and the index is reported as a null.

**WP3 report:** `docs/reports/stress_storms.md`.

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-22 | First version, before any computation | pre-registered |
