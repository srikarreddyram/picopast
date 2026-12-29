# Do tropical cyclones make up for marine heatwaves? The results

Written 29 December 2026 from the saved results by `python -m picopast.two_extremes.report`. The questions, definitions and tests are in the [analysis plan](analysis_plan.md), which was fixed first.

**In short: the analysis as planned.** The verdicts of the paper are these.

- **Heatwaves take:** holds in all five oceans of the test.
- **Cyclones give:** holds in 1 of the five oceans of the test (South Indian); cannot be told in Western Pacific, South Pacific, Eastern Pacific and North Atlantic.
- **Cyclones give back only part:** holds in 1 of the five oceans of the test (North Atlantic); cannot be told in South Indian, Western Pacific, South Pacific and Eastern Pacific.
- **All six oceans together:** cyclones give back 30% [19–48%] of the chlorophyll that heatwaves take.
- **The claim of the paper falls** by the rule written before (it falls if the share is not below 1 in more than one of the five oceans; here it is so in 4).

**In short: after the correction of the normal** (section 0). The best estimates we have; every table below is from here unless it says *as planned*.

- **Heatwaves take:** holds in all five oceans of the test.
- **Cyclones give:** holds in 4 of the five oceans of the test (Western Pacific, Eastern Pacific, North Atlantic and South Indian); cannot be told in South Pacific.
- **Cyclones give back only part:** holds in 2 of the five oceans of the test (Eastern Pacific and North Atlantic); cannot be told in South Indian, Western Pacific and South Pacific.
- **All six oceans together:** cyclones give back 40% [28–60%] of the chlorophyll that heatwaves take.
- **The claim of the paper falls** by the rule written before (it falls if the share is not below 1 in more than one of the five oceans; here it is so in 3).

## 0. A fault in the planned method, and its correction

The normal of a cell was its mean over all years, so it already held the blooms of its own storms. Where storms are frequent, storm-free water then lies below its normal, and part of what a storm gives is hidden. The wrong years showed it: they should scatter around 0. After the correction the normal is that of water without the two extremes (change log of the [analysis plan](analysis_plan.md), 28 December 2026).

| Ocean | Heatwaves, all waters and days: as planned | Corrected | Cyclones, all waters and days: as planned | Corrected | Share given back: as planned | Corrected | Corrected, within 500 km | All storms in one regression |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| North Indian | −2.51% [−3.72, −1.53] | −2.56% [−3.79, −1.56] | +0.63% [+0.33, +0.94] | +0.72% [+0.44, +1.00] | 25% [12–46%] | 28% [15–49%] | 33% [15–63%] | 26% [11–48%] |
| South Indian | −0.95% [−1.38, −0.54] | −0.96% [−1.39, −0.56] | +0.57% [+0.29, +0.88] | +0.70% [+0.52, +0.91] | 59% [29–114%] | 73% [46–130%] | 92% [54–169%] | 68% [43–136%] |
| Western Pacific | −1.21% [−1.52, −0.92] | −1.21% [−1.53, −0.91] | +0.53% [+0.06, +1.10] | +0.80% [+0.43, +1.23] | 43% [5–109%] | 65% [31–122%] | 78% [33–153%] | 65% [42–99%] |
| South Pacific | −0.82% [−1.25, −0.43] | −0.83% [−1.27, −0.44] | +0.13% [−0.01, +0.27] | +0.14% [−0.01, +0.31] | cannot be read | cannot be read | cannot be read | 20% [1–56%] |
| Eastern Pacific | −1.10% [−1.62, −0.68] | −1.13% [−1.65, −0.71] | +0.25% [−0.03, +0.54] | +0.42% [+0.06, +0.81] | cannot be read | 37% [5–83%] | cannot be read | 57% [36–95%] |
| North Atlantic | −1.72% [−2.49, −1.08] | −1.75% [−2.53, −1.09] | +0.30% [+0.05, +0.53] | +0.37% [+0.10, +0.61] | 17% [3–34%] | 21% [6–39%] | cannot be read | 20% [11–35%] |
| **All six** | −1.22% [−1.61, −0.87] | −1.24% [−1.64, −0.88] | +0.37% [+0.27, +0.49] | +0.50% [+0.41, +0.60] | 30% [19–48%] | 40% [28–60%] | 46% [30–72%] | 43% [31–62%] |

What showed the fault, and what the correction does to it:

| Ocean | Gain in wrong years, mean: as planned | Corrected | Part of a known lift that came back: as planned | Corrected | Gain scaled by |
| --- | --- | --- | --- | --- | --- |
| North Indian | −0.12% (below 0 in 26 of 27) | −0.06% (below 0 in 19 of 27) | 87% | 100% | ×1.14 |
| South Indian | −0.13% (below 0 in 26 of 27) | −0.02% (below 0 in 20 of 27) | 84% | 97% | ×1.23 |
| Western Pacific | −0.24% (below 0 in 27 of 27) | −0.10% (below 0 in 24 of 27) | 71% | 95% | ×1.50 |
| South Pacific | −0.01% (below 0 in 15 of 27) | +0.01% (below 0 in 13 of 27) | 86% | 97% | ×1.14 |
| Eastern Pacific | −0.09% (below 0 in 21 of 27) | 0.00% (below 0 in 12 of 27) | 68% | 89% | ×1.69 |
| North Atlantic | −0.06% (below 0 in 19 of 27) | −0.01% (below 0 in 16 of 27) | 82% | 98% | ×1.23 |

The known lift was added to real chlorophyll of a wrong year at the places and times of the real storms (`run known`). The regression with all storms at once does not use the corrected normal; it takes the means of every cell and time of year out of both sides instead.

What is still missing after the correction is the wake of the storm before: where storms follow one another, the water in front of a storm may still be greener than usual, and the regression starts from that state. The same test on top of a perfect normal, on every ninth cell (`run overlap`), shows it:

| Part of a known lift that comes back | North Indian | South Indian | Western Pacific | South Pacific | Eastern Pacific | North Atlantic |
| --- | --- | --- | --- | --- | --- | --- |
| from all passages of the study | 100% | 98% | 97% | 98% | 93% | 99% |
| only from water no storm had touched in the 72 days before | 100% | 100% | 100% | 100% | 100% | 100% |

If the gain of every ocean is divided by the part that came back after the correction, cyclones give back 42% in all six oceans together instead of 40%.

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
| North Indian | −22.2% [−24.3, −19.5] | +9.2% [+5.4, +13.0] | −2.56% [−3.79, −1.56] | +0.72% [+0.44, +1.00] | **28% [15–49%]** |
| South Indian | −9.0% [−11.3, −6.3] | +5.6% [+4.2, +7.0] | −0.96% [−1.39, −0.56] | +0.70% [+0.52, +0.91] | **73% [46–130%]** |
| Western Pacific | −11.1% [−12.7, −9.6] | +3.0% [+1.7, +4.6] | −1.21% [−1.53, −0.91] | +0.80% [+0.43, +1.23] | **65% [31–122%]** |
| South Pacific | −7.4% [−10.1, −4.5] | +1.8% [−0.2, +3.8] | −0.83% [−1.27, −0.44] | +0.14% [−0.01, +0.31] | cannot be read |
| Eastern Pacific | −11.8% [−15.1, −8.4] | +2.6% [+0.4, +5.0] | −1.13% [−1.65, −0.71] | +0.42% [+0.06, +0.81] | **37% [5–83%]** |
| North Atlantic | −13.1% [−15.2, −11.2] | +2.2% [+0.7, +3.5] | −1.75% [−2.53, −1.09] | +0.37% [+0.10, +0.61] | **21% [6–39%]** |

**Backscattering by particles (443 nm)**

| Ocean | In a heatwave | After a passage, mean of 72 days and 300 km | Heatwaves, all waters and days | Cyclones, all waters and days | Share given back |
| --- | --- | --- | --- | --- | --- |
| North Indian | −4.5% [−5.7, −3.5] | +2.5% [+1.2, +3.8] | −0.47% [−0.63, −0.32] | +0.20% [+0.10, +0.30] | **42% [20–74%]** |
| South Indian | −2.7% [−3.6, −1.9] | +0.9% [+0.2, +1.6] | −0.28% [−0.36, −0.20] | +0.11% [+0.02, +0.20] | **39% [8–83%]** |
| Western Pacific | −3.8% [−5.0, −2.9] | +1.2% [+0.2, +2.1] | −0.40% [−0.54, −0.29] | +0.33% [+0.06, +0.57] | **81% [11–173%]** |
| South Pacific | −3.1% [−4.4, −1.7] | +0.8% [−0.3, +1.8] | −0.34% [−0.54, −0.17] | +0.07% [−0.02, +0.15] | cannot be read |
| Eastern Pacific | −3.7% [−4.9, −2.7] | +1.2% [−0.3, +2.8] | −0.34% [−0.49, −0.23] | +0.19% [−0.05, +0.45] | cannot be read |
| North Atlantic | −2.2% [−2.9, −1.5] | +0.3% [−0.3, +0.9] | −0.28% [−0.47, −0.14] | +0.05% [−0.05, +0.15] | cannot be read |

## 3. The tests

**As planned: the verdicts**

| Ocean | H1: heatwaves take | H2: cyclones give | H3: only part comes back |
| --- | --- | --- | --- |
| South Indian | holds (p 0.003) | holds (p 0.003) | cannot tell (p 0.15) |
| Western Pacific | holds (p 0.003) | cannot tell (p 0.072) | cannot tell (p 0.15) |
| South Pacific | holds (p 0.003) | cannot tell (p 0.15) | cannot tell (p 0.006) |
| Eastern Pacific | holds (p 0.003) | cannot tell (p 0.15) | cannot tell (p 0.003) |
| North Atlantic | holds (p 0.003) | cannot tell (p 0.072) | holds (p 0.003) |

Largest share among the five: South Indian (predicted: Western Pacific). All six oceans together: 30% [19–48%] in chlorophyll, 29% [14–45%] in backscattering.

**After the correction**

| Ocean | H1: heatwaves take | H2: cyclones give | H3: only part comes back |
| --- | --- | --- | --- |
| South Indian | holds (p 0.003) | holds (p 0.003) | cannot tell (p 0.35) |
| Western Pacific | holds (p 0.003) | holds (p 0.003) | cannot tell (p 0.35) |
| South Pacific | holds (p 0.003) | cannot tell (p 0.076) | cannot tell (p 0.008) |
| Eastern Pacific | holds (p 0.003) | holds (p 0.048) | holds (p 0.045) |
| North Atlantic | holds (p 0.003) | holds (p 0.015) | holds (p 0.003) |

