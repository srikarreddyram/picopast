# The story

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*  
(working title, pending guide approval)

Written 2026-12-29 by `picopast story` from the result files. **Every other document tells this story with these numbers.** If a result stops supporting a step, the command fails instead of writing it.

## The question

A marine heatwave puts a warm lid on the sea and keeps nutrients below. A cyclone breaks the lid. The North Indian Ocean gets both. **Can cyclones undo what marine heatwaves do to phytoplankton, the microscopic algae that feed the sea?**

## The answer

**Where a cyclone strikes, yes, for a few weeks. Across the sea, no. Heatwaves reach about 5 times as much water as cyclones do, so cyclones give back only about 15% of the hospitable water that heatwaves take.**

![Strength, reach and balance](reports/figures/habitat_balance.png)

## Seven steps

**1. First we built a ruler.** NASA's PACE satellite lets us estimate the smallest phytoplankton, but only since 2024. We checked its estimates against ship counts of 1993–2005, most of them from the Arabian Sea, and one group of three passed: the picoeukaryotes (ρ 0.51 [0.24, 0.64]). We then carried that group back to 2012 with an older satellite, one map every 8 days. Newer counts do not support it: it does not rank 76 stations of 4 cruises in the east, 2015–2019 (ρ −0.06 [−0.28, 0.18]). The colour rule behind it does rank counts from a voyage through the Pacific, 2016–2018 (78 stations; ρ 0.82 [0.63, 0.89]), no better than plain chlorophyll, and counts from 7 cruises in the South China Sea, 2006–2012 (336 stations; ρ 0.48 [0.36, 0.56] within a cruise), better than plain chlorophyll, except in water deeper than 200 m. Water is **hospitable** where the index is above that sea's normal level.

**2. Heatwaves take.** In heatwave water, 15 percentage points less of the sea is hospitable. Energy stress compares the energy that warm water makes ocean life demand with the phytoplankton there to supply it. Before a storm it is 19% [10–29%] higher in heatwave water. The demand half is true by definition, because heatwaves are warm, so we tested the supply half: it is 11% [4–17%] lower. Floats in the water see it too: 34% [20–45%] less chlorophyll near the surface.

**3. Cyclones give back.** After a cyclone passes, hospitable water rises by 18 points compared with similar waters that had no cyclone. Energy stress falls by 33% [25–40%], mostly because supply rises by 43%. It lasts: 87% of relieved places are still relieved 8 days later. The extra hospitable water is clear for 32 days, or 16 days over heatwave water. Floats in the water see it too: 105% [63–158%] more chlorophyll near the surface, and 20% [7–35%] more over the upper 100 m, so it is not only stirred up.

**4. We found no sign that a heatwave spoils the gift.** Three tests looked for a difference and none found one: in energy stress, in hospitable water, and in the chlorophyll bloom. Only the bloom test is precise enough to rule out a meaningful effect (−2% [−7%, +3%], 448 storms, whole Indian Ocean). Heatwave water that a cyclone hits goes from 11 points below normal to 13 points above it.

**5. Yet the books do not balance.** Cyclones give back only about **15%** [5–32%] of what heatwaves take. The reason is mostly reach. Where they strike, a heatwave takes 13 points and a cyclone, averaged over two months, adds 10. But on an average day 18% of these waters is in a heatwave, while only 4% has had a cyclone within the past two months. If the warming of the sea is not counted as heatwaves, they reach 8% of these waters and cyclones give back 32% [11–69%]: more, but still only a part. The heat itself tells the same story: heatwave water under a cyclone is 4.0 times as likely to leave the heatwave that day, yet cyclones account for only 0.5% of heatwave endings in the North Indian Ocean since 1982.

**6. The gap in reach is recent, and it comes from the warming.** In 1982–1996 heatwaves and cyclones reached about the same share of the sea on an average day (2% and 3%). In 2012–2026 heatwaves reach 17% and cyclones still 3%. That rise is the warming itself. This sea warms by 0.2 °C per decade, and a heatwave is counted against a fixed 1991–2020 normal. With each place's warming trend taken out, heatwaves reach 8% then and now. The balance moved with it. A longer satellite record shows that in 1997–2011 cyclones gave back 49% [14–101%]. From the reach alone we had predicted about 42%.

**7. We can see it coming, though less well after a cyclone.** A forecast made from the recent state and the season calls 88% of the sea right for the next 8 days and 86% for days 9 to 16; the season alone gets 83%. It is weakest where a cyclone has passed: 83% right against 89% in quiet water, and beyond 8 days no better there than the season. Adding today's ocean state did not help, so we do not claim it does. It also looks ahead: the forecast for 1 to 8 January 2027 was written down on 28 December 2026, before those days began, and is never changed.

