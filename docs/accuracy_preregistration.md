# Pre-registration: more data, other seas, confusion matrices and model settings

Written 28 December 2026 and committed **before** any comparison in this file was computed. Later changes go in the
change log at the end, dated and labelled.

**What we looked at first.** Only what exists: the dates, places, depths and typical size of the new ship counts, and
which satellite files are available. No new count has been put beside a satellite value, and no new input has been
given to a model.

**What we already knew** (so this is not blind):
- The picoeukaryote index passed check C: ρ = 0.51 [0.24, 0.64] against 181 stations of 1993–2005, 165 of them in the
  Arabian Sea.
- The record without sea temperature puts 88% of held-back pixels on the right side of the median; the season alone 80%.
- Most of the loss of skill happens between PACE's full spectrum and the five VIIRS bands (`docs/reports/rq2_information.md`).

**What cannot change here.** The pre-registered results of `docs/habitat_preregistration.md` stay on the record they were
computed with. The final verdict on the cyclone bloom (T1) stays closed. *Synechococcus* and *Prochlorococcus* stay
exploratory whatever these checks show, unless a new dated decision says otherwise.

---

## Part A. New ship counts from the satellite years

### A1. The Bay of Bengal in 2025 (the trust gate's main test)

The gate of 16 November could not be used because no open cell count from the PACE years lay in the box. One cruise now
does: **TN444** (27 May to 16 June 2025, 9.9–13.4°N, 87.4–89.9°E) in SeaFlow v2.0 (Zenodo 25534888, CC BY 4.0), an
underway flow cytometer at about 5 m.

The rule in `docs/trust_gate_preregistration.md` applies as it stands: same day, then the day before, then the day after;
median of 3 × 3 pixels with at least 5 valid; at least 25 km offshore; the same four numbers and the same limits. Three
details it does not cover:

- **Station-day:** one UTC date in one 4.6 km pixel, the median of its samples (the definition of check A).
- **Intervals:** one cruise cannot be resampled by cruise, so whole dates are resampled (2,000 draws, seed 0). Fewer than
  30 station-days, or fewer than 5 dates, is *insufficient matchups*.
- **One cruise is provisional.** The verdict is printed beside check C with the same weight. It neither removes a group
  that passed check C nor admits one that did not. If picoeukaryotes are *excluded* here, every document that says the
  index was checked against ship counts must say so too.

The cruise covers a small area for three weeks, so a low ρ can also mean there was little to rank. The spread of the
counts (10th to 90th percentile) is given next to it.

### A2. All five PACE-era SeaFlow cruises (no verdict for our sea)

MOANA was fitted in the Atlantic. TN444 and four Pacific cruises (TN440, TARA26, TN448, TN450) test it elsewhere. Same
matchup and numbers, whole cruises resampled, each cruise also shown alone. *Prochlorococcus* only where the
temperature file MOANA needs is available.

### A3. The record in its own years, 2015 to 2019

Until now only PACE-era maps were compared with (much older) counts. These four cruises test the reconstructed years:

| Cruise | Source | Time used |
| --- | --- | --- |
| I09N 2016 | BCO-DMO 723191, station dates from CCHDO | the 8-day period of the station's date, then the one before, then the one after |
| Eastern Indian Ocean, spring 2015 | authors' public files | mean of the record from 15 March to 18 May 2015 |
| Eastern Indian Ocean, spring 2016 | authors' public files | mean of the record from 20 March to 12 May 2016 |
| Eastern Indian Ocean, spring 2019 | authors' public files | mean of the record from 20 March to 6 June 2019 |

- The three spring cruises have no usable date per station (the date column is a spreadsheet fill-down), so they test
  **places, not days**. A pixel of a cruise mean needs at least two valid periods.
- Surface is 10 m or shallower. I09N's bottles are mostly at 20 m: they are used, labelled, and the result is repeated
  without that cruise. I09N stations 153 and 158 carry identical counts, so both are dropped.