Largest share among the five: South Indian (predicted: Western Pacific). All six oceans together: 40% [28–60%] in chlorophyll, 44% [26–64%] in backscattering.

p after Holm's correction over the five oceans inside each column. The North Indian Ocean is where the idea comes from and is not a test.

## 4. Events moved to a wrong year

Both effects were worked out 27 more times with the heatwaves or the storms of another year, where nothing should be found. Where these spread more than the draws of years, every interval of this page is that much wider.

| Ocean | Heatwave effect, 27 wrong years | Real | Interval | Cyclone gain, 27 wrong years | Real | Interval |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −1.93 to +2.93% | −22.20% | ×1.00 | −0.33 to +0.11% | +0.72% | ×1.14 |
| South Indian | −2.67 to +2.63% | −8.96% | ×1.26 | −0.14 to +0.11% | +0.70% | ×1.44 |
| Western Pacific | −1.03 to +1.58% | −11.08% | ×1.00 | −0.25 to +0.02% | +0.80% | ×1.93 |
| South Pacific | −2.67 to +4.31% | −7.38% | ×1.42 | −0.12 to +0.16% | +0.14% | ×1.14 |
| Eastern Pacific | −3.14 to +3.08% | −11.80% | ×1.00 | −0.21 to +0.27% | +0.42% | ×1.90 |
| North Atlantic | −2.51 to +2.11% | −13.14% | ×1.31 | −0.18 to +0.19% | +0.37% | ×1.31 |

![Wrong years](figures/figS1_wrong_years.png)

## 4b. The weeks before

Was the water already different? A difference that is there long before the event cannot be its effect.

**Before a storm** (the storm is said to have come 32 days early; mean of 300 km):

| Ocean | 32 days before | 24 days before | 16 days before | 8 days before | Mean of the four | After the passage, mean of 72 days |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | +0.1% [−1.9, +2.1] | −1.3% [−3.9, +1.7] | −0.7% [−3.3, +1.7] | −2.5% [−4.7, −0.3] | −1.1% [−3.1, +0.9] | +9.2% [+5.4, +13.0] |
| South Indian | −0.5% [−1.5, +0.6] | −0.2% [−1.2, +0.9] | +0.3% [−1.2, +1.8] | −0.2% [−2.2, +2.1] | −0.1% [−1.3, +1.0] | +5.6% [+4.2, +7.0] |
| Western Pacific | −0.2% [−1.3, +1.0] | −0.6% [−2.0, +0.8] | −0.1% [−1.9, +1.6] | −0.4% [−1.8, +1.1] | −0.3% [−1.6, +0.9] | +3.0% [+1.7, +4.6] |
| South Pacific | −0.1% [−1.3, +1.2] | +0.4% [−1.6, +2.3] | +0.3% [−1.7, +2.3] | +0.2% [−1.9, +2.4] | +0.2% [−1.4, +1.8] | +1.8% [−0.2, +3.8] |
| Eastern Pacific | −0.3% [−1.7, +1.0] | +0.4% [−2.3, +3.2] | +0.9% [−2.5, +4.5] | +0.8% [−2.6, +4.8] | +0.4% [−2.2, +3.2] | +2.6% [+0.4, +5.0] |
| North Atlantic | +0.2% [−1.1, +1.5] | −0.1% [−1.6, +1.4] | +0.6% [−1.3, +2.5] | −0.4% [−2.4, +1.6] | +0.1% [−1.4, +1.6] | +2.2% [+0.7, +3.5] |

**Before a heatwave** (water that is in a heatwave so many days later, beside the heatwave step):

| Ocean | 32 days before | 24 days before | 16 days before | 8 days before | In the heatwave |
| --- | --- | --- | --- | --- | --- |
| North Indian | −0.9% [−2.6, +0.9] | −1.2% [−2.2, −0.2] | −2.3% [−3.2, −1.4] | −5.1% [−5.8, −4.3] | −22.2% [−24.3, −19.5] |
| South Indian | −3.4% [−4.7, −1.9] | −1.7% [−2.3, −1.0] | −2.2% [−2.9, −1.5] | −1.9% [−2.6, −1.2] | −9.0% [−11.3, −6.3] |
| Western Pacific | −1.5% [−2.4, −0.6] | −1.1% [−1.7, −0.6] | −2.1% [−2.7, −1.5] | −3.3% [−4.0, −2.8] | −11.1% [−12.7, −9.6] |
| South Pacific | −1.7% [−3.5, +0.2] | −1.2% [−2.0, −0.4] | −1.5% [−2.3, −0.5] | −2.0% [−2.5, −1.4] | −7.4% [−10.1, −4.5] |
| Eastern Pacific | −2.9% [−4.6, −1.2] | −1.3% [−2.0, −0.6] | −1.9% [−2.8, −1.0] | −3.2% [−4.1, −2.4] | −11.8% [−15.1, −8.4] |
| North Atlantic | −2.6% [−4.4, −1.1] | −1.8% [−2.7, −1.1] | −2.6% [−3.8, −1.7] | −3.0% [−3.9, −2.4] | −13.1% [−15.2, −11.2] |

Written down before: before a storm close to 0, if anything slightly below (the mean of the four is clearly not 0 in none); before a heatwave below 0 in the last 8 days (clearly in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic) and close to 0 at 32 days (clearly not 0 in South Indian, Western Pacific, Eastern Pacific and North Atlantic).

## 5. Other choices

Share given back in every version of the analysis. A star marks what was added after the planned results were known.

| Version | North Indian | South Indian | Western Pacific | South Pacific | Eastern Pacific | North Atlantic | All six |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Main analysis | 28% [15–49%] | 73% [46–130%] | 65% [31–122%] | cannot be read | 37% [5–83%] | 21% [6–39%] | 40% [28–60%] |
| As planned, before the correction | 25% [12–46%] | 59% [29–114%] | 43% [5–109%] | cannot be read | cannot be read | 17% [3–34%] | 30% [19–48%] |
| All storms in one regression* | 26% [11–48%] | 68% [43–136%] | 65% [42–99%] | 20% [1–56%] | 57% [36–95%] | 20% [11–35%] | 43% [31–62%] |
| 72 days for heatwaves too | 17% [9–30%] | 44% [26–93%] | 55% [27–103%] | cannot be read | 26% [3–57%] | 16% [5–27%] | 28% [20–43%] |
| Overlapping wakes counted once | 26% [14–46%] | 66% [42–116%] | 56% [30–98%] | 16% [0–45%] | 29% [8–61%] | 19% [8–33%] | 35% [25–51%] |
| 40 days after a passage | 24% [15–41%] | 54% [36–94%] | 57% [34–93%] | 16% [5–35%] | 28% [11–53%] | 19% [11–33%] | 33% [24–48%] |
| Within 500 km* | 33% [15–63%] | 92% [54–169%] | 78% [33–153%] | cannot be read | cannot be read | cannot be read | 46% [30–72%] |
| Within 200 km | 22% [13–38%] | 56% [36–99%] | 54% [27–98%] | 14% [1–36%] | 35% [11–69%] | 19% [9–33%] | 34% [24–49%] |
| Within 100 km | 13% [8–22%] | 32% [21–57%] | 34% [18–60%] | 9% [2–21%] | 26% [12–49%] | 13% [7–21%] | 22% [15–32%] |
| Storms of at least 64 kt | 13% [7–21%] | 29% [17–55%] | 42% [21–73%] | cannot be read | 21% [4–43%] | 12% [5–22%] | 21% [14–31%] |
| Less the difference 32 days before* | 29% [16–49%] | 115% [71–207%] | 75% [36–139%] | cannot be read | 49% [6–108%] | 25% [7–52%] | 50% [34–76%] |
| Strong heatwaves only | 251% [114–712%] | 975% [517–2165%] | 747% [338–1708%] | cannot be read | 420% [55–1517%] | 144% [43–390%] | 378% [234–702%] |
| Heatwaves without the warming trend | 46% [27–74%] | 128% [83–210%] | 93% [45–172%] | cannot be read | 57% [8–131%] | 34% [10–56%] | 64% [47–88%] |
| NOAA's heatwave maps | 20% [11–35%] | 43% [27–78%] | 40% [20–75%] | cannot be read | 25% [4–56%] | 15% [5–27%] | 27% [19–40%] |
| Same place, same year | 29% [16–51%] | 109% [69–183%] | 71% [35–132%] | cannot be read | 49% [6–112%] | 27% [8–58%] | 51% [35–78%] |
| Against neither hot nor cold spells | 28% [16–50%] | 77% [48–139%] | 68% [33–129%] | cannot be read | 38% [5–87%] | 22% [6–42%] | 42% [29–64%] |
| Trend in chlorophyll removed | 27% [14–48%] | 72% [46–127%] | 53% [21–108%] | cannot be read | cannot be read | 19% [4–37%] | 36% [24–55%] |
| Compared inside 10° of latitude | 30% [17–51%] | 91% [60–155%] | 78% [37–143%] | cannot be read | cannot be read | 26% [9–52%] | 49% [34–73%] |
| Compared inside boxes of 10° × 30° | 31% [17–53%] | 228% [132–556%] | 85% [41–160%] | 55% [18–141%] | cannot be read | 42% [18–86%] | 72% [48–110%] |
| Not compared with other water | 24% [13–41%] | 65% [42–114%] | 59% [30–102%] | cannot be read | 20% [1–53%] | 20% [8–40%] | 34% [23–53%] |
| Study waters to 40° | 28% [15–49%] | 63% [40–108%] | 58% [30–105%] | cannot be read | 31% [4–68%] | 20% [7–36%] | 36% [25–52%] |
| In milligrams of chlorophyll | 24% [13–42%] | 55% [34–99%] | 63% [29–120%] | cannot be read | 39% [4–94%] | 17% [4–31%] | 33% [22–50%] |
| 1998–2011 only | 72% [41–122%] | 144% [74–317%] | 117% [38–264%] | cannot be read | cannot be read | 56% [39–91%] | 81% [55–124%] |
| 2012–2025 only | 18% [7–36%] | 53% [30–104%] | 40% [15–73%] | cannot be read | cannot be read | cannot be read | 26% [17–42%] |
| One sensor, MODIS-Aqua, 2003–2021* | 41% [19–76%] | 69% [41–139%] | 100% [47–196%] | 31% [10–99%] | 44% [4–115%] | 39% [16–63%] | 56% [37–89%] |
| OC-CCI, same places and times* | 44% [18–83%] | 56% [33–117%] | 83% [34–176%] | 26% [1–96%] | cannot be read | 32% [9–53%] | 47% [30–77%] |
| Backscattering by particles | 42% [20–74%] | 39% [8–83%] | 81% [11–173%] | cannot be read | cannot be read | cannot be read | 44% [26–64%] |
| Phytoplankton carbon | 43% [21–77%] | 39% [6–86%] | 85% [13–177%] | cannot be read | cannot be read | cannot be read | 47% [27–68%] |
| Hospitable water, richer half* | 32% [16–61%] | 95% [56–187%] | 94% [28–217%] | cannot be read | cannot be read | 44% [22–83%] | 59% [38–92%] |
| Hospitable water, richest quarter* | 28% [14–49%] | 43% [23–78%] | 61% [24–120%] | 30% [0–98%] | cannot be read | cannot be read | 37% [19–64%] |

