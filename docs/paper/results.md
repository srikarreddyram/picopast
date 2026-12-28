# Do tropical cyclones make up for marine heatwaves? The results

Written 28 December 2026 from the saved results by `python -m picopast.two_extremes.report`. The questions, definitions and tests are in the [analysis plan](analysis_plan.md), which was fixed first.

**In short**

- **Heatwaves take:** holds in 5 of the five oceans of the test.
- **Cyclones give:** holds in 1 of the five oceans of the test (South Indian); cannot be told in Western Pacific, South Pacific, Eastern Pacific and North Atlantic.
- **Cyclones give back only part:** holds in 1 of the five oceans of the test (North Atlantic); cannot be told in South Indian, Western Pacific, South Pacific and Eastern Pacific.
- **All six oceans together:** cyclones give back 30% [19–48%] of the chlorophyll that heatwaves take.
- **The claim of the paper falls** by the rule written before (it falls if the share is not below 1 in more than one of the five oceans; here it is so in 4).

## 1. The oceans

![Where they strike](figures/fig1_where.png)

| Ocean | Study waters (million km²) | Storms 1998–2025 | Days in a heatwave | Days within 72 days of a passage | Usual chlorophyll (mg m⁻³) | Colour seen |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | 7.1 | 156 | 10.3% [6.8–14.5%] | 8.1% [7.0–9.3%] | 0.237 | 85% |
| South Indian | 26.1 | 456 | 10.2% [7.9–12.9%] | 12.9% [11.6–14.1%] | 0.096 | 94% |
| Western Pacific | 20.4 | 679 | 10.3% [7.6–13.1%] | 26.4% [23.4–29.7%] | 0.072 | 91% |
| South Pacific | 22.7 | 228 | 10.9% [8.4–13.6%] | 8.1% [7.2–9.1%] | 0.072 | 91% |
| Eastern Pacific | 22.6 | 483 | 9.0% [5.9–12.4%] | 16.3% [14.4–18.3%] | 0.095 | 90% |
| North Atlantic | 19.8 | 440 | 12.5% [7.8–18.5%] | 16.5% [14.8–18.2%] | 0.092 | 93% |

Passages within 300 km. Every passage is credited with 72 days in full, also where wakes overlap, so the reach of cyclones is counted generously.

## 2. Two effects and one balance

![Effects](figures/fig2_effects.png)

![Balance](figures/fig3_balance.png)

**Chlorophyll**

| Ocean | In a heatwave | After a passage, mean of 72 days and 300 km | Heatwaves, all waters and days | Cyclones, all waters and days | Share given back |
| --- | --- | --- | --- | --- | --- |
| North Indian | −21.8% [−23.9, −19.1] | +8.0% [+4.0, +12.1] | −2.51% [−3.72, −1.53] | +0.63% [+0.33, +0.94] | **25% [12–46%]** |
| South Indian | −8.9% [−11.3, −6.3] | +4.5% [+2.3, +6.8] | −0.95% [−1.38, −0.54] | +0.57% [+0.29, +0.88] | **59% [29–114%]** |
| Western Pacific | −11.1% [−12.7, −9.7] | +2.0% [+0.3, +4.1] | −1.21% [−1.52, −0.92] | +0.53% [+0.06, +1.10] | **43% [5–109%]** |
| South Pacific | −7.3% [−10.0, −4.4] | +1.6% [−0.1, +3.3] | −0.82% [−1.25, −0.43] | +0.13% [−0.01, +0.27] | cannot be read |
| Eastern Pacific | −11.5% [−14.9, −8.1] | +1.5% [−0.2, +3.3] | −1.10% [−1.62, −0.68] | +0.25% [−0.03, +0.54] | cannot be read |
| North Atlantic | −13.0% [−15.1, −10.9] | +1.8% [+0.3, +3.0] | −1.72% [−2.49, −1.08] | +0.30% [+0.05, +0.53] | **17% [3–34%]** |

