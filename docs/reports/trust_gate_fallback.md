# Trust-gate fallback checks A, B and C

Generated 2026-12-27 by `picopast fallback-checks`, under the rule fixed in `docs/trust_gate_preregistration.md` (16 November 2026). Check A can support Prochlorococcus only as a relative index, never as a cells/mL label; check B is exploratory and gives no verdict; check C tests patterns against 1993–2005 counts. The operational coefficient mapping is the pre-registered one; ATBD results are reported as a sensitivity check and do not change the decision.

## Decision (operational mapping)

A group is reconstructed, as a standardised relative index and never in cells/mL, only if check C is *pattern consistent* and, for Prochlorococcus, check A is not *not supported*.

| group | reconstructed | because |
| --- | --- | --- |
| Prochlorococcus | no | C: inconclusive; A: not supported |
| Synechococcus | no | C: inconclusive |
| picoeukaryotes | yes, relative index | C: pattern consistent |

## operational mapping

### A. Prochlorococcus vs HPLC divinyl chlorophyll a

**Verdict: not supported** (12 matched station-days < 15; rho -0.05 < 0.4; interval lower end -0.68 <= 0.0)

- Station-days: 27 (0 within 25 km of land, excluded); MOANA maps found for 20 of 20 days needed.
- Spearman, MOANA Prochlorococcus vs DVChl a: ρ = -0.05 [-0.68, 0.62], n = 12 station-days matched (95% interval, station-day bootstrap).
- Day used: {nan: 15, -1.0: 5, 0.0: 4, 1.0: 3} (0 = same day; NaN = unmatched). Unmatched by cruise: {'EKAMSAT-2024-Bay-of-Bengal': 13, 'OXR20250108': 2}.
- Zeaxanthin (descriptive only): ρ = 0.23.
- Share of negative Prochlorococcus retrievals among offshore retrieved pixels on these days: 5.4%.

Sensitivity to the block rule:

| window | min valid | ρ | interval | n |
| --- | --- | --- | --- | --- |
| 1×1 | 1 | -0.11 | [-0.69, 0.57] | 12 |
| 3×3 | 5 | -0.05 | [-0.68, 0.62] | 12 |
| 5×5 | 13 | -0.16 | [-0.70, 0.50] | 12 |

### B. Synechococcus vs flow-through phycoerythrin (Fpe565), exploratory

- Pixel-days with flow-through data: 1320; ρ = -0.01 [-0.10, 0.07], n = 692 matched.


### C. Same-month climatology vs 1993–2005 surface counts

Stations: 257 (7 coastal, excluded). Months covered by the PACE-era climatology: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]. The counts are 20+ years older than the satellite record; this tests where and when values are high or low, not today's values.

| group | verdict | ρ | interval | stations | cruises | zeros dropped | unmatched | ρ, leaving out one cruise |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pro | inconclusive (interval [-0.21, 0.36] spans the thresholds) | 0.09 | [-0.21, 0.36] | 179 | 14 | 14 | 36 | -0.03 to 0.18 |
| syn | inconclusive (interval [-0.09, 0.38] spans the thresholds) | 0.18 | [-0.09, 0.38] | 197 | 16 | 2 | 40 | 0.06 to 0.24 |
| peuk | pattern consistent | 0.51 | [0.24, 0.64] | 181 | 13 | 0 | 39 | 0.44 to 0.55 |

Within each sea (post-hoc, 27 December 2026; descriptive, changes no verdict):

| group | sea | ρ | interval | stations | cruises | northernmost station |
| --- | --- | --- | --- | --- | --- | --- |
| pro | Arabian Sea | 0.11 | [-0.19, 0.38] | 163 | 13 | 24.3°N |
| pro | Bay of Bengal | -0.71 | [-1.00, -0.24] | 16 | 3 | 6.3°N |
| syn | Arabian Sea | 0.14 | [-0.14, 0.38] | 179 | 14 | 24.3°N |
| syn | Bay of Bengal | 0.08 | [-0.88, 0.37] | 18 | 3 | 7.5°N |
| peuk | Arabian Sea | 0.45 | [0.20, 0.56] | 165 | 12 | 24.3°N |
| peuk | Bay of Bengal | 0.35 | [-0.50, 0.75] | 16 | 2 | 7.5°N |

