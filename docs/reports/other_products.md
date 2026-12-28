# Other teams' maps beside ours

Generated 2026-12-28 by `picopast other-products`. Rules: `docs/accuracy_preregistration.md`, Parts J and K, committed before either was put beside our index.

Two other teams publish maps that touch our story: plankton groups, and heatwaves. Both can show us wrong.

**In short**

- **Plankton maps of the Copernicus Marine Service, at the ship stations.** Our index ranks the counted picoeukaryotes **better** in the South China Sea, **worse** in the east of our own box, with **no clear difference** in our two seas in 2000–2005 and in the Pacific.
- **NOAA's heatwave maps and ours give the same answer for 87.0% [84.9–89.2%] of all cells and days.** Of NOAA's heatwave days our flags find 59% [51–65%]; of ours, 78% [71–84%] are heatwave days on NOAA's map.
- **The story with NOAA's heatwaves: the heatwave side holds.** Heatwaves −15.3 [−17.2, −12.4] points (ours −15.1 [−17.4, −12.1]); cyclones give back 11% [4, 23] (ours 15% [5, 32]).
- **Reach:** 23.3% [16.6, 30.8] of the study waters are in a heatwave on an average day by NOAA's maps, 17.8% [12.3, 24.5] by ours.

## 1. Plankton maps of the Copernicus Marine Service

Copernicus publishes daily maps of plankton groups for all seas from 1997 on, made by another team with another method (Xi et al., 2021). **Why not simply use them?** Two of their maps come close to ours: GREEN, the chlorophyll in green algae, and PICO, the chlorophyll in all cells below 2 micrometres. At the stations where ships counted cells, all three are ranked against the counts, on the same stations and weeks.

![Ship stations](figures/other_groups.png)

| Ship check | Stations | Our index, ρ | GREEN, ρ | PICO, ρ | Ours minus GREEN | Ours minus PICO | Our index is |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Our two seas, 2015–2019 (four cruises) | 75 of 76 | −0.06 [−0.28, +0.20] | +0.27 [+0.03, +0.49] | +0.36 [+0.14, +0.55] | −0.33 [−0.59, −0.04] | −0.43 [−0.67, −0.13] | **worse** |
| Arabian Sea, 2021 (SK374) | 4: too few |  |  |  |  |  |  |
| Our two seas, 2000–2005 (own week) | 20 of 40 | +0.47 [+0.28, +0.67] | +0.29 [+0.01, +0.58] | +0.44 [+0.15, +0.76] | +0.18 [−0.15, +0.50] | +0.03 [−0.18, +0.13] | **no clear difference** |
| South China Sea, 2006–2012 | 255 of 336 | +0.44 [+0.33, +0.52] | +0.30 [+0.16, +0.42] | +0.24 [+0.08, +0.39] | +0.14 [+0.04, +0.23] | +0.20 [+0.06, +0.32] | **better** |
| Tara Pacific, 2016–2018 | 59 of 78 | +0.80 [+0.60, +0.87] | +0.76 [+0.41, +0.87] | +0.48 [+0.03, +0.69] | +0.03 [−0.09, +0.30] | +0.32 [+0.07, +0.72] | **no clear difference** |

- *Better* needs an interval above 0 against both maps, *worse* one below 0 against either.
- **In the east of our box their maps rank the stations and ours does not.** That is the clear spring water where our index failed its ship check already. Anyone who works on that water should look at their maps first.
- *Why?* Looked at afterwards, without an answer. Sea temperature, which their method uses, does not rank these stations by itself (ρ = +0.02 [−0.22, +0.25]). An index learned from more satellites, as theirs is, fails like ours (ρ = −0.17 [−0.40, +0.10], 54 stations).
- **Why the story does not use their maps:** sea temperature is an input of their method. A heatwave would change the map by construction, so the map cannot tell what the heatwave did to the plankton. Our index for the story is made without sea temperature.

## 2. NOAA's heatwave maps

Our heatwave flags come from our own code, NOAA's OISST temperatures and the normal of 1991–2020. NOAA's Coral Reef Watch publishes heatwave maps made by another team from another temperature product (CoralTemp v3.1, 5 km) with the normal of 1985–2012. A cell is hot on their map if at least half of its water pixels are.