![Versions](figures/figS2_versions.png)

## 5b. Strong heatwaves, the same place in the same year, and cold spells

| Ocean | Heatwave days that are not strong | Strong days (category 2 and above) | Strong days among heatwave days | Share given back against strong days alone | Heatwave step, same place and year |
| --- | --- | --- | --- | --- | --- |
| North Indian | −21.2% [−23.2, −18.9] | −35.8% [−40.9, −24.2] | 6% | 251% [114–712%] | −21.1% [−23.5, −18.1] |
| South Indian | −8.8% [−11.2, −6.2] | −10.8% [−18.2, −5.6] | 6% | 975% [517–2165%] | −6.1% [−7.5, −4.5] |
| Western Pacific | −10.6% [−12.2, −9.2] | −18.9% [−22.4, −14.9] | 5% | 747% [338–1708%] | −10.2% [−11.5, −9.2] |
| South Pacific | −7.0% [−9.7, −4.3] | −12.0% [−16.2, −6.4] | 8% | cannot be read | −5.0% [−6.5, −3.5] |
| Eastern Pacific | −11.5% [−14.7, −8.3] | −15.9% [−25.8, −8.4] | 6% | 420% [55–1517%] | −9.1% [−11.0, −7.4] |
| North Atlantic | −12.9% [−14.7, −10.9] | −15.5% [−24.0, −12.0] | 12% | 144% [43–390%] | −10.1% [−12.0, −8.2] |

Written down before: the step is larger on strong days (clearly so in North Indian, Western Pacific and South Pacific); it stays below 0 when each place is compared with itself in the same year (in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic).

| Ocean | In a cold spell | Days in a cold spell | Share of the loss that cold spells give back | 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | +40.7% [+35.7, +47.3] | 3.6% [2.6–4.7%] | 48% [27–95%] | 181% [100–344%] | 20% [10–43%] | −161 [−323, −75] points |
| South Indian | +12.8% [+7.9, +18.5] | 4.2% [3.3–5.4%] | 56% [30–106%] | 184% [120–297%] | 23% [10–45%] | −162 [−274, −94] points |
| Western Pacific | +24.4% [+21.9, +27.5] | 3.2% [2.4–3.9%] | 59% [40–88%] | 107% [68–168%] | 35% [18–62%] | −73 [−134, −30] points |
| South Pacific | +12.3% [+4.8, +20.0] | 3.4% [2.6–4.4%] | 50% [21–90%] | 106% [40–233%] | 24% [11–45%] | −82 [−204, −13] points |
| Eastern Pacific | +13.6% [+10.1, +18.8] | 6.2% [3.9–9.2%] | 73% [42–132%] | 245% [158–381%] | 24% [16–39%] | −221 [−359, −133] points |
| North Atlantic | +27.6% [+21.4, +35.8] | 3.0% [2.0–4.0%] | 43% [25–75%] | 132% [101–203%] | 13% [6–27%] | −118 [−190, −85] points |
| **All six** |  |  | 55% [35–86%] | 151% [120–200%] | 22% [13–37%] | −129 [−178, −94] points |

Written down before: cold spells raise chlorophyll in every ocean (clearly so in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic), give back more than cyclones (in North Indian, South Pacific, Eastern Pacific and North Atlantic), and give back less in the second half (clearly so in North Indian, South Indian, Western Pacific, South Pacific, Eastern Pacific and North Atlantic). Heatwaves and cold spells are compared here with water in neither.

## 5c. One satellite sensor alone

The main version with the chlorophyll of MODIS-Aqua, 2003–2021, and with OC-CCI where and when both have a value (Addendum B of the plan).

| Ocean | In a heatwave: MODIS-Aqua | OC-CCI | After a passage, mean of 72 days and 300 km: MODIS-Aqua | OC-CCI | Share given back: MODIS-Aqua | OC-CCI |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −19.2% [−22.2, −16.7] | −18.9% [−22.1, −15.8] | +9.5% [+4.8, +14.1] | +9.9% [+4.7, +15.1] | 41% [19–76%] | 44% [18–83%] |
| South Indian | −9.1% [−12.3, −5.6] | −8.6% [−12.1, −5.0] | +5.7% [+4.1, +7.4] | +4.3% [+3.0, +5.7] | 69% [41–139%] | 56% [33–117%] |
| Western Pacific | −13.4% [−15.5, −11.3] | −11.0% [−12.7, −9.3] | +4.6% [+2.7, +7.0] | +3.1% [+1.5, +5.0] | 100% [47–196%] | 83% [34–176%] |
| South Pacific | −9.7% [−15.0, −4.2] | −7.0% [−11.2, −2.7] | +4.2% [+1.6, +6.8] | +2.4% [0.0, +4.7] | 31% [10–99%] | 26% [1–96%] |
| Eastern Pacific | −10.8% [−15.9, −6.4] | −9.7% [−14.5, −5.6] | +2.9% [+0.3, +6.1] | +2.2% [−0.3, +5.4] | 44% [4–115%] | cannot be read |
| North Atlantic | −13.4% [−16.3, −10.6] | −13.3% [−16.1, −10.5] | +3.1% [+1.2, +4.7] | +2.6% [+0.7, +4.1] | 39% [16–63%] | 32% [9–53%] |
| **All six** |  |  |  |  | 56% [37–89%] | 47% [30–77%] |

Written down before: the same signs in both records (another sign in none), and for all six oceans together each share inside the interval of the other (so it is).

For all six oceans together MODIS-Aqua gives 1.13 times the loss of OC-CCI (inside its interval) and 1.35 times the gain of OC-CCI (outside its interval).

## 6. Smaller questions

| Ocean | Warmer in a heatwave | Coldest after a passage (0–100 km) | Heatwave area ended by storms (million km² × days a year) | Part of the gain that comes from it | Lift if a heatwave came before |
| --- | --- | --- | --- | --- | --- |
| North Indian | +1.00 [+0.94, +1.08] °C | −0.50 [−0.59, −0.40] °C | 7.7 | 10% | +4.1% [−3.1, +11.0] |
| South Indian | +1.39 [+1.31, +1.49] °C | −0.41 [−0.49, −0.33] °C | 34.6 | 5% | −1.0% [−2.9, +0.9] |
| Western Pacific | +1.21 [+1.12, +1.35] °C | −0.55 [−0.61, −0.49] °C | 110.5 | 22% | +0.5% [−2.6, +3.6] |
| South Pacific | +1.29 [+1.22, +1.38] °C | −0.42 [−0.50, −0.33] °C | 24.2 | 16% | +2.2% [−1.5, +6.1] |
| Eastern Pacific | +1.30 [+1.22, +1.42] °C | −0.35 [−0.44, −0.25] °C | 47.4 | 17% | −1.2% [−5.2, +4.2] |
| North Atlantic | +1.15 [+1.06, +1.26] °C | −0.40 [−0.45, −0.34] °C | 68.3 | 36% | +0.7% [−1.2, +3.0] |

The last column is the extra lift after storms that follow a full heatwave, against storms that follow none.

## 7. Has the balance tipped?

The same balance in the two halves of the record, years drawn separately in each. Changes are 2012–2025 minus 1998–2011.

| Ocean | Heatwaves, 1998–2011 | 2012–2025 | Change | Cyclones, 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | −0.91% [−1.29, −0.59] | −4.19% [−6.18, −2.56] | −3.31% [−5.32, −1.60] | +0.66% [+0.37, +0.97] | +0.78% [+0.35, +1.26] | +0.12% [−0.39, +0.68] |
| South Indian | −0.42% [−0.67, −0.21] | −1.50% [−2.25, −0.84] | −1.09% [−1.90, −0.38] | +0.60% [+0.33, +0.94] | +0.80% [+0.59, +1.06] | +0.20% [−0.19, +0.54] |
| Western Pacific | −0.80% [−1.12, −0.55] | −1.62% [−2.06, −1.24] | −0.83% [−1.35, −0.33] | +0.94% [+0.39, +1.62] | +0.65% [+0.25, +1.04] | −0.28% [−1.07, +0.39] |
| South Pacific | −0.56% [−1.08, −0.13] | −1.10% [−1.82, −0.50] | −0.55% [−1.42, +0.30] | +0.09% [−0.05, +0.24] | +0.19% [−0.07, +0.50] | +0.10% [−0.21, +0.43] |
| Eastern Pacific | −0.49% [−0.65, −0.35] | −1.75% [−2.68, −1.03] | −1.27% [−2.18, −0.51] | +0.43% [−0.11, +0.94] | +0.39% [−0.12, +0.99] | −0.05% [−0.75, +0.75] |
| North Atlantic | −0.94% [−1.61, −0.48] | −2.54% [−3.87, −1.53] | −1.62% [−3.01, −0.39] | +0.52% [+0.28, +0.82] | +0.22% [−0.15, +0.56] | −0.30% [−0.76, +0.15] |
| **All six** | −0.64% [−0.94, −0.42] | −1.83% [−2.44, −1.28] | −1.20% [−1.85, −0.57] | +0.52% [+0.39, +0.64] | +0.48% [+0.36, +0.62] | −0.04% [−0.21, +0.14] |

| Ocean | Share given back, 1998–2011 | 2012–2025 | Change |
| --- | --- | --- | --- |
| North Indian | 72% [41–122%] | 18% [7–36%] | −54 [−104, −17] points |
| South Indian | 144% [74–317%] | 53% [30–104%] | −91 [−260, −6] points |
| Western Pacific | 117% [38–264%] | 40% [15–73%] | −77 [−227, +6] points |
| South Pacific | cannot be read | cannot be read | cannot be told |
| Eastern Pacific | cannot be read | cannot be read | cannot be told |
| North Atlantic | 56% [39–91%] | cannot be read | cannot be told |
| **All six** | 81% [55–124%] | 26% [17–42%] | −55 [−99, −26] points |

Written down before: the loss has grown in every ocean (clearly so in North Indian, South Indian, Western Pacific, Eastern Pacific and North Atlantic); the gain has not changed clearly (it has in none); the share is lower in the second half (clearly so in North Indian and South Indian).