**What it means.** At today's reach, cyclones cannot make up for heatwaves. What a cyclone leaves behind is a pocket of better water that lasts a few weeks, not a recovery of the sea.

## Where the five questions of Review 0 went

Review 0 asked five questions about the satellite estimates. The answers to the first four are the ruler of this story. The fifth became its main question.

| Review 0 asked | Answer | What the story takes from it |
| --- | --- | --- |
| **RQ1.** Can PACE's estimates of the three groups be trusted here? | [One of the three can, with limits: the picoeukaryotes follow the ship counts of 1993–2005 (ρ 0.51 [0.24, 0.64]), most of them from the Arabian Sea.](reports/trust_gate_fallback.md) | The ruler uses this group only. |
| **RQ2.** How much of the signal is left in the older satellite's five bands? | [Most of it for this group: the error is 56% below the season's, against 75% with PACE's full spectrum.](reports/rq2_information.md) | It can be carried back, with less detail. |
| **RQ3.** Which way of carrying it back to 2012 works best? | [Learning straight from the older satellite: error 39% below the season's. Rebuilding PACE's spectrum first: 32%. Without ocean colour: 1%.](reports/route_b.md) | The record since 2012 is made this way. |
| **RQ4.** Do two satellites tell the same story? | [Yes: 98% of the values agree within their uncertainty, and the typical gap is 0.02 SD.](reports/sensor_comparison.md) | The index does not hang on one satellite. |
| **RQ5.** What goes with the monsoon, El Niño, the Indian Ocean Dipole and heatwaves? | [The index is highest in the north-east monsoon and lowest just before the summer monsoon. It is lower in El Niño (r −0.52), in a positive Dipole (r −0.47) and in heatwaves.](reports/climate.md) | This became the main question, with cyclones added. |

Errors are for months the models never saw, for the picoeukaryotes, against the PACE estimate.

## How good is the ruler?

