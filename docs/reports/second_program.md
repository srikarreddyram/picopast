# The headline numbers, computed twice

Generated 2026-12-31 by `picopast second-program`. Made on 29 December 2026, after the results were known. It is a check of the code, not a new result.

**Why.** One slip in the code could move every number of the story. So eight short programs in
[scripts/second_program/](../../scripts/second_program/) compute the headline numbers again. They were written from the text of the
[rules](../habitat_preregistration.md), import nothing from the project's own code and find heatwaves, storms, coast and normal values themselves.

**In short**

- **On the same index record the second program gives the published numbers.** Of the results with an interval, the two are furthest apart in "*Prochlorococcus*, ρ": 0.09 and
  0.08, which is 2% of the width of the published interval.
- **All the way from the raw satellite files** it makes its own record with its own trees, too. That record agrees with ours (correlation 0.998 over
  6.3 million values), and cyclones give back 17% [5, 34] of what heatwaves take, against 15% [5, 32] published.
- **For the deep network** only the scores are worked out again, from the chances it had stored. They are the same. The network itself was not trained a second time.
- **What this does not show.** Both programs were written by the same AI system (Claude Code). A slip in the code would show; a wrong idea in the rules, or a fault in the data both read, would not.

## Side by side

Estimates with 95% intervals. The second program draws its intervals with other random numbers.

| Step | What | Published | Second program |
| --- | --- | --- | --- |
| 1. The ruler | Picoeukaryotes against ship counts, ρ | 0.51 [0.24, 0.64] | 0.51 [0.22, 0.64] |
|  | *Synechococcus*, ρ | 0.18 [−0.09, 0.38] | 0.18 [−0.09, 0.38] |
|  | *Prochlorococcus*, ρ | 0.09 [−0.21, 0.36] | 0.08 [−0.21, 0.36] |
| 2. Heatwaves take | Hospitable water in heatwaves, points | −15.1 [−17.4, −12.1] | −15.1 [−17.5, −12.2] |
| 3. Cyclones give back | After a cyclone, normal water, points | +18.0 [+11.9, +27.3] | +18.0 [+11.8, +27.0] |
|  | After a cyclone, heatwave water, points | +19.0 [+9.2, +27.6] | +19.0 [+9.6, +27.5] |
| 4. The balance | Share given back, % | 15.4 [4.8, 32.0] | 15.4 [4.4, 32.5] |
|  | Reach of heatwaves on an average day, % | 17.8 [12.3, 24.5] | 17.8 [12.2, 24.6] |
|  | Reach of cyclones, % | 3.6 [2.7, 4.6] | 3.6 [2.7, 4.6] |
|  | Lost on an average day, thousand km² | 163 [100, 231] | 163 [100, 231] |
|  | Gained on an average day, thousand km² | 25 [9, 37] | 25 [9, 38] |
| 4b. Without the warming trend | Warming of the sea, °C per decade | 0.20 | 0.20 |
|  | Hospitable water in heatwaves, points | −16.0 [−18.6, −13.1] | −16.0 [−18.5, −13.2] |
|  | After a cyclone, heatwave water, points | +24.4 [+8.1, +40.3] | +24.4 [+8.9, +40.6] |
|  | Reach of heatwaves on an average day, % | 8.1 [5.4, 11.2] | 8.1 [5.4, 11.3] |
|  | Share given back, % | 31.7 [10.7, 68.7] | 31.7 [10.9, 70.5] |
| Energy stress | Food supply before a storm, heatwave against normal, ln | −0.116 [−0.189, −0.037] | −0.114 [−0.193, −0.037] |
|  | Energy stress before a storm, the same, ln | +0.178 [+0.095, +0.255] | +0.175 [+0.094, +0.257] |
|  | Change of energy stress after a storm, ln | −0.403 [−0.510, −0.289] | −0.404 [−0.511, −0.301] |
|  | Change of food supply after a storm, ln | +0.361 [+0.255, +0.459] | +0.362 [+0.268, +0.460] |
| 5. The forecast | Cells called right, days 1–8, % | 88.1 | 88.1 |
|  | Brier score, days 1–8 | 0.0840 | 0.0839 |
|  | The season alone, days 1–8, % | 83.1 | 83.1 |
|  | No change, days 1–8, % | 85.3 | 85.3 |
|  | Cells called right, days 9–16, % | 85.9 | 85.9 |
|  | Brier score, days 9–16 | 0.0991 | 0.0990 |
|  | The season alone, days 9–16, % | 83.1 | 83.1 |
|  | No change, days 9–16, % | 80.6 | 80.6 |
| 5b. The deep network | Cells called right, days 1–8, % | 88.6 | 88.6 |
|  | Brier score, days 1–8 | 0.0806 | 0.0806 |
|  | Skill over the season, days 1–8 | +0.32 [+0.28, +0.37] | +0.32 [+0.28, +0.36] |
|  | Cells called right, days 9–16, % | 86.6 | 86.6 |
|  | Brier score, days 9–16 | 0.0943 | 0.0943 |
|  | Skill over the season, days 9–16 | +0.21 [+0.17, +0.25] | +0.21 [+0.17, +0.25] |

