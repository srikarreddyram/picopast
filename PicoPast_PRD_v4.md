# PicoPast: Product Requirements Document (v4)

*PicoPast: Satellite-Based Evaluation and Back-Extension of PACE Picophytoplankton Abundance Estimates for the North
Indian Ocean Using Explainable Machine Learning*

Major Project, B.Tech Computer Engineering, SRM Institute of Science and Technology.
Team: Aryan Sinha, Ramachandra TejSrikar Reddy (Batch B38, Panel 3). Guide: Dr. M. Suganiya, Department of Computing
Technologies.
Version 4, 22 December 2026. Supersedes v3.1 (`PicoPast_PRD.md`, kept for the record). **Target: Review I on
9 January 2027.**

Every number below comes from a script output in this repository. The one-page story is `docs/storyline.md`, and v4
follows it. Where they differ, the storyline wins and this file is corrected.

---

## 1. Summary

NASA's PACE satellite (data since March 2024) estimates three picophytoplankton groups (*Prochlorococcus*,
*Synechococcus*, picoeukaryotes) with the MOANA algorithm. MOANA was fitted to Atlantic cruise data, and NASA
distributes it only for the Atlantic.

PicoPast:
1. runs MOANA itself over the North Indian Ocean (0–25°N, 50–100°E) and tests it against ship counts;
2. measures how much group information survives in VIIRS bands;
3. compares routes for extending the estimates back to 2012 with VIIRS SNPP and NOAA-20, with calibrated intervals and
   SHAP explanations;
4. checks the extended record against independent evidence;
5. relates it to the monsoon, IOD, ENSO, marine heatwaves and cyclones.

MOANA output is a model estimate, not truth, and climate results are associations, not causes.

## 2. What changed from v3.1

| Area | v3.1 | v4 | Why |
| --- | --- | --- | --- |
| Status | Plan | Plan plus results for every RQ | The work through RQ5 is done |
| Trust gate data | 2024+ ship counts | **1991–2005 Indian Ocean counts**, pattern checks (the pre-registered fallback) | No PACE-era cell counts exist in open archives for the box |
| Tiers | usable / relative index / excluded | picoeukaryotes **relative index**; *Prochlorococcus* and *Synechococcus* **EXPLORATORY** (Route A) | Set by the pre-registered trust gate and check E |
| Cyclones and heatwaves | Not in plan | Part of **RQ4** (storm event test) and **RQ5** (heatwave × cyclone bloom), about 20% of the work. Two off-title studies go to an appendix | The v3.1 "new direction" framing is withdrawn; the work sits under the registered RQs |
| Harmonisation (WP1) | Not in plan | Pre-registered, gate +0.05 skill on both splits. **Failed** for all groups | Tests whether the RQ2 sensor-mismatch loss can be recovered |
| Forecast (WP3) | Not in plan | Pre-registered 1–3 month forecast. **Failed and dropped** | Gate on a held-out year |
| Web map | "Basic year-slider map" | **PicoPast Explorer**, a Python app (`picopast serve`) with functional tests | Review I demo |
| Timeline | All work by 31 December | Results by 26 December; documents 2–5 January; Review I 9 January | Review I date |

## 3. Corrections to v3.1 found while building

| # | v3.1 said | Correct | Record |
| --- | --- | --- | --- |
| C1 | MOANA regresses log10 abundance for all groups | ***Prochlorococcus* is regressed in linear cells/mL**; negative retrievals occur (12.6% of box pixel-days, January 2025, mostly near land) and are flagged | `docs/moana_notes.md`, open item 7, 15 |
| C2 | One set of MOANA coefficients (the ATBD) | The ATBD equations and NASA's operational table disagree for two terms. **The operational table is the default**; both can run. Our code matches NASA's Atlantic L4 output within 1% (median) | open item 8 |
| C3 | Search "PACE OCI L3M RRS" | Version 3.2 hyperspectral Rrs is in the collection **`PACE_OCI_L3M_AOP`**. No `PACE_OCI_L3M_RRS` collection exists in CMR | open item 9 |
| C4 | RSR tables at `oceancolor.gsfc.nasa.gov/resources/docs/rsr_tables` | That link is dead. Band responses come from **NOAA's calibration centre** (SNPP: Northrop Grumman October 2011 fused release; NOAA-20: DAWG at-launch V2.1) | open item 10 |
| C5 | DMI is monthly and current | NOAA PSL's DMI **ends in May 2026**. Later months are carried forward for WP3, and a no-DMI variant is reported | open item 11, `docs/forecast_preregistration.md` |
| C6 | Download whole files | A global PACE AOP daily file is 0.5–0.8 GB. The pipeline **reads only the box's HDF5 chunks** over HTTPS (about 20 MB of an 840 MB file) | open item 12 |
| C7 | OISST via OPeNDAP | NOAA PSL OPeNDAP returns **HTTP 429** after long box reads. The fallback downloads each yearly file and keeps the box (`fetch-open --oisst-method file`); the grids are identical | open item 13 |
| C8 | Coast mask from SST gaps | CMC fills SST over land, so the mask uses **CMC's `mask` flag** | open item 16 |
| C9 | SNPP vs NOAA-20 test: ≥80% of pixels agree | The test passes for every group (98–100%) but is weak, because the intervals are wide. The **typical gap in SD units** is the reported measure | `docs/reports/sensor_comparison.md` |
| C10 | Mixed-layer depth (GLORYS12) as a Route A input | **Not used.** The Copernicus account was not set up in time; this is a stated limitation | open item 1 |
| C11 | Route A MLP and fine-tuning on virtual VIIRS | **Not built.** LightGBM on real VIIRS is the Route A model. Virtual-then-real training is tested in RQ2 and WP1 | `docs/reports/rq2_information.md` |

