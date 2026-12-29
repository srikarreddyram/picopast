"""Review I documents that depend on a real run: UI design (screenshots), MVP demo script, functional test cases
(from a pytest JUnit run), sprint retrospective draft, TRL declaration; and the entry point that also writes the article,
the deck and the panel answers from one set of checked facts.

Nothing here is typed in as a result: test outcomes come from the JUnit file, timings from the screenshot run, numbers from
``evidence.facts``.
"""

from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from picopast import story
from picopast.review1 import content as C
from picopast.review1 import docx_util as W

OUT = Path("docs/review1")
FIG = OUT / "figures"
APP_DATA = (Path("data/products/zone_explorer"), Path("data/products/storm_explorer"))
CARBON = Path("data/interim/review1/carbon_log.json")
JUNIT = Path("data/interim/review1/junit.xml")
FONT = "Times New Roman"
ON_SCREEN = {"US8", "US9", "US10", "US11", "US12", "US13", "US14", "US21"}          # stories a person can check in the browser


def commit() -> str:
    """The commit the tests ran on; it says so when the code has changed since."""
    def git(*args) -> str:
        return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        return git("rev-parse", "--short", "HEAD") + (" with later changes" if git("status", "--porcelain", "--", "src", "tests") else "")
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
    """Outcome of an acceptance-criterion test node; a file, a class or a parametrised test adds up all its cases."""
    hits = {k: v for k, v in results.items() if k == node or k.startswith((node + "::", node + "["))}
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
            steps = ["Open a terminal in the project folder with the virtual environment active.",
                     f"Run: python -m pytest {node}"]
            if sid in ON_SCREEN:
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
        "Every test had its pass mark written down in a dated, committed file before it ran.",
        "Failed gates were reported as failures: matching the satellites, the 1-3 month forecast, the stress prediction, and "
        "the ocean state in the new forecast.",
        "One story now runs through every document, and the documents cannot be built when a result stops supporting it.",
        "Automated tests cover every acceptance criterion and run without a network.",
        "The app has a made-up demo set, so the live demo does not depend on a network or on large files.",
    ],
    "poorly": [
        "Three directions failed their gates before the story became clear. That cost time and changed the question mid-sprint.",
        "The backlog fell behind the work: sixteen stories (US19 to US30 and US32 to US35) were written only from 27 to 29 December.",
        "Task owners and daily stand-ups were not recorded in MS Planner / OneNote as the sprint went on.",
        "Downloads over a slow line took days and met server errors.",
        "Clouds hide many storms, most of all over heatwave water and in the Arabian Sea.",
        "The title changed mid-sprint and still awaits the guide's decision.",
    ],
    "ideas": [
        "Write the question and the story first, then choose the methods.",
        "Start long downloads on day one of a sprint, and check what the data cover before writing code.",
        "Use the Argo column model to test the mixing itself, instead of adding more satellite tests.",
        "Let someone outside the team try the app before Review II.",
    ],
    "actions": [
        "Scrum Master records every stand-up in OneNote from the first day of Sprint 2.",
        "Product Owner gives every Sprint 2 task an owner in MS Planner at sprint planning, and adds a story before work starts.",
        "Write the rules for US17, US18 and US24 before any of their code runs.",
        "Settle the title with the guide in the 6-13 January window; it is then changed in one place.",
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

UI_MAP = {
    "Hospitable water (the opening view)": [
        ("The question, the answer, and five numbers for the chosen 8 days", "US21", "zones.nc, meta.json"),
        ("Two linked maps: the forecast, and what the satellite then saw. Dots mark heatwaves; outlines and tracks mark cyclones",
         "US20, US21", "zones.nc, tracks.parquet"),
        ("\"These 8 days\": hospitable water against normal in cyclone, heatwave and other water; cyclone water also as it was before "
         "the cyclone", "US21", "zones.nc"),
        ("\"All of 2012 to 2026\": strength, reach and balance, with intervals, as bars and as numbers", "US19, US21", "meta.json"),
        ("Sidebar: jump to a cyclone or a date, step 8 days, choose the forecast's lead and what the second map shows", "US21",
         "zones.nc, tracks.parquet")],
    "The coming days": [
        ("The share of each sea expected to be hospitable, the date the forecast was written down, and its score once the days are over", "US31",
         "results/forecasts"),
        ("Two linked maps: the forecast, and what is normal for these days, how far the forecast is from it, or what a deep network says about the same days; once "
         "the days are over, what the satellite saw and where the forecast was wrong", "US31, US33", "forecast_from_*.nc, seen.nc, network/"),
        ("How often the forecast was right in every 8-day period, against the season and the deep network: practice periods, and the 20 live ones as they come",
         "US31, US33", "scores.json, network/scores.json"),
        ("A table of every forecast so far", "US31", "scores.json")],
    "Storm Explorer": [
        ("Sidebar: storm list (newest first), variable, Q10", "US8, US9", "points.parquet"),
        ("Numbers: peak wind, speed, points over a heatwave, change in squeeze, recovery time", "US8, US10", "points.parquet"),
        ("Three maps: before the storm, and the first and second 8-day period after it, with the track", "US8, US9", "fields.nc, tracks.parquet"),
        ("Demand against supply for each storm point, before and after, with the regional thresholds", "US10", "points.parquet"),
        ("Observed against the held-out prediction, with its explanation (SHAP)", "US11", "points.parquet"),
        ("Changes in the three phytoplankton groups, with their labels", "US12", "points.parquet")],
    "Picophytoplankton records": [
        ("Maps of each group by month since 2012, with intervals and labels; storms before and after", "US14", "explorer.nc, storms.parquet, shap.json")],
    "All views": [
        ("View switch in the sidebar; a DEMO MODE banner whenever the data are made up", "US13", "home.py")],
}


def ui_design(shots: dict) -> Path:
    real = shots.get("real", False)
    doc = W.new("UI Design")
    W.para(doc, "The interface is a local web application started with `picopast serve`. It has four views: the whole sea, the coming days, one "
                "storm, and the record itself. It only reads files written by the pipeline (see the Architecture Document); it never "
                "downloads data or refits a model.")
    W.heading(doc, "1. What is on the screen, and the user stories it serves")
    rows = [[view if k == 0 else "", *r] for view, parts in UI_MAP.items() for k, r in enumerate(parts)]
    W.table(doc, ["View", "Screen element", "User stories", "Data it reads"], rows, [3.2, 8.3, 2.3, 3.2])
    note = "real Sprint 1 output" if real else "the made-up demo set (`picopast serve --demo`); its storms and values are not results"
    pictures = [("zone", "Hospitable water", "The opening view. It asks the project's question, gives the answer, and lets the user check "
                 "it on any 8 days since 2020."),
                ("coming", "The coming days", "The newest forecast, written down before its days. Earlier ones stay in the list with their scores."),
                ("storm", "Storm Explorer", "One cyclone, before and after: the sea around its track and the energy stress at each of its "
                 "points."),
                ("records", "Picophytoplankton records", "The satellite record behind the other views, for three groups.")]
    for k, (key, name, what) in enumerate(pictures, 1):
        W.heading(doc, f"{k + 1}. {name}")
        W.para(doc, what).paragraph_format.keep_with_next = True
        if shots.get(key):
            W.figure(doc, Path(shots[key]), f"Figure {k}. {name}, captured from {note}.", width_cm=16)
        else:
            W.para(doc, "No screenshot was taken in this run.")
    W.heading(doc, f"{len(pictures) + 2}. Design rules")
    W.bullets(doc, [
        "**One colour, one meaning.** Orange is what heatwaves take, blue is what cyclones give. The app, the deck and the reports agree.",
        "**Never by colour alone.** Values are written on the bars, heatwave water has dots, cyclone water has an outline.",
        "**White means no view.** Water under cloud is left white and never filled in.",
        "**Every claim carries its label,** for example EXPLORATORY for *Synechococcus* and *Prochlorococcus*.",
        "**Held-out predictions only.** No forecast or prediction is shown from a model that saw that period or that storm.",
        "**Fast enough to talk over.** " + (f"The first maps appear after {shots['load_seconds']} s on the team laptop."
                                          if shots.get("load_seconds") else "The loading time was not measured in this run.")])
    return W.save(doc, OUT / "06_UI_Design.docx")


# ---------------------------------------------------------------- MVP demo script

def demo_script(N: dict, examples: list[dict]) -> Path:
    e = examples[0] if examples else None
    name = e["name"] if e else "a cyclone"
    doc = W.new("MVP Demonstration Script (about 5 minutes)")
    W.para(doc, "Run on the team laptop, with no network. Start the app before the review with `picopast serve` and leave it on the first "
                "view. Say the sentences in your own words.")
    steps = [
        ["1", "Show the first view, Hospitable water.", f"\"The question is on the screen. {story.QUESTION}\"", "US21"],
        ["2", f"In \"Jump to the days after a cyclone\", choose {name}.",
         "\"Left is our forecast, made the day before. Right is what the satellite then saw. Blue is hospitable water, white is cloud. "
         "The black line is the cyclone.\"", "US20, US21"],
        ["3", "Point at the bar \"After a cyclone\" and the open circle.",
         (f"\"This is the water it crossed, {e['span']}. The circle is the same water before: {e['before']} points against normal. "
          f"Now: {e['after']}.\"" if e else "\"The open circle is the same water before the cyclone; the bar is the water now.\""), "US21"],
        ["4", "Point at \"All of 2012 to 2026\".",
         f"\"One cyclone is an example. Over all years heatwaves reach about {N['times']} times as much water, so cyclones give back about "
         f"{N['back']} of what heatwaves take.\"", "US19"],
        ["5", "Click \"8 days on\" two or three times.", "\"You can watch how long it lasts.\"", "US21"],
        ["6", "Switch to The coming days and point at the date.", (f"\"This forecast is for {N['live']['days']}. We wrote it down on {N['live']['made']}, and "
         "we never change it. The score appears here when the satellite has seen the days.\"" if N["live"]["days"] else
         "\"Every forecast is stored with its date and scored later.\""), "US31"],
        ["7", f"Switch to Storm Explorer and choose {name}. Change the variable from sea temperature to the squeeze.",
         "\"The same cyclone, close up. The water was warm before and is cooler after, and energy stress falls.\" Check on the screen "
         "that it does before you say it.", "US8, US9, US10"],
        ["8", "Point at the model panel.", "\"This model failed its test on new storms. We show it, and we say so.\"", "US11"],
        ["9", "Switch to Picophytoplankton records and change the group.", "\"Only the picoeukaryotes passed our check against ship counts, most of them from "
         "the Arabian Sea. The other two are marked EXPLORATORY.\"", "US12, US14"],
        ["10", "Go back to Hospitable water.", "\"Name a cyclone or a date since 2020, and we will look at it together.\"", "US21"]]
    W.table(doc, ["Step", "Do", "Say", "Story"], steps, [1.1, 5.2, 8.7, 2.0])
    if len(examples) > 1:
        W.para(doc, "Other cyclones that are well seen, if the panel wants one more: " + "; ".join(
            f"{x['name']} ({x['span']}): {x['before']} to {x['after']} points" for x in examples[1:]) + ". Single storms differ; some show no "
                                                                                                  "gain, and many are under cloud.")
    W.heading(doc, "If something fails")
    W.bullets(doc, ["The app does not start: run `picopast serve --demo`. It needs no data and shows DEMO MODE.",
                    "The browser shows an old page: reload it. The app keeps nothing.",
                    "Someone asks for a number: every number of the story, with its interval, is in docs/storyline.md."])
    return W.save(doc, OUT / "07_MVP_Demo_Script.docx")


# ---------------------------------------------------------------- TRL

def trl(N: dict, rows: list[dict], n_suite: int, n_pass: int, shots: dict) -> Path:
    n_ok = sum(r["status"] == "Pass" for r in rows)
    claim = 3 if (n_ok == len(rows) and rows) else 2
    doc = W.new("Technology Readiness Level Declaration")
    W.para(doc, f"**Declared level: TRL {claim}** "
                f"({'Proof of Concept' if claim == 3 else 'Concept Formulation'}). A level is claimed only with the "
                "evidence for it and for every level below it.")
    W.table(doc, ["TRL", "What must be shown", "Our evidence", "Shown"], [
        ["1 Basic Research", "Literature survey; principles the product relies on",
         "docs/literature_survey.md, with its gap table", "Yes"],
        ["2 Concept Formulation", "Vision, HLD and LLD, backlog with acceptance criteria, UI design, feasibility",
         "01 Product Backlog, 04 Architecture, 05 Functional Document, 06 UI Design; the pipeline runs on all data of 2012-2026",
         "Yes"],
        ["3 Proof of Concept", "Sprint 1 MVP on the team's own machine; functional test cases passing",
         f"07 MVP demo (first maps in {shots.get('load_seconds', '-')} s); {n_ok} of {len(rows)} Sprint 1 test cases pass; "
         f"{n_pass} of {n_suite} automated tests pass", "Yes" if claim == 3 else "No"],
        ["3, as named at Review 0", "The pipeline produces MOANA labels, pairs of PACE and VIIRS data, and a verdict of the trust gate for one "
         "region", f"All three exist, for the whole study box: docs/reports/rq2_information.md and trust_gate_fallback.md. Our MOANA code "
         f"matches NASA's own Atlantic file on {N['nasa_pixels']} pixels (typical difference {N['nasa_gap']} for the picoeukaryotes). "
         f"The verdict rests on {N['ship_arabian']} stations in the Arabian Sea and only {N['ship_bay']} at the edge of the Bay of Bengal. "
         f"{story.newer_ships(N)} {story.other_counts(N)}",
         "Yes"],
        ["4 Lab Validation", "All modules integrated; integration tests", "Due at Review II", "No"],
    ], [3, 5, 7, 1.5])
    W.para(doc, "Environment: laboratory (the team's own laptop, real open satellite data plus a synthetic demo set, "
                "run and tested only by the team).")
    return W.save(doc, OUT / "10_TRL_Declaration.docx")


# ---------------------------------------------------------------- entry point

def build(capture: bool = True) -> list[Path]:
    from picopast.review1 import article, deck, diagrams, evidence, figures, panel, screens, slides

    N = evidence.facts()                                        # first: nothing is written on results that no longer hold
    run_date = date.today().isoformat()
    run_tests(JUNIT)
    results = parse_junit(JUNIT)
    n_suite, n_pass = len(results), sum(v["status"] == "Pass" for v in results.values())
    xlsx, rows = functional_tests(results, run_date)
    real = all((d / "meta.json").exists() for d in APP_DATA)
    shots: dict = {"real": real}
    if capture:
        try:
            shots.update(screens.capture(FIG, demo=not real))
        except Exception as e:  # noqa: BLE001 - screenshots are optional; the documents say when one is missing
            shots["error"] = str(e)
            print(f"no screenshots: {e}")
    F, shown = {**figures.all_figures(FIG, N), **diagrams.all_diagrams(FIG)}, evidence.examples()
    extra = {"tests": (n_pass, n_suite), "rows": rows, "shots": shots,
             "carbon": json.loads(CARBON.read_text()) if CARBON.exists() else None}
    paths = [xlsx, retrospective(), ui_design(shots), demo_script(N, shown), trl(N, rows, n_suite, n_pass, shots),
             article.build(N, F, OUT / "11_Research_Article_Draft_IEEE.docx"),
             deck.build(N, F, extra, shown, OUT / "13_Review1_Presentation.pptx"),
             panel.build(N, extra, OUT / "14_Panel_Questions.docx")]
    bad = [f"{p.name}: {x}" for p in paths if p.suffix == ".pptx" for x in slides.check(p)]
    if bad:
        raise RuntimeError(f"deck style problems: {bad}")
    return paths
