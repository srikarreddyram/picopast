# The headline numbers, computed twice

Generated 2026-12-29 by `picopast second-program`. Made on 29 December 2026, after the results were known. It is a check of the code, not a new result.

**Why.** One slip in the code could move every number of the story. So six short programs in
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

## The programs

| File | What it computes again | Starts from |
| --- | --- | --- |
| `record.py` | the index record, 2012–2026 | colours and sunlight of Suomi NPP, our MOANA maps from PACE |
| `ships.py` | the check against ship counts | the table of counts, our MOANA maps from PACE |
| `balance.py` | what heatwaves take, what cyclones give, the share given back, with and without the warming trend | NOAA's daily temperatures, storm tracks, the index record |
| `stress.py` | energy stress along the storms | chlorophyll and organic carbon of Suomi NPP, temperatures, storm tracks |
| `forecast.py` | the forecast of hospitable water and its scores | the index record, storm tracks |
| `network.py` | the scores of the deep network, not its training | the chances it stored, the index record |

Our MOANA maps themselves are checked against NASA's own files in the Atlantic ([notes](../moana_notes.md)). Where the rules leave a detail open, for example where the
centres of the storm-free circles lie, the second program makes its own choice and marks it "open:" in the code.
