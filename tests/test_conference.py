"""The conference paper: marks, numbers and references come out the same in Word and in LaTeX, and the live scores fill themselves in without touching the rest."""

import copy
import json
import shutil
import zipfile

import pytest
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from PIL import Image

from picopast import forecast_beside as B
from picopast import forecast_now as N
from picopast import habitat as H
from picopast.conference import live as L
from picopast.conference import paper as P
from picopast.two_extremes.manuscript import over, run

NAMES = [["Field", "C. B."], ["Ito", "K."], ["Rao", "S."], ["Roy", "A."], ["Das", "B."], ["Sen", "C."], ["Nair", "D."]]


def _work(n: int = 1, **more) -> dict:
    return {"authors": NAMES[:n], "year": 2020, "title": "Small algae", "journal": "Science", "volume": "9(2)", "pages": "1–7", "doi": "10.1/x"} | more


REFS = {"ito20": _work(2), "rao21": _work(3), "das22": _work(1)}


def _scores(n: int, better: float = 0.03, ended: bool = False) -> dict:
    """Made-up scores of the first `n` periods of the series, added up by the code that does it for the real ones; two more forecasts are waiting."""
    starts, ends = (x[:n + 2] for x in H.calendar(*N.SERIES))
    rows = []
    for i, (a, b) in enumerate(zip(starts, ends)):
        q = {"cells": 4000 + 10 * i, "p": {"right": 0.86 + better, "brier": 0.10 - better}, "season": {"right": 0.86 - 0.001 * (i % 3), "brier": 0.10},
             "stays": {"right": 0.80, "brier": 0.19}}
        for lead, early in ((1, False), (2, True)):
            rows.append({"made_at_utc": "2026-12-28 04:52", "lead": lead, "start": str(a.date()), "end": str(b.date()), "before_it_began": early, "score": q if i < n else None})
    return {"series": N.series(rows, "2027-06-30" if ended else "2027-02-20"), "issues": rows}


# ---------------------------------------------------------------- numbers and references

def test_numbers_next_to_each_other_become_a_range():
    assert P.ranges([4]) == "[4]" and P.ranges([5, 4]) == "[4], [5]" and P.ranges([1, 3, 4, 5, 9]) == "[1], [3]–[5], [9]"


def test_references_look_as_ieee_wants_them():
    assert P.ieee(_work(1)).startswith("C. B. Field, “Small algae,” *Science*, vol. 9, no. 2, pp. 1–7, 2020")
    assert P.ieee(_work(2)).startswith("C. B. Field and K. Ito, ") and P.ieee(_work(3)).startswith("C. B. Field, K. Ito, and S. Rao, ")
    assert P.ieee(_work(6)).startswith("C. B. Field, K. Ito, S. Rao, A. Roy, B. Das, and C. Sen, ") and P.ieee(_work(7)).startswith("C. B. Field et al., “")
    assert "vol. 9, Art. no. e12, 2020" in P.ieee(_work(pages="e12", volume=9))
    assert P.ieee(_work(kind="dataset", journal="NASA")).startswith("C. B. Field, 2020, “Small algae,” NASA")
    assert ", in *Proc. X*, vol. 9, 2020, pp. 1–7." in P.ieee(_work(kind="proceedings", journal="Proc. X", volume=9)).replace("” in", ", in")
    with pytest.raises(KeyError, match="Journal of Unknown"):
        P.ieee(_work(journal="Journal of Unknown"))


def test_every_added_reference_is_complete_and_new():
    ours, more = json.loads(P.BANK.read_text()), json.loads(P.MORE.read_text())
    assert not set(ours) & set(more)
    for k, r in more.items():
        assert P.KEY.fullmatch(f"@{k}"), k
        assert r["authors"] and r["year"] and r["title"] and r["journal"] and (r.get("doi") or r.get("kind") == "proceedings"), k
        assert P.ieee(r).endswith("."), k


