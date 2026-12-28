# New ship checks

Generated 2026-12-28 by `picopast ship-checks`. Rules: `docs/accuracy_preregistration.md`, Part A, committed before any of these counts was put beside a satellite value.

**In short**

- **The record in its own years (2015–2019): not consistent.** At 76 stations of 4 cruises in the east of our box, the picoeukaryote index does not rank the stations as the counts do: ρ = −0.06 [−0.28, +0.18].
- **Bay of Bengal, May–June 2025: too few matchups.** Cloud left 9 station-days on 2 dates out of 503, so the cruise cannot answer the question.
- **PACE itself, same day, 2025–2026 (five SeaFlow cruises, four of them in the Pacific; no verdict for our sea):** ρ = +0.81 [+0.00, +0.86] for picoeukaryotes over 2,609 station-days. One cruise carries most of it.
- **The colour rule in another ocean, 2016–2018 (Tara Pacific): consistent.** Learned in our two seas only, it ranks real counts along a voyage through the Pacific: ρ = +0.82 [+0.63, +0.89], 78 stations. Plain chlorophyll does as well there (+0.83 [+0.63, +0.86]).
- **What still stands:** check C, ρ = +0.51 [+0.24, +0.64] against 181 stations of 1993–2005, nearly all in the Arabian Sea. The support for the index from ship counts comes from there. In the Bay of Bengal and near the equator the index is not supported by ship counts.
- **How far the new test reaches:** all 76 stations lie in clear spring water that the index already calls not hospitable. The test asks whether the index sorts stations inside poor water, and there it does not. It does not test the line between poor and hospitable water.

![Ship checks](figures/ship_checks_new.png)

Left: every ship station used so far. Blue circles are the old counts of check C, orange squares the new ones of 2015–2019, black dots the 2025 cruise. Right: ρ is the rank agreement; 0 is none and 1 is perfect. Blue: the interval lies above 0. Orange: it ends below 0.30. Grey: undecided.

## 1. The record in its own years, 2015 to 2019

Three spring cruises of the Chinese Eastern Indian Ocean programme (2015, 2016, 2019) and I09N (2016). Stations and estimates are ranked inside each cruise, because each cruise has its own instrument. The first row decides; the others are for comparison.

