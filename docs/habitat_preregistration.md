# Pre-registration: hospitable zones for picoeukaryotes, compared across heatwaves and cyclones, and forecast

Written 27 December 2026 and committed **before** any zone, zone change, budget or forecast score in this file was
computed. Before writing it we looked only at exposure and coverage: heatwave flags, storm tracks, and which cells
have a value at all. Later changes go in the change log at the end, dated and labelled post-hoc.

## The question

Heatwaves and cyclones have so far been measured in this project with different yardsticks. Here both are put on one:
**how much of the sea is hospitable to picoeukaryotes, and how much does each event take away or give back?**

- **Hospitable zone** (habitat suitability): water where the picoeukaryote relative index is above its sea's normal
  level, taken as the 2012–2019 median. By this definition about half of each sea is hospitable on average.
- It is a satellite index of one phytoplankton group, not a cell count and not a statement about all marine life.

## What we already knew (so this is not blind)

Earlier results on the same record, all in `docs/reports/`:
- The index is lower during heatwaves: −0.25 SD (central and eastern Arabian Sea) and −0.19 SD (Bay of Bengal), in the
  version without sea temperature (`climate.md`).
- The index rises after storms: +0.144 log10 over normal water and +0.153 over heatwave water, with no detectable
  difference between them (`cyclone_heatwave.md`).

So the **signs** of Q1, Q2 and Q3 below are expected. What those tests add is their size on one common measure. **Q4 (the
balance) and the forecast gates (F1, F2) are new: nothing like them has been computed.**

**Not reopened.** The final verdict on the heatwave effect on the post-cyclone chlorophyll bloom (T1: no meaningful
effect, 448 storms) stands whatever is found here.

## Part A. The comparison

### A1. Record

- Picoeukaryote relative index, VIIRS SNPP, the version trained **without sea temperature**
  (`data/interim/climate/cells_peuk_no_sst_snpp.nc`): 0.25°, 8-day periods starting 2012-01-01 to 2026-09-22, SD units.
- MOANA's picoeukaryote equation has no temperature term either. A heatwave therefore cannot lower the index by
  construction.
- The record is placed on the full 8-day calendar. A missing period stays missing; it is never skipped over.

### A2. Waters

- **Arabian Sea:** west of 77.5°E. **Bay of Bengal** (with the Andaman Sea): east of it. This is the storm table's split.
- **Study cells:** cells of the record at 5°N or higher, within 300 km of at least one primary storm point of 2012–2026
  (JTWC ≥ 34 kt, ≥ 50 km from land). This keeps the comparison to waters that cyclones reach.

### A3. Zone and anomaly

- Threshold per sea: the **median** of the index over study cells and baseline periods (2012-01-01 to 2019-12-31). The
  median is chosen because it leaves the same room for a loss as for a gain. A higher threshold would favour gains.
- I = 1 where the index is above its sea's threshold, 0 where it is not, missing under cloud.
- F = the baseline frequency of I in the same cell and 8-day slot (slots s − 1, s, s + 1; at least 6 values).
- **Zone anomaly A = I − F**, in percentage points of area after averaging. Comparing each cell with its own normal
  removes place, season and the bias from which cells happen to be cloud-free.

### A4. Units: four conditions

Discs of 150 km. A disc value is the mean of A over its valid study cells and needs at least 20% of them. Months:
March–June and September–December, the cyclone seasons.

- **Storm discs:** the primary points of the storm table at 5°N or higher.
  - Class: the existing flag, i.e. the disc's heatwave share three days before the storm (≥ 50% heatwave, < 10% normal).
  - Windows: *pre* = the latest period ending on or before D0 − 2; *post* = the mean of the valid ones of the first two
    periods starting on or after D0 + 1. This is the storm table's rule.
- **Storm-free discs:** centres on a 1° grid at 5°N or higher, within 300 km of a primary storm point, with at least 20
  study cells. The event period k plays the part of the storm's period.
  - Class: the disc's heatwave share on the first day of period k, with the same cut-offs.
  - Windows: *pre* = k − 1; *post* = the mean of the valid ones of k + 1 and k + 2.
  - No storm fix of any strength within 500 km from the start of k − 1 to the end of k + 2.
