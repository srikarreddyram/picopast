# Open items

## Before Review I: what only the team can do (28 December 2026)

The documents in `docs/review1/` are written from the results by `picopast review-docs`. These points cannot be:

1. **Backlog.** US19 to US24 were added on 27 December, US25 to US31 on 28 December and US32 to US35 on 29 December, after the work. The Product Owner
   confirms them, their priorities and their points in MS Planner. Then paste the board on the slide "Product backlog".
2. **Scrum records.** The slide "Daily scrum" is empty on purpose. Put in the Scrum roles and two or three real stand-up entries.
   Do not present it empty.
3. **Owners** for the Sprint 1 and Sprint 2 tasks, in MS Planner (D4, D12).
4. **Retrospective.** Hold it, then change the draft sheet and the slide "Retrospective" (D13).
5. **Carbon tool.** Confirm that CodeCarbon is the one chosen at Review 0 (D2, D11).
6. **Order of the slides.** The story comes first, then the demo, then the project items. If the review sheet fixes an order, move
   the sections in PowerPoint.
7. **Title.** The guide decides in the 6–13 January window (D8). The documents say "working title, pending guide approval".
8. **The article** lists the guide as an author, as the earlier draft did. Ask first, and agree on the order of names. It also
   says that IEEE asks authors to name AI-made text, figures and code: write that sentence yourselves and truthfully, and check
   every reference before anything is submitted.
9. **Rehearse with `picopast serve`** on the demo laptop (D5), and answer the panel questions in your own words.
10. **Batch number.** The title slide of the submitted Review 0 deck and the header of its speaking script say B34. The other
    Review 0 files, all file names and the Review I documents say B38. Check which one is right. If it is B34, change `BATCH` in
    `src/picopast/meta.py` and run `picopast review-docs`.
11. **Title slide.** The Review 0 deck also showed the registration numbers and the department. Add them if the Review I template
    asks for them.
12. **The forecasts make themselves, from 1 January to June 2027.** A background job on Ramachandra's Mac makes a new forecast from every 8-day
    period of NOAA-20 (rules: `docs/habitat_preregistration.md`, C7) and puts it on GitHub: five files, one commit. The first is due about 9 in the
    evening of 1 January, then one every 8 days, the last on 25 May. It looks four times a day, so the Mac has to be on and online for a while at least once in every 8 days. A
    period that was missed cannot be made up. `scripts/forecast_job.sh status` shows what it did, `scripts/forecast_job.sh remove` ends it. **The one for
    9 to 16 January must be on GitHub before 9 January:** the date there is the proof that it was written in advance. If it is not there by 7 January, run
    `picopast forecast-now --fetch --new` by hand and push `results/forecasts/`, `docs/reports/forecast_now.md` and its figure. Never edit a forecast
    that is already there. After each of them the job adds the forecast of the deep network for the same days, in a commit of its own (rule C8, `docs/reports/forecast_beside.md`).
    If that part fails, the published forecast is not touched.
    **For the demo on 9 January:** `git pull` that morning or the evening before, then open the page "The coming days" in the app. The days 27 to 31 December should then be scored, and the
    map of what the satellite saw stands beside the forecast. The days 1 to 8 January will probably not be there yet: the satellite's file comes a day or two after the period.
    The job does **not** touch the slides, because a rebuild would overwrite what you typed into them. To bring the slides up to date: `git pull`, `picopast forecast-now --fetch`,
    `picopast story`, `picopast review-docs`, but only if nobody has edited the files in `docs/review1/` by hand. If `git pull` stops because of local changes
    in `results/forecasts/` or `docs/reports/forecast_now.md`, undo those with `git checkout -- <file>` and pull again: the job's version is the newer one.
13. **Suomi NPP is gone.** Its data ended for good on 2 November 2026. The record of 2012–2026 is complete and stays as it is;
    from now on NOAA-20 does the work. The check that it can is in `docs/reports/forecast_now.md`. Say so if the panel asks.
14. **One download that needs a person with a browser (optional, but it is the best test left).** Surface counts of all three groups in
    the Bay of Bengal, August–September 2015 (18 stations) and June 2018 (27 casts), are in the supplement ("Datasheet A/B") of Grone et
    al. 2024, https://enviromicro-journals.onlinelibrary.wiley.com/doi/10.1111/1462-2920.16605, under "Supporting Information". The
    publisher refuses automatic downloads, and we do not work around that. Put the files into `data/insitu/new_counts/bob_2015_2018/`.
    Before anyone opens them beside a satellite value, a dated rule goes into `docs/accuracy_preregistration.md`. The Bay of Bengal is
    where our index has almost no ship check.

## The conference paper: the first deadline is 10 January (29 December 2026)

A seven-page paper in IEEE's layout is ready as a draft, on Ramachandra's Mac in `docs/paper/draft/conference/` (Word, PDF and an Overleaf package). It is this project: the North Indian
Ocean, the picoeukaryote index, energy stress, the balance and the forecast. The journal paper below is a different study. The guide `BEFORE_SUBMITTING.md` in the same folder has
the steps, links and fees. These points cannot be decided from the data:

- **C1. What counts, and by when.** Ask the department whether "accepted and presented" is enough or whether the paper must be online by May. IEEE papers appear two to three months
  after a conference. The quickest way to have something online is a preprint. IEEE allows one, but nobody has reviewed it, so ask whether it counts; steps and limits are in section 7 of `BEFORE_SUBMITTING.md`.