![The two halves](figures/fig6_halves.png)

**Is the spread of heatwaves the warming?** Added on 29 December 2026, after the results; no verdict. Share of waters and days in a heatwave, as it is and with each cell's own warming trend (1991–2025) taken out first.

| Ocean | 1998–2011 | 2012–2025 | Without the trend, 1998–2011 | 2012–2025 |
| --- | --- | --- | --- | --- |
| North Indian | 4.7% | 16.0% | 6.0% | 6.0% |
| South Indian | 5.8% | 14.7% | 6.4% | 7.1% |
| Western Pacific | 5.2% | 15.4% | 7.0% | 4.8% |
| South Pacific | 6.8% | 14.9% | 8.0% | 5.7% |
| Eastern Pacific | 2.7% | 15.3% | 3.3% | 8.1% |
| North Atlantic | 6.0% | 19.0% | 7.3% | 6.8% |
| **All six** | 5.3% | 15.8% | 6.3% | 6.5% |

### Does one year decide?

The second half again without 2023 and 2024, the two years with the most heatwave days (Addendum E of the plan). In the south these are the years that begin in July 2023 and 2024.

| Ocean | Days in a heatwave without 2023 and 2024 | Heatwaves, 2012–2025 | without 2023 and 2024 | Change from 1998–2011 | Share given back, 2012–2025 | without 2023 and 2024 | Change from 1998–2011 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| North Indian | 12.0% | −4.19% [−6.18, −2.56] | −2.99% [−3.87, −2.05] | −2.10% [−3.10, −1.07] | 18% [7–36%] | 22% [6–49%] | −50 [−104, −7] points |
| South Indian | 12.4% | −1.50% [−2.25, −0.84] | −1.23% [−2.01, −0.59] | −0.82% [−1.64, −0.11] | 53% [30–104%] | 62% [31–146%] | −81 [−255, +32] points |
| Western Pacific | 14.4% | −1.62% [−2.06, −1.24] | −1.59% [−2.14, −1.17] | −0.80% [−1.35, −0.26] | 40% [15–73%] | 46% [18–79%] | −71 [−222, +14] points |
| South Pacific | 13.9% | −1.10% [−1.82, −0.50] | −1.08% [−1.91, −0.38] | −0.53% [−1.45, +0.35] | cannot be read | cannot be read | cannot be told |
| Eastern Pacific | 15.1% | −1.75% [−2.68, −1.03] | −1.51% [−2.50, −0.77] | −1.02% [−2.03, −0.26] | cannot be read | cannot be read | cannot be told |
| North Atlantic | 12.6% | −2.54% [−3.87, −1.53] | −1.70% [−2.18, −1.22] | −0.77% [−1.47, +0.04] | cannot be read | cannot be read | cannot be told |
| **All six** | 13.5% | −1.83% [−2.44, −1.28] | −1.50% [−1.98, −1.05] | −0.87% [−1.39, −0.35] | 26% [17–42%] | 31% [20–51%] | −49 [−94, −17] points |

One year left out at a time, share of all six oceans together. Whole record: 39% (without 2002) to 44% (without 2024); 1998–2011: 76% (without 2003) to 95% (without 2010); 2012–2025: 23% (without 2014) to 28% (without 2024).

Written down before: no single year moves the share of the whole record by more than 5 points (yes, at most 3.6). Without 2023 and 2024 the share of the second half lies between 30 and 45% (yes), and all six oceans together still differ clearly from the first half in loss (yes) and share (yes). Oceans in which the growth of the loss is no longer clear without them: North Atlantic.

## 8. Where in each ocean?

Share of the study waters in which cyclones give more than heatwaves take: each cell's own heatwave days and passages times the effects of its ocean.

| Ocean | Cyclones give more |
| --- | --- |
| North Indian | 0.0% [0.0–9.6%] |
| South Indian | 30.2% [13.2–46.5%] |
| Western Pacific | 28.1% [0.3–39.4%] |
| South Pacific | 0.0% [0.0–1.9%] |
| Eastern Pacific | 15.1% [0.0–26.1%] |
| North Atlantic | 0.0% [0.0–0.0%] |
| **All six** | 14.4% [7.3–19.6%] |

Written down before: only a minority of the waters.

![Where](figures/fig7_places.png)

## 9. In the water

BGC-Argo floats: 62 in the North Indian, 58 in the Western Pacific, 61 in the Eastern Pacific, 82 in the North Atlantic, 75 in the South Indian and 44 in the South Pacific.

| Six oceans together | In a heatwave | First 24 days after a passage | Mean of 72 days | Share given back | Floats | Values |
| --- | --- | --- | --- | --- | --- | --- |
| Satellite chlorophyll at the floats | −13.6% [−16.3, −9.3] | +8.1% [+4.0, +12.7] | +2.0% [−2.3, +8.4] | cannot be read | 314 | 29,732 |
| Chlorophyll 0–20 m | −21.1% [−23.9, −16.3] | +14.1% [+7.5, +23.3] | +3.5% [−3.5, +13.6] | cannot be read | 303 | 24,501 |
| Chlorophyll 0–200 m | −3.4% [−5.6, −0.7] | −0.2% [−3.2, +4.0] | −1.8% [−5.2, +2.9] | cannot be read | 301 | 23,897 |
| Satellite backscattering at the floats | −2.8% [−4.1, −1.1] | +3.1% [+1.8, +4.9] | +1.7% [+0.1, +4.3] | 85% [6–251%] | 314 | 29,732 |
| Backscattering 0–20 m (700 nm) | −7.0% [−7.9, −4.2] | −2.4% [−10.7, +3.9] | −4.6% [−11.0, −0.9] | cannot be read | 255 | 19,194 |
| Backscattering 0–200 m (700 nm) | −2.6% [−3.7, −0.9] | −2.9% [−9.9, +1.5] | −3.1% [−8.5, −0.4] | cannot be read | 255 | 19,192 |

![Floats](figures/fig4_water.png)

| Waters | Measure | In a heatwave | Mean of 72 days after a passage | Share given back | Floats |
| --- | --- | --- | --- | --- | --- |
| without the North Indian | Chlorophyll 0–20 m | −16.2% [−20.5, −9.5] | −0.6% [−6.2, +11.5] | cannot be read | 251 |
| without the North Indian | Chlorophyll 0–200 m | −2.1% [−5.0, +1.9] | −1.6% [−4.5, +4.1] | cannot be read | 250 |
| without the North Indian | Backscattering 0–20 m (700 nm) | −6.1% [−7.2, −2.4] | −4.7% [−12.1, 0.0] | cannot be read | 229 |
| without the North Indian | Backscattering 0–200 m (700 nm) | −2.2% [−3.2, 0.0] | −2.5% [−8.9, +1.1] | cannot be read | 229 |
| North Indian | Chlorophyll 0–20 m | −36.3% [−44.0, −25.7] | +15.1% [−5.2, +47.1] | cannot be read | 53 |
| North Indian | Chlorophyll 0–200 m | −7.6% [−11.5, −3.0] | −0.8% [−9.6, +8.7] | cannot be read | 52 |
| North Indian | Backscattering 0–20 m (700 nm) | −13.3% [−16.7, −5.6] | −3.9% [−16.7, +9.2] | cannot be read | 26 |
| North Indian | Backscattering 0–200 m (700 nm) | −5.7% [−8.4, −2.0] | −5.9% [−14.5, +0.9] | cannot be read | 26 |
| six oceans, normal as planned | Chlorophyll 0–20 m | −20.9% [−23.8, −15.9] | +3.7% [−3.3, +13.7] | cannot be read | 303 |
| six oceans, normal as planned | Chlorophyll 0–200 m | −3.4% [−5.5, −0.7] | −1.8% [−5.2, +3.0] | cannot be read | 301 |
| six oceans, normal as planned | Backscattering 0–20 m (700 nm) | −7.0% [−7.9, −4.2] | −4.6% [−10.9, −0.8] | cannot be read | 255 |
| six oceans, normal as planned | Backscattering 0–200 m (700 nm) | −2.6% [−3.6, −0.9] | −3.1% [−8.5, −0.4] | cannot be read | 255 |

Over all profiles a cubic metre of 0–200 m holds 1.85 times as much chlorophyll as one of 0–20 m, and 0.85 times as much backscattering (geometric means over the floats): mixing alone raises chlorophyll at the surface and lowers backscattering there.

## 9b. The lid itself

What both extremes do to the layers of the sea, from the same floats and the same two regressions.

| Waters | Measure | Usual, no heatwave | In a heatwave | First 24 days after a passage | Mean of 72 days | Cyclones undo | Floats | Values |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| six oceans | Mixed layer (m; changes in %) | 32.5 | −9.9% [−13.3, −6.6] | +1.1% [−6.3, +6.6] | 0.0% [−6.4, +6.0] | cannot be read | 328 | 27,296 |
| six oceans | Density step, 0–20 to 200 m (kg m⁻³) | 2.66 | +0.31 [+0.22, +0.34] | −0.06 [−0.11, +0.01] | −0.04 [−0.13, +0.06] | cannot be read | 328 | 27,266 |
| six oceans | Nitrate, 0–100 m (µmol kg⁻¹) | 2.42 | −0.29 [−0.49, −0.06] | +0.06 [−0.18, +0.23] | +0.02 [−0.30, +0.17] | cannot be read | 182 | 12,626 |
| six oceans | Depth of the nitrate (m) | 111.9 | +2.8 [+0.4, +6.4] | −1.0 [−3.4, +1.7] | −0.5 [−2.6, +3.6] | cannot be read | 184 | 12,821 |
| without the North Indian | Mixed layer (m; changes in %) | 32.5 | −9.0% [−12.8, −4.6] | +4.1% [−3.8, +9.3] | +0.6% [−6.2, +8.0] | cannot be read | 274 | 21,024 |
| without the North Indian | Density step, 0–20 to 200 m (kg m⁻³) | 2.66 | +0.33 [+0.24, +0.36] | −0.06 [−0.10, +0.01] | −0.03 [−0.11, +0.09] | cannot be read | 274 | 20,991 |
| without the North Indian | Nitrate, 0–100 m (µmol kg⁻¹) | 2.42 | −0.32 [−0.51, −0.06] | +0.06 [−0.19, +0.21] | +0.05 [−0.25, +0.18] | cannot be read | 173 | 12,264 |
| without the North Indian | Depth of the nitrate (m) | 111.9 | +2.9 [+0.1, +6.4] | −1.1 [−3.4, +1.7] | −0.6 [−2.6, +3.5] | cannot be read | 175 | 12,456 |

