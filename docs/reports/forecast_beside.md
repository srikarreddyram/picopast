# The deep network's live forecast beside the published one

Generated 2027-01-02 by `picopast forecast-beside`. Rules: `docs/habitat_preregistration.md`, Part C8, committed before the networks' final test was run.

The U-Net won its one test on past years (`forecast_deep.md`). A test on past years can be run only once, so the two meet again on days that had not happened yet: from the same data, for the same days, both stored on GitHub before days 9 to 16 begin. The published forecast stays the forecast of this project (`forecast_now.md`).

## Can NOAA-20 feed the networks?

They learned from Suomi NPP, which was switched off in November 2026. So they were fed with NOAA-20's index for every period from January 2020 to September 2026, with Suomi NPP as the truth. The published history model was fed in the same way.

| Days ahead | Forecast | Cells right | Brier score | Network's Brier skill over it |
| --- | --- | --- | --- | --- |
| 1 to 8 | deep network | 88.6% [87.5, 89.5] | 0.0805 |  |
| 1 to 8 | published forecast | 88.2% [87.1, 89.2] | 0.0838 | +0.039 [+0.025, +0.057] |
| 1 to 8 | the season | 83.1% [81.3, 84.7] | 0.1190 | +0.323 [+0.286, +0.365] |
| 1 to 8 | last state seen | 85.3% [84.3, 86.3] | 0.1456 | +0.447 [+0.428, +0.466] |
| 9 to 16 | deep network | 86.6% [85.3, 87.7] | 0.0948 |  |
| 9 to 16 | published forecast | 85.9% [84.5, 87.2] | 0.0994 | +0.046 [+0.028, +0.070] |
| 9 to 16 | the season | 83.1% [81.3, 84.7] | 0.1190 | +0.203 [+0.167, +0.245] |
| 9 to 16 | last state seen | 80.6% [79.3, 81.7] | 0.1930 | +0.509 [+0.478, +0.539] |

**It can.** The networks beat the season and the last state seen on both scores, at both leads. 1,677,322 and 1,677,322 cells in 310 periods; intervals from 2,000 redraws of blocks of eight periods.

## The months after the study

No network has seen the 11 periods from 2026-09-30 to 2026-12-26. They were forecast afterwards from the periods before them, and NOAA-20 is also the truth. No verdict: they are few.

| Days ahead | Cells | Right: network | published | season | last state seen | Brier: network | published | season | Lower Brier score than the published model |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 to 8 | 82,578 | 86.4% | 86.0% | 81.3% | 82.2% | 0.0959 | 0.1002 | 0.1319 | in 7 of 11 periods |
| 9 to 16 | 82,578 | 84.3% | 83.4% | 81.3% | 75.7% | 0.1088 | 0.1159 | 0.1319 | in 10 of 11 periods |

## The forecasts

| Days | Days ahead | Written (UTC) | Before they began? | Network right | Published right | Season right | Brier: network | Brier: published |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 to 2026-12-31 | 1 to 8 | 2026-12-29 17:14 | no | 88.1% | 87.8% | 85.9% | 0.0846 | 0.0842 |
| 2027-01-01 to 2027-01-08 | 1 to 8 | 2027-01-02 04:11 | no | not seen yet |  |  |  |  |
| 2027-01-01 to 2027-01-08 | 9 to 16 | 2026-12-29 17:14 | yes | not seen yet |  |  |  |  |
| 2027-01-09 to 2027-01-16 | 9 to 16 | 2027-01-02 04:11 | yes | not seen yet |  |  |  |  |

## The one comparison

Days 9 to 16 of 20 periods, 2027-01-01 to 2027-06-09. Stored so far: 2; seen by the satellite: 0.

There is no verdict before the last of these days has been seen, and none with fewer than 12 scored periods.
