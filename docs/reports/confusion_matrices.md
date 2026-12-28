# Confusion matrices

Generated 2026-12-28 by `picopast confusion`. Rules: `docs/accuracy_preregistration.md`, Part D (written before any of these was computed). They describe results that already have their own tests; none decides anything new.

**In short**

- The zone forecast is right 88% [87–89%] of the time 8 days ahead and 86% [85–87%] at 16 days. It finds hospitable and not hospitable water about equally well (88% and 89% at 8 days), so the score does not come from favouring one answer.
- The record puts 88% [86–89%] of pixels on the right side of the middle in six months it never saw.
- Against cells counted on ships in 1993–2005, most of them in the Arabian Sea, 71% [62–77%] of stations fall on the right side. That is clearly weaker than satellite against satellite.
- Against counts of 2015–2019 in the east of our box it is 47% [37–58%], no better than guessing (50%). See `ship_checks_new.md`.
- Learned in our two seas and tried elsewhere, the colour rule puts 85% [76–92%] of the stations in the Pacific and 68% [63–72%] of the stations in the South China Sea on the right side. Plain chlorophyll gets 79% and 62%.
- The energy-stress model looks 94% right and is useless: it says "not bad" almost every time and finds 0% of the bad cases. This is why a share right is never shown alone here. The model had already failed its own test and no claim rests on it.

![Main matrices](figures/confusion_main.png)

Each row adds up to 100%: of the cases that were truly "hospitable", how many were called so? Dark on the diagonal is good. The small number is how many cases stand behind the share.

## How to read the scores

| Score | Meaning |
| --- | --- |
| Share right | right answers out of all |
| Balanced share right | the average of "yes found" and "no found"; 50% is guessing |
| Commoner answer always | share right if one always gave the more frequent answer; the least a useful guess must beat |
| Yes found, No found | of the true yes (or no) cases, how many were called so (recall, specificity) |
| Yes that was true | of everything called yes, how much really was (precision) |
| F1 | one number for "yes found" and "yes that was true" together |
| Matthews' correlation | 0 is guessing, 1 is perfect; hard to fool with a frequent answer |

Intervals are 95%, from redrawing whole blocks (64-day blocks, 2° squares, cruises, storms), because neighbouring cells and days are not separate evidence. "n/a": the model never gave that answer.

## Forecast of the hospitable zone, 2020–2026

Truth: what the satellite showed when the time came. The model was trained on 2012–2019 only.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Forecast, 8 days ahead | 1,677,322 | 88% [87–89%] | 88% [87–89%] | 52% | 88% | 89% | 88% | 0.88 | 0.76 |
| Forecast, 16 days ahead | 1,677,322 | 86% [85–87%] | 86% [84–87%] | 52% | 85% | 86% | 85% | 0.85 | 0.72 |

Against simpler guesses on the same cases (share right):

| Result | Ours | The season alone | Same as last seen |
| --- | --- | --- | --- |
| Forecast, 8 days ahead | 88.2% | 83.1% | 85.3% |
| Forecast, 16 days ahead | 86.0% | 83.1% | 80.6% |

In detail:

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8 days ahead: Arabian Sea | 992,792 | 91% [90–92%] | 91% [90–92%] | 50% | 91% | 91% | 91% | 0.91 | 0.82 |
| 8 days ahead: Bay of Bengal | 684,530 | 84% [83–85%] | 84% [83–85%] | 54% | 83% | 85% | 82% | 0.83 | 0.68 |
| 8 days ahead: winter | 435,915 | 89% [87–90%] | 84% [82–86%] | 71% | 94% | 75% | 90% | 0.92 | 0.72 |
| 8 days ahead: pre-monsoon | 545,687 | 91% [90–93%] | 85% [82–86%] | 80% | 74% | 96% | 81% | 0.77 | 0.72 |
| 8 days ahead: SW monsoon | 104,715 | 82% [81–84%] | 82% [81–84%] | 54% | 82% | 83% | 85% | 0.83 | 0.65 |
| 8 days ahead: post-monsoon | 591,005 | 86% [85–87%] | 86% [85–87%] | 57% | 88% | 84% | 88% | 0.88 | 0.72 |
| 8 days ahead: in heatwave water | 427,815 | 88% [86–89%] | 87% [86–88%] | 65% | 87% | 88% | 79% | 0.83 | 0.73 |
| 8 days ahead: within 32 days and 300 km of a cyclone | 45,894 | 83% [81–86%] | 82% [79–85%] | 59% | 89% | 75% | 84% | 0.86 | 0.65 |
| 16 days ahead: Arabian Sea | 992,792 | 89% [87–90%] | 89% [87–90%] | 50% | 88% | 89% | 89% | 0.89 | 0.78 |
| 16 days ahead: Bay of Bengal | 684,530 | 82% [80–83%] | 82% [80–83%] | 54% | 81% | 82% | 80% | 0.80 | 0.63 |
| 16 days ahead: winter | 435,915 | 86% [85–88%] | 81% [79–83%] | 71% | 94% | 68% | 88% | 0.91 | 0.66 |
| 16 days ahead: pre-monsoon | 545,687 | 90% [88–91%] | 82% [80–84%] | 80% | 70% | 95% | 78% | 0.74 | 0.68 |
| 16 days ahead: SW monsoon | 104,715 | 79% [78–81%] | 80% [78–81%] | 54% | 79% | 80% | 82% | 0.81 | 0.59 |
| 16 days ahead: post-monsoon | 591,005 | 83% [82–85%] | 83% [82–84%] | 57% | 84% | 82% | 86% | 0.85 | 0.66 |
| 16 days ahead: in heatwave water | 427,815 | 85% [83–87%] | 85% [83–86%] | 65% | 86% | 84% | 74% | 0.80 | 0.68 |
| 16 days ahead: within 32 days and 300 km of a cyclone | 45,894 | 80% [78–83%] | 79% [76–82%] | 59% | 86% | 72% | 82% | 0.84 | 0.59 |

