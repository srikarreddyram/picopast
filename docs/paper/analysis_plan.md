# Analysis plan for the paper: do tropical cyclones make up for marine heatwaves?

Written 28 December 2026 and committed **before any chlorophyll value outside the North Indian Ocean was put beside a heatwave
or a storm for this question**. Until then we looked only at storm tracks and at how much storm-free water each ocean has. Later
changes go in the change log at the end, dated, with the reason.

## 1. The question

Heatwaves and cyclones are two opposite extremes of the same thing: how easily nutrients reach the sunlit top of the sea.

- A **marine heatwave** puts a warm, light lid on the water. Less nutrient comes up, and there is less phytoplankton.
- A **tropical cyclone** breaks the lid. Deeper water is stirred up, and phytoplankton grows for some weeks.

Both strike the same waters. **Added up over many years, do cyclones give back what heatwaves take?**

## 2. What we already know, so this is not blind

- **North Indian Ocean, 2012–2026** (`docs/storyline.md`): heatwaves take, cyclones give, and about 15% [5–32%] comes back, mostly
  because heatwaves reach about five times as much water. This is where the idea comes from. It is a result to be tested, not a test.
- **Whole Indian Ocean, 1998–2026:** the size of the bloom after 448 storms has been seen, and a heatwave before the storm made no
  meaningful difference to it. That verdict is closed and not reopened. What heatwaves take in the South Indian Ocean has not been seen.
- **From other teams:** heatwaves lower chlorophyll in the tropics and subtropics (Noh et al. 2022; Bian et al. 2026); cyclones raise it
  and add about 1% to the ocean's yearly production (Menkes et al. 2016). In the papers we found, nobody adds the two up.
- **Not seen by us:** any of this in the Western Pacific, Eastern Pacific, North Atlantic or South Pacific.

## 3. Data

| What | Source | Used for |
| --- | --- | --- |
| Chlorophyll and backscatter at 443 nm (bbp), 8-day, 1997–2026 | ESA OC-CCI v6.0 | the phytoplankton |
| Sea temperature, daily, 0.25°, 1982–2026 | NOAA OISST v2.1 | heatwaves |
| Storm tracks since 1980 | IBTrACS v4r1, wind of the US agencies | passages |
| Depth | ETOPO1 | leaving out shelves |

- **Main measure: chlorophyll.** Millions of matched samples stand behind it and no model of ours is in it. bbp stands for the
  amount of particles, close to phytoplankton carbon. A cell in bright, warm water carries less chlorophyll without being
  smaller, so chlorophyll alone can mislead. Both are always shown.
- OC-CCI is read at every third pixel in both directions: four of the 36 pixels of a 0.25° cell, averaged as log10.
- Period: 1 January 1998 to 31 December 2025, 28 whole years, 1,288 periods of 8 days.

## 4. Definitions

- **Oceans**, by place: North Indian, Western Pacific, Eastern Pacific, North Atlantic, South Indian, South Pacific.
- **Study waters:** cells of 0.25°, 5° to 35° from the equator, deeper than 200 m, within 300 km of a storm of 1998–2025.
- **Storm:** wind of at least 34 kt, tropical or subtropical stage.
- **Passage:** the day of a storm's nearest approach to a cell, in one of three rings: 0–100, 100–200 or 200–300 km. All three count,
  so that the whole wake is credited to the cyclone. If two storms pass in one period, the nearer one gives the ring.
- **Heatwave:** the usual definition (Hobday et al. 2016): at least five days above the 90th percentile of 1991–2020 for the day of the
  year. *h* is the share of a period's days in a heatwave, 0 to 1.
- **Anomaly:** log10 of chlorophyll (or bbp) minus the cell's own normal for that time of year. Normal is the mean of 1998–2025 in the
  same 8-day slot and the slots before and after, from at least 15 values.

## 5. How the two effects are measured

Every comparison is made **inside one ocean and one 8-day period**, so that El Niño, slow trends and changes of satellite, which move
a whole ocean at once, cannot pass for an effect. Cells count by their area.

**Heatwaves.** One regression per ocean:

> anomaly = β × h + storm history + mean of that ocean in that period

Storm history is one term for each ring and each of the last nine periods (0 to 8). β is the difference between water in a heatwave and
other water of the same ocean in the same week.

**Cyclones.** One regression per ocean and lag ℓ = 0 to 8 periods (72 days) after the passage:

> anomaly at t + ℓ = θ(ring, ℓ) + a × anomaly before + b × h before + mean of that ocean in that period

- *Before*: the mean of the valid values of the two periods before the passage; h of the period before.
- *Passages used:* no other storm within 300 km in the two periods before, nor between the passage and t + ℓ.
- *Compared with:* cells without any storm within 500 km from t − 2 to t + ℓ.
- So θ is how much more phytoplankton there is than in water of the same ocean and week that started from the same state.

