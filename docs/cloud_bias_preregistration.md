# Pre-registration: cloud selection bias in post-storm chlorophyll (WP5.1)

Written 22 December 2026, before any missingness statistic or relaxed-window bloom has been computed. Later changes
go in the change log, dated and labelled post-hoc.

## Why

The final heatwave-bloom test uses points with a usable bloom only. A bloom needs:
- a valid pre-storm 8-day disc mean;
- at least one valid mean in the first two post-storm periods;
- each with at least 20% of disc pixels valid.

Cloud after a storm removes points. If it removes heatwave and normal points differently, the verdict could be biased.

## Sample

The final test's pooled primary points:
- North Indian Ocean, VIIRS 2012–2026 and MODIS-Aqua 2002–2011;
- South Indian Ocean, both eras;
- heatwave ∈ {0, 1}.

M = 1 when `bloom` is missing.

## Q1: who is missing

- Missing share by heatwave class, wind band (34–63, ≥ 64 kt), season, basin and era.
- **Primary statistic:** missing share, heatwave minus normal. 95% interval from a bootstrap over storms (2,000
  resamples, seed 0).
- **Adjusted version:** a linear probability model of M on heatwave, wind, translation speed, |lat|, south, MODIS era
  and season, with the same bootstrap.
- **Reading:** missingness "differs by heatwave" if the primary interval excludes 0.

## Q2: a relaxed window (the pre-registered fix)

- **Pre:** the latest 8-day period ending on or before D0 − 2 that has a valid disc mean, searching back up to 3
  periods (24 days).
- **Post:** the mean of the valid disc means among the first **three** periods starting on or after D0 + 1, instead of
  two.
- Disc (150 km), anomaly definition (slot climatology already used by the storm table) and the 20% rule are
  unchanged.
- **Rerun:** final-test T1 (pooled heatwave effect on the bloom, 99% interval, same covariates, ±0.05 log10
  threshold) on the relaxed bloom.
- **Reported:** the new number of usable points and storms, and whether the T1 verdict changes.
- **Not rerun:** T4 (storm minus no-storm control). Its control uses the fixed windows.
- **The final verdict stands by its own rule.** This is a robustness check and is labelled as one.
- **Secondary:** the relaxed bloom for the North Indian Ocean alone (VIIRS era), so WP3's supply component can be
  checked for the same bias.

## Output

`docs/reports/cloud_bias.md`, `data/interim/stress/cloud_bias.json`.

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-22 | First version, before any computation | pre-registered |
