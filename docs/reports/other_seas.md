# Does the index work in other seas?

Generated 2026-12-28 by `picopast other-seas`. Rules: `docs/accuracy_preregistration.md`, Part C, committed before any of these comparisons was run.

**The question.** Our model learned what PACE sees from VIIRS in the Arabian Sea and the Bay of Bengal. Does it still work in a sea it has never seen, and can one sea teach another?

**In short**

- **The index carries over to the South China Sea.** A model that never saw this sea puts 81% [79–83%] of its pixels on the right side of the middle value and ranks them well (ρ = 0.77 [0.73, 0.79]).
- There it is better than that sea's own season, which gets 74% right. A model trained in the South China Sea gets 82% [81–84%], so never having seen this sea costs 1 point.
- **At home,** in months it never saw: Arabian Sea 92% [91–93%], ρ = 0.92 [0.91, 0.93]; Bay of Bengal 81% [79–83%], ρ = 0.79 [0.76, 0.81].
- **One sea teaches another with colour and light alone:** 6 of the 6 pairs carry over.
- **What this does not show.** The yardstick is PACE's estimate, a model and not a count. Cells were counted there on seven cruises of 2006 to 2012, before PACE: they agree with the colour rule (ρ = 0.48 [0.36, 0.56], 336 stations; plain chlorophyll 0.37 [0.25, 0.48]; where the sea is deeper than 200 m, 0.28 and 0.28; `ship_checks_new.md`). In our own box the ship counts of 1993–2005 support the index in the Arabian Sea; those of 2015–2019 in the east do not.

![Who teaches whom](figures/other_seas.png)

Rows: where the model learned. Columns: where it was tested, always in months it never saw. The first row is the model behind the story. The other rows use colour and light only, because place cannot carry over to another sea.

![South China Sea](figures/hd/south_china_sea.png)

The period with the most pixels seen by both satellites (2026-05-17 to 2026-05-24, 103,901 pixels), picked by rule. Blue: above the sea's middle value, orange: below. Each map uses its own middle value, as the hospitable zones do.

## The model as it is

| Sea | Pixels | ρ [95%] | Share right | Balanced share right | Season alone (share right) | Error against the season | Reading |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Arabian Sea | 570,000 | 0.92 [0.91, 0.93] | 92% [91–93%] | 92% [91–93%] | 84% | −42% [−46, −39] | **carries over** |
| Bay of Bengal | 570,000 | 0.79 [0.76, 0.81] | 81% [79–83%] | 81% [79–83%] | 72% | −30% [−32, −28] | **carries over** |
| South China Sea (never seen) | 570,000 | 0.77 [0.73, 0.79] | 81% [79–83%] | 81% [79–83%] | 74% | −21% [−26, −15] | **carries over** |

An index carries over if ρ is at least 0.40 (lower end above 0) and the balanced share right at least 60% (lower end above 50%). Error against the season: −10% means a typical error one tenth smaller than the season's.

## One sea teaches another

Colour and light only (balanced share right, ρ). In italics: tested at home, in other months.

| Taught in | Tested in the Arabian Sea | Tested in the Bay of Bengal | Tested in the South China Sea |
| --- | --- | --- | --- |
| Arabian Sea | *92% [90–93%], ρ 0.92 [0.90, 0.93]* | 81% [79–83%], ρ 0.78 [0.75, 0.80] | 81% [79–83%], ρ 0.76 [0.73, 0.79] |
| Bay of Bengal | 92% [90–93%], ρ 0.91 [0.90, 0.92] | *81% [79–83%], ρ 0.78 [0.76, 0.80]* | 81% [80–83%], ρ 0.77 [0.74, 0.79] |
| South China Sea | 91% [90–92%], ρ 0.90 [0.88, 0.91] | 81% [79–82%], ρ 0.76 [0.74, 0.79] | *82% [80–83%], ρ 0.78 [0.75, 0.80]* |

With the season added:

| Taught in | Tested in the Arabian Sea | Tested in the Bay of Bengal | Tested in the South China Sea |
| --- | --- | --- | --- |
| Arabian Sea | *92% [90–93%], ρ 0.92 [0.91, 0.93]* | 80% [78–82%], ρ 0.77 [0.74, 0.80] | 80% [78–82%], ρ 0.76 [0.72, 0.79] |
| Bay of Bengal | 91% [90–92%], ρ 0.91 [0.89, 0.92] | *81% [79–82%], ρ 0.77 [0.75, 0.80]* | 81% [79–83%], ρ 0.77 [0.73, 0.80] |
| South China Sea | 90% [88–91%], ρ 0.88 [0.86, 0.90] | 79% [77–81%], ρ 0.74 [0.70, 0.77] | *82% [80–83%], ρ 0.78 [0.75, 0.81]* |

## If the limit is a fixed value

Above, high and low are judged against the middle of the model's own estimates in that sea. Judged against PACE's middle value instead, a shift in level counts as an error too:

| Sea | Own middle | PACE's middle | Average shift (log10) |
| --- | --- | --- | --- |
| Arabian Sea | 92% [91–93%] | 92% [91–93%] | −0.00 |
| Bay of Bengal | 81% [79–83%] | 81% [79–83%] | −0.00 |
| South China Sea | 81% [79–83%] | 81% [79–82%] | +0.01 |

## How it was done

- 114 periods of 8 days from 2024-03-05 to 2026-09-22 that all three seas share; up to 5,000 pixels per sea and period, at least 25 km from land.
- Five time parts, each predicted from the others, one period dropped on each side. Intervals: runs of four periods redrawn.
- South China Sea: 0–23°N, 105–121°E, without the Sulu and Celebes Seas.
- PACE's estimate needs a sea temperature for one of its three groups. In the South China Sea it is OISST instead of CMC. In our own box this swap leaves 99.9% of the chosen pixels the same.
