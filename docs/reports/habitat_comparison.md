# What heatwaves take and what cyclones give back

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-29 by `picopast habitat-compare`. Rules: `docs/habitat_preregistration.md` (committed 27 December 2026, before any value here was computed).

**Hospitable water** is water where the picoeukaryote relative index is above its sea's 2012–2019 median. Changes are in percentage points of area against the same place and season. The index is a satellite estimate of one phytoplankton group, not a cell count.

## In short

- **Heatwaves take.** In heatwave water, 15 points less of the sea is hospitable than in normal water.
- **Cyclones give.** After a cyclone, hospitable water rises by 18 points over normal water and by 19 over heatwave water, compared with similar waters that had no cyclone.
- **The balance.** Across the study waters, cyclones give back about 15% [5–32%] of what heatwaves take.
- **Why so little.** Mostly reach: heatwaves cover about 5 times as many water-days. Strength differs less (−13 against +10 points where they happen).

![Strength, reach and balance](figures/habitat_balance.png)

## The four tests

| Test | What is compared | Estimate [95%] | Holm p | Reading |
| --- | --- | --- | --- | --- |
| **Q1** | level before any cyclone: heatwave minus normal water | −15.1 [−17.4, −12.1] | 0.002 | as expected |
| **Q2** | change after a cyclone, normal water, against no cyclone | +18.0 [+11.9, +27.3] | 0.002 | as expected |
| **Q3** | change after a cyclone, heatwave water, against no cyclone | +19.0 [+9.2, +27.6] | 0.002 | as expected |
| **Q4** | area-days given back ÷ area-days taken, per year | 0.15 [0.05, 0.32] | 0.002 | cyclones give back only part of what heatwaves take |

- Cyclone over normal water: 297 discs from 45 storms. Over heatwave water: 141 discs from 23 storms.
- Without a cyclone: 115,125 normal and 25,528 heatwave disc-periods.
- Intervals resample whole calendar years (15), so everything that happened in one year moves together.
- The signs of Q1–Q3 were expected from earlier results. Their size on one scale, and Q4, are new.

## The balance in detail

| | Heatwaves | Cyclones |
| --- | --- | --- |
| Strength: change where it happens (points) | −12.9 [−14.5, −10.8] | +9.8 [+3.0, +16.6] (mean over 64 days) |
| Reach: share of the study waters on an average day | 17.8% [12.3, 24.5] | 3.6% [2.7, 4.6] |
| Hospitable water on an average day (km²) | −163,000 | +25,000 |
| As a share of the normal hospitable water | −5.8 [−8.2, −3.5]% | +0.9 [+0.3, +1.3]% |

The study waters are 7.1 million km²: sea north of 5°N within 300 km of a cyclone track since 2012.

![Maps](figures/habitat_maps.png)

Panels (c) and (d) share one scale. That difference in reach is what decides the balance. The step south of India in (a), at 77.5°E, is where one sea's threshold gives way to the other's.

## After the cyclone

![After the cyclone](figures/habitat_after_storm.png)

- Over normal water the gain is clear for 32 days. Over heatwave water it is clear for 16 days.
- The curves look different after that, but the difference is not clear: days 17–64, normal minus heatwave water, +8.9 [−2.1, +17.9] points (post-hoc).
- **From deficit to surplus.** Heatwave water that a cyclone will hit starts −11.3 [−19.8, −3.4] points below normal and ends +13.1 [+4.3, +22.3] points above it.
- **A heatwave does not change what the cyclone gives:** +1.0 [−11.3, +11.1] points, no detectable difference. This agrees with the final verdict on the chlorophyll bloom (448 storms), which stays closed.

## Arabian Sea and Bay of Bengal

![Conditions by sea](figures/habitat_conditions.png)

| | Arabian Sea | Bay of Bengal |
| --- | --- | --- |
| Heatwave minus normal water | −16.6 [−21.7, −9.5] | −14.4 [−18.8, −10.2] |
| Cyclone over normal water | +12.7 [−0.8, +28.4] (18 storms) | +20.7 [+11.7, +31.1] (30 storms) |
| Cyclone over heatwave water | not enough data (7 storms) | +18.9 [+2.8, +29.7] (16 storms) |
| Share given back | cannot be read: the gain there is not detectable (+3.0 [−5.4, +11.3] points) | 0.31 [0.09, 0.70] |

The two seas do not differ detectably: heatwave effect −2.2 [−10.0, +7.6], cyclone effect −8.0 [−25.3, +13.0] points (Arabian Sea minus Bay of Bengal).

## Does it hold up?

- **Placebo.** The same discs in other years, with no cyclone within 500 km: −0.3 [−2.1, +1.5] points in normal water and −1.9 [−6.9, +3.1] in heatwave water. Both contain zero, as they should.
- **Slow drift or El Niño years?** Comparing only within the same year gives −14.4 [−17.5, −11.1] for Q1.
- **Resampling storms instead of years:** Q2 +18.0 [+10.4, +25.9], Q3 +19.0 [+7.1, +30.8].
- **Counting only 32 days after each storm:** share given back 0.11 [0.06, 0.20].

