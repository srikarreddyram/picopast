# Would a deep network that sees the whole map forecast better?

Generated 2026-12-29 by `picopast forecast-deep`. Rules: `docs/accuracy_preregistration.md`, Part L, committed before any of these networks was trained.

**The question.** The published forecast looks at one cell at a time: boosted trees read 24 numbers per cell. A convolutional network sees the whole map at once and could learn how patches of good water move and spread. Does that help?

**In short**

- **Five networks, compared inside 2012–2019.** The best is the **U-Net**, with a Brier score 3.3% lower than that of the published settings; the last is the ConvLSTM (1.8% lower).
- **Tested once on 2020–2026.** The average of 5 networks is **better** than the published model for the next 8 days (Brier skill over it +0.036 [+0.023, +0.051]), and is **better** than the published model for days 9 to 16 (Brier skill over it +0.052 [+0.034, +0.070]). We had expected no gain above 3%, and that was wrong.
- **Is it the map, or the way networks learn?** A control with as many weights per layer that sees only its own cell reaches nothing of the best network's gain over the trees for the next 8 days and 48% for days 9 to 16, inside 2012–2019. At both leads most of the gain comes from seeing the map. For days 9 to 16 this is close to the half at which the rule draws its line: there about half of the gain comes from seeing the map and half from the way networks learn.
- **What follows.** The published forecast and the live series stay as they are, as the rule says. The next version of the forecast should use the network.
- **The average of the network and the trees** has a Brier skill over the trees of +0.044 [+0.036, +0.053] and +0.047 [+0.037, +0.058] (without a verdict, as the rule says).

![Networks](figures/forecast_deep.png)

Lines are 95% intervals. Blue: clearly better than the published model. Orange: clearly worse. Grey: no clear difference.

## The choice

Two years at a time are predicted from the other six; three networks per part, averaged. The years 2020–2026 were not used.

| Network | What it is | Weights | Next 8 days: Brier | against the published settings | better in | Days 9 to 16: Brier | against the published settings | better in |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **U-Net** | U-Net, 32 filters | 1,952,033 | 0.0809 | −1.9% | 4 of 4 parts | 0.0937 | −4.6% | 4 of 4 parts |
| U-Net, all inputs | U-Net, 32 filters, with the ocean state and the cyclones | 1,956,641 | 0.0812 | −1.5% | 4 of 4 parts | 0.0936 | −4.7% | 4 of 4 parts |
| small U-Net | U-Net, 16 filters in the first level | 489,873 | 0.0814 | −1.3% | 4 of 4 parts | 0.0941 | −4.2% | 4 of 4 parts |
| plain network | five layers of 3 × 3, no levels | 41,825 | 0.0814 | −1.3% | 4 of 4 parts | 0.0945 | −3.8% | 4 of 4 parts |
| ConvLSTM | reads the last four periods one after the other | 60,193 | 0.0819 | −0.7% | 4 of 4 parts | 0.0955 | −2.8% | 4 of 4 parts |
| published settings | boosted trees, one cell at a time | – | 0.0825 | – | – | 0.0982 | – | – |

## A control: the map, or the way networks learn?

Networks do not only see more than the trees, they also learn in another way: several are averaged, and each stops when a year left aside says so. The control learns in the same way and has as many weights per layer as the plain network, but every cell is treated on its own. It gets what the trees get, the means over 3 × 3 and 7 × 7 cells included. Rule: L7, written before it was trained. It was no candidate.

| Model | Next 8 days: Brier | against the published settings | Days 9 to 16: Brier | against the published settings |
| --- | --- | --- | --- | --- |
| published settings (trees) | 0.0825 | – | 0.0982 | – |
| **own cell only** | 0.0832 | +0.8% | 0.0960 | −2.2% |
| plain network | 0.0814 | −1.3% | 0.0945 | −3.8% |
| U-Net, the best | 0.0809 | −1.9% | 0.0937 | −4.6% |

The control was behind the best network in 4 and 4 of 4 parts. For the next 8 days: most of the gain comes from seeing the map. For days 9 to 16: most of the gain comes from seeing the map. For days 9 to 16 this is close to the half at which the rule draws its line: there about half of the gain comes from seeing the map and half from the way networks learn.