| Result | Ours | The season alone | Same as last seen |
| --- | --- | --- | --- |
| 8 days ahead: Arabian Sea | 91.0% | 86.3% | 88.5% |
| 8 days ahead: Bay of Bengal | 84.1% | 78.4% | 80.5% |
| 8 days ahead: winter | 88.6% | 82.5% | 87.0% |
| 8 days ahead: pre-monsoon | 91.3% | 88.0% | 87.5% |
| 8 days ahead: SW monsoon | 82.3% | 75.5% | 78.2% |
| 8 days ahead: post-monsoon | 86.0% | 80.2% | 83.1% |
| 8 days ahead: in heatwave water | 87.6% | 80.4% | 85.3% |
| 8 days ahead: within 32 days and 300 km of a cyclone | 83.3% | 79.4% | 78.6% |
| 16 days ahead: Arabian Sea | 88.8% | 86.3% | 83.8% |
| 16 days ahead: Bay of Bengal | 81.8% | 78.4% | 75.9% |
| 16 days ahead: winter | 86.3% | 82.5% | 83.1% |
| 16 days ahead: pre-monsoon | 90.0% | 88.0% | 82.1% |
| 16 days ahead: SW monsoon | 79.4% | 75.5% | 74.7% |
| 16 days ahead: post-monsoon | 83.1% | 80.2% | 78.4% |
| 16 days ahead: in heatwave water | 84.7% | 80.4% | 80.0% |
| 16 days ahead: within 32 days and 300 km of a cyclone | 80.2% | 79.4% | 73.1% |

## The record against PACE

Truth: our PACE estimate, which is a model and not a count. "Yes" is above the middle of the training data. *Synechococcus* and *Prochlorococcus* are exploratory.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Record, picoeukaryotes: six months it never saw | 200,000 | 88% [86–89%] | 86% [84–88%] | 68% | 82% | 91% | 81% | 0.82 | 0.73 |
| Record, picoeukaryotes: places it never saw | 1,150,000 | 88% [87–89%] | 88% [87–89%] | 50% | 87% | 89% | 89% | 0.88 | 0.76 |
| Record, Synechococcus (exploratory): six months it never saw | 200,000 | 68% [65–71%] | 64% [61–68%] | 58% | 40% | 88% | 71% | 0.51 | 0.33 |
| Record, Synechococcus (exploratory): places it never saw | 1,150,000 | 75% [74–76%] | 75% [74–76%] | 50% | 69% | 81% | 78% | 0.74 | 0.51 |
| Record, Prochlorococcus (exploratory): six months it never saw | 200,000 | 79% [76–83%] | 78% [75–81%] | 60% | 70% | 85% | 76% | 0.73 | 0.57 |
| Record, Prochlorococcus (exploratory): places it never saw | 1,150,000 | 81% [80–81%] | 81% [80–81%] | 50% | 81% | 81% | 81% | 0.81 | 0.61 |

Against simpler guesses on the same cases (share right):

| Result | Ours | The season alone |
| --- | --- | --- |
| Record, picoeukaryotes: six months it never saw | 88.0% | 79.7% |
| Record, picoeukaryotes: places it never saw | 88.2% | 80.7% |
| Record, Synechococcus (exploratory): six months it never saw | 67.9% | 63.4% |
| Record, Synechococcus (exploratory): places it never saw | 75.1% | 69.2% |
| Record, Prochlorococcus (exploratory): six months it never saw | 79.3% | 69.0% |
| Record, Prochlorococcus (exploratory): places it never saw | 80.7% | 72.2% |

