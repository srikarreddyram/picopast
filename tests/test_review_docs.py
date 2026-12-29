"""Review I generators and the WP1 audit, on made-up results (no network, no real data)."""

from __future__ import annotations

import json
import re

import numpy as np
import openpyxl
import pandas as pd
import pytest
import xarray as xr

from picopast import story, stress_audit
from picopast.review1 import (
    article,
    build,
    carbon,
    deck,
    evidence,
    figures,
    panel,
    results_docs,
    slides,
)
from picopast.review1 import content as C
from picopast.review1 import docx_util as W

JUNIT = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest">
<testcase classname="tests.test_stress" name="test_index_algebra_and_q10" time="0.10"/>
<testcase classname="tests.test_stress" name="test_classify_regimes" time="0.05"><failure message="boom"/></testcase>
<testcase classname="tests.test_headline" name="test_a" time="0.01"/>
<testcase classname="tests.test_headline" name="test_b" time="0.02"><skipped message="no data"/></testcase>
<testcase classname="tests.test_meta.TestTitle" name="test_x" time="0.01"/>
<testcase classname="tests.test_story" name="test_stops[one-a]" time="0.01"/>
<testcase classname="tests.test_story" name="test_stops[two-b]" time="0.01"/>
</testsuite></testsuites>"""


@pytest.fixture
def junit(tmp_path):
    p = tmp_path / "j.xml"
    p.write_text(JUNIT)
    return results_docs.parse_junit(p)


def test_parse_junit_maps_nodes_and_status(junit):
    assert junit["tests/test_stress.py::test_index_algebra_and_q10"]["status"] == "Pass"
    assert junit["tests/test_stress.py::test_classify_regimes"]["status"] == "Fail"
    assert junit["tests/test_stress.py::test_classify_regimes"]["message"] == "boom"
    assert junit["tests/test_headline.py::test_b"]["status"] == "Skipped"
    assert "tests/test_meta.py::TestTitle::test_x" in junit


def test_resolve_aggregates_file_nodes(junit):
    r = results_docs.resolve("tests/test_headline.py", junit)
    assert (r["status"], r["n"], r["passed"]) == ("Pass", 2, 1)
    assert results_docs.resolve("tests/test_stress.py", junit)["status"] == "Fail"
    assert results_docs.resolve("tests/test_nothing.py", junit)["status"] == "Not run"
    r = results_docs.resolve("tests/test_story.py::test_stops", junit)      # a test with parameters: all its cases count
    assert (r["status"], r["n"], r["passed"]) == ("Pass", 2, 2)


def test_every_sprint1_criterion_becomes_a_test_case(junit):
    rows = results_docs.test_cases(junit)
    n = sum(1 for s in C.STORIES if s[8] == "Sprint 1" for a in s[5] if a[2] != "-")
    assert len(rows) == n
    by_case = {r["case"].split(":")[0]: r for r in rows}
    assert by_case["AC3.2"]["status"] == "Pass" and by_case["AC4.1"]["status"] == "Fail"
    assert by_case["AC3.1"]["status"] == "Not run"          # absent from this JUnit file: never reported as Pass
    assert "picopast serve" in by_case["S1"]["steps"]       # UI stories carry a manual step


def test_spreadsheets_follow_the_srm_templates(junit, tmp_path, monkeypatch):
    monkeypatch.setattr(results_docs, "OUT", tmp_path)
    p, rows = results_docs.functional_tests(junit, "2026-12-22")
    ws = openpyxl.load_workbook(p).active
    assert ws["D3"].value == "Functional Test Case Template" and "D3:F3" in ws.merged_cells
    assert [ws.cell(row=4, column=c).value for c in range(2, 9)] == [
        "Feature", "Test Case", "Steps to execute test case", "Expected Output", "Actual Output", "Status",
        "More Information"]
    assert ws.cell(row=5, column=7).value in {"Pass", "Fail", "Not run", "Skipped"}
    assert all(c.font.name == "Times New Roman" for r in ws.iter_rows(min_row=4) for c in r if c.value)
    ws = openpyxl.load_workbook(results_docs.retrospective()).active
    assert [ws.cell(row=3, column=c).value for c in range(2, 6)] == [
        "What went well", "What went poorly", "What ideas do you have", "How should we take action"]
    assert "DRAFT" in ws.cell(row=6, column=2).value


def test_trl_claims_3_only_when_all_cases_pass(junit, results_root, tmp_path, monkeypatch):
    from docx import Document

    monkeypatch.setattr(results_docs, "OUT", tmp_path)
    ok, N = [{"status": "Pass"}] * 3, evidence.facts(results_root)
    path = results_docs.trl(N, ok, 10, 10, {})
    text = "\n".join(p.text for p in Document(path).paragraphs)
    assert "TRL 3" in text and "1,234 pixels (typical difference 0.4%" in _text(path)             # the proofs named at Review 0
    text = "\n".join(p.text for p in Document(results_docs.trl(N, ok + [{"status": "Fail"}], 10, 9, {})).paragraphs)
    assert "TRL 2" in text and "TRL 3" not in text


def _cube():
    t = pd.date_range("2013-01-01", periods=8, freq="8D")
    rng = np.random.default_rng(0)
    data = {v: (("period", "lat", "lon"), rng.normal(size=(8, 3, 4)).astype("float32"))
            for v in stress_audit.VARS}
    ds = xr.Dataset(data, coords={"start": ("period", t), "end": ("period", t + pd.Timedelta(days=7))})
    ds["chl"][:4, 0, 0] = np.nan                            # half the periods cloudy in one cell
    ds["chl"][:, 2, 3] = np.nan                             # land
    return ds


def test_cube_coverage_counts_valid_ocean_cells():
    ds = _cube()
    ocean = np.isfinite(ds["chl"].values).any(axis=0)
    cov = stress_audit.cube_coverage(ds, ocean)
    assert ocean.sum() == 11
    assert cov["chl"].iloc[0] == pytest.approx(10 / 11) and cov["chl"].iloc[-1] == 1.0
    s = stress_audit.summarise_cube(cov)
    assert s["overall"]["sst"] == pytest.approx(1.0) and s["overall"]["chl"] < 1.0


def test_storm_coverage_by_group():
    n = 6
    d = pd.DataFrame({"sid": list("aabbcc"), "heatwave": [1, 1, 0, 0, np.nan, 0],
                      "season": ["pre-monsoon"] * 3 + ["post-monsoon"] * 3, "region": ["Bay of Bengal"] * n,
                      "a_s_post": [1, np.nan, 1, 1, 1, np.nan], "dQ_q2": [1, np.nan, 1, np.nan, 1, np.nan]})
    for v in stress_audit.VARS:
        d[f"a_{v}_pre"] = 1.0
    d.loc[0, "a_chl_pre"] = np.nan
    r = stress_audit.storm_coverage(d)
    assert r["all"]["points"] == 6 and r["all"]["storms"] == 3 and r["all"]["storms_with_dQ"] == 3
    assert r["heatwave"]["chl"] == 0.5 and r["normal"]["dQ"] == pytest.approx(1 / 3)
    assert r["pre-monsoon"]["points"] == 3


def test_carbon_summary_is_labelled_provisional():
    s = carbon.summarise({"energy_kWh": 1e-4, "emissions_kg": 7e-5}, 12.34, "2.8.3", "pytest")
    assert "provisional" in s["tool"] and s["duration_s"] == 12.3 and s["emissions_kgCO2eq"] == 7e-5


def test_carbon_run_interrupted_by_sleep_is_detected():
    assert carbon.slept(616.0, 12.0) and not carbon.slept(12.3, 12.1)


# ---------------------------------------------------------------- the story in every document

def _text(path) -> str:
    """All text of a Word file or a deck, with its tables and speaker notes."""
    if path.suffix == ".docx":
        from docx import Document

        d = Document(path)
        return "\n".join([p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])
    from pptx import Presentation

    out = []
    for s in Presentation(str(path)).slides:
        for sh in s.shapes:
            out += [sh.text_frame.text] if sh.has_text_frame else []
            out += [c.text for r in sh.table.rows for c in r.cells] if getattr(sh, "has_table", False) and sh.has_table else []
        out.append(s.notes_slide.notes_text_frame.text)
    return "\n".join(out)


SHAPES = {"balance": 3.78, "conditions": 3.52, "reach_history": 2.46, "forecast_example": 3.47, "forecast_skill": 2.91}  # width over height of the real pictures


@pytest.fixture
def workshop(results_root, tmp_path, monkeypatch):
    """The generators pointed at made-up results and at empty folders; pictures that need satellite files are blank."""
    from PIL import Image

    out, figs = tmp_path / "docs", tmp_path / "figs"
    figs.mkdir()

    def blank(path, *_, shape=2.7, **__):
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (400, round(400 / shape)), "white").save(path)
        return path
    for name, shape in SHAPES.items():
        blank(figs / f"habitat_{name}.png", shape=shape)
    for name, shape in {"confusion_main": 1.71, "other_seas": 2.38, "hd/zones_cyclone_bay_of_bengal": 1.64, "hd/south_china_sea": 1.64}.items():
        blank(figs / f"{name}.png", shape=shape)
    real = evidence.facts
    monkeypatch.setattr(evidence, "facts", lambda root=results_root: real(root))
    monkeypatch.setattr(evidence, "examples", lambda: [
        {"name": "Amphan", "span": "24 to 31 May 2020", "before": "−2", "after": "+54"},
        {"name": "Mocha", "span": "17 to 24 May 2023", "before": "0", "after": "+72"}])
    monkeypatch.setattr(figures, "cover", blank)
    monkeypatch.setattr(figures, "ruler", lambda path, *_, **__: blank(path, shape=5.3))
    monkeypatch.setattr(figures, "coming", lambda path, *_, **__: blank(path, shape=3.25))
    monkeypatch.setattr(article, "FIG", figs)
    monkeypatch.setattr(deck, "FIG", figs)
    monkeypatch.setattr(build, "OUT", out)
    monkeypatch.setattr(results_docs, "OUT", out)
    monkeypatch.setattr(results_docs, "FIG", out / "figures")
    monkeypatch.setattr(results_docs, "JUNIT", tmp_path / "junit.xml")
    monkeypatch.setattr(results_docs, "CARBON", tmp_path / "carbon_log.json")
    monkeypatch.setattr(results_docs, "run_tests", lambda path: path.write_text(JUNIT))
    return out


def test_the_documents_tell_one_story(workshop, results_root):
    paths = {p.name: p for p in build.main(capture=False)}
    assert len(paths) == 16 and all(p.exists() for p in paths.values())
    N = evidence.facts()
    texts = {n: _text(p) for n, p in paths.items() if p.suffix in (".docx", ".pptx")}
    told = [n for n in texts if n[:2] in ("07", "11", "13", "14")]             # the script, the article, the deck, the answers
    assert len(told) == 4
    for n in told:
        assert N["back"] in texts[n] or f"{N['back'].rstrip('%')} " in texts[n], n     # the same share given back
        assert "undo what" in texts[n] or "make up for" in texts[n], n                 # the same question
    for n in ("11_Research_Article_Draft_IEEE.docx", "14_Panel_Questions.docx"):
        assert story.answer(N) in texts[n] or N["back_ci"].strip("[]") in texts[n], n
    assert "limited evidence" in texts["11_Research_Article_Draft_IEEE.docx"]         # careful words on novelty
    assert all(a.answer in texts["13_Review1_Presentation.pptx"].replace("\u00a0", " ") for a in N["review0"])   # Review 0's questions
    for n in ("11_Research_Article_Draft_IEEE.docx", "13_Review1_Presentation.pptx", "14_Panel_Questions.docx"):
        assert "Arabian Sea" in texts[n] and N["back_bay_chl"] in texts[n], n                 # where the ruler was checked, and where not
    for n in ("07_MVP_Demo_Script.docx", "11_Research_Article_Draft_IEEE.docx", "13_Review1_Presentation.pptx", "14_Panel_Questions.docx"):
        assert "1 to 8 January 2027" in texts[n] and "28 December 2026" in texts[n], n                       # the forecast nobody could check yet
    assert "14.a" in texts["12_Sustainability_Setup.docx"] and N["back"] in texts["12_Sustainability_Setup.docx"]
    for n, t in texts.items():
        assert not re.search(r"first ever|for the first time ever|equally strong|\bnan\b|\bNone\b|\{N\[", t), n
    assert all(W.check_black(p) == [] for p in paths.values() if p.suffix == ".docx")
    assert slides.check(paths["13_Review1_Presentation.pptx"]) == []


def test_no_document_is_written_when_a_result_no_longer_holds(workshop, results_root):
    f = results_root / story.FILES["zone"][0]
    z = json.loads(f.read_text())
    z["main"]["Q1"] = {"estimate": 0.02, "lo": -0.03, "hi": 0.07, "p": 0.4}         # heatwaves no longer take anything
    f.write_text(json.dumps(z))
    with pytest.raises(story.StoryError):
        build.main(capture=False)
    assert not workshop.exists()


def test_evidence_reads_the_files_and_names_what_is_missing(results_root):
    N = evidence.facts(results_root)
    assert (N["stations"], N["cruises"], N["periods"], N["stress_points"]) == (180, 12, 674, 896)
    assert N["record_months"] == {"better": "37%", "rho": "0.84", "side": "86%", "side_season": "79%"}
    assert (N["leans_colour"], N["leans_sst"]) == ("64%", "16%") and (N["nasa_pixels"], N["nasa_gap"]) == ("1,234", "0.4%")
    assert (N["lower1"], N["lower2"]) == ("30% [20–40%]", "30% [20–40%]")
    assert N["passed"] == 3 and [r["id"] for r in N["stress_tests"] if not r["passes"]] == ["H2b"]
    assert N["cloud"].startswith("−21") and N["gate_passed"] is False
    assert N["lost_km2"] == "164,000" and N["gained_km2"] == "33,000"               # 6e7 and 1.2e7 km² × days over a year
    (results_root / evidence.EXTRA["record"][0]).unlink()
    with pytest.raises(story.StoryError, match="picopast record-check"):
        evidence.facts(results_root)


def test_shares_the_rule_forbids_to_read_are_not_shown(results_root):
    rows = {r["label"]: r["ratio"] for r in evidence.facts(results_root)["counted"]}
    assert len(rows) == 17 and sum(v is None for v in rows.values()) == 3
    assert rows["Water within 75 km of the track"] is None and rows["Arabian Sea alone"] is None
    assert rows["Water within 300 km of the track"]["estimate"] == 0.3
    N = evidence.facts(results_root)
    assert (N["lowest"], N["highest"], N["readable"]) == ("10%", "33%", 14)     # the unreadable 7% and 8% do not count


def test_the_backup_slides_say_what_the_checks_found(results_root):
    N = evidence.facts(results_root)
    assert N["storm_map"] == {"name": "Amphan", "file": "zones_cyclone_bay_of_bengal.png", "before": "1%", "after": "43%", "usual_before": "5%",
                              "usual_after": "3%", "compared": "60%"}
    assert N["matrices"]["ships"] == "70% [68–72%]" and N["matrices"]["stress"] == "94%" and N["matrices"]["stress_found"] == "0%"
    s = N["seas"]
    assert (s["away"], s["right"], s["season"], s["holds"], s["taught_there"]) == ("South China Sea", "75% [73–77%]", "70%", True, "85%")
    assert (s["pairs"], s["pairs_hold"], s["map_days"], s["map_right"]) == (6, 6, "17 to 24 May 2026", "87%")
    f = results_root / story.RULER["elsewhere"][0]
    d = json.loads(f.read_text())
    d["scores"]["as it is"]["South China Sea"]["carries_over"] = d["scores"]["colour, Arabian Sea"]["Bay of Bengal"]["carries_over"] = False
    s = evidence.seas(d)
    assert not s["holds"] and s["pairs_hold"] == 5
    (results_root / evidence.EXTRA["matrices"][0]).unlink()
    with pytest.raises(story.StoryError, match="picopast confusion"):
        evidence.facts(results_root)


def test_the_slide_on_six_oceans_needs_the_results_of_the_paper(results_root, tmp_path, monkeypatch):
    from PIL import Image

    from picopast.two_extremes import run, stage, world

    assert evidence.facts(results_root)["six"] is None                          # nothing there: no slide, no error
    side = {"estimate": 2.0, "lo": 1.0, "hi": 3.0}

    def balance(share, lo, hi, gain=side):
        return {"loss": side, "gain": gain, "share": {"estimate": share, "lo": lo, "hi": hi}}
    shares = {"North Indian": (0.25, 0.1, 0.5), "South Indian": (0.8, 0.4, 1.3), "Western Pacific": (0.6, 0.3, 0.9), "North Atlantic": (0.2, 0.1, 0.4)}
    for kind in (run.RESULTS, run.AS_PLANNED):
        folder = results_root / "two_extremes" / kind.name
        folder.mkdir(parents=True)
        for n in world.BASINS:
            b = balance(*shares[n]) if n in shares else balance(0.1, -0.1, 0.3, {"estimate": 1.0, "lo": -1.0, "hi": 3.0})
            (folder / f"{stage.folder(n).name}.json").write_text(json.dumps({"chl": {"main": b, "beta": {"estimate": -0.05}}}))
        six = balance(0.3, 0.2, 0.5) | {k: balance(*v) for (k, _, _), v in zip(run.HALVES, ((0.6, 0.4, 1.0), (0.2, 0.1, 0.3)))}
        (folder / "all.json").write_text(json.dumps({"together": {"chl": six}, "verdicts": {"claim_stands": False, "not_below_one": ["a", "b", "c"]}}))
    N = evidence.facts(results_root)
    o = N["six"]
    assert (o["back"], o["least"], o["most"]) == ("30% [20–50%]", ("North Atlantic", "20% [10–40%]"), ("South Indian", "80% [40–130%]"))
    assert set(o["open"]) == {"South Indian", "South Pacific", "Eastern Pacific"}                        # reaches 100%, or cannot be read
    Image.new("RGB", (400, 393), "white").save(tmp_path / "fig3_balance.png")
    monkeypatch.setattr(deck, "PAPER", tmp_path)
    D = slides.Deck()
    D.section("Backup")
    deck.six_oceans(D, N)
    text = _text(D.save(tmp_path / "one.pptx"))
    assert "In three of the six, 100% cannot be ruled out" in text and "falls, because three of five oceans" in text and "No journal has seen it" in text
    assert "floats" not in text                                                                          # only once their results are there
    (results_root / "two_extremes" / "water").mkdir()
    for lo, said in ((-0.02, True), (0.005, False)):                                                     # the words are for no clear gain
        deep = {"beta": {"estimate": -0.015, "lo": -0.025, "hi": -0.003}, "cyclone_first_24_days": {"estimate": 0.01, "lo": lo, "hi": 0.03}}
        (results_root / "two_extremes" / "water" / "water.json").write_text(json.dumps({"six oceans": {"chl200": deep}}))
        D = slides.Deck()
        D.section("Backup")
        deck.six_oceans(D, evidence.facts(results_root))
        text = _text(D.save(tmp_path / "two.pptx"))
        assert ("floats see the loss down to 200 m, but no gain" in text) == said and ("−3.4% [−5.6, −0.7] in a heatwave" in text) == said


def test_the_abstract_keeps_the_limit_and_names_chlorophyll(results_root):
    N = evidence.facts(results_root)
    text = article.abstract(N)
    assert len(text.split()) <= 250                                              # IEEE
    assert "ranks counts from the Pacific (no better than chlorophyll) and the South China Sea (better than chlorophyll, except in deep water)" in text
    text = article.abstract(N | {"pacific_holds": False})
    assert "ranks counts from the South China Sea (better than chlorophyll, except in deep water), but does not rank counts from the Pacific" in text


def test_article_numbers_its_references_and_refuses_loose_ends():
    P = article.Paper()
    assert P.cite("one [@hobday], two [@legrix21], again [@hobday, @oliver]") == "one [1], two [2], again [1], [3]"
    with pytest.raises(KeyError):
        P.cite("[@nobody1999]")
    with pytest.raises(KeyError, match="never cited"):
        P.references()                                                          # most of the list has not been cited here


def test_panel_answers_cover_the_hard_questions(results_root):
    N = evidence.facts(results_root)
    groups = panel.questions(N, {"tests": (150, 150), "rows": [{"status": "Pass"}] * 45})
    asked = [q for _, items in groups for q, _ in items]
    assert len(asked) == len(set(asked)) >= 45
    text = " ".join(a for _, items in groups for _, a in items)
    for word in ("circular", "title", "cause", "explainable", "promise at review 0", "sustainable development", "ship counts come from"):
        assert any(word in q.lower() for q in asked) or word in text.lower(), word
    assert "45 of 45" in text and N["back_ci"] in text
    question = "How do you know that the code has no mistake?"
    assert N["twice"] is None and "again" not in next(a for _, items in groups for q, a in items if q == question).split("made-up data")[1]     # not run here: nothing is claimed
    N["twice"] = {"same": "15% [4–32%]", "own": "17% [5–34%]", "alike": "0.998"}
    told = next(a for _, items in panel.questions(N) for q, a in items if q == question)
    assert "cyclones give back 15% [4–32%]" in told and "it is 17% [5–34%]" in told and "same AI tool" in told


@pytest.mark.parametrize("one, two, says, never", [
    ("no clear difference", "no clear difference", "at both leads it is neither clearly better nor clearly worse", "next version"),
    ("worse", "worse", "at both leads it is clearly worse", "next version"),
    ("better", "better", "the next version should use the network", "the trees stay"),
    ("better", "no clear difference", "for days 9 to 16 neither clearly better nor clearly worse", "next version")])
def test_the_answer_on_deep_learning_follows_the_test(results_root, tmp_path, monkeypatch, one, two, says, never):
    monkeypatch.setattr(evidence, "BESIDE", tmp_path / "scores.json")
    N = evidence.facts(results_root)
    assert N["networks"] is None                                                # not run here: the answer says nothing about a test
    question = "Why boosted trees and not deep learning?"

    def answer(N):
        return next(a for _, items in panel.questions(N) for q, a in items if q == question)
    assert "nothing to tune" in answer(N) and "tested it" not in answer(N)

    def lead(verdict, skill):
        return {"verdict": verdict, "everywhere": {"network_over": {"published": {"brier_skill": {"estimate": skill, "lo": skill - 0.01, "hi": skill + 0.01}}},
                                                   "level": {"network": {"right": {"estimate": 0.88, "lo": 0.87, "hi": 0.89}}}}}
    f = results_root / "accuracy/deep/summary.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"choice": [{}] * 5, "final": {"best": "U-Net", "h1": lead(one, 0.012), "h2": lead(two, -0.004)}}))
    text = answer(evidence.facts(results_root))
    assert says in text and never not in text
    assert "5 networks" in text and "+0.012 [+0.002, +0.022] and −0.004 [−0.014, +0.006]" in text and "live" not in text
    r = json.loads(f.read_text())
    for reads, reached, words in ((("the map", "the map"), (0.31, -0.1), "Seeing the map is what helps: a control network that sees only one cell reached 31% and nothing of the gain"),
                                  (("not the map", "not the map"), (0.61, 0.7), "It is mostly the way networks learn that helps, not the map"), (("the map", "not settled"), (0.2, 0.3), "is not settled"),
                                  (("the map", "the map"), (-0.4, 0.48), "reached nothing and 48% of the gain at the two leads before 2020. So for days 9 to 16 about half of the gain comes from seeing the map and half from the way "
                                                                         "networks learn, and for the other days seeing the map is what helps."),
                                  (("not the map", "not the map"), (0.55, 0.5), "So for days 1 to 8 and days 9 to 16 about half of the gain comes from seeing the map and half from the way networks learn.")):
        f.write_text(json.dumps(r | {"control": {h: {"reading": a, "reached": b} for h, a, b in zip(("h1", "h2"), reads, reached)}}))
        assert words in answer(evidence.facts(results_root))
    f.write_text(json.dumps(r))
    (tmp_path / "scores.json").write_text("{}")
    assert answer(evidence.facts(results_root)) == text + " It also forecasts the same days live now, beside the published one; the two are compared once, in June 2027."


def test_the_backup_slide_on_the_forecast_shows_the_networks_once_they_are_tested(workshop, tmp_path):
    from PIL import Image

    N, choices = evidence.facts(), tmp_path / "choices.png"
    Image.new("RGB", (400, 260), "white").save(choices)

    def text(N) -> str:
        D = slides.Deck()
        D.section("Backup")
        deck.backup(D, N, {"choices": choices})
        path = D.save(tmp_path / "backup.pptx")
        assert slides.check(path) == []                                         # three cards fit as well as two
        return _text(path)
    assert "Deep networks" not in text(N) and "asked about deep learning" not in text(N)
    for one, two, head in (("better", "better", "a gain"), ("worse", "worse", "worse"), ("no clear difference", "no clear difference", "no clear gain"), ("better", "worse", "a mixed result")):
        told = text(N | {"networks": {"tried": 5, "best": "U-Net", "verdicts": [one, two], "over": ["+0.022 [+0.012, +0.032]", "−0.014 [−0.024, −0.004]"], "right": ["88%", "86%"]}})
        assert f"Deep networks: {head}." in told and "+0.022 [+0.012, +0.032] and −0.014 [−0.024, −0.004]" in told and "If asked about deep learning: We trained 5 networks" in told


def test_pictures_that_need_no_satellite_files(results_root, tmp_path):
    N = evidence.facts(results_root)
    made = [figures.choices(tmp_path / "choices.png", N), figures.hundred(tmp_path / "hundred.png", 0.15)]
    assert all(p.stat().st_size > 2000 for p in made)
    t = pd.date_range("2020-05-16", periods=4, freq="6h").tolist() + [pd.Timestamp("2020-05-19")]
    points = pd.DataFrame({"sid": "a", "time": t, "lon": [85.0, 85.5, 86.0, 86.5, 88.0], "lat": 12.0})
    lines = figures.track_lines(points)
    assert [len(x) for x in lines] == [4]                                       # a gap ends a line; a lone point draws none


def test_carbon_table_uses_units_a_reader_knows():
    log = {"tool": "CodeCarbon", "date": "2026-12-27", "workload": "tests", "machine": "Darwin arm64", "duration_s": 13.2,
           "energy_kWh": 0.00017762, "emissions_kgCO2eq": 0.00012672, "grid": "India", "method note": "estimated"}
    rows = dict(build.carbon_rows(log))
    assert (rows["Duration"], rows["Energy"], rows["Emissions"]) == ("13 seconds", "0.18 Wh", "0.13 g CO2 equivalent")


def test_long_tables_repeat_their_header_and_never_split_a_row(tmp_path):
    from docx import Document

    doc = W.new("A title")
    W.table(doc, ["Head"], [["row"]] * 3, [5])
    xml = [r._tr.xml for r in Document(W.save(doc, tmp_path / "t.docx")).tables[0].rows]
    assert "w:tblHeader" in xml[0] and "w:tblHeader" not in xml[1] and all("w:cantSplit" in x for x in xml)


def test_the_test_sheet_says_when_the_code_has_changed_since_the_commit(monkeypatch):
    from types import SimpleNamespace

    changed = {"rev-parse": "abc1234\n", "status": " M src/picopast/story.py\n"}
    monkeypatch.setattr(results_docs.subprocess, "run", lambda cmd, **_: SimpleNamespace(stdout=changed[cmd[1]]))
    assert results_docs.commit() == "abc1234 with later changes"
    changed["status"] = ""
    assert results_docs.commit() == "abc1234"