def test_works_are_numbered_as_they_are_cited_and_names_must_exist():
    p = P.Paper(REFS)
    p.text("First [@rao21], then [@ito20; @rao21].")
    p.table("a", "A", ["x"], [["1"]], [2.0])
    p.table("b", "B", ["x [@das22]"], [["1"]], [2.0])
    assert p.order == ["rao21", "ito20", "das22"]
    assert "".join(t for t, _ in P.pieces(p, p.blocks[0][1]["text"])) == "First [1], then [1], [2]."
    assert P.tex(p, "<tab:b> and [@das22; @ito20]") == r"Table~\ref{tab:b} and \cite{das22,ito20}" and p.number("tab:b") == "II"
    with pytest.raises(KeyError, match="nobody20"):
        p.text("[@nobody20]")
    with pytest.raises(ValueError, match="twice"):
        p.table("a", "A", ["x"], [["1"]], [2.0])
    for write in (P.pieces, P.tex):
        with pytest.raises(KeyError, match="fig:none"):
            write(p, "see <fig:none>")
    with pytest.raises(ValueError, match="columns"):
        p.table("wide", "W", ["x"], [["1"]], [20.0])


def test_signs_survive_in_latex():
    p = P.Paper(REFS)
    assert P.tex(p, "5% & a_b #1 $h_{it}$ −3 °C") == r"5\% \& a\_b \#1 $h_{it}$ \ensuremath{-}3 \textdegree{}C"
    assert P.tex(p, "*a* **b** x_{i} km^{2} `a.b/c_d`") == r"\textit{a} \textbf{b} x\textsubscript{i} km\textsuperscript{2} \url{a.b/c_d}"
    assert P.tex(p, "[Authors: 5% of it]") == r"\fillin{[Authors: 5\% of it]}"
    assert P.tidy("a  storm\n of 64 days and ρ 0.5") == "a storm of 64\u00a0days and ρ\u00a00.5"


# ---------------------------------------------------------------- the two files

@pytest.fixture
def small(tmp_path):
    """A paper that has every kind of block, with the live part between two others."""
    for ending in ("png", "pdf"):
        Image.new("RGB", (60, 30), "white").save(tmp_path / f"map.{ending}")

    def make(scores):
        p = P.Paper(REFS)
        p.front("A Title", [("One Author", ["Place", "[Authors: e-mail]"])], "Short [see text].", "sea, heat")
        p.head("Methods")
        p.sub("Water")
        p.text("With $h_{it}\\ge 1$ and log_{10}, *slope* and **bold** [@ito20]; see <fig:map>, <tab:one>, <tab:live> and <eq:e>.")
        p.equation("e", r"a = \frac{b}{c}.", run("a = "), over(P.words("gained in days"), run("c")))
        p.on("where it goes on.")
        p.points(["one", "two"])
        p.figure("map", tmp_path / "map", "A map.", wide=True)
        p.table("one", "One", ["a", "b"], [["1", "**2**"]], [2.0, 2.0], note="A note.", align="lc")
        p.live(L.NAME, L.TABLE, lambda q: L.write(q, scores))
        p.table("last", "Last", ["a"], [["9"]], [2.0])
        p.text("After it comes <tab:last>.")
        p.references()
        return p
    return make


def test_word_keeps_the_marks(small, tmp_path):
    d = Document(str(P.Word(small(_scores(0))).write().save(tmp_path / "x.docx")))
    runs = [r for q in d.paragraphs for r in q.runs]
    first = {r.text: r for r in reversed(runs)}
    assert first["it"].font.subscript and first["it"].font.italic and first["10"].font.subscript and not first["10"].font.italic      # variables lean, numbers do not
    assert first["slope"].font.italic and first["bold"].font.bold and first["h"].font.italic and not first["h"].font.subscript
    text = "\n".join(q.text for q in d.paragraphs)
    assert "I. Methods" in text and "A. Water" in text and "see Fig.\u00a01, Table\u00a0I, Table\u00a0II and (1)." in text and "Table\u00a0III." in text
    assert "≥ 1" in text and "[1]\tC. B. Field and K. Ito" in text
    yellow = [r.text for t in d.tables for c in t._cells for q in c.paragraphs for r in q.runs if r.font.highlight_color is not None]
    assert yellow == ["[Authors: e-mail]"]
    assert len(d.element.body.findall(f".//{qn('w:framePr')}")) == 2                      # the wide figure and its caption
    assert [int(c.get(qn("w:num")) or 1) for c in d.element.body.iter(qn("w:cols"))][-1] == 2
    assert d.element.xml.count("<m:oMath ") + d.element.xml.count("<m:oMath>") == 1 and "gained in days" in d.element.xml
    settings = [e.tag.split("}")[1] for e in d.settings.element]
    assert settings.index("autoHyphenation") == settings.index("defaultTabStop") + 1      # the schema fixes the order


