"""``picopast second-program``: the headline numbers, computed again by programs that share no code with this package.

One slip in the code could move every number of the story. The programs in ``scripts/second_program/`` were therefore written from the text
of the rules, import nothing from here and start from the raw files. This module only starts them and lays their results beside the
published ones. ``tests/test_second_program.py`` makes sure that they stay on their own.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from picopast import forecast_deep

PROGRAMS = Path("scripts/second_program")
OUT = Path("data/interim/second")
REPORT = Path("docs/reports/second_program.md")
OLD = Path("data/interim/accuracy/old_refuges/old_refuges.json")
RAW = ("Q1 heatwaves take", "Q2 cyclones give, normal water", "Q3 cyclones give, heatwave water", "Q4 share given back")


# ---------------------------------------------------------------- run

def _start(name: str, *args: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-W", "ignore", str(PROGRAMS / f"{name}.py"), ".", *args], stdout=subprocess.PIPE, text=True)


def _finish(jobs: dict[str, subprocess.Popen]) -> None:
    for name, job in jobs.items():
        said = job.communicate()[0]
        if job.returncode:
            raise RuntimeError(f"{name} of the second program failed")
        (OUT / f"{name}.json").write_text(json.dumps(json.loads(said), indent=1))


def run(rebuild: bool = True) -> None:
    """All programs, in groups that keep ten cores busy. ``rebuild``: also make the index record again from the raw satellite files."""
    OUT.mkdir(parents=True, exist_ok=True)
    if rebuild:
        _finish({"record": _start("record", str(OUT / "record.npy"))})
    group = {"balance": _start("balance"), "forecast_1": _start("forecast", "1"), "forecast_2": _start("forecast", "2")}
    if (OUT / "record.npy").exists():
        group["balance_own_record"] = _start("balance", str(OUT / "record.npy"))
    _finish(group)
    _finish({"ships": _start("ships"), "balance_flat": _start("balance", "without-the-trend")})
    group = {"extremes": _start("extremes")}
    if (OUT / "record.npy").exists():
        group["extremes_own_record"] = _start("extremes", str(OUT / "record.npy"))
    _finish(group)
    if all(f.exists() for f in (OLD, Path("data/interim/accuracy/refuges/refuges.json"))):
        _finish({"old_refuges": _start("old_refuges"), "old_refuges_colour": _start("old_refuges", "colour")})
    group = {"stress": _start("stress")}
    if all((forecast_deep.OUT / f"final_h{lead}.npz").exists() for lead in (1, 2)):                     # the chances of the deep network, from its one final test
        group |= {f"network_{lead}": _start("network", str(lead)) for lead in (1, 2)}
    _finish(group)


def load(out: Path = OUT) -> dict | None:
    """Everything the programs found, or None where they have not been run."""
    names = ("balance", "forecast_1", "forecast_2", "ships", "stress")
    if not all((out / f"{n}.json").exists() for n in names):
        return None
    return {p.stem: json.loads(p.read_text()) for p in sorted(out.glob("*.json"))}


def final_test() -> dict | None:
    """The scores of the deep network in its one final test, or None where it has not been run."""
    f = forecast_deep.OUT / "final.json"
    return json.loads(f.read_text()) if f.exists() else None


def told(out: Path = OUT) -> dict | None:
    """For the documents: the share that cyclones give back, by the second program on our record and on its own. None where it has not been run."""
    r = load(out)
    if r is None or not {"balance_own_record", "record"} <= set(r):
        return None
    same, own = (worded(r[k][RAW[3]], 0, False).replace(" [", "% [").replace(", ", "–").replace("]", "%]") for k in ("balance", "balance_own_record"))
    return {"same": same, "own": own, "alike": f"{r['record']['correlation with the first record']:.3f}"}


# ---------------------------------------------------------------- compare

def _three(d: dict, scale: float = 1.0) -> list[float]:
    return [scale * d[k] for k in ("effect" if "effect" in d else "estimate" if "estimate" in d else "rho", "lo", "hi")]


def without_the_warming(second: dict, flat: dict | None) -> list[tuple]:
    """The same for heatwaves counted without the warming trend, where both have been run. ``flat``: the results of ``moving_normal``."""
    b = second.get("balance_flat")
    if not b or not flat:
        return []
    t, q4 = flat["tests"]["flat"], flat["tests"]["flat"]["Q4"]
    return [("4b. Without the warming trend", "Warming of the sea, °C per decade", [flat["warming"]["per_decade"]], [b["warming, degrees per decade"]], 2, False),
            ("", "Hospitable water in heatwaves, points", _three(t["Q1"], 100), b[RAW[0]], 1, True), ("", "After a cyclone, heatwave water, points", _three(t["Q3"], 100), b[RAW[2]], 1, True),
            ("", "Reach of heatwaves on an average day, %", _three(q4["reach"]["heatwave"], 100), b["reach of heatwaves"], 1, False),
            ("", "Share given back, %", _three(q4["ratio"], 100), b[RAW[3]], 1, False)]


def of_the_network(second: dict, deep: dict | None) -> list[tuple]:
    """The scores of the deep network, where both have been run. ``deep``: the results of its final test."""
    if not deep or not {"network_1", "network_2"} <= set(second):
        return []
    rows = []
    for lead, step, ahead in ((1, "5b. The deep network", "1–8"), (2, "", "9–16")):
        f, mine = deep[f"h{lead}"]["everywhere"], second[f"network_{lead}"]
        rows += [(step, f"Cells called right, days {ahead}, %", [100 * f["level"]["network"]["right"]["estimate"]], [mine["chances"]["right"]], 1, False),
                 ("", f"Brier score, days {ahead}", [f["level"]["network"]["brier"]["estimate"]], [mine["chances"]["brier"]], 4, False),
                 ("", f"Skill over the season, days {ahead}", _three(f["network_over"]["climatology"]["brier_skill"]), mine["skill over season"], 2, True)]
    return rows


def compare(second: dict, raw: dict, flat: dict | None = None, deep: dict | None = None) -> list[dict]:
    """One row per number: what it is, the published value, the second one. ``raw``: the published results, from ``story.facts``."""
    z, q4, s, f, g = raw["zone"], raw["zone"]["main"]["Q4"], raw["stress"]["q2"], raw["forecast"], raw["gate"]["groups"]
    b, ships, st = second["balance"], second["ships"], second["stress"]["Q10 = 2"]
    days = 365.25
    rows = [("1. The ruler", "Picoeukaryotes against ship counts, ρ", _three(g["peuk"]["moana_stats"]), ships["picoeukaryotes"]["rho"], 2, False),
            ("", "*Synechococcus*, ρ", _three(g["syn"]["moana_stats"]), ships["Synechococcus"]["rho"], 2, False),
            ("", "*Prochlorococcus*, ρ", _three(g["pro"]["moana_stats"]), ships["Prochlorococcus"]["rho"], 2, False)]
    rows += [(step, text, _three(z["main"][k], 100), b[name], 1, True) for step, text, k, name in (
        ("2. Heatwaves take", "Hospitable water in heatwaves, points", "Q1", RAW[0]), ("3. Cyclones give back", "After a cyclone, normal water, points", "Q2", RAW[1]),
        ("", "After a cyclone, heatwave water, points", "Q3", RAW[2]))]
    rows += [("4. The balance", "Share given back, %", _three(q4["ratio"], 100), b[RAW[3]], 1, False),
             ("", "Reach of heatwaves on an average day, %", _three(q4["reach"]["heatwave"], 100), b["reach of heatwaves"], 1, False),
             ("", "Reach of cyclones, %", _three(q4["reach"]["cyclone"], 100), b["reach of cyclones"], 1, False),
             ("", "Lost on an average day, thousand km²", [-v / days / 1000 for v in (q4["loss"]["estimate"], q4["loss"]["hi"], q4["loss"]["lo"])], [v / 1000 for v in b["lost on an average day, km2"]], 0, False),
             ("", "Gained on an average day, thousand km²", _three(q4["gain"], 1 / days / 1000), [v / 1000 for v in b["gained on an average day, km2"]], 0, False)]
    rows += without_the_warming(second, flat)
    rows += [("Energy stress", "Food supply before a storm, heatwave against normal, ln", _three(s["h1"]["lnS"]), st["H1 supply before a storm, heatwave minus normal (ln)"], 3, True),
             ("", "Energy stress before a storm, the same, ln", _three(s["h1"]["Q"]), st["stress before a storm, heatwave minus normal (ln)"], 3, True),
             ("", "Change of energy stress after a storm, ln", _three(s["h2a"]["dQ"]), st["H2 change of stress, storm minus storm-free years (ln)"], 3, True),
             ("", "Change of food supply after a storm, ln", _three(s["h2a"]["dlnS"]), st["supply in the same comparison (ln)"], 3, True)]
    for lead, step in ((1, "5. The forecast"), (2, "")):
        level, mine = f[f"h{lead}"]["levels"], second[f"forecast_{lead}"]
        ahead = "1–8" if lead == 1 else "9–16"
        rows += [(step, f"Cells called right, days {ahead}, %", [100 * level["history model"]["right"]["estimate"]], [mine["second program"]["right"]], 1, False),
                 ("", f"Brier score, days {ahead}", [level["history model"]["brier"]["estimate"]], [mine["second program"]["brier"]], 4, False),
                 ("", f"The season alone, days {ahead}, %", [100 * level["climatology"]["right"]["estimate"]], [mine["season"]["right"]], 1, False),
                 ("", f"No change, days {ahead}, %", [100 * level["persistence"]["right"]["estimate"]], [mine["no change"]["right"]], 1, False)]
    rows += of_the_network(second, deep)
    return [{"step": a, "what": w, "first": p, "second": q, "digits": d, "sign": sign} for a, w, p, q, d, sign in rows]


def newer() -> dict | None:
    """The published results of Parts N, O, S and T, under the names the second program gives them; None where one has not been run."""
    files = {n: Path("data/interim/accuracy") / n / f"{n}.json" for n in ("event_size", "fresh_lid", "tipping", "refuges")}
    if not all(f.exists() for f in files.values()):
        return None
    r = {n: json.loads(f.read_text()) for n, f in files.items()}
    heat, tip, place = r["event_size"]["heat"]["strength"], {k: x["difference"] for k, x in r["tipping"]["tests"].items()}, r["refuges"]["tests"]
    found = {"N1 strongest minus weakest third": heat["test"], "N1 weakest third against normal water": heat["against_normal"][0], "N1 strongest third against normal water": heat["against_normal"][2],
             "O1 freshest minus saltiest third": r["fresh_lid"]["O1"]["test"], "S1 good water turns poor in heatwaves": tip["S1"], "S2 poor water recovers in heatwaves": tip["S2"],
             "S3 poor water recovers after a cyclone": tip["S3"], "S4 good water turns poor after a cyclone": tip["S4"], "T refuges, change in heatwaves": r["refuges"]["refuges"],
             "T others, change in heatwaves": r["refuges"]["others"], "T2 refuges minus the others": place["T2"], "T3 the same among equally good places": place["T3"], "T1 same places, rank correlation": place["T1"]}
    squares = [[int(v) for v in c] for c, t in zip(r["refuges"]["corner"], r["refuges"]["map"]["third"]) if t == 2]
    return {"results": {k: _three(v) for k, v in found.items()}, "squares": squares}


def later_results(second: dict, published: dict | None) -> list[str]:
    """The section on the results of 30 December: published, second program on the same record, and on its own."""
    if not published or "extremes" not in second:
        return []
    a, b = second["extremes"], second.get("extremes_own_record")
    ours = {tuple(x) for x in published["squares"]}
    shared = [len(ours & {tuple(x) for x in r["squares"]}) for r in (a, b) if r]
    rows = []
    for k, v in published["results"].items():
        scale, digits = (1, 2) if k.startswith("T1") else (100, 1)
        rows.append(f"| {k} | " + " | ".join(worded([scale * x for x in w], digits, True) for w in ((v, a[k], b[k]) if b else (v, a[k]))) + " |")
    text = ["", "## Strength, fresh water, tipping and refuges", "",
            "Parts N, O, S and T of the [rules](../accuracy_preregistration.md), computed again on 30 December 2026, after their results were known. In points; T1 is a correlation.", "",
            "| What | Published | Second program, same record |" + (" Second program, own record |" if b else ""), "| --- | --- | --- |" + (" --- |" if b else ""), *rows, "",
            f"- **The map of refuges:** {shared[0]} of the {len(ours)} published refuges are found again on the same record" + (f", and {shared[1]} with the record made from the raw files." if b else "."),
            "- **It found a slip.** The first comparison did not fit in S1: +8.7 published, +9.4 here. Where it is not known how often water is usually good, the first program had counted it as seldom good. "
            "Such water belongs to no class. This was corrected in Parts S and U; no reading changed. The table shows the corrected values."]
    return text


def older_refuges(second: dict, ours: dict | None) -> list[str]:
    """The section on Part W: published, second program on the early record, and on the plain colour of the raw files."""
    if not ours or not {"old_refuges", "old_refuges_colour"} <= set(second):
        return []
    a, b, t, c = second["old_refuges"], second["old_refuges_colour"], ours["tests"], ours["post_hoc"]["colour"]
    rows = (("W1 same places, rank correlation", t["W1"], c["1997–2011"]["rank"]), ("W2 refuges minus the others, 1997-2011", t["W2"], c["1997–2011"]["gap"]),
            ("W3 the same among equally good places", t["W3"], c["1997–2011"]["gap_good"]), ("W4 refuges, 2020-2026 minus 1997-2011", t["W4"], None),
            ("refuges, 1997-2011", ours["main"]["refuges"], c["1997–2011"]["refuges"]), ("others, 1997-2011", ours["main"]["others"], c["1997–2011"]["others"]))

    def cell(name, v):
        scale, digits = (1, 2) if name.startswith("W1") else (100, 1)
        return worded([scale * x for x in v], digits, True)

    return ["", "## The refuges in 1997 to 2011", "", "Part W, computed again on 31 December 2026, after its results were known. The map of refuges is taken as it is, because it is the thing that is tested. "
            "The last two columns use no index at all, only the blue and green light in the raw files of ESA.", "",
            "| What | Published | Second program, early record | Published, colour alone | Second program, colour alone |", "| --- | --- | --- | --- | --- |",
            *[f"| {n} | {cell(n, _three(p))} | {cell(n, a[n])} | {cell(n, _three(q)) if q else ''} | {cell(n, b[n])} |" for n, p, q in rows], "",
            "- W4 lies on the edge: a tiny difference between two programs moves the end of its interval across 0. It is not to be used as a finding."]


def worded(v: list[float], digits: int, sign: bool) -> str:
    one = lambda x: f"{x:{'+' if sign else ''}.{digits}f}".replace("-", "−")                                       # noqa: E731
    return one(v[0]) + (f" [{one(v[1])}, {one(v[2])}]" if len(v) == 3 else "")


def furthest(rows: list[dict]) -> dict:
    """The row in which the two estimates are furthest apart, measured by half the width of the published interval."""
    wide = [r for r in rows if len(r["first"]) == 3]
    return max(wide, key=lambda r: abs(r["first"][0] - r["second"][0]) / (r["first"][2] - r["first"][1]))


def apart(row: dict) -> float:
    """How far apart the two estimates are, as a share of the published interval."""
    return abs(row["first"][0] - row["second"][0]) / (row["first"][2] - row["first"][1])


# ---------------------------------------------------------------- page

def report(second: dict | None = None, raw: dict | None = None) -> Path:
    from picopast import moving_normal_report, story

    second, raw = second or load(), raw or story.facts()["raw"]
    if second is None:
        raise FileNotFoundError("run `picopast second-program` first")
    deep = final_test()
    rows = compare(second, raw, moving_normal_report.load(), deep)
    far, network = furthest(rows), bool(of_the_network(second, deep))
    text = [f"""# The headline numbers, computed twice

