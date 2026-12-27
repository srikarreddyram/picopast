"""A small layout engine for the Review I deck, on top of python-pptx.

Every slide has a real title, Times New Roman, black text, a slide number and speaker notes. Positions are in centimetres.
Text is measured with the real font before it is placed: a box that is too small, a shape off the slide or two shapes on top
of each other raise ``LayoutError`` with the slide's title, so a deck with cut-off text cannot be written.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

FONT = "Times New Roman"
WIDE, TALL = 33.867, 19.05                                   # 16:9
MARGIN = 1.3
BODY_W = WIDE - 2 * MARGIN
TOP, BOTTOM = 3.0, 17.75                                     # the area between the title and the footer
TITLE_PT = 30
TINT = {"heat": "FBE3D8", "storm": "DCE9F9", "plain": "F0EFEB"}      # heat orange, storm blue and grey, light enough for black text
RULE = "B9B7AE"
CELL = 0.3                                                   # space left and right of the text in a table cell
PT = 2.54 / 72                                               # one point in cm
LINE = 1.19                                                  # line height of Times New Roman, with a little slack
MARK = re.compile(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)")


class LayoutError(RuntimeError):
    """Something on a slide does not fit."""


# ---------------------------------------------------------------- measuring text

@lru_cache(maxsize=64)
def _face(bold: bool, italic: bool):
    from matplotlib import font_manager
    from PIL import ImageFont

    path = font_manager.findfont(font_manager.FontProperties(family=FONT, weight="bold" if bold else "normal",
                                                             style="italic" if italic else "normal"))
    return ImageFont.truetype(path, 200)


@lru_cache(maxsize=20000)
def _width(text: str, bold: bool, italic: bool) -> float:
    """Width in points at 1 pt."""
    return _face(bold, italic).getlength(text) / 200


def runs(text: str) -> list[tuple[str, bool, bool]]:
    """'a **b** *c*' -> [('a ', False, False), ('b', True, False), (' ', ..), ('c', False, True)]. A `command` is italic too."""
    out = []
    for part in MARK.split(text):
        if part.startswith("**"):
            out.append((part[2:-2], True, False))
        elif part.startswith(("*", "`")) and len(part) > 2:
            out.append((part[1:-1], False, True))
        elif part:
            out.append((part, False, False))
    return out


def count_lines(text: str, width_cm: float, size: float, bold: bool = False) -> int:
    room, n, x = width_cm / PT / size, 1, 0.0
    for part, b, i in runs(text):
        for word in re.findall(r"\S+\s*|\s+", part):
            w = _width(word.rstrip(), b or bold, i)
            if x and x + w > room:
                n, x = n + 1, 0.0
            if w > room:
                raise LayoutError(f"the word \"{word.strip()}\" is wider than its box")
            x += _width(word, b or bold, i)
    return n


def text_height(paragraphs: list[str], width_cm: float, size: float, gap: float = 6, bold: bool = False) -> float:
    """Height in cm of paragraphs set at `size` points with `gap` points between them. '- ' starts a bullet."""
    h = 0.0
    for p in paragraphs:
        bullet = p.startswith("- ")
        h += count_lines(p[2:] if bullet else p, width_cm - (0.65 if bullet else 0), size, bold) * size * LINE
    return (h + gap * (len(paragraphs) - 1)) * PT


# ---------------------------------------------------------------- the deck

class Deck:
    def __init__(self):
        from pptx import Presentation
        from pptx.util import Cm

        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Cm(WIDE), Cm(TALL)
        self.sections: list[tuple[str, int]] = []
        self.layout = self.prs.slide_layouts[5]                                  # "Title Only"
        t = self.layout.placeholders[0]
        t.left, t.top, t.width, t.height = Cm(MARGIN), Cm(0.95), Cm(BODY_W), Cm(1.5)
        for ph in list(self.layout.placeholders)[1:]:                            # date, footer, number: we write our own
            ph._element.getparent().remove(ph._element)
        self._theme()

    def _theme(self):
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT

        part = self.prs.slide_master.part.part_related_by(RT.THEME)
        xml = part.blob.decode("utf-8")
        part._blob = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', rf"\g<1>{FONT}", xml).encode("utf-8")

    def section(self, name: str):
        self.sections.append((name, len(self.prs.slides)))

    def slide(self, title: str, notes: str, source: str = "", lines: int = 1, number: bool = True) -> Slide:
        return Slide(self, title, notes, source, lines, number)

    def save(self, path: Path) -> Path:
        self._list_notes_master()
        self._write_sections()
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))
        return path

    def _list_notes_master(self):
        """python-pptx leaves this entry out; without it Quick Look (and other Apple importers) refuse a deck with notes."""
        from lxml import etree
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT

        p, r = self.prs.element.nsmap["p"], "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        rid = [k for k, rel in self.prs.part.rels.items() if rel.reltype == RT.NOTES_MASTER]
        if rid and self.prs.element.find(f"{{{p}}}notesMasterIdLst") is None:
            lst = etree.Element(f"{{{p}}}notesMasterIdLst")
            etree.SubElement(lst, f"{{{p}}}notesMasterId").set(f"{{{r}}}id", rid[0])
            self.prs.element.find(f"{{{p}}}sldMasterIdLst").addnext(lst)

    def _write_sections(self):
        """PowerPoint sections, so the team can move a whole part of the deck at once."""
        from lxml import etree

        if not self.sections:
            return
        ids = [s.get("id") for s in self.prs.slides._sldIdLst]
        p14, p = "http://schemas.microsoft.com/office/powerpoint/2010/main", self.prs.element.nsmap["p"]
        ends = [start for _, start in self.sections[1:]] + [len(ids)]
        lst = etree.Element(f"{{{p14}}}sectionLst", nsmap={"p14": p14})
        for k, ((name, a), b) in enumerate(zip(self.sections, ends), 1):
            sec = etree.SubElement(lst, f"{{{p14}}}section", name=name, id=f"{{00000000-0000-4000-8000-{k:012d}}}")
            inner = etree.SubElement(sec, f"{{{p14}}}sldIdLst")
            for i in ids[a:b]:
                etree.SubElement(inner, f"{{{p14}}}sldId", id=i)
        ext_lst = self.prs.element.find(f"{{{p}}}extLst")
        if ext_lst is None:
            ext_lst = etree.SubElement(self.prs.element, f"{{{p}}}extLst")
        ext = etree.SubElement(ext_lst, f"{{{p}}}ext", uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}")
        ext.append(lst)


class Slide:
    def __init__(self, deck: Deck, title: str, notes: str, source: str, lines: int, number: bool):
        from pptx.util import Cm

        self.deck, self.title, self.taken = deck, title, []
        self.s = deck.prs.slides.add_slide(deck.layout)
        if count_lines(title, BODY_W, TITLE_PT, bold=True) > lines:
            raise LayoutError(f"title too long for {lines} line(s): \"{title}\"")
        box = self.s.shapes.title
        if lines > 1:
            box.left, box.top, box.width, box.height = Cm(MARGIN), Cm(0.95), Cm(BODY_W), Cm(1.35 * lines)
        self._claim(MARGIN, 0.95, BODY_W, 1.35 * lines, "the title")
        self._fill(box.text_frame, [title], TITLE_PT, bold=True, anchor="top")
        if source:
            self.text(MARGIN, 18.0, BODY_W - 2.5, [source], size=11, h=0.65)
        if number:
            self._number()
        self.s.notes_slide.notes_text_frame.text = notes

    # -- placing

    def _claim(self, x: float, y: float, w: float, h: float, what: str, over: bool = False):
        if x < -0.01 or y < -0.01 or x + w > WIDE + 0.01 or y + h > TALL + 0.01:
            raise LayoutError(f"\"{self.title}\": {what} runs off the slide")
        for x2, y2, w2, h2, other in self.taken:
            if not over and x + 0.02 < x2 + w2 and x2 + 0.02 < x + w and y + 0.02 < y2 + h2 and y2 + 0.02 < y + h:
                raise LayoutError(f"\"{self.title}\": {what} lies on top of {other}")
        self.taken.append((x, y, w, h, what))

    def _fill(self, frame, paragraphs: list[str], size: float, bold: bool = False, align: str = "left", gap: float = 6,
              margin: float = 0.0, anchor: str = "top"):
        from pptx.dml.color import RGBColor
        from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
        from pptx.util import Cm, Pt

        frame.word_wrap, frame.auto_size = True, MSO_AUTO_SIZE.NONE
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = Cm(margin)
        frame.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}[anchor]
        for k, text in enumerate(paragraphs):
            p = frame.paragraphs[0] if k == 0 else frame.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
            p.space_after = Pt(gap if k < len(paragraphs) - 1 else 0)
            if text.startswith("- "):
                text = text[2:]
                _bullet(p)
            for part, b, i in runs(text):
                r = p.add_run()
                r.text = part
                f = r.font
                f.name, f.size, f.bold, f.italic, f.color.rgb = FONT, Pt(size), b or bold, i, RGBColor(0, 0, 0)

    def text(self, x: float, y: float, w: float, paragraphs: list[str], size: float = 18, h: float | None = None,
             align: str = "left", bold: bool = False, gap: float = 6, anchor: str = "top", over: bool = False) -> float:
        """A text box; returns the y where it ends. Without `h` it is as tall as its text."""
        from pptx.util import Cm

        need = text_height(paragraphs, w, size, gap, bold)
        h = need if h is None else h
        if need > h + 0.01:
            raise LayoutError(f"\"{self.title}\": text needs {need:.1f} cm but has {h:.1f}: {paragraphs[0][:50]}")
        self._claim(x, y, w, h, f"the text \"{paragraphs[0][:30]}\"", over)
        self._fill(self.s.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h)).text_frame, paragraphs, size, bold, align, gap,
                   anchor=anchor)
        return y + h

    def card(self, x: float, y: float, w: float, h: float, paragraphs: list[str], tint: str = "plain", size: float = 18,
             gap: float = 6, anchor: str = "middle", align: str = "left", dashed: bool = False) -> float:
        """A tinted, rounded box with its text inside."""
        from pptx.dml.color import RGBColor
        from pptx.enum.dml import MSO_LINE
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.util import Cm, Pt

        pad = 0.45
        need = text_height(paragraphs, w - 2 * pad, size, gap) + 2 * pad
        if need > h + 0.01:
            raise LayoutError(f"\"{self.title}\": a card needs {need:.1f} cm but has {h:.1f}: {paragraphs[0][:50]}")
        self._claim(x, y, w, h, f"the card \"{paragraphs[0][:30]}\"")
        c = self.s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
        c.adjustments[0] = min(0.25 / min(w, h), 0.5)
        c.shadow.inherit = False
        style = c._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
        c._element.remove(style)                                                 # its default text is white: typed-in text would vanish
        if dashed:
            c.fill.background()
            c.line.color.rgb, c.line.width, c.line.dash_style = RGBColor(0, 0, 0), Pt(1.25), MSO_LINE.DASH
        else:
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor.from_string(TINT[tint])
            c.line.fill.background()
        self._fill(c.text_frame, paragraphs, size, gap=gap, margin=pad, anchor=anchor, align=align)
        return y + h

    def picture(self, path: Path, x: float, y: float, w: float, h: float, alt: str, align: str = "center") -> tuple[float, ...]:
        """An image fitted inside a box with its shape kept; returns the rectangle it fills."""
        from PIL import Image
        from pptx.util import Cm

        with Image.open(path) as im:
            ratio = im.width / im.height
        fw, fh = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
        fx = x + {"left": 0, "center": (w - fw) / 2, "right": w - fw}[align]
        self._claim(fx, y, fw, fh, f"the picture {Path(path).name}")
        pic = self.s.shapes.add_picture(str(path), Cm(fx), Cm(y), Cm(fw), Cm(fh))
        pic._element.nvPicPr.cNvPr.set("descr", alt)
        return fx, y, fw, fh

    def table(self, x: float, y: float, widths: list[float], header: list[str], rows: list[list], size: float = 15,
              pad: float = 0.13, tall: float = 0.0, bold_first: bool = False) -> float:
        """A native table with thin rules between rows; returns the y where it ends."""
        from pptx.util import Cm

        body = [[str(v) for v in r] for r in rows]
        inner = [w - 2 * CELL for w in widths]
        heights = []
        for k, r in enumerate([header] + body):
            need = max(text_height(v.split("\n"), w, size, 2, bold=k == 0 or (bold_first and j == 0))
                       for j, (v, w) in enumerate(zip(r, inner)))
            heights.append(max(need + 2 * pad, tall if k else 0))
        total = sum(heights)
        if y + total > BOTTOM + 0.05:
            raise LayoutError(f"\"{self.title}\": the table needs {total:.1f} cm but has {BOTTOM - y:.1f}")
        self._claim(x, y, sum(widths), total, "the table")
        shape = self.s.shapes.add_table(len(body) + 1, len(header), Cm(x), Cm(y), Cm(sum(widths)), Cm(total))
        t = shape.table
        style = t._tbl.tblPr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId")
        style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"                    # "No Style, No Grid"
        t.horz_banding = False
        for j, w in enumerate(widths):
            t.columns[j].width = Cm(w)
        for i, r in enumerate([header] + body):
            t.rows[i].height = Cm(heights[i])
            for j, v in enumerate(r):
                c = t.cell(i, j)
                self._fill(c.text_frame, v.split("\n"), size, bold=i == 0 or (bold_first and j == 0), gap=2)
                c.margin_left = c.margin_right = Cm(CELL)
                c.margin_top = c.margin_bottom = Cm(pad)
                _cell(c, TINT["plain"] if i == 0 else None)
        return y + total

    def bars(self, x: float, y: float, w: float, h: float, categories: list[str], series: list[tuple[str, list[float], str]],
             alt: str, size: float = 14):
        """A native stacked bar chart with its values written on the bars."""
        from pptx.chart.data import CategoryChartData
        from pptx.dml.color import RGBColor
        from pptx.enum.chart import (
            XL_CHART_TYPE,
            XL_LABEL_POSITION,
            XL_LEGEND_POSITION,
            XL_TICK_LABEL_POSITION,
        )
        from pptx.util import Cm, Pt

        self._claim(x, y, w, h, "the chart")
        data = CategoryChartData()
        data.categories = categories
        for name, values, _ in series:
            data.add_series(name, values)
        frame = self.s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED, Cm(x), Cm(y), Cm(w), Cm(h), data)
        frame._element.nvGraphicFramePr.cNvPr.set("descr", alt)
        c = frame.chart
        c.font.name, c.font.size, c.font.color.rgb = FONT, Pt(size), RGBColor(0, 0, 0)
        c.has_legend, c.has_title = True, False
        c.legend.position, c.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
        c.value_axis.visible, c.value_axis.has_major_gridlines = False, False
        c.category_axis.format.line.fill.background()
        c.category_axis.reverse_order = True
        c.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        plot = c.plots[0]
        plot.gap_width, plot.overlap = 45, 100
        for s, (_, _, colour) in zip(plot.series, series):
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = RGBColor.from_string(colour)
            s.format.line.color.rgb, s.format.line.width = RGBColor(255, 255, 255), Pt(1.5)
            labels = s.data_labels
            labels.show_value, labels.number_format, labels.number_format_is_linked = True, "0;;;", False
            labels.position = XL_LABEL_POSITION.CENTER
            labels.font.name, labels.font.size, labels.font.color.rgb = FONT, Pt(size), RGBColor(0, 0, 0)

    def _number(self):
        from lxml import etree
        from pptx.util import Cm

        self._claim(WIDE - MARGIN - 1.6, 18.0, 1.6, 0.65, "the slide number")
        box = self.s.shapes.add_textbox(Cm(WIDE - MARGIN - 1.6), Cm(18.0), Cm(1.6), Cm(0.65)).text_frame
        self._fill(box, ["#"], 12, align="right")
        r = box.paragraphs[0].runs[0]._r
        a = "http://schemas.openxmlformats.org/drawingml/2006/main"
        fld = etree.Element(f"{{{a}}}fld", id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
        for child in list(r):
            fld.append(child)
        r.getparent().replace(r, fld)
        fld.find(f"{{{a}}}t").text = str(len(self.deck.prs.slides))


def _bullet(paragraph):
    from lxml import etree

    a = "http://schemas.openxmlformats.org/drawingml/2006/main"
    ppr = paragraph._p.get_or_add_pPr()
    ppr.set("marL", str(int(0.65 * 360000)))
    ppr.set("indent", str(-int(0.65 * 360000)))
    etree.SubElement(etree.SubElement(ppr, f"{{{a}}}buClr"), f"{{{a}}}srgbClr", val="000000")
    etree.SubElement(ppr, f"{{{a}}}buFont", typeface="Arial")
    etree.SubElement(ppr, f"{{{a}}}buChar", char="•")


def _cell(cell, fill: str | None):
    """A cell with a thin rule below it and, for the header, a light fill."""
    from lxml import etree
    from pptx.dml.color import RGBColor

    a = "http://schemas.openxmlformats.org/drawingml/2006/main"
    pr = cell._tc.get_or_add_tcPr()
    ln = etree.SubElement(pr, f"{{{a}}}lnB", w="9525", cap="flat", cmpd="sng", algn="ctr")
    etree.SubElement(etree.SubElement(ln, f"{{{a}}}solidFill"), f"{{{a}}}srgbClr", val=RULE)
    if fill:
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(fill)


# ---------------------------------------------------------------- checking a finished file

def check(path: Path) -> list[str]:
    """Fonts and colours that break the review's style, shapes that leave the slide, and notes a Mac could not open."""
    from pptx import Presentation

    prs, bad = Presentation(str(path)), set()
    if any(s.has_notes_slide for s in prs.slides) and prs.element.find(f"{{{prs.element.nsmap['p']}}}notesMasterIdLst") is None:
        bad.add("the notes master is not listed")

    def frames(shape):
        if shape.has_text_frame:
            yield shape.text_frame
        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                for c in row.cells:
                    yield c.text_frame
    for n, s in enumerate(prs.slides, 1):
        if s.shapes.title is None or not s.shapes.title.text_frame.text.strip():
            bad.add(f"slide {n} has no title")
        for sh in s.shapes:
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > prs.slide_width + 400 or \
                    sh.top + sh.height > prs.slide_height + 400:
                bad.add(f"slide {n}: {sh.name} leaves the slide")
            for f in frames(sh):
                for r in (r for p in f.paragraphs for r in p.runs):
                    if r.font.name not in (None, FONT):
                        bad.add(f"font {r.font.name}")
                    if r.font.color and r.font.color.type is not None and str(r.font.color.rgb) != "000000":
                        bad.add(f"colour {r.font.color.rgb}")
    return sorted(bad)
