"""The page about the data sweep of 28 December 2026: which archives were asked, what they hold for this project, and what was used.

The answers were counted by the search scripts and saved in ``results/data_sweep/searches.csv``; ``candidates.csv`` lists what was
found and why it is used or not.

    picopast data-sweep
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

FOLDER = Path("results/data_sweep")
REPORT = Path("docs/reports/data_sweep.md")
DECISIONS = {"now": "Used now", "later": "Good, but not now", "no": "Looked at and left out"}


def tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    s, c = pd.read_csv(FOLDER / "searches.csv"), pd.read_csv(FOLDER / "candidates.csv")
    if set(c["decision"]) - set(DECISIONS):
        raise ValueError(f"unknown decision in candidates.csv: {set(c['decision']) - set(DECISIONS)}")
    return s, c


def write() -> Path:
    s, c = tables()
    used = c[c["decision"] == "now"]
    L = ["# Is there more data? A sweep of the open archives", "",
         f"Written {date.today().isoformat()} by `picopast data-sweep`; the searches were made on 28 December 2026.", "", "**In short**", "",
         f"- **{len(s)} archives and catalogues were asked {s['questions'].sum()} questions** about cells, pigments, chlorophyll, floats, heatwaves and storms in our seas.",
         "- **We found no new open picoeukaryote counts inside our box.** Every open count we came across is one we already use. The best lead, counts from the Bay of Bengal in 2015 and 2018, "
         "sits in a supplement that the publisher does not let a program download.",
         f"- **{len(used)} other data sets can test the story in new ways, and all {len(used)} are now used.** Each got its rules before its first result (`docs/accuracy_preregistration.md`, Parts G to K).", ""]
    for key, title in DECISIONS.items():
        q = c[c["decision"] == key]
        L += [f"## {title}", "", "| Data | What it holds | " + ("What it tests" if key == "now" else "Why") + " |", "| --- | --- | --- |"]
        L += [f"| [{r.data}]({r.link}) | {r.holds} | {r.why} |" for r in q.itertuples()]
        L.append("")
    L += ["## Who was asked", "", "| Archive | Questions | Found | |", "| --- | --- | --- | --- |"]
    L += [f"| {r.archive} | {r.questions} | {r.found:,} | {r.what} |" for r in s.itertuples()]
    L += ["", "- Only open data were searched. Nobody was written to, and no login wall or block was worked around.",
          "- Tables without a licence are read from their source and not copied into this repository.",
          "- What had been used before is not listed: the global compilation of ship counts, the spring cruises of 2015 to 2019, three Indian cruises, SeaFlow, Tara Pacific, seven cruises in the "
          "South China Sea, MODIS-Aqua, NOAA-20 and OC-CCI from 2012 on ([ship checks](ship_checks_new.md), [new inputs](new_inputs.md)).", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