Generated {date.today()} by `picopast second-program`. Made on 29 December 2026, after the results were known. It is a check of the code, not a new result.

**Why.** One slip in the code could move every number of the story. So {'eight' if network else 'seven'} short programs in
[scripts/second_program/](../../scripts/second_program/) compute the headline numbers again. They were written from the text of the
[rules](../habitat_preregistration.md), import nothing from the project's own code and find heatwaves, storms, coast and normal values themselves.

**In short**

- **On the same index record the second program gives the published numbers.** Of the results with an interval, the two are furthest apart in "{far['what']}": {worded(far['first'][:1], far['digits'], far['sign'])} and
  {worded(far['second'][:1], far['digits'], far['sign'])}, which is {100 * apart(far):.0f}% of the width of the published interval."""]
    own, made = second.get("balance_own_record"), second.get("record")
    if own and made:
        text.append(f"""- **All the way from the raw satellite files** it makes its own record with its own trees, too. That record agrees with ours (correlation {made['correlation with the first record']:.3f} over
  {made['cell-periods in both'] / 1e6:.1f} million values), and cyclones give back {worded(own[RAW[3]], 0, False).replace(' [', '% [')} of what heatwaves take, against {worded(_three(raw['zone']['main']['Q4']['ratio'], 100), 0, False).replace(' [', '% [')} published.""")
    if network:
        same = all(worded(p[:1], d, s) == worded(q[:1], d, s) for _, _, p, q, d, s in of_the_network(second, deep))
        text.append("- **For the deep network** only the scores are worked out again, from the chances it had stored. "
                    f"{'They are the same.' if same else 'They are not all the same: see the table.'} The network itself was not trained a second time.")
    text.append("""- **What this does not show.** Both programs were written by the same AI system (Claude Code). A slip in the code would show; a wrong idea in the rules, or a fault in the data both read, would not.