In detail:

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Arabian Sea: six months it never saw | 124,978 | 88% [86–91%] | 88% [84–91%] | 64% | 86% | 90% | 83% | 0.84 | 0.75 |
| Bay of Bengal: six months it never saw | 75,022 | 87% [85–90%] | 83% [82–84%] | 74% | 74% | 92% | 76% | 0.75 | 0.66 |
| Arabian Sea: places it never saw | 711,236 | 91% [90–92%] | 91% [90–91%] | 56% | 91% | 90% | 92% | 0.92 | 0.81 |
| Bay of Bengal: places it never saw | 438,764 | 84% [83–86%] | 83% [82–84%] | 59% | 78% | 88% | 82% | 0.80 | 0.67 |

| Result | Ours | The season alone |
| --- | --- | --- |
| Arabian Sea: six months it never saw | 88.5% | 80.9% |
| Bay of Bengal: six months it never saw | 87.1% | 77.7% |
| Arabian Sea: places it never saw | 90.7% | 83.9% |
| Bay of Bengal: places it never saw | 84.2% | 75.5% |

### In thirds: low, middle, high

![Thirds](figures/confusion_thirds.png)

| Group | Test | Same third | One third off | Opposite third |
| --- | --- | --- | --- | --- |
| picoeukaryotes | unseen months | 77% | 22% | 0.3% |
| picoeukaryotes | unseen places | 79% | 21% | 0.3% |
| Synechococcus (exploratory) | unseen months | 53% | 41% | 5.6% |
| Synechococcus (exploratory) | unseen places | 60% | 36% | 4.0% |
| Prochlorococcus (exploratory) | unseen months | 63% | 34% | 3.4% |
| Prochlorococcus (exploratory) | unseen places | 66% | 31% | 3.0% |

Guessing would give 33% in the same third and 22% in the opposite one.

## Against cells counted on ships

The only truth here that is a measurement of the cells themselves.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ship counts of 1993–2005, picoeukaryotes | 181 | 71% [62–77%] | 71% [60–76%] | 50% | 71% | 71% | 71% | 0.71 | 0.43 |
| Ship counts of 1993–2005, Synechococcus (exploratory) | 197 | 55% [40–67%] | 55% [39–67%] | 50% | 55% | 56% | 55% | 0.55 | 0.11 |
| Ship counts of 1993–2005, Prochlorococcus (exploratory) | 179 | 53% [35–63%] | 53% [36–63%] | 50% | 52% | 53% | 52% | 0.52 | 0.05 |
| Five SeaFlow cruises, 2025–2026, picoeukaryotes | 2,609 | 78% [34–81%] | 78% [34–81%] | 50% | 78% | 78% | 78% | 0.78 | 0.56 |
| Record in 2015–2019, picoeukaryotes | 76 | 47% [37–58%] | 47% [37–58%] | 55% | 44% | 50% | 42% | 0.43 | -0.06 |
| Five SeaFlow cruises, 2025–2026, Synechococcus (exploratory) | 2,603 | 81% [38–84%] | 81% [38–84%] | 50% | 81% | 81% | 81% | 0.81 | 0.62 |
| Record in 2015–2019, Synechococcus (exploratory) | 76 | 61% [50–71%] | 60% [50–71%] | 53% | 58% | 62% | 58% | 0.58 | 0.21 |
| Five SeaFlow cruises, 2025–2026, Prochlorococcus (exploratory) | 2,609 | 62% [20–64%] | 62% [20–64%] | 50% | 62% | 62% | 62% | 0.62 | 0.23 |
| Record in 2015–2019, Prochlorococcus (exploratory) | 76 | 66% [55–76%] | 66% [55–76%] | 53% | 64% | 68% | 64% | 0.64 | 0.31 |
| Tara Pacific, 2016–2018, picoeukaryotes | 78 | 85% [76–92%] | 85% [75–91%] | 50% | 85% | 85% | 85% | 0.85 | 0.69 |
| Tara Pacific, 2016–2018, Synechococcus (exploratory) | 78 | 67% [55–78%] | 67% [55–78%] | 50% | 67% | 67% | 67% | 0.67 | 0.33 |
| Tara Pacific, 2016–2018, Prochlorococcus (exploratory) | 65 | 75% [60–91%] | 75% [57–90%] | 51% | 75% | 76% | 75% | 0.75 | 0.51 |
| South China Sea, 2006–2012, picoeukaryotes | 336 | 68% [63–72%] | 68% [63–72%] | 51% | 67% | 68% | 67% | 0.67 | 0.36 |
| South China Sea, 2006–2012, Synechococcus (exploratory) | 336 | 54% [49–58%] | 54% [49–58%] | 51% | 53% | 54% | 53% | 0.53 | 0.07 |
| South China Sea, 2006–2012, Prochlorococcus (exploratory) | 323 | 54% [49–59%] | 54% [49–59%] | 50% | 54% | 55% | 54% | 0.54 | 0.08 |
| Older ship counts in their own week, 2000–2005, picoeukaryotes | 40 | 75% [73–81%] | 75% [63–78%] | 52% | 74% | 76% | 74% | 0.74 | 0.50 |