- A disc counts only if its *pre* value and at least one *post* value are valid.

| Condition | Discs |
| --- | --- |
| Normal (N) | storm-free, normal water |
| Heatwave only (H) | storm-free, heatwave water |
| Cyclone only (C) | storm, normal water |
| Both (B) | storm, heatwave water |

### A5. Estimates and intervals

- **Strata:** sea × season (four). Each storm disc is compared with the mean storm-free disc of its own stratum, and
  the differences are averaged over storm discs. For H against N, the strata are weighted as the storm discs are.
- **Intervals:** 95%, from 2,000 resamples of whole calendar years (15 years, seed 0). Everything in a year moves
  together: storms, heatwaves, storm-free discs and exposure. Two-sided bootstrap p-values.
- **Holm correction** across the four confirmatory tests, α = 0.05.

### A6. Confirmatory tests

| Test | Statistic | Expected |
| --- | --- | --- |
| **Q1. What heatwaves take** | *pre* level, H minus N | below 0 |
| **Q2. What cyclones give, normal water** | change (*post* − *pre*), C minus N | above 0 |
| **Q3. What cyclones give, heatwave water** | change, B minus H | above 0 |
| **Q4. The balance** | R = area-days gained after cyclones ÷ area-days lost in heatwaves, per year | not known; tested against 1 |

**Q4 in detail.**
- *Loss.* A cell-period is in a heatwave when at least 50% of its days are, and normal below 10%. In each sea × season
  (four seasons: January–February, March–June, July–August, September–December):
  - effect = area-weighted mean A in heatwave cell-periods minus that in normal ones, both with no storm fix within
    500 km in periods t − 2 to t;
  - exposure = area × days of all heatwave cell-periods.
  - Loss = Σ effect × exposure, over study cells, per year.
- *Gain.* For each lag ℓ = 1 to 8 periods after the storm (64 days):
  - effect Eℓ = the change from *pre* at that lag, storm disc minus the mean storm-free disc of the same class and
    stratum. Storm-free discs must stay free of storms from k − 1 to k + ℓ. A storm disc drops out once another
    storm's primary point comes within 150 km;
  - exposure = the area of study cells within 150 km of the storm's primary points, counted once per storm;
  - storms over partly heated water (10–50%) have no class. They are left out of Eℓ, but their area is counted. The
    same holds for the few storms outside the cyclone seasons.
  - Gain = Σ over storms of area × 8 days × Σ Eℓ, per year.
- R is read only if the loss is below 0 and the gain above 0, each with an interval excluding 0. Otherwise the report
  says the balance could not be estimated.
- Reading: interval below 1, "cyclones give back only part of what heatwaves take"; above 1, "cyclones give back more
  than heatwaves take"; containing 1, "we cannot tell which is larger".
- A test whose interval includes 0, or whose Holm p is 0.05 or more, is reported as "no detectable effect".
- Loss and gain are also given as the hospitable area missing or added on an average day (km²) and as a share of the
  normal hospitable area.

### A7. Secondary and sensitivity results (reported, no verdict)

- **Reset:** the *post* level, B minus N. Is heatwave water back to normal after a cyclone?
- **Does a heatwave change what the cyclone gives?** (B − H) minus (C − N), in change. This is descriptive and does not
  touch T1.
- **Sea against sea:** Q1–Q4 in each sea, and the Arabian Sea minus the Bay of Bengal for Q1 and Q2. Any class with
  fewer than 15 storms in a sea is marked *not enough data*. We know already that the Arabian Sea has 8 usable
  heatwave storms, so its "both" row will carry that mark.
- **Same-year comparison for Q1:** heatwave and normal discs compared only within the same year, sea and season. This
  guards against slow drift of the sensor and against El Niño years.
- Thresholds at the 60th and 75th percentile; radii of 75 and 300 km (the heatwave class then uses the same radius);
  lags of 32 days in Q4; storm-resampled intervals for Q2 and Q3.
