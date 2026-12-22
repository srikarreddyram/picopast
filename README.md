# PicoPast

**PicoPast: Satellite-Based Evaluation and Back-Extension of PACE Picophytoplankton Abundance Estimates for the
North Indian Ocean Using Explainable Machine Learning**

Major project, B.Tech Computer Engineering, SRM Institute of Science and Technology. Team: Aryan Sinha and
Ramachandra TejSrikar Reddy. Guide: Dr. M. Suganiya. Plan: [PicoPast_PRD_v4.md](PicoPast_PRD_v4.md).

NASA's PACE satellite estimates three picophytoplankton groups (*Prochlorococcus*, *Synechococcus*, picoeukaryotes)
with the MOANA algorithm. MOANA was built and checked in the Atlantic only, and PACE starts in 2024.

PicoPast evaluates MOANA in the North Indian Ocean (0–25°N, 50–100°E) and carries it back to 2012 with VIIRS SNPP and
NOAA-20, using machine-learning models with held-out validation, calibrated intervals and SHAP explanations. MOANA output
is treated as a model estimate, not truth, and climate results are reported as associations, not causes.

**One-page summary: [docs/storyline.md](docs/storyline.md). Headline numbers: [results/headline_table.md](results/headline_table.md).**

## Results by research question

**RQ1: can MOANA be trusted here?**
- No PACE-era cell counts exist in open archives, so pre-registered pattern checks against 1991–2005 Indian Ocean ship
  counts decide ([rule](docs/trust_gate_preregistration.md), [result](docs/reports/trust_gate_fallback.md)).
- Picoeukaryotes pass (ρ 0.51 [0.24, 0.64]). *Synechococcus* (0.18) and *Prochlorococcus* (0.09) are inconclusive
  with MOANA.

**RQ2: how much group information survives in VIIRS bands?**
- The full PACE spectrum reproduces MOANA with skill 0.72–0.77. Five VIIRS bands simulated from it give 0.56–0.64.
  Real VIIRS gives 0.11–0.41. The largest loss is the mismatch between simulated and real bands.
- A pre-registered harmonisation step (WP1) tried to recover that loss and **failed its gate for every group**: no
  harmoniser beats a model trained directly on real VIIRS.
- [RQ2](docs/reports/rq2_information.md), [harmonisation](docs/reports/harmonisation.md).

**RQ3: which back-extension route, and what does it use?**
- Route A (LightGBM on real VIIRS) beats climatology and ridge for every group: picoeukaryote skill 0.39 (ρ 0.91, 90%
  interval coverage 89%); cyanobacteria 0.11–0.20.
