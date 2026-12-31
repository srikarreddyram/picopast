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

### A4. Three Indian cruises, 2019 to 2021

Added on 28 December 2026, when the results of A1 and A3 were known and **before any count of these cruises was put beside
a satellite value**. Found on that day in the figshare files of the Physical Research Laboratory, Ahmedabad (S. Nazirahmed,
D. Sahoo, H. Saxena, A. Singh and others).

| Cruise | Counts | Stations at 10 m or shallower | Time used |
| --- | --- | --- | --- |
| **SK374**, Arabian Sea | all three groups (figshare 28630697) | 13, 4.0–18.3°N | mean of the record from 24 October to 18 November 2021 |
| **SK373**, Bay of Bengal and Andaman Sea | all three groups (same file) | 6, 11.7–13.9°N | mean of the record from 1 September to 23 October 2021 |
| **SK364**, Arabian Sea | *Prochlorococcus* and *Synechococcus* only (figshare 18599195, dates from 18599192) | one per station | the 8-day period of the station's date, then the one before, then the one after |

- **What we looked at first:** places, depths, the ship's own temperatures and the middle value of the counts. Picoeukaryotes
  are 0 at five of the six SK373 stations.
- **Dates of SK373 and SK374.** The file has none. A conference abstract of the group (EGU23-11072) says September to November
  2021. The ship's surface temperatures confirm the year for SK374: laid along the daily OISST maps of 14 autumns
  (2012–2025), 2021 fits best (0.12 °C; the next best year 0.22 °C), with the cruise from about 1 to 10 November. The window
  above leaves a week on either side. The six SK373 stations are too alike to tell years apart. The cruise came just before
  SK374.
- Everything else as in A3: the shallowest bottle at 10 m or less, at least 25 km offshore, 3 × 3 median with at least 5 valid
  pixels, at least two valid periods for a cruise mean, ranks inside each cruise.
- A cruise whose counts are 0 at more than half of its stations cannot rank them. SK373 is therefore left out for
  picoeukaryotes.
- **Reading for picoeukaryotes:** SK374 has 13 stations, and our rule asks for 30. So it gets **no verdict**: ρ and its interval
  are shown as they are. The verdict of A3 stays; beside it stands the same statistic with SK374 as a fifth cruise.
- The other two groups are exploratory, as before.

### A5. The colour rule against real counts in another ocean: Tara Pacific, 2016 to 2018

Added on the same day under the same condition. The record needs our box; its core does not. **Can a model that sees only
Suomi NPP's colours and sunlight, and learned from PACE in our two seas, rank real cell counts in another ocean?**

- **Counts:** Marie and Romac (2022), PANGAEA 944490, CC BY 4.0. One flow cytometer for all samples. Used: samples of the open
  ocean ("O-SRF", taken at the surface, 0 to 0.3 m) between 40°S and 40°N and at least 25 km from land. Samples from reefs and
  islands are left out. So are those the authors mark "discard" (quality 1 and 2). Several samples of one event: their median.
  Repeated with the samples they mark "OK" (quality 4 and 5) only.
- **What we looked at first:** places, dates, depths, the quality marks and the spread of the counts.
- **Model:** the colour model of C2 (five bands, five ratios, sunlight; no place, no season), taught in the Arabian Sea and the
  Bay of Bengal together, up to 5,000 pixels per sea and period of the PACE years.
- **Satellite value:** the 8-day period of the sample's date, then the one before, then the one after; 3 × 3 median with at
  least 5 valid pixels.
- **Statistic:** Spearman's ρ over all stations. The voyage is cut into runs of ten consecutive stations, which are redrawn
  (2,000 draws, seed 0).
- **Reading, as in check C:** *consistent* if the lower end is above 0 with at least 30 stations; *not consistent* if the upper
  end is below 0.30; otherwise *inconclusive*. It is a verdict on the colour rule in another ocean, not on our sea.
- **The rival is chlorophyll** from the same satellite, pixels and dates. The difference of the two ρ is shown with its
  interval: does the index say more than chlorophyll alone?
- Beside it: the share of stations whose colours lie outside what the model saw in training, and the result without them.

### A6. Real counts in the South China Sea, 2006 to 2012

Added on 28 December 2026, when the results of A1 to A5 were known, **before any of these counts was put beside a satellite
value** and before the scores of Part C were read. Part C can only say whether VIIRS agrees with PACE there. These counts can
say more: **does the colour rule, learned in our two seas, rank real cells in the South China Sea?**

- **Counts:** Chen, Liu, Xiao, Wang and Huang (2020), Progress in Oceanography 189, 102456; file `NewPico.csv` of the
  repository BingzhangChen/SCSPicophytoplankton, MIT licence. Seven cruises: November–December 2006, July–August 2009, January
  2010, October–November 2010, April–May 2011, August–September 2011, July–August 2012.
- **What we looked at first:** places, dates, depths and the spread of the counts. 446 profiles have a sample at 10 m or
  shallower.
- **Used:** samples at 10 m or shallower, their median per profile; inside the South China Sea of Part C (0–23°N, 105–121°E,
  without the Sulu Sea) and at least 25 km from land. Profiles in the same 4.6 km pixel and the same 8-day period count as one
  station (their median), because the satellite gives them one value.
- **Satellite:** ESA's merged record OC-CCI v6.0, 8-day, 4 km. It is the only one we use that saw all seven cruises and also the
  PACE years, on one scale. Suomi NPP saw only the last cruise.
- **Model:** colour only, no place, no season, no sunlight (OC-CCI has none): its six bands and the five ratios of Part B,
  learned from PACE's estimate on the training pixels of the record, all of them in our two seas. Settings as in the record.
- **Satellite value:** the 8-day period of the date, then the one before, then the one after; 3 × 3 median with at least 5 valid
  pixels.
- **Statistic, as in A3:** Spearman's ρ inside cruises, because a cruise may have its own instrument. Each cruise is cut into
  runs of ten consecutive stations, and the runs are redrawn inside their cruise (2,000 draws, seed 0), because neighbours are
  alike.
- **Reading, as in check C:** *consistent* if the lower end is above 0 with at least 30 stations from at least 3 cruises; *not
  consistent* if the upper end is below 0.30; otherwise *inconclusive*. It is a verdict on the colour rule in this sea, seen by
  OC-CCI. It is not one on our maps.
- **The rival is chlorophyll:** OC-CCI's own, same pixels and dates, with the interval of the difference.
- **Beside it, without a verdict:** all stations ranked together, where the seasons count as well; deep water only (bottom
  deeper than 200 m), because PACE's algorithm was made for the open ocean; only stations whose colours lie inside what the
  model saw in training; the share above or below the middle station of the cruise; the model of A5 (Suomi NPP: five bands,
  five ratios, sunlight) for the cruise of 2012; the two exploratory groups.
- **A control:** satellite chlorophyll against the chlorophyll measured in the same bottles. If that fails too, the satellite
  does not see the water of the bottles, and a failure of the index would say little.

### A7. Real counts in the Bay of Bengal, June 2018 and August–September 2015

Added on 30 December 2026, 09:07, when the results of A1 to A6 were known and **before any of these counts was read or put beside a satellite value**. Found on 28 December; the publisher refuses
automatic downloads, so the user fetched the files by hand. **Does the index of the story rank real picoeukaryotes in the Bay itself?**

- **Counts:** Grone et al. (2024), Environmental Microbiology 26, e16605, Datasheets A and B, CC BY-NC. The tables stay out of the repository.

| Cruise | Counts | Stations at 10 m or shallower | Time used |
| --- | --- | --- | --- |
| **MISO-BOB 2018**, 6 to 22 June 2018 | all three groups | 27, 13.0–15.1°N, 84.5–89.0°E | the 8-day period of the station's date, then the one before, then the one after |
| **Bay of Bengal 2015** | *Prochlorococcus* and *Synechococcus* only | 29, 13.3–18.1°N, 84.1–90.0°E | mean of the record from 1 August to 30 September 2015: the table has no dates, the paper says August/September |

- **What we looked at first:** places, dates, depths, the ship's temperatures and salinities, and which cells hold a number. We have also read in the supplement that *Synechococcus* was more
  abundant in 2015 than in 2018. Nothing about picoeukaryotes.
- Everything else as in A3 and A4: one value per station from its shallowest bottle, at least 25 km offshore, 3 × 3 median with at least 5 valid pixels, ranks inside each cruise, stations redrawn 2,000 times, seed 0.
- **Reading for picoeukaryotes:** the 2018 cruise has 27 stations and our rule asks for 30 from 3 cruises. So alone it gets **no verdict**: ρ and its interval are shown as they are. The verdict of A3
  stays. Beside it stands the same statistic with SK374 and this cruise added.
- **Neighbours are alike,** so the interval is also given with runs of five stations in a row redrawn in place of single ones. If the two disagree about 0, the wider one is quoted.
- **Beside it:** satellite chlorophyll at the same stations; the spread of the counts and of the index; and, as a control, satellite chlorophyll against the ship's fluorescence of the same bottles (Datasheet B). If the control
  fails too, a failure of the index says little.
- The other two groups are exploratory, as before.

**Expected:** June is the monsoon and cloud will take many stations, perhaps half. With so few in one part of one sea we expect an interval that contains 0.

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

**The second record, settled on 28 December 2026.** At this point we knew that two candidates pass the accuracy test, OC-CCI
and all three together, and that OC-CCI's error is more than 1% above that of all three (1.3% on places, 1.8% on times). No map from
either of them existed for any year before 2024.

- **Steadiness needs a full record,** so one is made for each of the two: same model settings, trained on the same 1.15 million
  pixels, and valid where the present record is valid. A missing extra input is left to LightGBM. Both records keep the scale of
  the present one (mean and SD of the same training pixels).
