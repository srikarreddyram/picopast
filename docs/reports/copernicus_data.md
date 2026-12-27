# Copernicus Marine data: what we use and why

*How Marine Heatwaves and Cyclones Reshape Ecosystem Energy Stress and Phytoplankton in the North Indian Ocean*

Generated 2026-12-27 by `picopast copernicus-check`. Download: `picopast fetch-copernicus` (needs the user's own free Copernicus Marine login).

## In short

- We use **ARMOR3D**, which is built from satellites and floats, for the water column: mixed-layer depth, temperature at 100 m and surface salinity, daily, 2012–2026.
- It explains the results. No test or gate depends on it alone.
- It takes in Argo floats, so agreeing with them shows it is usable here, not that it is independently right.

## ARMOR3D against 2,414 Argo profiles in the study box

Profiles from 2012-01-01 to 2026-11-26, the ones the project had already collected around storms. Same day, nearest 1/8° cell.

| Field | Where | Profiles | Median, float | Median, ARMOR3D | Mean difference | Typical gap | Rank correlation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Mixed-layer depth (m) | all | 2,293 | 23.8 | 19.9 | −3.7 | 3.9 | 0.75 |
| Mixed-layer depth (m) | Arabian Sea | 955 | 27.4 | 24.5 | −3.6 | 3.8 | 0.80 |
| Mixed-layer depth (m) | Bay of Bengal | 1,338 | 21.1 | 17.2 | −3.8 | 3.9 | 0.68 |
| Mixed-layer depth (m) | near-real-time (from July 2025) | 126 | 18.3 | 16.5 | −2.6 | 3.7 | 0.68 |
| Temperature at 100 m (°C) | all | 2,297 | 22.10 | 22.16 | +0.03 | 0.32 | 0.95 |
| Temperature at 100 m (°C) | Arabian Sea | 957 | 22.83 | 22.80 | +0.02 | 0.27 | 0.96 |
| Temperature at 100 m (°C) | Bay of Bengal | 1,340 | 21.62 | 21.46 | +0.03 | 0.38 | 0.92 |
| Temperature at 100 m (°C) | near-real-time (from July 2025) | 126 | 21.53 | 21.67 | +0.11 | 0.38 | 0.86 |
| Salinity at the surface (PSU) | all | 2,295 | 33.58 | 33.41 | −0.07 | 0.11 | 0.96 |
| Salinity at the surface (PSU) | Arabian Sea | 956 | 36.40 | 36.38 | −0.01 | 0.07 | 0.93 |
| Salinity at the surface (PSU) | Bay of Bengal | 1,339 | 32.90 | 32.74 | −0.11 | 0.18 | 0.81 |
| Salinity at the surface (PSU) | near-real-time (from July 2025) | 126 | 33.16 | 32.88 | −0.01 | 0.14 | 0.96 |

The float salinity is at 10 m, where profiles start; ARMOR3D's is at the surface.

## Why not another product

A one-off check on 27 December 2026 on about 60 profiles before storms (mixed-layer depth):

| Product | Profiles | Mean difference (m) | Rank correlation |
| --- | --- | --- | --- |
| ARMOR3D (used) | 54 | −2.0 | 0.77 |
| GLORYS12 reanalysis | 60 | −7.0 | 0.51 |
| reanalysis ensemble | 59 | −3.4 | 0.52 |
| analysis and forecast | 60 | −5.1 | 0.52 |

## Nitrate: downloaded, not used in any test

- The analysis nitrate near 92 m (from November 2021) against the World Ocean Atlas 2023, 12 months: correlation 0.53.
- Medians, model against atlas (mmol/m³): Arabian Sea 12.1 and 12.3; Bay of Bengal 15.1 and 14.7.
- The longer hindcast is not used. In the same one-off check its nitrate near 100 m was about half the atlas value or less, with no match in space (correlation −0.03).

## Past forecasts are not kept

Copernicus replaces each day's 10-day forecast with the next one, and the files carry no issue date. A fair test of a forecast driven by it needs each day's forecast saved as it is issued. We do that from late December 2026 (`scripts/copernicus_archive.py`).