## 4. Research questions and results

| RQ | Question | Result | Source |
| --- | --- | --- | --- |
| RQ1 | How far can MOANA be trusted in the North Indian Ocean? | Picoeukaryotes **pass** the pre-registered pattern check (ρ 0.51 [0.24, 0.64]). *Synechococcus* (0.18) and *Prochlorococcus* (0.09) are inconclusive | `docs/reports/trust_gate_fallback.md` |
| RQ2 | How much group information survives in VIIRS bands? | Full PACE: skill 0.72–0.77. Simulated VIIRS: 0.56–0.64. Real VIIRS: 0.11–0.41. The largest loss is the **sensor mismatch**. WP1 harmonisation failed its gate for all groups | `docs/reports/rq2_information.md`, `docs/reports/harmonisation.md` |
| RQ3 | Which back-extension route is best, and what does it use? | Route A (LightGBM, real VIIRS) beats climatology and ridge for every group; Routes B and C and the harmonised route lose. SHAP: blue/green ratios lead (picoeukaryotes 65% of mean \|SHAP\|) | `docs/reports/reconstruction.md`, `docs/reports/route_b.md`, `docs/reports/shap.md` |
| RQ4 | Is the 2012–2026 record consistent with independent evidence? | Sensors agree for picoeukaryotes (gap 0.02 SD). Cyanobacteria drift (+0.25 SD/decade for *Prochlorococcus*). After 66 North Indian Ocean storms, picoeukaryotes rise +0.15 log10 [+0.11, +0.19]. Route D ranks the 1991–2005 cyanobacteria counts (ρ 0.50, 0.45); check E fails *Prochlorococcus* | `docs/reports/sensor_comparison.md`, `docs/reports/cyclone_heatwave.md`, `docs/reports/route_d.md`, `docs/reports/check_e.md` |
| RQ5 | How do the groups relate to monsoon, IOD, ENSO and marine heatwaves? | Picoeukaryotes fall with El Niño and positive IOD (study box ONI r −0.59, DMI r −0.55). Heatwave effect on the post-cyclone bloom: −0.008 [−0.030, +0.014] log10 over 448 storms (no meaningful effect; pre-registered, final) | `docs/reports/climate.md`, `docs/reports/cyclone_heatwave_final.md` |

Hypotheses from v3.1, as tested:
- **Picoeukaryotes transfer best (RQ1):** supported.
- **The biggest loss is for *Synechococcus* (RQ2):** supported on real VIIRS. Temporal skill is 0.11, the lowest.
- **Direct learning matches or beats the other routes (RQ3):** supported.

## 5. Headline table (Route A, VIIRS SNPP; built by `picopast headline`)

| group | spatial / temporal skill | ρ | 90% coverage | ceiling (full PACE) | tier |
| --- | --- | --- | --- | --- | --- |
| picoeukaryotes | 0.39 / 0.39 | 0.91 / 0.83 | 89% / 89% | 0.72 / 0.75 | relative index |
| *Synechococcus* | 0.20 / 0.11 | 0.67 / 0.46 | 89% / 89% | 0.77 / 0.77 | EXPLORATORY |
| *Prochlorococcus* | 0.18 / 0.18 | 0.74 / 0.70 | 89% / 87% | 0.72 / 0.71 | EXPLORATORY |

The full table, with the NOAA-20, harmonisation and Route D rows, is `results/headline_table.md`.

## 6. Data sources (as used)

| What | Source | Notes |
| --- | --- | --- |
| PACE OCI L3M AOP Rrs, daily and 8-day | NASA OB.DAAC, collection `PACE_OCI_L3M_AOP` | 5 March 2024 to 30 September 2026; 922 daily and 118 8-day box files |
| VIIRS SNPP and NOAA-20 L3m Rrs (8-day), CHL, PAR | NASA OB.DAAC | SNPP 2012–2026; NOAA-20 2018–2026 |
| VIIRS band responses | NOAA calibration centre (C4) | Virtual VIIRS |
| SST | GHRSST CMC 0.1° (MOANA input); NOAA OISST v2.1 (predictor, heatwaves; 1991–2020 baseline) | |
| DMI, ONI | NOAA PSL, NOAA CPC | Snapshot `data/raw/indices_20261222/` for WP3 |
| Ship counts | BCO-DMO, PANGAEA, SeaBASS, MAREDAT, published tables | Open sources only; nobody is contacted |
| HPLC pigments (check E) | SeaBASS | 149 stations, 12 cruises, 2007–2025 |
| Storm tracks | IBTrACS | North and South Indian Ocean |
| Argo profiles (appendix only) | Argo GDAC | |