## Side by side

Estimates with 95% intervals. The second program draws its intervals with other random numbers.

| Step | What | Published | Second program |
| --- | --- | --- | --- |""")
    text += [f"| {r['step']} | {r['what']} | {worded(r['first'], r['digits'], r['sign'])} | {worded(r['second'], r['digits'], r['sign'])} |" for r in rows]
    if own and made:
        text.append(f"""
## With its own record, from the raw files

The second program learned from {made['pixels learned from'] / 1e6:.2f} million pixels of {made['periods learned from']} periods, like the first, then read every map of Suomi NPP since 2012. To save time it reads
every second pixel in both directions, so each cell of 0.25° rests on 9 pixels instead of 36.

| What | Published | Second program, own record |
| --- | --- | --- |""")
        first = [_three(raw["zone"]["main"][k], 100) for k in ("Q1", "Q2", "Q3")] + [_three(raw["zone"]["main"]["Q4"]["ratio"], 100)]
        text += [f"| {n} | {worded(p, 1, k < 3)} | {worded(own[key], 1, k < 3)} |" for k, (n, p, key) in enumerate(zip(
            ("Hospitable water in heatwaves, points", "After a cyclone, normal water, points", "After a cyclone, heatwave water, points", "Share given back, %"), first, RAW))]
    text += later_results(second, newer())
    text += older_refuges(second, json.loads(OLD.read_text()) if OLD.exists() else None)
    text.append("""