def test_latex_gets_the_same_paper(small, tmp_path):
    p = small(_scores(3))
    text = P.Latex(p, tmp_path / "latex").write().read_text()
    assert r"\input{live}" in text and r"\label{tab:live}" in (tmp_path / "latex" / "live.tex").read_text() and r"\label{tab:live}" not in text
    assert text.count(r"\bibitem") == 1 and r"\begin{figure*}[t]" in text and (tmp_path / "latex" / "figures" / "map.pdf").exists()
    assert text.count(r"\begin{") == text.count(r"\end{") and r"C{" in text


# ---------------------------------------------------------------- the live part

def _written(scores) -> tuple[str, list]:
    p = P.Paper({})
    L.write(p, scores)
    return p.blocks[0][1]["text"], [b for kind, b in p.blocks if kind == "table"]


def test_before_the_first_score_there_is_no_table():
    text, tables = _written(_scores(0))
    assert "none has been observed" in text and "20 periods from 1 January to 9 June 2027" in text and not tables


def test_a_few_periods_are_shown_one_by_one_and_have_no_verdict():
    text, (t,) = _written(_scores(3))
    assert "So far five are stored and three have been scored" in text and "89% of the cells right, against 86% for the season alone and 80% for no change" in text
    assert "in 3 of 3 periods" in text and "Our rule asks for 12 scored periods" in text and "holds" not in text
    assert [r[0] for r in t["rows"]] == ["1–8 Jan", "9–16 Jan", "17–24 Jan", "**All**"] and t["rows"][-1][1] == "12,030"
    assert "one has been scored" in _written(_scores(1))[0]


def test_many_periods_are_shown_by_month():
    text, (t,) = _written(_scores(13))
    assert "13 have been scored" in text and "The verdict falls when the series is over." in text
    assert [r[0] for r in t["rows"]] == ["January", "February", "March", "April", "**All**"]
    cells = [int(r[1].replace(",", "")) for r in t["rows"]]
    assert sum(cells[:-1]) == cells[-1]


@pytest.mark.parametrize("n, better, said", [(20, 0.03, "the forecast holds"), (20, -0.02, "the forecast does not hold"), (9, 0.03, "by our rule there is no verdict")])
def test_the_end_says_what_the_rule_gives(n, better, said):
    text, _ = _written(_scores(n, better, ended=True))
    assert said in text


def test_scores_that_do_not_add_up_stop_the_paper():
    s = _scores(3)
    s["series"]["brier"]["p"] += 0.01
    with pytest.raises(ValueError, match="add up"):
        _written(s)
    s = _scores(3)
    s["series"]["scored"] = 2
    with pytest.raises(ValueError, match="3 scored forecasts"):
        _written(s)


def test_the_better_informed_scores_are_used(tmp_path):
    for name, n in (("a", 2), ("b", 5)):
        (tmp_path / name).write_text(json.dumps(_scores(n)))
    assert L.newest([tmp_path / "a", tmp_path / "b", tmp_path / "none"])["series"]["scored"] == 5
    with pytest.raises(SystemExit, match="no scores"):
        L.newest([tmp_path / "none"])


