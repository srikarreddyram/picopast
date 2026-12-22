"""Review I documents that depend on a real run: UI design (screenshots), MVP demo script, functional test cases
(from a pytest JUnit run), sprint retrospective draft, TRL declaration. The article, deck and panel questions are in
``article.py``.

Nothing here is typed in as a result: test outcomes come from the JUnit file, timings from the screenshot run.
"""

from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from picopast.review1 import content as C
from picopast.review1 import docx_util as W

OUT = Path("docs/review1")
FIG = OUT / "figures"
STORM_DATA = Path("data/products/storm_explorer")
FONT = "Times New Roman"


def commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


# ---------------------------------------------------------------- pytest JUnit

def run_tests(junit: Path) -> None:
    junit.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:warnings", f"--junitxml={junit}"], check=False)


def parse_junit(junit: Path) -> dict[str, dict]:
    """{"tests/test_x.py::test_y": {"status": "Pass"|"Fail"|"Skipped", "seconds": float, "message": str}}."""
    out = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        cls, name = case.get("classname", ""), case.get("name", "")
        parts = cls.split(".")
        mod = [p for p in parts if p.startswith("test_")]
        if not mod:
            continue
        i = parts.index(mod[0])
        node = "/".join(parts[: i + 1]) + ".py"
        node += "".join(f"::{p}" for p in parts[i + 1:]) + f"::{name}"
        status, msg = "Pass", ""
        for tag, label in (("failure", "Fail"), ("error", "Fail"), ("skipped", "Skipped")):
            el = case.find(tag)
            if el is not None:
                status, msg = label, (el.get("message") or "")[:300]
                break
        out[node] = {"status": status, "seconds": float(case.get("time", 0) or 0), "message": msg}
    return out


def resolve(node: str, results: dict[str, dict]) -> dict:
    """Outcome of an acceptance-criterion test node; a file or class node aggregates its tests."""
    hits = {k: v for k, v in results.items() if k == node or k.startswith(node + "::")}
    if not hits:
        return {"status": "Not run", "n": 0, "passed": 0, "seconds": 0.0, "message": "test not found in the run"}
    passed = sum(v["status"] == "Pass" for v in hits.values())
    failed = [k for k, v in hits.items() if v["status"] == "Fail"]
    return {"status": "Fail" if failed else ("Pass" if passed else "Skipped"), "n": len(hits), "passed": passed,
            "seconds": round(sum(v["seconds"] for v in hits.values()), 2),
            "message": "; ".join(f"{k}: {hits[k]['message']}" for k in failed)}


def test_cases(results: dict[str, dict], sprint: str = "Sprint 1") -> list[dict]:
    rows = []
    for sid, _epic, _role, want, _so, acs, _prio, _pts, spr, _status in C.STORIES:
        if spr != sprint:
            continue
        for ac, text, node in acs:
            if node == "-":
                continue
            r = resolve(node, results)
            ui = sid in {"US8", "US9", "US10", "US11", "US12", "US13", "US14"}
            steps = ["Open a terminal in the project folder with the virtual environment active.",
                     f"Run: python -m pytest {node}"]
            if ui:
                steps.append("Manual check: run `picopast serve` (or `picopast serve --demo`), open "
                             "http://localhost:8501 and repeat the action in the browser.")
            steps.append("Read the pytest result line.")
            actual = (f"{r['passed']} of {r['n']} automated test(s) passed in {r['seconds']} s."
                      if r["status"] == "Pass" else f"{r['status']}: {r['message'] or 'see log'}")
            rows.append({"feature": f"{sid}: {want[0].upper() + want[1:]}", "case": f"{ac}: {text}",
                         "steps": "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)),
                         "expected": f"{text}. The automated test passes.", "actual": actual, "status": r["status"],
                         "info": f"Test: {node}", "story": sid})
    return rows