| Counted on the ship | Estimate beside it | ρ inside cruises [95%] | Stations | 2015 | 2016 | 2019 | I09N 2016 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Picoeukaryotes** | record without sea temperature (the story's index) | −0.06 [−0.28, +0.18] | 76 | +0.30 (15) | −0.37 (17) | −0.09 (33) | +0.05 (11) |
| Picoeukaryotes | main record (with sea temperature) | −0.02 [−0.24, +0.21] | 76 | +0.31 (15) | −0.41 (17) | −0.02 (33) | +0.15 (11) |
| Picoeukaryotes | VIIRS chlorophyll alone | −0.07 [−0.29, +0.18] | 76 | +0.37 (15) | −0.46 (17) | +0.04 (33) | −0.40 (11) |
| *Synechococcus* (exploratory) | record learned from PACE | +0.28 [+0.02, +0.49] | 76 | +0.42 (15) | −0.07 (17) | +0.30 (33) | +0.54 (11) |
| *Synechococcus* (exploratory) | Route D | +0.03 [−0.20, +0.24] | 76 | +0.24 (15) | −0.02 (17) | +0.15 (33) | −0.55 (11) |
| *Prochlorococcus* (exploratory) | record learned from PACE | +0.31 [+0.07, +0.49] | 76 | +0.41 (15) | −0.11 (17) | +0.42 (33) | +0.49 (11) |
| *Prochlorococcus* (exploratory) | Route D | −0.00 [−0.22, +0.24] | 76 | −0.10 (15) | +0.16 (17) | −0.11 (33) | +0.20 (11) |

- **Verdict for the picoeukaryote index: not consistent** (the interval ends below 0.30).
- Without I09N, whose bottles come from about 20 m: −0.08 [−0.32, +0.17] (65 stations).
- Without the stations on the equator, the edge of our map: −0.04 [−0.29, +0.23] (55 stations).
- High or low side of the middle station: right for 47% [37–58%] of the stations; 50% is guessing.
- The two exploratory groups turn round compared with check C: here the versions learned from PACE agree weakly with the counts and Route D does not. Section 2 turns it round again for *Synechococcus*. With checks that contradict each other, neither version can be called checked.

| Cruise | Stations in the box | Offshore | 8-day periods used | Picoeukaryotes, cells/mL (10th, middle, 90th percentile) |
| --- | --- | --- | --- | --- |
| Eastern Indian Ocean 2015 | 16 | 15 | 8, from 2015-03-14 to 2015-05-09 | 62, 383, 1,764 |
| Eastern Indian Ocean 2016 | 17 | 17 | 7, from 2016-03-21 to 2016-05-08 | 28, 283, 640 |
| Eastern Indian Ocean 2019 | 33 | 33 | 10, from 2019-03-22 to 2019-06-02 | 1,150, 1,556, 2,343 |
| I09N 2016 | 11 | 11 | 3, from 2016-04-06 to 2016-04-22 | 149, 223, 336 |

### Could these stations have shown an agreement? (post hoc)

Looked at after the verdict. It does not change it.

- **Little to rank.** Satellite chlorophyll runs from 0.07 to 0.14 mg/m³ over all 76 stations. In check C the satellite estimate differs by a factor of 17 between the 10th and the 90th percentile.
- **The index calls all of them poor water:** it runs from −1.04 to −0.30; hospitable starts at 0.66 (Arabian Sea) and −0.14 (Bay of Bengal).
- **A control also fails.** Satellite chlorophyll against the chlorophyll measured in the same bottles: ρ = +0.05 [−0.20, +0.31] (60 stations). Either the stations differ too little, or a bottle and a satellite mean over weeks do not describe the same water. In both cases this test had little chance of showing an agreement.
- The ship's own chlorophyll says little about picoeukaryotes here: ρ = +0.16 [−0.16, +0.45].
- North of 5°N, where the story's study waters begin: ρ = +0.03 [−0.36, +0.44] (28 stations).
- The three spring cruises have no usable date per station, so a two-month mean stands beside a single bottle.

## 2. Three Indian cruises, 2019 to 2021

Counts of the Physical Research Laboratory, Ahmedabad: SK364 (Arabian Sea, December 2019 to January 2020, without picoeukaryotes), SK373 (Bay of Bengal and Andaman Sea, autumn 2021) and SK374 (Arabian Sea, November 2021). They were found after section 1 was computed. How to use them was written down first.

- **Picoeukaryotes: no verdict.** Cloud left a satellite value at 4 of SK374's 11 stations (ρ = −0.80 [−1.00, +1.00]), which says nothing. SK373 cannot rank its stations: 5 of its 6 counts are 0.
- **With SK374 as a fifth cruise** the result of section 1 stays the same: ρ = −0.09 [−0.30, +0.15] at 80 stations, against −0.06 [−0.28, +0.18] without it.
- ***Synechococcus* (exploratory):** Route D ranks these stations as the counts do, ρ = +0.73 [+0.34, +0.90], and so does plain satellite chlorophyll (ρ = +0.84 [+0.51, +0.97], looked at afterwards). The version learned from PACE does not: ρ = −0.22 [−0.64, +0.32].

| Counted on the ship | Estimate beside it | ρ inside cruises [95%] | Stations | SK364 2019–20 | SK373 2021 | SK374 2021 |
| --- | --- | --- | --- | --- | --- | --- |
| *Synechococcus* (exploratory) | record learned from PACE | −0.22 [−0.64, +0.32] | 23 | +0.06 (13) | −0.50 (5) | −0.70 (5) |
| *Synechococcus* (exploratory) | Route D | +0.73 [+0.34, +0.90] | 23 | +0.83 (13) | +0.60 (5) | +0.60 (5) |
| *Prochlorococcus* (exploratory) | record learned from PACE | −0.06 [−0.52, +0.54] | 23 | +0.05 (13) | −0.30 (5) | −0.10 (5) |
| *Prochlorococcus* (exploratory) | Route D | +0.34 [−0.11, +0.66] | 23 | +0.36 (13) | +0.80 (5) | −0.20 (5) |

## 3. The Bay of Bengal in 2025, under the trust gate

SeaFlow cruise TN444, 2025-05-27 to 2025-06-16: 6,887 three-minute samples, 503 station-days (one date in one 4.6 km pixel). Matched with our daily PACE maps: same day, then the day before, then the day after.

| Group | Station-days with a match | Dates | ρ | Error (log10) | Bias (log10) | Within a factor of 2 | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Picoeukaryotes | 9 of 503 | 2 | −0.71 [−0.95, −0.67] | 0.30 | −0.29 | 67% | **too few matchups** |
| *Synechococcus* (exploratory) | 9 of 497 | 2 | −0.03 [−0.67, +0.63] | 0.47 | +0.41 | 44% | **too few matchups** |
| *Prochlorococcus* (exploratory) | 9 of 503 | 2 | +0.52 [+0.52, +0.67] | 0.50 | +0.50 | 0% | **too few matchups** |

- The gate asks for 30 station-days on 5 dates. PACE had a clear view on 2 dates only.
- Counts at the matched stations (10th to 90th percentile): picoeukaryotes 1,663 to 2,284; Synechococcus 1,562 to 2,954; Prochlorococcus 103,439 to 123,593 cells/mL.
- PACE estimates there: picoeukaryotes 941 to 1,017; Synechococcus 4,623 to 6,059; Prochlorococcus 340,854 to 364,132 cells/mL. On average PACE's number is 0.5 times the count for picoeukaryotes, 2.6 times the count for Synechococcus, 3.2 times the count for Prochlorococcus. This is why we use a relative index and never cells/mL.
- Negative *Prochlorococcus* retrievals along the track: 0%.
- With the other coefficient mapping (ATBD): picoeukaryotes too few matchups; Synechococcus too few matchups; Prochlorococcus too few matchups.

Station-days with a match, by how many pixels are asked for:

| Pixels | Picoeukaryotes | *Synechococcus* (exploratory) | *Prochlorococcus* (exploratory) |
| --- | --- | --- | --- |
| 1 × 1, at least 1 valid | 14 | 14 | 14 |
| 3 × 3, at least 5 valid | 9 | 9 | 9 |
| 5 × 5, at least 13 valid | 1 | 1 | 1 |

## 4. All five SeaFlow cruises of 2025–2026

MOANA was fitted in the Atlantic. Four of these cruises sailed in the Pacific, one in the Bay of Bengal. They say something about MOANA in warm seas it was not fitted to; they give no verdict for ours.

| Group | Cruises | Station-days | ρ, whole cruises redrawn | Error (log10) | Bias (log10) | Within a factor of 2 |
| --- | --- | --- | --- | --- | --- | --- |
| Picoeukaryotes | 5 | 2,609 | +0.81 [+0.00, +0.86] | 0.41 | −0.31 | 48% |
| *Synechococcus* (exploratory) | 5 | 2,603 | +0.81 [+0.00, +0.89] | 0.48 | +0.17 | 39% |
| *Prochlorococcus* (exploratory) | 5 | 2,609 | +0.22 [−0.58, +0.37] | 0.51 | +0.44 | 23% |

- **One cruise carries it.** TARA26 holds 2,298 of the 2,609 station-days (ρ = +0.84 [+0.72, +0.90]). When whole cruises are redrawn, some draws miss it. That is why the interval is wide.
- **Not everywhere.** ρ is below 0 on TN444 (9 station-days) and TN450 (106 station-days). Picoeukaryote counts there differ by a factor of 2.0 at most between the 10th and the 90th percentile, so there was little to rank. On TARA26 the factor is 13.

Each cruise alone (ρ, dates redrawn; matched station-days in brackets):

| Cruise | Picoeukaryotes | *Synechococcus* (exploratory) | *Prochlorococcus* (exploratory) |
| --- | --- | --- | --- |
| TN440 | +0.57 [+0.23, +0.71] (163) | +0.44 [−0.08, +0.79] (157) | +0.22 [−0.12, +0.47] (163) |
| TN444 | −0.71 [−0.95, −0.67] (9) | −0.03 [−0.67, +0.63] (9) | +0.52 [+0.52, +0.67] (9) |
| TARA26 | +0.84 [+0.72, +0.90] (2298) | +0.87 [+0.80, +0.90] (2298) | +0.37 [+0.15, +0.57] (2298) |
| TN448 | +0.25 [−0.31, +0.75] (33) | +0.37 [−0.57, +0.66] (33) | +0.24 [−0.31, +0.92] (33) |
| TN450 | −0.48 [−0.57, +0.05] (106) | −0.34 [−0.48, +0.01] (106) | −0.72 [−0.91, −0.11] (106) |

The archive has no file for 10 February 2026 (TARA26, PACE); 2 January 2025 (TN440, PACE).

## 5. The colour rule in another ocean: Tara Pacific, 2016 to 2018

Our record knows place and season, so it cannot leave our box. Here a model that sees only Suomi NPP's five colours and sunlight learned from PACE in the Arabian Sea and the Bay of Bengal (1,145,000 pixels). Then it ranked the stations of a voyage in another ocean, June 2016 to September 2018. One laboratory counted the cells of all of them. 67 stations lie in the Pacific and 11 in the Atlantic, on the way out and back.

- **Verdict: consistent.** The rule learned in our two seas also ranks water in another ocean, by real counts. ρ = +0.82 [+0.63, +0.89] at 78 stations, redrawn in 8 runs of ten.
- **It says no more than chlorophyll alone.** Chlorophyll from the same pixels: ρ = +0.83 [+0.63, +0.86]. Difference: −0.01 [−0.05, +0.07].
- High or low side of the middle station: right for 85% [76–92%] of the stations; chlorophyll alone is right for 79%.

![Tara Pacific](figures/tara_pacific.png)

- At 34 of 78 stations the colours lie outside what the model saw in our seas. Without them: ρ = +0.71 [+0.67, +0.83] (44 stations).
- Without the Atlantic stations: ρ = +0.82 [+0.63, +0.91] (67 stations, looked at afterwards).
- With the samples the authors mark "OK" only: ρ = +0.80 at 17 stations, too few for an interval.
- 78 of 80 open-ocean stations have a satellite value. Their counts run from 252 to 7,916 cells/mL (10th to 90th percentile), a factor of 31. In check C it is 12. A wide range is easier to rank.
- This is a verdict on the colour rule in another ocean. It does not say that the index is right in the Bay of Bengal.

| Group | Colour rule, ρ [95%] | Chlorophyll, ρ [95%] | Difference [95%] | Stations |
| --- | --- | --- | --- | --- |
| Picoeukaryotes | +0.82 [+0.63, +0.89] | +0.83 [+0.63, +0.86] | −0.01 [−0.05, +0.07] | 78 |
| *Synechococcus* (exploratory) | +0.29 [−0.08, +0.60] | +0.83 [+0.61, +0.93] | −0.54 [−0.85, −0.23] | 78 |
| *Prochlorococcus* (exploratory) | +0.55 [+0.13, +0.75] | +0.59 [+0.17, +0.82] | −0.03 [−0.31, +0.23] | 65 |

## What the checks have in common (seen afterwards)

How different was the water that each check had to sort? The middle columns give the factor between poor and rich stations (10th to 90th percentile).

| Check | Satellite sees a factor of | Ship counts a factor of | ρ | Stations |
| --- | --- | --- | --- | --- |
| Arabian Sea and southern Bay, 1993–2005 (check C) | 17.0 | 11.8 | +0.51 | 181 |
| SeaFlow TARA26 (PACE itself) | 6.1 | 13.3 | +0.84 | 2,298 |
| Tara Pacific, 2016–2018 (colour rule) | 5.3 | 31.4 | +0.82 | 78 |
| Eastern Indian Ocean 2015 (record) | 1.6 | 28.3 | +0.30 | 15 |
| SeaFlow TN440 (PACE itself) | 1.4 | 2.2 | +0.57 | 163 |
| SeaFlow TN448 (PACE itself) | 1.4 | 1.6 | +0.25 | 33 |
| Eastern Indian Ocean 2019 (record) | 1.4 | 2.0 | −0.09 | 33 |
| SeaFlow TN450 (PACE itself) | 1.3 | 2.0 | −0.48 | 106 |
| Eastern Indian Ocean 2016 (record) | 1.2 | 22.6 | −0.37 | 17 |
| I09N 2016 (record) | 1.1 | 2.3 | +0.05 | 11 |
| SeaFlow TN444 (PACE itself) | 1.1 | 1.4 | −0.71 | 9 |

- Where the satellite sees clearly different waters (a factor of 3 or more), the ships confirm the order: ρ is +0.51 to +0.84 in 3 checks out of 3.
- Where it sees nearly the same water everywhere, the order inside that water means little: ρ runs from −0.71 to +0.57 in the other 8. All cruises of section 1 are of this kind.
- **The other possible reading:** on 2 of these cruises the ships did count very different water, a factor of 28 and 23 between poor and rich stations, where the satellite saw 1.6 and 1.2 (Eastern Indian Ocean 2015, Eastern Indian Ocean 2016). Either single bottles vary far more than the water over weeks, or the index misses real differences there. These data cannot say which.
- This fits an index that tells rich from poor water but cannot rank waters that look alike. The zones ask the first question.
- All of this was seen after the checks were done. It is a reading of them, not a test.

## What this changes

- Wherever we say the index was checked against ship counts, we also say where: in the Arabian Sea, with counts of 1993–2005. The check of 2015–2019 in the east did not support it.
- The colour rule behind the index ranks real counts in another ocean, from the satellite years. Chlorophyll does as well there, so the ship counts do not show that the index knows more than chlorophyll.
- *Synechococcus* and *Prochlorococcus* stay exploratory.
- The hospitable zones of the Bay of Bengal rest on PACE's estimate alone. New counts from hospitable water in the Bay (November to February) would test them.

## Sources

SeaFlow v2.0 (Zenodo 25534888, CC BY 4.0). I09N 2016: BCO-DMO dataset 723191, station dates from CCHDO (33RR20160321). Spring cruises 2015, 2016 and 2019: tables in the authors' public repositories (github.com/Picophytoplankton), read from there and not copied into ours because they carry no licence. The 2015 table carries one dilution factor for all samples, so ranks inside the cruise do not depend on it. SK364, SK373 and SK374: figshare 18599195, 18599192 and 28630697, read from there for the same reason. Tara Pacific: Marie and Romac (2022), PANGAEA 944490, CC BY 4.0. SeaFlow's "picoeukaryotes" are small eukaryotes up to about 5 to 10 µm, a slightly wider group than MOANA's.
