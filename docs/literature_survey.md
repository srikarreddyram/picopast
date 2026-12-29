# Literature survey: has the new direction already been done?

22 November 2026. The question: before PicoPast expands beyond picophytoplankton,
which of the candidate directions are already published, and where is there room
for something new? Novelty is worded as "limited evidence in the literature we
reviewed", never "first ever".

**How this was done.** About 25 web searches (22 November 2026), aimed at
2022–2026 papers, preprints and conference abstracts. For the three papers closest
to the proposed gap, the abstracts were read from Crossref and NCBI. Full texts
behind paywalls were not read. Every reference below comes from those searches;
none is cited from memory. Limits and a ready-made Scopus query are at the end.

## Verdict at a glance

| Candidate direction | Status in the literature | Verdict |
| --- | --- | --- |
| Marine heatwaves make cyclones intensify faster | Global study of 1,600 landfalling storms (Science Advances, April 2026); global ML model (Earth's Future, 2024); North Indian Ocean case studies of Amphan, Tauktae and Biparjoy | **Taken** |
| Forecasting North Indian Ocean heatwaves with ML | U-Net forecasts up to 10 weeks ahead for the North Indian Ocean and Arabian Sea (Environmental Data Science, 2026); global deep-learning forecasts (arXiv, 2024) | **Taken** |
| What drives North Indian Ocean heatwaves | Arabian Sea 2010 case (Ocean Science, 2022); Bay of Bengal 1982–2021 (Scientific Reports, 2023); basin-wide modes (Frontiers in Climate, 2026); heat-budget work (EGU 2025) | **Taken** |
| Is Arabian Sea productivity rising or falling? | Long-running debate (Goes; Roxy 2016; Modi & Roxy 2023; others) | **Crowded**: one more voice |
| Cyclone-driven blooms in the North Indian Ocean | All cyclones 1997–2019 (npj Climate and Atmospheric Science, 2021); full review (JGR Oceans, 2025) | **Well studied** |
| Heatwaves lower chlorophyll in the North Indian Ocean | 1982–2021, pre-monsoon (Marine Pollution Bulletin, 2023) | **Studied** |
| Cyclones end heatwaves | Western Pacific (Science Advances, 2025); in this basin only the Amphan case | **Partly open** for this basin |
| ML prediction of cyclone cooling | Northwest Pacific (GRL 2023; IEEE TGRS 2024) | **Open** for this basin |
| ML prediction of post-cyclone *blooms* | Only a 2016 conference abstract (Taiwan Strait) | **Open** |
| **A cyclone crossing a heatwave: what happens to the plankton bloom?** | Each half is published (heatwaves suppress chlorophyll; cyclones cause blooms). No study found that tests the combination across many storms, in any basin. The closest is one Mediterranean storm (Medicane Daniel, 2026). | **Open: the gap** |
| PACE (hyperspectral) view of cyclones or plankton in this region | PACE after a hurricane: one Gulf of Mexico study (Milton, 2024). Nothing published with PACE in the North Indian Ocean. | **Open** |

## 1. Cyclones and marine heatwaves

**Heatwaves fuel cyclones (taken).**
- **Global studies.** Radfar et al. (2026, Science Advances) analysed about 1,600 landfalling storms since 1981. Storms that rapidly intensified over marine heatwaves caused about 60% more billion-dollar disasters, and they name the North Indian Ocean among the regions with rising trends. Radfar et al. (2024, Earth's Future) built an ensemble ML model that predicts heatwave-driven rapid intensification worldwide. Choi et al. (2024, Communications Earth & Environment) report much stronger storms over heatwaves.
- **North Indian Ocean case studies.** Amphan 2020 (Rathore et al. 2022, Frontiers in Climate): a heatwave with anomalies above 2.5 °C helped it reach super-cyclone strength in about 24 hours, and the storm then ended the heatwave. Tauktae 2021 (Theoretical and Applied Climatology, 2023). Biparjoy 2023 (Gupta & Deogharia 2025, Natural Hazards; a Climate Dynamics 2024 study on "spiciness"; INCOIS scientists via press reports).

**Cyclones end heatwaves (open for this basin).**
- **Pacific.** Pun, Lin & Wu (2025, Science Advances): Typhoon Bavi cooled the sea by up to 7 °C, ended a heatwave and held back new ones for up to eight months.
- **Subsurface warming.** A 2026 EMS abstract (Lian & Wang) reports that storms can also *create* subsurface heatwaves.
- **This basin.** Only the Amphan case, plus a remark that pre-monsoon storms often end Arabian Sea heatwaves (Chatterjee et al. 2022). A review of ocean–cyclone interactions in the basin explicitly lists "a statistical assessment of the recovery time of the SSTs and the ocean heat content" as still to be done (arXiv 2012.04384).

**Cyclone blooms in the North Indian Ocean (well studied).**
- **Basin-wide.** Kuttippurath et al. (2021) analysed all cyclones from 1997 to 2019. Blooms average about 1.65 mg m⁻³. They are larger under slower storms and when storms cross cold-core eddies. They are modulated by ENSO and the IOD. The abstract does not test heatwaves or pre-storm warm anomalies, and uses no predictive model.
- **Review.** Bhattacharya, Ghosal & Chakraborty (2025, JGR Oceans) review the whole biogeochemical response to cyclones. Their abstract does not mention heatwaves.
- **Stratification matters, in single cases.** Phailin (2013) produced a small bloom under strong stratification, while Thane (2011), a weaker storm, produced a large one.

**Heatwaves and chlorophyll (studied, without cyclones).**
- **This basin.** Krishnapriya et al. (2023, Marine Pollution Bulletin): pre-monsoon heatwaves lower chlorophyll and net primary production, by 10% in the Arabian Sea and 2% in the Bay of Bengal. Cyclones are not considered.
- **Global.** Le Grix et al. (2021, Biogeosciences) on compound high-temperature, low-chlorophyll extremes; a 2026 Remote Sensing paper on compound heatwave–bloom events; a 2025 study using BGC-Argo floats (Communications Earth & Environment) showing heatwaves reshape the vertical structure of phytoplankton.

**The combination (not found).**
- **Searches run.** Heatwave preconditioning followed by a cyclone and a bloom was searched for in the North Indian Ocean, the South China Sea and western Pacific, the Gulf of Mexico and Atlantic, and globally.
- **What turned up.** Single-storm studies (Idalia, Ida, Milton, Rey) and global bloom statistics (a 2016 study of about 1,000 cyclones; Da, Foltz & Balaguru 2021). None tests heatwave status as a control.
- **Nearest match.** A 2026 Biogeosciences study of Medicane Daniel, a single Mediterranean storm.

**ML for cyclone responses.**
- **Cooling.** Cui and colleagues predicted cold wakes in the northwest Pacific with a random forest (GRL 2023) and with XGBoost plus SHAP explanations (IEEE TGRS 2024). Their predictors include mixed-layer depth but not salinity.
- **Salinity.** Eusebi et al. (2025, Environmental Research Letters) use satellite salinity in ML for rapid intensification.
- **Blooms.** For post-cyclone blooms only a 2016 AGU abstract was found (Taiwan Strait).
- **A warning for this basin.** A Bay of Bengal neural ocean emulator got *worse* when given cyclone tracks, because the cyclones were "too rare to learn" (Islam, arXiv 2609.04635, 2026). With few storms, small and simple models are the honest choice.

## 2. Heatwave forecasting and drivers (taken)

- **Forecasting.** Howard et al. (2026, Environmental Data Science) give skilful subseasonal forecasts of Indian Ocean heatwaves up to 10 weeks ahead with a U-Net, focused on the North Indian Ocean and Arabian Sea. Ning et al. (2024, arXiv) report global forecasts up to six months ahead.
- **Drivers.** Chatterjee et al. (2022, Ocean Science; reduced latent heat loss and a shallow mixed layer); Bay of Bengal 1982–2021 (Scientific Reports, 2023; more than 70% of heatwave days follow El Niño); Joseph et al. (2026, Frontiers in Climate; ENSO and intraseasonal modes); a heat-budget study (EGU 2025).

## 3. Arabian Sea productivity (crowded)

- **Falling.** Roxy et al. (2016, GRL) report declining productivity under Indian Ocean warming. Modi & Roxy (2023, book chapter) expect the decline to continue.
- **Rising, or not clear.** Goes and colleagues argue monsoon upwelling has strengthened (NASA Ocean Color Research Team presentations, 2007 and 2012). Other groups question both.
- **Records.** Satellite records are still short compared with monsoon variability.

A new long record would add one more voice to a live debate rather than open new ground.

## 4. PACE in the North Indian Ocean (open)

- **What's published.** The only PACE storm study found is Hurricane Milton (2024), which tracked a Karenia brevis red tide and shifts in the phytoplankton community. No PACE study of plankton communities in this region was found.
- **What exists for this region.** NASA's PVST project collected Arabian Sea validation data for PACE in 2024; PicoPast's check E already uses those HPLC samples. A 2026 Remote Sensing paper maps Arabian Sea phytoplankton size classes, but from VIIRS, not PACE.
- **Aerosols.** PACE aerosol products (HARP2, SPEXone, OCI) were released in 2025. No Arabian Sea study was found.

## Proposed problem statement

> **When cyclones hit heatwaves: how marine heatwaves change the physical and
> biological response of the North Indian Ocean to tropical cyclones, 2012–2026,
> from NASA satellites.**

| | Question | Why it is open |
| --- | --- | --- |
| RQ1 | Do cyclones that cross heatwave water cool the surface differently, how often do they end the heatwave, and how long until the ocean re-warms? | The basin-wide statistics are listed as missing by a regional review; the systematic study exists only for the Pacific. |
| RQ2 (core) | Is the post-cyclone bloom weaker, stronger or later when the storm crosses a heatwave, after allowing for storm strength, speed, eddies (sea level) and the salinity barrier layer (SMAP)? | No study found in any basin. |
| RQ3 | Which phytoplankton groups respond after storms (PACE, 2024–2026; picophytoplankton included as one part)? | Only one PACE storm study, in the Gulf of Mexico. |
| RQ4 | Can a small, explainable model predict each storm's cooling and bloom from conditions before it arrives, and does heatwave status add skill? | ML for blooms was not found; for cooling, only in the Pacific. |

**Competing hypotheses for RQ2, both physically reasonable:**
- **Weaker bloom:** heatwave water is stratified and nutrient-poor, so mixing has further to reach.
- **Stronger bloom:** heatwave mixed layers are shallow (Chatterjee et al. 2022), so mixing breaks them more easily.

Either result is publishable, and the test is decided before the data are compared.

**Data (all NASA except the storm tracks):**
- VIIRS chlorophyll, already processed for 2012–2026
- PACE OCI
- SMAP salinity
- NASA-SSH sea level
- CCMP winds
- GPM IMERG rainfall
- MERRA-2 heat fluxes
- OISST (NOAA), already processed; MUR as the NASA alternative
- Storm tracks from IBTrACS (NOAA, free)

**Feasibility (quick count, 22 November; definitions to be fixed in a pre-registration):**
- **Storms:** 81 storms reached cyclonic-storm strength (≥ 34 kt) inside 0–25°N, 50–100°E between 2012 and November 2026: 28 in the Arabian Sea and 53 in the Bay of Bengal, 4 to 9 a year.
- **Heatwave or not:** In the 8-day period before arrival, 42 crossed a 0.25° cell with heatwave conditions on at least half its days, and 32 crossed only normal water (below 10%). This criterion is generous, and the final definition will lower the first number.
- **PACE era:** 13 storms since March 2024: Remal, Asna, Dana, Fengal, Shakhti, Montha, Senyar, Ditwah, Arnab, Murasu, Akvan and two unnamed.

**Risks:**
- Clouds hide the ocean under storms. We use post-storm windows of 8-day composites, the standard approach.
- Heatwave storms cluster in certain seasons. We compare like with like by season and basin.
- With 81 storms, ML must stay small and be tested on storms it never saw.
- Others are moving fast in this area (two of the closest papers are from 2026). See below.

## How we protect priority

A dated, public pre-registration in the repository (as for Route D and check E)
records the questions and methods before any result exists. Posting a short
methods preprint (for example on ESS Open Archive) early would make the claim
citable. Re-run this search before submission.

## Limits of this survey and a query for the library

- **Search engines.** The search used general web search, not Scopus or Web of Science. Paywalled full texts were not read; abstracts were read for the three nearest papers.
- **Not covered.** Theses, Indian conference proceedings and non-English papers. Very recent preprints may be missed.
- **Before final sign-off,** the library or guide could run in Scopus:
  `TITLE-ABS-KEY(("marine heatwave*" OR "warm anomal*") AND (cyclone* OR typhoon* OR hurricane*) AND (chlorophyll OR phytoplankton OR bloom* OR "primary production"))`

## References (as found, with links)

Cyclones and heatwaves
- Radfar et al. 2026, Science Advances — [Synergistic impact of marine heat waves and rapid intensification exacerbates tropical cyclone destructive power worldwide](https://www.science.org/doi/10.1126/sciadv.adu1733)
- Radfar et al. 2024, Earth's Future — [Global Predictability of Marine Heatwave Induced Rapid Intensification of Tropical Cyclones](https://par.nsf.gov/biblio/10640505)
- Choi et al. 2024, Communications Earth & Environment — [article](https://www.nature.com/articles/s43247-024-01239-4)
- Rathore et al. 2022, Frontiers in Climate — [Interactions Between a Marine Heatwave and Tropical Cyclone Amphan in the Bay of Bengal in 2020](https://www.frontiersin.org/journals/climate/articles/10.3389/fclim.2022.861477/full)
- Tauktae ocean conditions, Theoretical and Applied Climatology 2023 — [article](https://link.springer.com/article/10.1007/s00704-023-04480-7)
- Gupta & Deogharia 2025, Natural Hazards (Biparjoy) — [record](https://ideas.repec.org/a/spr/nathaz/v121y2025i15d10.1007_s11069-025-07513-8.html)
- Biparjoy and ocean spiciness, Climate Dynamics 2024 — [article](https://link.springer.com/content/pdf/10.1007/s00382-024-07109-1.pdf)
- INCOIS on heatwaves and Arabian Sea cyclones (press) — [PreventionWeb](https://www.preventionweb.net/news/scientists-link-marine-heatwaves-rising-cyclone-risks)
- Pun, Lin & Wu 2025, Science Advances — Suppression of marine heatwave activity by tropical cyclone-induced upper ocean cooling ([group page](https://poseidon.ihs.ncu.edu.tw/marine-heatwave.html))
- Lian & Wang 2026, EMS abstract — [cyclones and subsurface heatwaves](https://meetingorganizer.copernicus.org/EMS2026/EMS2026-61.html)
- Review of ocean–atmosphere interactions during North Indian Ocean cyclones — [arXiv 2012.04384](https://arxiv.org/pdf/2012.04384)
- Bay of Bengal cyclone cold wakes, 1982–2020 — [Environmental Science: Atmospheres 2022](https://pubs.rsc.org/en/content/articlehtml/2022/ea/d1ea00066g)

Cyclone blooms and heatwave biology
- Kuttippurath et al. 2021, npj Climate and Atmospheric Science — [Tropical storms trigger phytoplankton blooms in the deserts of north Indian Ocean](https://www.nature.com/articles/s41612-021-00166-x)
- Bhattacharya, Ghosal & Chakraborty 2025, JGR Oceans — [Biogeochemical Response to Tropical Cyclones in the Northern Indian Ocean: Understanding and Gray Areas](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2025JC022540)
- Krishnapriya et al. 2023, Marine Pollution Bulletin — [Marine heatwaves during the pre-monsoon season and their impact on Chlorophyll-a in the north Indian Ocean in 1982–2021](https://pubmed.ncbi.nlm.nih.gov/37988881)
- Le Grix et al. 2021, Biogeosciences — [Compound high-temperature and low-chlorophyll extremes](https://bg.copernicus.org/articles/18/2119/2021/)
- Compound heatwave–bloom events, Remote Sensing 2026 — [PDF](https://mdpi-res.com/d_attachment/remotesensing/remotesensing-18-01322/article_deploy/remotesensing-18-01322.pdf)
- Heatwaves and the vertical structure of phytoplankton, Communications Earth & Environment 2025 — [article](https://www.nature.com/articles/s43247-025-02718-y)
- Medicane Daniel, Biogeosciences 2026 — [article](https://bg.copernicus.org/articles/23/4271/2026/)
- Da, Foltz & Balaguru 2021, GRL — [Observed Global Increases in Tropical Cyclone Induced Ocean Cooling and Primary Production](https://ui.adsabs.harvard.edu/abs/2021GeoRL..4892574D)
- Global impact of tropical cyclones on primary production (2016, ~1,000 cyclones) — [PDF](https://hal.sorbonne-universite.fr/hal-01331852/document)
- Hurricane Idalia biogeochemistry (Saildrone, BGC-Argo) — [summary](https://www.saildrone.com/eu-en/scientific-papers/subsurface-biogeochemical-response-to-hurricane-idalia-within-a-cyclonic-eddy-and-river-plume-stratified-environment)

ML
- Cui and colleagues 2023, GRL — [random-forest cold-wake prediction](https://doaj.org/article/66b4675e33574aea912ab4516d5656e2); 2024 IEEE TGRS XGBoost follow-up — [record](https://openresearch.surrey.ac.uk/esploro/outputs/journalArticle/Predicting-Tropical-Cyclone-Induced-Sea-Surface-Temperature/99929042702346)
- Eusebi et al. 2025, Environmental Research Letters — [salinity in ML for rapid intensification](https://clima.caltech.edu/wp-content/uploads/2025/10/Eusebi_2025_Environ._Res._Lett._20_034010.pdf)
- Islam 2026, arXiv — [Too Rare to Learn: Prescribed Cyclone Tracks Degrade a Bay of Bengal Ocean Emulator](https://arxiv.org/pdf/2609.04635)
- Typhoon chlorophyll forecasting, AGU Ocean Sciences 2016 abstract — [abstract](https://agu.confex.com/agu/os16/preliminaryview.cgi/Paper86825.html)

Heatwave forecasting and drivers
- Howard et al. 2026, Environmental Data Science — [Skillful subseasonal Indian Ocean marine heatwave forecasts using a neural network](https://www.cambridge.org/core/journals/environmental-data-science/article/skillful-subseasonal-indian-ocean-marine-heatwave-forecasts-using-a-neural-network/6DBF5C0FAC53BF861EFF50EB8F741475)
- Ning et al. 2024, arXiv — [Advancing Marine Heatwave Forecasts: An Integrated Deep Learning Approach](https://arxiv.org/abs/2412.04475)
- Chatterjee et al. 2022, Ocean Science — [Arabian Sea 2010 heatwave](https://os.copernicus.org/articles/18/639/2022/)
- Bay of Bengal heatwaves 1982–2021, Scientific Reports 2023 — [article](https://link.springer.com/article/10.1038/s41598-023-39884-y)
- Joseph et al. 2026, Frontiers in Climate (preprint) — [North Indian Ocean heatwave modes](https://egusphere.copernicus.org/preprints/2025/egusphere-2025-3886/egusphere-2025-3886.pdf)
- Heat-budget drivers, EGU 2025 — [abstract](https://meetingorganizer.copernicus.org/EGU25/EGU25-15053.html)

Arabian Sea productivity
- Roxy et al. 2016, GRL — [A reduction in marine primary productivity driven by rapid warming over the tropical Indian Ocean](https://typeset.io/pdf/a-reduction-in-marine-primary-productivity-driven-by-rapid-2hyr78yr71.pdf)
- Modi & Roxy 2023 — [book chapter](https://www.rocksea.org/bin/research/modi_roxy_indian_ocean_primary_productivity_springer_2023.pdf)
- Goes, NASA Ocean Color Research Team 2012 — [presentation](https://oceancolor.gsfc.nasa.gov/files/meetings/ocrt/201204/goes_as_presentations/9924-goes-aslo-arabian_sea/GOES-NASA-OCRT-2012-26-April2012pdf.pdf)

PACE and salinity
- Hurricane Milton and PACE (USGS 2026) — [Rapid intensification of Karenia brevis red tides after Hurricane Milton revealed by PACE](https://www.usgs.gov/publications/rapid-intensification-karenia-brevis-red-tides-after-hurricane-milton-revealed-pace)
- NASA PVST Northern Indian Ocean (PACE validation) — [SeaBASS](https://seabass.gsfc.nasa.gov/experiment/PVST_NORTHERN_INDIAN_OCEAN)
- Arabian Sea size classes from VIIRS, Remote Sensing 2026 — [PDF](https://mdpi-res.com/d_attachment/remotesensing/remotesensing-18-01451/article_deploy/remotesensing-18-01451.pdf)
- PACE aerosol products released (NASA Earthdata) — [notice](https://earthdata.nasa.gov/data/alerts-outages/pace-harp2-spexone-oci-products-released)
- SMAP and SMOS salinity under Bay of Bengal cyclones, Remote Sensing 2022 — [article](https://mdpi.com/2072-4292/14/15/3733)

---

## Update, 22 December 2026 (WP6): five topics the November survey did not cover

**How this was done.**
- 18 web searches on 22 December 2026, logged below.
- Abstracts, publisher pages and repository records were read; full texts behind paywalls were not.
- A paper is listed only if its venue, year and a DOI or URL were seen in the search results. Two rows whose exact
  title was not returned are marked "exact title not confirmed" and must be checked before citing.
- Figures that appeared only in press coverage are marked as such or left out. For example, the "85 typhoon cases,
  99% of heatwaves ended" figure attributed to Pun et al. (2025) was seen only in news reports, so it is not used.

### Search log

| # | Date | Query (abridged) | Source | Results returned | Relevant |
| --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-22 | tropical cyclones terminate marine heatwaves, statistical, global | web search | 10 | 2 (Pun et al. 2025; Lian & Wang 2026) |
| 2 | 2026-12-22 | marine heatwave persistence, mixed layer depth, Argo, subsurface decay | web search | 10 | 3 (Zhang et al. 2023; Scannell et al. 2020; de Toma et al. 2026 preprint) |
| 3 | 2026-12-22 | metabolic index, temperature, Q10, phytoplankton supply | web search | 10 | 2 (Deutsch et al. 2015; Q10 background) |
| 4 | 2026-12-22 | ocean stress regime classification, satellite chlorophyll and SST, compound extremes | web search | 10 | 3 (Le Grix et al. 2021, 2022; Chauhan et al. 2023) |
| 5 | 2026-12-22 | Bay of Bengal / Arabian Sea cyclone phytoplankton response, satellite, 2023–2025 | web search | 10 | 3 (Kuttippurath et al. 2021; Shunmugapandi et al. 2020; cyclone Dana 2026) |
| 6 | 2026-12-22 | Pun, Lin & Wu 2025 Science Advances DOI | web search | 10 | 1 (DOI confirmed) |
| 7 | 2026-12-22 | cyclone–heatwave interaction, Indian Ocean, termination, 2024–2026 (extended) | web search | 9 | 3 (Southern Indian Ocean 2026; Rathore et al. 2022; Roxy Koll et al. 2024 slides) |
| 8 | 2026-12-22 | machine learning prediction of post-cyclone chlorophyll | web search | 10 | 1 (AGU 2016 abstract, already listed) |
| 9 | 2026-12-22 | Deutsch 2015 Science, metabolic constraint | web search | 10 | 1 (metadata confirmed) |
| 10 | 2026-12-22 | heatwave + cyclone + phytoplankton, compound, 2026 (extended) | web search | 9 | 2 (Waga et al. 2026; Remote Sensing 2026 compound heatwave–bloom) |
| 11 | 2026-12-22 | Le Grix 2022 compound heatwave and low NPP | web search | 10 | 1 (metadata confirmed) |
| 12 | 2026-12-22 | Frontiers 2023 k-means heatwave classes and chlorophyll | web search | 10 | 1 (Chauhan et al. 2023) |
| 13 | 2026-12-22 | Zhang 2023 vertical structures of heatwaves, Argo | web search | 10 | 1 (metadata confirmed) |
| 14 | 2026-12-22 | gap-free MODIS chlorophyll, 31 Arabian Sea cyclones | web search | 10 | 1 (Shunmugapandi et al. 2020) |
| 15 | 2026-12-22 | heat potential, stratification and cyclone cold wakes | web search | 10 | 2 (Cheng et al. 2015; buoy-based cooling study) |
| 16 | 2026-12-22 | "Rare interactions … Southern Indian Ocean" (exact title) | web search | 10 | 0 (title not returned again; first seen in search 7) |
| 17 | 2026-12-22 | Cheng 2015 Ocean Science, Argo response to cyclones | web search | 10 | 1 (metadata confirmed) |
| 18 | 2026-12-22 | satellite temperature-versus-food "energy" index, fish habitat | web search | 10 | 1 (SST + chlorophyll habitat indices, e.g. skipjack 2023) |

### Papers (Review template format)

| S.No | Title | Authors, venue, year | Method | Key finding | Relevance and limitation for us |
| --- | --- | --- | --- | --- | --- |
| 1 | Suppression of marine heatwave activity by tropical cyclone-induced upper ocean cooling | Pun, Lin & Wu, *Science Advances* 11, eadw8070, 2025 ([doi:10.1126/sciadv.adw8070](https://doi.org/10.1126/sciadv.adw8070)) | Satellite SST and ocean data, Typhoon Bavi case | Up to 7 °C cooling ended a mature heatwave and held back new ones for up to 8 months | Closest precedent for "storms end heatwaves". Northwest Pacific and case-led; our appendix study is a 45-year Indian Ocean count |
| 2 | Interactions between a marine heatwave and tropical cyclone Amphan in the Bay of Bengal in 2020 | Rathore et al., *Frontiers in Climate*, 2022 ([doi:10.3389/fclim.2022.861477](https://doi.org/10.3389/fclim.2022.861477)) | Satellite and reanalysis case study | The heatwave helped Amphan intensify; the storm then dissipated the heatwave | Single storm in our basin |
| 3 | Cyclone-induced subsurface marine heatwaves (abstract) | Lian & Wang, EMS Annual Meeting, 2026 ([EMS2026-61](https://meetingorganizer.copernicus.org/EMS2026/EMS2026-61.html)) | Reanalysis, 2001–2022 | Storm-induced warming reaches the subsurface heatwave threshold for 79.4% of cyclones | Storms can create heatwaves below the surface while ending them at the surface. We test only the surface. Abstract only |
| 4 | Vertical structures of marine heatwaves | Zhang, Du, Feng & Hobday, *Nature Communications* 14, 6483, 2023 ([doi:10.1038/s41467-023-42219-0](https://doi.org/10.1038/s41467-023-42219-0)) | Argo profiles, global | Four vertical types; subsurface types common at low latitudes; area and depth increasing | Supports using Argo depth as a heatwave property. Does not test survival under storms |
| 5 | (exact title not confirmed) Study of the 2019–2020 northeast Pacific marine heatwave's subsurface evolution | Scannell et al., *Geophysical Research Letters*, 2020 ([record](https://par.nsf.gov/biblio/10531838)) | Argo and mixed-layer analysis | Anomalies trapped below a shoaling mixed layer re-emerge later | A deep warm layer stores heat, consistent with our survival result. Different basin, no storms |
| 6 | Global representation of tropical cyclone-induced short-term ocean thermal changes using Argo data | Cheng, Zhu & Sriver, *Ocean Science* 11, 719–741, 2015 ([doi:10.5194/os-11-719-2015](https://doi.org/10.5194/os-11-719-2015)) | Argo profiles before and after storms | Response is strongly intensity-dependent; hurricanes give a net ocean heat gain | Method precedent for our Argo pairing. Not heatwave-specific |
| 7 | Climate change tightens a metabolic constraint on marine habitats | Deutsch, Ferrel, Seibel, Pörtner & Huey, *Science* 348, 1132–1135, 2015 ([doi:10.1126/science.aaa1605](https://doi.org/10.1126/science.aaa1605)) | Physiology plus climate data; metabolic index (O₂ supply / temperature-dependent demand) | Species' range edges sit near a common index value | The closest theory for a supply–demand index. It uses oxygen, not satellite food supply, and is species-specific |
| 8 | Compound high-temperature and low-chlorophyll extremes in the ocean over the satellite period | Le Grix et al., *Biogeosciences* 18, 2119–2137, 2021 ([article](https://bg.copernicus.org/articles/18/2119/2021/)) | Percentile thresholds on OISST and assimilated chlorophyll | Hotspots include the northern Indian Ocean | **Direct precedent for our regime definition** (high SST and low chlorophyll by percentiles). Our regime rule is therefore not novel; the storm transitions are |
| 9 | Hotspots and drivers of compound marine heatwaves and low net primary production extremes | Le Grix et al., *Biogeosciences* 19, 5807–5835, 2022 ([doi:10.5194/bg-19-5807-2022](https://doi.org/10.5194/bg-19-5807-2022)) | Five satellite NPP products plus two large-ensemble Earth system models | Compound events frequent at low latitudes; shift towards larger phytoplankton | Supply-side precedent. No storms |
| 10 | Distribution and impacts of long-lasting marine heat waves on phytoplankton biomass | Chauhan et al., *Frontiers in Marine Science* 10, 2023 ([doi:10.3389/fmars.2023.1177571](https://doi.org/10.3389/fmars.2023.1177571)) | K-means classes of heatwaves; satellite chlorophyll anomalies, 1° | Long, intense heatwaves had only marginal, region-dependent effects on chlorophyll | Clustering precedent; consistent with small supply effects |
| 11 | Marine heatwaves reorganize phytoplankton bloom phenology in the Gulf of Alaska | Waga et al., *Limnology and Oceanography*, 2026 ([doi:10.1002/lno.70487](https://doi.org/10.1002/lno.70487)) | Daily satellite chlorophyll classified into bloom regimes, 21 years | Heatwave years fragment the seasonal bloom pattern | Regime-classification precedent. Different basin, no storms |
| 12 | Satellite-observed acceleration in the occurrence of compound marine heatwave and phytoplankton bloom events in the global coastal ocean | *Remote Sensing* 18(9), 1322, 2026 ([article](https://www.mdpi.com/2072-4292/18/9/1322)) | Satellite SST and chlorophyll | Compound heatwave–bloom events rising about 4.8% a year, faster at low latitudes | Coastal (we mask the coast); shows heatwaves do not always lower chlorophyll |
| 13 | Tropical storms trigger phytoplankton blooms in the deserts of north Indian Ocean | Kuttippurath et al., *npj Climate and Atmospheric Science*, 2021 ([doi:10.1038/s41612-021-00166-x](https://doi.org/10.1038/s41612-021-00166-x)) | All cyclones 1997–2019, satellite chlorophyll | Blooms average about 1.65 mg m⁻³; larger for slow storms; modulated by ENSO and IOD | The basin's bloom baseline. No heatwave or stress-index analysis |
| 14 | Biogeochemical response to tropical cyclones in the northern Indian Ocean: understanding and gray areas | Bhattacharya, Ghosal & Chakraborty, *JGR Oceans*, 2025 ([doi:10.1029/2025JC022540](https://doi.org/10.1029/2025JC022540)) | Review | Synthesises the cyclone response; abstract does not mention heatwaves | Confirms the heatwave × cyclone gap in this basin |
| 15 | (exact title not confirmed) Cyclone-induced phytoplankton blooms in the Arabian Sea from gap-free (DINEOF) MODIS data | Shunmugapandi, Gedam & Inamdar, *ISPRS Archives* XLIII-B3-2020, 1391, 2020 ([article](https://isprs-archives.copernicus.org/articles/XLIII-B3-2020/1391/2020/)) | DINEOF gap-filling of chlorophyll and SST, 31 Arabian Sea cyclones (2003–2018) | Only two storms in the eastern Arabian Sea produced a bloom | Cloud gaps after storms are a known problem; supports our WP5.1 cloud-bias check |
| 16 | Marine heatwaves during the pre-monsoon season and their impact on chlorophyll-a in the north Indian Ocean, 1982–2021 | Krishnapriya et al., *Marine Pollution Bulletin*, 2023 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/37988881)) | Satellite SST and chlorophyll | Heatwaves lower chlorophyll by about 10% (Arabian Sea) and 2% (Bay of Bengal) | Supply-side expectation for H1-S. No storms |
| 17 | Rare interactions between marine heatwaves and tropical cyclone intensification in the Southern Indian Ocean | Springer journal article, 2026 ([link](https://link.springer.com/article/10.1007/s40868-026-00212-4)) | 1982–2024 cyclones and heatwaves | Only 8 of 231 cyclones met the interaction conditions; those intensified more | Shows how definitions drive heatwave–storm counts. Authors not recorded here; abstract only |

### Gaps (limited evidence in the literature we reviewed)

| Topic | What exists | Gap | Our answer |
| --- | --- | --- | --- |
| Storms ending heatwaves | Single storms (Bavi, Amphan); a press-reported Pacific sample | Limited evidence of a multi-decade statistical count for the Indian Ocean | Appendix study: 915 storms, 1982–2026 |
| Warm-layer depth and heatwave survival | Argo vertical types (Zhang 2023); subsurface storage (Scannell 2020); Argo storm responses (Cheng 2015) | Limited evidence linking pre-storm warm-layer depth to whether a heatwave survives a storm | Appendix study: 10,739 Argo profiles |
| Energy-balance stress index from satellites | Metabolic index (oxygen-based, species-specific); SST + chlorophyll habitat indices for fisheries | Limited evidence of a demand-versus-supply index with thresholds learnt from Indian Ocean data and tested on later years | WP2 index (hypothesised stress; no fauna data) |
| Regime classification | Percentile compound events (Le Grix 2021, 2022); k-means heatwave classes (Chauhan 2023); bloom regimes (Waga 2026) | **The regime definition itself is established.** Limited evidence on how cyclones move water between regimes | WP3 transitions, storm against no-storm control |
| Indian Ocean phytoplankton response to cyclones | Well studied (Kuttippurath 2021; review 2025; many cases) | The heatwave × cyclone combination: limited evidence (unchanged from November) | Final test: no meaningful effect (448 storms) |
| Predicting the post-storm state | AGU 2016 abstract (chlorophyll during typhoons); cold-wake ML in the northwest Pacific | Limited evidence of held-out prediction of a post-storm biological or stress state | WP4 model, pre-registered gate |

**Could not access:** paywalled full texts (all papers above were judged from abstracts or summaries), Scopus and Web of
Science. Grey literature seen but not used as evidence: an IMD slide deck (Roxy Koll et al., 2024) stating that about
90% of North Indian Ocean cyclones in 1980–2020 were preceded by marine heatwaves.

---

## Update, 29 December 2026: who else forecasts phytoplankton?

Three web searches and one PubMed search for forecasts of chlorophyll or phytoplankton made with machine learning. The abstracts were read (arXiv, Crossref and OpenAlex records); the full texts were not.

| Work | What it forecasts | How far ahead | What it means for us |
| --- | --- | --- | --- |
| Jiang et al. 2026, preprint, [arXiv:2611.17704](https://arxiv.org/abs/2611.17704) | Daily chlorophyll at 4 km, 60°S to 60°N, with a network that sees maps (ChlCast) | 1 to 10 days | The nearest one: our waters lie inside its map. It gives an amount of chlorophyll, not a chance, and names no group |
| Martinez Balbontin et al. 2026, Biogeosciences, [10.5194/bg-23-2601-2026](https://doi.org/10.5194/bg-23-2601-2026) | Chlorophyll of nearly the whole ocean from forecasts of the ocean's physics, with a U-Net | up to six months | Works from the ocean state to come; ours works from the recent state |
| Lakra et al. 2026, preprint, [arXiv:2602.04689](https://arxiv.org/abs/2602.04689) | Phytoplankton biomass from physical predictors; a U-Net did better than a ConvLSTM and others | up to five months | The same families of networks that we compare |
| Kalhoro et al. 2025, Ecological Informatics, [10.1016/j.ecoinf.2025.103482](https://doi.org/10.1016/j.ecoinf.2025.103482) | Chlorophyll time series of the northern Indian Ocean, 1998–2022; five methods | see the paper | In our ocean boosted trees (XGBoost) came out best, before an LSTM, a random forest, a neural network and support vectors |

**Wording that follows.** Forecasting phytoplankton with machine learning is not new, also not in this ocean. What we found limited evidence of, in the literature we reviewed, is a forecast of the *chance* that water is hospitable for one group, with
every forecast published before its days begin.


## Update, 29 December 2026: is the rise of heatwaves the warming itself?

One web search and one PubMed search, made while the story was tested without the warming trend ([report](reports/moving_normal.md)). The abstracts were read (Crossref records), of Oliver 2019 only the title; the full texts were not.

| Work | What it says | What it means for us |
| --- | --- | --- |
| Chatterjee et al. 2022, Ocean Science, [10.5194/os-18-639-2022](https://doi.org/10.5194/os-18-639-2022) | The faster and faster growth of heatwave days in the Arabian Sea follows the rapid rise of its mean temperature; storms before the monsoon often end heatwaves there | Our finding for the whole North Indian Ocean agrees with it |
| Xu et al. 2022, Nature Communications, [10.1038/s41467-022-34934-x](https://doi.org/10.1038/s41467-022-34934-x) | Most of the increase in heatwaves worldwide comes from the rise of the mean, not from larger swings | The same for our six oceans |
| Oliver 2019, Climate Dynamics, [10.1007/s00382-019-04707-2](https://doi.org/10.1007/s00382-019-04707-2) | "Mean warming not variability drives marine heatwave trends" (title) | The same |
| Amaya et al. 2023, Nature, [10.1038/d41586-023-00924-2](https://doi.org/10.1038/d41586-023-00924-2); Smith et al. 2025, Progress in Oceanography, [10.1016/j.pocean.2024.103404](https://doi.org/10.1016/j.pocean.2024.103404) | The normal against which heatwaves are counted must be named, because it changes the result | We give the balance with and without the warming |

**Wording that follows.** That heatwaves spread because the sea warms is known and not our finding. What we add is what it means for the balance: with the usual fixed normal cyclones give back 15% of what heatwaves take from the
hospitable water of the North Indian Ocean, and 32% when the warming trend is taken out first.