Added after the result was seen (post-hoc, no verdict changes):
- Loss counted with same-year comparisons only: share given back 0.18 [0.06, 0.37].
- Loss counted in the cyclone seasons only: 0.29 [0.09, 0.64].
- **Heatwave dates from the wrong year.** The heatwave maps were moved by 1 to 14 years, so their number and shape stay and only their timing is wrong. Q1 should then be 0. It is +0.8 [−3.2, +2.7] points (mean, lowest and highest of 14 moves). The real one lies below all of them: **it stands**. Their spread is wider than the interval from redrawing whole years. The wider one is −15.1 [−18.7, −11.6]. Comparing only within the same year, the moves give +0.5 [−1.2, +2.4], the real one −14.4 [−17.5, −11.1].
- **The record itself.** This comparison uses the version trained without sea temperature, which had not been scored on its own. On six months held back, its error is 38% below that of the seasonal average (ρ 0.83); on places held back, 38% (ρ 0.91). It puts 88% of the held-back months' pixels on the right side of the median; the season alone 80%. The truth here is the PACE estimate, not a cell count.
- **Every crossed cell counted once** instead of averaging over points along the track, where slow storms have more points: +16.2 [+11.7, +21.4] points in the first two periods, +8.2 [+2.6, +14.0] over 64 days, share given back 0.13 [0.04, 0.27].
- **The level afterwards instead of the change:** +12.4 [+8.6, +15.9], +5.3 [+1.1, +8.5] and 0.08 [0.02, 0.16]. Cyclones tend to cross water that is already poorer than normal, so the level understates what they add.
- **The gain is there in both halves of the record:**

| Years | Q1 heatwave | Q2 cyclone, normal | Q3 cyclone, heatwave | Cyclone, cell by cell |
| --- | --- | --- | --- | --- |
| 2012–2019 | −16.0 [−18.3, −7.8] | +18.7 [+11.3, +30.6] | +13.4 [+2.6, +26.0] | +16.5 [+11.2, +22.8] |
| 2020–2026 | −11.4 [−15.9, −7.6] | +15.7 [+3.0, +21.5] | +25.6 [+13.7, +34.3] | +15.9 [+8.6, +22.9] |

| Choice | Q1 heatwave | Q2 cyclone, normal | Q3 cyclone, heatwave | Q4 share given back |
| --- | --- | --- | --- | --- |
| **as pre-registered** | −15.1 [−17.4, −12.1] | +18.0 [+11.9, +27.3] | +19.0 [+9.2, +27.6] | 0.15 [0.05, 0.32] |
| threshold at the 60th percentile | −14.5 [−17.0, −11.6] | +20.3 [+13.4, +30.2] | +25.5 [+14.2, +38.0] | 0.18 [0.05, 0.38] |
| threshold at the 75th percentile | −11.0 [−13.0, −9.0] | +22.6 [+17.0, +30.9] | +21.0 [+10.3, +31.0] | 0.26 [0.14, 0.44] |
| discs of 75 km | −14.7 [−16.5, −11.9] | +20.2 [+13.8, +29.7] | +17.5 [+9.1, +26.1] | 0.07 [0.02, 0.14] |
| discs of 300 km | −15.5 [−18.5, −12.1] | +13.4 [+8.6, +20.4] | +15.6 [+6.1, +22.3] | 0.28 [0.09, 0.59] |
| main record (with sea temperature), SNPP | −19.8 [−22.0, −17.1] | +19.0 [+12.9, +27.7] | +21.9 [+12.1, +31.4] | 0.14 [0.05, 0.26] |
| main record, SNPP, 2018-2026 only | −17.3 [−19.8, −13.4] | +9.5 [+2.1, +17.7] | +14.4 [+7.1, +22.4] | cannot be read |
| main record, NOAA-20, 2018-2026 | −16.7 [−19.6, −12.8] | +9.2 [+2.6, +19.7] | +16.3 [+10.0, +22.5] | cannot be read |
| zone built from chlorophyll-a instead | −16.0 [−18.2, −13.3] | +20.4 [+13.6, +30.3] | +26.2 [+12.7, +40.9] | 0.18 [0.07, 0.34] |