![Heatwaves](figures/other_heatwaves.png)

| Our flags against NOAA's map | Right | Of NOAA's heatwave days, found | Of our heatwave days, on NOAA's map too | True side of no heatwave, found | Cells and days |
| --- | --- | --- | --- | --- | --- |
| **Both seas, 2012–2026** | 87.0% [84.9–89.2%] | 59% [51–65%] | 78% [71–84%] | 95% [94–96%] | 58,931,768 |
| Arabian Sea | 88.7% [86.6–90.7%] | 65% [56–71%] | 78% [68–84%] | 95% [94–96%] | 35,720,832 |
| Bay of Bengal | 84.3% [81.9–87.1%] | 51% [43–59%] | 80% [74–84%] | 96% [94–97%] | 23,210,936 |

- 69% of the hot runs in their files last under five days, more than the 5% allowed by the rules, so the files leave out the rule of five days in a row. The same rule was applied to them as to ours.
- Days from 2011-11-01 to 2026-11-14; the matrix counts from 1 January 2012.
- An older normal makes the same water count as hot more often. NOAA's maps show 22.8% of all cells and days in a heatwave, ours 17.2%. That was expected and is no failure.

### The story's four tests with NOAA's heatwaves

Nothing else is changed: the same record, waters, storms and draws.

| Test | The story, our flags | With NOAA's flags |
| --- | --- | --- |
| Heatwave water against normal water (Q1), points | −15.1 [−17.4, −12.1] | −15.3 [−17.2, −12.4] |
| Cyclone over normal water (Q2), points | +18.0 [+11.9, +27.3] | +18.3 [+11.8, +24.0] |
| Cyclone over heatwave water (Q3), points | +19.0 [+9.2, +27.6] | +19.2 [+9.0, +26.6] |
| Share of the loss given back (Q4) | 15% [5, 32] | 11% [4, 23] |
| Reach of heatwaves, average day | 17.8% [12.3, 24.5] | 23.3% [16.6, 30.8] |
| Reach of cyclones, average day | 3.6% [2.7, 4.6] | 3.6% [2.7, 4.6] |
| Storms over normal / heatwave water | 45 / 23 | 41 / 25 |

- **The heatwave side holds:** the rule asks for a loss clear of 0 and a balance clearly below 1.
- Comparing water only inside one year: −13.9 [−15.9, −11.5] points.
- By sea, heatwave water against normal water: Arabian Sea −16.9 [−20.4, −11.9]; Bay of Bengal −14.3 [−16.8, −11.3].

| Year | In a heatwave, our flags | In a heatwave, NOAA's map | Same answer |
| --- | --- | --- | --- |
| 2012 | 3.2% | 7.6% | 93% |
| 2013 | 2.8% | 7.6% | 93% |
| 2014 | 4.6% | 7.3% | 93% |
| 2015 | 19.5% | 27.6% | 83% |
| 2016 | 21.0% | 25.5% | 85% |
| 2017 | 9.2% | 10.4% | 90% |
| 2018 | 9.5% | 10.4% | 90% |
| 2019 | 15.6% | 22.7% | 84% |
| 2020 | 20.2% | 26.6% | 84% |
| 2021 | 13.2% | 21.1% | 85% |
| 2022 | 12.4% | 14.0% | 90% |
| 2023 | 30.8% | 39.4% | 83% |
| 2024 | 46.9% | 57.8% | 80% |
| 2025 | 12.3% | 22.3% | 87% |
| 2026 | 36.1% | 42.3% | 86% |

## Data

Copernicus Marine Service, product OCEANCOLOUR_GLO_BGC_L3_MY_009_103 (https://doi.org/10.48670/moi-00280), read with a free account. Method: Xi et al. (2021), Journal of Geophysical Research: Oceans, https://doi.org/10.1029/2020JC017127. NOAA Coral Reef Watch, marine heatwave maps version 1.0.1 (https://coralreefwatch.noaa.gov/product/marine_heatwave/). `picopast other-products --fetch` downloads both again.
