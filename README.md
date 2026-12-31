# PicoPast

**How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean**
(working title, pending guide approval). Registered title: *PicoPast: Satellite-Based Evaluation and Back-Extension of
PACE Picophytoplankton Abundance Estimates for the North Indian Ocean Using Explainable Machine Learning*.

Major project, B.Tech Computer Engineering, SRM Institute of Science and Technology. Team: Aryan Sinha and
Ramachandra TejSrikar Reddy. Guide: Dr. M. Suganiya.

## The story

<!-- story:start (written by `picopast story`; change src/picopast/story.py, not this block) -->

A marine heatwave puts a warm lid on the sea and keeps nutrients below. A cyclone breaks the lid. The North Indian Ocean gets both. **Can cyclones undo what marine heatwaves do to phytoplankton, the microscopic algae that feed the sea?**

**Where a cyclone strikes, yes, for a few weeks. Across the sea, no. Heatwaves reach about 5 times as much water as cyclones do, so cyclones give back only about 15% of the hospitable water that heatwaves take.**

![Heatwaves and cyclones: strength, reach and balance](docs/reports/figures/habitat_balance.png)

1. **We built a ruler:** a satellite record of the picoeukaryotes from 2012 to 2026, the only group of three whose estimates passed our check against ship counts (1993–2005, mostly the Arabian Sea). Counts from the Pacific and the South China Sea support its colour rule, but plain chlorophyll does about as well in the Pacific and the deep South China Sea. Newer counts in the eastern Indian Ocean do not support the index.
2. **Heatwaves take:** 15 points less of the sea is hospitable, and phytoplankton supply is 11% lower.
3. **Cyclones give back:** hospitable water rises by 18 points for a few weeks, and energy stress falls by 33%.
4. **A heatwave does not spoil the gift,** as far as we can see: three tests found no difference, and heated water goes from 11 points below normal to 13 above.
5. **Yet the books do not balance:** only about 15% [5–32%] comes back, mostly because heatwaves reach about 5 times as much water. If the warming itself is not counted as heatwaves, it is 32% [11–69%].
6. **The gap is recent:** in 1982–1996 both reached about the same share of the sea; in 2012–2026 heatwaves reach 17% and cyclones 3%. Without each place's warming trend, heatwaves reach 8% then and now. In 1997–2011 cyclones gave back 49% [14–101%].
7. **We can see it coming, though less well after a cyclone:** the forecast is right for 88% of the sea over the next 8 days and 86% for days 9 to 16; the season alone gets 83%. The forecast for 1 to 8 January 2027 was written down before those days began.

**Other data agree:** floats in the water (34% [20–45%] less chlorophyll in heatwaves), the same floats after a cyclone (105% [63–158%] more), NOAA's own heatwave maps (11% [4–23%] given back) and the years 1997–2011.

At today's reach, cyclones cannot make up for heatwaves. What a cyclone leaves behind is a pocket of better water that lasts a few weeks, not a recovery of the sea. These are associations, not causes.

<!-- story:end -->

The evidence for each step, what failed and the limits: **[docs/storyline.md](docs/storyline.md)**. Every headline
number: [results/headline_table.md](results/headline_table.md).

## The paper

The story above is one sea and 14 years. The paper asks the same question of six oceans and 28 years: **added up over many years, do cyclones give back the phytoplankton
that heatwaves take away?** Definitions, tests and predictions were fixed before any result:
**[docs/paper/](docs/paper/README.md)**.

- **Only in part, and very unevenly.** Chlorophyll is 7–22% lower in a heatwave, in all six oceans. Cyclones give back 40% [28–60%] of that loss, all six together.
- **The loss lasts as long as the heat, the gain outlasts the storm.** Nine tenths of the loss of a long heatwave are there in its first 8 days, and most of it is gone 8 days after its end. What a cyclone gives fades over
  ten weeks. Where a cyclone passes at the end of a heatwave, chlorophyll in the next 8 days is 9% higher than in other water; where none passes, 2% lower.
- **Counted in hospitable water**, the richer half of each ocean: on an average day heatwaves take 0.89 million km² of it and cyclones add 0.52 million, which is 59% [38–92%].
  In the North Indian Ocean alone it is 32% [16–61%], and 19% [6–42%] since 2012. The 15% of the story above are for its two seas, 2012–2026, and for the picoeukaryote index.