## With its own record, from the raw files

The second program learned from 1.15 million pixels of 115 periods, like the first, then read every map of Suomi NPP since 2012. To save time it reads
every second pixel in both directions, so each cell of 0.25° rests on 9 pixels instead of 36.

| What | Published | Second program, own record |
| --- | --- | --- |
| Hospitable water in heatwaves, points | −15.1 [−17.4, −12.1] | −15.3 [−17.5, −12.8] |
| After a cyclone, normal water, points | +18.0 [+11.9, +27.3] | +18.4 [+12.3, +27.3] |
| After a cyclone, heatwave water, points | +19.0 [+9.2, +27.6] | +21.8 [+12.6, +31.8] |
| Share given back, % | 15.4 [4.8, 32.0] | 16.5 [5.0, 34.3] |

## Strength, fresh water, tipping and refuges

Parts N, O, S and T of the [rules](../accuracy_preregistration.md), computed again on 30 December 2026, after their results were known. In points; T1 is a correlation.

| What | Published | Second program, same record | Second program, own record |
| --- | --- | --- | --- |
| N1 strongest minus weakest third | −7.8 [−9.4, −5.0] | −8.0 [−9.5, −5.3] | −7.4 [−8.8, −5.2] |
| N1 weakest third against normal water | −8.6 [−10.5, −6.9] | −8.5 [−10.2, −6.7] | −8.9 [−10.4, −7.4] |
| N1 strongest third against normal water | −17.9 [−20.3, −13.7] | −17.8 [−20.3, −13.7] | −17.4 [−19.7, −13.9] |
| O1 freshest minus saltiest third | +17.5 [+12.4, +21.2] | +17.5 [+12.2, +21.3] | +16.8 [+11.8, +20.4] |
| S1 good water turns poor in heatwaves | +9.4 [+7.7, +11.3] | +9.4 [+7.8, +11.5] | +9.5 [+8.1, +11.4] |
| S2 poor water recovers in heatwaves | −7.0 [−8.4, −5.6] | −7.0 [−8.4, −5.6] | −7.0 [−8.1, −5.9] |
| S3 poor water recovers after a cyclone | +22.9 [+16.2, +30.0] | +23.0 [+16.6, +30.6] | +24.3 [+17.8, +31.7] |
| S4 good water turns poor after a cyclone | −8.7 [−13.0, −3.2] | −8.7 [−13.0, −3.3] | −11.2 [−14.7, −6.2] |
| T refuges, change in heatwaves | −6.2 [−9.3, −4.3] | −6.2 [−9.1, −4.4] | −7.8 [−10.1, −5.8] |
| T others, change in heatwaves | −15.5 [−16.9, −11.1] | −15.6 [−16.9, −11.3] | −15.0 [−16.3, −10.9] |
| T2 refuges minus the others | +9.7 [+5.0, +14.5] | +9.8 [+5.0, +14.6] | +8.0 [+3.0, +13.0] |
| T3 the same among equally good places | +6.7 [+3.2, +10.2] | +6.6 [+3.2, +10.1] | +5.1 [+1.9, +8.3] |
| T1 same places, rank correlation | +0.33 [+0.02, +0.64] | +0.33 [+0.02, +0.64] | +0.36 [+0.03, +0.70] |

