# Heatwaves without the warming

Generated 2026-12-29 by `picopast moving-normal`. Rules: `docs/accuracy_preregistration.md`, Part M, committed on 29 December 2026 after the story was known and before any of these flags was made.

**Why.** The story counts heatwaves against a fixed normal, 1991–2020. In a warming sea part of the warming then shows up as heatwave days. This page asks what remains of the story when it does not.

**In short**

- **Without the warming trend** heatwaves reach 8% [5, 11] of the study waters on an average day instead of 18% [12, 24]. Where they are they take 15 points instead of 13. Then cyclones give back 32% [11, 69], so the claim that only a part comes back **holds**. The story gives 15% [5, 32].
- **Against the 30 years before each year** the reach is 20% [15, 25], and cyclones give back 14% [5, 28], so the claim that only a part comes back **holds**.
- **How much of the growth is the warming?** Against the fixed normal the share of the sea in a heatwave rose from 2.1% [1.2, 3.1] in 1982–1996 to 17.0% [11.5, 23.5] in 2012–2026. With the trend removed it went from 7.8% [4.6, 11.3] to 7.8% [5.2, 10.9].
- **Control:** with the fixed normal this code gives the story’s own flags on every cell and day (328 million), and the same four numbers.

![Heatwaves without the warming](figures/moving_normal.png)

## The four tests

Only the heatwave flags change. The record, the waters, the storms, the normal state of the index and the draws are those of the story.

| Version | Heatwave water against normal water (Q1), points | After a cyclone, heatwave water (Q3), points | Storms over heatwave water | Heatwaves take, where they are | Reach of heatwaves | Times the reach of cyclones | Share given back (Q4) | Only a part comes back? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fixed normal, 1991–2020 (the story) | −15.1 [−17.4, −12.1] | +19.0 [+9.2, +27.6] | 23 | −12.9 [−14.5, −10.8] | 17.8% [12.3, 24.5] | 4.9 [3.1, 8.1] | **15% [5, 32]** | holds |
| Moving normal, the 30 years before | −15.1 [−17.0, −11.9] | +18.5 [+10.0, +26.4] | 26 | −13.0 [−14.7, −10.7] | 19.7% [14.7, 25.4] | 5.5 [3.8, 8.2] | **14% [5, 28]** | holds |
| Warming trend removed | −16.0 [−18.6, −13.1] | +24.4 [+8.1, +40.3] | 16 | −14.5 [−16.3, −11.2] | 8.1% [5.4, 11.2] | 2.2 [1.4, 3.6] | **32% [11, 69]** | holds |

- *Holds:* heatwaves still take, and the interval of the share ends below 100%. *Open:* the interval includes 100%, or the gain is not clear. *Falls:* the interval lies above 100%.
- **The warming:** the sea north of 5°N warmed by 0.20 °C per decade in 1982–2025 (0.14 to 0.26 °C in nine tenths of its cells).
- Of the story's heatwave days since 2012, 46% are still heatwave days without the trend, and 93% against the 30 years before.
- By sea, without the trend, share given back: Arabian Sea cannot be read; Bay of Bengal 77% [24, 186].

## Reach

Share of the sea north of 5°N in a heatwave, or within 150 km of a cyclone of the past 64 days, on an average day.

| Years | Fixed normal | Warming trend removed | Moving normal | Cyclones |
| --- | --- | --- | --- | --- |
| 1982–1996 | 2.1% [1.2, 3.1] | 7.8% [4.6, 11.3] | needs 30 years before | 2.8% [2.1, 3.7] |
| 1997–2011 | 4.8% [3.1, 7.1] | 6.2% [4.0, 8.7] | needs 30 years before | 2.6% [2.2, 3.1] |
| 2012–2026 | 17.0% [11.5, 23.5] | 7.8% [5.2, 10.9] | 18.7% [13.9, 24.1] | 3.3% [2.5, 4.2] |

- The moving normal looks back 30 years. For 2012 to 2020 these years are older than 1991–2020, so it does not leave the warming out; it is the normal used in practice.

## Which number to use

The fixed normal stays the main version: it is the usual definition, the tests were planned with it, and algae live in the water as it is, warming included. For the narrower question of what heatwaves take *as events on top of the warming*, the version without the trend is the better one. Both belong in the paper.

- The trend is a straight line per cell. If the sea warmed faster in some years than in others, a part of the warming is still counted as heatwaves.
- Taking out the trend removes everything that grew steadily over 44 years, whatever its cause.