- The index itself (SD units) in place of the zone.
- Other records: the main record (with sea temperature), SNPP and NOAA-20 (2018–2026); and a zone built the same way
  from chlorophyll-a, with the share of cells on which the two zones agree.
- **EXPLORATORY groups:** *Synechococcus* and *Prochlorococcus* (Route D without sea temperature), always labelled.
- **Placebo:** each storm disc moved to the same calendar periods of other years, where no storm came within 500 km. Q2
  and Q3 should then be near 0. If a placebo interval excludes 0, the report must say so next to the result.

### A8. Why: the water column (descriptive)

From Copernicus ARMOR3D (observation-based, daily): mixed-layer depth, temperature at 100 m, surface salinity. 8-day
means on the 0.25° grid, as anomalies from the same baseline slots.
- From July 2025 the near-real-time version is used. In each cell it is shifted by its mean difference from the
  multi-year version over their overlap (8 September 2024 to 30 June 2025).
- The same contrasts as Q1–Q3, and Spearman correlations between a storm's zone change and its mixed-layer and 100 m
  temperature changes, with storm-resampled intervals.
- ARMOR3D smooths storm wakes, and it already contains the Argo floats. It is used to explain, not to prove.

## Part B. The forecast

**Question.** Standing at the end of an 8-day period, can we say which cells will be hospitable in the next one, better
than simple rules?

- **Target:** I in each study cell at h = 1 period ahead (primary) and h = 2.
  - Satellite composites arrive a few days late, so h = 2 is the realistic working lead. h = 1 assumes no delay.
- **Split:** train on target periods in 2012–2019; test once on target periods from 2020-01-01 on.
- **Leakage guard:** for a training row, every climatology used (index, F, ocean anomalies) leaves out that row's own
  year. For test rows it is the 2012–2019 one. The two sea thresholds are one number each and use all baseline years.

**Predictors, all known at the end of period k:**

| Group | Variables |
| --- | --- |
| History | index anomaly at k and k − 1; mean anomaly at k over 3 × 3 and 7 × 7 cells; last valid anomaly within 4 periods and its age |
| Normal state | F and (index climatology − threshold) at the target slot |
| Place and season | latitude, longitude, sea; sine and cosine of the target slot |
| Ocean state | sea temperature anomaly; heatwave share of the period; mixed-layer depth and its anomaly; 100 m temperature anomaly; surface salinity anomaly |
| Cyclones | strongest wind within 150 km and within 300 km in period k and in k − 1 (0 if none); days since the last ≥ 34 kt fix within 300 km, capped at 64 |

**Models (settings fixed, no tuning):**
- *Full model, the candidate:* LightGBM classifier with the project's Route A settings (400 trees, learning rate 0.05,
  63 leaves, 200 samples per leaf, 0.8 row and column sampling, seed 0). Missing inputs are left to LightGBM. At most
  2 million training rows, drawn with seed 0.
- *History model:* the same, with only the first three predictor groups.
- *Climatology:* F. *Persistence:* the last valid state within 4 periods, as 0 or 1, else F.
- *Logistic regression* on all predictors: reported, not gated.

**Scores:** Brier skill (1 − Brier score of the model ÷ that of the baseline) and the share of cells called right
(probability ≥ 0.5). Intervals: 95%, resampling blocks of 8 consecutive test periods (64 days), 2,000 draws, seed 0.

**Gates, judged separately for h = 1 and h = 2:**
- **F1, a usable forecast:** the full model beats climatology **and** persistence on both scores, all four intervals
  excluding 0.
- **F2, the ocean state helps:** the full model beats the history model on Brier skill, interval excluding 0. Only then
  may we say that knowing about heatwaves, cyclones and the mixed layer improves the forecast.

**What follows:**
- F1 fails at a lead: no forecast product at that lead, and the failure is reported.
- F1 passes, F2 fails: the forecast is offered as "recent state plus season".
- Both pass: the forecast is offered as driven by the ocean state as well.

**Reported, no gate:**
- scores inside heatwaves and within 32 days and 300 km of a cyclone;
- reliability by probability bin;
- predictor-group shares (SHAP);
- a "perfect ocean forecast" run that also sees the ocean state and cyclones of the target period. It shows the most a
  Copernicus ocean forecast could add.