Written down before: in a heatwave a thinner mixed layer, a larger density step, less nitrate and nitrate further down; after a cyclone the opposite, more so in the first 24 days; cyclones undo less than heatwaves do, for the mixed layer and the density step.

After a passage, by distance from the track (six oceans; intervals from the draws of years alone):

| Measure | Distance | Days 0–8 | Days 8–16 | Days 16–24 |
| --- | --- | --- | --- | --- |
| Mixed layer (changes in %) | 0–100 km | +4.4% [−1.7, +9.4] | −2.6% [−10.0, +2.8] | −5.2% [−13.1, +2.7] |
| Mixed layer (changes in %) | 100–200 km | +9.6% [+1.5, +16.9] | −0.7% [−12.4, +8.0] | +5.2% [−9.0, +16.7] |
| Mixed layer (changes in %) | 200–300 km | +8.5% [+4.7, +14.1] | −2.3% [−8.8, +4.4] | −6.0% [−10.5, +0.2] |
| Density step, 0–20 to 200 m (kg m⁻³) | 0–100 km | −0.12 [−0.17, −0.07] | −0.10 [−0.16, −0.01] | −0.07 [−0.14, +0.03] |
| Density step, 0–20 to 200 m (kg m⁻³) | 100–200 km | −0.11 [−0.16, −0.06] | −0.05 [−0.07, −0.01] | −0.04 [−0.10, +0.03] |
| Density step, 0–20 to 200 m (kg m⁻³) | 200–300 km | −0.01 [−0.09, +0.05] | −0.05 [−0.14, +0.03] | 0.00 [−0.09, +0.09] |
| Nitrate, 0–100 m (µmol kg⁻¹) | 0–100 km | +0.05 [−0.25, +0.17] | +0.16 [−0.29, +0.53] | +0.37 [−0.20, +0.54] |
| Nitrate, 0–100 m (µmol kg⁻¹) | 100–200 km | +0.13 [0.00, +0.29] | +0.21 [+0.01, +0.41] | +0.07 [−0.28, +0.28] |
| Nitrate, 0–100 m (µmol kg⁻¹) | 200–300 km | −0.07 [−0.61, +0.23] | −0.27 [−0.75, +0.13] | 0.00 [−0.42, +0.32] |
| Depth of the nitrate (m) | 0–100 km | −0.6 [−4.7, +1.7] | +2.5 [−2.2, +6.1] | −2.1 [−7.9, +2.4] |
| Depth of the nitrate (m) | 100–200 km | −1.5 [−4.0, +1.6] | −5.2 [−7.7, −1.8] | −1.6 [−6.7, +2.3] |
| Depth of the nitrate (m) | 200–300 km | +0.3 [−2.0, +3.2] | 0.0 [−2.6, +3.6] | −1.1 [−3.9, +3.2] |

**How much of the change in chlorophyll goes with the lid?** The regressions of the chlorophyll once more with density step and mixed layer as terms, on the same values:

| Waters | Change | Without the lid | With the lid as a term | Goes with the lid | Values |
| --- | --- | --- | --- | --- | --- |
| six oceans | Chlorophyll 0–20 m, in a heatwave | −21.2% [−24.1, −16.3] | −15.6% [−19.8, −10.0] | 28% [19–42%] | 23,990 |
| six oceans | Chlorophyll 0–20 m, after a passage, mean of 72 days | +3.6% [−1.4, +10.8] | +1.7% [−3.6, +9.1] | cannot be read | 23,990 |
| six oceans | Chlorophyll 0–200 m, in a heatwave | −3.5% [−5.2, −1.4] | −3.0% [−5.1, −1.0] | 14% [−5 to 41%] | 23,394 |
| six oceans | Chlorophyll 0–200 m, after a passage, mean of 72 days | −1.7% [−3.6, +0.9] | −2.4% [−4.0, −0.3] | cannot be read | 23,394 |
| without the North Indian | Chlorophyll 0–20 m, in a heatwave | −16.2% [−20.5, −9.6] | −11.1% [−16.9, −4.1] | 34% [16–59%] | 18,313 |
| without the North Indian | Chlorophyll 0–20 m, after a passage, mean of 72 days | −0.7% [−5.1, +8.2] | −2.0% [−6.1, +5.9] | cannot be read | 18,313 |
| without the North Indian | Chlorophyll 0–200 m, in a heatwave | −2.2% [−3.8, 0.0] | −2.3% [−4.3, −0.3] | −2% [−222 to 88%] | 17,957 |
| without the North Indian | Chlorophyll 0–200 m, after a passage, mean of 72 days | −1.5% [−2.9, +1.3] | −1.9% [−3.2, +0.9] | cannot be read | 17,957 |

Written down before: with the lid among the terms both effects at 0–20 m are smaller.

![The lid](figures/fig8_lid.png)

## 9c. Moved or gone

The same two regressions for seven layers of the upper 200 m, each a part of the float's own usual column, so that the layers add up.

| Waters | Layer | Usual share of the column | In a heatwave: % of the column | % of the layer | First 24 days after a passage: % of the column | % of the layer | Mean of 72 days: % of the column | % of the layer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| six oceans | 0–20 m | 11% | −2.9% [−3.8, −2.1] | −27.8% [−36.2, −20.3] | +1.1% [−0.2, +3.1] | +10.9% [−2.0, +28.9] | −0.5% [−2.3, +1.6] | −4.7% [−21.9, +15.4] |
| six oceans | 20–40 m | 13% | −2.5% [−3.4, −1.5] | −19.7% [−27.1, −11.8] | +1.1% [+0.1, +2.6] | +9.0% [+0.7, +20.6] | −0.7% [−2.0, +1.2] | −5.2% [−15.6, +9.1] |
| six oceans | 40–60 m | 16% | −0.9% [−1.8, +0.3] | −5.7% [−11.2, +2.1] | −0.1% [−1.1, +1.0] | −0.5% [−6.8, +6.5] | −0.3% [−1.4, +1.1] | −2.1% [−8.5, +6.6] |
| six oceans | 60–80 m | 16% | +0.4% [−0.1, +1.3] | +2.5% [−0.5, +7.8] | −0.9% [−1.8, +0.4] | −5.5% [−11.3, +2.3] | −0.4% [−1.9, +0.9] | −2.8% [−11.7, +5.7] |
| six oceans | 80–100 m | 15% | +0.6% [0.0, +1.4] | +4.2% [+0.2, +9.5] | −0.4% [−1.2, +0.4] | −2.7% [−8.4, +2.9] | −0.1% [−1.1, +0.8] | −0.4% [−7.5, +5.8] |
| six oceans | 100–150 m | 27% | +1.1% [+0.3, +1.8] | +3.8% [+1.1, +6.7] | −0.4% [−1.9, +1.3] | −1.3% [−6.8, +4.6] | +0.2% [−1.4, +1.6] | +0.7% [−5.0, +5.7] |
| six oceans | 150–200 m | 10% | 0.0% [−0.5, +0.4] | +0.3% [−5.3, +4.3] | −0.3% [−1.1, +0.4] | −3.3% [−11.2, +3.6] | 0.0% [−0.8, +0.7] | −0.4% [−8.0, +7.1] |
| six oceans | **0–60 m** | 39% | −6.3% [−8.3, −3.8] | −16.2% [−21.2, −9.6] | +2.2% [−0.1, +5.5] | +5.6% [−0.2, +14.0] | −1.5% [−4.9, +3.2] | −3.8% [−12.6, +8.1] |
| six oceans | **60–200 m** | 68% | +2.1% [+1.0, +3.8] | +3.1% [+1.4, +5.6] | −2.0% [−3.9, 0.0] | −2.9% [−5.7, 0.0] | −0.4% [−2.6, +1.5] | −0.5% [−3.9, +2.2] |
| six oceans | **0–200 m** | 108% | −4.2% [−6.0, −1.9] | −3.9% [−5.5, −1.8] | +0.2% [−2.4, +4.2] | +0.2% [−2.2, +3.9] | −1.8% [−4.9, +2.2] | −1.7% [−4.6, +2.1] |
| without the North Indian | 0–20 m | 8% | −1.7% [−2.4, −1.0] | −22.6% [−31.5, −13.3] | +0.1% [−0.7, +0.8] | +1.4% [−9.9, +10.5] | −0.2% [−1.0, +0.7] | −2.7% [−12.7, +9.0] |
| without the North Indian | 20–40 m | 9% | −1.9% [−2.9, −0.9] | −20.9% [−31.9, −9.5] | −0.1% [−1.6, +0.7] | −1.5% [−17.2, +7.2] | −0.8% [−2.0, +0.6] | −8.7% [−22.2, +6.9] |
| without the North Indian | 40–60 m | 13% | −1.1% [−1.8, 0.0] | −8.9% [−14.6, +0.2] | −0.3% [−1.5, +1.0] | −2.2% [−11.5, +7.9] | −0.7% [−1.8, +1.0] | −5.6% [−14.1, +8.3] |
| without the North Indian | 60–80 m | 15% | −0.1% [−0.6, +1.0] | −0.3% [−4.2, +6.3] | −0.5% [−1.4, +0.8] | −3.3% [−9.2, +5.2] | −0.4% [−1.6, +1.2] | −2.5% [−10.6, +7.7] |
| without the North Indian | 80–100 m | 16% | +0.3% [−0.3, +1.3] | +2.1% [−1.6, +7.8] | −0.3% [−1.4, +0.6] | −1.8% [−8.5, +3.9] | +0.2% [−1.1, +1.1] | +0.9% [−6.6, +6.9] |
| without the North Indian | 100–150 m | 34% | +1.1% [+0.1, +2.1] | +3.2% [+0.2, +6.3] | −0.5% [−2.4, +1.6] | −1.3% [−7.2, +4.8] | +0.3% [−1.7, +2.2] | +0.9% [−5.2, +6.4] |
| without the North Indian | 150–200 m | 12% | +0.1% [−0.6, +0.6] | +0.7% [−4.9, +4.7] | −0.5% [−1.6, +0.3] | −4.5% [−13.9, +2.4] | −0.2% [−1.3, +0.8] | −1.4% [−11.1, +6.5] |
| without the North Indian | **0–60 m** | 29% | −4.8% [−6.9, −2.2] | −16.2% [−23.7, −7.5] | −0.3% [−3.3, +2.0] | −1.1% [−11.3, +7.0] | −1.7% [−4.3, +2.1] | −5.8% [−14.8, +7.2] |
| without the North Indian | **60–200 m** | 77% | +1.4% [+0.2, +3.4] | +1.9% [+0.2, +4.4] | −1.8% [−4.0, +0.3] | −2.3% [−5.2, +0.4] | −0.1% [−2.7, +2.0] | −0.1% [−3.5, +2.6] |
| without the North Indian | **0–200 m** | 106% | −3.3% [−5.3, −0.5] | −3.1% [−5.0, −0.4] | −2.1% [−5.6, +1.0] | −2.0% [−5.2, +0.9] | −1.8% [−4.9, +2.5] | −1.7% [−4.6, +2.3] |