**Light scatter by particles (443 nm)**

| Ocean | In a heatwave | After a passage, mean of 72 days and 300 km | Heatwaves, all waters and days | Cyclones, all waters and days | Share given back |
| --- | --- | --- | --- | --- | --- |
| North Indian | −4.4% [−5.6, −3.5] | +2.1% [+0.8, +3.5] | −0.46% [−0.62, −0.32] | +0.17% [+0.06, +0.28] | **36% [14–67%]** |
| South Indian | −2.7% [−3.5, −1.9] | +0.7% [+0.1, +1.2] | −0.28% [−0.36, −0.20] | +0.09% [+0.01, +0.16] | **31% [5–67%]** |
| Western Pacific | −3.8% [−5.0, −2.9] | +0.7% [−0.3, +1.6] | −0.40% [−0.54, −0.29] | +0.19% [−0.08, +0.44] | cannot be read |
| South Pacific | −3.0% [−4.3, −1.7] | +0.7% [−0.3, +1.6] | −0.33% [−0.53, −0.17] | +0.06% [−0.02, +0.13] | cannot be read |
| Eastern Pacific | −3.6% [−4.8, −2.6] | +0.5% [−0.2, +1.3] | −0.33% [−0.48, −0.22] | +0.09% [−0.03, +0.22] | cannot be read |
| North Atlantic | −2.2% [−2.9, −1.5] | +0.2% [−0.3, +0.7] | −0.27% [−0.46, −0.14] | +0.04% [−0.04, +0.13] | cannot be read |

## 3. The tests

| Ocean | H1: heatwaves take | H2: cyclones give | H3: only part comes back |
| --- | --- | --- | --- |
| South Indian | holds (p 0.003) | holds (p 0.003) | cannot tell (p 0.15) |
| Western Pacific | holds (p 0.003) | cannot tell (p 0.072) | cannot tell (p 0.15) |
| South Pacific | holds (p 0.003) | cannot tell (p 0.15) | cannot tell (p 0.006) |
| Eastern Pacific | holds (p 0.003) | cannot tell (p 0.15) | cannot tell (p 0.003) |
| North Atlantic | holds (p 0.003) | cannot tell (p 0.072) | holds (p 0.003) |

p after Holm's correction over the five oceans inside each column. The North Indian Ocean is where the idea comes from and is not a test.

Largest share among the five: South Indian (predicted: Western Pacific).

All six oceans together: 30% [19–48%] in chlorophyll, 29% [14–45%] in light scatter.

## 4. Events moved to a wrong year

Both effects were worked out 27 more times with the heatwaves or the storms of another year, where nothing should be found. Where these spread more than the draws of years, every interval of this page is that much wider.

| Ocean | Heatwave effect, 27 wrong years | Real | Interval | Cyclone gain, 27 wrong years | Real | Interval |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −1.43 to +3.44% | −21.80% | ×1.00 | −0.40 to +0.04% | +0.63% | ×1.20 |
| South Indian | −2.58 to +2.73% | −8.89% | ×1.27 | −0.24 to +0.01% | +0.57% | ×2.27 |
| Western Pacific | −0.90 to +1.75% | −11.08% | ×1.00 | −0.39 to −0.12% | +0.53% | ×2.52 |
| South Pacific | −2.55 to +4.45% | −7.26% | ×1.45 | −0.13 to +0.14% | +0.13% | ×1.00 |
| Eastern Pacific | −2.77 to +3.42% | −11.52% | ×1.00 | −0.30 to +0.18% | +0.25% | ×1.43 |
| North Atlantic | −2.31 to +2.33% | −12.96% | ×1.36 | −0.23 to +0.13% | +0.30% | ×1.25 |

![Wrong years](figures/figS1_wrong_years.png)

## 4b. The weeks before

Was the water already different? A difference that is there long before the event cannot be its effect.

**Before a storm** (the storm is said to have come 32 days early; mean of 300 km):