Most stations are in the Arabian Sea. The few in the Bay of Bengal lie along its southern edge and cannot test the estimates there on their own.

## atbd mapping

### A. Prochlorococcus vs HPLC divinyl chlorophyll a

**Verdict: not supported** (12 matched station-days < 15; rho -0.34 < 0.4; interval lower end -0.90 <= 0.0)

- Station-days: 27 (0 within 25 km of land, excluded); MOANA maps found for 20 of 20 days needed.
- Spearman, MOANA Prochlorococcus vs DVChl a: ρ = -0.34 [-0.90, 0.42], n = 12 station-days matched (95% interval, station-day bootstrap).
- Day used: {nan: 15, -1.0: 5, 0.0: 4, 1.0: 3} (0 = same day; NaN = unmatched). Unmatched by cruise: {'EKAMSAT-2024-Bay-of-Bengal': 13, 'OXR20250108': 2}.
- Zeaxanthin (descriptive only): ρ = -0.48.
- Share of negative Prochlorococcus retrievals among offshore retrieved pixels on these days: 4.9%.

Sensitivity to the block rule:

| window | min valid | ρ | interval | n |
| --- | --- | --- | --- | --- |
| 1×1 | 1 | -0.27 | [-0.86, 0.47] | 12 |
| 3×3 | 5 | -0.34 | [-0.90, 0.42] | 12 |
| 5×5 | 13 | -0.40 | [-0.91, 0.34] | 12 |

### B. Synechococcus vs flow-through phycoerythrin (Fpe565), exploratory

- Pixel-days with flow-through data: 1320; ρ = -0.03 [-0.11, 0.06], n = 692 matched.


### C. Same-month climatology vs 1993–2005 surface counts

Stations: 257 (7 coastal, excluded). Months covered by the PACE-era climatology: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]. The counts are 20+ years older than the satellite record; this tests where and when values are high or low, not today's values.

| group | verdict | ρ | interval | stations | cruises | zeros dropped | unmatched | ρ, leaving out one cruise |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pro | pattern consistent | 0.30 | [0.06, 0.47] | 179 | 14 | 14 | 36 | 0.21 to 0.36 |
| syn | inconclusive (interval [-0.02, 0.43] spans the thresholds) | 0.22 | [-0.02, 0.43] | 197 | 16 | 2 | 40 | 0.14 to 0.29 |
| peuk | pattern consistent | 0.51 | [0.25, 0.65] | 181 | 13 | 0 | 39 | 0.44 to 0.55 |

Within each sea (post-hoc, 27 December 2026; descriptive, changes no verdict):

| group | sea | ρ | interval | stations | cruises | northernmost station |
| --- | --- | --- | --- | --- | --- | --- |
| pro | Arabian Sea | 0.32 | [0.08, 0.48] | 163 | 13 | 24.3°N |
| pro | Bay of Bengal | -0.13 | [-0.38, 0.50] | 16 | 3 | 6.3°N |
| syn | Arabian Sea | 0.20 | [-0.07, 0.45] | 179 | 14 | 24.3°N |
| syn | Bay of Bengal | -0.12 | [-0.88, 0.18] | 18 | 3 | 7.5°N |
| peuk | Arabian Sea | 0.45 | [0.21, 0.57] | 165 | 12 | 24.3°N |
| peuk | Bay of Bengal | 0.35 | [-0.50, 0.75] | 16 | 2 | 7.5°N |

Most stations are in the Arabian Sea. The few in the Bay of Bengal lie along its southern edge and cannot test the estimates there on their own.