- The two-step route (B), the SST+PAR route (C) and the two-stage harmonised route all do worse.
- SHAP: the blue/green band ratios lead every group (65% of the picoeukaryote model's mean |SHAP|). *Synechococcus*
  also leans on position and season (30%).
- [Reconstruction](docs/reports/reconstruction.md), [route B](docs/reports/route_b.md), [SHAP](docs/reports/shap.md).

**RQ4: is the 2012–2026 record consistent with independent evidence?**
- SNPP and NOAA-20 records agree for picoeukaryotes (typical gap 0.02 SD). The cyanobacteria records drift (+0.25 SD
  per decade for *Prochlorococcus*), so their trends are not ocean evidence.
- Event test: after the 66 North Indian Ocean storms with records, picoeukaryotes rise by +0.15 log10 [+0.11, +0.19].
- Route D (global ship counts, Indian Ocean held out) ranks the 1991–2005 stations for both cyanobacteria (ρ 0.50 and
  0.45) but is no better than chlorophyll alone. New HPLC pigments (check E) do not support its *Prochlorococcus*.
- [Sensors](docs/reports/sensor_comparison.md), [cyclones](docs/reports/cyclone_heatwave.md),
  [route D](docs/reports/route_d.md), [check E](docs/reports/check_e.md).

**RQ5: climate.**
- The picoeukaryote index falls with El Niño and positive IOD (study box: ONI r −0.59, DMI r −0.55).
- A marine heatwave does **not** meaningfully change the post-cyclone bloom (−0.008 [−0.030, +0.014] log10, 448
  storms, pre-registered, final). The storm's own bloom is about 8% weaker over heatwaves.
- A column model reproduces that 8% through shallower mixing. Argo floats contradict that mechanism (storms mix
  heatwave water 4.3 m deeper); the model was not tuned to match.
- [Climate](docs/reports/climate.md), [final test](docs/reports/cyclone_heatwave_final.md),
  [virtual experiments](docs/reports/virtual_experiments.md).

**Tested and dropped:** a 1–3 month forecast of the picoeukaryote index failed its pre-registered gate on the held-out
year ([forecast](docs/reports/forecast.md)).

**Appendix (second paper, off-title):** "storms end heatwaves, 1982–2026" and "Argo warm-layer depth", in
[docs/appendix_cyclone_heatwave/](docs/appendix_cyclone_heatwave/).

## Tiers (binding, from pre-registered tests)

| group | record | tier |
| --- | --- | --- |
| picoeukaryotes | Route A | **relative index** |
| *Synechococcus* | Route A | EXPLORATORY |
| *Synechococcus* | Route D | "relative index (Route D)" under the Route D rule; **team to confirm** ([open items](docs/open_items.md)) |
| *Prochlorococcus* | Route A and Route D | EXPLORATORY |

## PicoPast Explorer (the demo)

```bash
.venv/bin/picopast serve --demo        # synthetic data, runs anywhere
.venv/bin/picopast explorer-build      # once, from data/products/reconstruction (a few minutes)
.venv/bin/picopast serve               # real data, http://localhost:8501
```

The app shows:
- a group selector and a month slider (2012–2026);
- maps of the median, 5%, 95% and interval width, with a tier badge and an out-of-range overlay;
- a SHAP panel;
- storm tracks with 8-day before/after maps.

To run it on another laptop, copy `data/products/explorer/` (64 MB).

## Setup

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev,ml,explorer]"
.venv/bin/python -m pytest          # 115 tests, no network
```

NASA downloads need a free Earthdata account. `picopast login` puts the credentials in `~/.netrc`, never in this
repository.

## Commands

`picopast --help` lists them all. The ones behind the results above:

| Command | What it does |
| --- | --- |
| `picopast moana-run`, `moana-check` | Our MOANA run over the box; check against NASA's Atlantic L4 output |
| `picopast reconstruct` | Route A back-extension, 2012–2026, all groups, tiered → `docs/reports/reconstruction.md` |
| `picopast rq2` | Full PACE spectrum against simulated and real VIIRS bands → `docs/reports/rq2_information.md` |
| `picopast harmonise` | WP1: harmonise real VIIRS onto simulated bands (pre-registered gate) → `docs/reports/harmonisation.md` |
| `picopast shap` | WP2: SHAP explanations of Route A and Route D → `docs/reports/shap.md` |
| `picopast forecast` | WP3: gated 1–3 month forecast → `docs/reports/forecast.md` |
| `picopast headline` | WP6: builds `results/headline_table.md` from the score files |
| `picopast route-b`, `route-d`, `route-d-reconstruct`, `check-e` | Other routes and their pre-registered checks |
| `picopast climate`, `climate-maps` | RQ5 climate associations |
| `picopast cyclone-heatwave`, `final-test`, `virtual` | RQ4/RQ5 storm work (pre-registered) |
| `picopast heatwave-end`, `heatwave-depth` | Appendix studies |
| `picopast explorer-build`, `serve [--demo]` | The Explorer |

`config/picopast.yaml` is the single place that defines the box, regions, seasons, periods and thresholds.

## Layout

```
config/picopast.yaml        the one study config
src/picopast/
  moana/                    our MOANA run, NASA's tables, the Atlantic check
  ingest/                   NASA catalogue search, box-subset downloads, OISST, DMI, ONI
  insitu/                   ship-count archives, common table layout
  splits.py, metrics.py     spatial-block folds, temporal hold-out, skill, bootstrap
  reconstruct.py, rq2.py    Route A and the information budget
  harmonise.py, shap_explain.py, forecast.py, headline.py   WP1, WP2, WP3, WP6
  explorer/                 the Streamlit app and its data builder
docs/
  storyline.md              the one-page story every document follows
  *_preregistration.md      rules committed before each test
  reports/                  generated reports
  appendix_cyclone_heatwave/  second-paper material
  open_items.md             decisions and blockers
results/headline_table.md   built by `picopast headline`
data/                       not in git; rebuilt from the config
```

## Rules we hold ourselves to

- **Pre-registration.** Every test is pre-registered in `docs/` and committed before it runs. Later changes go in a
  dated change log, labelled post-hoc.
- **No leakage.** Scalers, climatologies, harmonisers and models are fitted inside training folds only (2° spatial
  blocks, last-6-months hold-out).
- **Baselines.** Every table has a seasonal climatology and ridge (persistence for forecasts) and reports 90% interval
  coverage.
- **Honest results.** Nulls and failures are reported as such. Tests use made-up arrays to check arithmetic; no result
  is drawn from them.
- **Novelty wording:** "limited evidence in the literature we reviewed".
- **Open data only.** Ship data come from open archives and published tables; nobody is contacted.