**Copernicus forecast archive.** Past forecasts are not kept by the service. From late December 2026 each day's 10-day
forecast is saved, so a later test can use real forecasts. That test needs its own dated entry here before it runs.

## Part C. A forecast for days that have not happened yet

Added on 28 December 2026 and committed before any number in this part was computed and before any of the files the
index is built from (VIIRS colour and sunlight of our waters) was downloaded for a day after 29 September 2026. Parts A
and B do not change.

**Why.** Part B was scored on past dates. A forecast that is written down and published before its days begin cannot be
adjusted afterwards. It also answers a practical question: Suomi NPP, the satellite behind the record, was switched off
for good on 2 November 2026 (notices by NASA Earthdata and NOAA). Any forecast from now on has to run on its sister,
NOAA-20.

**What we already know.** NOAA-20's record *with* sea temperature has been compared with Suomi NPP's (`sensor_comparison.md`,
`confusion_matrices.md`). Its record *without* sea temperature, the version the zone is built from, has never been made.

### C1. Input

- NOAA-20 VIIRS 8-day files, the same five colours and sunlight as before. NASA's standard files where they exist,
  its near-real-time files after that.
- The index from NOAA-20: the model of the record without sea temperature, same settings, trained on NOAA-20's own
  training pixels of the PACE era (up to 10,000 per period, 118 periods up to 29 September 2026). Its estimate (log10
  cells/mL) is turned into SD units with Suomi NPP's mean and SD, so that both satellites speak the same scale.
- Same 0.25 degree cells, same waters. Thresholds and normal state stay those of Suomi NPP in 2012–2019.
- Pixels outside the range seen in training are left out, as in the record.

### C2. Model

The published history models of Part B for one and two periods ahead, unchanged (`zone_history_model_h1.txt`, `_h2.txt`;
trained on 2012–2019). F2 failed, so the forecast is offered as recent state plus season, and the history model needs
nothing but the index. Nothing is trained again.

### C3. Two checks before a forecast is issued

1. **Can NOAA-20 stand in?** All target periods from 1 January 2020 to 22 September 2026. The recent state comes from
   NOAA-20, the truth from Suomi NPP. A lead passes if the forecast beats the season **and** persistence on both scores of
   Part B, all four intervals excluding 0 (same blocks and draws). Also reported: the share right next to the same model
   fed with Suomi NPP, on the same cells. **A lead that fails gets no forecast.**
2. **Are the quick files good enough?** For the periods that have both kinds of file, the share of cells that get the same
   call (hospitable or not). Below 95%, the page says so at the top and the forecast is called experimental.

### C4. The months after the study

Every period from 30 September to 26 December 2026 (11 periods) is forecast from the periods before it and compared with
what NOAA-20 then saw. Reported: share right and Brier score beside the season and persistence. **No verdict:** eleven
periods are too few, and the truth here comes from the same satellite as the input.

### C5. The forecasts

- **First issue,** as soon as C3 is done: made from the periods up to 19–26 December 2026, for 27–31 December (already
  running when it is made) and for **1–8 January 2027**.
- **Second issue,** when NOAA-20's files for 27–31 December are out: for 1–8 January and **9–16 January 2027**, the week of
  Review I.
- Each issue is stored with the time it was made, the last day of data and the names of the files it used, and is committed.
  It is never edited afterwards. When the satellite has seen the days, it is scored in the same way as C4 and shown
  **whatever the score is**.

### C6. What it says and what it does not

The chance that a cell will be hospitable, that is, that the picoeukaryote index will be above its sea's 2012–2019
median. No cell count, no statement about fish, no warning service.

### C7. The series

Added on 29 December 2026, 14:21, before the second issue existed and before any issue had been scored.

- **One issue for every 8-day period** of NOAA-20, from the period that ends on 31 December 2026 (the second issue of C5) to the one that ends on 24 May
  2027. With the first issue that makes 20. A background job on the project's Mac makes them (`scripts/forecast_job.py`), with the code as it stood when
  the job was switched on and the models of C2.
