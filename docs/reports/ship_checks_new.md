# New ship checks

Generated 2026-12-28 by `picopast ship-checks`. Rules: `docs/accuracy_preregistration.md`, Part A, committed before any of these counts was put beside a satellite value.

**In short**

- **The record in its own years (2015–2019): not consistent.** At 76 stations of 4 cruises in the east of our box, the picoeukaryote index does not rank the stations as the counts do: ρ = −0.06 [−0.28, +0.18].
- **Bay of Bengal, May–June 2025: too few matchups.** Cloud left 9 station-days on 2 dates out of 503, so the cruise cannot answer the question.
- **What still stands:** check C, ρ = +0.51 [+0.24, +0.64] against 181 stations of 1993–2005, nearly all in the Arabian Sea. The support for the index from ship counts comes from there. In the Bay of Bengal and near the equator the index is not supported by ship counts.
- **How far the new test reaches:** all 76 stations lie in clear spring water that the index already calls not hospitable. The test asks whether the index sorts stations inside poor water, and there it does not. It does not test the line between poor and hospitable water.

![Ship checks](figures/ship_checks_new.png)

Left: every ship station used so far. Blue circles are the old counts of check C, orange squares the new ones of 2015–2019, black triangles the 2025 cruise. Right: ρ is the rank agreement; 0 is none and 1 is perfect. Blue: the interval lies above 0. Orange: it ends below 0.30. Grey: undecided.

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
- The two exploratory groups turn round compared with check C: here the versions learned from PACE agree weakly with the counts and Route D does not. With one check each way, neither version can be called checked.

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

## 2. The Bay of Bengal in 2025, under the trust gate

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

## What this changes

- Wherever we say the index was checked against ship counts, we also say where: in the Arabian Sea, with counts of 1993–2005. The check of 2015–2019 in the east did not support it.
- *Synechococcus* and *Prochlorococcus* stay exploratory.
- The hospitable zones of the Bay of Bengal rest on PACE's estimate alone. New counts from hospitable water in the Bay (November to February) would test them.

## Sources

SeaFlow v2.0 (Zenodo 25534888, CC BY 4.0). I09N 2016: BCO-DMO dataset 723191, station dates from CCHDO (33RR20160321). Spring cruises 2015, 2016 and 2019: tables in the authors' public repositories (github.com/Picophytoplankton), read from there and not copied into ours because they carry no licence. The 2015 table carries one dilution factor for all samples, so ranks inside the cruise do not depend on it. SeaFlow's "picoeukaryotes" are small eukaryotes up to about 5 to 10 µm, a slightly wider group than MOANA's.
