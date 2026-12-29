# The paper: how to repeat it

**Question:** added up over many years, do tropical cyclones give back the phytoplankton that marine heatwaves take away?

| File | What it is |
| --- | --- |
| [analysis_plan.md](analysis_plan.md) | Questions, definitions, tests and predictions, written before any result; every later change is dated |
| `results.md` | Every number of the paper, written by the code: the analysis as planned, and after the correction of a fault that one of its own tests showed |
| `figures/` | The figures of the paper, drawn by the code |
| [references.json](references.json) | The literature |

The code is in `src/picopast/two_extremes/`, its tests in `tests/test_two_extremes*.py`. All data are open. Only the check with one satellite sensor needs a login, the free one of NASA Earthdata.

## Steps

Run from the main folder, in this order. Every download can be stopped and started again.

| Step | Command (after `python -m`) | Size or time |
| --- | --- | --- |
| Storm tracks and the waters they reach | `picopast.two_extremes.world` | 150 MB |
| Which water each storm passed | `picopast.two_extremes.passages` | 1 minute |
| Sea temperature | `picopast.two_extremes.fetch sst 1982 2025` | 11 GB to read, 4 GB on disk |
| Ocean colour | `picopast.two_extremes.fetch colour` | 7 GB to read, 1 GB on disk |
| Heatwaves and cold spells | `picopast.two_extremes.heat` | minutes |
| One folder for each ocean | `picopast.two_extremes.stage` | minutes |
| All six oceans exactly as planned | `picopast.two_extremes.run planned` | under an hour |
| The corrected analysis, the North Indian Ocean first | `picopast.two_extremes.run "North Indian"`, then `run others` | about an hour and a half |
| Does the method return a lift that was put in? | `picopast.two_extremes.run known`, then `overlap` | minutes |
| Second calculation with separate code | `picopast.two_extremes.check "North Indian"`, then `check "South Pacific"` | minutes |
| Do the four satellite pixels that are read stand for all 36 of a cell? | `picopast.two_extremes.check pixels` | half a minute, 30 MB |
| Size of the oceans, map, reach since 1982 | `picopast.two_extremes.run waters`, then `places`, then `history` | minutes |
| NOAA's own heatwave maps | `picopast.two_extremes.fetch noaa 1998 2025`, then `heat noaa`, then `run noaa` | 8 GB to read |
| One satellite sensor alone | `picopast.two_extremes.fetch aqua`, then `stage aqua`, then `run aqua` | 11 GB to read, 0.5 GB on disk |
| Does one year decide? | `picopast.two_extremes.run year` | under a minute |
| Hospitable water in six oceans | `picopast.two_extremes.zones` | a quarter of an hour |
| The timeline: how the loss builds up and fades, with and without a cyclone at the end | `picopast.two_extremes.heat days`, then `picopast.two_extremes.timeline` | a quarter of an hour |
| Second calculation of the timeline with separate code | `picopast.two_extremes.check timeline "North Indian"`, then `check timeline "South Pacific"` | 1 minute each |
| Floats, after the six oceans | `picopast.two_extremes.water fetch`, then `picopast.two_extremes.water` | 2 to 3 GB |
| Mixed layer, density step and nitrate of the floats | `picopast.two_extremes.lid` | minutes |
| Moved or gone: chlorophyll of the floats, layer by layer | `picopast.two_extremes.depths` | minutes |
| All tables and figures | `picopast.two_extremes.report` | 1 minute |

The depths (ETOPO1, 8 MB) are fetched when they are first needed.