def _with_network(n: int, lower: float = 0.005, ended: bool = False, missing=()) -> dict:
    """The same scores with the deep network beside them, added up by its own code; `missing` periods have no network forecast."""
    s, rows = _scores(n, ended=ended), []
    starts = [str(t.date()) for t in H.calendar(*N.SERIES)[0]]
    for r in s["issues"]:
        if r["start"] not in [starts[i] for i in missing]:
            q = r["score"] and {"cells": r["score"]["cells"], "published": r["score"]["p"], "season": r["score"]["season"], "stays": r["score"]["stays"],
                                "network": {"right": r["score"]["p"]["right"] + lower, "brier": r["score"]["p"]["brier"] - lower}}
            rows.append(r | {"score": q})
    return s | {"network": {"check": {"best": "U-Net"}, "series": B.series(rows, "2027-06-30" if ended else "2027-02-20"), "issues": rows}}


def test_the_network_stands_beside_the_published_forecast():
    p = P.Paper({})
    L.write(p, _with_network(0))
    assert len(p.blocks) == 2 and "none of its forecasts has been observed" in p.blocks[1][1]["text"]
    p = P.Paper({})
    L.write(p, _with_network(3))
    first, second, (kind, t) = p.blocks[0][1]["text"], p.blocks[1][1]["text"], p.blocks[2]
    assert first == _written(_scores(3))[0]                                                                    # what is said of the published forecast does not change
    assert "The U-Net of our comparison" in second and "In the three periods scored it called 89.5% of the cells right, against 89.0% for the published forecast" in second
    assert "lower one in 3 of 3" in second and "By the rule" not in second
    assert kind == "table" and t["header"][1:4] == ["Right: trees", "Right: network", "Right: season"] and t["rows"][-1][:3] == ["**All**", "89.0%", "89.5%"]
    assert t["rows"][0][4:6] == ["0.070", "0.065"] and "no forecast for" not in t["note"]
    assert "In the one period scored" in _blocks(_with_network(1))[1][1]["text"]


def _blocks(scores) -> list:
    p = P.Paper({})
    L.write(p, scores)
    return p.blocks


def test_a_network_forecast_that_is_missing_stays_visible():
    t = _blocks(_with_network(4, missing=(1, 2)))[2][1]
    assert [r[2] for r in t["rows"]] == ["89.5%", "–", "–", "89.5%", "89.5%"] and "The network has no forecast for two of these periods." in t["note"]
    months = _blocks(_with_network(13, missing=(0, 1, 2, 3)))[2][1]["rows"]
    assert [r[0] for r in months] == ["January", "February", "March", "April", "**All**"] and months[0][2] == "–"


@pytest.mark.parametrize(("n", "lower", "said"), [(20, 0.005, "the network is better"), (20, -0.005, "the network is worse"), (9, 0.005, "no verdict, because fewer than 12")])
def test_the_end_of_the_network_series_says_what_its_rule_gives(n, lower, said):
    assert said in _blocks(_with_network(n, lower, ended=True))[1][1]["text"]


def test_the_network_scores_are_read_from_beside_the_others(tmp_path):
    s = _with_network(2)
    (tmp_path / "network").mkdir()
    (tmp_path / "scores.json").write_text(json.dumps({k: v for k, v in s.items() if k != "network"}))
    assert "network" not in L.newest([tmp_path / "scores.json"])
    (tmp_path / "network" / "scores.json").write_text(json.dumps(s["network"]))
    assert L.newest([tmp_path / "scores.json"])["network"]["series"]["scored"] == 2


def _outside(path) -> list[str]:
    """Everything of the Word file but the live part, as XML."""
    body = copy.deepcopy(Document(str(path)).element.body)
    for box in list(body.iter(qn("w:sdt"))):
        box.getparent().remove(box)
    return [e.xml if hasattr(e, "xml") else e.tag for e in body]


