# Do the refuges help the forecast?

Generated 2026-12-30 by `picopast refuge-forecast`. Rules: `docs/accuracy_preregistration.md`, Part V, written before any forecast was scored by refuge or given the map.

## In short

- **Reading by the rule: the map adds nothing to the forecast that we can detect.** None of the five tests is clear.
- **Telling the model where the refuges are:** +0.02 [−0.11, +0.15]% less error for days 1–8 and −0.08 [−0.24, +0.09]% for days 9–16. A gain above 0.15% and 0.09% is ruled out by the intervals. A likely reason, not tested: the model already knows latitude, longitude and what the water did lately.
- **In heatwaves the forecast is right in refuges** 88.1 [86.2, 89.7]% of the time and elsewhere 84.8 [81.9, 87.8]% (days 1–8). The difference within each sea, +2.8 [−0.5, +6.5] points, is not clear. Measured against the rule *normal for the season*, refuges are no easier (−0.9 [−8.4, +8.3] points of skill).
- **The rule of thumb gains nothing clear from the map** (+0.7 [−1.4, +2.2]%). In 2012–2019 the refuges looked almost untouched by heatwaves; in 2020–2026 they lost about 6 points (`refuges.md`). Picking the best places always makes them look better than they are, which is probably part of the reason; this was not tested.

The published forecast, the live series and the deep network are unchanged.

## The five tests

| Test | What | Result [95%] | Corrected p | Reading |
| --- | --- | --- | --- | --- |
| V1, days 1–8 | model with the map over the model without (Brier skill, %) | +0.02 [−0.11, +0.15] | 1.00 | not clear |
| V1, days 9–16 | model with the map over the model without (Brier skill, %) | −0.08 [−0.24, +0.09] | 1.00 | not clear |
| V2, days 1–8 | cells called right in heatwaves, refuges minus other good water (points) | +2.84 [−0.46, +6.45] | 0.51 | not clear |
| V2, days 9–16 | cells called right in heatwaves, refuges minus other good water (points) | +3.08 [−1.61, +7.83] | 0.85 | not clear |
| V3 | rule of thumb with the refuge map over one loss per sea (Brier skill, %) | +0.69 [−1.36, +2.19] | 1.00 | not clear |

- We had expected V1 not clear, which came out, and V2 and V3 above 0, which cannot be shown.
- V1 was compared inside 2012–2019, one year held out at a time, because the later years had been used to score this model before. The map never contained the held-out year.
- V2 and V3 use 2020–2026. The forecasts of V2 are the ones saved with the published model; nothing was trained again for it.

## Beside it (no verdict)

| The map in the model | Days 1–8 | Days 9–16 |
| --- | --- | --- |
| in heatwave water only (Brier skill, %) | −0.10 [−0.77, +0.50] | −0.71 [−1.24, −0.23] |
| years of 8 in which it helps | 6 | 2 |

- In heatwave water the map makes the forecast for days 9–16 slightly *worse*. Why was not tested.

| In heatwaves, 2020–2026 | Right, refuges (%) | Right, other good water (%) | Skill over the season, refuges (%) | Other good water (%) |
| --- | --- | --- | --- | --- |
| days 1–8 | 88.1 [86.2, 89.7] | 84.8 [81.9, 87.8] | +34.7 [+27.3, +41.8] | +35.7 [+28.9, +41.3] |
| days 9–16 | 84.9 [82.2, 87.0] | 81.4 [77.7, 85.2] | +17.2 [+11.7, +22.7] | +19.8 [+14.2, +24.2] |

| Rule without a satellite view, in heatwaves | Cells right | Brier skill over the season (%) |
| --- | --- | --- |
| normal for the season | 78.2% | |
| and one heatwave loss per sea | 80.5% | +11.3 [+8.9, +13.2] |
| and the refuge map | 80.7% | +11.9 [+8.7, +14.3] |

- Knowing that the water is in a heatwave does help a rule that sees nothing else: about 11% less error than the season alone. This was not one of the tests, and it needs the temperature of the days that are forecast.

## What this does not show

- **That refuges are not real.** They lost less in years the map had not seen (Part T). This page says that the forecast does not need to be told.
- **Anything about the deep network.** Its final test was run once and was not opened again.
