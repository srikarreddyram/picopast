# PicoPast: the storyline (one page; every other document must match this)

**Title (registered, unchanged).** PicoPast: Satellite-Based Evaluation and Back-Extension of PACE Picophytoplankton
Abundance Estimates for the North Indian Ocean Using Explainable Machine Learning.

**Area and sensors.** 0–25°N, 50–100°E. PACE OCI (2024 on) supplies NASA's MOANA group estimates. VIIRS SNPP (2012 to
October 2026) and NOAA-20 (2018 on) carry them back in time.

## The problem

NASA's PACE satellite now estimates three picophytoplankton groups (*Prochlorococcus*, *Synechococcus*,
picoeukaryotes) with the MOANA algorithm, but:

- MOANA has never been evaluated outside the Atlantic;
- PACE only starts in 2024.

PicoPast asks how far MOANA can be trusted in the North Indian Ocean, and whether the older VIIRS sensors can extend it
back to 2012 with honest, explainable uncertainty.

## Five research questions, and what we found

| RQ | Question | Answer (source) |
| --- | --- | --- |
| RQ1 | How far can MOANA be trusted here? | No PACE-era cell counts exist in open archives. Pre-registered pattern checks against 1991–2005 ship counts: picoeukaryotes **pass** (ρ 0.51 [0.24, 0.64]); *Synechococcus* (0.18) and *Prochlorococcus* (0.09) are inconclusive (`reports/trust_gate_fallback.md`, `results/headline_table.md`). |
| RQ2 | How much group information survives in VIIRS bands, and where is it lost? | The full PACE spectrum reproduces MOANA with skill 0.72–0.77. Five simulated VIIRS bands give 0.56–0.64. Real VIIRS gives 0.11–0.41. The largest loss is the **sensor mismatch** between simulated and real bands, not band width. WP1 showed no harmoniser recovers it better than direct training: the gate failed for all three groups (`reports/rq2_information.md`, `reports/harmonisation.md`). |
| RQ3 | Which back-extension route is best, and what does it use? | Route A (LightGBM on real VIIRS) beats climatology and ridge for every group: picoeukaryote skill 0.39 (ρ 0.91, 90% coverage 89%); cyanobacteria 0.11–0.20. The two-stage harmonised route loses to it. SHAP: the blue/green ratios lead every group (picoeukaryotes 65% of mean \|SHAP\|); *Synechococcus* also leans on position and season (30%) (`reports/reconstruction.md`, `reports/shap.md`). |
| RQ4 | Is the 2012–2026 record consistent with independent evidence? | SNPP and NOAA-20 records agree (picoeukaryote gap 0.02 SD). Cyanobacteria records drift (+0.25 SD per decade for *Prochlorococcus*), so their trends are not ocean evidence. Event test: after the 66 North Indian Ocean storms with records, picoeukaryotes rise +0.15 log10 [+0.11, +0.19], the known post-storm response (`reports/sensor_comparison.md`, `reports/cyclone_heatwave.md`). |
| RQ5 | How do the groups relate to monsoon, IOD, ENSO and marine heatwaves? | Picoeukaryotes fall with El Niño and positive IOD (study box: ONI r −0.59, DMI r −0.55 at 2 months). A heatwave does **not** meaningfully change the post-cyclone bloom (−0.008 [−0.030, +0.014] log10, 448 storms, pre-registered, final). The storm's own bloom is about 8% weaker over heatwaves (`reports/climate.md`, `reports/cyclone_heatwave_final.md`). |

## Tiers (binding; set by pre-registered tests)

- **picoeukaryotes:** *relative index*. Passed the trust gate; the two sensors agree.
- ***Prochlorococcus*:** *EXPLORATORY* everywhere. Its Route D record failed check E.
- ***Synechococcus*:** *EXPLORATORY* in Route A. Its Route D record carries "relative index (Route D)" under the Route D rule; **the team must confirm** whether that label is used (`open_items.md`).

## Headline table

The full table is `results/headline_table.md`, built by `picopast headline`.

| group | Route A spatial / temporal skill | ρ | 90% coverage | ceiling (full PACE) | tier |
| --- | --- | --- | --- | --- | --- |
| picoeukaryotes | 0.39 / 0.39 | 0.91 / 0.83 | 89% / 89% | 0.72 / 0.75 | relative index |
| *Synechococcus* | 0.20 / 0.11 | 0.67 / 0.46 | 89% / 89% | 0.77 / 0.77 | EXPLORATORY |
| *Prochlorococcus* | 0.18 / 0.18 | 0.74 / 0.70 | 89% / 87% | 0.72 / 0.71 | EXPLORATORY |

## Results that failed or were dropped (reported, not hidden)

- **Harmonisation (WP1):** failed its gate for all groups. The best harmoniser (H3) trails direct training by
  0.00–0.09 skill.
- **Forecast (WP3):** failed its gate and was dropped. On the held-out year it beat climatology by +0.05
  [−1.49, +0.33] and persistence by +0.27 [−0.55, +0.42].

## Main body vs appendix

- **Main body (about 80%):**
  - RQ1–RQ3;
  - RQ4: sensor agreement and the storm event test;
  - RQ5: climate associations and the heatwave-bloom result, with one paragraph on the column model. Argo floats show storms mix heatwave water 4.3 m *deeper*, contradicting the model's mechanism; the model was not tuned to match.
- **Cyclone material:** about 20% of the paper and the talk, no more.
- **Appendix (second paper, off-title):** "storms end heatwaves, 1982–2026" and "Argo warm-layer depth", in
  `docs/appendix_cyclone_heatwave/`. They do not use PicoPast records.

## Wording rules

- Novelty: "limited evidence in the literature we reviewed".
- Associations, not causes.
- MOANA estimates are not cell counts.