## The programs

| File | What it computes again | Starts from |
| --- | --- | --- |
| `record.py` | the index record, 2012–2026 | colours and sunlight of Suomi NPP, our MOANA maps from PACE |
| `ships.py` | the check against ship counts | the table of counts, our MOANA maps from PACE |
| `balance.py` | what heatwaves take, what cyclones give, the share given back, with and without the warming trend | NOAA's daily temperatures, storm tracks, the index record |
| `stress.py` | energy stress along the storms | chlorophyll and organic carbon of Suomi NPP, temperatures, storm tracks |
| `extremes.py` | strength of heatwaves, the fresh Bay, tipping and holding down, refuges | temperatures, storm tracks, daily salinity, the index record |
| `old_refuges.py` | the refuges in 1997–2011 | temperatures, storm tracks, the early record or the raw colours of OC-CCI, the map of refuges |
| `forecast.py` | the forecast of hospitable water and its scores | the index record, storm tracks |""" + ("""
| `network.py` | the scores of the deep network, not its training | the chances it stored, the index record |""" if network else "") + """

Our MOANA maps themselves are checked against NASA's own files in the Atlantic ([notes](../moana_notes.md)). Where the rules leave a detail open, for example where the
centres of the storm-free circles lie, the second program makes its own choice and marks it "open:" in the code.""")
    REPORT.write_text("\n".join(text) + "\n")
    return REPORT