## 7. Method

1. **Ingest:** one config (`config/picopast.yaml`) → box-only chunk reads → 4.6 km grid → quality and coast masks.
2. **MOANA:** our own run, checked against NASA's Atlantic L4 output (C1, C2).
3. **Trust gate (RQ1):** pre-registered pattern checks against 1991–2005 counts.
4. **RQ2:** identical LightGBM models on full PACE, simulated VIIRS and real VIIRS.
5. **Routes (RQ3):**
   - A: direct, LightGBM on real VIIRS bands and ratios plus SST, position and season; 5/95% quantile models.
   - B: rebuild the spectrum, then MOANA.
   - C: SST and PAR only.
   - D: global ship counts, Indian Ocean held out.
   - Baselines: seasonal climatology and ridge.
6. **Validation:** 2° spatial blocks (5 folds) and the last-6-months hold-out. Skill = 1 − RMSE_model/RMSE_climatology.
   Everything is fitted inside training folds. 90% coverage target 85–95%.
7. **Explanation:** exact TreeSHAP (WP2).
8. **Reconstruction:** 2012–2026, 8-day, both sensors independently, with intervals and out-of-range flags.
9. **Climate and storms (RQ4, RQ5):**
   - Hobday heatwaves, lagged correlations with DMI and ONI, composites;
   - pre-registered storm tests (66 North Indian Ocean storms; final test over 448 storms);
   - a column model for mechanism (one paragraph).

## 8. Validation and success criteria (with outcome)

| Test | Pass condition | Outcome |
| --- | --- | --- |
| Spatial-block CV | Skill > 0 for every group | Pass (0.18–0.39) |
| Temporal hold-out | Skill > 0 | Pass (0.11–0.39) |
| Interval calibration | 85–95% coverage | Pass (87–89%) |
| SNPP vs NOAA-20 | ≥80% agree | Pass, weak test (C9) |
| Ship counts | Reported per group | RQ1 and Route D tables |
| Route comparison | All routes reported | A wins; B, C and harmonised reported |
| WP1 harmonisation gate | +0.05 skill over Route A, 98.33% interval > 0, both splits | **Fail**, all groups |
| WP3 forecast gate | Beats climatology and persistence on the held-out year, intervals > 0 | **Fail**, dropped |

## 9. Scope and non-goals

- **In scope:** surface open ocean, 0–25°N, 50–100°E, 2012–September 2026.
- **Non-goals:** coastal waters, subsurface plankton, causal claims, operational products, forecasts (WP3 failed).
- **Appendix, off-title:** "storms end heatwaves, 1982–2026" and "Argo warm-layer depth" (`docs/appendix_cyclone_heatwave/`).

## 10. Timeline to Review I

| Dates | Work | Status |
| --- | --- | --- |
| 22–26 Dec | WP1 harmonisation, WP2 SHAP, WP4 storyline and appendix move | Done (WP1 failed its gate) |
| 27 Dec–1 Jan | WP3 forecast, WP5 Explorer, WP6 README, PRD v4, headline table | WP3 failed and was dropped; WP5 done; WP6 done |
| 2–5 Jan | Review I documents (backlog, sprint, architecture, functional, UI, test cases, retrospective, TRL, IEEE draft, sustainability), PPT, panel questions | To do |
| 6–8 Jan | Rehearsal with the live demo | To do |
| **9 Jan 2027** | **Review I** | |

Reviews II and III and the final report follow the SRMIST calendar. The team should confirm the dates with the
coordinators.

## 11. Risks (current)

| Risk | Mitigation |
| --- | --- |
| The panel reads EXPLORATORY groups as results | Tier labels on every table, map and slide |
| "MOANA is validated" is overclaimed | RQ1 is a pattern check against 1991–2005 counts, not a PACE-era error estimate; said plainly |
| Demo fails on the day | `picopast serve --demo` runs with no data; real data are copied to the laptop in advance |
| Failed WPs are seen as wasted | They are pre-registered tests with clear answers and are reported as such |

## 12. Deliverables

- Repository with tests (`pytest`, no network) and every report generated by script.
- `results/headline_table.md`, `docs/storyline.md`, this PRD.
- PicoPast Explorer (`picopast serve`).
- Review I documents and PPT (section 10).
- IEEE-format paper draft.
- 2012–2026 dataset release (Zenodo DOI): **not done; team to decide**.

## 13. Open items for the team

See `docs/open_items.md`, section "Team decisions for Review I".
