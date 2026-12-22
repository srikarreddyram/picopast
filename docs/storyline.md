# Storyline (one page; every other document must match this)

Updated 23 December 2026 after WP1–WP4 ran. **Version in force: the FALLBACK.** The WP4 prediction gate failed, so
the headline is the storm-stress findings (WP3) plus the existing results. There is no prediction claim.

**Title.** Working title, pending guide approval: *How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress
and Phytoplankton in the North Indian Ocean*. The registered title stays until the guide decides (see
`guide_note_title.md`). One constant switches it: `TITLE_CHOICE` in `src/picopast/meta.py`.

**Area, years and data (all open).**
- Region and years: 0–25°N, 50–100°E, 2012–2026.
- SST: NOAA OISST v2.1.
- Heatwaves: Hobday et al. (2016).
- Ocean colour: VIIRS SNPP 8-day chlorophyll-a, POC, Kd490 and PAR.
- Storms: IBTrACS.
- Subsurface: Argo.

## The question

Marine heatwaves raise the energy ocean life needs. Cyclones mix cool, nutrient-rich water up and can feed
phytoplankton. How do the two together move the balance between energy demand and phytoplankton supply? That balance
is **hypothesised ecosystem energy stress**; no animal data are used.

## Method in three lines

- Demand: ln D = (SST′/10)·ln Q10, with Q10 = 2 and 3.
- Supply: ln S = ln10·mean(chl′, POC′). Squeeze: Q = ln D − ln S.
- Anomalies and regime thresholds come from 2012–2019 only.

Heatwaves are defined from SST, so demand is high in heatwaves **by construction**. The tests therefore target supply
and the net change.

## Findings (all pre-registered; numbers from `results/headline_table.md`)

| | Finding | Estimate [95%] | Status |
| --- | --- | --- | --- |
| WP1 | All 674 periods present for all five variables; colour data cover 72% of ocean cells (cloud) | — | data |
| WP2 | Kd490 is redundant with chlorophyll-a (r = 0.91); supply = chl + POC, as fixed in advance | — | rule applied |
| H1-S | Before storms, supply is lower over heatwaves than over normal water | −0.116 [−0.189, −0.037] | **passes** (Q10 2 and 3) |
| H2a | Storms relieve the squeeze compared with matched no-storm controls, mostly through supply | −0.403 [−0.510, −0.289] | **passes** (Q10 2 and 3) |
| H2b | That relief is larger over heatwaves | +0.034 [−0.154, +0.213] | **fails** (no detectable difference) |
| H3 | The relief lasts: points relieved after one 8-day period are still relieved after two | 87% [81%, 93%] | **passes** (Q10 2 and 3) |
| WP4 | A model predicting the post-storm squeeze from pre-storm conditions | skill vs climatology +0.21 [−0.04, +0.35] | **gate failed** |
| final | Heatwaves do not meaningfully change the post-cyclone chlorophyll bloom (448 storms) | −0.008 [−0.030, +0.014] log10 | final, not reopened |
| WP5.1 | Cloud gaps do not change that verdict (relaxed windows −0.007 [−0.026, +0.011]) | — | check passed |

**One-sentence result.** Heatwave water enters a cyclone with less phytoplankton supply. Storms relieve the squeeze
and the relief lasts, but storms over heatwaves do not detectably relieve more than storms over normal water, which
matches the final bloom verdict.

## Limits we state ourselves

- Associations, not causes; hypothesised stress, not measured effects on animals.
- Post-storm supply is missing more often over heatwaves (complete change for 55% vs 70% of points; 25 heatwave storms).
  H2b therefore rests on fewer storms (`reports/stress_data.md`).
- Recovery times and regime transitions are descriptive. Heatwave points start high, and regression to the mean is
  expected.
- VIIRS group records share inputs with chlorophyll-a; only the PACE MOANA rows (33 points) are independent.
- The test-period rise in squeezed periods mixes warming with possible VIIRS drift.

## Tiers (binding)

- picoeukaryotes: *relative index*.
- *Prochlorococcus*: *EXPLORATORY*.
- *Synechococcus*: *EXPLORATORY* in Route A. Its Route D label is a team decision (D1 in `open_items.md`).

## Main body vs appendix (applied once the title is decided, D14)

| Material | Under the working title | Under the registered title |
| --- | --- | --- |
| Stress index, storm tests H1–H3, failed model (WP1–WP4) | main body | appendix (second paper) |
| Heatwave-bloom final test, cloud check | main body | main body (RQ5) |
| Picophytoplankton records, trust gate, Route A, SHAP (Review 0 work) | community component, one section | main body |
| Harmonisation and forecast (failed gates) | short "what failed" section | "what failed" section |
| Storms end heatwaves 1982–2026; Argo warm-layer depth | appendix | appendix |

## Results that failed (reported, not hidden)

- **WP4 prediction gate:** see `reports/stress_model.md`. Ridge is no worse than LightGBM.
- **H2b:** no heatwave difference in storm relief.
- **Earlier: harmonisation gate and bloom forecast:** both failed.

## Wording rules

- Novelty: "limited evidence in the literature we reviewed". Le Grix et al. (2021) already defined compound regimes,
  so we claim only the storm-by-storm, controlled test.
- Associations, not causes. Report Q10 = 2 and 3. MOANA estimates are not cell counts.
