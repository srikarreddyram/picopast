"""The paper's Word file: citations, reference list, equations and small marks; and how the numbers of the results page are written."""

import json

import pytest
from docx import Document

from picopast.two_extremes import manuscript as M
from picopast.two_extremes import report as R


@pytest.fixture
def refs(tmp_path):
    f = tmp_path / "refs.json"
    f.write_text(json.dumps({
        "hu26b": {"authors": [["Hu", "Q."], ["Ma", "X."], ["Li", "A."]], "year": 2026, "title": "Depth of heat", "journal": "J", "volume": "2", "pages": "1–9", "doi": "10.1/b"},
        "hu26a": {"authors": [["Hu", "Q."], ["Ma", "X."], ["Li", "A."]], "year": 2026, "title": "Contrasting", "journal": "J", "volume": "1", "pages": "e7", "doi": "10.1/a"},
        "ma25": {"authors": [["Ma", "X."], ["Chen", "G."]], "year": 2025, "title": "Shapes", "journal": "C", "volume": None, "pages": None, "doi": None}}))
    return M.References(f)


def test_citations_name_the_authors_and_tell_works_of_one_year_apart(refs):
    assert refs.cite("low [@ma25; @hu26a; @hu26b].") == "low (Ma and Chen, 2025; Hu et al., 2026a, 2026b)."
    assert refs.cite("As @hu26b show") == "As Hu et al. (2026b) show"
    assert refs.cite("[OISST; @ma25]") == "(OISST; Ma and Chen, 2025)"
    assert refs.sorted() == ["hu26a", "hu26b", "ma25"]
    assert refs.entry("ma25") == "Ma, X., & Chen, G. (2025). Shapes. *C*."
    with pytest.raises(KeyError):
        refs.cite("[@nobody20]")


def test_a_year_gets_a_letter_only_if_both_works_are_cited(tmp_path):
    f, r = tmp_path / "t.py", M.References()
    assert r.names("hu26arabian") == r.names("hu26tropical") and r.names("fang26") == r.names("fang26shelf")
    f.write_text("def build(p):\n    p.text('[@hu26arabian; @fang26shelf] and [@hu26tropical].')\n    p.reference_list()\n")
    assert M.main([str(f), str(tmp_path / "t.docx")]) == 0
    text = [q.text for q in Document(str(tmp_path / "t.docx")).paragraphs]
    assert text[0] == "(Hu et al., 2026a; Fang et al., 2026) and (Hu et al., 2026b)."
    assert sum("(2026)." in q for q in text[1:]) == 1 and sum("(2026a)." in q for q in text[1:]) == sum("(2026b)." in q for q in text[1:]) == 1


def test_every_reference_of_the_paper_is_complete():
    r = M.References()
    for k, v in r.all.items():
        assert v["authors"] and v["year"] and v["title"] and v["journal"], k
        assert v["doi"] or k == "holm79", k
        online = k == "williams26"                                                                       # October 2026, no volume yet
        assert v.get("kind") == "dataset" or online or (v["volume"] and (v["pages"] or k == "hoge02")), k    # Crossref gives no page for this one


def test_the_file_opens_again_with_its_marks(tmp_path):
    p = M.Paper()
    p.text("Area in km^{2}, scatter b_{bp}, *slope* and **bold** [@hobday16].")
    assert p.equation(M.sub("a", "i"), M.run(" = β "), M.total("r=1", "3", M.sub("θ", "r"))) == 1
    p.table(["a (10^{6})", "b"], [["b_{x}", "2"]], "A table.")
    p.text("**[Authors: names.]** End.")
    p.reference_list()
    d = Document(str(p.save(tmp_path / "x.docx")))
    first = {r.text: r for q in d.paragraphs for r in q.runs}
    assert first["2"].font.superscript and first["bp"].font.subscript and first["slope"].font.italic and first["bold"].font.bold
    text = "\n".join(q.text for q in d.paragraphs)
    assert "(Hobday et al., 2016)" in text and "Table 1. A table." in text and "https://doi.org/10.1016/j.pocean.2015.12.014" in text
    assert "oMath" in d.element.xml and "lnNumType" in d.element.xml
    assert first["[Authors: names.]"].font.highlight_color is not None and first["bold"].font.highlight_color is None
    head, cell = (d.tables[0].rows[k].cells[0].paragraphs[0].runs for k in (0, 1))
    assert [r.text for r in head] == ["a (10", "6", ")"] and head[1].font.superscript and head[0].font.bold and cell[1].font.subscript