def test_a_refresh_changes_the_live_part_only(small, tmp_path):
    """The authors have rewritten the text and the size of its letters in Word; months later the scores are filled in, twice."""
    path = P.Word(small(_scores(0))).write().save(tmp_path / "paper.docx")
    d = Document(str(path))
    q = next(q for q in d.paragraphs if q.text.startswith("After it"))
    q.runs[0].text = "Our own words, "
    q.runs[0].font.size = Pt(11)
    q.insert_paragraph_before("A new paragraph.")
    d.save(str(path))
    old = path.read_bytes()
    new = L.refresh_word(path, _scores(3))
    assert new.name == "paper_with_scores.docx" and path.read_bytes() == old
    assert _outside(new) == _outside(path) and any("Our own words, " in x for x in _outside(new))
    tables = [[c.text for c in t._cells] for t in Document(str(new)).element.body.xpath(".//w:sdt//w:tbl") for t in [_table(new, t)]]
    assert len(tables) == 1 and tables[0][7] == "1–8 Jan"
    again = L.refresh_word(new, _scores(5))
    box = Document(str(again)).element.body.find(qn("w:sdt"))
    said = "".join(t.text for t in box.iter(qn("w:t")))
    assert "five have been scored (Table\u00a0II)" in said and "TABLE II" in said and "three have been scored" not in said and _outside(again) == _outside(path)


def _table(path, element):
    from docx.table import Table
    return Table(element, Document(str(path)))


def test_a_paper_that_has_lost_the_frame_gets_the_part_in_a_file_of_its_own(small, tmp_path, capsys):
    d = Document()
    d.add_paragraph("The paper in another template.")
    d.save(str(tmp_path / "other.docx"))
    old = (tmp_path / "other.docx").read_bytes()
    out = L.refresh_word(tmp_path / "other.docx", _scores(3))
    assert out.name == "other_live_part.docx" and (tmp_path / "other.docx").read_bytes() == old
    assert "copy all of it" in capsys.readouterr().out
    boxes = [b for b in Document(str(out)).element.body.iter(qn("w:sdt"))]                    # the frame comes along, so the next refresh finds it
    said = "".join(t.text for t in boxes[0].iter(qn("w:t")))
    assert len(boxes) == 1 and "three have been scored (Table\u00a0VII)" in said and "TABLE VII" in said
    assert L.refresh_word(out, _scores(5)).name == "other_live_part_with_scores.docx"


def test_two_live_parts_are_refused(small, tmp_path):
    path = P.Word(small(_scores(0))).write().save(tmp_path / "paper.docx")
    d = Document(str(path))
    box = d.element.body.find(qn("w:sdt"))
    box.addnext(copy.deepcopy(box))
    d.save(str(path))
    with pytest.raises(SystemExit, match="there 2 times"):
        L.refresh_word(path, _scores(1))


def test_the_latex_refresh_writes_one_file(small, tmp_path, monkeypatch):
    folder = tmp_path / "latex"
    P.Latex(small(_scores(0)), folder).write()
    before = {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file()}
    monkeypatch.setattr(L, "typeset", lambda folder: {})
    assert L.refresh_latex(folder, _scores(4)) == tmp_path / "paper.pdf"
    after = {f.name: f.read_bytes() for f in folder.iterdir() if f.is_file() and f.suffix == ".tex"}
    assert after["paper.tex"] == before["paper.tex"] and after["live.tex"] != before["live.tex"] and b"four have been scored" in after["live.tex"]
    assert after["live.tex"].count(b"\\\\") == 1 + 4 + 1                                      # the header, four periods, all of them


@pytest.mark.skipif(shutil.which("latexmk") is None, reason="needs LaTeX")
def test_the_sources_can_be_set_and_are_packed_for_overleaf(small, tmp_path):
    p = small(_scores(3))
    p.refs = {k: v | {"title": "Small algae & 5% of the sea_floor"} for k, v in p.refs.items()}
    P.Latex(p, tmp_path / "latex").write()
    about = P.typeset(tmp_path / "latex")
    assert about["pages"] >= 1 and not about["undefined"] and (tmp_path / "paper.pdf").read_bytes()[:4] == b"%PDF"
    with zipfile.ZipFile(tmp_path / "latex.zip") as z:
        assert sorted(z.namelist()) == ["figures/map.pdf", "live.tex", "paper.tex"]