def _xl_fonts(ws, header_row: int, title_cell: str):
    from openpyxl.styles import Alignment, Border, Font, Side

    thin = Side(style="thin", color="000000")
    for row in ws.iter_rows(min_row=header_row):
        for c in row:
            if c.value is None:
                continue
            c.font = Font(name=FONT, size=10, color="000000", bold=c.row == header_row)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws[title_cell].font = Font(name=FONT, size=14, bold=True, color="000000")
    ws[title_cell].alignment = Alignment(horizontal="center")


def functional_tests(results: dict[str, dict], run_date: str) -> tuple[Path, list[dict]]:
    """Functional Test Case Document in the SRM template layout (title D3:F3, header row 4, columns B-H)."""
    import openpyxl
    import openpyxl.styles

    rows = test_cases(results)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.merge_cells("D3:F3")
    ws["D3"] = "Functional Test Case Template"
    head = ["Feature", "Test Case", "Steps to execute test case", "Expected Output", "Actual Output", "Status",
            "More Information"]
    for j, h in enumerate(head):
        ws.cell(row=4, column=2 + j, value=h)
    for i, r in enumerate(rows, start=5):
        vals = [r["feature"], r["case"], r["steps"], r["expected"], r["actual"], r["status"],
                f"{r['info']}\nRun: {run_date}, commit {commit()}."]
        for j, v in enumerate(vals):
            ws.cell(row=i, column=2 + j, value=v)
    for col, w in zip("BCDEFGH", [26, 34, 46, 40, 34, 10, 40], strict=True):
        ws.column_dimensions[col].width = w
    n = len(rows) + 6
    ws.cell(row=n, column=2, value=(f"{sum(r['status'] == 'Pass' for r in rows)} of {len(rows)} Sprint 1 test "
                                    f"cases pass. Generated from a pytest JUnit run on {run_date}; the full suite "
                                    "is listed in the JUnit file."))
    _xl_fonts(ws, 4, "D3")
    ws.cell(row=n, column=2).border = openpyxl.styles.Border()
    p = OUT / "08_Functional_Test_Cases.xlsx"
    p.parent.mkdir(parents=True, exist_ok=True)
    wb.save(p)
    return p, rows


# ---------------------------------------------------------------- retrospective (draft)

RETRO = {
    "well": [
        "Every test was pre-registered in a dated, committed file before it ran; nothing was tuned after results.",
        "Failed gates were reported as failures (harmonisation, the bloom forecast) instead of being reworded.",
        "Automated tests cover each acceptance criterion; the whole suite runs offline in seconds.",
        "The Storm Explorer has a synthetic demo set, so the live demo does not depend on network or large data.",
    ],
    "poorly": [
        "Two Sprint 0 directions failed their gates, which cost time and forced a change of framing mid-sprint.",
        "Downloads of POC and Kd490 over a ~3 MB/s line took days and hit NASA server errors (HTTP 502).",
        "Cloud gaps remove many pre-monsoon and Arabian Sea storm points from the colour-based variables.",
        "The title changed mid-sprint and still awaits the guide's approval.",
        "Task owners and daily stand-ups were not recorded in MS Planner / OneNote as the sprint went on.",
    ],
    "ideas": [
        "Start long downloads at the start of a sprint, with retries, and check coverage before writing code.",
        "Write the null report together with the pre-registration, so a failed gate has a ready outcome.",
        "Use the Argo column model (v2) to check the mixing mechanism instead of adding more satellite tests.",
    ],
    "actions": [
        "Scrum Master records every stand-up in OneNote from the first day of Sprint 2.",
        "Product Owner assigns an owner to every Sprint 2 task in MS Planner at sprint planning.",
        "Pre-register US17 (Argo column model v2) before any code runs.",
        "Confirm the title with the guide in the 6-13 January window and apply it via PROJECT_TITLE.",
    ],
}