def test_a_table_breaks_over_pages_in_an_orderly_way(tmp_path):
    """The header comes again, no row is split, and a short table is held together."""
    p = M.Paper()
    p.table(["a"], [["1"], ["2"]], "Short.")
    p.table(["a"], [[str(k)] for k in range(11)], "Long.")
    for t, held in zip(Document(str(p.save(tmp_path / "x.docx"))).tables, ([True, True, False], [True] + 11 * [False]), strict=True):
        marks = [[len(r._tr.xpath(f"./w:trPr/w:{m}")) for m in ("cantSplit", "tblHeader")] for r in t.rows]
        assert marks == [[1, 1]] + (len(t.rows) - 1) * [[1, 0]] and [bool(r.cells[0].paragraphs[0].paragraph_format.keep_with_next) for r in t.rows] == held


def test_a_supplement_numbers_its_tables_with_a_letter(tmp_path):
    f = tmp_path / "s.py"
    f.write_text("PREFIX = 'S'\ndef build(p):\n    p.table(['a'], [['1']], 'More.')\n")
    assert M.main([str(f), str(tmp_path / "s.docx")]) == 0
    assert any(q.text == "Table S1. More." for q in Document(str(tmp_path / "s.docx")).paragraphs)


def test_figure_files_carry_the_number_of_the_paper(tmp_path):
    """Files are named by the order in the paper and not by their own names; the PDF goes first."""
    from PIL import Image

    for name, colour in (("fig7", "red"), ("fig2", "blue")):
        Image.new("RGB", (8, 8), colour).save(tmp_path / f"{name}.png")
    (tmp_path / "fig7.pdf").write_bytes(b"the vector file")
    p = M.Paper(prefix="S")
    p.figure(tmp_path / "fig7.png", "The map.")
    p.figure(tmp_path / "fig2.png", "The effects.")
    got = p.figure_files(tmp_path / "upload")
    assert [f.name for f in got] == ["Figure_S1.pdf", "Figure_S2.png"]
    assert got[0].read_bytes() == b"the vector file" and got[1].read_bytes() == (tmp_path / "fig2.png").read_bytes()


def test_numbers_are_written_with_their_interval():
    s = {"estimate": -0.0321, "lo": -0.05, "hi": 0.0}
    assert R.change(s) == "−7.1% [−10.9, 0.0]"
    assert R.part({"estimate": 0.234, "lo": 0.151, "hi": 0.349}) == "23% [15–35%]"
    assert R.part({"estimate": 0.2, "lo": 0.1, "hi": float("inf")}) == "20% [from 10%, no upper end]"
    assert R.part({"estimate": 0.05, "lo": -0.1, "hi": 0.2}) == "5% [−10 to 20%]"
    assert R.part({"estimate": -2.59, "lo": -5.14, "hi": -1.77}) == "−259% [−514 to −177%]"
    assert R.p_of(0.0002) == "< 0.001" and R.words(["a", "b", "c"]) == "a, b and c"


def test_the_second_calculation_is_shown_for_every_ocean_it_was_made_for():
    from types import SimpleNamespace

    one = {"inputs": {"cells": 16, "periods": 1288, "share_of_hot_days_largest_difference": 2.4e-8, "share_of_cold_days_largest_difference": 0.0, "storm_passages_compared": 1416, "storm_differences_number": 0,
                      "chl_missing_differs": 0, "chl_largest_difference": 1.1e-7, "bbp_missing_differs": 2, "bbp_largest_difference": 0.0},
           "regression": {"cells": 1051, "heatwave_step": [-0.1077034, -0.1077034], "lift_lag": 2, "lift": [[0.08, 0.05, 0.02], [0.08, 0.05, 0.02]]}}
    checks = {"North Indian": one, "South Pacific": {**one, "cleaned_normal": {"chl_largest_difference": 1.6e-9, "chl_largest_correction": 0.05}}}
    text = "\n".join(R._check(SimpleNamespace(checks=checks, pixels=None, second_course={})))
    assert "| North Indian | 16 × 1,288 | 2e-08 | 1,416, of which 0 differ | 1e-07, 0 gaps differ | 0, 2 gaps differ |  |" in text
    assert text.count("| South Pacific |") == 2 and "| 2e-09 |" in text and "| Heatwave step | −0.107703 | −0.107703 |" in text and "Lift, ring 3, after 16 days" in text
    assert "Four pixels" not in text
    seen = {"chl": {"values": 99973, "mean": -0.0001, "rms": 0.0225, "missed": 0.0364}, "bbp": {"values": 99966, "mean": 0.0001, "rms": 0.038, "missed": 0.0364}}
    again = {"North Indian": {"cells": 158, "days": 2539218, "days_counted_differently": 3} | {way: {"steps": 14, "largest_difference": 2.6e-7, "largest_step": 0.108} for way in ("length", "all", "end")}}
    text = "\n".join(R._check(SimpleNamespace(checks=checks, pixels={"dates": ["2001-02-10"], "side": 20} | dict.fromkeys((*R.world.BASINS, "all"), seen), second_course=again)))
    assert "| North Indian | 158 | by length | 14 | 3e-07 | 0.108 |" in text and "|  |  | by how they end | 14 |" in text
    assert "3 of the 2,539,218 days compared are counted differently" in text
    assert "| All six | 99,973 | −0.02% | 5.3% | +0.02% | 9.1% | 3.6% |" in text and text.count("| 99,973 |") == 7


