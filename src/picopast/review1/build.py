"""Build the Review I documents into docs/review1/ (``picopast review-docs``).

Numbers are read from result files written by the analysis scripts; nothing is typed in by hand. Scrum records are
templates: the team fills in the real daily entries in MS Planner / OneNote.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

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
    rows = []
    for sid, epic, role, want, so, acs, prio, pts, sprint, status in C.STORIES:
        rows.append([sid, epic, f"As {_a(role)} {role}, I want {want}, so that {so}.",
                     "\n".join(f"{a}: {t}" for a, t, _ in acs), prio, pts, sprint, status])
    W.table(doc, ["ID", "Epic", "User story", "Acceptance criteria", "Priority", "Points", "Sprint", "Status"], rows,
            [1.2, 2.3, 7.5, 9.5, 1.6, 1.3, 1.7, 1.5], size=8.5)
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
                subtitle="Committed Sprint 1 stories, their acceptance criteria and tasks. The Owner column is left "
                     "for the Scrum Master to assign in MS Planner; it is not filled in here.")
    rows, xrows = [], []
    for sid, _epic, role, want, _so, acs, _prio, _pts, sprint, status in C.STORIES:
        if sprint != "Sprint 1":
            continue
        for k, task in enumerate(C.TASKS.get(sid, ["(tasks to be listed)"]), start=1):
            rows.append([sid if k == 1 else "", f"{sid}.T{k}", task, "", status if status == "Done" else ""])
            xrows.append([sid, f"As {_a(role)} {role}, I want {want}.", "; ".join(a for a, _, _ in acs), f"{sid}.T{k}", task,
                          "", status])
    W.para(doc, "**Committed user stories** (acceptance criteria in the Product Backlog):")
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
    W.para(doc, "**Style: a layered, file-based offline pipeline feeding a local single-user web application "
                "(monolith).** Each layer reads files written by the layer before it and writes its own, so any "
                "stage can be rerun and checked alone.")
    W.bullets(doc, [
        "**Why not a database or a server?** The data are gridded satellite fields (netCDF) and small tables. Files "
        "are the natural store, need no administration, and keep the work reproducible on a laptop.",
        "**Why a local web app?** The Review I demo must run without network or accounts. Streamlit gives an "
        "interactive browser interface from Python alone.",
        "**Rules as inputs.** One configuration file (config/picopast.yaml) and dated pre-registrations in docs/ fix "
        "regions, thresholds and tests before any analysis runs."])
    W.heading(doc, "2. High-level design (HLD)")
    W.figure(doc, figs["hld"], "Figure 1. High-level design. Legend in the figure: shape and fill give the component "
                               "type; solid arrows are data flow; the dashed arrow is rules and configuration.")
    W.table(doc, ["Layer", "Responsibility", "Main inputs", "Main outputs"], [
        ["Ingest", "Box-only downloads from open archives, with retries; credentials stay in ~/.netrc",
         "NASA OB.DAAC, NOAA PSL, IBTrACS, Argo GDAC", "data/raw/*.nc"],
        ["Gridding and climatology", "4 km to 0.25 degree cells; 2012-2019 8-day slot climatology", "data/raw",
         "stress/cube.nc"],
        ["Stress index", "Demand, supply, squeeze; regional thresholds; regimes", "cube.nc",
         "index_results.json, maps.nc"],
        ["Storm analysis", "Pre-registered storm tests; cloud-bias check", "storm table, cube",
         "points.parquet, storms_results.json, cloud_bias.json"],
        ["Prediction", "Held-out model, gate, SHAP", "points.parquet", "model_results.json, loso_predictions.parquet"],
        ["Explorer data builder", "Compact files for the laptop", "results store", "data/products/storm_explorer"],
        ["Storm Explorer", "Interactive views in the browser", "explorer files", "screens"],
    ], [3, 6, 4, 4])
    W.heading(doc, "3. Low-level design (LLD)")
    W.figure(doc, figs["lld"], "Figure 2. Low-level design: Python modules and functions (light grey), the files "
                               "between them (dark grey), the user interface (thick border) and the reports "
                               "(dashed). Arrows show data flow.")
    W.heading(doc, "3.1 Key functions", 2)
    W.table(doc, ["Module", "Function", "What it does"], [
        ["stress", "build_cube", "Reads 8-day VIIRS files, masks the coast, reduces to 0.25 degree, adds OISST 8-day "
                                 "means"],
        ["stress", "climatology / anomalies", "Baseline-only slot climatology (s-1, s, s+1; >= 6 values)"],
        ["stress", "squeeze / classify", "Q = ln D - ln S; four regimes from regional thresholds"],
        ["stress", "disc_means / thresholds", "150 km disc means; per-region baseline percentiles"],
        ["stress_storms", "build", "Pre, post and recovery values per storm point; no-storm control years"],
        ["stress_storms", "analyse", "Confirmatory tests H1-S, H2a, H2b, H3 with storm bootstrap and Holm"],
        ["stress_model", "temporal / grouped / gate", "Held-out validation and the pre-registered gate"],
        ["cloud_bias", "relaxed_bloom / run", "Missingness by heatwave class; relaxed-window rerun"],
        ["explorer.storm_data", "build / StormData", "Builds and serves the Storm Explorer files"],
        ["explorer.home, storm_app", "-", "Streamlit views"],
    ], [3.5, 4, 9.5])
    W.heading(doc, "3.2 Data structures", 2)
    W.table(doc, ["File", "Structure", "Size driver"], [
        ["stress/cube.nc", "variables sst, chl, poc, kd, par; dims (period 674, lat 100, lon 200)", "8-day periods"],
        ["stress/points.parquet", "one row per storm point: traits, pre/post values, regimes, control",
         "storm points"],
        ["storm_explorer/fields.nc", "anomaly (storm, phase 3, var 6, y 49, x 49)", "storms"],
        ["storm_explorer/points.parquet", "points plus held-out predictions and SHAP", "storm points"],
        ["storm_explorer/meta.json", "source flag, thresholds, tiers, model gate", "-"],
    ], [4.5, 9, 3.5])
    W.heading(doc, "3.3 Interaction", 2)
    W.figure(doc, figs["sequence"], "Figure 3. Sequence diagram. Legend in the figure: solid arrows are requests, "
                                    "dashed arrows are responses, dotted lines are lifelines.")
    W.heading(doc, "4. Design decisions and constraints")
    W.bullets(doc, [
        "No leakage: everything fitted is fitted on 2012-2019 data or on training storms only.",
        "No credentials in the repository; downloads need a personal NASA Earthdata login.",
        "The Explorer reads only small prebuilt files, so it starts quickly and needs no network.",
        "A synthetic demo set exists so the app and its tests run without real data; the app labels it DEMO MODE.",
    ])
    return W.save(doc, OUT / "04_Architecture_Document.docx")


# ---------------------------------------------------------------- 5: functional document

def functional() -> Path:
    doc = W.new("Functional Document")
    W.heading(doc, "1. Introduction")
    W.para(doc, "The product is a reproducible analysis pipeline and an interactive Storm Explorer for cyclones, "
                "marine heatwaves and hypothesised ecosystem energy stress in the North Indian Ocean (0-25 N, "
                "50-100 E), 2012-2026, built only from open satellite and ocean data.")
    W.heading(doc, "2. Product goal")
    W.para(doc, "Show, with held-out tests and honest intervals, how cyclones and marine heatwaves change the balance "
                "between temperature-driven energy demand and phytoplankton supply, and whether the post-storm state "
                "can be predicted before the storm.")
    W.heading(doc, "3. Demography (users)")
    W.table(doc, ["User", "Needs", "Skill"], [
        ["Review panel and guide", "See results and judge their validity quickly", "Domain-general"],
        ["Ocean scientist", "Inspect a storm's ocean response and the stress state", "Domain expert"],
        ["Project team (developer)", "Rerun the pipeline and regenerate every report", "Python"]], [4, 9, 4])
    W.heading(doc, "4. Business processes")
    W.bullets(doc, ["Pre-register a test (dated file, committed) -> run the script -> generated report -> headline "
                    "table -> Explorer data -> live demo.",
                    "A failed gate produces a null report; nothing is tuned after seeing results."], numbered=True)
    W.heading(doc, "5. Features: functional requirements traced to user stories")
    W.table(doc, ["ID", "Functional requirement", "User stories"], [list(r) for r in C.FRS], [1.4, 13, 2.6])
    W.heading(doc, "6. Non-functional requirements traced to user stories")
    W.table(doc, ["ID", "Category", "Requirement", "How it is checked", "Stories"], [list(r) for r in C.NFRS],
            [1.4, 2.6, 6.5, 4.5, 2])
    W.heading(doc, "7. Authorization matrix")
    W.para(doc, "The Explorer is a local single-user application with no login. Capabilities by role:")
    W.table(doc, ["Capability", "Developer", "Reviewer / viewer", "Guide"], [list(r) for r in C.ROLES_MATRIX],
            [8, 3, 3, 3])
    W.heading(doc, "8. Assumptions")
    W.bullets(doc, [
        "NASA, NOAA, IBTrACS and Argo archives stay openly available; no data are requested from authors.",
        "The stress index is a hypothesis about ecosystem energy stress. No fauna data are measured or claimed.",
        "Results are associations, not causes.",
        f"The title is the {TITLE_STATUS}; the registered title is: {REGISTERED_TITLE}."])
    return W.save(doc, OUT / "05_Functional_Document.docx")


# ---------------------------------------------------------------- 12: sustainability

def sustainability() -> Path:
    log = _json(Path("data/interim/review1/carbon_log.json"))
    doc = W.new("Sustainability Set-up: Carbon Measurement")
    W.para(doc, "**Tool: to be confirmed by the team.** The Review 0 documents in the repository do not record which "
                "carbon tool was chosen. If it was not CodeCarbon, rerun the logged test with the chosen tool.")
    if log:
        W.para(doc, "One test run was logged with CodeCarbon (open source) while the tool is being confirmed:")
        W.table(doc, ["Item", "Value"], [[k, str(v)] for k, v in log.items()], [6, 11])
    else:
        W.para(doc, "No test run logged yet: run `picopast carbon-test`.")
    W.para(doc, "The baseline measurement (full pipeline run) is due at Review II.")
    return W.save(doc, OUT / "12_Sustainability_Setup.docx")


def build_static() -> list[Path]:
    out = []
    out += product_backlog()
    out += sprint_backlog()
    out.append(daily_scrum_template())
    out.append(architecture())
    out.append(functional())
    out.append(sustainability())
    return out


def main(capture: bool = True) -> list[Path]:
    from picopast.review1 import results_docs

    paths = build_static() + results_docs.build(capture=capture)
    problems = {p.name: W.check_black(p) for p in paths if p.suffix == ".docx"}
    bad = {k: v for k, v in problems.items() if v}
    if bad:
        raise RuntimeError(f"style problems: {bad}")
    (OUT / "README.md").write_text(
        f"# Review I documents\n\nGenerated {date.today().isoformat()} by `picopast review-docs` from the result files. "
        f"Title: {PROJECT_TITLE} ({TITLE_STATUS}).\n\n" + "\n".join(f"- {p.name}" for p in paths) + "\n")
    return paths