| We asked | Answer |
| --- | --- |
| Does it agree with PACE in months it never saw? | [Yes. 88% [87–89%] of pixels fall on the right side of the middle; the season alone gets 79%.](reports/confusion_matrices.md) |
| Does it agree with cells counted on ships? | [In the Arabian Sea in 1993–2005, yes (ρ 0.45 [0.20, 0.56], 165 stations). In the east in 2015–2019, no (ρ −0.06 [−0.28, 0.18], 76 stations). A cruise of 2025 in the Bay of Bengal was too cloudy to tell.](reports/ship_checks_new.md) |
| Does its colour rule work in another ocean? | [Yes, against cells counted on a voyage through the Pacific in 2016–2018 (ρ 0.82 [0.63, 0.89], 78 stations). It does no better than plain chlorophyll (ρ 0.83 [0.63, 0.86]).](reports/ship_checks_new.md) |
| And against cells counted in the South China Sea? | [Yes, within 7 cruises of 2006–2012 (ρ 0.48 [0.36, 0.56], 336 stations). It does better than plain chlorophyll (ρ 0.37 [0.25, 0.48]), except in water deeper than 200 m.](reports/ship_checks_new.md) |
| Do other teams' plankton maps do better? | [Ours ranks the counts better in the South China Sea (ρ +0.44 against +0.30 and +0.24); theirs rank them better in the east of our own seas in 2015–2019 (ρ −0.06 against +0.27 and +0.36); no clear difference in our own seas in 2000–2005 (ρ +0.47 against +0.29 and +0.44) and the Pacific (ρ +0.80 against +0.76 and +0.48).](reports/other_products.md) |
| Does it work in a sea it never saw, the South China Sea? | [Yes, against PACE: 81% [79–83%] of pixels are on the right side; that sea's own season gets 74%, and a model trained there 82% [81–84%].](reports/other_seas.md) |
| Would more satellites make it better? | [Yes: with all of them together the error falls by 5.2% in new places and 7.3% in new months. On a full record made with more satellites the story's four tests say the same: 14% [4–29%] given back.](reports/new_inputs.md) |
| Are the model's settings right? | [Close to it. Of 16 alternatives the best is 1.1% better on average, and it did not hold up on data kept aside, so the settings stay.](reports/model_settings.md) |

PACE's estimate is a model and not a count, so only the lines about ship counts are tests against the cells themselves.

## What do other data say?

The steps rest on one satellite record and on our own heatwave dates. These checks bring other data or other dates.

| We asked | Answer |
| --- | --- |
| Do instruments in the water see that heatwaves take? | [Yes. 77 floats measure 34% [20–45%] less chlorophyll near the surface in heatwave water. Light scatter by particles falls by only 8% [2–11%], so part of it can be less pigment in each cell and not fewer cells.](reports/floats.md) |
| And that cyclones give? | [Yes. In the 17 days after a storm they measure 105% [63–158%] more near the surface (24 storms). The whole upper 100 m gains 20% [7–35%], so it is not only stirred up.](reports/floats.md) |
| Does it hang on our own heatwave dates? | [No. With NOAA's own heatwave maps the loss is −15.3 [−17.2, −12.4] points, and cyclones give back 11% [4–23%]. The two maps give the same answer for 87% of all places and days.](reports/other_products.md) |
| And if the warming of the sea is not counted as heatwaves? | [Then heatwaves reach 8% of these waters on an average day instead of 18%, and cyclones give back 32% [11–69%]: still only a part. Against a normal that always takes the last 30 years it is 14% [5–28%].](reports/moving_normal.md) |
| Could heatwave dates picked by chance do the same? | [No. With the dates of 14 wrong years the change is between −3.2 and +2.7 points. Their spread gives the real loss the interval −15.1 [−18.7, −11.6].](reports/habitat_comparison.md) |
| Was it so before 2012? | [Yes. In 1997–2011 heatwave water has −7.5 [−10.5, −5.0] points and a cyclone adds +16.5 [+8.5, +25.8], seen by a longer satellite record. Cyclones gave back 49% [14–101%] then. We had expected about 42%, because heatwaves were rarer: that prediction came true.](reports/early_years.md) |

## What each step rests on

| Step | Result | Estimate [95%] | Status |
| --- | --- | --- | --- |
| 1 | [PACE picoeukaryote estimate against ship counts of 1993–2005, Spearman ρ](reports/trust_gate_fallback.md) | 0.51 [0.24, 0.64] | passes the trust gate |
|  | [The record against ship counts of 2015–2019 in the east, 76 stations, Spearman ρ](reports/ship_checks_new.md) | −0.06 [−0.28, 0.18] | pre-registered, not consistent |
|  | [Its colour rule against ship counts of 2016–2018 in the Pacific, 78 stations, Spearman ρ](reports/ship_checks_new.md) | 0.82 [0.63, 0.89] | pre-registered, consistent |
|  | [The same rule against ship counts of 2006–2012 in the South China Sea, 336 stations, Spearman ρ within a cruise](reports/ship_checks_new.md) | 0.48 [0.36, 0.56] | pre-registered, consistent |
| 2 | [Q1: hospitable water, heatwave minus normal (points)](reports/habitat_comparison.md) | −15.1 [−17.4, −12.1] | pre-registered, clear |
|  | [H1-S: supply before a storm, heatwave minus normal (ln)](reports/stress_storms.md) | −0.116 [−0.189, −0.037] | pre-registered, passes |
|  | [Floats: less chlorophyll near the surface in heatwave water](reports/floats.md) | 34% [20–45%] | pre-registered, agrees; interval post-hoc |
|  | [Q1 with the interval that heatwave dates from 14 wrong years give (points)](reports/habitat_comparison.md) | −15.1 [−18.7, −11.6] | post-hoc check |
|  | [Q1 in 1997–2011, from a longer satellite record (points)](reports/early_years.md) | −7.5 [−10.5, −5.0] | pre-registered, holds |
| 3 | [Q2: change after a cyclone, normal water (points)](reports/habitat_comparison.md) | +18.0 [+11.9, +27.3] | pre-registered, clear |
|  | [H2a: change in energy stress, storm minus no-storm years (ln)](reports/stress_storms.md) | −0.403 [−0.510, −0.289] | pre-registered, passes |
|  | [H3: relieved places still relieved one period later](reports/stress_storms.md) | 87% [81, 93] | pre-registered, passes |
|  | [Floats: more chlorophyll near the surface after a cyclone](reports/floats.md) | 105% [63–158%] | pre-registered, agrees; interval post-hoc |
|  | [Q2 in 1997–2011, from a longer satellite record (points)](reports/early_years.md) | +16.5 [+8.5, +25.8] | pre-registered, holds |
| 4 | [Q3: change after a cyclone, heatwave water (points)](reports/habitat_comparison.md) | +19.0 [+9.2, +27.6] | pre-registered, clear |
|  | [Heatwave minus normal water in that change (points)](reports/habitat_comparison.md) | +1.0 [−11.3, +11.1] | no detectable difference |
|  | [H2b: heatwave minus normal in the relief (ln)](reports/stress_storms.md) | +0.034 [−0.154, +0.213] | pre-registered, fails |
|  | [T1: heatwave effect on the bloom, 448 storms (log10, 99%)](reports/cyclone_heatwave_final.md) | −0.008 [−0.030, +0.014] | final: no meaningful effect |
| 5 | [Q4: share given back](reports/habitat_comparison.md) | 0.15 [0.05, 0.32] | pre-registered, clear |
|  | [Strength where it happens: heatwave (points)](reports/habitat_comparison.md) | −12.9 [−14.5, −10.8] | descriptive |
|  | [Strength where it happens: cyclone (points)](reports/habitat_comparison.md) | +9.8 [+3.0, +16.6] | descriptive |
|  | [Reach: heatwaves ÷ cyclones](reports/habitat_comparison.md) | 4.9 [3.1, 8.1] | descriptive |
|  | [Q4 counted cell by cell: as a change; as a level](reports/habitat_comparison.md) | 0.13 [0.04, 0.27]; 0.08 [0.02, 0.16] | post-hoc check |
|  | [Q4 with NOAA's own heatwave maps: share given back](reports/other_products.md) | 11% [4–23%] | pre-registered, holds |
|  | [Q4 with each place's warming trend taken out first: share given back](reports/moving_normal.md) | 32% [11–69%] | added later, rule written first; holds |
|  | [Q4 with heatwaves counted against the 30 years before each year: share given back](reports/moving_normal.md) | 14% [5–28%] | added later, rule written first; holds |
|  | [Heatwave ending rate under a storm ÷ elsewhere, 1982–2026](appendix_cyclone_heatwave/heatwave_end.md) | 4.0 [3.3, 4.8] | pre-registered, clear |
|  | [Share of heatwave endings due to storms](appendix_cyclone_heatwave/heatwave_end.md) | 0.5% [0.4, 0.6] | pre-registered |
| 6 | [Reach 1982–1996: heatwaves; cyclones](reports/habitat_comparison.md) | 2.1% [1.2, 3.1]; 2.8% [2.1, 3.7] | descriptive, post-hoc |
|  | [Reach 1997–2011: heatwaves; cyclones](reports/habitat_comparison.md) | 4.8% [3.1, 7.1]; 2.6% [2.2, 3.1] | descriptive, post-hoc |
|  | [Reach 2012–2026: heatwaves; cyclones](reports/habitat_comparison.md) | 17.0% [11.5, 23.5]; 3.3% [2.5, 4.2] | descriptive, post-hoc |
|  | [Reach of heatwaves with each place's warming trend taken out, 1982–1996; 2012–2026](reports/moving_normal.md) | 7.8% [4.6, 11.3]; 7.8% [5.2, 10.9] | descriptive, rule written first |
|  | [Q4 in 1997–2011: share given back](reports/early_years.md) | 49% [14–101%] | pre-registered; predicted about 42%: borne out |
| 7 | [F1: error against the season, next 8 days; days 9–16 (Brier skill)](reports/habitat_forecast.md) | +0.30 [+0.26, +0.33]; +0.16 [+0.13, +0.20] | gate passes |
|  | [F2: gain from today's ocean state (Brier skill)](reports/habitat_forecast.md) | 0.00 [0.00, +0.01]; 0.00 [−0.02, +0.01] | gate fails |
|  | [The same forecast from NOAA-20, called right: next 8 days; days 9–16](reports/forecast_now.md) | 88% [87, 89]; 86% [85, 87] | pre-registered, passes |
|  | [In the 11 periods after the record ended; the season alone](reports/forecast_now.md) | 86%, 83%; 81% | descriptive |

*Pre-registered* means the rule was committed before the result was computed. *ln* values are natural logs, for Q10 = 2; H1-S, H2a and H3 also pass, and H2b also fails, with Q10 = 3.

## What did not work

- **The ocean state adds nothing to the forecast.** Gate F2 failed at both leads. Told the ocean state of the target days, the error falls by 6% to 9%, so a real ocean forecast might help. Copernicus does not keep its past forecasts, so a scheduled job has been saving them since 27 December 2026.
- **Predicting energy stress after a storm** failed its gate: skill over the season +0.21 [−0.04, +0.35].
- **Forecasting the index 1–3 months ahead** failed its gate.
- **Matching the old satellite to PACE** (harmonisation) failed its gate for every group.
- ***Synechococcus* and *Prochlorococcus*** did not pass the check against ship counts. Results on them are EXPLORATORY.
- **The balance in the Arabian Sea alone** cannot be read: too few cyclones there. In the Bay of Bengal the share given back is 31% [9–70%].

## Limits we state ourselves

- **Associations, not causes.** Weak winds or El Niño can bring both a heatwave and poorer water.
- **One group, seen from space.** It is a relative index, not a cell count. The zone agrees with a zone built from chlorophyll on 90% of cell-periods. Against ship counts its colour rule does no better than plain chlorophyll in the Pacific (ρ 0.82 and 0.83) and better in the South China Sea (0.48 and 0.37), except in water deeper than 200 m. So the result is as much about greener water as about one group.
- **The ruler was checked mostly in the Arabian Sea.** 165 of the 181 ship stations of 1993–2005 are there, and they pass on their own (ρ 0.45 [0.20, 0.56]). The other 16 lie along the southern edge of the Bay of Bengal, too few to test it. A zone built from chlorophyll, which does not need that check, gives 30% [10–65%] back in the Bay, next to 31% [9–70%] in the main result.
- **The newer counts are mixed.** Newer counts do not support it: it does not rank 76 stations of 4 cruises in the east, 2015–2019 (ρ −0.06 [−0.28, 0.18]). All of those stations lie in water the index already calls not hospitable, so the line between the two kinds of water was not tested there. The colour rule behind it does rank counts from a voyage through the Pacific, 2016–2018 (78 stations; ρ 0.82 [0.63, 0.89]), no better than plain chlorophyll, and counts from 7 cruises in the South China Sea, 2006–2012 (336 stations; ρ 0.48 [0.36, 0.56] within a cruise), better than plain chlorophyll, except in water deeper than 200 m.
- **Energy stress is a hypothesis** about ecosystems. No animals were measured.
- **Few heated storms.** Only 23 cyclones over heatwave water have usable maps, mostly because of cloud.
- **One secondary test disagrees a little.** Against storm-free years, the storm's own bloom was 8% weaker over heatwaves (T4). That is below the size we had fixed as meaningful, and the decisive test stands.
- **How the gain is counted is a choice too.** The main result averages over points along each track. Counting every crossed cell once instead gives +16 points in the first 16 days and 13% [4–27%] given back. Counting only the level afterwards, not the change, gives 8% [2–16%]. Every way of counting says that only a small part comes back.
- **What counts as a heatwave is the choice that moves the number most.** Against a fixed normal the warming of the sea counts as heatwaves. With each place's warming trend taken out first, 32% [11–69%] comes back instead of 15%. In the Bay of Bengal alone it is 77% [24–186%], which the data cannot tell from all of it. We keep the fixed normal, the usual definition, because phytoplankton live in the water as it is.
- **How far a cyclone reaches is a choice.** We count water within 150 km for 64 days. With 300 km the share given back is 28% [9–59%]: larger, still well short of all of it.
- **The years before 2012 are seen through another record.** It goes back to 1997 and learned from the same PACE estimates, so it is a second look with the same idea, not an independent one. Its balance for 1997–2011 is uncertain (49% [14–101%]), and only 7 storms met heatwave water then. Before 1997 we know the reach, not the balance.
- **The satellite of the record is gone.** Suomi NPP was switched off on 2 November 2026, and our record ends on 29 September. The forecast goes on with its sister, NOAA-20, and is as good there: 88% and 86% right.

## Data

North Indian Ocean, 0–25°N and 50–100°E, 2012–2026; the balance covers 7.1 million km² of sea that cyclones reach. All open: VIIRS and PACE ocean colour (NASA), OISST sea temperature (NOAA), cyclone tracks (IBTrACS), Argo floats, ship counts, and the Copernicus ARMOR3D water column.

## Rules for telling it

- Say "associated with", not "caused by". "Take" and "give back" are shorthand for the measured differences.
- Only picoeukaryotes are a *relative index*. *Synechococcus* and *Prochlorococcus* are always *EXPLORATORY*.
- Novelty: "limited evidence in the literature we reviewed". Le Grix et al. (2021) already mapped hot and low-chlorophyll extremes together.
- The heatwave effect on the post-cyclone bloom is final and is not reopened.
- The title is set in one place, `src/picopast/meta.py`; the guide decides on it (`guide_note_title.md`).
