# Hospitable water in high definition

Generated 2026-12-28 by `picopast zone-maps`. Rules: `docs/accuracy_preregistration.md`, Part F. The maps are for looking at; no test reads them.

**What is drawn.** Water is *hospitable* when the picoeukaryote relative index is above the middle value of its sea in the normal years 2012–2019. That definition has not changed. What is new is the detail: one point on the map is now one satellite pixel (4.6 km) and no longer a 28 km cell. The two versions put the same water on the same side in all but 15 of 766,840 cases (every fifth 8-day period, 2012–2026).

**In short**

- The season decides most: 73% of the Arabian Sea's study waters and 77% of the Bay of Bengal's are hospitable in winter, against 18% and 29% in the pre-monsoon months.
- Cyclone Kyarr (Arabian Sea, October 2019): within 150 km of the track the hospitable share went from 65% to 99%. In normal years the same water goes from 64% to 74% in those weeks.
- Cyclone Amphan (Bay of Bengal, May 2020): within 150 km of the track the hospitable share went from 1% to 43%. In normal years the same water goes from 5% to 3% in those weeks.
- Largest heatwave with a clear view, Arabian Sea (2–9 February 2024): 44% hospitable, against 85% in the same water in 2–9 February 2023 and 77% in normal years.
- Largest heatwave with a clear view, Bay of Bengal (8–15 November 2024): 24% hospitable, against 23% in the same water in 9–16 November 2022 and 34% in normal years.

These are single events, picked by a rule written before the maps were drawn. The averages over all events, with their uncertainty, are in `habitat_comparison.md`; one map proves nothing about cause.

## The normal state, season by season

![Share of time hospitable by season](figures/hd/zones_seasons.png)

*5,237 × 3,418 pixels*

| Season | Arabian Sea | Bay of Bengal |
| --- | --- | --- |
| Winter (January, February) | 73% | 77% |
| Pre-monsoon (March to June) | 18% | 29% |
| Monsoon (July, August) | 63% | 51% |
| Post-monsoon (September to December) | 61% | 50% |

Average share of time hospitable over the study waters. In July and August cloud hides most of the northern Arabian Sea, so that number stands for its southern part only.

## Month by month, 2025

![Hospitable water in each month](figures/hd/zones_year.png)

*3,922 × 3,206 pixels*

2025 is the last complete year. Most hospitable water: January (81% of the study waters seen); least: May (6%).

## The newest clear map

![Newest map](figures/hd/zones_latest.png)

*3,937 × 2,562 pixels*

The newest 8-day period in which at least 60% of the study waters could be seen: 1–8 May 2026 (71% seen, 8% of that hospitable).

## Cyclone Kyarr, Arabian Sea

![Before and after Kyarr](figures/hd/zones_cyclone_arabian_sea.png)

*4,085 × 2,296 pixels*

Picked by rule: the strongest storm of 2012–2026 in this sea (peak wind 135 knots) with at least 60% of the water within 150 km of its track visible before and after.

Hospitable share there: from 65% to 99%, counting only water seen both times (42% of it). Normal years: 64% to 74%.

## Cyclone Amphan, Bay of Bengal

![Before and after Amphan](figures/hd/zones_cyclone_bay_of_bengal.png)

*4,085 × 2,488 pixels*

Picked by rule: the strongest storm of 2012–2026 in this sea (peak wind 145 knots) with at least 60% of the water within 150 km of its track visible before and after. Passed over: Fani (150 knots, 91% and 44% visible).

Hospitable share there: from 1% to 43%, counting only water seen both times (59% of it). Normal years: 5% to 3%.

## The largest heatwave with a clear view, Arabian Sea

![Heatwave, Arabian Sea](figures/hd/zones_heatwave_arabian_sea.png)

*4,397 × 2,368 pixels*

Picked by rule: the 8-day period with the largest heatwave area (100% of the study waters) among those at least 60% visible, beside the same weeks of the nearest year with under 10%.

Hospitable share in water seen both times (55% of it): 44% in the heatwave, 85% without, 77% in normal years.

## The largest heatwave with a clear view, Bay of Bengal

![Heatwave, Bay of Bengal](figures/hd/zones_heatwave_bay_of_bengal.png)

*4,757 × 2,872 pixels*

Picked by rule: the 8-day period with the largest heatwave area (98% of the study waters) among those at least 60% visible, beside the same weeks of the nearest year with under 10%.

Hospitable share in water seen both times (38% of it): 24% in the heatwave, 23% without, 34% in normal years. The two years do not differ here. It stays in the report because the rule picked it.

## A forecast and what came

![Forecast and outcome](figures/hd/zones_forecast.png)

*3,937 × 5,501 pixels*

Made 8 days ahead for 26–31 December 2020. Picked by rule: the test period whose share right (88.2%) is closest to the average (88.2%), among periods at least 60% visible. The forecast exists only in 0.25° cells. Its mistakes sit along the edges of the zones, where the index is close to the threshold.

## What the finer maps add

![0.25 degree and 4.6 km](figures/hd/zones_detail.png)

*4,757 × 2,416 pixels*

Eddies, filaments and the real shape of the cloud gaps. The results still use the 0.25° cells: they average 36 pixels, which removes noise, and every test was fixed on them.

## All three groups (two of them exploratory)

![Three groups by season](figures/hd/zones_groups.png)

*3,922 × 3,206 pixels*

Only the picoeukaryote index passed its check against ship counts (1993–2005, mostly the Arabian Sea; newer counts from the east did not support it, see `ship_checks_new.md`). *Synechococcus* follows a similar pattern, *Prochlorococcus* mostly the opposite one: it does best in the clear, food-poor water.

**Do not read the fine detail of the two right-hand columns.** The square tiles are not in the sea: the model behind these two groups uses a nitrate map with 1° squares.

## The data behind the maps

`data/products/zones_4km/zones_peuk_snpp.nc` (about 300 MB, made by `picopast zone-hd` in ten minutes; not in git). It opens in QGIS, Panoply or xarray and holds, for every 8-day period of 2012–2026: `index` (the relative index, in standard deviations) and `hospitable` (1 yes, 0 no, empty where there was no view).

## Limits

- An 8-day map is put together from several passes; its pixels are not all from the same day.
- White is "not seen". It says nothing about the water.
- The index comes from ocean colour through a model. It ranks water; it does not count cells.
- The step at 77.5°E is ours: each sea is compared with its own middle value.
- The bright rings around the Maldives may be real (islands do feed the water around them) or the sea floor showing through shallow water. We did not test which.