- **Our prediction did not hold.** We had written that cyclones give back only part of the loss in every single ocean. In three of the six the data do not rule out a full return.
  Three smaller predictions about the timeline failed too: the loss of a long heatwave does not clearly grow over its first 32 days; something is still missing 65 to 72 days
  after a heatwave; and water where a cyclone passed at the end is still clearly greener than water without one in the last 24 of those 72 days.
- **The balance is tipping.** The share given back was 81% [55–124%] in 1998–2011 and 26% [17–42%] in 2012–2025. Heatwave days rose from 5% to 16% of all waters and days; the gain
  from cyclones did not grow. Without the two years with the most heatwave days, 2023 and 2024, it is 31% [20–51%], still clearly lower than before.
- **Below the surface** floats see the heatwave loss over the whole upper 200 m, but no gain there after cyclones. Part of what looks like a gain from space may only have moved up.
- **A fault in our first method**, found by one of its own tests, had made the gain from cyclones too small (30% [19–48%] instead of 40%). Both results are in
  **[results.md](docs/paper/results.md)**, and the verdicts are those of the first analysis.

## Where each step was worked out

| Step | Report | Rules, committed before the run |
| --- | --- | --- |
| 1. The ruler | [trust gate](docs/reports/trust_gate_fallback.md), [reconstruction](docs/reports/reconstruction.md) | [trust gate](docs/trust_gate_preregistration.md) |
| 1. The ruler, checked again | [confusion matrices](docs/reports/confusion_matrices.md), [newer ship counts](docs/reports/ship_checks_new.md), [more satellites](docs/reports/new_inputs.md), [another sea](docs/reports/other_seas.md), [other settings](docs/reports/model_settings.md) | [accuracy](docs/accuracy_preregistration.md) |
| All steps, computed twice | [a second program](docs/reports/second_program.md) that shares no code with the first gives the same headline numbers | check of the code, added afterwards |
| 2–5. Take, give back, balance | [hospitable water](docs/reports/habitat_comparison.md), [maps at 4.6 km](docs/reports/zone_maps.md) | [hospitable water](docs/habitat_preregistration.md) |
| 2–4. Energy stress | [index](docs/reports/stress_index.md), [storm tests](docs/reports/stress_storms.md), [data audit](docs/reports/stress_data.md) | [stress index](docs/stress_index_preregistration.md) |
| 4. The bloom (final) | [final test](docs/reports/cyclone_heatwave_final.md), [cloud check](docs/reports/cloud_bias.md) | [cyclones and heatwaves](docs/cyclone_heatwave_preregistration.md) |
| 5. Heatwave endings | [1982–2026](docs/appendix_cyclone_heatwave/heatwave_end.md) | same file |
| 6. Reach since 1982 | [hospitable water](docs/reports/habitat_comparison.md#has-the-reach-always-been-so-uneven) | descriptive, added afterwards |
| 5–6. Without the warming | [heatwaves without the warming trend](docs/reports/moving_normal.md): 32% given back instead of 15%, and the reach has not grown | [accuracy](docs/accuracy_preregistration.md), Part M, added afterwards |
| 7. The forecast | [forecast](docs/reports/habitat_forecast.md); [deep networks beside it](docs/reports/forecast_deep.md); [the coming days](docs/reports/forecast_now.md), written down before they begin, and [the best network on the same days](docs/reports/forecast_beside.md) | [hospitable water](docs/habitat_preregistration.md), Parts B and C; [accuracy](docs/accuracy_preregistration.md), Part L |
| What failed | [stress model](docs/reports/stress_model.md), [monthly forecast](docs/reports/forecast.md), [harmonisation](docs/reports/harmonisation.md) | one file each in [docs/](docs/) |

## The ruler: how the phytoplankton record was built and checked

This was the Review 0 work. The story stands on it.

**RQ1: can MOANA be trusted here?**
- Pre-registered pattern checks against 1993–2005 Indian Ocean ship counts decide
  ([rule](docs/trust_gate_preregistration.md), [result](docs/reports/trust_gate_fallback.md)). From the PACE years only one
  cruise with open counts crossed our box, and clouds left 9 of its 503 station-days: too few to judge.
- Picoeukaryotes pass (ρ 0.51 [0.24, 0.64]). *Synechococcus* (0.18) and *Prochlorococcus* (0.09) are inconclusive
  with MOANA.
- 165 of the 181 stations are in the Arabian Sea, where the picoeukaryotes also pass on their own (0.45 [0.20, 0.56]). The
  Bay of Bengal has 16, all along its southern edge: too few to test it.
- **Newer counts are mixed** ([new ship checks](docs/reports/ship_checks_new.md)). In the east of our box, 2015–2019, the
  index does not rank 76 stations of four cruises (ρ −0.06 [−0.28, 0.18]); all of them lie in water it already calls not
  hospitable. Its colour rule, learned in our seas only, does rank stations elsewhere: 78 in the Pacific, 2016–2018 (ρ 0.82
  [0.63, 0.89]; plain chlorophyll 0.83), and 336 in the South China Sea, 2006–2012, inside seven cruises (0.48 [0.36, 0.56];
  chlorophyll 0.37; both 0.28 where the sea is deeper than 200 m). Three Indian cruises, 2019–2021, left too few stations to say.
- Our MOANA code matches NASA's own Atlantic file on 32,550 pixels (typical difference 0.3% for picoeukaryotes;
  `picopast moana-check 2025-01-15`).

