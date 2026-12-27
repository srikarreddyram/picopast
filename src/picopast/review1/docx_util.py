"""python-docx helpers: Times New Roman everywhere, all text black, no hyperlink styling."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from picopast.meta import PROJECT_TITLE, TITLE_STATUS
from picopast.review1.slides import runs

FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)
TEAM = "Team: Ramachandra TejSrikar Reddy, Aryan Sinha (Batch B38, Panel 3). Guide: Dr. M. Suganiya."


def _font(run_or_style, size=None, bold=None, italic=None):
    f = run_or_style.font
    f.name = FONT
    f.color.rgb = BLACK
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    el = run_or_style.element if hasattr(run_or_style, "element") else run_or_style._element
    rpr = el.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(a), FONT)


def base(landscape: bool = False, margins: tuple[float, float] = (2.0, 2.0)) -> Document:
    """An empty A4 document in the project's style. `margins`: left and right, top and bottom, in cm."""
    doc = Document()
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None:
        zoom.set(qn("w:percent"), "100")                                     # required by the schema; missing in the template
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = sec.page_height, sec.page_width
    sec.left_margin = sec.right_margin = Cm(margins[0])
    sec.top_margin = sec.bottom_margin = Cm(margins[1])
    for name, size in (("Normal", 11), ("Title", 18), ("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11),
                       ("List Bullet", 11), ("List Number", 11), ("Caption", 9), ("Hyperlink", 11)):
        try:
            st = doc.styles[name]
        except KeyError:
            continue
        _font(st, size, bold=name.startswith("Heading") or name == "Title")
        if name == "Hyperlink":
            st.font.underline = False
    title_style = doc.styles["Title"]._element
    ppr = title_style.find(qn("w:pPr"))
    if ppr is not None:
        for b in ppr.findall(qn("w:pBdr")):
            ppr.remove(b)                       # Word's Title style draws a blue rule; remove it
    return doc


def new(title: str, landscape: bool = False, subtitle: str | None = None) -> Document:
    """A project document: its name, the project title with its status, and the team."""
    doc = base(landscape)
    p = doc.add_paragraph(style="Title")
    _font(p.add_run(title), 18, bold=True)
    p = doc.add_paragraph()
    _font(p.add_run(PROJECT_TITLE), 11, italic=True)
    _font(p.add_run(f" ({TITLE_STATUS})"), 9)
    p = doc.add_paragraph()
    _font(p.add_run(TEAM), 10)
    if subtitle:
        p = doc.add_paragraph()
        _font(p.add_run(subtitle), 10, italic=True)
    return doc


def heading(doc, text: str, level: int = 1):
    h = doc.add_heading(level=level)
    _font(h.add_run(text), {1: 14, 2: 12, 3: 11}.get(level, 11), bold=True)
    return h


def para(doc, text: str, bold: bool = False, italic: bool = False, size: float = 11, align=None):
    """A paragraph; **two stars** mark bold spans, *one star* and `backticks` italic ones."""
    p = doc.add_paragraph()
    for part, b, i in runs(text):
        _font(p.add_run(part), size, bold=b or bold, italic=i or italic)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def bullets(doc, items: list[str], numbered: bool = False):
    for it in items:
        p = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
        for part, b, i in runs(it):
            _font(p.add_run(part), 11, bold=b, italic=i)


def table(doc, header: list[str], rows: list[list], widths_cm: list[float] | None = None, size: float = 9.5,
          pad_cm: float | None = None):
    """The header repeats on every page and no row is split. `pad_cm`: space beside the text (Word's default is 0.19)."""
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h in zip(t.rows[0].cells, header):
        c.text = ""
        _font(c.paragraphs[0].add_run(str(h)), size, bold=True)
        _shade(c, "D9D9D9")
    for r in rows:
        cells = t.add_row().cells
        for c, v in zip(cells, r):
            c.text = ""
            lines = "" if v is None else str(v)
            for k, line in enumerate(lines.split("\n")):
                para_ = c.paragraphs[0] if k == 0 else c.add_paragraph()
                _font(para_.add_run(line), size)
    for k, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if k == 0:
            trpr.append(OxmlElement("w:tblHeader"))
    _borders(t)
    if pad_cm is not None:
        _padding(t, pad_cm)
    if widths_cm:
        t.autofit = False
        for i, w in enumerate(widths_cm):
            t.columns[i].width = Cm(w)
        for row in t.rows:
            for c, w in zip(row.cells, widths_cm):
                c.width = Cm(w)
    doc.add_paragraph()
    return t


def _borders(t):
    """Explicit black single borders on every edge and inner line."""
    tblpr = t._tbl.tblPr
    for old in tblpr.findall(qn("w:tblBorders")):
        tblpr.remove(old)
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        b.append(e)
    after = [e for e in tblpr if e.tag in {qn(f"w:{n}") for n in ("shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption")}]
    after[0].addprevious(b) if after else tblpr.append(b)                    # the schema fixes this order


def _padding(t, cm: float):
    mar = OxmlElement("w:tblCellMar")
    for side in ("left", "right"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(round(cm * 567)))
        e.set(qn("w:type"), "dxa")
        mar.append(e)
    look = t._tbl.tblPr.find(qn("w:tblLook"))
    look.addprevious(mar) if look is not None else t._tbl.tblPr.append(mar)


def _shade(cell, hex_fill: str):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def figure(doc, path: Path, caption: str, width_cm: float = 16.0):
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.keep_with_next = True               # the caption stays with its picture
    p = doc.add_paragraph()
    _font(p.add_run(caption), 9, italic=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def columns(doc, n: int):
    """A continuous section break: what follows is set in `n` columns, on the same page."""
    sect = doc.add_section(WD_SECTION.CONTINUOUS)._sectPr
    for old in sect.findall(qn("w:cols")):
        sect.remove(old)
    cols = OxmlElement("w:cols")
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), "425")
    after = [e for e in sect if e.tag in (qn("w:docGrid"), qn("w:titlePg"), qn("w:vAlign"), qn("w:noEndnote"), qn("w:textDirection"),
                                          qn("w:bidi"), qn("w:rtlGutter"), qn("w:printerSettings"))]
    after[0].addprevious(cols) if after else sect.append(cols)               # the schema fixes this order
    p = [e for e in doc.element.body if e.tag == qn("w:p")][-1]              # python-docx puts the break in an empty paragraph
    prev = p.getprevious()
    if prev is not None and prev.tag == qn("w:p") and prev.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is None:
        prev.get_or_add_pPr().append(p.find(f"{qn('w:pPr')}/{qn('w:sectPr')}"))
        doc.element.body.remove(p)                                           # so that it does not show as a blank line


def save(doc, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return path


def check_black(path: Path) -> list[str]:
    """Problems found: any run with a non-black colour, a non-Times font, or a hyperlink element."""
    from docx import Document as D

    doc = D(str(path))
    bad = []
    body = doc.element.body
    if body.findall(".//" + qn("w:hyperlink")):
        bad.append("hyperlink element")
    for r in body.iter(qn("w:r")):
        rpr = r.find(qn("w:rPr"))
        if rpr is None:
            continue
        col = rpr.find(qn("w:color"))
        if col is not None and col.get(qn("w:val")) not in ("000000", "auto"):
            bad.append(f"colour {col.get(qn('w:val'))}")
        f = rpr.find(qn("w:rFonts"))
        if f is not None and f.get(qn("w:ascii")) not in (None, FONT):
            bad.append(f"font {f.get(qn('w:ascii'))}")
    return sorted(set(bad))
