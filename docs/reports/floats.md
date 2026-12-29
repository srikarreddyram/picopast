# Do instruments in the water see the same two steps?

Generated 2026-12-29 by `picopast floats`. Rules: `docs/accuracy_preregistration.md`, Part I, committed before any measured value was split by heatwave or storm.

Satellites see the surface from above. BGC-Argo floats drift in the Arabian Sea and the Bay of Bengal and measure chlorophyll from the surface down, every 1 to 10 days. They check the *direction and size* of the two steps of the story in the water itself.

**In short**

- **Heatwaves take: the floats agree.** The same float, in the same sea and month, measures 34% [27–38%] less chlorophyll near the surface when it drifts in heatwave water (1,520 profiles in heatwaves, 4,299 in normal water, 77 floats).
- **Cyclones give: the floats agree.** In the 17 days after a cyclone passed within 150 km, chlorophyll near the surface is 105% [56–179%] higher than in the 16 days before, beyond what the season does (24 storms, 30 floats).
- **Not only stirred up.** After a cyclone the whole upper 100 m holds 20% [7–35%] more chlorophyll. Stirring inside these 100 m would leave their mean unchanged, so the storm did more than mix what was already there. In heatwaves the upper 100 m loses 8% [5–10%]: most of the loss is near the surface.
- **What floats cannot say:** they measure chlorophyll, not picoeukaryotes. They support the two steps for phytoplankton as a whole, not for the group.

![Floats](figures/floats.png)

Left: every profile; the dashed line parts the two seas. Right: the change in each measure, with 95% intervals; the scale is logarithmic, so a halving and a doubling are equally far from 0.

## 1. Heatwaves

Each float is compared with itself: one regression with the float's own level, the month and sea, and the satellite's usual chlorophyll for that place and time of year. Only water without a storm within 500 km in the 24 days before counts. Whole years are redrawn for the interval.

| Measure | Change in heatwave water | Arabian Sea | Bay of Bengal | Profiles: heatwave / normal | Floats |
| --- | --- | --- | --- | --- | --- |
| **chlorophyll, 0–20 m** (the test) | −34% [−38, −27] | −37% [−43, −27] | −21% [−34, −8] | 1,520 / 4,299 | 77 |
| chlorophyll, 0–100 m | −8% [−10, −5] | −9% [−13, −6] | −4% [−7, +4] | 1,510 / 4,266 | 77 |
| light scatter by particles, 0–20 m | −8% [−11, −2] | −9% [−13, −2] | −5% [−11, +2] | 654 / 1,798 | 30 |
| mixed layer (m) | −3.9 [−5.4, −2.6] |  |  | 1,533 / 4,219 | 77 |
| satellite chlorophyll at the same profiles | −22% [−28, −15] | −25% [−32, −17] | −9% [−16, −0] | 1,155 / 3,568 | 73 |
| our index at the same profiles (SD) | −0.30 [−0.39, −0.19] |  |  | 1,102 / 3,243 | 73 |

- Night profiles only, where the sun cannot dim the glow: −31% [−40, −23].
- Each float compared only with itself inside one year: −32% [−39, −23].
- Light scatter falls by only 8%. So part of the chlorophyll loss can be **less chlorophyll in each cell** and not fewer cells. Cells in warm, bright, nutrient-poor water carry less of it.

## 2. Cyclones

Days 1 to 17 after the storm passed the float, minus the 16 days before, minus the same change around storm-free profiles of the same sea and season. Whole storms are redrawn.

| Measure | Change after a cyclone | Storms | Storm–float pairs | Floats |
| --- | --- | --- | --- | --- |
| **chlorophyll, 0–20 m** (the test) | +105% [+56, +179] | 24 | 59 | 30 |
| chlorophyll, 0–100 m | +20% [+7, +35] | 24 | 56 | 28 |
| light scatter by particles, 0–20 m | +30% [+13, +52] | 19 | 25 | 13 |
| mixed layer (m) | +5.8 [+2.1, +9.2] | 29 | 70 | 35 |
| satellite chlorophyll at the same profiles | +39% [+8, +85] | 14 | 36 | 21 |
| our index at the same profiles (SD) | +0.40 [+0.07, +0.68] | 13 | 24 | 16 |

- Night profiles only: +68% [+25, +143] (18 storms).
- Storms within 300 km of a float: +66% [+37, +106] (36 storms).

## 3. How far can chance move these numbers? (post hoc)

Looked at after the verdict, as a check on it.

- **Heatwave dates from the wrong year.** Each profile got the heatwave state of its place and day in 27 other years. That effect should be zero. It is −1% on average, and the single years run from −17% to +23%. The real one, −34%, lies outside all of them.
- **Random storm-free moments in place of the storms**, 2,000 times: the largest change is +50%. The real one is +105%.
- **The honest interval is wider.** The spread of these runs gives −34% [−45, −20] for heatwaves and +105% [+63, +158] for cyclones. The direction does not change; the size is less certain than the tables say.
- **Fewer cells, or less chlorophyll in each?** Fewer floats measure light scatter than chlorophyll. On the profiles that have both, chlorophyll changes by −39% [−44, −26] in heatwaves and light scatter by −8% [−11, −2] (29 floats); after cyclones by +176% [+92, +322] and +29% [+12, +52] (19 storms, 11 floats). So light scatter changes clearly less, and part of both changes can be pigment and not the number of cells.

## 4. Does our index rank the water as the floats do?

Inside each float with at least 10 matched profiles: does the index of that place and week rank the profiles as the float's own chlorophyll does? Satellite chlorophyll is the rival.

| What is ranked | Our index, ρ | Satellite chlorophyll, ρ | Difference | Right side of the float's middle value: index | Satellite chlorophyll |
| --- | --- | --- | --- | --- | --- |
| the values | 0.73 [0.68, 0.78] | 0.72 [0.68, 0.77] | +0.011 [−0.012, +0.032] | 80% [77–83%] | 78% |
| the departures from the usual state | 0.41 [0.37, 0.45] | 0.39 [0.35, 0.44] | +0.020 [−0.011, +0.047] | 65% [62–67%] | 62% |

- 5,250 profiles of 64 floats. The index does **not** rank the floats' chlorophyll better than satellite chlorophyll does. It is not built to: floats measure all chlorophyll, the index one group.
- The departures are the harder question, because the season is taken out. Both satellites' estimates answer it only in part.

## 5. What this check cannot say

- Not the group. No float counts picoeukaryotes.
- Not the area. Floats give the change where they are; how much sea was in a heatwave comes from the maps.
- Not the balance. 24 storms and 77 floats show the direction of both steps, not how much of the loss cyclones give back.
- Chlorophyll near the surface is measured by its glow. Daytime profiles are corrected for the dimming by the sun; night profiles alone say the same.

## Data

Merged profile files (Sprof) of the Argo data centre, 2011-12-17 to 2026-12-27, 47% taken by day. These data were collected and made freely available by the International Argo Program and the national programs that contribute to it (Argo, https://doi.org/10.17882/42182). `picopast floats --fetch` downloads them again.