| Ocean | 32 days before | 24 days before | 16 days before | 8 days before | Mean of the four | After the passage, mean of 72 days |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −0.1% [−2.3, +2.0] | −1.8% [−4.4, +1.4] | −1.3% [−4.0, +1.3] | −3.3% [−5.7, −0.9] | −1.6% [−3.7, +0.6] | +8.0% [+4.0, +12.1] |
| South Indian | −0.8% [−2.4, +0.8] | −0.7% [−2.4, +1.1] | −0.4% [−2.8, +2.0] | −1.1% [−4.2, +2.4] | −0.7% [−2.6, +1.2] | +4.5% [+2.3, +6.8] |
| Western Pacific | −0.7% [−2.2, +0.8] | −1.2% [−3.2, +0.7] | −0.8% [−3.2, +1.5] | −1.2% [−3.1, +0.6] | −1.0% [−2.7, +0.7] | +2.0% [+0.3, +4.1] |
| South Pacific | −0.1% [−1.2, +0.9] | +0.3% [−1.5, +1.9] | +0.1% [−1.6, +1.8] | −0.2% [−2.0, +1.8] | 0.0% [−1.4, +1.4] | +1.6% [−0.1, +3.3] |
| Eastern Pacific | −0.7% [−1.8, +0.3] | −0.2% [−2.3, +1.9] | +0.2% [−2.5, +2.9] | −0.1% [−2.8, +3.0] | −0.2% [−2.2, +1.9] | +1.5% [−0.2, +3.3] |
| North Atlantic | +0.1% [−1.1, +1.3] | −0.3% [−1.6, +1.2] | +0.4% [−1.4, +2.2] | −0.8% [−2.7, +1.1] | −0.1% [−1.6, +1.3] | +1.8% [+0.3, +3.0] |

**Before a heatwave** (water that is in a heatwave so many days later, beside the heatwave step):

| Ocean | 32 days before | 24 days before | 16 days before | 8 days before | In the heatwave |
| --- | --- | --- | --- | --- | --- |
| North Indian | −0.8% [−2.6, +0.9] | −1.2% [−2.3, −0.2] | −2.4% [−3.2, −1.5] | −4.9% [−5.6, −4.1] | −21.8% [−23.9, −19.1] |
| South Indian | −3.4% [−4.7, −1.9] | −1.7% [−2.3, −1.0] | −2.2% [−2.9, −1.5] | −1.9% [−2.6, −1.2] | −8.9% [−11.3, −6.3] |
| Western Pacific | −1.5% [−2.4, −0.6] | −1.1% [−1.7, −0.7] | −2.1% [−2.7, −1.6] | −3.3% [−3.9, −2.8] | −11.1% [−12.7, −9.7] |
| South Pacific | −1.7% [−3.5, +0.2] | −1.2% [−2.0, −0.4] | −1.5% [−2.3, −0.5] | −1.9% [−2.5, −1.3] | −7.3% [−10.0, −4.4] |
| Eastern Pacific | −2.8% [−4.6, −1.0] | −1.3% [−2.0, −0.6] | −1.9% [−2.8, −1.0] | −3.1% [−4.0, −2.3] | −11.5% [−14.9, −8.1] |
| North Atlantic | −2.5% [−4.4, −1.0] | −1.8% [−2.7, −1.0] | −2.7% [−3.9, −1.7] | −2.9% [−3.8, −2.2] | −13.0% [−15.1, −10.9] |

Written down before: before a storm close to 0, if anything slightly below (the mean of the four is clearly not 0 in none); before a heatwave below 0 in the last 8 days (clearly in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic) and close to 0 at 32 days (clearly not 0 in South Indian, Western Pacific, Eastern Pacific and North Atlantic).

## 5. Other choices

Share given back in every version of the analysis that the plan names.

