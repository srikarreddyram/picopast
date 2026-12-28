"""Build the Review I documents into docs/review1/ (``picopast review-docs``).

Numbers are read from result files written by the analysis scripts; nothing is typed in by hand. Scrum records are
templates: the team fills in the real daily entries in MS Planner / OneNote.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from picopast import story
from picopast.meta import PROJECT_TITLE, REGISTERED_TITLE, TITLE_STATUS
from picopast.review1 import content as C
from picopast.review1 import diagrams
from picopast.review1 import docx_util as W

OUT = Path("docs/review1")
INTERIM = Path("data/interim/stress")


def _a(word: str) -> str:
    return "an" if word[0].lower() in "aeiou" else "a"


def _json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


# ---------------------------------------------------------------- 1, 2, 3: backlog, sprint backlog, daily scrum

def product_backlog() -> list[Path]:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill

    doc = W.new("Product Backlog (refined for Review I)", landscape=True,
                subtitle="Source for MS Planner. Priorities by the Product Owner and story-point estimates are "
                     "proposed here for the team to confirm in Planner.")
    W.para(doc, "Each story is written as \"As a ..., I want ..., so that ...\" and carries acceptance criteria. Every "
                "acceptance criterion names the automated test that checks it (see the Functional Test Case "
                "Document). Priority: MoSCoW. Estimate: story points (1, 2, 3, 5, 8, 13).")
    W.para(doc, C.ADDED_NOTE)
    rows = []
    for sid, epic, role, want, so, acs, prio, pts, sprint, status in C.STORIES:
        rows.append([sid, epic, f"As {_a(role)} {role}, I want {want}, so that {so}.",
                     "\n".join(f"{a}: {t}" for a, t, _ in acs), prio, pts, sprint, status])
    W.table(doc, ["ID", "Epic", "User story", "Acceptance criteria", "Priority", "Points", "Sprint", "Status"], rows,
            [1.2, 2.2, 7.2, 9.3, 1.6, 1.3, 1.6, 1.3], size=8.5)
    paths = [W.save(doc, OUT / "01_Product_Backlog.docx")]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Product backlog"
    head = ["ID", "Epic", "User story", "Acceptance criteria", "Priority", "Story points", "Sprint", "Status"]
    ws.append(head)
    for r in rows:
        ws.append(r)
    _style_sheet(ws, [8, 18, 60, 70, 10, 12, 10, 10], Font, PatternFill, Alignment)
    p = OUT / "01_Product_Backlog_for_Planner.xlsx"
    p.parent.mkdir(parents=True, exist_ok=True)
    wb.save(p)
    return paths + [p]


def _style_sheet(ws, widths, Font, PatternFill, Alignment):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[chr(64 + i)].width = w
    for row in ws.iter_rows():
        for c in row:
            c.font = Font(name="Times New Roman", size=10, bold=c.row == 1, color="000000")
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if c.row == 1:
                c.fill = PatternFill("solid", fgColor="D9D9D9")


def sprint_backlog() -> list[Path]:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill

    doc = W.new("Sprint 1 Backlog with Tasks", landscape=True,
                subtitle="The stories of Sprint 1 and their tasks. The Owner column is left for the Scrum Master to assign in MS "
                     "Planner; it is not filled in here.")
    rows, xrows = [], []
    for sid, _epic, role, want, _so, acs, _prio, _pts, sprint, status in C.STORIES:
        if sprint != "Sprint 1":
            continue
        for k, task in enumerate(C.TASKS.get(sid, ["(tasks to be listed)"]), start=1):
            rows.append([sid if k == 1 else "", f"{sid}.T{k}", task, "", status if status == "Done" else ""])
            xrows.append([sid, f"As {_a(role)} {role}, I want {want}.", "; ".join(a for a, _, _ in acs), f"{sid}.T{k}", task,
                          "", status])
    W.para(doc, C.ADDED_NOTE)
    W.para(doc, "**User stories of Sprint 1 and their tasks** (acceptance criteria in the Product Backlog):")
    W.table(doc, ["Story", "Task ID", "Task", "Owner (assign in Planner)", "Status"], rows, [1.5, 1.8, 12, 5, 2],
            size=9)
    W.para(doc, "Sprint 2 candidates (not committed): " + ", ".join(
        f"{s[0]} ({s[3]})" for s in C.STORIES if s[8] == "Sprint 2") + ".")
    paths = [W.save(doc, OUT / "02_Sprint1_Backlog.docx")]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sprint 1 backlog"
    ws.append(["Story", "User story", "Acceptance criteria", "Task ID", "Task", "Owner", "Status"])
    for r in xrows:
        ws.append(r)
    _style_sheet(ws, [8, 50, 25, 10, 50, 20, 10], Font, PatternFill, Alignment)
    p = OUT / "02_Sprint1_Backlog_for_Planner.xlsx"
    wb.save(p)
    return paths + [p]


def daily_scrum_template() -> Path:
    doc = W.new("Daily Scrum Report: Template",
                subtitle="To be filled in by the team every working day of the sprint and recorded in MS Planner "
                     "(OneNote). This file is a blank template: no entries are pre-filled.")
    W.para(doc, "Date: ____________    Sprint: ____    Day: ____    Scrum Master: ______________________")
    W.para(doc, "Start time: ________    Duration (target 15 minutes): ________")
    W.table(doc, ["Member", "Completed since the last stand-up", "Planned until the next stand-up",
                  "Blockers", "Planner task IDs"],
            [["Ramachandra TejSrikar Reddy", "", "", "", ""], ["Aryan Sinha", "", "", "", ""]],
            [3.5, 4.5, 4.5, 2.5, 2], size=10)
    W.para(doc, "Decisions and follow-ups: ______________________________________________________________")
    W.para(doc, "Supervisor informed (date, how): ________________________________________________")
    return W.save(doc, OUT / "03_Daily_Scrum_Template.docx")


# ---------------------------------------------------------------- 4: architecture

def architecture() -> Path:
    figs = diagrams.all_diagrams(OUT / "figures")
    doc = W.new("Architecture Document (HLD and LLD)")
    W.heading(doc, "1. Architecture chosen")
    W.para(doc, "**Style: a layered, file-based offline pipeline feeding a local single-user web application (monolith).** Each layer "
                "reads files written by the layer before it and writes its own, so any stage can be rerun and checked alone.")
    W.bullets(doc, [
        "**Why not a database or a server?** The data are gridded satellite fields (netCDF) and small tables. Files are the natural "
        "store, need no administration, and keep the work reproducible on a laptop.",
        "**Why a local web app?** The Review I demo must run without a network or accounts. Streamlit gives an interactive browser "
        "interface from Python alone.",
        "**Rules as inputs.** One configuration file (config/picopast.yaml) and dated pre-registrations in docs/ fix regions, "
        "thresholds and tests before any analysis runs.",
        "**One story, checked by code.** The story module reads the result files and stops when a result no longer supports a step. "
        "Reports, article, deck and panel answers take their numbers from it."])
    W.heading(doc, "2. High-level design (HLD)")
    W.figure(doc, figs["hld"], "Figure 1. High-level design. Shape and fill give the kind of component; solid arrows are data flow; the "
                               "dashed arrow is rules and configuration.")
    W.table(doc, ["Layer", "Responsibility", "Main inputs", "Main outputs"], [
        ["Ingest", "Downloads only the study box from open archives, with retries; logins stay in the member's home folder",
         "NASA OB.DAAC, NOAA PSL, IBTrACS, Copernicus Marine, Argo GDAC", "data/raw"],
        ["The record", "Estimates three groups from PACE, checks them against ship counts, carries the group that passes back to 2012",
         "PACE and VIIRS files, ship counts", "reconstruction/snpp/8D, cells_peuk_no_sst_snpp.nc"],
        ["Checks of the record", "Confusion matrices; newer ship counts; more satellites; another sea; other settings",
         "The record, ship counts, MODIS-Aqua, OC-CCI, South China Sea files",
         "confusion.json, ship_checks_new.json, other_seas.json, second_record.json"],
        ["Hospitable water", "What heatwaves take, what cyclones give back, the balance, and the reach of both since 1982",
         "The record, OISST heatwaves, IBTrACS", "comparison.json, reach_history.json, zone_maps.nc"],
        ["Forecast", "Hospitable water for the next 8 days and for days 9 to 16, scored once against simple rules; and forecasts written "
         "down before their days", "The record, ARMOR3D water column, storms; NOAA-20's newest files",
         "forecast.json, forecast_maps_h1.nc, forecast_maps_h2.nc, results/forecasts"],
        ["Energy stress", "Demand, supply and squeeze; pre-registered storm tests; a gated prediction", "SST, chlorophyll-a, POC, storms",
         "cube.nc, storms_results.json, model_results.json"],
        ["Story and documents", "Checks that the results support each step of the story, then writes every document",
         "All result files", "docs/storyline.md, README.md, docs/review1"],
        ["App data", "Small files for the laptop, one folder per view", "Results", "data/products"],
        ["App", "Four views in the browser: Hospitable water, The coming days, Storm Explorer, Picophytoplankton records", "App data", "screens"],
    ], [2.6, 6.2, 4.1, 4.1], size=9)
    W.heading(doc, "3. Low-level design (LLD)")
    W.figure(doc, figs["lld"], "Figure 2. Low-level design: Python modules with their main functions (light grey), the files between them "
                               "(dark grey), reports (dashed) and the user interface (thick border). Arrows show data flow.")
    W.heading(doc, "3.1 Key functions", 2)
    W.table(doc, ["Module", "Function", "What it does"], [
        ["fallback, fallback_run", "spearman_bootstrap, decision", "Rank agreement with ship counts, resampling whole cruises; which "
                                                                  "groups may be used"],
        ["climate", "sst_free_maps, score_sst_free", "The picoeukaryote record without sea temperature; its score on held-back places and "
                                                    "months"],
        ["confusion", "tally, scores, draws", "Confusion matrix of every yes-or-no result, with intervals that redraw blocks"],
        ["ship_checks, tara_check, scs_check", "record_2015_2019, bay_2025, gate; colour_models, score",
         "The record against counts of 2015-2019; daily PACE maps against counts of 2025-2026; the colour rule in the Pacific and the South China Sea"],
        ["second_record", "year_of, steadiness, judge, story_tests", "A second record with more satellites: steady or not, and the story's tests on it"],
        ["new_inputs, model_settings", "compare, passes; ranking, final_test", "Added satellites and other settings, under rules fixed beforehand"],
        ["other_seas", "estimates, score", "Each sea teaches the others; the South China Sea as a sea never seen"],
        ["zone_hd, zone_maps", "build, Page", "The index and the zone at 4.6 km, and the maps of single events"],
        ["habitat", "load_record, thresholds, zone", "The index on the full 8-day calendar; hospitable or not; difference from normal"],
        ["habitat_compare", "q1, storm_minus_free, balance", "The four tests; loss, gain and the share given back, resampling whole years"],
        ["habitat_history", "heatwave_reach, cyclone_reach, blocks", "Share of the sea each reaches, 1982 to 2026"],
        ["habitat_forecast", "rows, run_lead, gates", "Predictors without the future; training, scoring and the two gates"],
        ["forecast_now", "stand_in, after_study, issue, score_issues", "Whether NOAA-20 can stand in; the months after the record; a forecast stored "
                                                                         "once; its score"],
        ["stress", "build_cube, squeeze, classify", "Five variables at 0.25 degree; Q = ln D - ln S; four regimes"],
        ["stress_storms", "build, analyse", "Values before and after each storm point; tests H1-S, H2a, H2b and H3 with Holm"],
        ["stress_model", "temporal, gate", "Held-out validation and the pre-registered gate"],
        ["story", "facts, steps, check", "Every number of the story as text; stops with an error when a step is no longer supported"],
        ["review1.evidence", "facts", "The story's numbers plus the details a panel asks for"],
        ["review1.slides", "Deck, check", "Measures text before placing it; refuses a slide on which something does not fit"],
        ["explorer.zone_data, storm_data, coming_data", "build, ZoneData, StormData, Forecasts", "Write and serve the app's files"],
        ["explorer.home", "-", "One entry point, four views"],
    ], [4.0, 4.6, 8.4], size=9)
    W.heading(doc, "3.2 Data structures", 2)
    W.table(doc, ["File", "Structure", "Grows with"], [
        ["cells_peuk_no_sst_snpp.nc", "peuk (time 674, lat 100, lon 200), in standard deviations", "8-day periods"],
        ["comparison.json", "tests, balance, placebo, sensitivity runs, each as estimate and interval", "-"],
        ["forecast_maps_h1.nc", "probability, observed (time 310, lat 100, lon 200)", "test periods"],
        ["stress/cube.nc", "sst, chl, poc, kd, par (period 674, lat 100, lon 200)", "8-day periods"],
        ["stress/points.parquet", "one row per storm point: traits, values before and after, regimes, control", "storm points"],
        ["zone_explorer/zones.nc", "forecasts, observed, heatwave, cyclone, before, index (time 310, lat 80, lon 200)", "periods since 2020"],
        ["storm_explorer/fields.nc", "anomaly (storm 83, phase 3, var 6, y 49, x 49)", "storms"],
        ["results/forecasts/forecast_from_*.nc", "chance, season, stays (lead 2, lat 100, lon 200), with the date it was made", "one file per forecast"],
    ], [4.8, 9.2, 3.0], size=9)
    W.heading(doc, "3.3 Interaction", 2)
    W.figure(doc, figs["sequence"], "Figure 3. Sequence diagram of the Hospitable water view. Solid arrows are requests, dashed arrows are "
                                    "responses, dotted lines are lifelines.")
    W.heading(doc, "4. Design decisions and constraints")
    W.bullets(doc, [
        "No leakage: everything fitted is fitted on 2012-2019 data, on PACE-era training parts, or on training storms only.",
        "No credentials in the repository. Downloads need each member's own NASA Earthdata or Copernicus Marine login.",
        "The app reads only small prepared files, so it starts quickly and needs no network.",
        "A made-up demo set exists, so the app and its tests run without real data; the app then says DEMO MODE.",
        "Copernicus does not keep its past forecasts, so a scheduled job on one laptop saves new ones for Sprint 2. Days when the laptop is "
        "off are missed."])
    return W.save(doc, OUT / "04_Architecture_Document.docx")


# ---------------------------------------------------------------- 5: functional document

def functional(N: dict) -> Path:
    doc = W.new("Functional Document")
    W.heading(doc, "1. Introduction")
    W.para(doc, f"{story.SETTING} **{story.QUESTION}** The product answers this question for 0-25 N, 50-100 E and 2012-2026, from open "
                "satellite and ocean data. It is a reproducible analysis pipeline with an app in which the answer can be checked on any "
                "8 days since 2020 and on any cyclone.")
    W.heading(doc, "2. Product goal")
    W.para(doc, "Show, with tests fixed in advance and honest intervals, how much hospitable water marine heatwaves take from "
                "phytoplankton, how much cyclones give back, and whether poor water can be seen coming.")
    W.heading(doc, "3. Demography (users)")
    W.table(doc, ["User", "Needs", "Skill"], [
        ["Review panel and guide", "See the answer quickly, and judge whether it can be trusted", "Domain-general"],
        ["Ocean scientist", "Look at one period or one storm: phytoplankton, heat, energy stress", "Domain expert"],
        ["Project team (developer)", "Rerun the pipeline and write every report again", "Python"]], [4, 9, 4])
    W.heading(doc, "4. Business processes")
    W.bullets(doc, ["Write the rules (dated file, committed), run the analysis, write the report, update the headline table and the story, "
                    "build the app's data, show it.",
                    "A failed gate gives a report that says so. Nothing is tuned after the results are seen; later checks are marked "
                    "post-hoc.",
                    "If a result stops supporting the story, the documents cannot be written until the story is changed."], numbered=True)
    W.heading(doc, "5. Features: functional requirements traced to user stories")
    W.table(doc, ["ID", "Functional requirement", "User stories"], [list(r) for r in C.FRS], [1.4, 13, 2.6])
    W.heading(doc, "6. Non-functional requirements traced to user stories")
    W.table(doc, ["ID", "Category", "Requirement", "How it is checked", "Stories"], [list(r) for r in C.NFRS],
            [1.4, 2.6, 6.5, 4.5, 2])
    W.heading(doc, "7. Authorization matrix")
    W.para(doc, "The app is a local single-user application with no login. Capabilities by role:")
    W.table(doc, ["Capability", "Developer", "Reviewer / viewer", "Guide"], [list(r) for r in C.ROLES_MATRIX], [8, 3, 3, 3])
    W.heading(doc, "8. Assumptions")
    W.bullets(doc, [
        "The archives of NASA, NOAA, IBTrACS, Copernicus Marine and Argo stay open; no data are requested from authors.",
        f"The phytoplankton record is a relative index of one group. It passed a check against ship counts of 1993-2005, {N['ship_arabian']} "
        f"of {N['ship_stations']} stations in the Arabian Sea. {story.newer_ships(N)} {story.other_counts(N)} It is not a cell count.",
        "Energy stress is a hypothesis about ecosystems. No animals are measured.",
        "Results are associations, not causes.",
        f"The title is the {TITLE_STATUS}; the registered title is: {REGISTERED_TITLE}."])
    return W.save(doc, OUT / "05_Functional_Document.docx")


# ---------------------------------------------------------------- 12: sustainability

def carbon_rows(log: dict) -> list[list[str]]:
    """The logged run in words, with units a reader can picture."""
    wh, grams = float(log["energy_kWh"]) * 1000, float(log["emissions_kgCO2eq"]) * 1000
    computer = {"Darwin arm64": "Mac with Apple silicon"}.get(log["machine"], log["machine"])
    return [["Tool", log["tool"]], ["Date", log["date"]], ["What was run", log["workload"]], ["Computer", computer],
            ["Duration", f"{float(log['duration_s']):.0f} seconds"], ["Energy", f"{wh:.2f} Wh"],
            ["Emissions", f"{grams:.2f} g CO2 equivalent"], ["Electricity grid", log["grid"].split(" (")[0]],
            ["Limit", log["method note"]]]


def goals(N: dict) -> list[list[str]]:
    """The Sustainable Development Goals named at Review 0, with what the work adds today and the limit of each claim."""
    return [["14.a (primary)", "More scientific knowledge of the ocean",
             "A record of one phytoplankton group for the North Indian Ocean since 2012, with the ship counts that support it and "
             "those that do not, and its rules, failures and limits written down", "Knowledge, not protection of the sea"],
            ["13.3 (primary)", "Awareness of climate change and capacity to respond",
             f"Heatwaves now reach about {N['times']} times as much of these waters as cyclones do, and cyclones give back about "
             f"{N['back']} of the hospitable water that heatwaves take", "Associations, not projections or attribution"],
            ["9.5 (supporting)", "Scientific research and technological capability",
             "A pipeline that can be run again, with automated tests and an app that needs no network",
             "Research software, not an operational service"],
            ["14.2 (supporting)", "Managing marine ecosystems",
             f"A forecast of hospitable water that is right for {N['right1']} of the sea for the next 8 days and {N['right2']} for days 9 to 16",
             "Evidence only: management rests with agencies, and nobody should plan fishing with it"]]


def sustainability(N: dict) -> Path:
    log = _json(Path("data/interim/review1/carbon_log.json"))
    doc = W.new("Sustainability Set-up: Carbon Measurement")
    W.para(doc, "**Tool: to be confirmed by the team.** The Review 0 documents in the repository do not record which carbon tool was "
                "chosen. If it was not CodeCarbon, repeat the logged run with the chosen tool.")
    if log:
        W.para(doc, "One run of all automated tests was logged with CodeCarbon (open source):")
        W.table(doc, ["Item", "Value"], carbon_rows(log), [5, 12])
    else:
        W.para(doc, "No test run logged yet: run `picopast carbon-test`.")
    W.para(doc, "The baseline measurement (full pipeline run) is due at Review II.")
    W.heading(doc, "Sustainable Development Goals named at Review 0")
    W.table(doc, ["Target", "What it asks for", "What the work adds today", "Limit of the claim"], goals(N), [2.4, 3.9, 6.6, 4.1])
    return W.save(doc, OUT / "12_Sustainability_Setup.docx")


def build_static(N: dict) -> list[Path]:
    out = []
    out += product_backlog()
    out += sprint_backlog()
    out.append(daily_scrum_template())
    out.append(architecture())
    out.append(functional(N))
    out.append(sustainability(N))
    return out


def main(capture: bool = True) -> list[Path]:
    from picopast.review1 import evidence, results_docs

    N = evidence.facts()                                        # stop here, before writing anything, if a result is missing
    paths = build_static(N) + results_docs.build(capture=capture)
    problems = {p.name: W.check_black(p) for p in paths if p.suffix == ".docx"}
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        raise RuntimeError(f"style problems: {bad}")
    (OUT / "README.md").write_text(
        f"# Review I documents\n\nGenerated {date.today().isoformat()} by `picopast review-docs` from the result files. "
        f"Title: {PROJECT_TITLE} ({TITLE_STATUS}).\n\nDo not edit the files here and then run the command again: it writes them "
        "anew. What only the team can fill in (Planner board, Scrum records, owners, retrospective) is listed at the top of "
        "[open_items.md](../open_items.md).\n\n" + "\n".join(f"- {n}" for n in sorted(p.name for p in paths)) + "\n")
    return paths