*Two decades apart: this tests places and seasons, not days.*

*Five SeaFlow cruises: four in the Pacific and one in the Bay of Bengal, high or low against the middle station-day of the same cruise.*

*2015–2019: four cruises, high or low against the middle station of the same cruise.*

*Tara Pacific is a voyage through another ocean: it tests the colour rule, not our maps.*

*South China Sea: seven cruises before PACE, high or low against the middle station of the same cruise. It tests the colour rule, not our maps.*

*2000–2005: the counts of check C from OC-CCI's years, high or low against the middle station of the same month.*

Against simpler guesses on the same cases (share right):

| Result | Ours | Chlorophyll alone |
| --- | --- | --- |
| Tara Pacific, 2016–2018, picoeukaryotes | 84.6% | 79.5% |
| Tara Pacific, 2016–2018, Synechococcus (exploratory) | 66.7% | 84.6% |
| Tara Pacific, 2016–2018, Prochlorococcus (exploratory) | 75.4% | 75.4% |
| South China Sea, 2006–2012, picoeukaryotes | 67.9% | 61.9% |
| South China Sea, 2006–2012, Synechococcus (exploratory) | 53.6% | 65.5% |
| South China Sea, 2006–2012, Prochlorococcus (exploratory) | 54.2% | 38.1% |
| Older ship counts in their own week, 2000–2005, picoeukaryotes | 75.0% | 77.5% |

## The index against floats in the water

Truth: chlorophyll measured by drifting floats, 0–20 m deep. It checks the direction, not the group. See `floats.md`.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Index against floats in the water, values | 5,250 | 80% [77–83%] | 80% [77–83%] | 50% | 79% | 81% | 80% | 0.80 | 0.60 |
| Index against floats in the water, departures from normal | 5,250 | 65% [62–67%] | 65% [62–67%] | 50% | 64% | 65% | 65% | 0.64 | 0.29 |

*Floats measure chlorophyll, not picoeukaryotes: this checks the direction, not the group.*

Against simpler guesses on the same cases (share right):

| Result | Ours | Satellite chlorophyll |
| --- | --- | --- |
| Index against floats in the water, values | 80.0% | 77.8% |
| Index against floats in the water, departures from normal | 64.6% | 62.3% |

## Two satellites, and the index against chlorophyll

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Two satellites, 2018–2026 | 2,008,215 | 94% [94–95%] | 94% [94–95%] | 51% | 95% | 94% | 94% | 0.94 | 0.89 |
| Index and chlorophyll, both seas | 3,854,137 | 90% [89–90%] | 90% [89–90%] | 51% | 86% | 93% | 93% | 0.89 | 0.79 |
| Index and chlorophyll, Arabian Sea | 2,277,024 | 92% [91–92%] | 92% [91–92%] | 50% | 87% | 97% | 96% | 0.91 | 0.84 |
| Index and chlorophyll, Bay of Bengal | 1,577,113 | 86% [86–87%] | 86% [86–87%] | 52% | 84% | 89% | 87% | 0.85 | 0.73 |

*Both records use sea temperature here, because NOAA-20's was built that way.*

*Neither is the truth. A low share means the index says something chlorophyll does not.*

## Our heatwave flags against NOAA's

Taken as the truth: the heatwave maps of NOAA's Coral Reef Watch. They are another team's answer, not a measurement. See `other_products.md`.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Our heatwave flags against NOAA's, 2012–2026 | 58,931,768 | 87% [85–89%] | 77% [73–80%] | 77% | 59% | 95% | 78% | 0.67 | 0.60 |
| Our heatwave flags against NOAA's: Arabian Sea | 35,720,832 | 89% [87–91%] | 80% [76–82%] | 79% | 65% | 95% | 78% | 0.71 | 0.64 |
| Our heatwave flags against NOAA's: Bay of Bengal | 23,210,936 | 84% [82–87%] | 73% [70–77%] | 75% | 51% | 96% | 80% | 0.62 | 0.55 |