| Version | North Indian | South Indian | Western Pacific | South Pacific | Eastern Pacific | North Atlantic |
| --- | --- | --- | --- | --- | --- | --- |
| Main analysis | 25% [12–46%] | 59% [29–114%] | 43% [5–109%] | cannot be read | cannot be read | 17% [3–34%] |
| 72 days for heatwaves too | 15% [7–28%] | 36% [17–81%] | 36% [4–91%] | cannot be read | cannot be read | 13% [2–23%] |
| Overlapping wakes counted once | 23% [12–43%] | 54% [29–104%] | 40% [11–87%] | 14% [0–41%] | 19% [2–42%] | 16% [5–29%] |
| 40 days after a passage | 22% [13–38%] | 47% [28–82%] | 43% [19–82%] | 14% [5–32%] | 19% [6–37%] | 17% [10–28%] |
| Within 200 km | 20% [11–35%] | 47% [27–88%] | 37% [8–86%] | 12% [1–33%] | 23% [5–48%] | 17% [6–29%] |
| Within 100 km | 12% [7–20%] | 28% [16–51%] | 25% [7–53%] | 8% [2–19%] | 20% [9–36%] | 11% [6–18%] |
| Storms of at least 64 kt | 12% [6–21%] | 24% [11–50%] | 31% [7–66%] | cannot be read | 16% [3–33%] | 11% [3–20%] |
| Strong heatwaves only | 224% [93–658%] | 809% [362–1881%] | 501% [58–1464%] | cannot be read | cannot be read | 119% [23–324%] |
| Heatwaves without the warming trend | 41% [21–69%] | 105% [52–185%] | 62% [7–149%] | cannot be read | cannot be read | 28% [4–48%] |
| Same place, same year | 26% [13–48%] | 90% [44–170%] | 48% [5–117%] | cannot be read | cannot be read | 23% [4–50%] |
| Against neither hot nor cold spells | 25% [12–47%] | 63% [31–124%] | 46% [5–114%] | cannot be read | cannot be read | 18% [3–36%] |
| Trend in chlorophyll removed | 25% [12–47%] | 63% [31–119%] | 43% [4–109%] | 18% [0–52%] | cannot be read | 17% [3–33%] |
| Compared inside 10° of latitude | 27% [13–48%] | 79% [42–141%] | 54% [9–127%] | 22% [0–67%] | cannot be read | 22% [6–45%] |
| Compared inside boxes of 10° × 30° | 27% [13–49%] | 197% [89–519%] | 73% [20–157%] | 53% [19–142%] | cannot be read | 39% [16–81%] |
| Not compared with other water | 21% [10–38%] | 53% [25–102%] | 41% [6–92%] | cannot be read | cannot be read | 16% [4–33%] |
| Study waters to 40° | 25% [12–46%] | 51% [24–96%] | 40% [7–93%] | cannot be read | cannot be read | 16% [4–31%] |
| In milligrams of chlorophyll | 22% [11–39%] | 45% [21–88%] | 41% [2–104%] | cannot be read | cannot be read | 14% [1–27%] |
| 1998–2011 only | 65% [29–116%] | 116% [17–298%] | cannot be read | cannot be read | cannot be read | 48% [32–80%] |
| 2012–2025 only | 16% [5–34%] | 44% [19–101%] | cannot be read | cannot be read | cannot be read | cannot be read |
| Light scatter by particles | 36% [14–67%] | 31% [5–67%] | cannot be read | cannot be read | cannot be read | cannot be read |
| Phytoplankton carbon | 37% [14–69%] | 31% [3–69%] | cannot be read | cannot be read | cannot be read | cannot be read |

![Versions](figures/figS2_versions.png)

## 5b. Strong heatwaves, the same place in the same year, and cold spells