- **An issue is made only while its second period has not begun.** If NASA's file or the Mac comes too late, there is no issue from that period. Nothing is
  made afterwards; the gap stays visible in the list.
- **The score** is the one of C5: share of cells right and Brier score, beside the season and persistence. It uses NASA's near-real-time file until the
  standard one is out about five weeks later, so a score can still move a little. The forecast itself never changes.
- **One comparison at the end, fixed now.** Only the forecasts for days 9 to 16 count, because they are always written down before their days begin: 20
  periods, 1 January to 9 June 2027. Over all cells seen, share right and Brier skill against the season and against persistence, with 95% intervals from 2,000
  draws of blocks of four periods. *The forecast holds* if both scores beat the season and both intervals exclude 0. With five blocks such an interval is rough, so
  the number of periods in which the forecast had more cells right than the season stands beside it. With fewer than 12 scored periods there is no verdict.
- **Expected:** 82 to 88% of cells right, 2 to 4 points more than the season; best in January and February, weakest in April and May, when heatwaves and
  cyclones come.
- If the series is stopped earlier, the change log says when and why.

### C8. The deep network beside it

Added on 29 December 2026, 20:22, while the networks of `accuracy_preregistration.md`, Part L, were still being compared inside 2012–2019, before their final test on
2020–2026 was run and before any network had seen a map of NOAA-20. What is known at this moment: inside 2012–2019 every network scored so far had a lower Brier score than the
published settings, by about 1 to 2% for days 1 to 8 and by about 3 to 5% for days 9 to 16.

**Why.** A test on past years can be run once. After that, only days that have not happened yet are a clean test. If the network wins on the past years, the two should meet on
new days too.

- **Only if** the final test calls the network *better* for days 9 to 16, **and** the chosen network needs nothing but the index, because the background job prepares nothing
  else. Otherwise there is no second series, and the page of Part L says why.
- **One check first**, the one of C3.1: the networks are fed with NOAA-20, the truth comes from Suomi NPP, 1 January 2020 to 22 September 2026. Both leads have to beat the season
  and persistence on both scores, all four intervals excluding 0. Reported beside it: the published history models, fed in the same way, on the same cells.
- **Also reported, without a verdict:** the 11 periods from 30 September to 26 December 2026 (C4), which no network has seen either: share right and Brier score of the network, the published
  model and the season, all from NOAA-20.
- **What makes the forecast.** The five networks per lead of the final test, unchanged, and the mean of their chances. The same index, cells, thresholds and normal state as in C1. Nothing is trained
  again.
- **When.** From the same data and for the same days as the published forecast, stored in the same commit, in `results/forecasts/network/`. The first one is made
  from the data up to 26 December 2026. It counts only if it is on GitHub before 1 January 2027.
- **The published forecast stays the forecast of this project**, and C7 stays as it is. If the network's part of the job fails, the published forecast goes out without it. A
  network forecast that was not stored before its days 9 to 16 began is not made up; the gap stays visible.
- **One comparison at the end, fixed now.** Days 9 to 16 only, all periods of C7 for which both forecasts exist and the satellite saw something: the network's Brier skill over the published forecast, on
  the same cells, with a 95% interval from 2,000 draws of blocks of four periods. Above 0 the network is *better*, below 0 *worse*, otherwise there is *no clear difference*.
  With fewer than 12 scored periods there is no verdict. Beside it stand the share of cells right of both and the number of periods in which the network had the lower
  Brier score.
- **Expected:** a Brier score 1 to 5% lower than that of the published forecast. Twenty periods are few for such a small step, so *no clear difference* is the most likely verdict even if
  the network is a little better.

## Outputs