def test_single_years_are_told_with_their_predictions(tmp_path):
    """The table of addendum E, and what it says about the predictions, for one ocean whose loss grows clearly only with the record years."""
    size = 100 * R.DAYS                                                                      # so that a loss of 0.01 is 0.01 for every place and day
    rough = lambda x, by: {"estimate": x * size, "lo": (x - by) * size, "hi": (x + by) * size, "p": 0.01}                      # noqa: E731
    share = lambda x, by=0.1: {"estimate": x, "lo": x - by, "hi": x + by}                     # noqa: E731
    half = {"loss": rough(0.02, 0.01), "gain": rough(0.004, 0.001), "share": share(0.2)}
    less = {"loss": rough(0.01, 0.002), "gain": rough(0.0035, 0.001), "share": share(0.35), "hot": 0.135, "change": {"loss": rough(0.004, 0.005), "share": share(-0.4)}}

    class Small(R.Facts):
        def __init__(self):
            self.oceans, self.where = ["North Atlantic"], tmp_path
            self.all = {"together": {"chl": {"share": share(0.40)}}}

        waters_km2 = lambda self, ocean="all": 100.0                                          # noqa: E731
        half = lambda self, ocean, k, y="chl": half                                           # noqa: E731
        changed = lambda self, ocean, y="chl": {"loss": rough(0.01, 0.002)}                   # noqa: E731
    years = [0.40 + 0.001 * k for k in range(28)]
    six = {**less, "change": {"loss": rough(0.006, 0.002), "share": share(-0.4)}}
    f = Small()
    f.one_year = {"left out": [2023, 2024], "North Atlantic": less, "all": six, "one year left out": {"whole record": years, "own half": years}}
    assert f.alone("whole record") == ((0.40, 1998), (years[-1], 2025)) and f.alone("own half", range(14, 28))[0] == (years[14], 2012)
    text = "\n".join(R._one_year(f))
    assert "| North Atlantic | 13.5% | −4.50% [−6.67, −2.28] | −2.28% [−2.73, −1.83] | −0.92% [−2.05, +0.23] | 20% [10–30%] | 35% [25–45%] | −40 [−50, −30] points |" in text
    assert "Whole record: 40% (without 1998) to 43% (without 2025)" in text and "(yes, at most 2.7)" in text and "30 and 45% (yes)" in text
    assert "in loss (yes) and share (yes)" in text and "no longer clear without them: North Atlantic." in text


def test_the_lid_is_told_in_natural_numbers(tmp_path, monkeypatch):
    """Saved so that a sea that opens goes up; on the page and in the figure a larger density step is a plus and a thinner mixed layer a minus."""
    down = {"estimate": -0.3, "lo": -0.5, "hi": -0.1}
    assert R.natural(down, "step") == "+0.30 [+0.10, +0.50]" and R.natural(down, "no3") == "−0.30 [−0.50, −0.10]" and R.natural(down, "cline") == "+0.3 [+0.1, +0.5]"
    assert R.natural({"estimate": -0.05, "lo": -0.08, "hi": -0.02}, "mld") == "−10.9% [−16.8, −4.5]"
    one = {"beta": down, "cyclone": down, "cyclone_first_24_days": down, "share": {"estimate": 0.4, "lo": 0.1, "hi": 0.8}, "loss": down, "gain": down, "floats": 3, "values": 1200,
           "theta": [[down] * 9] * 3}
    goes = {y: {k: {"alone": down, "beside": down, "part": {"estimate": 0.2, "lo": 0.1, "hi": 0.3}, "readable": k == "beta"} for k in ("beta", "cyclone")} | {"values": 900} for y in R.L.CHLOROPHYLL}
    lid = {w: {m: one for m in R.LID} | {"goes with the lid": goes} for w in ("six oceans", "without the North Indian")} | {"usual": dict.fromkeys(R.LID, 40.0)}
    monkeypatch.setattr(R.L, "OUT", tmp_path / "lid.json")
    f = R.Facts(tmp_path)
    assert f.lid is None
    R.L.OUT.write_text(json.dumps(lid))
    text = "\n".join(R._lid(R.Facts(tmp_path)))
    assert "| Density step, 0–20 to 200 m (kg m⁻³) | 40.00 | +0.30 [+0.10, +0.50]" in text and "20% [10–30%]" in text and "cannot be read" in text
    assert "| Depth of the nitrate (m) | 100–200 km | +0.3 [+0.1, +0.5] |" in text
    monkeypatch.setattr(R.figures, "FIG", tmp_path)
    floats = {"six oceans": {k: one for k in ("sat_chl", "sat_bbp", "chl20", "bbp20", "chl200", "bbp200")}}
    assert R.figures.lid(lid).stat().st_size > 10_000 and R.figures.water(floats).stat().st_size > 10_000


