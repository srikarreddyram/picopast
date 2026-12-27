# Where will the water be hospitable next?

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-27 by `picopast habitat-forecast`. Rules: `docs/habitat_preregistration.md` (committed 27 December 2026, before any value here was computed).

Standing at the end of an 8-day period, the forecast gives every cell its chance of being hospitable to picoeukaryotes over the **next 8 days**, and over the 8 days after that (**days 9 to 16**). It learned from 2012–2019 and was scored once on 2020–2026: 1,677,322 cell-periods it had never seen.

## In short

- **It works.** 88% of cells are called right for the next 8 days and 86% for days 9 to 16. The rule "normal for the season" gets 83%. The rule "it stays as it was" gets 85% and 81%.
- **Its probabilities can be trusted.** What it calls a 70% chance happens about 70% of the time; the largest gap in any class is 3 points.
- **Today's ocean state does not help.** Adding heatwaves, cyclones and the mixed layer to recent history and season makes no detectable difference. That gate failed, so we make no such claim.
- **Tomorrow's would.** Told the ocean state of the target days, the forecast's error falls by 6% (next 8 days) and 9% (days 9 to 16). A real ocean forecast could supply part of that. Copernicus does not keep its past forecasts, so we save them daily from now on.
- **Cyclones are where it is weakest:** 83% right within 32 days and 300 km of one, against 89% in quiet water. A cyclone rewrites the zone, and nothing in the recent state announces it.

![Skill](figures/habitat_forecast_skill.png)

## The gates

| Gate | Next 8 days | Days 9 to 16 |
| --- | --- | --- |
| **F1** beats both simple rules on both scores | **passes** | **passes** |
| **F2** the ocean state adds skill over history and season | **fails** | **fails** |

By the pre-registered rule, the forecast is offered as recent state plus season.

## Scores

| The forecast against | Brier skill, next 8 days | Days 9 to 16 | More cells right, next 8 days (points) | Days 9 to 16 |
| --- | --- | --- | --- | --- |
| normal for the season (climatology) | +0.30 [+0.26, +0.33] | +0.16 [+0.13, +0.20] | +5.1 [+4.2, +6.1] | +2.9 [+2.2, +3.6] |
| it stays as it was (persistence) | +0.43 [+0.40, +0.45] | +0.48 [+0.44, +0.52] | +2.9 [+2.4, +3.4] | +5.4 [+4.4, +6.4] |
| the same model without ocean and cyclones | +0.00 [−0.00, +0.01] | −0.00 [−0.02, +0.01] | +0.1 [−0.0, +0.2] | +0.0 [−0.2, +0.3] |
| logistic regression | +0.02 [+0.00, +0.03] | +0.00 [−0.01, +0.01] | +0.1 [−0.0, +0.3] | −0.0 [−0.2, +0.1] |

- Brier skill of +0.30 means an error 30% smaller than the rule's. Intervals resample blocks of 64 days.
- A plain logistic regression does almost as well: the skill lies in the information, not in the method.
- Satellite maps arrive a few days late. Days 9 to 16 is therefore the realistic forecast; the next-8-days one assumes no delay.

## Where it does well and badly

| | Cells right, next 8 days | Days 9 to 16 | Brier skill over climatology, next 8 days | Days 9 to 16 |
| --- | --- | --- | --- | --- |
| in heatwaves | 87.6% [85.9, 89.4] | 84.7% [82.5, 86.8] | +0.37 [+0.31, +0.42] | +0.21 [+0.16, +0.25] |
| after cyclones | 83.3% [80.8, 85.6] | 80.2% [77.9, 82.7] | +0.19 [+0.15, +0.22] | +0.04 [−0.03, +0.11] |
| elsewhere | 88.5% [87.4, 89.5] | 86.5% [85.1, 87.8] | +0.27 [+0.24, +0.30] | +0.15 [+0.12, +0.18] |
| Arabian Sea | 91.0% [89.9, 92.1] | 88.8% [87.2, 90.2] | +0.35 [+0.30, +0.40] | +0.19 [+0.15, +0.23] |
| Bay of Bengal | 84.1% [82.7, 85.4] | 81.8% [80.2, 83.3] | +0.24 [+0.21, +0.28] | +0.14 [+0.11, +0.17] |

*After cyclones*: within 300 km and 32 days of a storm of 34 kt or more. *Elsewhere*: neither a heatwave nor a recent cyclone.

## What it looks like

![Example](figures/habitat_forecast_example.png)

8 November to 15 November 2024, chosen by rule: the middle score among the quarter of periods with the clearest skies (88% of 7,813 cells right).

## What it relies on

| Inputs | Next 8 days | Days 9 to 16 |
| --- | --- | --- |
| history | 19% | 13% |
| normal state | 59% | 59% |
| place and season | 14% | 19% |
| ocean state | 7% | 8% |
| cyclones | 1% | 1% |

Shares of the mean absolute SHAP value: what the model leans on, not what drives the sea.

## Limits

- It forecasts a satellite index zone, not catches, animals or cell counts.
- Scores cover cells the satellite could see. Forecasts under cloud are given but cannot be checked.
- Storm inputs are the final best tracks. A live forecast would use rougher ones.
- An earlier forecast in this project, of the monthly index 1–3 months ahead, failed its gate and stays failed. This one has a different target and much shorter leads.