300 floats, 23,807 values; usual column 25 mg m⁻². Of what heatwaves take above 60 m, 33% [19–51%] is found again between 60 and 200 m (interval from the draws of years alone).

Written down before: in a heatwave every layer down to 80 m loses, most strongly at the top in percent of its own, and below 100 m nothing is clear; in the first 24 days after a cyclone 0–60 m gains and 60–200 m loses.

## 10. Reach since 1982

Share of waters and days in a heatwave / within 72 days of a passage / in a cold spell.

| Ocean | 1982–1996 | 1997–2011 | 2012–2025 | Heatwaves, points per decade | Cyclones, points per decade | Cold spells, points per decade |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | 1.9% / 7.5% / 13.4% | 4.7% / 7.3% / 5.2% | 16.0% / 9.3% / 2.1% | +2.8 [+1.4, +4.3] | +0.6 [−0.2, +1.3] | −3.0 [−4.3, −2.0] |
| South Indian | 2.6% / 13.5% / 14.6% | 5.7% / 12.3% / 6.3% | 14.6% / 13.7% / 2.6% | +3.2 [+2.2, +4.2] | +0.1 [−0.8, +1.0] | −4.0 [−4.9, −2.8] |
| Western Pacific | 1.4% / 35.8% / 16.3% | 5.0% / 28.0% / 4.6% | 15.4% / 26.9% / 2.2% | +3.5 [+2.4, +4.8] | −3.4 [−5.0, −1.2] | −4.1 [−5.1, −3.0] |
| South Pacific | 1.8% / 9.7% / 19.4% | 6.8% / 9.0% / 5.8% | 14.7% / 8.2% / 1.9% | +3.4 [+2.4, +4.8] | −0.4 [−1.2, +0.3] | −5.1 [−6.5, −3.5] |
| Eastern Pacific | 3.1% / 20.7% / 9.5% | 3.0% / 13.6% / 9.8% | 15.3% / 19.5% / 2.5% | +2.0 [+0.7, +3.8] | −1.0 [−2.4, +0.6] | −2.3 [−3.1, −1.6] |
| North Atlantic | 1.2% / 10.3% / 16.0% | 5.7% / 16.0% / 5.1% | 19.0% / 16.5% / 1.1% | +3.4 [+2.3, +4.6] | +2.5 [+1.1, +3.7] | −4.0 [−5.5, −3.0] |
| All six | 2.1% / 17.1% / 15.0% | 5.2% / 14.9% / 6.3% | 15.7% / 16.2% / 2.1% | +3.3 [+2.1, +4.6] | −0.4 [−0.9, +0.1] | −4.3 [−4.9, −3.5] |

Trends are Theil–Sen slopes with 95% intervals.

![Since 1982](figures/fig5_since_1982.png)

## 11. Hospitable water

The same balance once more, counted in km² (Addendum F of the plan). Water is called hospitable when its chlorophyll lies above the median of its ocean, so half of what was seen is hospitable. It is a name for the richer half and says nothing about the needs of a species.

| Ocean | Usually hospitable (million km²) | Chlorophyll above (mg m⁻³) | In a heatwave (points) | After a passage, mean of 72 days and 300 km (points) | Heatwaves take (1,000 km² on an average day) | Cyclones add | Share given back | Share in chlorophyll |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| North Indian | 3.6 (51%) | 0.209 | −15.7 [−17.5, −13.4] | +6.5 [+3.6, +9.2] | −116 [−174, −69] | +38 [+21, +52] | **32% [16–61%]** | 28% [15–49%] |
| South Indian | 13.0 (50%) | 0.093 | −5.9 [−7.7, −3.7] | +4.5 [+2.9, +6.1] | −158 [−243, −82] | +150 [+97, +208] | **95% [56–187%]** | 73% [46–130%] |
| Western Pacific | 10.5 (52%) | 0.058 | −8.5 [−10.1, −7.0] | +3.2 [+1.1, +5.5] | −180 [−239, −126] | +170 [+56, +308] | **94% [28–217%]** | 65% [31–122%] |
| South Pacific | 11.3 (50%) | 0.069 | −5.6 [−8.0, −2.9] | +1.3 [−0.7, +3.1] | −137 [−227, −62] | +24 [−13, +59] | **cannot be read** | cannot be read |
| Eastern Pacific | 11.6 (51%) | 0.080 | −6.0 [−8.3, −3.8] | +1.7 [−0.6, +3.7] | −122 [−186, −70] | +63 [−23, +147] | **cannot be read** | 37% [5–83%] |
| North Atlantic | 10.4 (52%) | 0.086 | −7.2 [−8.9, −5.7] | +2.4 [+1.4, +3.5] | −179 [−268, −105] | +78 [+43, +119] | **44% [22–83%]** | 21% [6–39%] |
| **All six** | 60.4 (51%) |  |  |  | −892 [−1195, −617] | +522 [+387, +668] | **59% [38–92%]** | 40% [28–60%] |

The two halves of the record, and the richest quarter of the waters instead of the richer half:

| Ocean | Heatwaves take, 1998–2011 | 2012–2025 | Cyclones add, 1998–2011 | 2012–2025 | Share given back, 1998–2011 | 2012–2025 | Change | Share, richest quarter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| North Indian | −41 [−59, −26] | −191 [−288, −113] | +39 [+22, +57] | +37 [+13, +62] | 96% [50–173%] | 19% [6–42%] | −77 [−153, −25] points | 28% [14–49%] |
| South Indian | −63 [−118, −22] | −254 [−401, −128] | +119 [+58, +199] | +180 [+99, +270] | 188% [84–579%] | 71% [34–159%] | −117 [−505, +11] points | 43% [23–78%] |
| Western Pacific | −109 [−160, −69] | −253 [−347, −171] | +227 [+48, +442] | +115 [+10, +217] | 208% [37–554%] | 45% [4–106%] | −163 [−521, +16] points | 61% [24–120%] |
| South Pacific | −80 [−159, −13] | −195 [−344, −66] | +11 [−31, +55] | +35 [−23, +93] | cannot be read | cannot be read | cannot be told | 30% [0–98%] |
| Eastern Pacific | −50 [−77, −25] | −194 [−305, −102] | +35 [−61, +128] | +90 [−52, +215] | cannot be read | cannot be read | cannot be told | cannot be read |
| North Atlantic | −104 [−194, −45] | −251 [−413, −142] | +118 [+66, +177] | +43 [+7, +79] | 114% [65–229%] | 17% [2–40%] | −97 [−210, −42] points | cannot be read |
| **All six** | −447 [−681, −271] | −1338 [−1815, −920] | +549 [+372, +740] | +499 [+317, +691] | 123% [65–246%] | 37% [22–64%] | −86 [−209, −24] points | 37% [19–64%] |

Written down before: heatwaves take hospitable water in all six oceans, clearly (yes); in the North Indian Ocean the step lies between 10 and 20 points (yes, −15.7); cyclones add some in every ocean (yes; clearly so in North Indian, South Indian, Western Pacific and North Atlantic); for all six together the share lies between 25 and 60% (yes, 59%), clearly below 100% (yes), and is lower in the second half (yes).

The rule for the paper: does the share lie outside the interval of the share in chlorophyll, 40% [28–60%]? No: 58.5% against an upper end of 59.8%.

![Hospitable water](figures/fig9_zones.png)

## 12. The timeline

How the loss builds up and how long it stays (Addendum G of the plan). Every day has its place in the life of each heatwave near it; every place is one term of the heatwave regression. All six oceans together, each counting by its heatwave area and days.

**Chlorophyll, by the length of the heatwave**

| When | Short (5–15 days) | Medium (16–40) | Long (more than 40) | All in one curve |
| --- | --- | --- | --- | --- |
| 25–32 days before the start | −2.5% [−3.1, −1.8] | −2.6% [−3.7, −1.4] | −3.7% [−6.1, −1.2] | −2.5% [−3.1, −1.7] |
| 17–24 days before the start | −2.4% [−3.0, −1.9] | −2.6% [−3.6, −1.6] | −3.7% [−5.6, −1.8] | −2.3% [−2.9, −1.7] |
| 9–16 days before the start | −3.0% [−3.6, −2.5] | −3.9% [−5.1, −2.7] | −5.5% [−7.4, −3.4] | −3.0% [−3.7, −2.4] |
| 1–8 days before the start | −4.2% [−4.7, −3.8] | −5.4% [−6.3, −4.4] | −7.4% [−9.4, −5.5] | −4.2% [−4.8, −3.6] |
| days 1–8 of the heatwave |  | −9.5% [−10.6, −8.5] | −12.4% [−14.6, −10.3] |  |
| days 9–16 of the heatwave |  |  | −13.2% [−15.3, −11.2] |  |
| days 17–24 of the heatwave |  |  | −13.3% [−15.3, −11.4] |  |
| days 25–32 of the heatwave |  |  | −12.6% [−14.5, −10.6] |  |
| in the heatwave (medium, long: the days between) | −8.0% [−8.5, −7.4] | −10.1% [−11.2, −9.1] | −15.0% [−17.7, −12.8] | −10.2% [−11.3, −9.1] |
| its last 8 days |  | −7.5% [−8.2, −6.8] | −8.5% [−9.8, −7.3] |  |
| 1–8 days after the end | −2.2% [−2.7, −1.8] | −1.3% [−2.0, −0.6] | −3.4% [−4.8, −1.9] | −1.5% [−2.0, −1.0] |
| 9–16 days after the end | −1.2% [−1.6, −0.8] | −1.3% [−2.0, −0.5] | −3.4% [−4.8, −1.9] | −1.3% [−1.8, −0.8] |
| 17–24 days after the end | −1.3% [−1.7, −0.8] | −1.4% [−2.0, −0.7] | −3.6% [−4.9, −2.4] | −1.3% [−1.7, −0.8] |
| 25–32 days after the end | −1.3% [−1.7, −0.9] | −1.5% [−2.1, −0.8] | −3.2% [−4.7, −2.0] | −1.3% [−1.7, −0.9] |
| 33–40 days after the end | −1.3% [−1.7, −0.8] | −1.3% [−1.9, −0.7] | −3.2% [−4.7, −1.9] | −1.3% [−1.7, −0.8] |
| 41–48 days after the end | −1.1% [−1.5, −0.7] | −1.4% [−2.0, −0.7] | −2.8% [−4.3, −1.7] | −1.2% [−1.6, −0.8] |
| 49–56 days after the end | −1.0% [−1.4, −0.7] | −1.4% [−2.2, −0.6] | −2.4% [−4.2, −1.0] | −1.2% [−1.6, −0.7] |
| 57–64 days after the end | −1.1% [−1.5, −0.7] | −1.3% [−1.9, −0.6] | −2.2% [−3.8, −1.0] | −1.1% [−1.6, −0.7] |
| 65–72 days after the end | −1.5% [−2.0, −1.0] | −1.6% [−2.3, −1.0] | −2.4% [−4.5, −0.8] | −1.5% [−2.1, −1.1] |