def test_the_layers_are_told_as_parts_of_the_column(tmp_path, monkeypatch):
    half = {"estimate": -0.005, "lo": -0.008, "hi": -0.002}
    assert R.of_column(half) == "−0.5% [−0.8, −0.2]" and R.of_column(half, 0.05) == "−10.0% [−16.0, −4.0]"
    one = {"beta": half, "cyclone": half, "cyclone_first_24_days": half, "floats": 3, "values": 1200}
    got = {w: dict.fromkeys((*R.D.LAYERS, *R.D.SUMS), one) | {"usual": dict.fromkeys(R.D.LAYERS, 0.1) | {"column": 24.6}, "found below": {"estimate": 0.33, "lo": 0.2, "hi": 0.5}} for w in ("six oceans", "without the North Indian")}
    monkeypatch.setattr(R.D, "OUT", tmp_path / "depths.json")
    assert R.Facts(tmp_path).depths is None
    R.D.OUT.write_text(json.dumps(got))
    text = "\n".join(R._depths(R.Facts(tmp_path)))
    assert "| six oceans | 0–20 m | 10% | −0.5% [−0.8, −0.2] | −5.0% [−8.0, −2.0] |" in text and "| **60–200 m** | 40% | −0.5% [−0.8, −0.2] | −1.2%" in text and "25 mg m⁻²" in text and "33% [20–50%] is found again" in text
    monkeypatch.setattr(R.figures, "FIG", tmp_path)
    assert R.figures.water({"six oceans": {k: one for k in ("sat_chl", "sat_bbp", "chl20", "bbp20", "chl200", "bbp200")}}, got).stat().st_size > 20_000


def _about(x, by=0.001):
    return {"estimate": x, "lo": x - by, "hi": x + by, "p": 0.01}


def test_hospitable_water_is_told_with_its_predictions(tmp_path):
    share = lambda x, by=0.1: {"estimate": x, "lo": x - by, "hi": x + by}                     # noqa: E731
    half = {"loss": _about(50e3, 5e3), "gain": _about(40e3, 5e3), "share": share(0.8), "readable": True}
    one = {**half, "beta": _about(-0.157, 0.02), "strength": {"cyclone": _about(0.02, 0.005)}, "level": 0.209, "waters_km2": 7e6, "usual": 0.51, "1998-2011": half,
           "2012-2025": half, "change": {"loss": _about(10e3, 5e3), "gain": _about(0, 5e3), "share": share(-0.4)}, "richest quarter": half}
    weak = {**one, "gain": _about(1e3, 5e3)}                                                  # not clearly above 0
    six = {**half, "loss": _about(892e3, 9e3), "gain": _about(522e3, 9e3), "share": share(0.584, 0.2), "1998-2011": half, "2012-2025": half, "change": {"share": share(-0.4)}, "richest quarter": half,
           "usual_km2": 21e6}

    class Small(R.Facts):
        def __init__(self):
            self.oceans, self.where = list(R.figures.ORDER), tmp_path

        def shares(self, key):
            return {n: {**half, "share": share(0.4, 0.2)} for n in (*self.oceans, R.figures.SIX)} if key == "main" else super().shares(key)
    f = Small()
    f.zones = dict.fromkeys(f.oceans, one) | {"South Pacific": weak, "all": six}
    text = "\n".join(R._zones(f))
    assert "| North Indian | 3.6 (51%) | 0.209 | −15.7 [−17.7, −13.7] | +2.0 [+1.5, +2.5] | −50 [−55, −45] | +40 [+35, +45] | **80% [70–90%]** | 40% [20–60%] |" in text
    assert "| South Pacific |" in text and text.count("cannot be read") == 1 and "| **All six** | 21.0 (50%) |  |  |  | −892 [−901, −883] | +522 [+513, +531] | **58% [38–78%]** |" in text
    assert "oceans, clearly (yes); in the North Indian Ocean the step lies between 10 and 20 points (yes, −15.7)" in text
    assert "in every ocean (yes; clearly so in North Indian, South Indian, Western Pacific, Eastern Pacific and North Atlantic)" in text
    assert "between 25 and 60% (yes, 58%), clearly below 100% (yes), and is lower in the second half (yes)" in text and "No: 58.4% against an upper end of 60.0%" in text
    assert f.shares("zone")[R.figures.SIX] is six and f.shares("quarter")["North Indian"] is half