- **The map of refuges:** 159 of the 159 published refuges are found again on the same record, and 133 with the record made from the raw files.
- **It found a slip.** The first comparison did not fit in S1: +8.7 published, +9.4 here. Where it is not known how often water is usually good, the first program had counted it as seldom good. Such water belongs to no class. This was corrected in Parts S and U; no reading changed. The table shows the corrected values.

## The refuges in 1997 to 2011

Part W, computed again on 31 December 2026, after its results were known. The map of refuges is taken as it is, because it is the thing that is tested. The last two columns use no index at all, only the blue and green light in the raw files of ESA.

| What | Published | Second program, early record | Published, colour alone | Second program, colour alone |
| --- | --- | --- | --- | --- |
| W1 same places, rank correlation | +0.37 [+0.07, +0.67] | +0.37 [+0.07, +0.67] | +0.31 [+0.01, +0.62] | +0.30 [+0.01, +0.60] |
| W2 refuges minus the others, 1997-2011 | +6.9 [+3.6, +10.1] | +6.9 [+3.7, +10.1] | +7.2 [+2.7, +11.7] | +7.0 [+2.7, +11.3] |
| W3 the same among equally good places | +5.3 [+2.9, +7.7] | +5.3 [+2.9, +7.7] | +5.6 [+2.0, +9.3] | +5.5 [+2.0, +9.1] |
| W4 refuges, 2020-2026 minus 1997-2011 | −2.8 [−6.1, +0.0] | −2.8 [−5.8, −0.0] |  | −3.6 [−7.8, +0.4] |
| refuges, 1997-2011 | −6.3 [−7.9, −4.5] | −6.3 [−8.0, −4.6] | −9.2 [−11.7, −6.4] | −9.3 [−11.8, −6.4] |
| others, 1997-2011 | −13.5 [−17.0, −10.0] | −13.5 [−17.0, −10.0] | −16.7 [−21.5, −12.0] | −16.6 [−21.3, −12.0] |

- W4 lies on the edge: a tiny difference between two programs moves the end of its interval across 0. It is not to be used as a finding.

## The programs

| File | What it computes again | Starts from |
| --- | --- | --- |
| `record.py` | the index record, 2012–2026 | colours and sunlight of Suomi NPP, our MOANA maps from PACE |
| `ships.py` | the check against ship counts | the table of counts, our MOANA maps from PACE |
| `balance.py` | what heatwaves take, what cyclones give, the share given back, with and without the warming trend | NOAA's daily temperatures, storm tracks, the index record |
| `stress.py` | energy stress along the storms | chlorophyll and organic carbon of Suomi NPP, temperatures, storm tracks |
| `extremes.py` | strength of heatwaves, the fresh Bay, tipping and holding down, refuges | temperatures, storm tracks, daily salinity, the index record |
| `old_refuges.py` | the refuges in 1997–2011 | temperatures, storm tracks, the early record or the raw colours of OC-CCI, the map of refuges |
| `forecast.py` | the forecast of hospitable water and its scores | the index record, storm tracks |
| `network.py` | the scores of the deep network, not its training | the chances it stored, the index record |

Our MOANA maps themselves are checked against NASA's own files in the Atlantic ([notes](../moana_notes.md)). Where the rules leave a detail open, for example where the
centres of the storm-free circles lie, the second program makes its own choice and marks it "open:" in the code.