*Two sea-temperature products, two codes and two normals (ours 1991–2020, NOAA's 1985–2012).*

## Other seas

Truth: our PACE estimate in that sea. See `other_seas.md`.

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Arabian Sea: the model as it is | 570,000 | 92% [91–93%] | 92% [91–93%] | 51% | 94% | 91% | 91% | 0.92 | 0.84 |
| Bay of Bengal: the model as it is | 570,000 | 81% [79–83%] | 81% [79–83%] | 50% | 82% | 81% | 81% | 0.81 | 0.62 |
| South China Sea: the model as it is | 570,000 | 81% [79–83%] | 81% [79–83%] | 50% | 81% | 81% | 81% | 0.81 | 0.62 |

*The South China Sea was never in this model's training.*

Against simpler guesses on the same cases (share right):

| Result | Ours | The season alone |
| --- | --- | --- |
| Arabian Sea: the model as it is | 92.2% | 84.5% |
| Bay of Bengal: the model as it is | 81.2% | 72.1% |
| South China Sea: the model as it is | 81.1% | 74.3% |

In detail:

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Arabian Sea teaches Bay of Bengal | 570,000 | 81% [79–83%] | 81% [79–83%] | 50% | 81% | 81% | 81% | 0.81 | 0.62 |
| Arabian Sea teaches South China Sea | 570,000 | 81% [79–83%] | 81% [79–83%] | 50% | 81% | 81% | 81% | 0.81 | 0.62 |
| Bay of Bengal teaches Arabian Sea | 570,000 | 92% [90–93%] | 92% [90–93%] | 51% | 92% | 91% | 91% | 0.92 | 0.83 |
| Bay of Bengal teaches South China Sea | 570,000 | 81% [80–83%] | 81% [80–83%] | 50% | 82% | 80% | 80% | 0.81 | 0.63 |
| South China Sea teaches Arabian Sea | 570,000 | 91% [90–93%] | 91% [90–92%] | 51% | 92% | 91% | 91% | 0.92 | 0.83 |
| South China Sea teaches Bay of Bengal | 570,000 | 81% [79–83%] | 81% [79–82%] | 50% | 81% | 81% | 81% | 0.81 | 0.62 |

| Result | Ours | The season alone |
| --- | --- | --- |
| Arabian Sea teaches Bay of Bengal | 81.0% | 72.1% |
| Arabian Sea teaches South China Sea | 81.1% | 74.3% |
| Bay of Bengal teaches Arabian Sea | 91.6% | 84.5% |
| Bay of Bengal teaches South China Sea | 81.3% | 74.3% |
| South China Sea teaches Arabian Sea | 91.4% | 84.5% |
| South China Sea teaches Bay of Bengal | 80.8% | 72.1% |

## Forecast one to three months ahead

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Whole box, 1 month ahead | 105 | 69% [58–78%] | 69% [58–78%] | 57% | 69% | 68% | 62% | 0.65 | 0.37 |
| Whole box, 2 months ahead | 105 | 64% [52–74%] | 64% [52–74%] | 57% | 64% | 63% | 57% | 0.60 | 0.28 |
| Whole box, 3 months ahead | 105 | 59% [50–69%] | 61% [52–69%] | 57% | 71% | 50% | 52% | 0.60 | 0.21 |

*This forecast failed its own test on the last twelve months and is not used.*

Against simpler guesses on the same cases (share right):

| Result | Ours | Same as this month |
| --- | --- | --- |
| Whole box, 1 month ahead | 68.6% | 72.4% |
| Whole box, 2 months ahead | 63.8% | 61.9% |
| Whole box, 3 months ahead | 59.0% | 56.2% |

## Energy-stress model

| Result | Cases | Share right | Balanced | Commoner answer always | Yes found | No found | Yes that was true | F1 | Matthews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Energy-stress model, each storm left out | 560 | 94% [90–98%] | 49% [48–50%] | 96% | 0% | 98% | 0% | 0.00 | -0.03 |
| Energy-stress model, storms of 2020–2026 | 163 | 87% [76–96%] | 50% [50–50%] | 87% | 0% | 100% | n/a | 0.00 | n/a |

*This model failed its own test and is not used for any claim. The regime is a hypothesis about food supply and demand, not a measured effect on animals.*

Against simpler guesses on the same cases (share right):

| Result | Ours | Same as before the storm |
| --- | --- | --- |
| Energy-stress model, each storm left out | 94.1% | 72.0% |
| Energy-stress model, storms of 2020–2026 | 87.1% | 54.0% |
