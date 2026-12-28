# More satellites for the picoeukaryote index

Generated 2026-12-28 by `picopast new-inputs`. Rules: `docs/accuracy_preregistration.md`, Part B, committed before any of these comparisons was run.

**The question.** The index is learned from one satellite (Suomi NPP: five colours). Would another satellite, or the pixels next door, bring it closer to PACE's estimate?

**In short**

- **Yes, with 2 of the 5 candidates.** With OC-CCI, ESA's record of all colour satellites together, the error is 3.9% [3.6, 4.2] lower on places and 5.6% [4.6, 6.6] lower on times the model never saw. With all three additions at once, the error is 5.2% [4.9, 5.5] lower on places and 7.3% [6.0, 8.6] lower on times the model never saw.
- **In plain terms:** the present model puts 88.2% (places) and 87.9% (times) of the pixels on the right side of the middle value. The best candidate gets 88.9% and 88.9%. The season alone gets 80.7% and 79.4%.
- **A second VIIRS (NOAA-20) would help:** its error is 4.2% [3.9, 4.5] lower and 5.5% [4.7, 6.4] lower. It started in 2018, so it cannot serve a record from 2012. This was fixed beforehand; it is shown as information.

![Error with each added input](figures/new_inputs.png)

Dots: places the model never saw. Squares: times it never saw. A candidate must lie right of the dashed line in both.

## All candidates

| Model | Error on new places | lower by [95%] | Error on new times | lower by [95%] | Right side of the middle, places | times | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Present model (Suomi NPP) | 0.1336 | – | 0.1475 | – | 88.2% | 87.9% | in use |
| + neighbouring pixels | 0.1314 | +1.6% [+1.4, +1.9] | 0.1431 | +3.0% [+2.5, +3.6] | 88.5% | 88.4% | fails |
| + MODIS-Aqua | 0.1311 | +1.8% [+1.6, +2.0] | 0.1435 | +2.8% [+1.8, +3.7] | 88.5% | 88.3% | fails |
| + OC-CCI | 0.1283 | +3.9% [+3.6, +4.2] | 0.1393 | +5.6% [+4.6, +6.6] | 88.7% | 88.7% | **passes** |
| + all three | 0.1266 | +5.2% [+4.9, +5.5] | 0.1368 | +7.3% [+6.0, +8.6] | 88.9% | 88.9% | **passes** |
| OC-CCI in place of Suomi NPP | 0.1368 | −2.5% [−3.1, −1.8] | 0.1496 | −1.4% [−2.9, +0.3] | 87.9% | 87.8% | fails |
| + NOAA-20 | 0.1280 | +4.2% [+3.9, +4.5] | 0.1394 | +5.5% [+4.7, +6.4] | 88.8% | 88.6% | information only |

- Tested on the same 1,150,000 pixels in 115 periods of the PACE years. The error is the typical distance from PACE's estimate in log10.
- The truth here is PACE's estimate, a model and not a count. A lower error means closer to PACE.
- Sea temperature, storms, heatwaves, nutrients and maps of other weeks were left out on purpose: they would build the effects we test into the index.

Why the others fail:

- neighbouring pixels: less than 3% lower: 1.6% on places.
- MODIS-Aqua: less than 3% lower: 1.8% on places and 2.8% on times.
- OC-CCI in place of Suomi NPP: its error is 2.5% [1.8, 3.1] higher on places and 1.4% [−0.3, 2.9] higher on times.

## What each addition can see

| Added input | Periods on disk | Pixels with a value |
| --- | --- | --- |
| neighbouring pixels | 115 of 115 | 100% |
| MODIS-Aqua | 102 of 115 | 68% |
| OC-CCI | 115 of 115 | 98% |
| NOAA-20 | 115 of 115 | 90% |

MODIS-Aqua: NASA lists no 8-day files after the period that starts on 17 May 2026, so 13 periods have no Aqua input. They stay in the test. A record that leans on Aqua would lose it from June 2026 on.