**Chlorophyll, by how the heatwave ends**

| When | No storm at the end | A storm at the end | Difference |
| --- | --- | --- | --- |
| 25–32 days before the start | −2.5% [−3.2, −1.8] | −0.1% [−1.7, +1.8] | +2.6% [+1.1, +4.5] |
| 17–24 days before the start | −2.4% [−3.1, −1.8] | +0.1% [−1.1, +1.4] | +2.7% [+1.6, +3.9] |
| 9–16 days before the start | −3.5% [−4.3, −2.8] | −0.7% [−1.9, +0.8] | +3.0% [+1.9, +4.5] |
| 1–8 days before the start | −4.6% [−5.2, −3.9] | −1.3% [−2.8, +0.3] | +3.7% [+2.3, +5.2] |
| in the heatwave, before its last 8 days | −12.1% [−13.4, −10.8] | −8.0% [−10.6, −4.3] | +4.9% [+2.4, +8.7] |
| its last 8 days | −7.6% [−8.1, −7.0] | −3.5% [−5.0, −2.0] | +4.6% [+3.4, +6.0] |
| 1–8 days after the end | −2.4% [−3.0, −1.9] | +8.7% [+7.7, +9.9] | +11.5% [+10.6, +12.6] |
| 9–16 days after the end | −1.2% [−1.7, −0.7] | +6.6% [+5.6, +7.8] | +7.9% [+6.9, +9.1] |
| 17–24 days after the end | −1.4% [−1.8, −0.9] | +4.4% [+3.5, +5.5] | +5.9% [+5.1, +7.0] |
| 25–32 days after the end | −1.4% [−1.8, −0.9] | +3.3% [+2.5, +4.3] | +4.7% [+4.0, +5.7] |
| 33–40 days after the end | −1.3% [−1.7, −0.8] | +2.5% [+1.7, +3.5] | +3.9% [+3.1, +4.9] |
| 41–48 days after the end | −1.2% [−1.6, −0.8] | +2.4% [+1.4, +3.5] | +3.7% [+2.7, +4.7] |
| 49–56 days after the end | −1.2% [−1.7, −0.7] | +2.5% [+1.4, +3.6] | +3.7% [+2.8, +4.6] |
| 57–64 days after the end | −1.2% [−1.6, −0.7] | +1.8% [+0.9, +2.7] | +3.0% [+2.2, +3.9] |
| 65–72 days after the end | −1.6% [−2.2, −1.1] | +1.8% [+0.8, +2.9] | +3.5% [+2.3, +4.7] |

**Hospitable water, in points, by the length of the heatwave**

| When | Short (5–15 days) | Medium (16–40) | Long (more than 40) | All in one curve |
| --- | --- | --- | --- | --- |
| 25–32 days before the start | −1.7 [−2.2, −1.0] | −1.9 [−3.0, −0.9] | −2.7 [−4.8, −1.0] | −1.6 [−2.3, −0.9] |
| 17–24 days before the start | −1.7 [−2.2, −1.1] | −2.0 [−2.9, −1.1] | −2.8 [−4.4, −1.4] | −1.6 [−2.2, −1.0] |
| 9–16 days before the start | −2.0 [−2.4, −1.5] | −2.9 [−3.9, −1.9] | −4.1 [−5.8, −2.7] | −2.0 [−2.5, −1.4] |
| 1–8 days before the start | −2.7 [−3.0, −2.3] | −3.7 [−4.6, −2.9] | −5.3 [−7.0, −3.8] | −2.6 [−3.1, −2.2] |
| days 1–8 of the heatwave |  | −6.2 [−7.2, −5.3] | −8.5 [−10.8, −6.7] |  |
| days 9–16 of the heatwave |  |  | −8.8 [−10.8, −6.8] |  |
| days 17–24 of the heatwave |  |  | −8.6 [−10.4, −6.7] |  |
| days 25–32 of the heatwave |  |  | −7.8 [−9.3, −5.7] |  |
| in the heatwave (medium, long: the days between) | −4.7 [−5.2, −4.3] | −6.2 [−7.2, −5.1] | −10.5 [−12.7, −7.9] | −6.5 [−7.5, −5.2] |
| its last 8 days |  | −4.1 [−4.8, −3.3] | −4.1 [−5.5, −2.5] |  |
| 1–8 days after the end | −0.9 [−1.3, −0.5] | −0.2 [−0.8, +0.4] | −1.3 [−2.4, 0.0] | −0.3 [−0.7, +0.1] |
| 9–16 days after the end | −0.5 [−0.9, −0.2] | −0.6 [−1.3, +0.1] | −1.7 [−3.0, −0.2] | −0.6 [−1.0, −0.2] |
| 17–24 days after the end | −0.7 [−1.0, −0.4] | −0.8 [−1.4, −0.2] | −2.4 [−3.2, −1.2] | −0.7 [−1.0, −0.4] |
| 25–32 days after the end | −0.7 [−1.0, −0.4] | −1.1 [−1.6, −0.5] | −2.3 [−3.2, −1.1] | −0.8 [−1.1, −0.4] |
| 33–40 days after the end | −0.8 [−1.0, −0.5] | −0.9 [−1.5, −0.3] | −2.4 [−3.6, −1.2] | −0.8 [−1.1, −0.5] |
| 41–48 days after the end | −0.7 [−1.0, −0.4] | −1.2 [−1.8, −0.4] | −2.2 [−3.2, −1.1] | −0.8 [−1.2, −0.5] |
| 49–56 days after the end | −0.7 [−1.0, −0.3] | −1.3 [−1.9, −0.4] | −2.3 [−3.3, −1.2] | −0.8 [−1.3, −0.3] |
| 57–64 days after the end | −0.8 [−1.1, −0.4] | −1.2 [−1.8, −0.5] | −2.0 [−3.0, −1.1] | −0.9 [−1.2, −0.5] |
| 65–72 days after the end | −1.1 [−1.4, −0.7] | −1.7 [−2.3, −1.0] | −2.2 [−3.2, −1.1] | −1.2 [−1.6, −0.8] |

**Hospitable water, in points, by how the heatwave ends**

| When | No storm at the end | A storm at the end | Difference |
| --- | --- | --- | --- |
| 25–32 days before the start | −1.6 [−2.3, −1.0] | 0.0 [−1.1, +1.1] | +1.7 [+0.7, +2.8] |
| 17–24 days before the start | −1.7 [−2.2, −1.1] | 0.0 [−0.7, +0.7] | +1.7 [+1.0, +2.4] |
| 9–16 days before the start | −2.4 [−3.0, −1.7] | −0.4 [−1.3, +0.6] | +2.0 [+1.1, +2.9] |
| 1–8 days before the start | −2.9 [−3.4, −2.5] | −0.9 [−2.0, +0.2] | +2.1 [+1.1, +3.2] |
| in the heatwave, before its last 8 days | −8.2 [−9.4, −6.6] | −5.1 [−6.4, −2.7] | +3.2 [+2.0, +5.2] |
| its last 8 days | −4.2 [−4.7, −3.6] | −1.3 [−2.4, −0.2] | +3.0 [+2.0, +4.0] |
| 1–8 days after the end | −1.0 [−1.4, −0.6] | +6.6 [+5.5, +7.6] | +7.5 [+6.6, +8.4] |
| 9–16 days after the end | −0.5 [−0.9, −0.1] | +5.2 [+4.2, +6.3] | +5.7 [+4.8, +6.6] |
| 17–24 days after the end | −0.8 [−1.1, −0.4] | +3.6 [+2.6, +4.7] | +4.4 [+3.4, +5.4] |
| 25–32 days after the end | −0.8 [−1.1, −0.5] | +2.9 [+2.1, +3.7] | +3.6 [+3.0, +4.4] |
| 33–40 days after the end | −0.8 [−1.1, −0.5] | +2.5 [+1.6, +3.4] | +3.3 [+2.4, +4.1] |
| 41–48 days after the end | −0.9 [−1.2, −0.5] | +2.1 [+1.3, +3.0] | +3.0 [+2.2, +3.7] |
| 49–56 days after the end | −0.9 [−1.3, −0.4] | +2.2 [+1.3, +3.0] | +3.0 [+2.3, +3.7] |
| 57–64 days after the end | −0.9 [−1.2, −0.5] | +1.4 [+0.5, +2.4] | +2.3 [+1.5, +3.1] |
| 65–72 days after the end | −1.2 [−1.7, −0.8] | +1.4 [+0.1, +2.7] | +2.6 [+1.4, +3.8] |

**The cyclone on the same axis**, mean over 300 km:

| Passage | Chlorophyll | Hospitable water (points) |
| --- | --- | --- |
| 25–32 days before | −0.2% [−0.6, +0.2] | −0.2 [−0.9, +0.5] |
| 17–24 days before | −0.2% [−0.8, +0.4] | −0.2 [−1.2, +0.8] |
| 9–16 days before | +0.3% [−0.5, +1.1] | 0.0 [−1.2, +1.2] |
| 1–8 days before | −0.1% [−1.0, +0.8] | 0.0 [−1.2, +1.3] |
| 0–7 days after | +8.5% [+7.7, +9.3] | +6.5 [+5.7, +7.3] |
| 8–15 days after | +8.7% [+7.8, +9.6] | +6.6 [+5.6, +7.6] |
| 16–23 days after | +3.6% [+2.9, +4.3] | +3.0 [+2.2, +3.7] |
| 24–31 days after | +2.5% [+1.8, +3.3] | +2.3 [+1.7, +3.1] |
| 32–39 days after | +1.9% [+1.1, +2.7] | +1.8 [+0.9, +2.8] |
| 40–47 days after | +1.7% [+0.8, +2.6] | +1.7 [+0.8, +2.6] |
| 48–55 days after | +1.4% [+0.4, +2.3] | +1.6 [+0.6, +2.6] |
| 56–63 days after | +1.1% [+0.2, +1.9] | +1.3 [+0.3, +2.2] |
| 64–71 days after | +1.1% [+0.2, +2.0] | +1.2 [+0.1, +2.2] |