- In the box, at least 25 km offshore, 3 × 3 median with at least 5 valid pixels.
- **Statistic:** Spearman's ρ within cruises. Counts and record are ranked inside each cruise and the ranks are pooled,
  because each cruise has its own instrument. Stations are resampled inside cruises (2,000 draws, seed 0).
- **Reading, as in check C:** *consistent* if the lower end is above 0 with at least 30 stations from at least 3 cruises;
  *not consistent* if the upper end is below 0.30; otherwise *inconclusive*.
- **Primary:** the picoeukaryote record without sea temperature, the one the story uses. Beside it, without a verdict: the
  main record, chlorophyll at the same stations, and (exploratory) *Synechococcus* and *Prochlorococcus* in the record
  learned from MOANA and in Route D.

---

## Part B. Can other satellites make the index more accurate?

The record is learned from VIIRS SNPP: five bands, their ratios, sunlight, position and season. Candidates, each added to
that:

| Candidate | What is added |
| --- | --- |
| Neighbours | means of our own bands over 3 × 3 and 9 × 9 pixels (less noise) |
| MODIS-Aqua | ten bands |
| OC-CCI | six bands from ESA's merged record |
| All | the three above together |
| OC-CCI alone | in place of VIIRS (would allow a record from 1997) |
| NOAA-20 | five bands; information only, because it starts in 2018 |

- **Left out on purpose:** sea temperature, mixed layer, storms, heatwaves, nutrients, and maps of the periods before or
  after. They would build into the index the very effects we test, or blur them in time.
- **Same pixels for all:** every pixel the present model uses. A missing extra input is left to LightGBM, so no candidate
  gains by dropping hard pixels. Settings as now.
- **Two tests:** held-back places (the five folds of 2° blocks used so far) and held-back times (five consecutive parts
  of the PACE years, each predicted from the others, with one period dropped on each side).
- **A candidate passes** if its error (RMSE, log10) is at least 3% lower than the present model's in **both** tests, with
  the 95% interval of the paired difference excluding 0 in both. Resampled: 2° blocks for places, runs of four periods for
  times; 2,000 draws.
- **If several pass,** the simplest one within 1% of the best is taken, in the order of the table.
- **It must also be steady.** Aqua's orbit has drifted since about 2022 and OC-CCI changes its mix of sensors. The new
  record minus the present one, averaged per year and sea over 2012–2026, may not move by more than 0.10 SD from its own
  mean. The heatwave effect is 0.19 to 0.25 SD, so a larger step could pass for a climate signal.
- **If one passes both:** a second record is built for 2012–2026, the story's four tests are repeated on it, and both sets
  of results are shown. If the second record changes a conclusion, the story says so.

---

## Part C. Does it work in other seas?

**Seas:** Arabian Sea, Bay of Bengal (split at 77.5°E, 0–25°N) and the **South China Sea** (0–23°N, 105–121°E, without the
Sulu Sea). At least 25 km offshore. All 8-day periods of the PACE years with PACE and VIIRS. Up to 5,000 pixels per sea and
period (seed 0), so every sea counts the same.

**The yardstick is our own PACE estimate** (MOANA), a model and not a count. This part shows whether what VIIRS sees can be
turned into the PACE index in another sea. It does not show that the index is right there. We found no open counts from the
satellite years in the South China Sea; if some turn up they need a dated entry here first.

- **C1. The model as it is.** Trained on the Arabian Sea and the Bay of Bengal, scored in all three. The South China Sea is
  never in its training.
- **C2. One sea teaches another.** Colour and light only (bands, ratios, sunlight), because position cannot carry over. Each
  sea in turn is the teacher and all three are tested: a 3 × 3 table. The same with season added is shown beside it.