def retrospective() -> Path:
    """Sprint Retrospective in the SRM template layout (title C2:D2, header row 3, columns B-E). A DRAFT drawn from
    the commit history, for the team to edit in its retrospective meeting."""
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.merge_cells("C2:D2")
    ws["C2"] = "Sprint Retrospective"
    for j, h in enumerate(["What went well", "What went poorly", "What ideas do you have",
                           "How should we take action"]):
        ws.cell(row=3, column=2 + j, value=h)
    keys = ["well", "poorly", "ideas", "actions"]
    for j, k in enumerate(keys):
        ws.cell(row=4, column=2 + j, value="\n".join(f"- {s}" for s in RETRO[k]))
    ws.cell(row=4, column=6, value="Sprint 1")
    ws.cell(row=6, column=2, value=("DRAFT from the Sprint 1 commit history, for the team to edit and agree in the "
                                    "retrospective meeting. It is not a record of that meeting."))
    for col, w in zip("BCDEF", [48, 48, 48, 50, 12], strict=True):
        ws.column_dimensions[col].width = w
    _xl_fonts(ws, 3, "C2")
    p = OUT / "09_Sprint_Retrospective_DRAFT.xlsx"
    wb.save(p)
    return p


# ---------------------------------------------------------------- UI design

UI_MAP = [
    ("Sidebar: storm list (newest first), variable, Q10", "US8, US9", "Presentation layer reads products/"),
    ("Metrics row: date, peak wind, heatwave points, recovery days", "US8, US10", "storms_results / points"),
    ("Three phase maps: before, first and second 8-day period after, track drawn", "US9", "fields.nc"),
    ("Stress plane: demand vs supply anomaly with regional thresholds and regime counts", "US10", "points.parquet"),
    ("Model panel: observed vs held-out prediction vs persistence; SHAP at the peak-wind point", "US11",
     "loso_predictions"),
    ("Community table: picophytoplankton group changes with tier labels", "US12", "group changes"),
    ("View switch: Storm Explorer / Picophytoplankton records; DEMO MODE banner on synthetic data", "US13, US14",
     "home.py"),
]


def ui_design(shots: dict) -> Path:
    real = shots.get("real", False)
    doc = W.new("UI Design")
    W.para(doc, "The interface is a local Streamlit application started with `picopast serve`. It only reads files "
                "written by the pipeline (the presentation layer in the Architecture Document); it never downloads "
                "data or refits a model.")
    W.heading(doc, "1. Screens and the user stories they serve")
    W.table(doc, ["Screen element", "User stories", "Data it reads"], [list(r) for r in UI_MAP], [9, 2.6, 5.4])
    W.heading(doc, "2. Storm Explorer")
    note = ("real Sprint 1 output" if real else
            "the synthetic demo set (`picopast serve --demo`); the storms and values are made up")
    if shots.get("storm"):
        W.figure(doc, Path(shots["storm"]), f"Figure 1. Storm Explorer, captured from {note}.", width_cm=15)
    W.heading(doc, "3. Picophytoplankton records")
    if shots.get("records"):
        W.figure(doc, Path(shots["records"]), f"Figure 2. Picophytoplankton records view, captured from {note}.",
                 width_cm=15)
    W.heading(doc, "4. Design rules")
    W.bullets(doc, [
        "Every claim shown carries its tier label (for example EXPLORATORY for the cyanobacteria).",
        "Colour scales are diverging around zero for anomalies; regimes are also named in text, not by colour alone.",
        "Held-out predictions only: a storm is never shown with a prediction from a model that saw it.",
        f"Load time to the first map on the team laptop: {shots.get('load_seconds', 'not measured')} s.",
    ])
    return W.save(doc, OUT / "06_UI_Design.docx")


# ---------------------------------------------------------------- MVP demo script

