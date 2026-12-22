"""Review I generators and the WP1 audit, on synthetic inputs (no network, no real data)."""

from __future__ import annotations

import numpy as np
import openpyxl
import pandas as pd
import pytest
import xarray as xr

from picopast import stress_audit
from picopast.review1 import carbon, results_docs
from picopast.review1 import content as C

JUNIT = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest">
<testcase classname="tests.test_stress" name="test_index_algebra_and_q10" time="0.10"/>
<testcase classname="tests.test_stress" name="test_classify_regimes" time="0.05"><failure message="boom"/></testcase>
<testcase classname="tests.test_headline" name="test_a" time="0.01"/>
<testcase classname="tests.test_headline" name="test_b" time="0.02"><skipped message="no data"/></testcase>
<testcase classname="tests.test_meta.TestTitle" name="test_x" time="0.01"/>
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


def test_trl_claims_3_only_when_all_cases_pass(junit, tmp_path, monkeypatch):
    from docx import Document

    monkeypatch.setattr(results_docs, "OUT", tmp_path)
    ok = [{"status": "Pass"}] * 3
    text = "\n".join(p.text for p in Document(results_docs.trl(ok, 10, 10, {})).paragraphs)
    assert "TRL 3" in text
    text = "\n".join(p.text for p in Document(results_docs.trl(ok + [{"status": "Fail"}], 10, 9, {})).paragraphs)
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
