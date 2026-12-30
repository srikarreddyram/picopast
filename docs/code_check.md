# Reading every script once, line by line

28 December 2026. Read: all 118 modules in `src/picopast/`, the five files in `scripts/` and all tests, about 34,500 lines.

**Result: no error that changes a published result.** The reading was done by the AI assistant that also wrote much of this
code (Claude Code), so it is a careful second look, not an independent review. The panel may open any file: read the parts you
present yourselves.

## What was wrong, and what became of it

| Found | How much it matters | Now |
| --- | --- | --- |
| **Heatwave share, last period of the year.** The last "8 days" of a year are only 5 or 6 days long, but the code took 8 days, so 2 or 3 of them were in January | 1 of 46 periods a year. One more period counts for the Bay of Bengal (337 instead of 336); every value in the [climate report](reports/climate.md) stays the same at two digits | fixed (`climate.period_end`) |
| **Coast mask at the edge of the box.** Pixels within 25 km of land are left out, but land just outside the box was not seen | 172 of 502,036 pixels (0.03%), off Iran and Pakistan, Sumatra, Malaysia and Somalia | left as it is, so that the record stays the same; the South China Sea mask looks beyond its edge |
| **Route D reads nitrate in square 1° tiles** | Its maps show the tiles. With smooth nitrate *Synechococcus* agrees less with the ship counts (ρ 0.30 instead of 0.50); all three groups keep their verdict | tested and [reported](reports/model_settings.md#route-d-and-its-nitrate-map-post-hoc); the maps are exploratory and carry no claim |
| **Sentences typed by hand** that no longer matched a newer result, for example "no ship counts exist from 2012 on" | Wrong words beside right numbers, in about a dozen reports and in the Review I documents | corrected; most now follow the result files by themselves |

## The model settings

Every model and its settings are listed in [model settings](reports/model_settings.md). 16 other settings and kinds of model were
tried for the record. The best was 2.8% better on new places and 1.3% worse on new months, so the present settings stay. That
rule was committed before the comparison.

## What was looked for

- **Leaks:** does a model, an average or a threshold ever see the data it is judged on? None found.
- **Dates and maps:** right period, right year, north up, land and cloud left out. The two points above were found here.
- **Rules:** does the code do what the committed rules say? Yes; later additions are marked in the rules' change logs.
- **Numbers in texts:** does every number come from a result file? The ones typed by hand were replaced or checked.

Reading does not find everything. Four checks do not depend on it: our MOANA code gives NASA's own values (`picopast
moana-check`), the record is compared with ship counts that no model saw ([new counts](reports/ship_checks_new.md)),
forecasts are written down before their days begin ([the coming days](reports/forecast_now.md)), and a second program gives the
same headline numbers.

## A second program (29 December 2026)

Seven short programs in `scripts/second_program/` compute the headline numbers again. They were written from the text of the rules,
not from our code, and import nothing from it. They read the raw files: NOAA's temperatures, the storm tracks, the colours seen by
Suomi NPP, the ship counts. Ship counts, heatwaves, cyclones, the balance, energy stress and the forecast all come out as published,
and with a record that the second program makes itself the share given back is 17% instead of 15%. For the deep network only the
scores are worked out again, from the chances it had stored, and they are the same; it was not trained a second time. All numbers side by side:
[the headline numbers, computed twice](reports/second_program.md).

They were written by the same AI assistant. So this guards against slips in the code. It does not guard against a wrong idea in the
rules, or against a fault in the data that both programs read.