## The one test, 2020–2026

| Model | Next 8 days: right | Brier | Days 9 to 16: right | Brier |
| --- | --- | --- | --- | --- |
| the network | 88.6% [87.5, 89.5] | 0.0806 | 86.6% [85.3, 87.7] | 0.0943 |
| **published model (boosted trees)** | 88.2% [87.0, 89.2] | 0.0836 | 86.0% [84.5, 87.2] | 0.0995 |
| the average of the two | 88.7% [87.6, 89.6] | 0.0799 | 86.6% [85.2, 87.8] | 0.0947 |
| the season | 83.1% [81.3, 84.7] | 0.1190 | 83.1% [81.3, 84.7] | 0.1190 |
| no change | 85.3% [84.1, 86.3] | 0.1459 | 80.6% [79.3, 81.7] | 0.1922 |

1,677,322 cell-periods for the next 8 days, 1,677,322 for days 9 to 16: the same cells as in the published test. Its published scores were found again before anything was compared.

| Where | Lead | Cells | Brier skill of the network over the published model | More cells right, points |
| --- | --- | --- | --- | --- |
| everywhere | next 8 days | 1,677,322 | +0.036 [+0.023, +0.051] | +0.40 [+0.22, +0.59] |
| everywhere | days 9 to 16 | 1,677,322 | +0.052 [+0.034, +0.070] | +0.63 [+0.42, +0.86] |
| in heatwaves | next 8 days | 427,815 | +0.055 [+0.021, +0.091] | +0.62 [+0.18, +1.08] |
| in heatwaves | days 9 to 16 | 427,815 | +0.083 [+0.038, +0.128] | +0.95 [+0.46, +1.43] |
| up to 32 days after a cyclone, within 300 km | next 8 days | 45,894 | −0.002 [−0.093, +0.080] | +0.35 [−0.67, +1.67] |
| up to 32 days after a cyclone, within 300 km | days 9 to 16 | 45,894 | +0.028 [−0.021, +0.064] | +0.88 [−0.09, +1.80] |

## Does one year carry the gain?

Looked at after the result; no part of the rules. The U-Net has the lower Brier score in 6 of 7 years for the next 8 days and in 7 of 7 for days 9 to 16. With whole years redrawn, the strictest way we have, its Brier skill over the published model is +0.036 [+0.019, +0.053] and +0.052 [+0.037, +0.065].

| Year | Cells | Next 8 days: published | network | difference | Days 9 to 16: published | network | difference |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | 269,726 | 0.0856 | 0.0833 | −2.7% | 0.1040 | 0.0990 | −4.8% |
| 2021 | 252,090 | 0.0856 | 0.0811 | −5.2% | 0.1012 | 0.0947 | −6.4% |
| 2022 | 239,900 | 0.0943 | 0.0876 | −7.1% | 0.1117 | 0.1038 | −7.1% |
| 2023 | 253,303 | 0.0819 | 0.0802 | −2.1% | 0.0947 | 0.0923 | −2.6% |
| 2024 | 258,892 | 0.0795 | 0.0754 | −5.3% | 0.0984 | 0.0910 | −7.5% |
| 2025 | 246,155 | 0.0802 | 0.0792 | −1.2% | 0.0951 | 0.0911 | −4.2% |
| 2026 | 157,256 | 0.0756 | 0.0759 | +0.3% | 0.0863 | 0.0851 | −1.4% |

## How the networks learned

- The same numbers as the published model, laid out as maps of 100 × 200 cells. What a cloud hides is 0, and a second map says where that is so.
- Cross-entropy over the cells that the satellite saw, eight periods per step, at most 60 passes. Every network leaves one of its training years aside and keeps the pass that is best there. In half of the training maps a random rectangle is hidden, as a cloud would hide it.
- For the test 5 networks were averaged; they kept pass 41, 38, 13, 27 and 22 for the next 8 days and pass 24, 22, 23, 14 and 17 for days 9 to 16.