- **Measure:** new minus present, in SD units, over the pixels where both have a value, averaged per calendar year in the
  Arabian Sea and in the Bay of Bengal. 2026 ends on 29 September; it is compared with the same months of the other years.
  A candidate is steady if no yearly mean lies more than 0.10 SD from the mean of all years, in either sea.
- **Choice:** among the candidates that pass the accuracy test **and** are steady, the simplest one within 1% of the best. If
  none is steady, the present record stays alone and the report says why.
- **The story's four tests** are Q1 to Q4 of `habitat_preregistration.md`, repeated without any other change: same waters,
  storms, discs, normal state (2012–2019) and intervals. The gated forecast (F1) is repeated as information.
- The present record stays the record of the story, its app and its forecasts. The second one is a check on it.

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

## What the search for more data added (Parts G to K)

Written on 28 December 2026, after the results of Parts A to F were known, and committed **before any value of the data sets
below was put beside our index, a heatwave or a storm**. They come from a sweep of the public archives
(`docs/reports/data_sweep.md`).

**What we looked at first:** which files exist, their dates, places, depths, quality marks and overall spread; and, without any
ocean colour, how many storms and how much heatwave water each period holds.

**What cannot change here.** The story, its app and its forecasts stay on the VIIRS record of 2012–2026. These parts test it.
A test that goes against the story is reported next to it, with the same weight as one that agrees.

---

## Part G. Do the story's four tests hold in years the index has never seen, 1997 to 2011?

**Data.** ESA's merged record OC-CCI v6.0, 8-day, 4 km, from 4 September 1997 to 31 December 2011. Six of its labels from 1997 to
1999 name the first day with data; each file is put in the 8-day period that holds its date.

**What we already know.**
- Storms: 77 in the box in these years; 72 in the cyclone seasons at 5°N or higher. Only 11 of them crossed heatwave water.
- Reach: heatwaves covered 4.8% of the sea on an average day in 1997–2011 and cyclones 2.6%, so 1.8 times as much, against 5 times
  in 2012–2026 (`docs/reports/habitat_comparison.md`).
- The check of 22 November used 50 storms of July 2002 to 2011 with MODIS-Aqua *chlorophyll*, so a rise after storms is expected.
- No picoeukaryote value of any year before 2012 has been computed, except for the weeks of the South China Sea cruises (Part A6).

**G1. The early record.** The model sees OC-CCI's six bands and the five ratios of Part B, place and season. It has no sunlight input,
because OC-CCI has none. It learns PACE's estimate on the same 1.15 million training pixels with the same settings, and is shown in
the present record's scale. A pixel counts if all six bands have a value and it is at least 25 km from land; a 0.25° cell needs 9 of
its 36 pixels, as in the record. It is made for 1997–2026 in one go.

**G2. How good is it?** The two tests of Part B (new places, new times), beside the present model. Shown; no limit.

**G3. A control first.** The story's four tests are run on the early record for 2012–2026, with the story's own waters, storms and normal
state. The early record is *fit to test the story* if Q1 is below 0 and Q2 above 0 there, both intervals clear of 0. If not, the
results for 1997–2011 are shown without a reading.

**G4. The tests.** The rules of Part A of `habitat_preregistration.md` as they are, with these years in place of 2012–2026:
- waters: at 5°N or higher, within 300 km of a primary storm point of September 1997 to December 2011;
- normal state and the "hospitable" level: all periods of 1997–2011, because the test asks about departures from what was normal then;
- intervals: whole calendar years (15, the first one incomplete), 2,000 draws, seed 0; Holm across the tests that are read.

| Test | Reading |
| --- | --- |
| Q1 (heatwaves take) and Q2 (cyclones give, normal water) | *holds*: interval on the expected side of 0 and Holm p below 0.05. *Contradicts the story*: interval on the other side of 0. Otherwise *cannot tell*, and the page says whether the story's own value lies inside the interval |
| Q3 (cyclones give, heatwave water) | *not enough data*, whatever it shows: 11 storms, and the rule asks for 15 |
| Q4 (the balance) | read only if the loss is below 0 and the gain above 0, both clear of 0 |

**A prediction that can fail.** The story says that the imbalance comes from reach, not from strength. If that is right, cyclones gave back
a larger share when heatwaves were rarer: with the story's strengths (−13 and +10 points) and the reach above, about 40% instead of 15%.
It is borne out if the balance can be read and its middle value is at least twice the story's 15%.

**G5. Beside it, without a verdict:** Q1 inside the same year only (it guards against steps when satellites join or leave); July 2002 to
2011 only, when several satellites were up at once; the story's own waters; the story's normal state (2012–2019) taken from the early
record; each sea; the index itself in place of the zone; the difference between the two eras with its interval.

---

## Part H. The older ship counts, in their own week

Check C compared the counts of 1993–2005 with an average map of their season, because our record had no satellite for those years. The
early record does. The counts of 2000, 2001, 2002 and 2005 (101 surface samples in the box, BCO-DMO 793451) are now compared with their
own week.

- **These are not new counts.** They were part of check C, whose result is known. New is the right week.
- Samples at 10 m or shallower, at least 25 km from land. Samples of one month, 8-day period and pixel count as one station (their
  median). The data set names no cruises; as in check C, a calendar month stands for one.
- Satellite value: the 8-day period of the date, then the one before, then the one after; 3 × 3 median with at least 5 valid pixels.
- Statistic, reading and rival as in Part A6: ρ inside cruises, runs of ten stations redrawn, *consistent* only with at least 30
  stations from at least 3 cruises; chlorophyll of OC-CCI as the rival, with the interval of the difference.
- Whatever it shows is told wherever check C is told.

---

## Part I. Do instruments in the water see the same two steps?

The satellites see the surface from above. **BGC-Argo floats** drift in our seas and measure chlorophyll (by its glow) and the light
scattered by particles from the surface to 1,000 m or deeper, every 1 to 10 days. 104 floats made 12,896 such profiles in the box
between 2011 and 2026. They do not count picoeukaryotes. So this checks the *direction and size of the change in phytoplankton*, not the group.

**What we looked at first:** at 5°N or higher and with no storm within 500 km in the 24 days before, 1,923 profiles (72 floats) lie in
heatwave water and 5,814 in normal water. 33 storms passed within 150 km of a float that has profiles before and after (104
storm–float pairs); 52 storms within 300 km. No measured value has been split by heatwave or storm.

**I1. The values.** From the merged files (Sprof) of the Argo data centre, adjusted values with quality mark 1, 2, 5 or 8.
- *Chlorophyll near the surface:* mean of 0–20 m (at least 2 values). Values below 0.01 mg m⁻³ are set to 0.01, the sensor's limit.
- *Chlorophyll of the upper 100 m:* mean of 0–100 m on a 5 m grid (at least 5 values, no gap above 25 m).
- *Particles near the surface:* median light scatter at 700 nm in 0–20 m.
- *Mixed layer:* first depth where the density is 0.03 kg m⁻³ above that at 10 m, from the float's own temperature and salt.
- Strong sun dims the glow of chlorophyll. In every profile taken with the sun above the horizon, values above the depth of the largest
  chlorophyll inside the mixed layer are therefore set to that largest value (Xing et al., 2012). Light scatter has no such problem.
- Everything in log10, except the mixed layer (m).

**I2. Heatwaves.** One regression per measure: value = the float's own level + sea × month + the satellite's usual chlorophyll at that
place and time of year (one slope per sea) + **heatwave effect**. So each float is compared with itself. Heatwave: at least 50% of the
150 km disc on that day; normal: below 10%; storm-free as above. Intervals: whole calendar years redrawn (2,000 draws, seed 0).

**I3. Cyclones.** For each storm and float: D0 is the time of the storm's primary point closest to the float (its position at the
nearest profile), at most 150 km away. Change = mean of days 1 to 17 after D0 minus mean of the 16 days before, each as the difference
from the satellite's usual value for the place and time of year (chlorophyll only). From it the mean change of storm-free profiles of the
same sea and season is taken away, measured the same way around every profile with no storm within 500 km from 16 days before to 17 days
after. Pairs are averaged inside each storm, then over storms. Intervals: whole storms redrawn.

**Reading.** Two tests, chlorophyll near the surface in I2 (expected below 0) and in I3 (expected above 0), Holm across the two.
*The floats agree*: interval on the expected side of 0 and Holm p below 0.05. *The floats disagree*: interval on the other side.
Otherwise *cannot tell*.

**I4. Beside it, without a verdict.**
- The upper 100 m: is the loss or gain only at the surface? If a storm only stirs up chlorophyll from below, the surface rises and the
  0–100 m mean does not. The page says which of the two the floats show.
- Light scatter, mixed layer; night profiles only; floats compared only with themselves inside one year; 300 km; each sea.
- *The satellite at the same profiles:* the same two effects from the index and from satellite chlorophyll, at the same places and
  dates.
- *Does the index rank the water as the floats do?* ρ inside floats with at least 10 matched profiles, once for the values and once for
  the departures from normal (each minus the usual value of the place and time of year). Whole floats redrawn. Satellite chlorophyll as
  the rival. A confusion matrix for both: above or below the float's own middle value.

---

## Part J. Is our index better than the plankton maps that already exist?

The Copernicus Marine Service offers daily maps of plankton groups for all seas (product `OCEANCOLOUR_GLO_BGC_L3_MY_009_103`, 4 km, from
1997), made by another team with another method. **Why not simply use them?** The ship counts can answer that.

- Their method uses sea temperature as an input (Xi et al., 2021), so the maps cannot be used to test what heatwaves do: part of any effect
  would be built in. They are compared at the ship stations only.