def demo_script(storm: str | None) -> Path:
    doc = W.new("MVP Demonstration Script (about 5 minutes)")
    W.para(doc, "Run on the team laptop with no network. Start the app before the review: `picopast serve`. If the "
                "real data folder is missing, use `picopast serve --demo`, which shows a DEMO MODE banner.")
    steps = [
        ["1", "Open http://localhost:8501; the Storm Explorer view is shown.", "US13", "S6, S7"],
        ["2", f"Pick a storm in the sidebar{f' (suggested: {storm})' if storm else ''}; its track is drawn.", "US8",
         "S1"],
        ["3", "Switch the variable (SST, chlorophyll-a, POC, squeeze); the three phase maps update.", "US9", "S2"],
        ["4", "Show the stress plane: points before and after, thresholds, regime counts.", "US10", "S3"],
        ["5", "Show the held-out prediction and SHAP bars; state whether the WP4 gate passed.", "US11", "S4"],
        ["6", "Show the community table and its tier labels.", "US12", "S5"],
        ["7", "Switch to Picophytoplankton records; change group and month.", "US14", "AC1-AC6"],
        ["8", "In a terminal: `python -m pytest -q` (all tests pass offline).", "All", "-"],
    ]
    W.table(doc, ["Step", "Action and what the panel sees", "Story", "Test"], steps, [1.2, 11.5, 1.8, 2.5])
    W.heading(doc, "If something fails")
    W.bullets(doc, ["App does not start: run `picopast serve --demo` (no data needed).",
                    "Browser shows an old page: reload; the app keeps no state.",
                    "A question needs a number: open results/headline_table.md (every number comes from a script)."])
    return W.save(doc, OUT / "07_MVP_Demo_Script.docx")


# ---------------------------------------------------------------- TRL

def trl(rows: list[dict], n_suite: int, n_pass: int, shots: dict) -> Path:
    n_ok = sum(r["status"] == "Pass" for r in rows)
    claim = 3 if (n_ok == len(rows) and rows) else 2
    doc = W.new("Technology Readiness Level Declaration")
    W.para(doc, f"**Declared level: TRL {claim}** "
                f"({'Proof of Concept' if claim == 3 else 'Concept Formulation'}). A level is claimed only with the "
                "evidence for it and for every level below it.")
    W.table(doc, ["TRL", "What must be shown", "Our evidence", "Shown"], [
        ["1 Basic Research", "Literature survey; principles the product relies on",
         "docs/literature_survey.md (with the 22 December update and gap table)", "Yes"],
        ["2 Concept Formulation", "Vision, HLD and LLD, backlog with acceptance criteria, UI design, feasibility",
         "01 Product Backlog, 04 Architecture, 05 Functional Document, 06 UI Design; the pipeline runs on the full "
         "2012-2026 data", "Yes"],
        ["3 Proof of Concept", "Sprint 1 MVP on the team's own machine; functional test cases passing",
         f"07 MVP demo (load {shots.get('load_seconds', '-')} s); {n_ok} of {len(rows)} Sprint 1 test cases pass; "
         f"full suite {n_pass} of {n_suite}", "Yes" if claim == 3 else "No"],
        ["4 Lab Validation", "All modules integrated; integration tests", "Due at Review II", "No"],
    ], [3, 5, 7, 1.5])
    W.para(doc, "Environment: laboratory (the team's own laptop, real open satellite data plus a synthetic demo set, "
                "run and tested only by the team).")
    return W.save(doc, OUT / "10_TRL_Declaration.docx")


# ---------------------------------------------------------------- entry point

def build(capture: bool = True) -> list[Path]:
    from picopast.review1 import article, screens

    run_date = date.today().isoformat()
    junit = Path("data/interim/review1/junit.xml")
    run_tests(junit)
    results = parse_junit(junit)
    n_suite, n_pass = len(results), sum(v["status"] == "Pass" for v in results.values())
    xlsx, rows = functional_tests(results, run_date)
    real = (STORM_DATA / "meta.json").exists()
    shots: dict = {"real": real}
    if capture:
        try:
            shots.update(screens.capture(FIG, demo=not real))
        except Exception as e:  # noqa: BLE001 - screenshots are optional; say so in the document
            shots["error"] = str(e)
    paths = [xlsx, retrospective(), ui_design(shots), demo_script(None), trl(rows, n_suite, n_pass, shots)]
    paths += article.build({"tests": (n_pass, n_suite), "cases": (sum(r["status"] == "Pass" for r in rows),
                                                                    len(rows)), "shots": shots})
    return paths