| Ocean | Heatwave days that are not strong | Strong days (category 2 and above) | Strong days among heatwave days | Share given back against strong days alone | Heatwave step, same place and year |
| --- | --- | --- | --- | --- | --- |
| North Indian | −20.8% [−22.8, −18.5] | −35.3% [−40.5, −23.6] | 6% | 224% [93–658%] | −20.7% [−23.1, −17.7] |
| South Indian | −8.8% [−11.2, −6.1] | −10.5% [−18.1, −5.3] | 6% | 809% [362–1881%] | −6.0% [−7.5, −4.4] |
| Western Pacific | −10.6% [−12.2, −9.3] | −18.7% [−22.3, −14.8] | 5% | 501% [58–1464%] | −10.1% [−11.4, −9.2] |
| South Pacific | −6.8% [−9.6, −4.1] | −11.7% [−16.1, −6.1] | 8% | cannot be read | −4.9% [−6.4, −3.4] |
| Eastern Pacific | −11.2% [−14.4, −8.0] | −15.6% [−25.4, −7.8] | 6% | cannot be read | −9.0% [−10.9, −7.3] |
| North Atlantic | −12.7% [−14.7, −10.7] | −15.2% [−24.2, −11.6] | 12% | 119% [23–324%] | −9.9% [−11.9, −8.0] |

Written down before: the step is larger on strong days (clearly so in North Indian, Western Pacific and South Pacific); it stays below 0 when each place is compared with itself in the same year (in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic).

| Ocean | In a cold spell | Days in a cold spell | Share of the loss that cold spells give back | 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | +40.7% [+35.7, +47.3] | 3.6% [2.6–4.7%] | 49% [28–98%] | 184% [102–348%] | 21% [10–44%] | −164 [−326, −77] points |
| South Indian | +12.9% [+7.8, +18.6] | 4.2% [3.3–5.4%] | 57% [31–108%] | 190% [121–311%] | 23% [10–46%] | −167 [−288, −95] points |
| Western Pacific | +24.6% [+22.1, +27.6] | 3.2% [2.4–3.9%] | 60% [40–89%] | 109% [69–171%] | 35% [18–61%] | −74 [−137, −31] points |
| South Pacific | +12.2% [+4.6, +20.0] | 3.4% [2.6–4.4%] | 51% [21–92%] | 107% [39–243%] | 24% [11–47%] | −83 [−210, −12] points |
| Eastern Pacific | +13.5% [+9.9, +18.8] | 6.2% [3.9–9.2%] | 74% [43–137%] | 246% [157–387%] | 25% [16–41%] | −222 [−363, −132] points |
| North Atlantic | +27.7% [+21.3, +36.1] | 3.0% [2.0–4.0%] | 44% [26–75%] | 133% [103–206%] | 14% [6–28%] | −120 [−192, −87] points |
| **All six** |  |  | 56% [35–87%] | 153% [122–203%] | 23% [14–38%] | −130 [−180, −95] points |

Written down before: cold spells raise chlorophyll in every ocean (clearly so in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic), give back more than cyclones (in North Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic), and give back less in the second half (clearly so in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic). Heatwaves and cold spells are compared here with water in neither.

## 6. Smaller questions

| Ocean | Warmer in a heatwave | Coldest after a passage (0–100 km) | Heatwave area ended by storms (million km² × days a year) | Part of the gain that comes from it | Lift if a heatwave came before |
| --- | --- | --- | --- | --- | --- |
| North Indian | +1.01 [+0.95, +1.10] °C | −0.45 [−0.53, −0.36] °C | 4.3 | 7% | +4.4% [−3.1, +11.5] |
| South Indian | +1.39 [+1.31, +1.49] °C | −0.38 [−0.44, −0.32] °C | 22.9 | 4% | −1.0% [−4.0, +2.1] |
| Western Pacific | +1.23 [+1.14, +1.36] °C | −0.48 [−0.52, −0.44] °C | 38.9 | 12% | +0.2% [−3.9, +4.7] |
| South Pacific | +1.30 [+1.22, +1.39] °C | −0.39 [−0.46, −0.32] °C | 16.4 | 12% | +2.2% [−1.1, +5.6] |
| Eastern Pacific | +1.33 [+1.24, +1.47] °C | −0.31 [−0.36, −0.25] °C | 35.9 | 21% | −1.1% [−4.2, +2.8] |
| North Atlantic | +1.14 [+1.06, +1.25] °C | −0.36 [−0.41, −0.31] °C | 54.1 | 35% | +0.7% [−1.1, +2.9] |