**Read off by the rules of the plan**

| Measure | Heatwaves | In the heatwave, all days | Less than half of the loss left within (days) | Clearly below zero for | Loss of the 72 days after, part of the loss during (below 0: a gain) | Loss 25–32 days before, part of the loss during |
| --- | --- | --- | --- | --- | --- | --- |
| Chlorophyll | Short (5–15 days) | −8.0% [−8.5, −7.4] | 8 [8–8] | 72 days | 143% [106–177%] | 30% [23–36%] |
|  | Medium (16–40) | −9.0% [−9.9, −8.1] | 8 [8–8] | 72 days | 45% [28–59%] | 27% [16–38%] |
|  | Long (more than 40) | −13.4% [−15.3, −11.7] | 8 [8–16] | 72 days | 20% [12–27%] | 26% [9–41%] |
|  | All in one curve | −10.2% [−11.3, −9.1] | 8 [8–8] | 72 days | 55% [40–70%] | 23% [17–28%] |
|  | No storm at the end | −10.1% [−10.9, −9.1] | 8 [8–8] | 72 days | 62% [46–77%] | 24% [18–29%] |
|  | A storm at the end | −6.1% [−7.9, −3.5] | 8 [8–8] | not at all | −259% [−514 to −177%] | 1% [−44 to 23%] |
| Hospitable water | Short (5–15 days) | −4.7 [−5.2, −4.3] | 8 [8–8] | 72 days | 144% [95–185%] | 35% [23–45%] |
|  | Medium (16–40) | −5.5 [−6.3, −4.7] | 8 [8–8] | not at all | 54% [26–74%] | 34% [17–50%] |
|  | Long (more than 40) | −8.9 [−10.6, −6.9] | 8 [8–8] | not at all | 22% [13–31%] | 30% [12–52%] |
|  | All in one curve | −6.5 [−7.5, −5.2] | 8 [8–8] | not at all | 54% [34–72%] | 25% [15–35%] |
|  | No storm at the end | −6.3 [−7.2, −5.3] | 8 [8–8] | 72 days | 63% [41–81%] | 26% [16–35%] |
|  | A storm at the end | −3.4 [−4.5, −1.8] | 8 [8–8] | not at all | −397% [−778 to −272%] | −1% [−54 to 26%] |

Long heatwaves: how the loss builds up.

| Measure | Full loss, from day 33 on | There in the first 8 days | Half there within (days) | Days 25–32 less days 1–8 |
| --- | --- | --- | --- | --- |
| Chlorophyll | −13.8% [−16.2, −11.9] | 89% [73–104%] | 8 [8–8] | +0.2% [−0.8, +1.0] |
| Hospitable water | −9.3 [−11.2, −7.0] | 92% [81–120%] | 8 [8–8] | −0.8 [−2.7, +0.4] |

Ocean by ocean, chlorophyll, all heatwaves in one curve:

| Ocean | 25–32 days before | In the heatwave | 1–8 days after | 17–24 days after | 65–72 days after | Less than half left within (days) | Loss of the 72 days after, part of the loss during | With less without a storm, 1–8 days after | 17–24 days after |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| North Indian | −0.4% [−2.0, +1.1] | −21.8% [−24.0, −18.7] | −5.2% [−6.9, −3.6] | −2.1% [−3.5, −0.8] | −2.3% [−3.4, −1.2] | 8 [8–8] | 53% [26–86%] | +29.6% [+20.6, +39.0] | +14.5% [+8.2, +19.3] |
| South Indian | −2.8% [−4.7, −0.9] | −8.1% [−10.8, −4.5] | −0.6% [−1.9, +0.7] | −1.1% [−2.5, +0.2] | −1.7% [−2.9, −0.5] | 8 [8–8] | 69% [9–113%] | +13.7% [+11.4, +16.5] | +7.3% [+4.7, +10.0] |
| Western Pacific | −1.7% [−2.5, −0.9] | −10.2% [−11.6, −9.0] | −1.7% [−2.2, −1.1] | −1.0% [−1.5, −0.5] | −0.4% [−1.2, +0.2] | 8 [8–8] | 37% [17–57%] | +9.5% [+7.6, +11.4] | +5.0% [+3.7, +6.3] |
| South Pacific | −1.7% [−2.9, −0.3] | −6.7% [−8.5, −5.0] | −0.4% [−1.4, +0.6] | −0.7% [−1.5, +0.2] | −0.8% [−1.9, +0.4] | 8 [8–8] | 39% [−25 to 88%] | +7.8% [+5.2, +10.5] | +4.2% [+1.4, +7.0] |
| Eastern Pacific | −4.1% [−5.2, −3.0] | −10.2% [−13.4, −6.9] | −2.3% [−3.4, −1.1] | −2.4% [−3.2, −1.4] | −3.2% [−4.7, −2.0] | 8 [8–8] | 95% [65–133%] | +12.1% [+7.7, +16.2] | +7.2% [+4.4, +10.7] |
| North Atlantic | −2.7% [−4.3, −1.3] | −12.4% [−14.7, −9.7] | −1.7% [−3.0, −0.4] | −1.0% [−1.9, −0.1] | −1.5% [−2.9, −0.1] | 8 [8–8] | 38% [15–63%] | +9.2% [+7.0, +11.8] | +3.5% [+1.7, +5.7] |

**Written down before, and what came of it**

- **Chlorophyll.** Long heatwaves take more per day than short ones (yes). Their loss grows over the first 32 days (no; in every step: no). At least half of the full loss is there in the first 8 days (yes). Less than half is left within 24 days after the end (yes). After long ones something is clearly missing 40 days after (yes), and nothing is clear at 65–72 days (no). With a storm at the end less than half is left within 8 days (yes); the water is clearly greener than without one in each of the first three steps (yes: yes, yes, yes); no clear difference is left in the last 24 of the 72 days (no).
  The rules for reading: a loss 25–32 days before of more than half of the loss in the heatwave (no, at most 30%); more than half left after 72 days (no); no clear difference between the two kinds of end in the first 24 days (no).
- **Hospitable water.** Long heatwaves take more per day than short ones (yes). Their loss grows over the first 32 days (no; in every step: no). At least half of the full loss is there in the first 8 days (yes). Less than half is left within 24 days after the end (yes). After long ones something is clearly missing 40 days after (yes), and nothing is clear at 65–72 days (no). With a storm at the end less than half is left within 8 days (yes); the water is clearly greener than without one in each of the first three steps (yes: yes, yes, yes); no clear difference is left in the last 24 of the 72 days (no).
  The rules for reading: a loss 25–32 days before of more than half of the loss in the heatwave (no, at most 35%); more than half left after 72 days (no); no clear difference between the two kinds of end in the first 24 days (no).

![The timeline](figures/fig10_course.png)

The same for hospitable water: ![The timeline of hospitable water](figures/figS3_course_zone.png)

## 13. The second calculation

Heatwave days, storm distances, anomalies, the correction of the normal and one of each regression were worked out again from the raw files with separate, plain code (`src/picopast/two_extremes/check.py`). Largest differences from the main code:

| Ocean | Cells × periods | Share of heatwave, strong and cold days | Storm passages compared | Chlorophyll anomaly (log10) | Backscattering anomaly (log10) | Correction of the normal (log10) |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | 16 × 1,288 | 2e-08 | 416, of which 0 differ | 1e-07, 0 gaps differ | 3e-07, 0 gaps differ | 2e-09 |
| South Pacific | 16 × 1,288 | 2e-08 | 302, of which 0 differ | 1e-07, 0 gaps differ | 3e-07, 0 gaps differ | 5e-10 |

The two regressions, every ninth cell, in log10:

| Ocean | Cells | Effect | Plain code | Main code |
| --- | --- | --- | --- | --- |
| North Indian | 1,051 | Heatwave step | −0.109922 | −0.109922 |
|  |  | Lift, ring 1, after 16 days | 0.090153 | 0.090153 |
|  |  | Lift, ring 2, after 16 days | 0.058886 | 0.058886 |
|  |  | Lift, ring 3, after 16 days | 0.034413 | 0.034413 |
| South Pacific | 3,532 | Heatwave step | −0.033110 | −0.033110 |
|  |  | Lift, ring 1, after 16 days | 0.009933 | 0.009933 |
|  |  | Lift, ring 2, after 16 days | 0.006471 | 0.006471 |
|  |  | Lift, ring 3, after 16 days | 0.005219 | 0.005219 |

The timeline, every 60th cell: heatwaves followed day by day in a plain loop, ordinary least squares on a table with one row per cell and period. 8 of the 11,056,848 days compared are counted differently: the temperature is stored in hundredths of a degree and can lie exactly on the threshold; the plain code then says not above it, in the main code rounding decides.

| Ocean | Cells | Curves | Steps | Largest difference from the main code (log10) | Largest step (log10) |
| --- | --- | --- | --- | --- | --- |
| North Indian | 158 | by length | 49 | 6e-10 | 0.202 |
|  |  | all in one curve | 14 | 2e-10 | 0.108 |
|  |  | by how they end | 30 | 6e-10 | 0.134 |
| South Pacific | 530 | by length | 49 | 7e-05 | 0.048 |
|  |  | all in one curve | 14 | 1e-05 | 0.031 |
|  |  | by how they end | 30 | 1e-05 | 0.038 |

### Four pixels for 36

The study reads four of the 36 satellite pixels of a cell. In the square of 20° of every ocean that holds the most study cells all 36 were read as well, for the periods that start on 2001-02-10, 2008-05-16, 2015-08-13, 2022-11-17. Mean of the four against the mean of all valid ones:

| Ocean | Values | Chlorophyll: average difference | in a single value (root mean square) | Backscattering: average difference | in a single value | Values that only 36 pixels give |
| --- | --- | --- | --- | --- | --- | --- |
| North Indian | 11,819 | +0.01% | 6.6% | −0.05% | 6.4% | 5.3% |
| Western Pacific | 17,083 | −0.03% | 5.4% | +0.02% | 9.2% | 4.1% |
| Eastern Pacific | 17,578 | −0.05% | 5.1% | −0.09% | 8.8% | 2.3% |
| North Atlantic | 18,817 | +0.02% | 5.2% | −0.01% | 8.3% | 1.2% |
| South Indian | 17,327 | −0.03% | 5.2% | +0.05% | 9.3% | 5.2% |
| South Pacific | 17,349 | −0.06% | 4.7% | −0.04% | 11.6% | 4.4% |
| All six | 99,973 | −0.02% | 5.3% | −0.02% | 9.2% | 3.6% |
