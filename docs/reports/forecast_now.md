# Hospitable water in the coming days

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2027-01-02 by `picopast forecast-now`. Rules: `docs/habitat_preregistration.md`, Part C, committed before any number here existed.

**In short**

- **9 to 16 January 2027:** the forecast expects 76% of the study waters in the Arabian Sea and 72% in the Bay of Bengal to be hospitable. Normal for these days: 80% and 78%.
- **It was written down first.** Made on 2 January 2027 from satellite data up to 31 December 2026. It is stored in `results/forecasts/` and never changed; when the satellite has seen the days, its score appears below, whatever it is.
- **It runs on another satellite.** Suomi NPP, which made our record, was switched off on 2 November 2026. NOAA-20 stands in. On 2020–2026 it can: 88% (the next 8 days) and 86% (days 9 to 16) of cells right, against 83% for the season alone.
- **It held after the study ended.** For the 12 periods from 30 September to 31 December 2026, which no model had seen, it called 86% (the next 8 days) and 84% (days 9 to 16) of cells right; the season alone 82%.

![Forecast](figures/forecast_now.png)

Left: the forecast chance that the water is hospitable. Right: what is normal for the same days. Blue: likely hospitable. Orange: likely not. White: no view, or outside the study waters.

## Every forecast we have made

| Made on | Data up to | For | Ahead | Arabian Sea, forecast (normal) | Bay of Bengal, forecast (normal) | Score |
| --- | --- | --- | --- | --- | --- | --- |
| 2 Jan 2027 | 31 Dec 2026 | 9 to 16 January 2027 | days 9 to 16 | 76% (80%) | 72% (78%) | not seen yet |
| 2 Jan 2027 | 31 Dec 2026 | 1 to 8 January 2027, already running when it was made | the next 8 days | 76% (79%) | 70% (73%) | not seen yet |
| 28 Dec 2026 | 26 Dec 2026 | 1 to 8 January 2027 | days 9 to 16 | 76% (79%) | 73% (73%) | not seen yet |
| 28 Dec 2026 | 26 Dec 2026 | 27 to 31 December 2026, already running when it was made | the next 8 days | 73% (78%) | 65% (69%) | 88% right of 7,149 cells (season 86%) |

The percentages are the share of the study waters expected to be hospitable (the mean chance over all cells), and in brackets the share that is normal for these days. A cell counts as called hospitable when its chance is 50% or more; the score is the share of cells called right.

## The live series

One forecast is made from every 8-day period until 24 May 2027 (rules: Part C7). What counts are the forecasts for days 9 to 16, because they are written down before their days begin: 20 periods from 1 January to 9 June 2027. So far 2 are written down and none is scored.

Whether the forecast holds is decided once, when the last of these periods has been seen.

The deep network of `forecast_deep.md` forecasts the same days beside this one, under a rule of its own: `forecast_beside.md`.

## Can NOAA-20 stand in for Suomi NPP?

The recent state comes from NOAA-20, the truth from Suomi NPP. Target periods from January 2020 to September 2026, 310 of them.

| Ahead | Cells | Right, NOAA-20 | Right, Suomi NPP | Right, season | Right, persistence | More right than the season (points) | Brier skill over the season | Over persistence | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| the next 8 days | 1,677,322 | 88.2% [87.1, 89.2] | 88.1% [87.0, 89.1] | 83.1% [81.3, 84.7] | 85.3% [84.3, 86.3] | +5.1 [+4.3, +6.0] | +0.30 [+0.26, +0.33] | +0.42 [+0.40, +0.45] | **it can** |
| days 9 to 16 | 1,677,322 | 85.9% [84.5, 87.2] | 85.9% [84.5, 87.2] | 83.1% [81.3, 84.7] | 80.6% [79.3, 81.7] | +2.9 [+2.3, +3.5] | +0.16 [+0.14, +0.19] | +0.48 [+0.45, +0.52] | **it can** |

NOAA-20 minus Suomi NPP, in points of cells called right: +0.1 [−0.1, +0.2] (the next 8 days) and 0.0 [−0.1, +0.1] (days 9 to 16).

## Are NASA's quick files good enough?

NASA publishes a file within a day or two and replaces it about five weeks later with the standard one. For the 7 periods that have both (30 September to 24 November 2026), 96.4% of 49,905 cells get the same call. We had asked for 95%: **good enough**. The index differs by +0.048 SD on average.

## The months after the study

Our record ends on 29 September 2026. Every 8-day period since then was forecast from the periods before it and compared with what NOAA-20 then saw. No verdict: the periods are few, and the truth comes from the same satellite as the input.

| Days | Cells seen | Right, made the day before | Right, made 8 days before | Season | Persistence |
| --- | --- | --- | --- | --- | --- |
| 30 September to 7 October 2026 | 8,070 | 82% | 80% | 76% | 73% |
| 8 to 15 October 2026 | 6,133 | 86% | 75% | 75% | 84% |
| 16 to 23 October 2026 | 6,552 | 85% | 83% | 75% | 82% |
| 24 to 31 October 2026 | 6,399 | 78% | 77% | 74% | 71% |
| 1 to 8 November 2026 | 8,762 | 85% | 84% | 77% | 85% |
| 9 to 16 November 2026 | 7,356 | 86% | 82% | 79% | 85% |
| 17 to 24 November 2026 | 7,910 | 84% | 83% | 83% | 82% |
| 25 November to 2 December 2026 | 8,231 | 89% | 87% | 88% | 79% |
| 3 to 10 December 2026 | 7,857 | 88% | 86% | 87% | 87% |
| 11 to 18 December 2026 | 8,132 | 90% | 88% | 87% | 89% |
| 19 to 26 December 2026 | 7,176 | 91% | 90% | 90% | 86% |
| 27 to 31 December 2026 | 7,149 | 88% | 88% | 86% | 88% |
| **All** | 89,727 | **86.1%** | **83.8%** | 81.7% | 82.7% |

Brier score (0 is perfect): 0.099 and 0.114, against 0.129 for the season.

## How it is made

1. NOAA-20's 8-day colour and sunlight files, cut to our box.
2. The picoeukaryote index without sea temperature, from a model trained on NOAA-20 and PACE, on Suomi NPP's scale.
3. The two published forecast models of `habitat_forecast.md`, unchanged. They read the last four periods, the season and the place.
4. Hospitable means the same as everywhere here: above the sea's 2012–2019 median.

A background job on the project's Mac renews this page and puts it on GitHub (`scripts/forecast_job.sh status` says what it did last). By hand, after a `git pull`: `picopast forecast-now --fetch`; it scores the forecasts and leaves the next one to the job.

## Limits

- It forecasts a satellite index of one phytoplankton group. It says nothing about fish, catches or cell counts, and it is not a warning service.
- The index was checked against ship counts in the Arabian Sea (1993–2005). Counts from the east (2015–2019) did not support it.
- It does not know which cyclones will come. It is weakest after one.
- The first days of a forecast have often begun before the satellite files of the period before are out.
