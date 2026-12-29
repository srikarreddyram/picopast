"""Puts a manuscript together: text with citation keys, equations, tables and figures become one Word file in the form journals ask for
(line numbers, wide spacing, author-year citations, a reference list with links).

    python -m picopast.two_extremes.manuscript TEXT.py OUT.docx [FIGURES]

With FIGURES, a folder, every figure is also copied there under its number in the paper, for the upload. TEXT.py defines ``build(p: Paper)`` and takes its numbers from the saved results. The text itself is not in this repository.

Marks inside a text: ``[@key; @key]`` or ``[e.g. @key]`` a citation in brackets, ``@key`` one in the sentence, ``*italic*``, ``**bold**``,
``_{sub}`` and ``^{super}``. ``**[Authors: ...]**`` is something the authors must still fill in; it is marked yellow.
A text that sets ``PREFIX = "S"`` gets Figure S1, Table S1 and so on.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from picopast.review1 import docx_util as W

REFERENCES = Path("docs/paper/references.json")
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
INLINE = re.compile(r"(\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\})")
CITED = re.compile(r"\[([^\[\]]*@[^\[\]]*)\]|@([a-z]+[0-9]*[a-z_]*[0-9]*)")
KEY = re.compile(r"@([a-z]+[0-9]*[a-z_]*[0-9]*)")


# ---------------------------------------------------------------- references

class References:
    """Author-year citations. Works of the same authors and year get a, b in the order of their titles, among those cited (``among``; all if not given)."""

    def __init__(self, path: Path = REFERENCES, among: list[str] | None = None):
        self.all = json.loads(path.read_text())
        self.among = set(self.all if among is None else among)
        self.used: list[str] = []

    def names(self, key: str) -> str:
        a = [x[0] for x in self.all[key]["authors"]]
        return a[0] if len(a) == 1 else f"{a[0]} and {a[1]}" if len(a) == 2 else f"{a[0]} et al."

    def year(self, key: str) -> str:
        same = sorted((k for k in self.among | {key} if self.names(k) == self.names(key) and self.all[k]["year"] == self.all[key]["year"]),
                      key=lambda k: self.all[k]["title"].lower())
        return f"{self.all[key]['year']}{'abcdef'[same.index(key)] if len(same) > 1 else ''}"

    def cite(self, text: str) -> str:
        def one(m: re.Match) -> str:
            for k in KEY.findall(m.group(0)):
                if k not in self.all:
                    raise KeyError(f"unknown reference {k}")
                if k not in self.used:
                    self.used.append(k)
            if m.group(2):
                return f"{self.names(m.group(2))} ({self.year(m.group(2))})"
            parts, last = [], ""
            for piece in m.group(1).split(";"):
                k = KEY.search(piece)
                if k and piece.strip() == k.group(0) and self.names(k.group(1)) == last:                  # Huang et al., 2020, 2021
                    parts[-1] += f", {self.year(k.group(1))}"
                    continue
                parts.append(KEY.sub(lambda k: f"{self.names(k.group(1))}, {self.year(k.group(1))}", piece.strip()))
                last = self.names(k.group(1)) if k else ""
            return "(" + "; ".join(parts) + ")"
        return CITED.sub(one, text)

    def entry(self, key: str) -> str:
        r = self.all[key]
        a = [f"{n}, {i}" if i else n for n, i in r["authors"]]
        if len(a) > 20:
            a = [*a[:19], "…", a[-1]]
        people = a[0] if len(a) == 1 else ", ".join(a[:-1]) + (" " if a[-2] == "…" else ", & ") + a[-1]
        people = people.replace(", …, ", ", … ").replace(", & and others", ", and others")
        text = f"{people} ({self.year(key)}). {r['title'].rstrip('.')}{' [Dataset]' if r.get('kind') == 'dataset' else ''}. *{r['journal']}*"
        if r.get("volume"):
            text += f", *{r['volume']}*"
        if r.get("pages"):
            text += f", {r['pages']}"
        return text + "." + (f" https://doi.org/{r['doi']}" if r.get("doi") else "")

    def sorted(self) -> list[str]:
        return sorted(self.used, key=lambda k: (self.names(k).lower().replace("ö", "o"), self.year(k)))


# ---------------------------------------------------------------- equations (Word's own format)

def run(text: str, upright: bool = False) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;")
    return (f'<m:r>{"<m:rPr><m:sty m:val=" + chr(34) + "p" + chr(34) + "/></m:rPr>" if upright else ""}'
            f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/></w:rPr><m:t xml:space="preserve">{text}</m:t></m:r>')


def sub(base: str, low: str) -> str:
    return f"<m:sSub><m:e>{run(base)}</m:e><m:sub>{run(low)}</m:sub></m:sSub>"


def mean_of(base: str, low: str) -> str:
    bar = f'<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>{run(base)}</m:e></m:bar>'
    return f"<m:sSub><m:e>{bar}</m:e><m:sub>{run(low)}</m:sub></m:sSub>"


def total(low: str, high: str, *inside: str) -> str:
    return (f'<m:nary><m:naryPr><m:chr m:val="∑"/><m:limLoc m:val="undOvr"/>{"" if high else "<m:supHide m:val=" + chr(34) + "1" + chr(34) + "/>"}</m:naryPr>'
            f'<m:sub>{run(low)}</m:sub><m:sup>{run(high) if high else ""}</m:sup><m:e>{"".join(inside)}</m:e></m:nary>')


def over(top: str, bottom: str) -> str:
    return f"<m:f><m:num>{top}</m:num><m:den>{bottom}</m:den></m:f>"


# ---------------------------------------------------------------- the document

class Paper:
    """A Word file under construction. Figures, tables and equations are numbered in the order they come."""

    def __init__(self, line_numbers: bool = True, prefix: str = "", cited: list[str] | None = None):
        self.refs, self.doc, self.prefix = References(among=cited), W.base(margins=(2.5, 2.5)), prefix
        self.count = {"Figure": 0, "Table": 0, "Equation": 0}
        self.pictures: list[Path] = []
        normal = self.doc.styles["Normal"].paragraph_format
        normal.space_after = Pt(8)
        sect = self.doc.sections[0]
        if line_numbers:
            n = OxmlElement("w:lnNumType")
            n.set(qn("w:countBy"), "1")
            n.set(qn("w:restart"), "continuous")
            sect._sectPr.find(qn("w:pgMar")).addnext(n)
        self._page_number(sect.footer.paragraphs[0])

    def _page_number(self, p) -> None:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            r = p.add_run()
            W._font(r, 10)
            if kind:
                e = OxmlElement("w:fldChar")
                e.set(qn("w:fldCharType"), kind)
            else:
                e = OxmlElement("w:instrText")
                e.set(qn("xml:space"), "preserve")
                e.text = text
            r._element.append(e)

    def _runs(self, p, text: str, size: float, bold: bool = False) -> None:
        for part in INLINE.split(self.refs.cite(text)):
            if not part:
                continue
            kind = part[:2] if part[:2] in ("**", "_{", "^{") else part[0] if part[0] == "*" and part[-1] == "*" and len(part) > 2 else ""
            inner = part[2:-2] if kind == "**" else part[2:-1] if kind in ("_{", "^{") else part[1:-1] if kind == "*" else part
            r = p.add_run(inner)
            W._font(r, size, bold=bold or kind == "**", italic=kind == "*")
            if kind == "_{":
                r.font.subscript = True
            elif kind == "^{":
                r.font.superscript = True
            elif inner.startswith("[Authors"):
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW

    def title(self, text: str) -> None:
        p = self.doc.add_paragraph()
        self._runs(p, text, 16, bold=True)
        p.paragraph_format.space_after = Pt(12)

    def heading(self, text: str, level: int = 1) -> None:
        h = W.heading(self.doc, text, level)
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(14 if level == 1 else 10), Pt(4)
        h.paragraph_format.keep_with_next = True

    def text(self, *paragraphs: str, size: float = 12, spacing: float = 1.5) -> None:
        for t in paragraphs:
            p = self.doc.add_paragraph()
            self._runs(p, " ".join(t.split()), size)
            p.paragraph_format.line_spacing_rule, p.paragraph_format.line_spacing = WD_LINE_SPACING.MULTIPLE, spacing

    def bullets(self, items: list[str], size: float = 12) -> None:
        for t in items:
            p = self.doc.add_paragraph(style="List Bullet")
            self._runs(p, " ".join(t.split()), size)
            p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(3), 1.25

    def equation(self, *parts: str) -> int:
        """Centred, with its number at the right margin."""
        self.count["Equation"] += 1
        n = self.count["Equation"]
        width = self.doc.sections[0].page_width - self.doc.sections[0].left_margin - self.doc.sections[0].right_margin
        p = self.doc.add_paragraph()
        stops = p.paragraph_format.tab_stops
        from docx.enum.text import WD_TAB_ALIGNMENT
        stops.add_tab_stop(int(width / 2), WD_TAB_ALIGNMENT.CENTER)
        stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
        W._font(p.add_run("\t"), 12)
        p._p.append(parse_xml(f'<m:oMath xmlns:m="{M}" xmlns:w="{WORD}">{"".join(parts)}</m:oMath>'))
        W._font(p.add_run(f"\t({n})"), 12)
        return n

    def _caption(self, kind: str, text: str, after: float):
        self.count[kind] += 1
        p = self.doc.add_paragraph()
        self._runs(p, f"**{kind} {self.prefix}{self.count[kind]}.** " + " ".join(text.split()), 10.5)
        p.paragraph_format.space_after = Pt(after)
        return p

    def figure(self, path: Path, caption: str, width_cm: float = 16.0) -> None:
        self.doc.add_picture(str(path), width=Cm(width_cm))
        pic = self.doc.paragraphs[-1]
        pic.alignment, pic.paragraph_format.keep_with_next = WD_ALIGN_PARAGRAPH.CENTER, True
        self._caption("Figure", caption, 14)
        self.pictures.append(path)

    def table(self, header: list[str], rows: list[list], caption: str, widths_cm: list[float] | None = None, size: float = 9.5) -> None:
        """An interval in square brackets goes on a line of its own, so that it is never broken in the middle. A table of up to ten rows stays
        on one page with its caption."""
        f = self._caption("Table", caption, 4).paragraph_format
        f.keep_with_next = f.keep_together = True
        rows = [[str(c).replace(" [", "\n[") for c in r] for r in rows]
        t = W.table(self.doc, header, rows, widths_cm, size)
        for k, row in enumerate(t.rows):
            for cell in row.cells:
                cell.paragraphs[0].paragraph_format.keep_with_next = k == 0 or k < len(rows) <= 10
                if INLINE.search(cell.text):
                    text, p = cell.text, cell.paragraphs[0]
                    for r in p.runs:
                        p._p.remove(r._r)
                    self._runs(p, text, size, bold=k == 0)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)

    def reference_list(self) -> None:
        for k in self.refs.sorted():
            p = self.doc.add_paragraph()
            for part in INLINE.split(self.refs.entry(k)):
                if part:
                    it = len(part) > 2 and part[0] == part[-1] == "*"
                    W._font(p.add_run(part[1:-1] if it else part), 11, italic=it)
            f = p.paragraph_format
            f.left_indent, f.first_line_indent, f.space_after = Cm(1.0), Cm(-1.0), Pt(5)

    def words(self) -> int:
        return sum(len(p.text.split()) for p in self.doc.paragraphs)

    def save(self, path: Path) -> Path:
        return W.save(self.doc, path)

    def figure_files(self, folder: Path) -> list[Path]:
        """Every figure as a file of its own, named by its number in the paper: the PDF if there is one. The files in ``figures/`` have
        numbers from the order in which they were made."""
        folder.mkdir(parents=True, exist_ok=True)
        out = []
        for k, picture in enumerate(self.pictures, 1):
            best = pdf if (pdf := picture.with_suffix(".pdf")).exists() else picture
            out.append(Path(shutil.copyfile(best, folder / f"Figure_{self.prefix}{k}{best.suffix}")))
        return out


def load_text(path: Path) -> tuple[Callable[[Paper], None], str]:
    """The text's ``build`` and the letter before its figure and table numbers."""
    space: dict = {"__name__": "text", "__file__": str(path)}
    exec(compile(path.read_text(), str(path), "exec"), space)                       # our own file, named by the caller
    return space["build"], space.get("PREFIX", "")


def main(argv: list[str]) -> int:
    build, prefix = load_text(Path(argv[0]))
    draft = Paper(prefix=prefix)
    build(draft)                                                                    # shows which works are cited, and so which years need a letter
    p = Paper(prefix=prefix, cited=draft.refs.used)
    build(p)
    out = p.save(Path(argv[1]))
    if len(argv) > 2:
        p.figure_files(Path(argv[2]))
    print(f"{out}: {p.words():,} words, {len(p.refs.used)} references, {p.count}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
