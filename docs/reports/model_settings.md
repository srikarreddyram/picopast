# Are the model settings right?

Generated 2026-12-28 by `picopast model-settings`. Rules: `docs/accuracy_preregistration.md`, Part E, committed before any of these comparisons was run.

**The question.** The settings of our models were set once and never tuned. Would other settings, or another kind of model, do better?

**In short**

- **The record's model.** 16 alternatives were compared inside the first 18 months of the PACE years. The best was **255 leaves**, with an average error 1.1% below that of the present settings.
- **Tested once on data kept aside:** 255 leaves against the present settings: error 2.8% [2.6, 3.0] lower on new places and 1.3% [0.9, 1.7] higher on the last six months. The rule asks for at least 1% in both with intervals clear of 0, so **the present settings stay**.
- **The forecast's model.** The best of those tried is **15 leaves**: its Brier score is 1.0% lower on average over both leads (years inside 2012–2019). The published forecast was scored once on 2020–2026 and is not replaced.

![Settings](figures/model_settings.png)

Each row is one alternative. Left of 0 means a lower error than the present settings.

## Every model in the project

| Model | Kind | Settings | Checked |
| --- | --- | --- | --- |
| Record (picoeukaryote index) | LightGBM | 400 trees, rate 0.05, 63 leaves, at least 200 rows per leaf, 80% of the rows, 80% of the inputs per tree | compared below |
| Zone forecast | LightGBM classifier | 400 trees, rate 0.05, 63 leaves, at least 200 rows per leaf, 80% of the rows, 80% of the inputs per tree | compared below |
| Route D (ship-trained map) | LightGBM | 300 trees, rate 0.05, 31 leaves, at least 50 rows per leaf | not tuned: 5,445 stations, none in the Indian Ocean |
| Energy stress after a storm | LightGBM, and ridge regression (penalty 1) | 300 trees, rate 0.03, 7 leaves, at least 20 rows per leaf, 80% of the rows, 80% of the inputs per tree | not tuned: only 65 storms; the model failed its gate |
| Storm responses (cyclone × heatwave) | LightGBM, and ridge regression (penalty 1) | 200 trees, rate 0.05, 15 leaves, at least 20 rows per leaf, 80% of the inputs per tree | not tuned; carries no claim |
| Index one to three months ahead | ridge regression | penalty 1 | not tuned; failed its gate |
| Route B (spectrum from five bands) | neural network | two layers of 64, stops early | not tuned; not used for the record |

All settings were fixed before the first run. A model that failed its gate was not tuned afterwards: tuning on a failed test is how a failure turns into a false success.

## The record's model

Compared on 5 March 2024 to 4 September 2025 only, so the last months stay unseen. New places: three folds of 2° blocks. New times: three parts of these months, each predicted from the others.

| Settings | Error on new places | Error on new times | Both, against the present |
| --- | --- | --- | --- |
| 255 leaves | 0.1294 | 0.1739 | −1.1% |
| 127 leaves | 0.1309 | 0.1734 | −0.7% |
| 1,000 pixels per leaf | 0.1337 | 0.1701 | −0.6% |
| 800 trees | 0.1307 | 0.1748 | −0.3% |
| large | 0.1283 | 0.1781 | −0.3% |
| 20 pixels per leaf | 0.1328 | 0.1725 | −0.2% |
| 1,600 trees | 0.1292 | 0.1772 | −0.2% |
| 50 pixels per leaf | 0.1326 | 0.1730 | −0.1% |
| 1,600 slow trees | 0.1326 | 0.1732 | −0.1% |
| **present settings** | 0.1329 | 0.1731 | – |
| 200 trees | 0.1354 | 0.1708 | +0.3% |
| random forest | 0.1398 | 0.1654 | +0.4% |
| 31 leaves | 0.1352 | 0.1718 | +0.5% |
| small | 0.1387 | 0.1676 | +0.6% |
| 15 leaves | 0.1379 | 0.1692 | +0.8% |
| ridge regression | 0.1667 | 0.1765 | +13.7% |
| neural network | 0.1374 | 0.2239 | +16.4% |

### 255 leaves against the present settings, tested once

