# Pre-registration: a gated forecast of the picoeukaryote relative index (WP3)

Written 22 December 2026, before any forecast model was fitted or scored. Binding once committed. Later changes go in the change log, labelled post-hoc.

## Question

Can climate indices, sea temperature and the record's own recent past forecast the monthly picoeukaryote relative-index anomaly 1–3 months ahead better than climatology **and** persistence? If not, the forecast stage is dropped and a short null report is written. **No tuning after the first scored run.**

## Target

- **Source:** `data/products/reconstruction/snpp_8D_regional_means.csv`. This is the Route A picoeukaryote record (relative-index tier), 8-day regional means, 2012–2026.
- **Monthly value:** the mean of the 8-day values whose period starts in that month. A month counts as observed if at least one 8-day value exists.
- **Anomaly:** the monthly value minus that calendar month's mean, divided by the SD of all monthly values, both fitted on the training part only.
- **Regions:**
  - *Primary:* the study box (`study_box`).
  - *Secondary* (reported, no gate): the other regions in the file.
- **Leads:** h = 1, 2 and 3 months.
  - *Primary:* h = 1.
  - h = 2 and h = 3 are reported with the same rule but do not decide the gate.

## Predictors, all known at the forecast origin month t (no future information)

- **Own anomaly:** at t, t − 1 and t − 2. A missing value is filled with 0 (the climatology), and a 0/1 missing flag is added for each.
- **ONI:** the value labelled t − 1. NOAA's ONI labelled month m is a 3-month mean centred on m, so it uses month m + 1. The latest value usable at origin t is therefore the one labelled t − 1.
- **DMI:** the monthly value at t − 1. It is published after the month ends.
- **OISST anomaly:** the study-box mean of the daily OISST anomaly against the 1991–2020 climatology, from the heatwave cube in `data/interim/heatwave_end/`, averaged over month t.
- **Season:** sin and cos of the target month.

## Models (fixed, no tuning)

- **Ridge** (the candidate): standardised inputs, α = 1. The scaler is fitted on the training part.
- **Baselines:**
  - *climatology:* the anomaly forecast is 0;
  - *persistence:* the anomaly at t, held for every lead;
  - *damped persistence:* φʰ × the anomaly at t, with φ the lag-1 autocorrelation of the training anomalies.

## Validation

- **Expanding-window CV.** For every origin from January 2018 to the last origin whose target lies before the held-out year:
  - the training part is every (origin, target) pair whose target month is at or before the origin month t,
    so only data already observed at t is used;
  - climatology, SD, the scaler, φ and the ridge are all refitted;
  - each forecast is scored against the observed anomaly.
- **Held-out year.** The last 12 observed target months of the record are scored once, with models trained on everything before each origin (the same expanding rule). They are not looked at before the run.
- **Only observed months are scored.** Monsoon cloud leaves some months empty.

## The gate (decides whether the forecast stage stays)

**Scores.** MSE skill against climatology, SS_clim = 1 − MSE_ridge / MSE_clim, and against persistence, SS_pers = 1 − MSE_ridge / MSE_pers.

**Interval.** Each skill gets a 95% interval from a moving-block bootstrap over the held-out months: blocks of 3 months, 2,000 draws, seed 0.

**Passes** only if, for the study box at h = 1 on the held-out year:
- SS_clim > 0, with its interval excluding 0, **and**
- SS_pers > 0, with its interval excluding 0.

**If it fails:** a short null report (`docs/reports/forecast.md`) states the numbers. The stage is dropped from the product and the paper body.

**Expected:** with 12 held-out months the interval will be wide, so a failure is likely and is acceptable.

## Also reported (no verdict)

- The expanding-window CV skills (2018 onward) for every region and lead, against all three baselines.
- Damped persistence against climatology, which shows whether the record has any usable memory.

## Limits

- **The target is a reconstruction.** It is the Route A picoeukaryote record (a model of MOANA), not an observation of cells.
- **Cloud gaps.** Monsoon cloud makes June–September means rest on few pixels.
- **Few months.** About 165 months, so even a real effect may not pass the gate.

## Change log

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-22 | First version, binding | Written before any forecast model was fitted. |
| 2026-12-22 | Training rule corrected: training targets must lie at or before the origin month t (was "strictly before the origin's target", which for leads 2–3 would use months not yet observed at t). | Found while writing the code, before any model was fitted or scored. Removes leakage; no result had been seen. |
| 2026-12-22 | Index source and missing values: DMI and ONI are read from a fresh download (`data/raw/indices_20261222/`, PSL HadISST DMI and CPC ONI). The DMI series ends in May 2026, so where the t − 1 value is missing, the last published value is carried forward (what a forecaster would have). A variant without DMI is reported descriptively. | Found before any model was fitted or scored; no result had been seen. The earlier index files are left unchanged so past analyses keep their inputs. |