**RQ2: how much group information survives in VIIRS bands?**
- The full PACE spectrum reproduces MOANA with skill 0.72–0.77. Five VIIRS bands simulated from it give 0.56–0.64.
  Real VIIRS gives 0.11–0.39. The largest loss is the mismatch between simulated and real bands.
- A pre-registered harmonisation step (WP1) tried to recover that loss and **failed its gate for every group**: no
  harmoniser beats a model trained directly on real VIIRS.
- [RQ2](docs/reports/rq2_information.md), [harmonisation](docs/reports/harmonisation.md).

**RQ3: which back-extension route, and what does it use?**
- Route A (LightGBM on real VIIRS) beats climatology and ridge for every group: picoeukaryote skill 0.39 (ρ 0.91, 90%
  interval coverage 89%); cyanobacteria 0.11–0.20.
- The story uses the same model without sea temperature, so that a heatwave cannot lower the index by construction. On six
  held-back months its error is 38% below the seasonal average's (ρ 0.83), and it puts 88% of the pixels on the right
  side of the median; the season alone gets 80% (`picopast record-check`).
- In a sea it never saw, the South China Sea, the model puts 81% [79–83%] of the pixels on the right side against PACE; that
  sea's own season gets 74% ([another sea](docs/reports/other_seas.md)).
- More satellites help a little. With OC-CCI, MODIS-Aqua and the neighbouring pixels the error against PACE is 5% lower on new
  places and 7% on new months. On a full record made that way the story's four tests give the same answers, with 14% [4–29%]
  given back ([more satellites](docs/reports/new_inputs.md)). It serves as a check; the record of the story stays as it is.