def _course(steps, inside=-0.05, after=-0.02, before=-0.01):
    """A made-up curve: so much in the heatwave, half as much with every step after it."""
    value = lambda k: before if k.startswith("before") else after * 0.5 ** (int(k.split()[1]) - 1) if k.startswith("after") else inside                              # noqa: E731
    return {"steps": {k: _about(value(k)) for k in steps}, "widen": 1.2, "days": dict.fromkeys(steps, 1.0), "in the heatwave": _about(inside), "half gone": _about(1, 0), "before": _about(before / inside),
            "tail": _about(0.8), "clearly below for": 5}


def test_the_timeline_is_told_step_by_step(tmp_path, monkeypatch):
    from picopast.two_extremes import timeline as T

    assert R.when("before 4") == "25–32 days before the start" and R.when("after 1") == "1–8 days after the end" and R.when("first 2") == "days 9–16 of the heatwave"
    assert R.waited({"estimate": 1, "lo": 1, "hi": 3}) == "8 [8–24]" and R.waited({"estimate": 10, "lo": 8, "hi": 10}) == "more than 72 [64–more than 72]" and R.waited({"estimate": 5, "lo": 1, "hi": 5}, 4) == "more than 32 [8–more than 32]"
    curves = {k: _course(c.steps, -0.04 if k == "short" else -0.05, -0.02 if k != "with a storm" else -0.002) for kinds in T.WAYS.values() for k, c in kinds.items()}
    for k, v in zip(("first 1", "first 2", "first 3", "first 4"), (-0.03, -0.04, -0.05, -0.06)):
        curves["long"]["steps"][k] = _about(v)
    curves["long"] |= {"full": _about(-0.06), "first 8 days": _about(0.5, 0.05), "half there": _about(1, 0), "growth": _about(-0.03)}
    with_, without = curves["with a storm"]["steps"], curves["without a storm"]["steps"]
    curves["difference"] = {"steps": {k: _about(with_[k]["estimate"] - without[k]["estimate"]) for k in with_}, "widen": 1.0, "days": {}}
    lift = {"before": [_about(0.0)] * 4, "after": [_about(0.02 * 0.6**k) for k in range(9)]}
    one = {"chl": curves, "zone": curves, "area and days in heatwaves": {}}

    class Small(R.Facts):
        def __init__(self):
            self.oceans, self.where = ["North Indian"], tmp_path
    f = Small()
    f.timeline = {"North Indian": one, "all": one, "cyclone": {"all": {"chl": lift, "zone": lift}}, "steps": {}}
    text = "\n".join(R._timeline(f))
    assert "| 25–32 days before the start | −2.3% [−2.5, −2.1] | −2.3% [−2.5, −2.1] | −2.3% [−2.5, −2.1] | −2.3% [−2.5, −2.1] |" in text
    assert "| days 1–8 of the heatwave |  | −10.9% [−11.1, −10.7] | −6.7% [−6.9, −6.5] |  |" in text and "| 0–7 days after | +4.7% [+4.5, +5.0] | +2.0 [+1.9, +2.1] |" in text
    assert "| Chlorophyll | −12.9% [−13.1, −12.7] | 50% [45–55%] | 8 [8–8] | −6.7% [−6.9, −6.5] |" in text
    assert "Long heatwaves take more per day than short ones (yes). Their loss grows over the first 32 days (yes; in every step: yes). At least half of the full loss is there in the first 8 days (yes)." in text
    assert "something is clearly missing 40 days after (yes), and nothing is clear at 65–72 days (yes)" in text and "in each of the first three steps (yes: yes, yes, yes)" in text
    assert "(no, at most 25%); more than half left after 72 days (no); no clear difference between the two kinds of end in the first 24 days (no)" in text
    monkeypatch.setattr(R.figures, "FIG", tmp_path)
    assert R.figures.course(f.timeline).stat().st_size > 30_000 and R.figures.course(f.timeline, "zone", "figS3").stat().st_size > 30_000