- **Stations:** those of Parts A3 (four cruises, 2015–2019), A4 (SK374, 2021), A5 (Tara Pacific), A6 (South China Sea) and H, wherever both
  teams' maps have a value.
- **Their value:** GREEN (chlorophyll in green algae, the closest to picoeukaryotes) and PICO (chlorophyll in all cells below 2 µm), each the
  mean of the daily maps over the same 8-day period, or cruise mean, that our value uses; 3 × 3 median with at least 5 valid pixels.
- **Our value:** the one already used in each check.
- **Statistic:** that of each check, on the shared stations, and the difference between our ρ and theirs with its interval. *Better* if the
  interval of the difference lies above 0 against **both** GREEN and PICO; *worse* if it lies below 0 against either; otherwise *no clear
  difference*. One line per check; no overall verdict.

---

## Part K. Does the heatwave side hold with NOAA's own heatwave maps?

Our heatwave flags come from our own code, NOAA's OISST temperatures and the normal of 1991–2020. NOAA's Coral Reef Watch publishes daily
heatwave maps made by another team from another temperature product (CoralTemp v3.1, 5 km) with the normal of 1985–2012, version 1.0.1.

- A 0.25° cell is in a heatwave on NOAA's map if at least half of its water pixels are in category 1 or higher. If single days show that
  the files leave out the rule of five days in a row, the same rule is applied to them as to ours.
- **K1. Confusion matrix:** every sea cell of the box at 5°N or higher and every day of 2012–2026 on which both exist. NOAA's map is the
  truth, ours the guess. Numbers as in Part D, whole years redrawn; each sea and each year beside it.
- **K2. The four tests** of the story with NOAA's flags in place of ours, nothing else changed: same record, waters, storms, normal state
  and draws. *The heatwave side holds* if Q1 is below 0 and the balance is readable and below 1, both intervals clear.
- **K3. Reach:** the share of the study waters in a heatwave on an average day, by NOAA's maps and by ours. Their older normal should give
  more heatwave days than ours; that is expected and not a failure.

---

## Part L. Would a deep network that sees the whole map forecast better?

Written on 29 December 2026, 17:28, before PyTorch was installed on the project's Mac and before any network was trained for this
forecast.

**Why.** The published forecast treats every cell on its own: boosted trees on 24 numbers per cell, two of them
averages over its neighbours. A convolutional network sees the whole map at once, so it could learn how patches of good water move and spread. Reviewers will ask for this comparison, and we do not know
the answer.

**What we already know.** The published model was scored on 2020–2026 (88.2% and 86.0% of cells right). A plain logistic regression does as
well, and so do other tree settings (Part E). No network has seen any of these years. Everything about the networks is therefore chosen
inside 2012–2019.

### L1. The task

The one of `habitat_preregistration.md`, Part B, unchanged: same cells, target, two leads, truth, climatologies (a training row's own year
left out), scores, blocks and draws.

### L2. The inputs

The numbers of the published model, from the same function, laid out as maps of 100 × 200 cells. Each input is standardised with its mean
and standard deviation in the training years. A missing value is 0, and every input that can be missing brings a second map that says where it is
there. The 3 × 3 and 7 × 7 neighbourhood means are left out, because the network sees the neighbours.

- *History inputs:* index anomaly in the last two periods, last valid anomaly and its age, the two numbers of the normal state, place, sea, season.
- *All inputs:* the same plus the ocean state and the cyclones.

### L3. The five candidates

| Name | What it is | Inputs |
| --- | --- | --- |
| small U-Net | three times down and up again, 16 filters in the first level | history |
| U-Net | the same with 32 filters | history |
| U-Net, all inputs | the same with 32 filters | all |
| ConvLSTM | 32 hidden maps, fed the last four periods one after the other | history |
| plain network | five convolution layers of 3 × 3, 32 filters | history |

The same for all: cross-entropy over the cells the satellite saw; AdamW (rate 0.001, weight decay 0.01); eight periods per step; at most 60
passes; one network per lead. In half of the training maps a random rectangle of up to half the height and width is hidden, as a cloud
would hide it. **When to stop:** each network leaves one of its training years aside and keeps the pass with the lowest cross-entropy there.
**Several networks, one forecast:** the networks of a candidate leave different years aside, and their probabilities are averaged.

### L4. The choice

Four parts of two whole years inside 2012–2019, each predicted from the other six, as in Part E, three networks per part. A candidate's score is its Brier
score divided by that of the published settings on the same cells, averaged over both leads. The lowest is *the best network*.

### L5. The final test, once

Five networks of the best kind learn from 2012–2019 and are averaged. They are scored once on 2020–2026 beside the published model, on the same cells. At each
lead the network is *better* if its Brier skill over the published model has an interval above 0, *worse* if below 0, otherwise there is *no
clear difference*.

Also reported, without a verdict: both scores against the season and persistence; heatwaves, and 32 days and 300 km around a cyclone; the average of the network and
the published model.

### L6. What follows

The published forecast, the live series (C7) and the story do not change, whatever comes out. If the network is better at both leads, the report, the
README and the papers say so, and the next version of the forecast should use it. If it is not, they say that too.

**Expected:** no gain above 3% in the Brier score at either lead, because three very different methods already get the same from these numbers. If there is
a gain, it should be larger for days 9 to 16, when patches have had time to move.

### L7. A control: the map, or the way networks learn?

Added on 29 December 2026, 20:35, when the five networks had been compared for days 1 to 8 and the two larger U-Nets partly for days 9 to 16, before the control below was trained and before the final test.

**Why.** Inside 2012–2019 the networks have a lower error than the trees so far. That alone does not show that *seeing the map* helps. Networks also differ from the trees in how they learn: several are averaged, and each stops when a year left aside
says so. In Part E smaller trees already had a Brier score up to 1.6% lower than the published settings for days 9 to 16 (0.2 to 0.4% for days 1 to 8), without seeing more.

**The control.** *Own cell only*: five layers like the plain network, 96 numbers wide, so that a layer has as many weights as one of the plain network (96 × 96 = 3 × 3 × 32 × 32). Every cell is treated on its own, also in the normalisation. It
gets what the trees with history inputs get, the two neighbourhood means included. Everything else is as in L3 and L4: loss, steps, passes, hidden rectangles, years left aside, three networks per part, the same four parts of 2012–2019.

**How it is read, for each lead.** Let the gain of the best network be its Brier score below that of the published settings, over all four parts. If the control reaches less than half of this gain and is worse than the best network in all four parts, *most of the gain comes from seeing the
map*. If it reaches half or more, *most of the gain does not need the map*. Otherwise the parts disagree, and *the control does not settle it*. If the best network has no gain at a lead, there is nothing to read there. The plain network, the control's
twin that sees five cells in every direction, stands beside it.

It is not a candidate: it changes neither the choice (L4) nor the final test (L5), and it is not scored on 2020–2026.

**Expected:** the control gains about as much as smaller trees did, so most of the gain comes from the map at both leads.

---

## Part M. What if the normal moves with the climate?

Written on 29 December 2026, 19:30, after the story was known and before any heatwave flag of this kind was put beside the project's index.