| Test | Error lower than the present by [95%] | Right side of the middle: gain [95%] | Skill of the alternative against the season |
| --- | --- | --- | --- |
| new places (five folds of 2° blocks, all months) | +2.8% [+2.6, +3.0] | +0.4 points [+0.4, +0.5] | 0.40 [0.38, 0.41] |
| the last six months | −1.3% [−1.7, −0.9] | −0.2 points [−0.3, −0.1] | 0.37 [0.32, 0.42] |

## The forecast's model

Whole years inside 2012–2019: two years at a time are predicted from the other six. The years 2020–2026, on which the forecast was published, were not used.

| Lead | Settings | Brier score | against the present | better in | Share right |
| --- | --- | --- | --- | --- | --- |
| next 8 days | 31 leaves | 0.0822 | −0.4% | 4 of 4 parts | 88.4% |
| next 8 days | 15 leaves | 0.0822 | −0.3% | 3 of 4 parts | 88.4% |
| next 8 days | 200 trees | 0.0823 | −0.3% | 4 of 4 parts | 88.4% |
| next 8 days | small | 0.0823 | −0.2% | 3 of 4 parts | 88.4% |
| next 8 days | 1,000 cells per leaf | 0.0824 | −0.1% | 3 of 4 parts | 88.4% |
| next 8 days | 50 cells per leaf | 0.0824 | −0.1% | 3 of 4 parts | 88.3% |
| next 8 days | **present settings** | 0.0825 | – | – | 88.3% |
| next 8 days | 127 leaves | 0.0830 | +0.6% | 0 of 4 parts | 88.3% |
| next 8 days | 800 trees | 0.0832 | +0.9% | 0 of 4 parts | 88.2% |
| next 8 days | the season alone | 0.1098 | | | 84.5% |
| days 9 to 16 | 15 leaves | 0.0966 | −1.6% | 4 of 4 parts | 86.2% |
| days 9 to 16 | small | 0.0967 | −1.6% | 4 of 4 parts | 86.2% |
| days 9 to 16 | 31 leaves | 0.0973 | −1.0% | 4 of 4 parts | 86.1% |
| days 9 to 16 | 200 trees | 0.0973 | −0.9% | 4 of 4 parts | 86.1% |
| days 9 to 16 | 50 cells per leaf | 0.0982 | −0.1% | 3 of 4 parts | 85.9% |
| days 9 to 16 | **present settings** | 0.0982 | – | – | 85.9% |
| days 9 to 16 | 1,000 cells per leaf | 0.0983 | +0.0% | 2 of 4 parts | 85.9% |
| days 9 to 16 | 127 leaves | 0.0993 | +1.0% | 0 of 4 parts | 85.8% |
| days 9 to 16 | 800 trees | 0.0995 | +1.3% | 0 of 4 parts | 85.8% |
| days 9 to 16 | the season alone | 0.1099 | | | 84.5% |

## Route D and its nitrate map (post hoc)

Found while reading the scripts: Route D takes nitrate from the nearest cell of a 1° map, which draws square tiles into its maps. Here nitrate is read between the cells instead, for training and for the maps, and the model is checked against the same ship counts of 1993–2005.

| Group | ρ as published | ρ with smooth nitrate | Verdict now | Step across cell edges, before | after |
| --- | --- | --- | --- | --- | --- |
| Picoeukaryotes | 0.52 [0.24, 0.66] | 0.49 [0.22, 0.65] | pattern consistent | 1.8 × | 1.3 × |
| *Synechococcus* (exploratory) | 0.50 [0.31, 0.64] | 0.30 [0.04, 0.55] | pattern consistent | 2.0 × | 1.2 × |
| *Prochlorococcus* (exploratory) | 0.45 [0.25, 0.63] | 0.36 [0.15, 0.60] | pattern consistent | 1.8 × | 1.1 × |

- All three groups keep their verdict. The agreement falls most for *Synechococcus* (exploratory), from 0.50 to 0.30: part of it rested on how nitrate was read.
- The step across a cell edge is given as a multiple of the step inside a cell; 1 means no tiles.
- The published Route D maps stay as they are. They are exploratory, and no claim of the story rests on them.