- **C2. Which conference.** One at a time; the same paper may not be under review twice. Dates read on the official pages on 29 December 2026:

  | Conference | Paper due | Answer | Final version | Held |
  | --- | --- | --- | --- | --- |
  | [IDCCSF 2027](https://ritchennai.org/IDCCSF-2027/), Chennai | 10 January | 25 January | 20 February | 19–20 March |
  | [RAEEUCCI 2027](https://www.srmist.edu.in/events/raeeucci-2027/), Kattankulathur | 20 January | 5 March | ask | 21–23 April |
  | [ViTECoN 2027](https://vit.ac.in/conference/ViTECoN-2027/), Vellore | 30 January | 20 February | 7 March | 9–10 April |

  Advice: IDCCSF first. If it says no on 25 January, there are still five days for ViTECoN.
- **C3. Authors, their order and the guide's written consent**, before the first submission. IDCCSF allows no change afterwards.
- **C4. The text.** The authors check every sentence and number, put it in their own words, and write a true sentence on the use of AI, which IEEE asks for.
- **C5. The live forecasts go in last.** Submit without them. Before the final version is due: `git pull`, then `.venv/bin/python -m picopast.conference.live` with the path of the
  edited paper. It fills in what was scored since 1 January and touches nothing else. With fewer than 12 scored periods the paper gives no verdict (rule C7).
- **C6. The article for Review I.** `docs/review1/11_Research_Article_Draft_IEEE.docx` is a shorter article on the same study. Since 29 December it says it in other words than the conference paper, so that the conference's similarity check does not
  find our own text. If the guide agrees, hand in the conference paper instead. If the department runs a plagiarism
  check on either, ask for the setting that does not store the text; otherwise the conference's own check can find it there.

## The journal paper: what only the authors can do (28 December 2026)

The journal paper asks whether cyclones give back what heatwaves take, in six oceans. Plan, steps and results are in `docs/paper/`.
These points cannot be written from the data:

- **P1. Authors.** Who is an author, in which order, with which role and institute. Ask the guide before any name is written down.
- **P2. Journal.** Advice: *Progress in Oceanography* (Elsevier). It publishes long studies of this kind, and its subscription route costs the
  authors nothing. Check the fees again on the day of sending. This also answers D10.
- **P3. The text.** The draft is on Ramachandra's Mac in `docs/paper/draft/`, which git leaves out because the repository is public. It is a draft: the
  authors check every sentence and number, add their own reading of the results and put it in their own words.
- **P4. AI.** Journals ask authors to say which AI tools were used, for the text and for code and analysis. The draft has a place for both. AI cannot be an
  author.
- **P5. Data and code.** Make a release on Zenodo and put its DOI into the paper. This makes the code citable and fixes the version (see D6).
- **P6. References.** Open every cited paper and check that it says what the draft says it says.

## Team decisions for Review I (added 22 December 2026; nothing below has been decided by the team yet)

- **D1. *Synechococcus* Route D label.** The Route D rule gives its record "relative index (Route D)" (passed check C).
  The Review I brief's rule 6 says only picoeukaryotes are "relative index" unless a pre-registered test upgrades a
  group. Check C was pre-registered, so the label can be argued either way. Decide whether slides and the paper say
  "relative index (Route D)" or "EXPLORATORY". Until then, every document marks it "team to confirm".
  *New on 28 December, and it argues for EXPLORATORY:* when nitrate is read smoothly instead of from 1° squares, the group's
  agreement with the ship counts falls from ρ 0.50 to 0.30 [0.04, 0.55] (`docs/reports/model_settings.md`).
  *Also new on 28 December, and mixed:* the Route D version ranks 23 stations of three Indian cruises as the counts do (ρ +0.73 [+0.34, +0.90]),
  but plain chlorophyll does as well, and it does not rank the eastern stations of 2015–2019 (ρ +0.03 [−0.20, +0.24]); see
  `docs/reports/ship_checks_new.md`.
- **D2. Carbon / sustainability tool.** Which tool was chosen at Review 0 (for example CodeCarbon or another tracker)?
  The sustainability set-up document needs the name.
- **D3. Instruction sheet.** The Review I pack holds the "Product-oriented Projects" sheet. Confirm with the
  coordinators whether research-oriented projects use a different sheet.
- **D4. Scrum roles and task owners.** Product owner, Scrum master and the Sprint 1 task split between Aryan and
  Ramachandra. Daily stand-ups are filled in by the team; nothing is backfilled.
- **D5. Demo laptop.** The app needs three folders that are not in git: `data/products/zone_explorer/` (8 MB),
  `storm_explorer/` (7 MB) and `explorer/` (62 MB). Copy them to the laptop used on 9 January.
  `picopast serve --demo` is the fallback.
- **D6. Dataset release.** Whether to publish the 2012–2026 record on Zenodo, and when. *Prepared on 29 December:* `picopast release` writes everything into `data/release/` (five files,
  320 MB: the index on 0.25° with heatwaves and cyclones, the maps at 4.6 km, a README, checksums, and a short program that recomputes a published number from the file). Before it goes out, the team fills in
  the authors and the licence in its README. Then: sign in at https://zenodo.org, *New upload*, add the five files, type *Dataset*, reserve the DOI, publish. A published record cannot be deleted, only followed by a
  new version. Its DOI belongs into both papers, under data. The code gets its own DOI when the GitHub repository is connected to Zenodo and a release is made there.
- **D7. Review II/III dates** from the SRMIST calendar.
- **D8. Title.** Working title "How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in
  the North Indian Ocean" vs the registered one. See `docs/guide_note_title.md`. One constant applies it:
  `TITLE_CHOICE` in `src/picopast/meta.py`; then rerun `picopast review-docs`. The guide decides, in the 6–13 January
  window.
- **D9. Course code.** 21CSP401L (15 credits) or 21CSP402L (10 credits), for the cover pages.
- **D10. BlueEco / article venue.** Which conference the IEEE draft goes to (C2 above), and whether the BlueEco
  minor-project paper is cited or merged.
- **D11. Carbon tool (same as D2).** `picopast carbon-test` logged one real run of the test suite with CodeCarbon 2.8.3 on
  27 December, labelled provisional. Repeat it with another tool if Review 0 chose one.
- **D12. Task owners for Sprint 1 and Sprint 2.** The sprint backlog leaves the Owner column blank; the Scrum Master
  fills it in MS Planner.
- **D13. Retrospective.** `docs/review1/09_Sprint_Retrospective_DRAFT.xlsx` is drawn from the commit history; the
  team edits and agrees it in a real meeting before submitting.
- **D14. Main body vs appendix.** Files stay where they are until D8 is decided. Then:

  | Material | Under the working title | Under the registered title |
  | --- | --- | --- |
  | Hospitable water: what heatwaves take, what cyclones give, the balance, reach since 1982 | main body | main body (RQ5) |
  | Forecast of hospitable water | main body | main body (RQ5) |
  | Energy stress: index, storm tests, failed prediction | main body | appendix (second paper) |
  | Final bloom test and the cloud check | main body | main body (RQ5) |
  | Do storms end heatwaves? | one number in the story; full study in the appendix | appendix |
  | Phytoplankton records, check against ship counts, Route A, SHAP | the ruler: one section | main body |
  | What failed: matching the satellites, the 1–3 month forecast, the stress prediction | short section | short section |
  | Warm-layer depth from Argo | appendix | appendix |

- **D15. Saved ocean forecasts.** Copernicus does not keep its old forecasts, so a scheduled job on Ramachandra's Mac has been
  saving them since 27 December, for a fair test in Sprint 2. A day on which the Mac is off is missed. It downloads about 130 MB
  for each new forecast and keeps 1.6 MB. `scripts/archive_job.sh status` shows how many there are: look before you tell the panel.
  Decide whether it should run until Review II. `scripts/archive_job.sh remove` stops it and keeps what was saved.


Updated 16 November 2026 (week 2), evening. Ordered by how soon each one blocks work.

## Done since week 1 (16 November)

- **Earthdata login** stored in `~/.netrc` on the main machine.
- **Atlantic MOANA check passed** (`picopast moana-check 2025-01-15`, operational
  mapping). Same 32,550 valid pixels as NASA's L4 file; median difference
  0.7% (Prochlorococcus), 0.4% (Synechococcus), 0.3% (picoeukaryotes); 95% of
  pixels within 1.9%, 3.6% and 2.3%. (Repeated 27 December with the same day's sea
  temperature; the first run had used the day before's for Prochlorococcus.)
- **OISST complete**, 1991-01-01 to 2026-11-14, no missing days. The file
  download now resumes after a dropped connection (HTTP Range).
- **Fast PACE box reader.** A PACE AOP file is ~840 MB; our box is ~20 MB of
  it. The reader walks the HDF5 chunk index in parallel and fetches only the
  box's chunks: ~10x faster than reading through xarray, values identical,
  and files stored as NASA's int16 (half the size). Tests in
  `tests/test_ingest.py`.
- **Downloads queued** (box subsets): January 2025 for PACE, CMC SST and all
  VIIRS products; then PACE 8-day and CMC SST and PACE daily for the whole PACE
  era.

## Blocking now

1. ~~Copernicus Marine account for mixed-layer depth~~ **Done 27 December:** login works; ARMOR3D water column for 2012–2026
   downloaded and checked against Argo floats (`docs/reports/copernicus_data.md`).
2. **SeaBASS files: first pass done (16 November).** The three regional
   collections that overlap the PACE era (PVST_NORTHERN_INDIAN_OCEAN,
   EKAMSAT_Pilot_ASTRAL, OCEANX_2025) hold **no flow cytometry or cell
   counts**. The two "candidate" files (`*_CLS.sb`) are flow-through
   fluorometer records, though their phycoerythrin channels (Fpe565/578/590)
   track Synechococcus-type pigment. They **do** hold HPLC pigments, including
   divinyl chlorophyll a (unique to Prochlorococcus) and zeaxanthin
   (cyanobacteria). Surface (<= 10 m) samples inside the box:
   - PACE era: 95 samples, roughly 27 station-days on 16 days. EKAMSAT Bay of
     Bengal, 28 April to 11 May 2024 (two releases, mostly distinct sample IDs),
     plus OceanX 9-10 January 2025 near the equator.
   - VIIRS era: 43 samples, EKAMSAT pilot, Arabian Sea, 11-24 June 2023.
   Files are in `data/insitu/seabass/`. ASIRI (2013) and the older collections
   are not yet opened.

## Decisions (made 16 November by Ramachandra; Aryan and the guide did not review)

3. **Trust-gate rule: fixed.** `docs/trust_gate_preregistration.md` is
   binding. Thresholds were accepted unchanged, and fallback checks were
   added: a DVChl a pigment proxy for Prochlorococcus, phycoerythrin for
   Synechococcus (exploratory only), and a same-month climatological pattern
   check against the 1993–2005 counts.
4. **Region boxes: fixed** as drafted. Bay of Bengal 5–22°N, 80–95°E;
   central/eastern Arabian Sea 8–22°N, 62–75°E.
5. **Ship-count shortfall.** See the inventory report. If the 2024+ count
   stays below about 30 matchups per group after SeaBASS files and published
   tables are read, the PRD's fallback applies (pattern comparison instead of
   absolute errors) and RQ1 and RQ4 must be worded accordingly. Decide early
   whether that changes the paper's headline.
   **Decided 16 November:** the open archives give no PACE-era cell counts in
   the box, so the fallback applies to all three groups. The paper frames
   MOANA as a **relative index checked against patterns**, not as validated
   abundances. The DVChl a pigment proxy (Prochlorococcus) and the
   climatological pattern check are written into the pre-registration. If
   the published tables (item 6) later yield 2024+ cell counts, they are
   added under the main rule, and the change log records it.
6. **Published tables.** The two 2026 papers named in the PRD could not be
   read from here (publisher pages refuse automated access or need a login).
   Someone with library access needs to check each for station-level tables
   and note the cruise dates. Record every table in a registry file with its
   source, page and who typed it.

## Corrections to the PRD found while building

7. **Prochlorococcus is regressed in linear cells/mL, not log10** (PRD section
   6 step 2 says log10 for all groups). Negative retrievals are possible and
   are flagged. Details in `docs/moana_notes.md`.
8. **The ATBD equations and NASA's operational coefficients disagree** for two
   terms. We default to the operational table and can run both.
9. **PACE Rrs collection name.** In version 3.2 the hyperspectral Rrs is in
   `PACE_OCI_L3M_AOP`; there is no `PACE_OCI_L3M_RRS` collection in CMR.
10. **The RSR table link in the PRD is dead; replaced (17 November).**
    `oceancolor.gsfc.nasa.gov/resources/docs/rsr_tables` redirects to a
    general NASA page. The band-averaged M1–M5 responses now come from NOAA's
    calibration centre (`picopast.ingest.rsr`, cached in `data/raw/rsr`):
    SNPP from Northrop Grumman's October 2011 fused release (used in IDPS),
    NOAA-20 from the DAWG at-launch public release V2.1. Response-weighted
    centres: SNPP 412.6/444.4/487.2/550.8/670.3 nm, NOAA-20
    411.4/445.0/488.9/556.6/667.3 nm, matching NASA's band labels (SNPP M1 is
    labelled 410 but centres near 412.6); widths 15–20 nm.
11. **DMI lags.** NOAA PSL's HadISST-based Dipole Mode Index currently ends in
    May 2026. The last months of the record will have no DMI unless another
    source is chosen.
12. **Download volume.** A global PACE AOP daily 4 km file is 0.5–0.8 GB, so
    the PACE era is about 970 files and several hundred GB if kept whole. The
    pipeline reads only the box from each file over HTTPS; how fast that is
    will be known after the first logged-in run.

13. **OISST server limits.** NOAA PSL's OPeNDAP service started answering
    HTTP 429 (too many requests) after two years of box-only reads. The
    download now stops cleanly on 429, and `picopast fetch-open --oisst-method
    file` fetches each global yearly file (about 0.5 GB), keeps the box and
    deletes the rest. Both methods give identical grids.

14. **Download environment.** The main machine sleeps on battery and freezes
    transfers, so long downloads run under `caffeinate -i`. The line gives
    about 3 MB/s in total, so time, not disk, limits the download plan: full
    daily PACE for the box is ~18 GB but takes about a day (~85 s per file).

15. **MOANA Prochlorococcus outside the Atlantic (first look, January 2025,
    satellite only).** Under the operational mapping, 12.6% of retrieved
    pixel-days in the box give a negative Prochlorococcus; under ATBD, 11.3%.
    The negatives cluster near land: 57% of retrievals in water within 25 km
    of land, 16% at 25–200 km, 6% beyond 200 km. Positive values are higher
    than NASA's Atlantic output and nearly flat across regions (median
    400,000–490,000 cells/mL; NASA Atlantic 2025-01-15: 274,000). Synechococcus
    and picoeukaryotes show the expected regional contrasts, for example highest
    Synechococcus in the western Arabian Sea upwelling. The linear
    Prochlorococcus regression, fitted to Atlantic data, appears to extrapolate
    here. This is consistent with NASA producing MOANA L4 only for the
    Atlantic, and it is a result to report, not a bug. Our code matches NASA's
    within 1% on the same inputs.
16. **Land mask.** CMC fills SST over land, so the coast mask uses CMC's
    `mask` flag (1 = water, 2 = land), not SST gaps. `cmc_sst` downloads now
    keep `mask`.

17. **Checks A and B: results (16 November, run once under the fixed rule).**
    See `docs/reports/trust_gate_fallback.md`.
    - **A (Prochlorococcus vs HPLC DVChl a): not supported** under both
      mappings. Only 12 of 27 station-days matched; the other 15 had fewer
      than 5 cloud-free pixels on all three allowed days (checked one by one).
      ρ = −0.05 (operational) and −0.34 (ATBD), with intervals spanning about
      −0.7 to +0.6. Read with care: this is a low-power test, not evidence
      that MOANA is wrong. DVChl a ranged only 0.023–0.054 mg m⁻³ on the
      cruise, and the matches come from one cruise in one season. Two
      station-days (8–9 May, 2.8°N 83.3°E) share a pixel and a satellite
      value. By the pre-registered rule, Prochlorococcus is **not
      reconstructed**.
    - **B (Synechococcus vs phycoerythrin, exploratory): no relationship**,
      ρ ≈ 0 over 692 pixel-days, under both mappings.
    - **C (same-month PACE-era climatology vs 1993–2005 surface counts),
      operational mapping:** picoeukaryotes **pattern consistent**, ρ = 0.51
      [0.24, 0.64], 181 stations from 13 cruises; leaving out any one cruise
      gives 0.44–0.55. Synechococcus **inconclusive**, ρ = 0.18 [−0.09, 0.38],
      197 stations. Prochlorococcus **inconclusive**, ρ = 0.09 [−0.21, 0.36],
      179 stations. Unmatched stations are all July–September (monsoon cloud
      leaves the climatology too sparse there). Under ATBD (sensitivity only)
      Prochlorococcus is consistent (0.30 [0.06, 0.47]); Synechococcus and
      picoeukaryotes are as above.
    - **First run of C counted stations twice.** The BCO-DMO compilation repeats
      PANGAEA's 1995 JGOFS stations, and the per-sample de-duplication missed
      most of them because PANGAEA gives TT053/TT054 depths in whole metres.
      That run (385 stations, 4 invented cruise labels) gave Synechococcus and
      Prochlorococcus higher ρ (operational 0.18 and 0.12; ATBD both
      "consistent"). De-duplication is now per station (1,433 records removed),
      C was rerun once, and the change log records it. The picoeukaryote result
      did not change.
    - **Decision (operational, by the pre-registered rule):** only
      **picoeukaryotes** go to the reconstruction, as a standardised relative
      index (never cells/mL). Synechococcus and Prochlorococcus are evaluated and
      reported but not reconstructed.
    - **Caveat for the paper:** MOANA picoeukaryotes track chlorophyll, so the
      pattern match may partly be a chlorophyll pattern. The week-4 baselines
      should include a chlorophyll-only climatology in the same check C, to show
      how much MOANA adds.

18. **Back-extension, first attempt (17 November).** `picopast reconstruct`
    trains on the PACE-era overlap (VIIRS SNPP 8-day + OISST vs our MOANA,
    115 periods, 1.15 million sampled pixels) and back-extends **all three
    groups** to 2012. Each output carries its trust-gate tier: picoeukaryotes
    a relative index; Synechococcus and Prochlorococcus *exploratory* (team
    request after the gate; logged in the pre-registration change log).
    Report: `docs/reports/reconstruction.md`.
    - **Training screen.** Pixels follow the trust gate's rule (MOANA flags 0)
      and must sit inside NASA's declared valid range for its MOANA product
      (Pro 0–600,000; Syn 0–300,000; peuk 0–40,000 cells/mL). Without it, 7.8%
      of PACE-era pixels (5.4% with a negative Prochlorococcus) would enter
      training as MOANA extrapolations (Synechococcus down to
      1e-38 cells/mL, Prochlorococcus down to −7.5 million), and they inflated
      the scores: Route A spatial skill was 0.39 (Pro) and 0.38 (Syn) before
      the screen and 0.18 and 0.20 after. Picoeukaryotes barely changed (0.40).
    - **Validation, Route A vs seasonal climatology (screened):** skill 0.40
      spatial / 0.39 temporal for picoeukaryotes (ρ 0.91 / 0.83), 0.20 / 0.11
      for Synechococcus, 0.18 / 0.18 for Prochlorococcus; 90% intervals cover
      87–89%. Route C (SST + PAR) never beats climatology.
    - **Early-to-late shift, not yet a trend.** Study-box index, 2023–25 minus
      2012–14: picoeukaryotes −0.14 SD, Synechococcus +0.12, Prochlorococcus
      +0.17, same sign in every region. Item 21: only the picoeukaryote
      decline is also seen by NOAA-20.
21. **SNPP vs NOAA-20 (RQ4, 17 November).** NOAA-20 back-extended
    independently (own bands, own models; 2018–2026, 402 periods; validation
    as SNPP's: picoeukaryote skill 0.40 / 0.41). Report:
    `docs/reports/sensor_comparison.md`.
    - PRD agreement test (NOAA-20 median inside SNPP's 90% interval) passes
      for all groups (98–100%), but it is lenient: the intervals carry each
      model's error against MOANA. Typical gap between the two study-box
      means: 0.02 SD (picoeukaryotes), 0.04 (Synechococcus), 0.10 (Pro).
    - **Picoeukaryotes are sensor-independent:** the records stay within
      ±0.07 SD of each other over 2018–2026, and both show a decline from
      2018–20 to 2023–25 (SNPP −0.11, NOAA-20 −0.07 SD). A candidate signal
      for the RQ5 trend tests, still a relative index.
    - **Synechococcus and Prochlorococcus are not:** the two records agree in
      the training years (by construction) and drift apart going back, with
      a winter swing of up to 0.3 SD. Their older values depend on which
      sensor is used, and the SNPP-only rise in both is not seen in NOAA-20.
      Another reason they stay exploratory.
35. **Heatwave depth from Argo floats (29 November; rules: "Heatwave depth from Argo floats"
    in `docs/cyclone_heatwave_preregistration.md`; report: `docs/appendix_cyclone_heatwave/heatwave_depth.md`).**
    - **Data:** the Argo GDAC index and 10,739 single-profile files. None failed to download
      or open. h is the isothermal layer depth from the latest good profile within 150 km
      and 10 days before D0.
    - **Checks:** float surface temperature against OISST: +0.07 °C, ρ 0.92. Heatwave water
      is 1.21 °C above WOA23 in the float data (98% of points above 0); normal water is
      0.09 °C above.
    - **H1 (primary):** deeper heatwaves survive storms more often: +19.1 points per
      doubling [+11.0, +26.6]. All the descriptive variants (anomaly depth, 75 and 300 km,
      float-confirmed heatwaves, sea level added) keep the sign.
    - **H2:** no meaningful dependence of the bloom effect on depth (as the stated power
      predicted). **H3:** no detectable dependence of cooling on depth after Holm (raw
      interval above 0, Holm p 0.054). **H4:** storms mix heatwave water 4.3 m *more* deeply
      [+1.3, +7.0], against the virtual model's −4.1 m.
    - **Fix logged:** the first report applied the 95% interval without Holm to H2–H4.
      Corrected to the written rule; H3 changed from "fades" to "no detectable dependence".
    - **Open:** the virtual model's mixing mechanism is not what the floats show. Say so in
      the paper; do not tune the model to match.
34. **Storms end heatwaves, 1982–2026 (28 November; rules: "Storms end heatwaves" in
    `docs/cyclone_heatwave_preregistration.md`; report: `docs/appendix_cyclone_heatwave/heatwave_end.md`).**
    - **Data:** OISST back to 1982 (1982–1990 newly downloaded), the same heatwave
      definition and fixed 1991–2020 baseline; 915 storms, both boxes.
    - **Checks passed before any result was read:** the rebuilt heatwave flags match
      the earlier ones on all 655 million shared cell-days, and storm and control
      survival match all 7,828 stored points.
    - **W1 (primary):** a heatwave cell under a storm is 3.5 times as likely to end
      that day [3.1, 3.8] (4.6 for 64 kt and above). Storms touch only 0.17% of
      heatwave cell-days, so they cause only 0.4% of all endings.
    - **S1:** the survival effect replicates in 1982–2001 alone (15% against 34%).
    - **S2:** heatwaves ended by storms return about 10 days *sooner*. This is not
      robust: with the control in the same latitude band it is −1.5 days
      [−11.7, +8.9].
    - **S3:** storms cut heatwave days in the next month by 30%; the cut fades
      after that.
    - **S4:** stronger, slower storms end more of the heatwave.
    - **So:** storms end heatwaves strongly but briefly. Unlike the Pacific case
      (Pun et al. 2025), they do not keep them away for months.

33. **Virtual experiments: each storm with and without its heatwave (28 November;
    rules: "Virtual experiments" in `docs/cyclone_heatwave_preregistration.md`;
    report: `docs/reports/virtual_experiments.md`).**
    - **Model:** a 1-D column (PWP mixing plus NPZD biology), started from World
      Ocean Atlas profiles and forced by each storm's own track.
    - **Runs:** 484 storms (169 heatwave and 441 normal points), 1,220 runs per
      variant, no non-finite run.
    - **Bug found and fixed (27 November).** About 4% of the first run's
      outputs ran away because the shear-mixing fraction overshot below
      density inversions. The fix and what was seen before it are in the change
      log; every variant was rerun from scratch.
    - **In the model, a heatwave weakens the bloom:** −0.031 [−0.042, −0.021]
      log10, about 7% less surface chlorophyll. Depth-integrated chlorophyll
      also falls (−1.0 mg m⁻²), so this is less growth, not only
      redistribution.
    - **Mechanism:** the warm cap makes the column more stable.
      - The mixed layer reaches 4.1 m less deep [3.5, 4.8].
      - Surface nitrate rises 0.06 mmol m⁻³ less.
      - The surface still cools 0.27 °C more, because there is more excess
        heat to lose. This matches the observed RQ1 direction.
    - **Symmetric:** adding the typical heatwave to normal storms gives the same
      effect (−0.030).
    - **Robust:** all four sensitivity variants keep the sign (−0.014 to
      −0.035). Confining the anomaly to the top 20 m halves it.
    - **Validation:** model against observed cooling ρ 0.51; against observed
      bloom ρ 0.29.
    - **Reading (descriptive):**
      - The model's −0.031 is close to T4's observed storm-driven effect
        (−0.035), and both lie inside the ±0.05 threshold.
      - Heatwaves weaken the storm's bloom slightly, by suppressing mixing and
        nutrient supply. The effect is smaller than the project defined as
        meaningful, which is what T1 found.
32. **Final confirmatory test, whole Indian Ocean (27 November; rules: "Final
    confirmatory test" in `docs/cyclone_heatwave_preregistration.md`, committed
    before any South Indian Ocean value was analysed; report:
    `docs/reports/cyclone_heatwave_final.md`).**
    - **Data added:** the South Indian Ocean (0–35°S, 30–120°E): 360 storms
      from the IBTrACS SI list, OISST 1991–2026, VIIRS (2012–2026) and
      MODIS-Aqua (2002–2012) chlorophyll.
    - **T1 sample:** 5,974 points, 148 heatwave storms and 415 normal storms,
      2002–2026.
    - **T1 (decisive, 99%): *no meaningful effect*.**
      - Effect: −0.008 [−0.030, +0.014] log10, i.e. −2% [−7%, +3%]
        chlorophyll.
      - The whole interval lies inside the ±0.05 threshold fixed in advance.
      - Heterogeneity guard: the heatwave × south interaction is +0.027
        [−0.026, +0.086], so the pooled verdict stands.
      - Power simulation: with no true effect, this design returns "no
        meaningful effect" 94% of the time; with −0.05, "weaker" 98%.
    - **The north alone is still inconclusive.**
      - North: −0.052 [−0.129, +0.024], from 27 heatwave storms.
      - South: −0.005 [−0.026, +0.017].
      - The pooled verdict rests mostly on the south (5,222 of the 5,974
        points). The rule pools the regions because the interaction includes
        zero, but the write-up must state both.
    - **T2:** no dependence on storm power, −0.012 [−0.026, +0.003]. The
      hypothesis predicted a positive interaction.
    - **T3:** neither component differs: the first period −0.012, later
      growth +0.004.
    - **T4 (storm minus the same water in no-storm years): the storm-driven
      bloom is slightly weaker over heatwaves.**
      - Effect: −0.035 [−0.057, −0.011] log10, about 8% less chlorophyll
        (2–12%); Holm p 0.016.
      - Its estimate is below the ±0.05 threshold.
      - Only 99 heatwave storms have a control year, because heatwave
        conditions on the same calendar day in another year are rare.
      - Reading (descriptive): in the south's raw means, heatwave water without
        a storm loses less chlorophyll over those weeks (−0.008 against
        −0.017). Part of the raw bloom over heatwaves is therefore not the
        storm's doing.
    - **RQ1:** cooling is stronger over heatwaves: pooled −0.41 °C [−0.52,
      −0.29], south −0.35 °C. Storms end heatwaves: 22% of heatwave cells
      survive under the storm against 47% far away (south: 28% against 52%).
    - **Answer to RQ2:** across the Indian Ocean, a heatwave does not change the
      size of the bloom by any meaningful amount. Measured against no-storm
      years, the storm's own contribution is about 8% smaller.
31. **New direction: when cyclones hit heatwaves (22 November; proposal doc
    "Project Proposal — When Cyclones Hit Heatwaves", survey `docs/literature_survey.md`,
    rules `docs/cyclone_heatwave_preregistration.md` committed before any response,
    results `docs/reports/cyclone_heatwave.md`).**
    - **Why:** the literature survey found heatwave-driven intensification,
      heatwave forecasting and heatwave drivers already published; no study,
      in any basin, tests how a heatwave changes the bloom after a cyclone.
    - **Data:** 896 track points from 83 storms (JTWC ≥ 34 kt, ≥ 50 km from
      land, 2012–2026); 267 points (39 storms) over heatwave water, 482 (60)
      over normal water. New downloads: IBTrACS v04r01, NASA-SSH sea level
      (785 weekly grids), SMAP salinity (221 storm dates).
    - **RQ2 (primary), bloom:** *no detectable difference*,
      -0.058 [-0.125, +0.004] log10. All eight
      sensitivity checks lean the same way (weaker bloom over heatwaves); two
      exclude zero (continuous exposure, 75 km disc). Strata disagree
      (weaker in the Bay of Bengal after the monsoon, stronger elsewhere).
    - **RQ1:** cooling stronger over heatwaves, -0.57 °C
      [-0.86, -0.25]. A post-hoc check against far-away water
      of the same heatwave status leaves -0.40 °C [-0.76,
      -0.03]: about half the gap is heatwaves decaying anyway.
      Storms end heatwaves: 9% of heatwave cells under storms
      still in a heatwave 5 days later against 31% far away.
    - **Retitled (22 November):** *How marine heatwaves change the phytoplankton
      response to cyclones in the North Indian Ocean*.
    - **RQ3 extended to all storms with PicoPast's records** (pre-registered
      before it ran; versions built without sea temperature are primary):
      picoeukaryotes +0.146 [+0.105, +0.187]
      and *Synechococcus* +0.138 [+0.073, +0.202] rise after
      storms, *Prochlorococcus* -0.163 [-0.218, -0.109] falls
      (exploratory); the shift towards larger cells is +0.31 and
      +0.30 log10 relative to *Prochlorococcus*. A heatwave does not
      detectably change any group's response. These are model-implied responses,
      driven mostly by chlorophyll, not counts. PACE MOANA agrees on the
      picoeukaryote sign for 5 of 6 storms.
    - **RQ4:** cooling is predictable on unseen storms (ridge skill
      +0.45, ρ 0.73);
      the bloom less so (+0.28); heatwave inputs add
      no skill beyond plain pre-storm temperature.
    - **Replication (2002–2011, MODIS-Aqua; rules committed before it ran):** 460
      points from 50 storms, but only 7 storms crossed heatwave water
      (6% of points against 30% after 2012), so alone it is *not
      enough data* (-0.039 [-0.185, +0.177]). Pooled 2002–2026:
      -0.052 [-0.114, +0.005], i.e. a bloom about 11% weaker
      (23% weaker to 1% stronger): **RQ2 stays *no detectable
      difference***; large effects and strengthening are ruled out. Cooling
      replicates: pooled -0.61 °C [-0.85, -0.33].
    - **Next:** the write-up (report and paper draft); chlorophyll for October–November
      2026. Mixed-layer depth: used since 27 December in `docs/reports/habitat_comparison.md`.
30. **Check E: Prochlorococcus fails the new pigment test (21 November;
    `docs/reports/check_e.md`, rules in `docs/check_e_preregistration.md`, committed
    before the test).**
    - **New data:** no new cell counts exist in PANGAEA, BCO-DMO, gVOD or SeaBASS.
      SeaBASS holds HPLC pigments: 149 surface station-days in the box from 12
      cruises (CLIVAR 2007, Tara 2010, GO-SHIP I07N 2018, EKAMSAT 2023 and 2024,
      GO-BGC 2023, Bio-GO-SHIP I09N 2025, SO-PACE TN444 2025, OceanX 2025).
    - **Result:** Route D's *Prochlorococcus* record vs divinyl chlorophyll a,
      same 8-day period, 2012 on: ρ −0.07 [−0.30, +0.16] (69 stations, 6
      cruises), *not consistent*; the same-month pattern −0.02. Chlorophyll alone
      and MOANA fail it too. **Binding decision: *Prochlorococcus* is exploratory.**
    - **Why (post hoc):** the pigment follows total chlorophyll (ρ 0.76); the
      1993–2005 cell counts fall where chlorophyll rises. Cells and pigment rank
      stations in opposite ways here, so the two pre-registered tests disagree.
    - **To settle it:** *Prochlorococcus* cell counts from 2012 on (NIO Goa and
      the EKAMSAT/BoBBLE groups are the likeliest holders). *Synechococcus* is
      untested by check E (zeaxanthin is shared; no new counts) and stays a
      relative index on check C.
    - Also fixed: the HPLC reader now reads three SeaBASS layouts, and rows
      without a sample ID are no longer merged (PACE-era count unchanged, 27).
29. **Route D record for the cyanobacteria, 2012–2026 (21 November;
    `docs/reports/route_d_reconstruction.md`, overview in `docs/reports/comparison.md`).**
    `picopast route-d-reconstruct`: D2 rebuilt *Synechococcus* and
    *Prochlorococcus* for all 674 eight-day periods (SNPP) and 402 (NOAA-20).
    The pre-registered decision; tier "relative index, Route D".
    - **Sensors agree:** r 0.97–1.00, drift −0.03 and +0.05 SD per decade, down
      from +0.13 and +0.25 in the old MOANA-based records. Same result with the
      no-SST models, which see only what differs between the satellites.
    - **The old records' significant 2012–2025 rises are gone:** they were the
      SNPP drift. The new and old records disagree on timing (monthly anomaly
      r −0.48 to +0.15).
    - **Synechococcus:** lower after El Niño and positive IOD (r −0.56 / −0.60)
      and during heatwaves (−0.56 on the maps), but most of that is the SST
      input. Without SST: r −0.41 / −0.34, heatwave −0.25. The Bay of Bengal
      trend (−0.24 per decade) disappears without SST.
    - **Prochlorococcus:** higher during heatwaves (+0.26 on the maps, 68% of
      cells clear; study box +0.15 [+0.06, +0.20]). This holds without SST,
      so it comes through low chlorophyll and high light. Weak ENSO and IOD
      links.
    - **Found and fixed:** Route D's reliable pixels thin out during heatwaves.
      *Prochlorococcus* training SST ends at 29.9 °C, so the warmest water drops
      out, and this had hidden the *Prochlorococcus* rise in the regional
      average. The report now gives all-valid-pixel results next to the
      reliable-pixel ones. The picoeukaryote record is not affected (its
      in-range share is ≈ 90% in both heatwave and normal periods).
    - **Limits:** 57% of *Prochlorococcus* pixels and 74% of *Synechococcus*
      pixels are inside the training range.
28. **Route D passes for the cyanobacteria (20 November; `docs/reports/route_d.md`,
    rules in `docs/route_d_preregistration.md`, committed before the test).**
    A LightGBM model trained on MAREDAT ship counts from the rest of the
    world ocean (5,445 surface stations, Indian Ocean excluded) on SST,
    chlorophyll, PAR, nitrate and season, with importance weights towards
    the box's conditions (D2), scored exactly like MOANA in check C:
    *Synechococcus* 0.50 [0.31, 0.64], *Prochlorococcus* 0.45 [0.25, 0.63],
    both *pattern consistent*; paired against MOANA +0.32 and +0.35 with
    intervals above zero. Picoeukaryotes 0.52, no better than MOANA (stays).
    Caveats: D2 is no better than chlorophyll alone (paired +0.14 and +0.01,
    intervals include zero), so the gain is in getting each group's map,
    not in new information; a few dozen warm-pool Pacific samples carry
    most of the weight, but leaving out any contributor or the whole warm
    pool keeps every group passing (lowest: *Synechococcus* 0.32 [0.13, 0.51]).
    Next: reconstruct both groups from D2 for 2012–2026 (pre-registered
    decision), with the SST-free repeat for any climate result.
27. **RQ5 per 0.25° cell (20 November; `docs/reports/climate_maps.md`).**
    `picopast climate-maps`: the reconstruction's reliable pixels averaged
    into OISST cells, composites per cell with year-resampled intervals.
    Picoeukaryotes: El Niño and positive IOD lower the index in the
    Arabian Sea (5–15°N: −0.32 and −0.44 SD, 83–93% of cells clear) while
    most of the Bay of Bengal does not move and its north rises slightly
    (+0.11): the regional average hid a west–east split. Heatwaves lower it
    almost everywhere (96% of cells clear; Bay of Bengal −0.25, Arabian Sea
    −0.38). Checks: a model without SST keeps 71–74% of each signal with
    the same pattern (r 0.98–0.99); NOAA-20 gives the same maps for
    2018–2026 (pattern r 0.96–0.99). Cyanobacteria maps are exploratory:
    their heatwave maps split north (higher) / south (lower).
26. **RQ3 complete: Route B (17 November; `docs/reports/route_b.md`).** An MLP
    rebuilds the PACE spectrum (400–680 nm, 12 principal components) from
    the five bands; MOANA runs on it. The rebuild is accurate (median error
    under 1% at 400–550 nm, 5–10% at 620–660 nm). Trained on virtual bands
    only, it fails on real VIIRS (Synechococcus skill −0.59 to −0.91): MOANA
    amplifies the small virtual-vs-real band differences. Trained on real
    VIIRS bands paired with PACE spectra (the PRD's intent) it beats
    climatology for every group (picoeukaryotes 0.28 / 0.32,
    Synechococcus 0.06 / 0.10, Prochlorococcus 0.06 / 0.11; spatial /
    temporal) but stays below Route A (0.39, 0.20 / 0.11, 0.18). Ranking on
    real VIIRS: **A > B > C**, C no better than climatology. The PRD's
    hypothesis (direct learning matches or beats the others) holds.
25. **RQ2 (17 November; `docs/reports/rq2_information.md`).** Identical models
    reproduce MOANA from the full PACE spectrum or from the same spectrum
    through SNPP's five bands (~590,000 pixels, 118 periods). LightGBM skill
    against a seasonal climatology: full 0.71–0.77, virtual VIIRS 0.56–0.64;
    the bands cost 0.13–0.18 for every group. In rank terms Synechococcus
    loses most (temporal ρ 0.96 → 0.83, others 0.98 → 0.93 and 0.96 → 0.92):
    the PRD's hypothesis holds for ranks, not for skill.
    **Most of the PACE-to-VIIRS loss is not the bands but the sensor
    mismatch** (overpass time, cloud sampling within the 8-day composite,
    calibration, atmospheric correction): real VIIRS skill is 0.39 for
    picoeukaryotes (mismatch costs 0.17) but 0.11–0.20 for the cyanobacteria
    (mismatch costs 0.39–0.49). Their MOANA signal lives in spectral detail
    that does not survive a change of sensor, consistent with items 17, 20
    and 21. Run: 80 min, 5.7 GB peak memory.
24. **Virtual VIIRS vs real VIIRS (17 November, January 2025, 29 days, ~1.3
    million same-day pixel pairs per sensor; `docs/reports/virtual_viirs.md`).**
    Blue-green bands within ±3% (r 0.87–0.97); the blue/green ratio behind
    chlorophyll: bias −0.006 (SNPP) and +0.026 (NOAA-20), r 0.93–0.94. Two
    outliers, documented, not corrected: the red band reads +16% to +34% in
    relative terms on tiny values (~0.0001 sr⁻¹), and **NOAA-20's 411 nm band
    reads about 17% below PACE and SNPP** (virtual − real +25%), an offset in
    NOAA-20's own L3m product. Each sensor has its own models, so a constant
    offset is learned; a drifting one would not be.
23. **RQ5, first pass (17 November).** `picopast climate`, SNPP record,
    reliable pixels only (`docs/reports/climate.md`). Picoeukaryotes:
    - **No trend** 2012–2025 (study box −0.02 SD/decade, p = 1.0).
    - **ENSO and IOD:** lower after El Niño and positive IOD (study box r =
      −0.59 with ONI at lag 0, −0.55 with DMI at lag 2; FDR p < 0.01;
      effective n 40–57). NOAA-20 alone over 2018–2026 gives the same
      (−0.53, −0.62). ONI and DMI co-vary, so the two cannot be separated.
    - **Marine heatwaves:** 0.25–0.36 SD lower during heatwave periods in
      every region, intervals clear of zero.
    - **The 2019 positive IOD on its own** is unremarkable (z −1.0 to +0.2).
    - **SST is a model input, so the associations were rechecked with a model
      trained without SST:** heatwave −0.18 to −0.25 SD, ONI r −0.52, DMI r
      −0.47 in the study box. About three quarters of each association
      survives on VIIRS optics alone.
    - Synechococcus and Prochlorococcus show significant upward trends, but no
      larger than SNPP's drift against NOAA-20 (+0.13 and +0.25 SD/decade):
      not evidence of change in the ocean.
    - Still to do: mixed-layer depth as a covariate of these trends (the data are here since
      27 December), pixel-level composite maps, monsoon-phase composites.
22. **PACE download complete (17 November, 12:52).** 922 daily and 118
    8-day box files: everything NASA's archive holds for 5 March 2024 to
    30 September 2026. NASA has no PACE L3M data yet for October 2026, so the
    PACE era ends on 30 September in practice (config still says 31 October).
    The 18 other missing days are archive gaps, the longest 25–29 May 2024.
20. **Does MOANA add to chlorophyll? (17 November, descriptive, after the
    gate.)** Check C rerun with a PACE-era VIIRS chlorophyll climatology in
    place of MOANA, same stations (`docs/reports/chlorophyll_comparison.md`).
    Picoeukaryotes: MOANA ρ 0.52, chlorophyll 0.47, difference +0.05
    [−0.08, +0.14]; partial ρ of MOANA given chlorophyll 0.25 [−0.01, 0.45], a
    hint of added information, not established. Synechococcus: chlorophyll
    does better (0.35 vs 0.19, difference −0.17 [−0.49, −0.03]).
    Prochlorococcus: low chlorophyll does far better (|ρ| 0.43 vs 0.07,
    difference −0.35 [−0.73, −0.11]); MOANA adds nothing (partial −0.01). For
    the paper: at the level of 1993–2005 patterns, MOANA's picoeukaryote index
    is about as good as chlorophyll and the cyanobacteria are worse. Say so.
19. **SNPP 8-day record in 2026 stops at 28 August** in NASA's archive (plus
    one period, 22–29 September). The training overlap therefore ends there;
    NOAA-20 has 34 periods in 2026.

## Not started (by design)

- Zarr cube builder: waits for the first real PACE and VIIRS files so it is
  written against actual file layouts.
- Routes A, B, C, baselines, intervals, SHAP (weeks 4–5).
- Reconstruction, dual-sensor test, climate statistics beyond heatwave
  detection (weeks 6–7).
- Scopus / Web of Science / Shodhganga search log (T01): needs institutional
  access.
