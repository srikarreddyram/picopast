"""The slide engine refuses what does not fit, and writes files that PowerPoint and Apple's importers can open."""

import pytest

pytest.importorskip("pptx")

from picopast.review1 import slides  # noqa: E402
from picopast.review1.slides import BODY_W, MARGIN, TOP, Deck, LayoutError  # noqa: E402


@pytest.fixture
def one():
    D = Deck()
    return D, D.slide("A claim", "What to say", "Numbers: a file")


def test_text_is_split_into_plain_bold_and_italic():
    assert slides.runs("a **b** *c*") == [("a ", False, False), ("b", True, False), (" ", False, False), ("c", False, True)]
    assert slides.runs("run `picopast serve`") == [("run ", False, False), ("picopast serve", False, True)]        # no stray marks


def test_longer_text_needs_more_lines_and_more_height():
    short, long = "one line", "many words " * 60
    assert slides.count_lines(short, 10, 18) == 1 and slides.count_lines(long, 10, 18) > 10
    assert slides.text_height([long], 10, 18) > slides.text_height([long], 20, 18) > slides.text_height([short], 20, 18)
    with pytest.raises(LayoutError, match="wider than its box"):
        slides.count_lines("Synechococcus", 1.0, 18)


def test_nothing_may_overlap_overflow_or_leave_the_slide(one):
    _, s = one
    s.card(MARGIN, TOP, 10, 3, ["a card"])
    with pytest.raises(LayoutError, match="lies on top of"):
        s.text(MARGIN + 5, TOP + 1, 10, ["text on the card"])
    with pytest.raises(LayoutError, match="a card needs"):
        s.card(MARGIN + 12, TOP, 5, 1.2, ["far too much text for this card " * 5])
    with pytest.raises(LayoutError, match="runs off the slide"):
        s.text(30, 10, 10, ["too far right"])
    with pytest.raises(LayoutError, match="the table needs"):
        s.table(MARGIN, 8, [10], ["Head"], [["row"]] * 40)


def test_a_title_that_is_too_long_is_refused():
    with pytest.raises(LayoutError, match="title too long"):
        Deck().slide("A title that goes on and on " * 6, "notes")


def test_a_saved_deck_is_black_titled_and_opens_on_a_mac(one, tmp_path):
    from pptx import Presentation

    D, s = one
    D.section("The story")
    y = s.text(MARGIN, TOP, BODY_W, ["**Bold** and *italic*", "- a bullet"])
    y = s.card(MARGIN, y + 0.5, 12, 2, ["in a card"], "heat")
    s.table(MARGIN, y + 0.5, [4, 6], ["Head", "Head"], [["a", "b"]])
    p = D.save(tmp_path / "deck.pptx")
    assert slides.check(p) == []
    prs = Presentation(str(p))
    xml = prs.slides[0].shapes._spTree.xml
    assert '<a:buClr><a:srgbClr val="000000"/></a:buClr>' in "".join(xml.split("\n")).replace("  ", "")      # not the theme's colour
    assert "p:style" not in xml                                                  # its default text colour is white
    assert prs.element.find(f"{{{prs.element.nsmap['p']}}}notesMasterIdLst") is not None
    assert prs.slides[0].notes_slide.notes_text_frame.text == "What to say"


def test_check_finds_colour_foreign_fonts_and_unlisted_notes(one, tmp_path):
    from pptx import Presentation
    from pptx.dml.color import RGBColor

    D, s = one
    s.text(MARGIN, TOP, BODY_W, ["text"])
    prs = Presentation(str(D.save(tmp_path / "deck.pptx")))
    r = next(r for sh in prs.slides[0].shapes if sh.has_text_frame for p in sh.text_frame.paragraphs for r in p.runs if r.text == "text")
    r.font.name, r.font.color.rgb = "Arial", RGBColor(255, 0, 0)
    lst = prs.element.find(f"{{{prs.element.nsmap['p']}}}notesMasterIdLst")
    prs.element.remove(lst)
    prs.save(str(tmp_path / "bad.pptx"))
    assert slides.check(tmp_path / "bad.pptx") == ["colour FF0000", "font Arial", "the notes master is not listed"]