The last column is the extra lift after storms that follow a full heatwave, against storms that follow none.

## 7. Has the balance tipped?

The same balance in the two halves of the record, years drawn separately in each. Changes are 2012–2025 minus 1998–2011.

| Ocean | Heatwaves, 1998–2011 | 2012–2025 | Change | Cyclones, 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −0.89% [−1.26, −0.58] | −4.10% [−6.06, −2.50] | −3.24% [−5.21, −1.56] | +0.58% [+0.25, +0.92] | +0.69% [+0.22, +1.19] | +0.10% [−0.45, +0.71] |
| South Indian | −0.40% [−0.65, −0.20] | −1.50% [−2.25, −0.83] | −1.09% [−1.91, −0.39] | +0.47% [+0.06, +0.99] | +0.66% [+0.34, +1.07] | +0.19% [−0.41, +0.73] |
| Western Pacific | −0.80% [−1.13, −0.54] | −1.62% [−2.05, −1.25] | −0.83% [−1.33, −0.34] | +0.69% [−0.01, +1.59] | +0.38% [−0.14, +0.87] | −0.31% [−1.35, +0.58] |
| South Pacific | −0.55% [−1.07, −0.12] | −1.08% [−1.79, −0.48] | −0.53% [−1.40, +0.31] | +0.07% [−0.05, +0.21] | +0.17% [−0.06, +0.44] | +0.10% [−0.17, +0.39] |
| Eastern Pacific | −0.49% [−0.64, −0.35] | −1.70% [−2.63, −0.98] | −1.22% [−2.16, −0.47] | +0.26% [−0.16, +0.65] | +0.21% [−0.16, +0.68] | −0.05% [−0.59, +0.55] |
| North Atlantic | −0.93% [−1.61, −0.47] | −2.50% [−3.77, −1.51] | −1.59% [−2.94, −0.37] | +0.45% [+0.21, +0.73] | +0.16% [−0.20, +0.48] | −0.29% [−0.72, +0.14] |
| **All six** | −0.63% [−0.93, −0.41] | −1.80% [−2.40, −1.26] | −1.18% [−1.82, −0.56] | +0.39% [+0.25, +0.54] | +0.35% [+0.21, +0.51] | −0.04% [−0.25, +0.16] |

| Ocean | Share given back, 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- |
| North Indian | 65% [29–116%] | 16% [5–34%] | −48 [−101, −7] points |
| South Indian | 116% [17–298%] | 44% [19–101%] | −72 [−250, +35] points |
| Western Pacific | cannot be read | cannot be read | cannot be told |
| South Pacific | cannot be read | cannot be read | cannot be told |
| Eastern Pacific | cannot be read | cannot be read | cannot be told |
| North Atlantic | 48% [32–80%] | cannot be read | cannot be told |
| **All six** | 62% [37–104%] | 19% [10–34%] | −43 [−84, −15] points |

Written down before: the loss has grown in every ocean (clearly so in North Indian, South Indian, Western Pacific, Eastern Pacific and North Atlantic); the gain has not changed clearly (it has in none); the share is lower in the second half (clearly so in North Indian).

![The two halves](figures/fig6_halves.png)

## 8. Where in each ocean?

Share of the study waters in which cyclones give more than heatwaves take: each cell's own heatwave days and passages times the effects of its ocean.

| Ocean | Cyclones give more |
| --- | --- |
| North Indian | 0.0% [0.0–7.6%] |
| South Indian | 19.9% [0.4–45.1%] |
| Western Pacific | 7.8% [0.0–36.6%] |
| South Pacific | 0.0% [0.0–0.6%] |
| Eastern Pacific | 8.2% [0.0–19.5%] |
| North Atlantic | 0.0% [0.0–0.0%] |
| **All six** | 7.3% [1.2–16.7%] |