- The two-step route (B), the SST+PAR route (C) and the two-stage harmonised route all do worse.
- SHAP: the blue/green band ratios lead every group (65% of the picoeukaryote model's mean |SHAP|). *Synechococcus*
  also leans on position and season (30%).
- [Reconstruction](docs/reports/reconstruction.md), [route B](docs/reports/route_b.md), [SHAP](docs/reports/shap.md).

**RQ4: is the 2012–2026 record consistent with independent evidence?**
- SNPP and NOAA-20 records agree for picoeukaryotes (typical gap 0.02 SD). The cyanobacteria records drift (+0.25 SD
  per decade for *Prochlorococcus*), so their trends are not ocean evidence.
- Event test: after the 66 North Indian Ocean storms with records, picoeukaryotes rise by +0.15 log10 [+0.11, +0.19].
- Route D (global ship counts, Indian Ocean held out) ranks the 1993–2005 stations for both cyanobacteria (ρ 0.50 and
  0.45) but is no better than chlorophyll alone. New HPLC pigments (check E) do not support its *Prochlorococcus*.
- [Sensors](docs/reports/sensor_comparison.md), [cyclones](docs/reports/cyclone_heatwave.md),
  [route D](docs/reports/route_d.md), [check E](docs/reports/check_e.md).

**RQ5: climate.**
- The picoeukaryote index is highest in the north-east monsoon (+0.49 SD against the year's mean) and lowest just before the
  summer monsoon (−0.50 SD).
- It falls with El Niño and positive IOD (study box: ONI r −0.59, DMI r −0.55; −0.52 and −0.47 in the record without sea
  temperature).
- A marine heatwave does **not** meaningfully change the post-cyclone bloom (−0.008 [−0.030, +0.014] log10, 448
  storms, pre-registered, final). The storm's own bloom is about 8% weaker over heatwaves.
- A column model reproduces that 8% through shallower mixing. Argo floats contradict that mechanism (storms mix
  heatwave water 4.3 m deeper); the model was not tuned to match.
- [Climate](docs/reports/climate.md), [final test](docs/reports/cyclone_heatwave_final.md),
  [virtual experiments](docs/reports/virtual_experiments.md).

**More on cyclones, heatwaves and depth:** [docs/appendix_cyclone_heatwave/](docs/appendix_cyclone_heatwave/) holds the
two longer studies, "storms end heatwaves, 1982–2026" and "Argo warm-layer depth".

## Tiers (binding, from pre-registered tests)

| group | record | tier |
| --- | --- | --- |
| picoeukaryotes | Route A | **relative index** |
| *Synechococcus* | Route A | EXPLORATORY |
| *Synechococcus* | Route D | "relative index (Route D)" under the Route D rule; **team to confirm** ([open items](docs/open_items.md)) |
| *Prochlorococcus* | Route A and Route D | EXPLORATORY |

## The app (the demo)

```bash
.venv/bin/picopast serve --demo          # made-up data, runs anywhere
.venv/bin/picopast serve                 # real data, http://localhost:8501
```

One app, four views:
- **Hospitable water:** the story on a map. Pick any 8 days from 2020 on and see the forecast, what the satellite then
  saw, where the heatwaves were and which cyclones passed, next to the balance of what is taken and given back.
- **The coming days:** the newest forecast with the date it was written down, beside what is normal or what a deep network says about
  the same days. Its score appears when the satellite has seen the days. The files are in [results/forecasts/](results/forecasts/) and are never changed.
- **Storm Explorer:** one storm at a time. Its track, the sea before and after, energy stress, and the prediction of a
  model that never saw it (labelled with its failed gate).
- **Picophytoplankton records:** monthly maps of each group, 2012–2026, with intervals and tier labels.

Build the data once with `picopast zone-explorer-build`, `storm-explorer-build` and `explorer-build`. To run the app on
another laptop, copy `data/products/zone_explorer/`, `storm_explorer/` and `explorer/` there. The forecasts come with this repository.

## Setup

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt     # the exact versions behind the results
uv pip install --python .venv/bin/python --no-deps -e .
.venv/bin/python -m pytest          # all tests run offline
```

For the newest versions instead: `uv pip install --python .venv/bin/python -e ".[dev,ml,explorer,docs]"`, and `deep` for the networks (PyTorch).
On 29 December 2026 a fresh copy of this repository, without any data, passed its tests both ways; the few that need our stored results are skipped there.

NASA downloads need a free Earthdata account. `picopast login` puts the credentials in `~/.netrc`, never in this
repository.

The Copernicus water column needs its own free login and environment; `picopast fetch-copernicus` says how.

## Commands

`picopast --help` lists them all. The ones behind the results:

| Command | What it does |
| --- | --- |
| `picopast story`, `headline` | The story (`docs/storyline.md` and the block above) and `results/headline_table.md`, from the result files |
| `picopast habitat-compare`, `habitat-history` | What heatwaves take and cyclones give back; reach since 1982 |
| `picopast habitat-forecast` | The gated forecast of hospitable water |
| `picopast forecast-deep` | Five deep networks that see the whole map, beside the published forecast. Needs the extra `deep` (PyTorch) and about four hours on an Apple M5; finished parts are kept |
| `picopast forecast-now --fetch` | Downloads NOAA-20's newest files and scores the forecasts. The next one is written every 8 days by `scripts/forecast_job.py` (or by hand with `--new`) |
| `picopast zone-hd`, `zone-maps` | Hospitable water at the satellite's own 4.6 km, 2012–2026, and maps of events picked by rule |
| `picopast confusion` | A confusion matrix for every yes-or-no result |
| `picopast ship-checks --fetch`, `other-seas`, `model-settings` | Checks of the record: newer ship counts, another sea, other settings |
| `picopast new-inputs`, `second-record` | Would more satellites make the record better, and does the story hold on a record made with them? |
| `picopast stress-audit`, `stress-index`, `stress-storms`, `stress-model` | Energy stress: data audit, index, storm tests, model gate |
| `picopast cyclone-heatwave`, `final-test`, `cloud-bias`, `virtual` | The storm table, the final bloom test, its cloud check, the column model |
| `picopast heatwave-end`, `heatwave-depth` | Storms ending heatwaves since 1982; Argo warm-layer depth |
| `picopast moana-run`, `moana-check`, `reconstruct`, `record-check` | PACE estimates over the box; the 2012–2026 record; the score of the version without sea temperature, which the story uses |
| `picopast rq2`, `harmonise`, `shap`, `route-b`, `route-d`, `route-d-reconstruct`, `check-e` | How the record was tested, and the routes that did worse |
| `picopast climate`, `climate-maps`, `forecast` | El Niño and Indian Ocean Dipole links; the failed monthly forecast |
| `picopast fetch-copernicus`, `copernicus-check` | The ARMOR3D water column and its check against Argo floats |
| `picopast serve`, `zone-explorer-build`, `storm-explorer-build`, `explorer-build` | The app and its data |
| `picopast moving-normal` | The story's four tests with heatwaves counted without the warming trend, and against the 30 years before each year |
| `picopast second-program` | The headline numbers again, by programs that share no code with this one |
| `picopast forecast-beside` | Scores the best network's live forecasts beside the published ones. The background job writes them, too. Needs the extra `deep` |
| `picopast release` | The index, hospitable water, heatwaves and cyclones as files for an archive such as Zenodo (`data/release/`), checked against the published numbers. It publishes nothing |
| `picopast review-docs`, `carbon-test` | Review I documents into `docs/review1/`; one CodeCarbon run (provisional) |

`config/picopast.yaml` is the single place that defines the box, regions, seasons, periods and thresholds.

`scripts/archive_job.sh install | status | remove` manages a small daily job on a Mac that saves the Copernicus ocean
forecast, so the zone forecast can later be tested with real forecasts.

## Layout

```
config/picopast.yaml        the one study config
src/picopast/
  story.py, headline.py     the story and the headline table, from the result files
  habitat*.py, zone_*.py    hospitable water: comparison, reach since 1982, forecast, maps at 4.6 km
  forecast_now*.py          the forecast for days that have not happened yet, from NOAA-20
  networks.py, forecast_deep*.py    deep networks and their one test against the forecast
  forecast_beside.py        the best network's live forecast, beside the published one
  confusion*.py, ship_checks*.py, tara_check.py, scs_check.py, other_seas.py, model_settings.py    checks of the record
  new_inputs.py, second_record.py    more satellites, and the story on a record made with them
  stress*.py                energy stress: index, storm tests, model
  storms*.py, final_test.py, heatwave_*.py    storm table, final bloom test, heatwave endings and depth
  moana/, reconstruct.py    our PACE estimates and the 2012–2026 record
  ingest/, insitu/          downloads from open archives; ship counts
  explorer/                 the Streamlit app and its data builders
  review1/                  generators of the Review I documents
  two_extremes/             the same question in six oceans, 1998–2025 (`docs/paper/`)
  conference/               sets the conference paper in Word and LaTeX, and fills in its live scores
scripts/second_program/     eight programs that compute the headline numbers again, without any code from src/
scripts/release/            a short program that goes with the released data and recomputes one published number from it
docs/
  storyline.md              the story every document follows
  *_preregistration.md      rules committed before each test
  reports/                  generated reports
  review1/                  generated Review I documents: backlog, design, tests, article, deck, panel answers
  paper/                    the study of six oceans: plan, rules and results
  appendix_cyclone_heatwave/  the two longer heatwave studies
  open_items.md             decisions and blockers
  code_check.md             what a line-by-line reading of every script found
results/headline_table.md   built by `picopast headline`
results/forecasts/          forecasts written down before their days, one every 8 days until 24 May 2027, and their scores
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