- **Every score is out of time:** the five time parts of Part B.
- **Hospitable** means above the sea's own middle value: MOANA against its median, the model against the median of its own
  estimates in that sea, both from the training periods. That is how the story's zones work, and it needs no PACE data to
  draw a zone. The fixed-value version (the sea's MOANA median for both) is shown as well.
- **Reading:** the index *carries over* to a sea if ρ is at least 0.40 with its lower end above 0, **and** the balanced share
  right is at least 60% with its lower end above 50%. Runs of four periods are resampled (2,000 draws).
- Beside every score: the sea's own season as a rival, and what is lost against a model trained at home.

---

## Part D. Confusion matrices for everything that says yes or no

Descriptive; no pass or fail. Each matrix states what counts as "yes", what is taken as true, and what that truth is (a
satellite estimate, another satellite, or a ship count).

| Matrix | Truth | Guess |
| --- | --- | --- |
| Forecast, 8 and 16 days ahead | what the satellite showed, 2020–2026 | full model at 50%; season and "same as last seen" beside it |
| The same by sea, by season, in heatwave water, and within 32 days and 300 km of a cyclone | as above | full model |
| Record against PACE, held-back months and places, three groups; also in thirds (low, middle, high) | PACE estimate | the record's model, without sea temperature |
| Two satellites | NOAA-20's zone, 2018–2026 | SNPP's zone |
| Index and chlorophyll | zone from the index | zone from chlorophyll |
| Ship checks (check C and Part A) | count above the middle count (check C: of all its stations; Part A: of its own cruise) | satellite value above the middle value, taken over the same stations |
| Energy-stress model | bad conditions after a storm, storm left out | the model at 50% |
| Forecasts one to three months ahead | region above or below normal | the forecast |
| Other seas | Part C | Part C |

For each: the counts, share right, balanced share right, hit rate, share of "no" caught, precision, F1, Matthews'
correlation, and the share right by always giving the commoner answer. Intervals resample the same blocks as the result the
matrix belongs to.

---

## Part E. Are the model settings right?

- **The record's model.** Alternatives (more or fewer leaves, trees and samples per leaf; a random forest; a small neural
  network; ridge regression) are compared inside the first 18 months of the PACE years. The best one is then tested once
  against the present settings on the held-back places and the last six months. It replaces them only if the error is at
  least 1% lower in both, intervals excluding 0, and only in a second record (Part B).
- **The forecast.** Its settings were fixed in advance and its test years have been seen. Alternatives are compared by whole
  years inside 2012–2019 only. The result is reported as a check; the published forecast does not change.

---

## Part F. High-definition maps

Observed zones are drawn at the satellite's own 4.6 km; the forecast exists at 0.25° and is labelled so. No test uses the
maps. To avoid picking pretty examples, the events are chosen by rule:

- **Cyclone:** in each sea, the strongest storm of 2012–2026 (highest wind at a primary point) with at least 60% of its
  150 km track visible in the period before and in the one after.
- **Heatwave:** in each sea, the 8-day period with the largest heatwave area among those with at least 60% of the study
  waters visible, beside the same weeks of the nearest year with under 10% heatwave area.
- **Forecast:** the test period whose share right is closest to the average, not the best one.

---

## Outputs

`docs/reports/zone_maps.md`, `confusion_matrices.md`, `ship_checks_new.md`, `new_inputs.md`, `other_seas.md`,
`model_settings.md`, each written by a `picopast` command.

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-28 | First version, before any computation | pre-registered |
| 2026-12-28 | Part F, while drawing: the forecast example is taken from test periods with at least 60% of the study waters visible (the limit already used for the events); added a map of the newest period with that much view, one of the last complete year, one comparing 0.25° with 4.6 km, and one of all three groups (two exploratory). No test uses a map | clarification |
| 2026-12-28 | Part A, settled while writing the code and **before any count was put beside a satellite value**. (1) Zero counts are removed per three-minute sample, before the station-day median. (2) An 8-day period belongs to a spring cruise if its middle day lies inside the cruise's dates. (3) Twenty-one spring stations (3 of 2015, 5 of 2016, 13 of 2019) lie on the equator, the edge of our map. Three pixels of their 3 × 3 block are outside the map and count as missing; the block is used if at least 5 of its 9 pixels are valid, as the rule says. The result is repeated without these stations. (4) I09N: each station's shallowest bottle (5 to 25 m). (5) Ranks inside a cruise are centred, divided by its number of stations, and worked out again in every draw. (6) The Pacific cruises need new satellite windows: the same day is fetched first, the day before and the day after only for stations without a match | clarification |