**Why.** Our heatwaves are counted against a fixed normal, 1991–2020. The sea warms, so part of the warming shows up as more heatwave days. Others count
heatwaves against a normal that moves with the climate (Amaya et al. 2023, https://doi.org/10.1038/d41586-023-00924-2; Smith et al. 2025,
https://doi.org/10.1016/j.pocean.2024.103404). The story says that little
comes back mostly because heatwaves reach about five times as much water as cyclones, and the reach is what this choice changes. The 17 other choices of the
comparison do not include it. A reviewer will ask.

**What we already know.** The paper on six oceans made a check of this kind with chlorophyll. In the North Indian Ocean the share given back rose from 28% [15–49%] to 46% [27–74%]
when each cell's own warming trend was taken out. So this part is not blind: a higher share is expected here too.

### M1. Two other normals

- *Trend removed:* the straight-line trend of each cell's daily temperatures, fitted to the departures from the normal of 1991–2020 over 1982–2025, is taken out of the
  temperatures. The 90th percentile of 1991–2020 is then worked out again from what is left. (The paper on six oceans fits the trend to 1991–2025.)
- *Moving normal:* the heatwaves of a year are counted against the normal and the 90th percentile of the 30 years before it, 2012 against 1982–2011 and 2026 against
  1996–2025. The few days before 2012 that the first storms need take the normal of 2012.

Everything else is as before: 11 days pooled, 31 days smoothed, at least five days, gaps of up to two days bridged. Neither version is the main one; both are reported side by side.

**Control:** with the fixed normal the same code must give the story's own flags and its four numbers back.

### M2. The four tests

The tests of the story with these flags in place of ours, nothing else changed: same record, waters, storms, normal state of the index and draws. For each version:

- *The claim holds* (only a part comes back) if heatwaves still take (Q1 below 0) and the balance is readable, both intervals clear, and the interval of the share ends below 100%.
- *The claim is open* if the interval of the share includes 100%, or the balance cannot be read.
- *The claim falls* if the interval lies above 100%.

### M3. Reach

The share of the sea north of 5°N in a heatwave with the trend removed, for the three blocks of 15 years of the history of reach (1982–1996, 1997–2011, 2012–2026), beside that of the
fixed normal. It says how much of the rise from 2.1% to 17.0% is the warming itself. For the moving normal only 2012–2026 exists. Nothing is tested.

### M4. What follows

The fixed normal stays the main version: it is the usual definition, the tests were planned with it, and algae live in the water as it is, warming included. But whatever comes out, the
story page and the conference paper give both shares beside the main one, and where the claim is open or falls they say so in the same place. The sentence that the answer does not hang on one choice stays
only if both shares lie inside the range of the other choices (7% to 31%) and no interval reaches 100%. Otherwise it is rewritten.

**Expected:** heatwaves reach 8 to 12% of the study waters instead of 18%, the loss inside them stays about the same, and 20 to 40% comes back.

---

## Part N. Does the size of the event matter?

Written on 29 December 2026, 23:44, after the story and Parts A to M were known, and before the index was split by the strength or length of a heatwave, or by the wind, speed or sea level of a storm.

**Why.** The story treats every heatwave alike and every cyclone alike. If the changes are really tied to these events, more of the event should go with more change.

**What we already know, so this is not blind.** In the paper on six oceans strong heatwave days go with a larger loss of chlorophyll in the North Indian Ocean. Wind was among the most
influential inputs of earlier models of the chlorophyll bloom. In 56 storms, more cooling at 100 m went with more hospitable water (rank correlation −0.32).

### N1. Heatwaves

Record, waters, normal state, storm-free rule and the 0.25° cell-periods are those of the loss (Q4). Only heatwave cell-periods (at least 50% of days) are split, into three groups with
equal numbers. The cut points come from temperature alone.

- **Strength:** the mean over the period of (temperature minus normal) ÷ (90th percentile minus normal).
- **Age:** how many days the cell's heatwave has lasted on the last heatwave day of the period, from the daily flags.

*Statistic:* mean zone anomaly in the top third minus the bottom third, within each sea × season (four seasons), averaged with weights a·b/(a + b), where a and b are the two areas. 2,000 draws of whole years.

### N2. Cyclones

One value per storm: the zone change after it minus that of storm-free water of the same class, sea and season (the value already used for the water column). Its rank correlation with, over the storm's own usable discs:

- **Wind:** the strongest wind. **Speed:** the mean speed of travel. **Sea level:** the mean sea level anomaly before the storm (a high one means warm water reaches deep).

2,000 draws of whole storms.

### N3. Reading

Holm correction over the five tests, 5%. *Clear* needs a corrected p below 0.05 and an interval without 0; otherwise "no detectable link", which is not proof of none. All five are reported.

**Expected:** stronger and older heatwaves go with more loss; stronger wind, slower travel and lower sea level go with more gain. With about 56 storms only correlations beyond about 0.35 can be seen, so we expect N2 to stay partly open.

### N4. How far from even? (arithmetic, no test)

One divided by the share given back: how many times more water-days cyclones would have to reach, at the strength they have now, to give back all that heatwaves take. Given for the
main version and for the one without the warming trend. It is a way to read the share, not a forecast: the strength need not stay the same.

No result here changes the story's four tests.

---

## Part O. Does the fresh lid of the Bay of Bengal matter?

Written on 30 December 2026, 09:09, after Parts A to N were known, and before the index was split by surface salinity.

**Why.** Rivers and rain put a layer of light, fresh water on the Bay. It shuts the nutrients below off with or without a heatwave. If so, a heatwave should have less left to take where the
surface is fresh, and a cyclone should find it harder to bring nutrients up there. The Bay is also where our answer is least sure.

**What we already know, so this is not blind.** The Bay and the Arabian Sea do not differ detectably in what heatwaves take or cyclones give, so there is no difference between the seas to explain. In 56 storms of both
seas, a rise in surface salinity after the storm went with more hospitable water (rank correlation +0.28); the salinity *before* the storm was not looked at.

- **Salinity:** Copernicus ARMOR3D surface salinity, the 8-day means already used for the water column, study cells of the Bay only.
- **O1, heatwaves.** All study cell-periods of the Bay with a salinity are split into three equal groups by salinity, separately in each of the four seasons, without a look at the index. In each group: zone anomaly of heatwave water minus normal
  water, storm-free as in the loss. *Statistic:* this step in the freshest third minus that in the saltiest third, within each season, averaged with the weights of Part N built from the smallest of the four areas. 2,000 draws of whole years.
- **O2, cyclones.** Rank correlation over the Bay's storms between the mean salinity of the storm's usable discs in the period before it and what the storm adds. 2,000 draws of whole storms.
- **Reading:** Holm over the two tests, 5%, *clear* as in Part N.
- **Beside it, without a verdict:** the three steps themselves; O1 with salinity *anomalies* (against the same cell and time of year), which takes the place out of it, since the fresh water lies in the north; O1 for the Arabian Sea;
  O1 with the index in SD units, which cannot run out of room as a yes-or-no zone can.

**Expected:** a smaller loss in the freshest third (O1 above 0) and less gain over fresh water (O2 above 0). With about 30 storms O2 will very likely stay open.

No result here changes the story's four tests.

---

## Part P. Do floats in the water see the shelter of the fresh Bay?

Written on 30 December 2026, 09:58, after Part O was known and before any measured value of a float was split by salinity.

**Why.** Part O rests on ocean colour. Rivers bring dissolved matter that a satellite can take for algae, so a loss in the fresh north could be hidden. Floats measure the glow of chlorophyll in the water itself. Dissolved
matter can add a little to that glow too, but the floats do not depend on the colour of the sea.

**What we already know, so this is not blind.** Over the whole Bay the floats lose 21% [8–34%] of their chlorophyll near the surface in heatwaves, the satellite 9% at the same profiles. Only places and dates were counted for this part: 74, 99 and 67
heatwave profiles in the freshest, middle and saltiest third, from 15, 18 and 13 floats, and 496, 567 and 349 in normal water.

- **Profiles:** those of Part I in the Bay (5°N or higher, storm-free). **Thirds:** the salinity of ARMOR3D in the profile's cell and 8 days, with the cut points of Part O. Profiles without one are left out.
- **Statistic (P1):** the regression of Part I (each float against itself, month, the satellite's usual chlorophyll), with a level and a heatwave step for each third. The step in the freshest third minus that in the saltiest, chlorophyll at 0–20 m (log10).
  2,000 draws of whole years.
- **Chance:** the same with the heatwave state of 27 other years. In Part I that spread was wider than the interval; so here too the wider of the two intervals is the one that is read.
- **P2, does the satellite hide a loss?** On profiles with both, the heatwave step of the floats minus that of the satellite, in the freshest third.
- **Reading.** *The floats see the shelter:* P1 is above 0, interval clear. *The satellite hides a loss:* the floats' own step in the freshest third is clearly below 0 and P2 is clearly below 0. If both or neither holds, the page says so: with neither, *the
  floats cannot tell*, and the finding of Part O keeps its warning about river water.
- **Beside it, without a verdict:** the three steps for floats and satellite, light scatter by particles, night profiles, and how large a difference these floats could have shown (2.8 times the spread by chance).

**Expected:** P1 above 0, but with so few heatwave profiles it will most likely stay open.

No result here changes the story's four tests.

---

## Part Q. Was the fresh Bay sheltered in 1997 to 2011 as well?

Written on 30 December 2026, 09:59, after Parts O and P were known and before the early record was split by salinity.

**Why.** Part O was found in 2012–2026 and every check of it used the same years. The early record of Part G covers 14 other years, with other satellites, heatwaves and storms. A finding that is real should be there too.

**What we already know, so this is not blind.** In 1997–2011 heatwaves took 7.5 [5.0–10.5] points over both seas and 7.1 [3.8–10.4] in the Bay, about half of the loss of 2012–2026.

- **Salinity.** There is no 8-day salinity for those years in the project. So the water is split by the *usual* salinity of each place: the mean of ARMOR3D over 2012–2026 in each of the four seasons, in thirds as in Part O.
- **A control first.** The same split on the story's record and on the early record, both in 2012–2026. If the early record does not show the shelter there (difference above 0, interval clear), the result for 1997–2011 is shown without a reading.
- **Statistic:** as O1, freshest third minus saltiest third, Bay only, with the waters, storms and normal state of 1997–2011 as in Part G. 2,000 draws of whole years; and heatwaves moved by 1 to 13 years. The wider of the two intervals is the one that is read.
- **Reading.** *Holds:* above 0, interval clear. *Contradicts:* below 0, interval clear. Otherwise *cannot tell*, and the page says whether the value of 2012–2026 lies inside the interval.
- **Beside it, without a verdict:** the three steps; the index in SD units; July 2002 to 2011 only; the Arabian Sea.

**Expected:** above 0, about half as large as in 2012–2026 because the whole loss was half as large. Heatwaves were rarer, so it may not be clear.

No result here changes the story's four tests.

---

## Part R. Why is the fresh Bay sheltered: a lid that is there anyway, or water below that stays cool?

Written on 30 December 2026, 10:22, after Parts O to Q were known and before layering or the temperature at 100 m was split by salinity in heatwaves.

**Two explanations that predict different things.**
- *The lid.* Fresh water on top already separates the surface from the water below. A heatwave adds warmth, but that changes the layering little where it is strong already, and much where it is weak.
- *The rival: warmth from below.* In the south heatwaves may come with a thicker warm layer (weak winds, El Niño, the Indian Ocean Dipole). That pushes the cold, nutrient-rich water down. Then the south loses more because of what happens at depth, and the salt is a bystander.

**What we already know, so this is not blind.** That fresh water makes strong layers is textbook knowledge and is not tested. Over both seas together heatwave water has a mixed layer 2.1 m thinner and is not warmer at 100 m (−0.04 °C [−0.29, +0.20]). Neither was
looked at by salinity.

- **R1, the lid.** Floats of the Bay as in Part P. *Layering* is the density at 60 m minus that at 10 m (at least 0.01 kg/m³), in log10, from the float's own temperature and salt. The heatwave step in the freshest third minus that in the saltiest.
  *The lid explanation predicts a value below 0.*
- **R2, warmth from below.** ARMOR3D temperature at 100 m, as anomaly from the usual state, on all cells of the Bay, thirds of usual salinity as in Part Q. The heatwave step in the freshest third minus that in the saltiest. *The rival predicts a value below 0.*
- **Intervals:** the wider of whole years redrawn and heatwaves of wrong years, as before. Holm over the two tests, 5%, on the p-values of the redrawn years; *clear* needs both.
- **Reading.** Only R1 clear and below 0: *the lid fits, the rival does not*. Only R2: *the rival fits, the lid does not*. Both: *both fit*. Neither: *no explanation is shown*.
- **R3, how much of the shelter goes with each?** Beside it, without a verdict: the difference of Part O (usual salinity) with the anomaly at 100 m held within its third, and with the anomaly of the mixed-layer depth held within its third. If the shelter shrinks by more than half, the text says that this measure
  goes with most of it. This is bookkeeping and not proof of a cause.
- **Also beside it:** the layering itself in normal water of each third, the thickness of the barrier layer (between the bottom of the mixed layer and the depth where the temperature is 0.5 °C below that at 10 m), and the three steps of each measure.

**Expected:** R1 below 0. For R2 we do not know.

No result here changes the story's four tests.

---

## Part S. Tipped over or held down?

Written on 30 December 2026, 10:31, after Parts A to R were known and before any change of state from one period to the next was split by heatwave or cyclone.

**The question.** Heatwave water is less often hospitable. That can come about in two ways: hospitable water turns poor more often (*tipped over*), or poor water recovers less often (*held down*). In the same way a cyclone can
turn poor water good (*rescue*) or keep good water from turning poor (*protection*). The story only gives the sum of the two.

**What we already know, so this is not blind.** The sums: −15 points in heatwaves, +18 and +19 after cyclones. So at least one of the two ways must show in each case. Which one, and how much, is not known.

- **State:** hospitable or not, per 0.25° study cell and 8 days, as in the story. A change needs both periods seen; nothing is filled in.
- **Heatwaves.** Two periods in a row, storm-free as in the loss. Class of the *second* period: heatwave (at least 50% of days) or normal (below 10%).
  - **S1, tipped over:** the share of hospitable cells that are poor one period later, heatwave minus normal.
  - **S2, held down:** the share of poor cells that are hospitable one period later, heatwave minus normal.
- **Cyclones.** Cells crossed by a storm: the last period before it and the first after it, 2 or 3 periods apart. Compared with cells free of storms over the same number of periods.
  - **S3, rescue:** the share of poor cells that are hospitable afterwards, crossed minus storm-free.
  - **S4, protection:** the share of hospitable cells that are poor afterwards, crossed minus storm-free.
- **Like with like.** All comparisons are made within sea × season × how often the cell is normally hospitable at that time of year (below 1/3, 1/3 to 2/3, above 2/3), for cyclones also within the same number of periods. Averaged with the weights of Part N.
- **Intervals:** 2,000 draws of whole years. For S1 and S2 also heatwaves moved by 1 to 14 years; the wider interval is read. Holm over the four tests, 5%; *clear* as before.
- **Beside it, without a verdict:** the rates themselves; how long poor water lasts at these rates (8 days divided by the chance to recover); the zone from chlorophyll-a; each sea; and how the long-run share of hospitable water would change if a heatwave changed only one of the two rates.

**Expected:** S1 above 0, S2 below 0, S3 above 0, S4 below 0. We expect the larger part of the heatwave loss to come from water held down, because a heatwave lasts longer than one period; that guess can fail.

No result here changes the story's four tests.

---

## Part T. Are there refuges?

Written on 30 December 2026, 10:36, after Parts A to S were known and before any loss in heatwaves was worked out for a single place. Only the number of observations per place was looked at.

**The question.** Heatwaves take hospitable water on average. Are there places that keep theirs, and is it the same places again years later? A map made from one set of years always has better and worse places, by chance alone.
It is worth something only if it holds in years that did not go into it.

**What we already know, so this is not blind.** In the Bay of Bengal the fresh waters lose less (Part O), in both 2012–2026 and 1997–2011 (Part Q). So some persistence in the Bay is likely. The Arabian Sea showed no such link.

- **Places:** squares of 1° by 1° with study cells. **The map** is made from 2012–2019, **the test** from 2020–2026. Nothing of the test years enters the map.
- **Loss of a place:** the hospitable-water anomaly of the story in heatwave water (at least 50% of days) minus normal water (below 10%), storm-free, within season, averaged over the seasons with the weights of Part N, in points.
- **Candidates:** places whose normal water was hospitable at least a third of the time in 2012–2019 (a place with nothing to lose is no refuge), with at least 100 cell-periods in heatwaves in each of the two sets of years.
- **Refuges:** in each sea, the third of the candidates with the smallest loss in 2012–2019.
- **Tests**, all in 2020–2026:
  - **T1:** rank correlation over all candidates between the loss in 2012–2019 and in 2020–2026. Expected above 0.
  - **T2:** the change in heatwaves in the refuges minus that in the other candidates, in points, within sea. Expected above 0 (refuges lose less).
  - **T3:** T2 again, among places that are equally often hospitable in normal water (thirds within each sea, 2012–2019). Expected above 0. This asks if the map knows more than *where the water is usually good*.
- **Intervals:** 2,000 draws of whole years (T1: in each set of years on its own; T2 and T3: the map is fixed, the test years are drawn), and the heatwaves of the test years moved by 1 to 14 years; the wider interval is read. Holm over the three tests, 5%; *clear* as before.
- **Beside it, without a verdict:** each sea; the Bay without its freshest third (Part O); the map made from the later years and tested on the earlier; the zone from chlorophyll-a; how much of the hospitable water left in heatwaves lies in the refuges, against their share of the area; the map itself.
- **Reading.** *There are refuges* if T2 is clear and above 0; *and they are more than good places* if T3 is too. If T2 is not clear: *no lasting refuges can be shown*, and no map is offered.

**Expected:** all three above 0; we are least sure of T3, and expect the Arabian Sea alone to stay open.

No result here changes the story's four tests.

---

## Part U. Are there places that cyclones bring back?

Written on 30 December 2026, 11:16, after Parts A to T were known and before what cyclones add was worked out for a single place. Only the number of storms per place was looked at: 68 storms with a look before and after,
in 104 of 190 squares of 2° by at least two of them, but in only 28 squares by two storms in each half of the record. A map from the early years tested on the later ones, as in Part T, would therefore be too weak. This part asks the question in another way.

**What we already know, so this is not blind.** Cyclones rescue poor water and protect good water on average (Part S). What a storm adds shows no link with the salinity below it (Part O) nor with its wind, speed or sea level (Part N). So a clear answer here is not to be expected.

- **What a storm adds to a cell:** the state after it (1 hospitable, 0 not), minus the share of storm-free cells that were hospitable after the same number of periods, starting from the same state, in the same sea and season and among cells
  equally often hospitable (the strata of Part S). So water that was poor before, and would have recovered anyway, does not count as a rescue.
- **Places:** squares of 2° by 2°. One value per storm and square: the area mean over its cells, at least 4 of them.
- **Tests:**
  - **U1, the same place, another storm:** the correlation between what two storms of *different years* add in the same square, over all such pairs (values centred within each sea). Expected above 0. Chance: every storm's values are pushed along its own row of squares by a random number
    of places, 2,000 times. That keeps the strength of each storm and the likeness of neighbours, and breaks only the tie to the place.
  - **U2, refuges:** what cyclones add in the other good water minus what they add in the refuges of Part T (1° map of 2012–2019), cell by cell, within sea. Expected above 0: water that suffers more from a lid should gain more when it is broken. We are not sure of the sign.
- **Intervals:** 2,000 draws of whole years; for U2 also storms laid over 14 wrong years, and the wider is read. Holm over the two tests, 5%. *Clear:* corrected p below 0.05 and the interval without 0.
- **How weak a tie could we see?** The smallest correlation U1 could tell from chance is given beside the result, so that "not clear" cannot be read as "none".
- **Beside it, without a verdict:** each sea; squares of 3°; the zone from chlorophyll-a.
- **The three kinds of water** (a description, no test): on the 1° map, *refuges*; other good water *often reached* by cyclones (within 150 km of a storm in at least a third of the years 2012–2026); and other good water *seldom reached*. For each: its share of the area, its time in heatwaves, its loss.
- **Reading.** If U1 is clear and above 0: *cyclones help more in some places than in others*. If not: *it cannot be shown that the place matters*; then the map shows only how often cyclones come, and says so.

No result here changes the story's four tests.

---

## Part V. Do the refuges help the forecast?

Written on 30 December 2026, 11:46, after Parts A to U were known and before any forecast was scored by refuge or given the map.

**What we already know, so this is not blind.** The published forecast (trees, `habitat_forecast.md`) has been scored on 2020–2026: 88% and 86% of cells right. Telling it about heatwaves did not help. It knows latitude and longitude, so it can already
have learned much of what the map says. The refuges themselves were tested on 2020–2026 (Part T). The deep network is not touched: its final test was run once.

- **V1, does the map help the model?** The published model with its own settings, against the same model with two more inputs: the loss of the place in heatwaves (Part T, 1°), and that loss times the share of heatwave days now. Places without a value get the mean of their sea.
  Compared **inside 2012–2019 only**, one year held out at a time (Part E's rule: test years that have been seen are not used to choose a model). The map given to a year is always made without that year and without the held-out year. Both models learn from the same 600,000 rows per fold, drawn at random.
  Score: Brier skill of the model with the map over the one without, days 1–8 and days 9–16.
- **V2, is the forecast better in refuges?** The published forecasts of 2020–2026 as they were saved, in water that is in a heatwave in the target period (at least 50% of days): share of cells called right in refuges minus that in other good water, within sea, days 1–8 and days 9–16.
- **V3, a rule of thumb without a satellite view.** The chance of good water is the normal share for the season, plus the mean loss of the place's class (refuge or other good water, per sea, 2012–2019) when the place is in a heatwave. Against the same rule with one loss for the whole sea.
  Scored on the heatwave cells of 2020–2026 among the candidates of Part T. Score: Brier skill. This is the use a map has for someone who only knows the temperature.
- **Intervals:** 2,000 draws of blocks of 64 days, as for the published forecast; two-sided p from the draws; Holm over the five tests (V1 and V2 at two leads, V3), 5%. For V1 also the number of the 8 years in which the map helps.
- **Beside it, without a verdict:** V2 as Brier skill over the season, because a place that is nearly always good is easy to call; V1 in heatwave water only.
- **Reading.** *The map improves the forecast* only if V1 is clear and above 0. If V1 is not clear, the published and live forecasts stay as they are and we say that the map adds nothing we can detect. V3 clear: *the map is useful on its own*.

**Expected:** V1 not clear at either lead, or a gain below 1%, because the model already knows the place; V2 above 0 at both leads; V3 above 0 and small.

The published forecast, the live series and the story do not change, whatever comes out.

---

## Part W. Were the refuges there in 1997 to 2011, and do they give less shelter now?

Written on 31 December 2026, 08:43, after Parts A to V were known and before any loss in 1997–2011 was worked out for a single place. Only the number of observations per place and era was looked at.

**The question.** The refuge map of Part T comes from 2012–2019 and held in 2020–2026. If it shows something lasting, the same squares should have lost less in 1997–2011 too, with other satellites and other heatwaves. And if refuges exist, are they wearing out?

**What we already know, so this is not blind.** In 1997–2011 heatwaves took about half of what they take now (Part G: −7.5 against −13.2 points in the same record). The fresh Bay lost less then as well, but only just clearly (Part Q: +5.0 [+0.6, +12.4]), and much of the Bay's map is that fresh water. So some agreement in the Bay is likely.
All 477 candidate squares have at least 100 cell-periods in heatwaves in 1997–2011. Two years, 1998 and 2010, hold 37% of that heatwave water.

- **The map is not made again.** Refuges, other good water and the thirds of usual share are those saved by Part T. **The record** is the early record of Part G (OC-CCI), in the story's own waters, so that the squares are the same ones. Candidates need 100 cell-periods in heatwaves in 1997–2011.
- **A control first.** The difference of T2 in 2020–2026, worked out with the early record. If it is not above 0 with a clear interval, this record cannot see refuges and the results are shown without a reading.
- **Tests in 1997–2011**, normal state from 1997–2011 as in Part G, loss of a place as in Part T:
  - **W1:** rank correlation over the candidates between the loss in 2012–2019 (the map) and in 1997–2011. Expected above 0.
  - **W2:** the change in heatwaves in the refuges minus that in the other candidates, in points, within sea. Expected above 0.
  - **W3:** W2 among places that are equally often hospitable (thirds of Part T). Expected above 0.
- **W4, less shelter now?** The change in heatwaves in the refuges in 2020–2026 minus the same in 1997–2011, in points. Both from the early record, both against one normal state, 2012–2019, which belongs to neither era. Below 0: refuges lose more now. Expected below 0, because losses grew everywhere.
- **Intervals:** 2,000 draws of whole years (W4: each era on its own; W1: the map is fixed), and the heatwaves moved to wrong years inside their own era (1997–2011: 1 to 13 years; 2020–2026 as in Part T); the wider interval is read. Holm over the four tests, 5%; *clear* as before.
- **Reading.** *The refuges are older than the map* if W2 is clear and above 0; *and were more than good places* if W3 is too. If W2 is clear and below 0: *the map does not hold in the past*. Otherwise: *it cannot be shown that the refuges were there*. The number compared only within the same year is given in the same sentence as W2, as Part T taught us, and if it is not clear the page says that the result is not secure.
  W4 clear and below 0: *refuges lose more than they did*. Otherwise: *no wearing out can be shown*, which is not the same as *none*.
- **Beside it, without a verdict:** each sea; the Bay without its freshest third; July 2002 to 2011 only; without 1998 and 2010; W2 within the same year; the same loss growth in the other good water and in the difference between the two; W4 with heatwaves of equal strength (thirds of the mean temperature anomaly of the early years);
  a map made from 1997–2011 alone and tested on 2012–2026, with how many of its refuges are those of Part T; the share of refuge water still good in a heatwave in each era.

**Expected:** W1 to W3 above 0 but smaller than in 2020–2026, W3 least sure, the Arabian Sea alone not clear; W4 below 0.

No result here changes the story's four tests or the reading of Part T. If the map does not hold in the past, the page of Part T says so.

---

## Outputs

`docs/reports/zone_maps.md`, `confusion_matrices.md`, `ship_checks_new.md`, `new_inputs.md`, `other_seas.md`,
`model_settings.md`; for Parts G to K `early_years.md`, `floats.md` and `other_products.md`; for Part L `forecast_deep.md`; for Part M `moving_normal.md`; for Part N `event_size.md`; for Part A7 `bay_counts.md`; for Parts O to R `fresh_lid.md`; for Part S `tipping.md`; for Part T `refuges.md`; for Part U `rescued.md`; for Part V `refuge_forecast.md`; for Part W `old_refuges.md`; each written by a `picopast` command.

## Change log

| Date | Change | Label |
| --- | --- | --- |
| 2026-12-28 | First version, before any computation | pre-registered |
| 2026-12-28 | Part F, while drawing: the forecast example is taken from test periods with at least 60% of the study waters visible (the limit already used for the events); added a map of the newest period with that much view, one of the last complete year, one comparing 0.25° with 4.6 km, and one of all three groups (two exploratory). No test uses a map | clarification |
| 2026-12-28 | Part A, settled while writing the code and **before any count was put beside a satellite value**. (1) Zero counts are removed per three-minute sample, before the station-day median. (2) An 8-day period belongs to a spring cruise if its middle day lies inside the cruise's dates. (3) Twenty-one spring stations (3 of 2015, 5 of 2016, 13 of 2019) lie on the equator, the edge of our map. Three pixels of their 3 × 3 block are outside the map and count as missing; the block is used if at least 5 of its 9 pixels are valid, as the rule says. The result is repeated without these stations. (4) I09N: each station's shallowest bottle (5 to 25 m). (5) Ranks inside a cruise are centred, divided by its number of stations, and worked out again in every draw. (6) The Pacific cruises need new satellite windows: the same day is fetched first, the day before and the day after only for stations without a match | clarification |
| 2026-12-28 | Part B, settled while writing the code and **before any candidate was compared**. (1) "The present model" is the one behind the story: picoeukaryotes, without sea temperature, on the 1.15 million pixels it was trained on (10,000 in each of 115 periods). The other two groups are run as well, as information. (2) An added satellite brings its bands at the same pixel and period, and the five ratios that the present model takes from VIIRS, made from that satellite's nearest bands. (3) Neighbour means are taken per band over the valid pixels of the window, the pixel itself included. (4) OC-CCI alone: its six bands and five ratios, sunlight, place and season. (5) The five time parts hold 23 periods each. (6) "Within 1% of the best" means an error at most 1% above that of the best passing candidate, in both tests. (7) Each draw takes the squared errors of both models from the same blocks, so the difference is paired. The share of pixels on the right side of the median is shown beside the error, without a limit | clarification |
| 2026-12-28 | Part C, settled **before any score**. (1) MOANA needs a sea temperature only for *Prochlorococcus*. In the South China Sea it is the 8-day mean of OISST, because the CMC files are global and large; how much this changes the choice of pixels is measured on our own box. The pixel rule is the same in every sea: no flag, all three groups inside NASA's valid range, five VIIRS bands and sunlight present. (2) Distance from land comes from the CMC land mask, as in our box, cut wider than the box so that land just outside it counts. (3) The Sulu and Celebes Seas are left out: everything east of a line along Palawan (7.0°N 116.75°E, 8.0°N 117.05°E, 8.4°N 117.2°E, 9.8°N 118.6°E, 11.2°N 119.4°E, 12.2°N 120.0°E, 13.5°N 120.4°E, 13.8°N 120.6°E), and east of 116.75°E south of it. (4) C1's model has the present model's inputs and settings and learns from the same up to 5,000 pixels per sea and period. (5) Middle values come from the sampled pixels of the training periods. (6) ρ is taken over all held-back pixels; its interval redraws the runs with the ranks kept fixed. (7) The example map shows the period with the most South China Sea pixels seen by both satellites | clarification |
| 2026-12-28 | Part E, settled **before any comparison**. *The record's model* (400 trees, rate 0.05, 63 leaves, at least 200 pixels per leaf). Alternatives that change one thing: 15, 31, 127 or 255 leaves; 200, 800 or 1,600 trees; 1,600 trees at rate 0.0125; 20, 50 or 1,000 pixels per leaf. Two that change several: *large* (255 leaves, 800 trees at rate 0.03, 50 pixels) and *small* (31 leaves, 200 trees, 1,000 pixels). Random forest: 200 trees, a third of the inputs at each split, at least 20 pixels per leaf, 30% of the rows per tree. Neural network: two layers of 64, standardised inputs, stopped when 10% of the training pixels no longer improve. Ridge regression with penalty 1. They are compared on 5 March 2024 to 4 September 2025, on three consecutive time parts (one period dropped on each side) and three folds of 2° blocks; the lower average of the two errors, each divided by the present settings' error, is the better one. *The forecast:* 15, 31, 127 leaves; 200, 800 trees; 50, 1,000 cells per leaf; *small* as above; four parts of two whole years each inside 2012–2019, at most one million rows, compared by Brier score at both leads | clarification |
| 2026-12-28 | Part B, noted **before MODIS-Aqua was compared**. NASA lists no 8-day MODIS-Aqua reflectances after the period that starts on 17 May 2026 (its daily files stop on 30 May 2026), while both VIIRS go on. So 13 of the 115 periods have no Aqua input. As the rule says, they stay in the test and the missing bands are left to LightGBM. A record that leans on Aqua would lose it from June 2026 on; the report says so | clarification |
| 2026-12-28 | Part E, settled **before the neural network and the ridge regression gave a result** (the tree models were already compared). These two do not accept missing inputs. In 0.7% of the pixels a band ratio cannot be formed because a band is at or below zero; there the ratio is set to the median of the training pixels, for these two models only | clarification |
| 2026-12-28 | Parts A4 and A5 added: three Indian cruises of 2019 to 2021 and the Tara Pacific voyage, found after A1 and A3 were computed. Written before any of these counts was put beside a satellite value | added later, before its results |
| 2026-12-28 | Part B: how steadiness is measured, how the second record is chosen and which tests are repeated. Written after the accuracy test (OC-CCI and all three pass) and before any full record with an added input existed | clarification |
| 2026-12-28 | Parts A4 and A5, settled in code **before the counts were put beside a satellite value**: A5's runs of ten are formed from the matched stations in order of time; a station counts as outside the training range if fewer than 5 of its block's pixels have all 11 inputs inside the 0.5–99.5% range of the training pixels; "the period before and after" of a station follows the calendar, which restarts on 1 January. Found while reading the tables: SK374 has 12 stations with counts, not 13 (one row is empty), and 11 of the matched Tara stations lie in the Atlantic | clarification |
| 2026-12-28 | Looked at **after** the results of A2 to A5, and labelled so on the page: chlorophyll beside the two exploratory groups on the Indian cruises; Tara Pacific without its Atlantic stations; and all checks sorted by how much the water differs. None of them changes a verdict | post hoc |
| 2026-12-28 | Part A6 added: ship counts of the South China Sea, 2006 to 2012, found after A1 to A5 were computed. Written before any of these counts was put beside a satellite value and before the scores of Part C were read. Part C had said that no open counts from the *satellite years* were found there; these are older than PACE and, but for the last cruise, older than Suomi NPP | added later, before its results |
| 2026-12-28 | Part A6, settled while writing the code and **before any count was put beside a satellite value**. (1) A pixel is used if all six OC-CCI bands have a value; the model learns from the training pixels where that is so (98%). (2) Runs of ten are formed from the matched stations of a cruise in order of time; the last run of a cruise may be shorter. (3) A station counts as outside the training range as in A5. (4) **A prediction, so that a reading made after A1 to A5 can fail:** where the satellite estimate differs by a factor of 3 or more within a cruise (10th to 90th percentile), the ships confirm the order. It is borne out if the middle ρ of those cruises is at least 0.50 and higher than that of the other cruises; cruises with fewer than 10 stations are left out | clarification |
| 2026-12-28 | Parts G to K added after a sweep of the public archives: the years 1997 to 2011, the older ship counts in their own week, the BGC-Argo floats, the Copernicus plankton groups and NOAA's heatwave maps. Written after the results of Parts A to F were known and before any value of these data was put beside the index, a heatwave or a storm | added later, before its results |
| 2026-12-28 | Part I, settled while writing the code and **before any measured value was split by heatwave or storm** (only the overall spread was looked at). (1) A daytime profile without a mixed-layer depth gets no chlorophyll value, because the dimming by the sun cannot be undone there. (2) "The satellite's usual chlorophyll" is the story's normal state (2012–2019, the same 8-day slot and its two neighbours) in the profile's 0.25° cell. (3) A float's place when a storm passes is that of its profile nearest in time, at most 10 days away. (4) Storm-free profiles are compared by sea and the story's four seasons. (5) The satellite "at the same profiles" is the value of the profile's cell and 8-day period. (6) Departures from normal: the float's chlorophyll minus the satellite's usual chlorophyll, the index minus its own usual value. (7) Temperature and salt that the data centre never adjusted are taken as measured, with a good mark | clarification |
| 2026-12-28 | Parts G and H, settled in code **before any early year was predicted**: "several satellites" starts on 4 July 2002; the expected share given back is the story's two strengths times the reach of 1997–2011 in the whole sea; Part H's rival and matching follow Part A6 | clarification |
| 2026-12-28 | Parts J and K, settled while writing the code and **before either was put beside our index or a storm**. J: (1) one line per check, so Part A3 (single stations redrawn) and SK374 stand apart; of SK374's stations only four have both a picoeukaryote count and our value, and a line with fewer than ten stations shows its number and no ρ. (2) The daily values are averaged in mg m⁻³ and then put in log10; a cruise mean is the mean of the 8-day periods with a value, at least two, as for our value. (3) The 8-day period is the one our own value came from (the station's own, the one before or the one after). K: (1) the files leave out the rule of five days in a row if more than 5% of their hot runs are shorter than five days. (2) NOAA's days are read from 1 November 2011, like ours, so that the state before the first storms exists; the matrix counts 1 January 2012 to 14 November 2026, the last day of our flags. (3) A cell needs at least one water pixel on NOAA's map; all study waters have one | clarification |
| 2026-12-28 | The story's heatwave step against chance, written down **before it was run**. In Part I the interval from redrawing whole years was about half as wide as the spread of the same effect with heatwave dates from wrong years. So the story's tests are worked out again with the heatwave flags of 2012–2026 moved by 1 to 14 years, in a circle: their number and shape stay, only their timing is wrong (days after 14 November 2026 take the flags of 2011). The heatwave step (Q1) should then be 0. *It stands* if the real one is lower than all 14. If the spread (1.96 standard deviations) is wider than the story's own interval, the wider one is given beside it in the story | post hoc check, its reading fixed before the run |
| 2026-12-28 | Looked at **after** the results, and labelled so on the pages. Part I: the floats' two steps with heatwave dates of 27 wrong years and with 2,000 sets of storm-free moments in place of the storms; the wider intervals that this gives are the ones the story quotes. Part J: why the Copernicus maps rank the stations in the east of our box and our index does not (sea temperature alone; an index learned from more satellites): no answer found. None of them changes a verdict | post hoc |
| 2026-12-28 | Results of Parts G and H are in (`docs/reports/early_years.md`): the control sees both steps, both steps hold in 1997–2011, and the prediction on the share given back is borne out (49% [14–101%] against about 42% expected). Q3 stays "not enough data" as the rule says | result |
| 2026-12-29, 17:28 | Part L added: deep networks that see the whole map, against the published forecast. Written before PyTorch was installed and before any network was trained for this forecast. The years 2020–2026 have been scored before, with the published model and its rivals, never with a network | added later, before its results |
| 2026-12-29, 19:30 | Part M added: heatwaves against a normal that moves with the climate, and with the warming trend taken out. Written after the story and the paper on six oceans were known, before any such flag was put beside the project's index | added later, before its results |
| 2026-12-29, 19:32 | Part M, corrected on a made-up warming sea, **before any flag was made from real temperatures**. The expectation written for both versions can only be right for one. The 30 years before a year of 2012 to 2020 are older than 1991–2020 (over 2012–2026 the middle of the moving normal is the year 2003, that of the fixed one 2005), so in a warming sea the moving normal gives about as many heatwave days as the fixed one or somewhat more, not fewer. Only the version with the trend removed leaves the warming out, so that version answers the question; the moving normal shows what the normal used in practice, always the last 30 years, would give. Both are still reported, the readings of M2 and M4 stay as written | correction, before its results |
| 2026-12-29 | Results of Part M are in (`docs/reports/moving_normal.md`): the control gives every flag and all four numbers of the story back; the claim holds in both versions. With the warming trend removed heatwaves reach 8% of the study waters instead of 18%, and 32% [11–69%] comes back instead of 15% [5–32%]; against the 30 years before each year it is 14% [5–28%]. All of the growth in reach since 1982 goes away with the trend (7.8% in 1982–1996 and in 2012–2026). 32% lies just outside the range of the other choices, so, as M4 says, the sentence that the answer does not hang on one choice is rewritten, and "part of the rise is the warming" becomes "the rise is the warming". The expected numbers were met: 8 to 12% reach, a similar loss, 20 to 40% given back | result |
| 2026-12-29, 20:35 | Part L: a control added (L7), a network that sees only its own cell, to tell whether the networks gain by seeing the map or by the way they learn. Written before it was trained and before the final test; it changes neither the choice nor the test | added later, before its results |
| 2026-12-29, 21:28 | Result of L4, noted before the final test gave a number: the best network is the U-Net with history inputs. Inside 2012–2019 its Brier score is 1.9% (days 1 to 8) and 4.6% (days 9 to 16) lower than that of the published settings. All five networks are better than the trees in all four parts at both leads, which is more than we had expected (L6) | result |
| 2026-12-29, 22:43 | Results of L5 and L7 are in (`docs/reports/forecast_deep.md`). The final test was run once: the U-Net is *better* than the published model at both leads, with a Brier skill over it of +0.036 [+0.023, +0.051] for days 1 to 8 and +0.052 [+0.034, +0.070] for days 9 to 16. We had expected no gain above 3% (L6), and that was wrong. The control that sees only its own cell reaches nothing of the gain for days 1 to 8 and 48% of it for days 9 to 16, and is behind the U-Net in all four parts at both leads, so the reading fixed in L7 is *most of the gain comes from seeing the map* at both. For days 9 to 16 that is close to the line of one half; the page and the papers therefore say that about half of that gain comes from the way networks learn. As L6 says, the published forecast, the live series and the story stay as they are, and the next version of the forecast should use the network | result |
| 2026-12-29, 23:16 | Looked at **after** the results, and labelled so on the pages. Part I: chlorophyll and light scatter by particles on the same profiles, because fewer floats measure light scatter. Chlorophyll changes by −39% [−44, −26] in heatwaves and light scatter by −8% [−11, −2]. So part of the chlorophyll loss can be less pigment in each cell. The article, the papers and the panel answers now say this. Part L: the network's gain year by year | post hoc; no verdict changes |
| 2026-12-29, 23:44 | Part N added: does the size of the event matter? Strength and age of heatwaves; wind, speed and sea level of cyclones. Written before the index was split by any of them | added later, before its results |
| 2026-12-30, 08:53 | Results of Part N are in (`docs/reports/event_size.md`). Stronger and longer heatwaves go with more loss, both clear: highest minus lowest third −7.8 [−9.4, −5.0] and −5.5 [−7.0, −2.9] points. No detectable link of what a cyclone adds with wind, speed or sea level over 56 storms; the sign for speed was opposite to what we expected. Our expectation that N2 stays open was right | result |
| 2026-12-30, 08:53 | Looked at **after** the results of Part N, and labelled so on the page: the same year only, each sea, the other measure held, chlorophyll-a, and heatwaves moved to wrong years. The link with strength stands in all of them; that with length is mostly strength and is not clear in the Bay of Bengal alone. No verdict changes | post hoc |
| 2026-12-30, 09:07 | Part A7 added: ship counts of the Bay of Bengal, June 2018 and August–September 2015 (Grone et al. 2024). Written before any count was read | added later, before its results |
| 2026-12-30, 09:08 | Results of Part A7 are in (`docs/reports/bay_counts.md`). Cloud left 13 of 27 stations of 2018: ρ = +0.26 [−0.35, +0.78] for the index, no verdict. With SK374 and this cruise added to A3 it is −0.04 [−0.25, +0.17] at 93 stations. The control fails as well. The index stays without support from ship counts in the Bay | result |
| 2026-12-30, 09:09 | Part O added: does the fresh surface layer of the Bay of Bengal change what heatwaves take and cyclones give? Written before the index was split by salinity | added later, before its results |
| 2026-12-30, 09:10 | Results of Part O are in (`docs/reports/fresh_lid.md`). O1 is clear and as expected: heatwaves take 2.0 points in the freshest third of the Bay and 19.6 in the saltiest, a difference of 17.5 [12.4, 21.2]. Against each place's own usual salinity it is +2.4 [−1.2, +4.8], not clear, so it goes with the region. O2 stays open (39 storms) | result |
| 2026-12-30, 09:10 | Looked at **after** the results of Part O, and labelled so on the page: chlorophyll-a; the normal share of hospitable water, latitude, distance from land and heatwave strength held; the same year only; heatwaves moved to wrong years. The difference stands in all of them (11 to 20 points). What they cannot rule out is river-borne dissolved matter that a satellite takes for algae | post hoc |
| 2026-12-30, 09:58 | Part P added: do floats in the water see the shelter of the fresh Bay? Written before any measured value was split by salinity | added later, before its results |
| 2026-12-30, 09:58 | Results of Part P are in (`docs/reports/fresh_lid.md`): *the floats cannot tell*. Their steps are −3%, −22% and −33% from the freshest to the saltiest third, the same order as the satellite's, but the difference (+45% [−7, +125]) is not clear. In the freshest third floats and satellite agree (−3% and −4%), so no sign that river water hides a loss there; one of moderate size could be missed | result |
| 2026-12-30, 09:59 | Part Q added: was the fresh Bay sheltered from heatwaves in 1997 to 2011 as well? Written before the early record was split by salinity | added later, before its results |
| 2026-12-30, 10:00 | Results of Part Q are in (`docs/reports/fresh_lid.md`): it *holds* in 1997–2011, freshest minus saltiest +5.0 [+0.6, +12.4] points, only just clear and smaller than in 2012–2026 (+14.1 [+9.5, +18.7] for the same record). The control shows the shelter. The fresh part is not untouched: it lost 4.7 [3.3, 6.0] points in the early years | result |
| 2026-12-30, 10:22 | Part R added: why the fresh Bay is sheltered, a lid that is there anyway or water below that stays cool. Written before layering or the temperature at 100 m was split by salinity in heatwaves | added later, before its results |
| 2026-12-30, 10:23 | Results of Part R are in (`docs/reports/fresh_lid.md`): *no explanation is shown*. R1 +0.09 [−0.23, +0.41] in log10, R2 +0.08 °C [−0.17, +0.32]; we had expected R1 below 0, and that did not come out. With the temperature at 100 m held 98% of the shelter stays, with the mixed-layer depth held 87% | result |
| 2026-12-30, 10:31 | Part S added: do heatwaves tip hospitable water over or hold poor water down, and do cyclones rescue or protect? Written before any change of state was split by either | added later, before its results |
| 2026-12-30, 10:35 | Results of Part S are in (`docs/reports/tipping.md`): all four clear, as expected. In a heatwave good water turns poor more often (22.5% against 13.8% in 8 days, +8.7 [+7.1, +10.6]) and poor water recovers less often (7.1% against 13.9%, −6.8 [−8.2, −5.5]); after a cyclone poor water recovers more often (+23.4 [+16.5, +30.4]) and good water turns poor less often (−8.9 [−13.0, −3.8], not clear in the Arabian Sea alone). Holding down counts more than tipping over, as guessed. Post hoc checks (same year, no warming trend, wrong years, begun or going on) change no verdict | result |
| 2026-12-30, 10:36 | Part T added: are there places that keep their hospitable water in heatwaves, and does a map of 2012–2019 hold in 2020–2026? Written before any loss was worked out for a single place | added later, before its results |
| 2026-12-30, 10:39 | Results of Part T are in (`docs/reports/refuges.md`): *there are refuges, and they are more than good places*. A map of 2012–2019 holds in 2020–2026: T1 ρ = +0.33 [+0.02, +0.64], T2 +9.7 [+5.0, +14.5] points, T3 +6.7 [+3.2, +10.2], all clear. Post hoc, compared within the same year only, T2 is +4.5 [+1.9, +7.0], about half; both numbers are to be given together. Alone, the Bay without its freshest third cannot show refuges, and the Arabian Sea cannot show that they are more than good places (as we expected for T3) | result |
| 2026-12-30, 11:16 | Part U added: do different cyclones do the same at the same place, and do refuges gain less? Written before what cyclones add was worked out for a single place; the numbers of storms per place were known | added later, before its results |
| 2026-12-30, 11:18 | Results of Part U are in (`docs/reports/rescued.md`): *it cannot be shown that the place matters* (U1 +0.03 [−0.08, +0.14], 64 storms). U2 is clear by the rule, but only just: cyclones add +11.7 [+1.1, +22.4] points more in other good water than in refuges. Post hoc, with season, state before and usual share held, it is +7.6 [−1.9, +17.8], not clear; the difference lies in water that was poor before (+21.2 [+5.2, +37.2]). To be told as a lead, not as a finding | result |
| 2026-12-30, 11:46 | Part V added: does the refuge map help the forecast, is the forecast better in refuges, and is the map useful without a satellite view? Written before any forecast was scored by refuge or given the map | added later, before its results |
| 2026-12-30, 11:50 | Results of Part V are in (`docs/reports/refuge_forecast.md`): *the map adds nothing to the forecast that we can detect*. None of the five tests is clear: V1 +0.02% [−0.11, +0.15] and −0.08% [−0.24, +0.09], V2 +2.8 [−0.5, +6.5] and +3.1 [−1.6, +7.8] points, V3 +0.7% [−1.4, +2.2]. We had expected V2 and V3 above 0; that cannot be shown. Nothing published changes | result |
| 2026-12-30, 12:55 | **Correction to Parts S and U**, found when a second program computed Parts N, O, S and T again (`docs/reports/second_program.md`). Cell-periods whose usual share of good water is not known (4% of the record) had been counted as *seldom good*; they belong to no class and are now left out. S1 +8.7 → +9.4 [+7.7, +11.3], S2 −6.8 → −7.0 [−8.4, −5.6], S3 +23.4 → +22.9 [+16.2, +30.0], S4 −8.9 → −8.7 [−13.0, −3.2]; U1 +0.03 [−0.10, +0.16]; U2 +11.7 → +12.7 [+2.0, +23.3], like with like +8.3 [−1.3, +19.1]. No reading changes. The refuges of Part T are found again square by square (159 of 159) | correction |
| 2026-12-31, 08:43 | Part W added: were the refuges there in 1997–2011, and do they give less shelter now? Written before any loss of those years was worked out for a single place; the numbers of observations were known | added later, before its results |
| 2026-12-31, 08:50 | Results of Part W are in (`docs/reports/old_refuges.md`): *the refuges are older than the map, and were more than good places*. The saved map of 2012–2019 held against 1997–2011: W1 ρ = +0.37 [+0.07, +0.67], W2 +6.9 [+3.6, +10.1] points (within the same year +4.7 [+2.6, +7.3]), W3 +5.3 [+2.9, +7.7], all clear. W4 −2.8 [−6.1, 0.0], corrected p 0.06: *no wearing out can be shown*, open. The control passed (+9.0 [+5.1, +13.0] in 2020–2026). Unlike expected, the Arabian Sea alone is clear. Post hoc: the plain blue-green colour, which knows no place, shows it too (+7.2 [+2.7, +11.7]), and none of 2,000 equally clumpy made-up maps does as well on W2. A second program agrees | result |