## 6. The balance

- **Loss** = −β × (area × days in heatwaves per year), over all study waters.
- **Gain** = sum over rings and lags of θ × (area passed × days) per year. Every passage counts in full, also where wakes overlap. This
  favours the cyclones.
- **Share given back, R = gain ÷ loss.** It can be read only if loss and gain are both above 0 with intervals that exclude 0.
- *Strength* is the effect where it happens. *Reach* is the share of the study waters in a heatwave, or within 300 km and 72 days of a
  passage, on an average day.
- R in log units treats every km² alike. The same balance in milligrams of chlorophyll is shown beside it.

**Intervals.** 95%, from 2,000 draws of whole years (July to June in the south). We learned with the floats that such intervals can be too
narrow. So both effects are also worked out with heatwaves and storms moved to 27 wrong years, where the true answer is 0. If their
spread is wider than the interval, the wider one is used in the paper, for R too.

## 7. The tests

In each of the five oceans other than the North Indian, with Holm's correction across the five oceans inside each line:

| | Claim | It holds if | It is contradicted if |
| --- | --- | --- | --- |
| **H1** | Heatwaves take | β below 0 | β above 0 |
| **H2** | Cyclones give | gain above 0 | gain below 0 |
| **H3** | Cyclones give back only part | R below 1 | R above 1 |

"Below" and "above" need the 95% interval clear of the value and a corrected p below 0.05. Anything else is reported as *cannot tell*.

**Written down as predictions:** all three hold in all five oceans; R is largest in the Western Pacific, where storms are most frequent.
**The paper's claim falls** if R is above 1, or cannot be told from 1, in more than one of the five.

**Secondary, no verdict:**
- *Pigment or plants?* The same balance in bbp.
- *One number:* total gain ÷ total loss over all six oceans.
- *Over time:* reach of both since 1982; R in 1998–2011 and in 2012–2025.
- *Two ways of giving back:* how much of the gain comes from the heatwave days that a storm ends (θ worked out for h, times β).
- *Does heat before the storm change the lift?* One extra term, h before × passage.
- *The physical mirror:* sea temperature through the same two regressions.

## 8. Other choices, all shown

Passage within 100, 200 and 300 km; 40 days instead of 72; storms of at least 64 kt; heatwaves after removing each cell's warming trend;
no period means (each cell only against its own normal); period means inside 10° bands of latitude; study waters to 40°; each cell's own
linear trend in chlorophyll removed; NOAA's own heatwave maps; phytoplankton carbon (13,000 × (bbp − 0.00035)).

## 9. In the water: floats

Satellites see the top metres. A storm can also lift chlorophyll from below without any growth (Chai et al. 2021; Xie et al. 2026).
BGC-Argo floats of all six oceans measure the whole sunlit column. Their part of the plan is written as an addendum here **before
their values are read**: the same two effects for 0–20 m and 0–200 m, in chlorophyll and in bbp.

### Addendum A: how the floats are used

Written 28 December 2026. Only the index of the Argo data centre was read for it (positions, dates, names of the sensors): 407 floats
with chlorophyll made 43,479 profiles in the study waters in 2011–2025, between 5,200 and 9,400 in each ocean. **No measured value outside
the North Indian Ocean was read.** The floats of the North Indian Ocean have been seen (`docs/reports/floats.md`): less chlorophyll in
heatwaves, more after cyclones, both much smaller over 0–100 m than at the surface.

- **Values:** adjusted chlorophyll and light scatter (700 nm) with a good mark, sun-dimmed glow corrected as in `docs/reports/floats.md`.
  Two layers: mean of 0–20 m and mean of 0–200 m. The deep layer needs values from the top 25 m to below 175 m without a gap above 25 m;
  scatter is smoothed with a running median of five values first. Everything as log10.
- **One value per float and 8-day period** (mean of its profiles), at its mean place. A float needs at least ten such values. Heatwave
  days, storms and the satellite's normal are read at the cell it is in.
- **Heatwaves.** One regression over all oceans: value = β × h + storm history (as for the satellite) + the float's own level + ocean × month
  + the satellite's normal of the place and time of year (one slope per ocean). Each float is compared with itself.
- **Cyclones.** One regression per lag 0 to 8 periods: value after = θ(ring) + a × value before + b × h before + the change of the satellite's
  normal from before to after + ocean × month. *Before*, the clean passages and the storm-free comparison are those of section 5, followed
  along the float's path.
- **The balance in the water:** the floats' β and θ with the same areas and days as the satellite, all six oceans together, for each layer
  and each measure. Shown with and without the North Indian Ocean.
- **Intervals** as in section 6: draws of whole years, widened if 27 wrong years spread more.
- **The same regressions with the satellite's values at the floats' places and periods**, to see whether any difference comes from where
  the floats were.