- `picopast habitat-compare` → `docs/reports/habitat_comparison.md`, `data/interim/habitat/comparison.json`
- `picopast habitat-forecast` → `docs/reports/habitat_forecast.md`, `data/interim/habitat/forecast.json`
- `picopast forecast-now` → `docs/reports/forecast_now.md`, `results/forecasts/` (one file per issue)
- `picopast forecast-beside` → `docs/reports/forecast_beside.md`, `results/forecasts/network/` (one file per issue), if C8 comes into force

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-27 | First version, before any computation | pre-registered |
| 2026-12-27 | Details the text left open, fixed in the code before its first run (commits `0b2efce`, `6680660`): a storm disc south of 5°N adds area but no effect; when a record starts late (NOAA-20, 2018), its normal state comes from its own years, and SNPP is shown for the same years; a placebo disc takes the class of the water it finds in the other year; in the logistic regression a missing input counts as its mean | clarification, before results |
| 2026-12-27 | Added after the results were seen: the loss from same-year comparisons only; the loss in the cyclone seasons only; the lift on days 17–64, normal minus heatwave water; the split of the balance into strength and reach. No verdict depends on them | post-hoc |
| 2026-12-27 | Added after the results were seen: the reach of heatwaves and cyclones in 1982–1996, 1997–2011 and 2012–2026, from heatwave flags and storm tracks alone (`picopast habitat-history`). Waters: all sea in the box north of 5°N, because the study waters were chosen by recent storm tracks. It uses no phytoplankton and tests nothing | post-hoc, descriptive |
| 2026-12-27 | Added after the results were seen, while building the app. (1) The cyclone's gain counted cell by cell over the crossed water, as the loss is, because a mean over storm points gives slow storms more weight than the area they cover: +16.2 points in the first two periods instead of +18 to +19, and 13% [4–27%] given back instead of 15%. (2) The same as a level after the cyclone, without allowing for where the water started: 8% [2–16%]. (3) Q1–Q3 in 2012–2019 and in 2020–2026: the gain is there in both. No verdict changes. The story no longer calls cyclones and heatwaves "about equally strong" | post-hoc |
| 2026-12-27 | Added after the results were seen, while writing the article: the record without sea temperature had never been scored on its own; only its sibling with sea temperature had. Scored on the same folds (`picopast record-check`): error 38% below the seasonal average on six held-back months and on held-back places; 88% of the held-back months' pixels on the right side of the median, against 80% for the season alone. Nothing in the comparison changes | post-hoc |
| 2026-12-27 | Added after the results were seen, while comparing the documents with the plan of Review 0: the zone built from chlorophyll in each sea on its own. Reason: 165 of the 181 ship stations behind the picoeukaryote index are in the Arabian Sea, while the balance can be read only in the Bay of Bengal | post-hoc; no verdict changes |
| 2026-12-28 | Part C added: a forecast for days that have not happened yet, from NOAA-20, because Suomi NPP was switched off on 2 November 2026. Written before any NOAA-20 record without sea temperature existed and before any VIIRS colour or sunlight file of our waters for a day after 29 September 2026 was downloaded | pre-registered |
| 2026-12-29, 14:21 | C7 added: from the second issue on, one issue for every 8-day period until 24 May 2027, with one comparison at the end. Written before the second issue existed and before any issue had been scored | pre-registered |
| 2026-12-29, 18:19 | The background job of C7 is switched on again before its first forecast. Its code now also keeps what the satellite saw on the scored days (`results/forecasts/seen.nc`), and `scores.json` lists the months after the study period by period. How a forecast is made and scored, the models and every rule stay as they were; no forecast of the series has been scored yet | clarification, before results |
| 2026-12-29, 20:22 | C8 added: if the deep network of Part L wins its final test, it forecasts the same days beside the published forecast, with one comparison at the end. Written before that test was run and before any network had seen a map of NOAA-20 | pre-registered |
| 2026-12-29, 20:31 | C8: the 11 periods of C4 are reported for the network as well, without a verdict. Added before the final test and before any network had seen NOAA-20 | clarification, before results |
| 2026-12-29, 22:44 | C8 is in force: the U-Net won its final test at both leads and needs nothing but the index, and fed with NOAA-20 it passes the check of C3.1 at both leads (`docs/reports/forecast_beside.md`). Its first forecast, for 27 December to 8 January, was put on GitHub at 22:44, before 1 January 2027, so it counts. The one comparison follows when the last days, up to 9 June 2027, have been seen | result of the check |
