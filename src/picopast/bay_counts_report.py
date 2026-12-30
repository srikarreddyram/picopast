"""Page for ``picopast bay-counts`` (rules: ``docs/accuracy_preregistration.md``, Part A7)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from picopast.bay_counts import DOI, OUT, RUN
from picopast.habitat_report import minus
from picopast.insitu import new_counts as N

REPORT = Path("docs/reports/bay_counts.md")
NAMES = {"peuk": "Picoeukaryotes", "syn": "*Synechococcus* (exploratory)", "pro": "*Prochlorococcus* (exploratory)"}
WORDS = {"index": "the story's index", "main": "main record (with sea temperature)", "chl": "satellite chlorophyll", "syn": "record learned from PACE",
         "pro": "record learned from PACE", "syn_d": "Route D", "pro_d": "Route D"}


def text(r: dict) -> str:
    q = r.get("quoted", r)
    return minus(f"{r['rho']:+.2f} [{q['lo']:+.2f}, {q['hi']:+.2f}]")


def reading(r: dict) -> str:
    q = r["quoted"]
    return "agrees" if q["lo"] > 0 else "runs the other way" if q["hi"] < 0 else "cannot decide"


def write(res: dict | None = None, path: Path = REPORT) -> Path:
    res = res or json.loads((OUT / "bay_counts.json").read_text())
    row = {(r["cruise"], r["group"], r["estimate"]): r for r in res["rows"]}
    main, chl = (row[N.BOB2018, "peuk", k] for k in ("index", "chl"))
    had, pool, c = res["stations"][N.BOB2018], res["pooled"]["index"], res["control"][N.BOB2018]
    s = res["spread"][N.BOB2018]["peuk"]
    L = ["# Real counts in the Bay of Bengal", "",
         f"Generated {date.today()} by `picopast bay-counts`. Rules: `docs/accuracy_preregistration.md`, Part A7, written before any count was read. Counts: [Grone et al. (2024)]({DOI}).", "",
         "## In short", "",
         f"- **June 2018, picoeukaryotes: the test {reading(main)}.** ρ = {text(main)}. Cloud left a satellite value at {main['n']} of {had} stations. By our rule fewer than 30 stations get no verdict.",
         f"- Satellite chlorophyll at the same stations: ρ = {text(chl)}, which {reading(chl)} either." if reading(chl) == reading(main) == "cannot decide" else
         f"- Satellite chlorophyll at the same stations: ρ = {text(chl)}.",
         f"- **Added to the cruises of 2015–2021:** ρ = {text(pool)} at {pool['n']} stations of {pool['n_clusters']} cruises, against {text(res['before'])} at {res['before']['n']} before. The verdict there (not consistent) stays.",
         "- **So the index is still not supported by ship counts in the Bay of Bengal.** This cruise neither helps nor hurts it.", "",
         "## Why it says so little", "",
         f"- **Few stations and little to rank.** The counts differ by a factor of {s['ratio']:.1f} between the 10th and the 90th percentile ({s['p10']:,.0f} to {s['p90']:,.0f} cells/mL).",
         f"- **The control {'fails too' if c['quoted']['lo'] <= 0 else 'works'}.** Satellite chlorophyll against the ship's own fluorescence: ρ = {text(c)} ({c['n']} stations)"
         + (", so the failure of the index says little." if c["quoted"]["lo"] <= 0 else "."), "",
         "## Every comparison", "", "| Cruise | Counted | Estimate beside it | ρ [95%] | Stations | Reading |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r['cruise']} | {NAMES[r['group']]} | {WORDS[r['estimate']]} | {text(r)} | {r['n']} | {reading(r)} |" for r in
          sorted(res["rows"], key=lambda r: (("peuk", "syn", "pro").index(r["group"]), r["cruise"]))]
    hits = [r for r in res["rows"] if reading(r) == "agrees"]
    L += ["", f"- {len(hits)} of {len(res['rows'])} rows agree clearly" + (": " + "; ".join(f"{NAMES[r['group']]}, {WORDS[r['estimate']]}, {r['cruise']}" for r in hits) if hits else "") +
          ". With this many rows one can do so by chance." if len(hits) <= 1 else "",
          f"- Stations are ranked inside each cruise. The interval redraws single stations, or runs of {RUN} in a row where the two disagree about 0.",
          "- The 2015 table has no dates and no picoeukaryotes; a mean of August and September stands beside it.", ""]
    path.write_text("\n".join(L))
    return path