- **Predictions:** at 0–20 m heatwaves take and cyclones give; over 0–200 m both are smaller; R is below 1 in both layers.
  *What it means:* if the loss at the surface is absent over 0–200 m, the paper says that heatwaves move chlorophyll down rather than
  take it away. The same goes for cyclones: a gain at the surface without one over 0–200 m is called mixing, not growth.

### Addendum B: one sensor alone

Written 29 December 2026, **before any chlorophyll value of MODIS-Aqua was opened for this question**. OC-CCI joins several satellites
into one record. A reader may ask whether the answer comes from the way they are joined. So the balance is worked out once more with one
satellite sensor and NASA's own algorithm.

What was known before: MODIS-Aqua chlorophyll of 2002 to 2012 in the Indian Ocean north and south of the equator had been used in this
project for the rise after cyclones, over heatwave water and elsewhere (`docs/cyclone_heatwave_preregistration.md`), and it did rise. What
heatwaves take had not been worked out from it.

- **Record:** MODIS-Aqua, reprocessing R2022.0, 8-day maps of 9 km, `chlor_a` (https://doi.org/10.5067/AQUA/MODIS/L3M/CHL/2022). Years 2003 to
  2021: the full years in which the satellite crossed the equator at the same time of day. From January 2022 its orbit drifts.
- **Value of a cell:** mean log10 of its nine pixels, as many as are valid.
- **Beside it:** OC-CCI in the same years. Both records count only where and when both have a value, so that nothing but the record differs.
- **Method:** the main version of the corrected analysis and nothing else: the normal from these years, cleaned in passes; the same cells,
  heatwaves, passages, rings and lags. Years are drawn from the 19 of the record (in the south from July 2003 on); intervals are widened by
  the factors of the main result.
- **Shown:** heatwave step, mean lift, loss, gain and share for each ocean and for all six together, for both records. No verdict.
- **Prediction:** both steps have the same sign in both records in every ocean, and for all six oceans together each share lies inside the
  interval of the other.
- **What it means:** if the two disagree, the paper says that the balance depends on the ocean-colour record, and gives both.

### Addendum C: the lid itself

Written 29 December 2026, 09:18, **before any value of a float outside the North Indian Ocean was read**. The paper says that a heatwave puts a
lid on the sea and that a cyclone takes it off. So far only the sea temperature stands behind this. The floats of Addendum A also measure
temperature and salt, and many of them nitrate: by the index of the data centre 263 of the 393 floats inside 35°, with 21,217 of their 41,727
profiles, at least 14 floats in every ocean.

What was known before: in the North Indian Ocean the mixed layer of the floats is 3.9 m thinner in heatwaves and 5.8 m thicker after cyclones
(`docs/reports/floats.md`). The difference in density and the nitrate of the floats had not been looked at in any ocean.

- **Four measures of each profile:**
  *mixed layer*, the first depth below 10 m where the density is 0.03 kg m⁻³ above that at 10 m (log10);
  *density step*, density at 200 m (on a line between values no more than 25 m away) minus the mean of 0–20 m (kg m⁻³): the lid;
  *nitrate*, mean of 0–100 m (µmol kg⁻¹, adjusted values with a good mark, no gap above 25 m): the food in the sunlit layer;
  *depth of the nitrate*, the shallowest depth, down to 500 m, where it is above 2 µmol kg⁻¹ (two neighbouring values, so that one bad value cannot
  pass for it; 0 if it is so at the top; values from the top 25 m on, no gap above 50 m where it rises).
- **Method:** the two regressions of Addendum A, nothing changed but the measure. Same floats, periods, storms, comparison water, draws of years
  and wrong years. All six oceans together, and without the North Indian Ocean.
- **The balance of the lid:** with the same areas and days as before, the share of what heatwaves do to each measure that cyclones undo.
- **How much of the change in chlorophyll goes with the lid?** Both regressions of the floats' chlorophyll (0–20 m and 0–200 m) once more with two
  more terms, the density step and the mixed layer of the same float and period, beside the same regressions without them on the same values. In the
  regression of the cyclones both also stand as they were before the passage, as the chlorophyll itself does. Shown is the part of the heatwave step
  and of the mean lift that disappears, with intervals from the draws of years alone.
- **Predictions:** in a heatwave the mixed layer is thinner, the density step larger, nitrate lower and its depth greater. In the first 24 days
  after a cyclone all four go the other way; over 72 days they still do, but less. Cyclones undo less than heatwaves do, for the mixed layer
  and for the density step. With the lid among the terms, both effects on chlorophyll at 0–20 m are smaller.
- **What it means:** if the density step and the nitrate do not change as predicted, the paper says that the floats do not support the picture of the
  lid. If only a small part of the change in chlorophyll goes with the lid, the paper says that too. No verdict.

### Addendum D: moved or gone, layer by layer

Written 29 December 2026, 09:56, **after the results of Addendum A had been seen, before any float value was read by depth**. Known when this was
written, six oceans together: in heatwaves chlorophyll is 21% lower at 0–20 m and 3.4% lower over 0–200 m, both clearly; in the first 24 days after a
cyclone it is 14% higher at 0–20 m and unchanged over 0–200 m (−0.2% [−3.2, +4.0]). By the rule of Addendum A the loss is a loss and the gain is
called mixing. But a percentage of 200 m is a coarse tool: the top 20 m hold only a small part of the chlorophyll of the column, so a gain up there
that nothing takes away below could hide in the interval of the whole column. The layers in between can show it.

- **Values:** every profile with chlorophyll over 0–200 m as in Addendum A, as the amount (mg m⁻²) in seven layers: 0–20, 20–40, 40–60, 60–80, 80–100,
  100–150 and 150–200 m. Divided by the usual amount in the whole column of the same float (the median of its periods), so every float counts alike and
  the layers add up to the column. Periods whose column holds more than five times or less than a fifth of that median are left out (110 of 29,334;
  counted without looking at heatwaves or storms): there the sensor is fouled or failing.
- **Method:** the two regressions of Addendum A with two differences. The values are plain shares of the column and not logarithms, because only these
  add up. And in the regression of the cyclones the state before stands with all seven layers instead of one, so that all layers have the same terms and
  the sum of the layers is exactly the column. Same floats, storms, comparison water, draws of years and wrong years. All six oceans together, and without
  the North Indian Ocean.
- **Shown:** each layer in percent of the usual column, and in percent of what that layer usually holds; the sums of 0–60 m, 60–200 m and 0–200 m; for
  heatwaves, for the first 24 days after a passage and for the 72 days.
- **Predictions:** in a heatwave every layer down to 80 m loses, most strongly at the top in percent of its own; below 100 m nothing clear. In the first
  24 days after a cyclone 0–60 m gains and 60–200 m loses.
- **What it means:** *cyclones:* if 60–200 m clearly loses while 0–60 m clearly gains, the paper says that cyclones bring chlorophyll up from below. If
  0–60 m gains and 60–200 m does not clearly lose, it says that the floats cannot tell mixing from growth. *Heatwaves:* if 60–200 m clearly gains, the paper
  says that part of the loss above has moved down, and how much; if not, that nothing below makes up for it. No verdict.

### Addendum E: does one year decide?

Written 29 December 2026, 10:47, **before any of these numbers was worked out**. Known when this was written: the share given back by all six oceans
together is 81% [55–124%] in 1998–2011 and 26% [17–42%] in 2012–2025, and the days in a heatwave of every single year (`results.md`, section 10): 2023
and 2024 stand out, above all in the North Atlantic. The intervals already draw whole years. A reader will still ask whether the shift between the halves
rests on these two record years.

- **One year left out at a time:** the main version (chlorophyll, corrected normal) 28 times, each time without one year in all six oceans; in the south
  without the year that begins in its July. Shown: the smallest and the largest share of all six oceans together, for the whole record and for the half that
  the year belongs to.
- **Without 2023 and 2024:** the second half from its other twelve years, with 2,000 draws of these years and the widening of the main result, and its change
  from the first half in loss, gain and share, for every ocean and for all six together.
- The normal stays that of the main analysis.
- **Predictions:** no single year moves the share of the whole record by more than 5 points. Without 2023 and 2024 the share of the second half lies between
  30 and 45%, and loss and share of all six oceans together still differ clearly from the first half.
- **What it means:** if without the two years the loss of the second half is not clearly larger than that of the first, or its share not clearly smaller, the
  paper says that the shift rests on these two years. No verdict.

### Addendum F: hospitable water in six oceans

Written 29 December 2026, 14:21, **before any of these numbers was worked out**. The project this paper comes from asks how much of the sea is
*hospitable* to phytoplankton and how the two extremes change that. So far this was done for the Arabian Sea and the Bay of Bengal only
(`docs/reports/habitat_comparison.md`), because the picoeukaryote index behind it covers nothing else. Known from there, 2012–2026: with a zone built
from chlorophyll instead of the index, a heatwave lowers the chance of hospitable water by 16.0 points [13.3–18.2] and cyclones give back 18% [7–34%];
both kinds of zone agree on 90% of the cells. Known for all six oceans is the balance in chlorophyll (40% [28–60%] comes back), not the one in area.

- **Hospitable:** the chlorophyll of a cell in a period lies above the median of its ocean, taken over all study waters up to 35° and all periods of
  1998–2025, each cell counted by its area. So half of what was seen is hospitable. It is a name for the richer half of an ocean's waters and says
  nothing about the needs of a species.
- **Value:** 1 or 0, minus the share of time in which the cell is usually hospitable at that time of year (same slots and at least 15 values, as for
  chlorophyll), corrected for the two extremes in passes like every other measure.
- **Method:** the main version of the corrected analysis: the same two regressions, rings, lags, draws of years and halves of the record. The 27 wrong
  years are worked out for this measure itself.
- **Shown** for each ocean and for all six together: how many points the chance of hospitable water changes in a heatwave and after a passage; how many
  km² of hospitable water are missing on an average day because of heatwaves, and how many are added by cyclones; the share given back; both halves of
  the record and the change between them.
- **One variation:** the richest quarter of each ocean's waters instead of the richer half.
- **Predictions:** heatwaves take hospitable water in all six oceans, clearly; in the North Indian Ocean the step lies between 10 and 20 points. Cyclones
  add some in every ocean. For all six together the share given back lies between 25 and 60%, clearly below 100%, and is lower in the second half.
- **What it means:** if the share lies outside the interval of the share in chlorophyll, the paper says that the balance depends on the yardstick, and
  gives both. No verdict.

### Addendum G: the timeline of both extremes

Written 29 December 2026, 14:21, **before any of these numbers was worked out**. The paper says how strong each extreme is and how much water it reaches.
It does not say how fast the loss builds up, how long it stays when the heatwave is over, or whether a cyclone shortens the wait. Known when this was
written: the course after a cyclone, lag by lag; that water which will be in a heatwave 8 to 32 days later is lower by 1 to 5% already (`results.md`, section
4b); and that the share given back falls from 40% to 28% if the 72 days after a heatwave are counted too, so something of the loss does stay. The slopes
behind that last number lie in the saved results and were not looked at. Looked at for this text were the lengths of the heatwaves and nothing else: a third of
all heatwave days since 1998 belongs to heatwaves of 5 to 15 days, a third to those of 16 to 40 days, a third to longer ones.

- **Days instead of shares.** From the daily sea temperature every day of every cell is given its place in the life of each heatwave near it: 25–32, 17–24,
  9–16 or 1–8 days before the start; in the heatwave; 1–8, 9–16, … 65–72 days after the end. Each place is one term of the regression of section 5, as the
  share of an 8-day period's days. A day can be after one heatwave and before the next; then both terms count, as with two storms. Storm history and the
  mean of the ocean in every period stay as they are. The last four periods of 2025 are left out, because what comes after them is not known.
- **By length.** Short (5–15 days), medium (16–40) and long (more than 40 days) heatwaves have terms of their own, so that one curve always follows the same
  heatwaves. In medium ones the first 8 days, the last 8 days and the days between are told apart; in long ones also days 9–16, 17–24 and 25–32.
- **All heatwaves in one curve** as well, for each ocean: before, during, after.
- **By how they end.** Heatwaves with a storm within 300 km in the 8-day period of their last day, the one before or the one after, against all others.
  Without a storm the curve is the terms themselves. With a storm it is the terms plus the usual lift of the storms that this water had, so it shows the
  state of the water as it is.
- **The cyclone on the same axis:** the lift averaged over 300 km, from 32 days before the passage to 72 days after, as in the main analysis.
- **Two measures:** chlorophyll, and the hospitable water of Addendum F.
- **All six oceans together:** each ocean counts by its heatwave area and days of that length or kind, the same for every step of a curve; for the cyclone by
  the area and days passed.
- **Intervals:** 2,000 draws of whole years; the 27 wrong years give one widening factor for each curve and measure.
- **Read off, by rules fixed here:**
  *build-up*, the part of the full loss of long heatwaves (from day 33 to the end) that is there in days 1–8, and the first step with at least half of it;
  *wait*, the first 8-day step after the end in which less than half of the loss is left (against the last 8 days; for short heatwaves and for all in one curve
  against the whole heatwave), and up to which step the curve stays clearly below zero without a break;
  *tail*, the loss of the 72 days after the end as a part of the loss during the heatwave;
  *does a cyclone shorten the wait*, the difference between both kinds of end in every step.
- **Predictions:** long heatwaves take more per day than short ones, and their loss grows over the first 32 days. At least half of the full loss is there in the
  first 8 days. After the end less than half of the loss is left within 24 days; after long heatwaves something is still clearly missing 40 days after, and
  nothing clear at 65–72 days. Where a cyclone passes at the end, less than half of the loss is left within 8 days, the water is clearly greener than without
  one for the first 24 days, and no clear difference is left in the last 24 of the 72 days. Hospitable water follows the same course.
- **What it means:** if the loss 25–32 days before the start is more than half as large as in the heatwave, the curve cannot be read as the course of its effect,
  and the paper says so. If more than half of the loss is left after 72 days, the paper says that the loss outlasts what we can follow. If the two kinds of
  end do not differ clearly in the first 24 days, it says that cyclones do not shorten the wait. No verdict.

## 10. Checks before any result is read

1. Made-up data with a known loss, gain and drift: both regressions must return the known values.
2. A sample of cells is worked out a second time with separate code.
3. The North Indian Ocean is run first. It must show both steps, as the earlier work did; if it does not, the method is examined before
   the other oceans are opened, and this is reported.

## 11. What we will not do

- Choose the version of a result that looks best, or leave out an ocean because of its answer.
- Say *caused by*. Everything here is an association with safeguards.
- Say *first*. We say what we found in the literature we reviewed.

## References

- Bian et al. 2026, Nature Communications, https://doi.org/10.1038/s41467-026-71238-w
- Chai et al. 2021, Biogeosciences, https://doi.org/10.5194/bg-18-849-2021
- Hobday et al. 2016, Progress in Oceanography, https://doi.org/10.1016/j.pocean.2015.12.014
- Hobday et al. 2018, Oceanography (categories of heatwaves), https://doi.org/10.5670/oceanog.2018.205
- Menkes et al. 2016, Global Biogeochemical Cycles, https://doi.org/10.1002/2015GB005214
- Noh et al. 2022, Environmental Research Letters, https://doi.org/10.1088/1748-9326/ac70ec
- Xie et al. 2026, Environmental Research Letters, https://doi.org/10.1088/1748-9326/aea874

## Change log

| Date | Change | Reason |
| --- | --- | --- |
| 2026-12-29, 19:52, after all results | **Is the spread of heatwaves the warming?** The share of waters and days in a heatwave in the two halves of the record, once more with the heatwaves of section 8 that leave out each cell's own warming trend (`run growth`). Both sets of heatwaves existed already; only their days are counted. A description, no verdict. With the trend the count gives the published reach (5.3% and 15.8% for all six oceans), without it 6.3% and 6.5% | The paper says that the balance has shifted because heatwave days became more frequent. A referee would ask whether that is the rise of the mean temperature |
| 2026-12-29, 14:21, **before any of these numbers was worked out** | Two more secondary questions, no verdict: **hospitable water in six oceans** (Addendum F), the same balance in km² of water richer than its ocean's median; and **the timeline of both extremes** (Addendum G): how fast the loss of a heatwave builds up, how long it stays after the end, and whether a cyclone shortens the wait | The project asks about hospitable water, and the paper had it for no ocean. And the paper gave the size of both effects but not their course in time |
| 2026-12-29, 10:47, **before any of these numbers was worked out** | One more check, secondary, no verdict: **does one year decide** (Addendum E): the balance without each year in turn, and the second half without the record years 2023 and 2024 | The paper says that the balance has shifted between the halves; a referee would ask whether two years make the difference |
| 2026-12-29, 10:40, after all results | **Four pixels for 36.** The study reads every third pixel of OC-CCI in both directions. One square of 20° in every ocean is now also read in full at four dates (`check pixels`). The four pixels give the same mean to within 0.1%, and 5% (chlorophyll) or 9% (backscattering) of noise in a single value. Nothing in this check is put beside a heatwave or a storm, and no result changes | A referee would ask what the thinning costs |
| 2026-12-29, 10:20, after the corrected results of all six oceans | **The test with a known lift, in all six oceans.** The entry of 28 December, 23:59, gives its result for two oceans from a script that was used once. The test is now a step of the code (`run known`): the same lift is added to real chlorophyll of two wrong years at the places and times of the real storms of every ocean, and the gain within 300 km is asked for back. As planned, the method returned 87% of it in the North Indian, 71% in the Western Pacific, 68% in the Eastern Pacific, 82% in the North Atlantic, 84% in the South Indian and 86% in the South Pacific Ocean; after the correction 100, 95, 89, 98, 97 and 97%. So *100% of the known lift* holds for the North Indian Ocean only. *Why:* where storms follow one another, the water in front of a storm still carries the wake of the last one, and the regression starts from that state. A second test shows it (`run overlap`: the same lift on top of a perfect normal, every ninth cell): 93% comes back in the Eastern Pacific and 97 to 100% elsewhere, but 100% in every ocean when only passages over water count that no storm had touched in the 72 days before. The method stays as it is. **Direction:** what is missing makes the gain of the cyclones slightly too small, which favours our claim. Divided by the part that came back, the gain of all six oceans makes up for 42% of the loss instead of 40%, and the paper says so | The number in the entry of 28 December did not hold for every ocean |
| 2026-12-29, 09:56, **after the float results of Addendum A, before any float value was read by depth** | One more secondary question, no verdict: **moved or gone** (Addendum D): the same two effects in seven layers from 0 to 200 m, as parts of the column that add up | The rule of Addendum A calls a gain at the surface without one over 0–200 m mixing. But the column's interval is wider than what the top metres can gain, so that rule alone could call growth mixing |
| 2026-12-29, 09:32, **before any lid value of any float was read** | Details of Addendum C, settled while its code was written (`lid.py`): how far values may lie apart, and that the two terms of the lid enter the regression of the cyclones as they were before the passage too. And one slip in the code of Addendum A: the interval of the first 24 days after a passage had not been widened by the wrong years, as section 6 asks; now it is. The full float results had not been worked out yet | Without the state before, floats in waters that always differ would count as change |
| 2026-12-29, 09:18, **before any measured value of a float outside the North Indian Ocean was read** | One more secondary question, no verdict: **the lid itself** (Addendum C): mixed layer, density step and nitrate of the same floats through the same two regressions, and how much of the change in chlorophyll goes with them | The paper explains its result with mixing and nutrients but had shown neither below the surface. A referee would ask for it |
| 2026-12-29, 08:01, **before any value of MODIS-Aqua was opened for this question** | One more check, secondary, no verdict: **the balance from one satellite sensor alone** (Addendum B), beside OC-CCI at the same places and times | A referee would ask whether the answer depends on how OC-CCI joins its satellites |
| 2026-12-29, 00:23, **before any measured value of a float outside the North Indian Ocean was read** | **The floats use the corrected normal too.** In Addendum A the satellite's normal of the place and time of year is one of the terms of both regressions. It now is the normal of water without the two extremes, as everywhere else. The same regressions with the normal as planned are run beside it for the six oceans together, and both are reported. Nothing else changes: the floats have levels of their own on both sides of the regression, so the fault itself does not arise there, and we expect hardly any difference | One meaning of the word normal in the whole paper |
| 2026-12-29, 00:18, **after all six oceans had been seen as planned, before the corrected results of the five test oceans** | Three additions, all secondary, none with a verdict. **(1)** The balance of all six oceans together is worked out in every version of section 8, not only in the main one. **(2)** One more version: the heatwave step **less the difference that was there 32 days before**. In the planned results that difference was clearly below 0 in four of six oceans (−1.5 to −3.4%), against the prediction of close to 0; taking it off gives a smaller loss. **(3)** How warm the water of a heatwave is against its box of 10° × 30°, beside how warm it is against its ocean. The step in chlorophyll had come out much smaller inside boxes in the South Indian, South Pacific and Eastern Pacific Ocean; if the water is also less warm against its box, part of the reason is the smaller contrast. The planned analysis can now be repeated with one command (`run planned`) | (1) One number per version is easier to judge than six. (2) and (3) follow from what the planned results showed; both work against our claim |
| 2026-12-28, 23:59, **after all six oceans had been seen** | **A fault in the plan, found by its own test, and its correction.** The results exactly as planned were written down and committed first (commit `fd371a7`: the share given back is 30% [19–48%] for all six oceans; the claim falls by the rule of section 7). In them the wrong-year passages did not scatter around zero but below it: in all 27 wrong years in the Western Pacific, in 26 of 27 in the South Indian and the North Indian Ocean. *Why:* the normal of a cell is its mean over all years, so it already contains the blooms of its own storms. Where storms are frequent, storm-free water then lies below its normal, and part of what a storm gives is hidden. *Proof:* a known lift was added to real chlorophyll of a wrong year at the places and times of the real storms. The planned method returned 87% of it in the North Indian Ocean and 64% in the Western Pacific. *Correction:* the normal becomes that of water without the two extremes. What the regressions find (storms out to 500 km, where the comparison water begins, lags 0 to 8, and heatwaves) is averaged over the years in the same way as the normal and taken out of it, and the regressions are repeated until the gain changes by less than 1%. This returned 100% of the known lift. Everything else stays as planned: definitions, regressions, rings, lags, versions, widening. Because the correction scales the gain up, its interval is stretched by the same factor. **Direction:** the fault made the gain of the cyclones too small, which favoured our claim; the correction works against it. Both results will be reported, and the verdicts of section 7 stay those of the planned analysis; the verdicts after the correction are shown beside them. Two rows are added to the other choices: the gain within 500 km instead of 300 (in the Western Pacific the lift does not end at 300 km), and one regression with all storms at once and the means of every cell and time of year taken out of both sides | The wrong-year test of section 6 showed it |
| 2026-12-28 | **The weeks before.** Two checks, written while the last files were still being downloaded, before any result of any ocean. **Before a storm:** the regression of the lift runs as if every storm had come four periods (32 days) earlier than it did, with real storms kept out of the weeks compared. Its lags 0 to 3 then lie wholly before the real passage. **Before a heatwave:** the heatwave days of the four periods to come get slopes of their own beside h, so they show the state of water that will be in a heatwave 8 to 32 days later. Both use the widening of the main result. *Predictions:* before a storm close to 0, if anything slightly below, because storms feed on water that has been warming; before a heatwave somewhat below 0 in the last 8 days, when the water is already warming, and close to 0 at 32 days. *What it means:* a difference that is there long before the event cannot be its effect. If it is as large as the difference afterwards, the paper says that the effect cannot be told from the state of the water before. No verdict | A referee would ask whether the water was already different before the event came |
| 2026-12-28 | One more variation: **overlapping wakes counted once.** The main analysis credits every passage with its 72 days in full, also where the next storm comes before they are over. In this version every day of a cell belongs to the latest passage only. Added while the data were still being downloaded, before any result | In the Western Pacific wakes overlap often, and two storms in a row need not give twice as much |
| 2026-12-28 | **Three additions to the heatwave side**, written while the sea temperature was still being downloaded, before any result of any ocean. **(1) Strong heatwaves.** Days in a heatwave on which the water is at least twice as far above normal as the threshold (category 2 and above, Hobday et al. 2018) get a slope of their own beside the other heatwave days. *Predictions:* the step is larger on strong days; R against strong days alone is larger than R. **(2) Each place against itself in the same year.** The heatwave step again, with the mean of every cell in every year taken out as well as the mean of the ocean in every period. What is left are weeks in a heatwave against other weeks of the same year at the same place. *Prediction:* smaller than the main step, still below 0. **(3) What gives back the rest?** Marine cold spells are the exact counterpart of heatwaves: at least five days below the 10th percentile. They get a slope of their own beside h, so both are compared with water in neither. Their gain is that slope times their area and days, their share is that gain divided by the loss of the same regression, for the whole record and for its two halves. *Predictions:* cold spells raise chlorophyll in every ocean, give back more than cyclones do, and their share is lower in the second half. Secondary, no verdict | (1) A tenth of all days lies above a 90th percentile by definition, so the reach of heatwaves depends on the definition; a step that grows with strength is also better evidence than one that does not. (2) The lift after a cyclone is measured against the state of the same water before; the heatwave step was not. (3) If cyclones give back only part, a reader will ask what gives back the rest |
| 2026-12-28 | Details settled in the code, before any chlorophyll of the study was put beside a heatwave or a storm. **Depth:** the median of nine points of ETOPO1 in a cell lies below −200 m. **Heatwave regression:** the first eight periods of 1998 are left out, because the storms before them are not in the calendar. **Southern years** begin with the period of 4 July; the half years at both ends make one year. **Wrong years:** an interval is widened by the root mean square of the 27 results around 0, divided by the spread of the draws of years, never made narrower; the gain is widened as one number. The variations of section 8 use the same widening as the main result. **Smaller radius and 64 kt:** only the gain changes, the heatwave step keeps the full storm history; the wind is the one at the nearest approach. **No period means:** one constant for the whole ocean instead. **In milligrams:** area counts by the cell's normal chlorophyll of that time of year. | The plan left them open |
| 2026-12-28 | **Where in each ocean?** A map of the balance: every cell's own days in heatwaves and after passages (1998–2025) times the effects of its ocean, both smoothed over 2.25°. From it the share of each ocean's waters in which the gain is larger than the loss, with an interval from the draws of the effects. The effects are not estimated cell by cell, so the map shows reach and not local differences in strength. Descriptive, no verdict. **Prediction:** the gain outweighs the loss only in a minority of the waters, in the belts with the most storms (Philippine Sea, off western Mexico). Before any result | One number per ocean hides where cyclones do make up for heatwaves |
| 2026-12-28 | **Has the balance tipped?** The two halves of the record (1998–2011 and 2012–2025) were in the plan as separate balances. Now their difference is worked out too: how loss, gain and R changed, with intervals from years drawn separately in each half, for every ocean and for all six together. **Predictions:** the loss has grown in every ocean, because heatwaves have become more frequent; the gain has not changed clearly; so R is lower in the second half. It stays a secondary question without a verdict. Written after the picoeukaryote index of the North Indian Ocean had shown such a fall (49% to 14%, `docs/reports/early_years.md`) and before any result of this study | The early years of the North Indian Ocean raised it |
| 2026-12-28 | One more variation: **comparison inside boxes of 10° of latitude by 30° of longitude.** El Niño does not move a whole ocean the same way: in the Pacific, chlorophyll falls on one side and rises on the other, and the storms move with it. A mean per ocean and period does not take that out; a mean per box and period does. Added while the sea temperature was still being downloaded, before any result of any ocean | A referee would ask for it |
| 2026-12-28 | One more variation: **72 days for heatwaves too.** Cyclones are credited with the 72 days after a passage, heatwaves only with the days they last. In this version the regression also carries the heatwave days of the eight periods before, and the loss is the sum of all nine slopes. Added before any result | The two extremes should be treated alike at least once |