Written down before: only a minority of the waters.

![Where](figures/fig7_places.png)

## 10. Reach since 1991

Share of waters and days in a heatwave / within 72 days of a passage / in a cold spell.

| Ocean | 1991–1996 | 1997–2011 | 2012–2025 | Heatwaves, points per decade | Cyclones, points per decade | Cold spells, points per decade |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | 1.1% / 9.2% / 12.8% | 4.7% / 7.3% / 5.2% | 16.0% / 9.3% / 2.1% | +4.1 [+2.5, +6.6] | +0.4 [−0.9, +1.4] | −3.0 [−4.1, −1.8] |
| South Indian | 2.0% / 14.8% / 14.3% | 5.7% / 12.3% / 6.3% | 14.6% / 13.7% / 2.6% | +4.5 [+3.3, +6.0] | −0.1 [−1.3, +1.3] | −3.9 [−4.8, −2.7] |
| Western Pacific | 1.4% / 39.0% / 15.5% | 5.0% / 28.0% / 4.6% | 15.4% / 26.9% / 2.2% | +5.1 [+3.4, +7.1] | −4.8 [−7.4, −1.6] | −3.1 [−4.3, −1.8] |
| South Pacific | 1.4% / 9.3% / 17.6% | 6.8% / 9.0% / 5.8% | 14.7% / 8.2% / 1.9% | +5.0 [+3.5, +6.9] | 0.0 [−1.4, +1.1] | −3.3 [−5.3, −2.1] |
| Eastern Pacific | 3.8% / 18.8% / 6.4% | 3.0% / 13.6% / 9.8% | 15.3% / 19.5% / 2.5% | +3.8 [+0.8, +5.3] | +0.8 [−1.3, +2.8] | −2.0 [−2.9, −1.2] |
| North Atlantic | 1.4% / 11.8% / 14.1% | 5.7% / 16.0% / 5.1% | 19.0% / 16.5% / 1.1% | +4.9 [+3.3, +7.3] | +1.4 [−0.7, +3.7] | −3.2 [−4.9, −2.1] |
| All six | 2.0% / 17.8% / 13.5% | 5.2% / 14.9% / 6.3% | 15.7% / 16.2% / 2.1% | +5.1 [+3.3, +6.8] | −0.4 [−1.4, +0.4] | −3.7 [−4.7, −2.5] |

Trends are Theil–Sen slopes with 95% intervals.

![Since 1982](figures/fig5_since_1982.png)

## 11. The second calculation

Heatwaves, storm distances, normals and one regression were worked out again from the raw files with separate, plain code (`src/picopast/two_extremes/check.py`).

```
{
 "ocean": "North Indian",
 "inputs": {
  "cells": 16,
  "periods": 1288,
  "share_of_hot_days_largest_difference": 2.384185793236071e-08,
  "share_of_strong_days_largest_difference": 2.384185793236071e-08,
  "share_of_cold_days_largest_difference": 2.384185793236071e-08,
  "storm_passages_compared": 416,
  "storm_differences": [],
  "storm_differences_number": 0,
  "chl_missing_differs": 0,
  "chl_largest_difference": 1.0970012276345642e-07,
  "bbp_missing_differs": 0,
  "bbp_largest_difference": 2.57339477283125e-07
 },
 "regression": {
  "cells": 1051,
  "heatwave_step": [
   -0.10770341706452026,
   -0.10770341695796674
  ],
  "lift_lag": 2,
  "lift": [
   [
    0.0796688057884773,
    0.050192806100746154,
    0.027591016987220565
   ],
   [
    0.07966880570247012,
    0.05019280604540758,
    0.027591016953175358
   ]
  ],
  "passages": 9099
 }
}
```