- The index itself, without a threshold (SD units): −0.27 [−0.31, −0.22], +0.45 [+0.35, +0.55], +0.41 [+0.23, +0.57]; share given back 0.17 [0.09, 0.30].
- NOAA-20 starts in 2018, so its normal state comes from 2018–2026. The SNPP row for the same years is the fair comparison: both give the same picture for Q1–Q3, and both have too few storms to read the balance.
- **The picoeukaryote zone is close to a chlorophyll zone:** the two agree on 90% of cell-periods. The result is as much about greener water as about one group.
- **The Bay of Bengal on its own (post-hoc).** The check of the index against ship counts rests mostly on the Arabian Sea (`trust_gate_fallback.md`), and newer counts from the east do not add support (`ship_checks_new.md`). In the Bay a zone built from chlorophyll, which does not need that check, gives Q1 −16.1 [−19.9, −12.4], Q2 +21.6 [+12.8, +32.6] and a share given back of 0.30 [0.10, 0.65], next to 0.31 [0.09, 0.70] for the picoeukaryote zone. The two zones agree there on 86% of cell-periods.

### Other groups — EXPLORATORY

| Group (EXPLORATORY) | Heatwave | Cyclone, normal water | Cyclone, heatwave water |
| --- | --- | --- | --- |
| *Synechococcus* | −15.8 [−18.4, −12.6] | +14.8 [+6.5, +25.5] | +16.1 [+3.9, +32.4] |
| *Prochlorococcus* | +11.0 [+8.1, +13.5] | −11.7 [−16.7, −7.0] | not enough data (12 storms) |

*Prochlorococcus* moves the other way, which fits a group that does well in warm, nutrient-poor water. Its record failed an independent check (check E), so this is a hint, not a finding.

## Why: the water column (descriptive)

Copernicus ARMOR3D, the same discs and contrasts. It combines satellites with Argo floats and smooths storm wakes, so it explains; it does not prove.

| | Heatwave minus normal | Cyclone, normal water | Cyclone, heatwave water | Rank link with the zone change (storms) |
| --- | --- | --- | --- | --- |
| Mixed-layer depth (m) | −2.1 [−2.7, −1.5] | +0.8 [−0.2, +1.5] | −0.2 [−1.5, +1.1] | −0.03 [−0.31, +0.26] (56) |
| Temperature at 100 m (°C) | −0.04 [−0.29, +0.20] | −0.68 [−0.90, −0.54] | −0.73 [−1.08, −0.39] | −0.32 [−0.57, −0.04] (56) |
| Surface salinity (PSU) | −0.09 [−0.22, +0.02] | +0.16 [+0.08, +0.24] | −0.05 [−0.17, +0.05] | +0.28 [+0.01, +0.52] (56) |

- **Heatwave water has a thinner mixed layer**, by 2.1 m. That fits less of the nutrient-rich water below reaching the light.
- **Cyclones pull cold water up.** At 100 m it cools by 0.7 °C, over normal and heatwave water alike.
- **Storms that cool the water at 100 m more tend to open more hospitable water** (a modest link).
- The mixed layer itself shows no clear change two to three weeks after a storm.

## Has the reach always been so uneven?

![Reach since 1982](figures/habitat_reach_history.png)

| Years | In a heatwave | Within 64 days of a cyclone | Heatwaves ÷ cyclones |
| --- | --- | --- | --- |
| 1982–1996 | 2.1% [1.2, 3.1] | 2.8% [2.1, 3.7] | 0.7 [0.4, 1.2] |
| 1997–2011 | 4.8% [3.1, 7.1] | 2.6% [2.2, 3.1] | 1.8 [1.3, 2.5] |
| 2012–2026 | 17.0% [11.5, 23.5] | 3.3% [2.5, 4.2] | 5.2 [3.2, 8.3] |

Share of the sea on an average day. In 1982–1996 the two reached about the same share of the sea. In 2012–2026 heatwaves reached 5 times more.

- **Exposure only, added after the results (post-hoc).** It uses sea temperature and storm tracks. Phytoplankton before 2012 was not measured, so this says nothing about the balance in earlier years.
- **The rise is the warming itself.** A heatwave is defined against a fixed 1991–2020 normal, so a sea that has warmed counts more heatwave days. With each cell's warming trend taken out, heatwaves reach 7.8% [4.6, 11.3] of the sea in 1982–1996 and 7.8% [5.2, 10.9] in 2012–2026, and cyclones give back 32% [11–69%] ([page](moving_normal.md)).
- Waters: all sea in the box north of 5°N (8.1 million km²), because the study waters were chosen by recent storm tracks. In the study waters the picture is the same: 2.0% against 3.0% at first, 17.2% against 3.7% now.
- 234 storms, 1982 to 14 November 2026. Storm winds before about 2000 are less certain.

## What this does not show

- **Cause.** These are associations. Weak winds or El Niño can bring both a heatwave and poorer water.
- **Every storm.** Only 23 storms hit heatwave water with usable maps; clouds hide the rest.
- **All marine life.** One phytoplankton group is measured, by satellite, at the surface.
- **A cyclone's full reach.** Only water within 150 km and 64 days is counted. With 300 km discs the share given back rises, but stays below 1. Water crossed by two storms within 64 days is counted twice, which makes the share too high, not too low.
- **4 of 678 periods have no map at all** and stay missing.
