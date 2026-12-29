"""One text, two files: the conference paper as a Word document and as LaTeX, both in IEEE's two-column layout on A4.

    python -m picopast.conference.paper TEXT.py FOLDER

TEXT.py defines ``build(p: Paper)`` and takes its numbers from the saved results; the text itself is not in this repository. FOLDER gets
``paper.docx`` (to edit), ``paper.pdf``, ``latex/`` and, for Overleaf, the same sources in ``latex.zip``.

Marks inside a text: ``[@key; @key]`` a citation, numbered in the order the works appear; ``<fig:name>``, ``<tab:name>``, ``<eq:name>`` a
reference to a figure, table or equation; ``*italic*``, ``**bold**``, ``_{sub}``, ``^{super}``, ``$x_{i}$`` simple mathematics, `` `address` ``
something that may break anywhere; ``[Authors: ...]`` what the authors must still fill in, marked yellow.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from picopast.review1 import docx_util as W
from picopast.two_extremes.manuscript import WORD, M, load_text

BANK = Path("docs/paper/references.json")
MORE = Path("docs/paper/references_conference.json")
SIDE, TOP, BOTTOM, GAP = 1.43, 1.9, 4.3, 0.42                   # cm, IEEE's A4 page
COLUMN = (21.0 - 2 * SIDE - GAP) / 2
KINDS = ("fig", "tab", "eq")
MARK = re.compile(r"(\[@[^\]]+\]|\[Authors: [^\]]+\]|<(?:fig|tab|eq):[\w-]+>|\$[^$]+\$|`[^`]+`|\*\*.+?\*\*|\*.+?\*|_\{.+?\}|\^\{.+?\})")
KEY = re.compile(r"@([a-z]+[0-9]*[a-z_]*[0-9]*)")
TOGETHER = re.compile(r"(?<=\d) (?=(?:°C|km|m|kt|points|million|days|stations|storms|SD)\b)|(?<=ρ) (?=[−\d])")      # never parted at the end of a line
ROMAN = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
#: names of journals as IEEE shortens them; a journal that is missing here is an error
SHORT = {
    "Progress in Oceanography": "Prog. Oceanogr.", "Journal of Climate": "J. Climate", "Sensors": "Sensors", "Biogeosciences": "Biogeosciences", "Science": "Science",
    "Bulletin of the American Meteorological Society": "Bull. Amer. Meteorol. Soc.", "Nature Communications": "Nat. Commun.", "Science Advances": "Sci. Adv.",
    "Marine Pollution Bulletin": "Mar. Pollut. Bull.", "npj Climate and Atmospheric Science": "npj Clim. Atmos. Sci.", "Frontiers in Climate": "Front. Climate",
    "Global Biogeochemical Cycles": "Global Biogeochem. Cycles", "Geophysical Research Letters": "Geophys. Res. Lett.", "Optics Express": "Opt. Express",
    "Ocean Science": "Ocean Sci.", "Ecology and Evolution": "Ecol. Evol.", "Environmental Research": "Environ. Res.", "Nature Climate Change": "Nat. Climate Change",
    "Environmental Research Letters": "Environ. Res. Lett.", "Journal of Physical Oceanography": "J. Phys. Oceanogr.", "Nature": "Nature",
    "Scandinavian Journal of Statistics": "Scand. J. Statist.", "Monthly Weather Review": "Mon. Weather Rev.", "Remote Sensing": "Remote Sens.",
    "Journal of Geophysical Research: Oceans": "J. Geophys. Res. Oceans", "Ecological Informatics": "Ecol. Inform."}


# ---------------------------------------------------------------- references

def bank() -> dict:
    """The checked references: those of the journal paper, and those that only this one needs."""
    return json.loads(BANK.read_text()) | (json.loads(MORE.read_text()) if MORE.exists() else {})


def ieee(r: dict) -> str:
    """One entry of the reference list. Up to six authors are named, more become "et al."."""
    a = [f"{i} {n}".strip() for n, i in r["authors"]]
    who = f"{a[0]} et al." if len(a) > 6 else a[0] if len(a) == 1 else " and ".join(a) if len(a) == 2 else f"{', '.join(a[:-1])}, and {a[-1]}"
    doi = f", doi: `{r['doi']}`" if r.get("doi") else ""
    title, year = r["title"].rstrip("."), r["year"]
    if r.get("kind") == "dataset":
        return f"{who}, {year}, “{title},” {r['journal']}{doi}."
    if r.get("kind") == "proceedings":
        return f"{who}, “{title},” in *{r['journal']}*, vol. {r['volume']}, {year}, pp. {r['pages']}."
    if r.get("kind") == "preprint":
        return f"{who}, “{title},” {year}, {r['journal']}:{r['doi'].split('.', 2)[-1]}."
    if r["journal"] not in SHORT:
        raise KeyError(f"no short name for the journal {r['journal']}")
    volume, issue = re.fullmatch(r"([^()]*)(?:\((.+)\))?", str(r["volume"])).groups()
    where = f"pp. {r['pages']}" if "–" in r["pages"] else f"Art. no. {r['pages']}"
    return f"{who}, “{title},” *{SHORT[r['journal']]}*, vol. {volume}{f', no. {issue}' if issue else ''}, {where}, {year}."


def ranges(numbers: list[int]) -> str:
    """[1, 3, 4, 5] -> '[1], [3]–[5]'."""
    out, n, i = [], sorted(set(numbers)), 0
    while i < len(n):
        j = i
        while j + 1 < len(n) and n[j + 1] == n[j] + 1:
            j += 1
        out += [f"[{n[i]}]–[{n[j]}]"] if j - i > 1 else [f"[{k}]" for k in n[i:j + 1]]
        i = j + 1
    return ", ".join(out)


# ---------------------------------------------------------------- the text

def tidy(text: str) -> str:
    """One space between words, and a number stays with its unit."""
    return TOGETHER.sub("\u00a0", " ".join(text.split()))


class Paper:
    """The paper as a list of blocks. Figures, tables, equations and references get their numbers in the order they come."""

    def __init__(self, refs: dict | None = None):
        self.refs = bank() if refs is None else refs
        self.blocks: list[tuple[str, dict]] = []
        self.order: list[str] = []                              # works, as they are first cited
        self.names: dict[str, list[str]] = {k: [] for k in KINDS}
        self._into = self.blocks

    def _add(self, kind: str, **data) -> None:
        def walk(x):
            if isinstance(x, str):
                for m in MARK.findall(x):
                    if m.startswith("[@"):
                        for key in KEY.findall(m):
                            if key not in self.refs:
                                raise KeyError(f"unknown reference {key}")
                            if key not in self.order:
                                self.order.append(key)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        for v in data.values():
            walk(v)
        self._into.append((kind, data))

    def _name(self, kind: str, name: str) -> str:
        if name in self.names[kind]:
            raise ValueError(f"{kind}:{name} is there twice")
        self.names[kind].append(name)
        return f"{kind}:{name}"

    def number(self, label: str) -> str:
        """'tab:data' -> 'I'."""
        kind, name = label.split(":")
        if name not in self.names[kind]:
            raise KeyError(f"nothing is called {label}")
        n = self.names[kind].index(name) + 1
        return ROMAN[n] if kind == "tab" else str(n)

    def front(self, title: str, authors: list[tuple[str, list[str]]], abstract: str, keywords: str) -> None:
        self._add("front", title=title, authors=authors, abstract=tidy(abstract), keywords=keywords)

    def head(self, text: str, numbered: bool = True) -> None:
        self._add("head", text=text, numbered=numbered)

    def sub(self, text: str) -> None:
        self._add("sub", text=text)

    def text(self, *paragraphs: str) -> None:
        for t in paragraphs:
            self._add("text", text=tidy(t))

    def on(self, text: str) -> None:
        """Goes on after an equation: the same paragraph, so no indent."""
        self._add("on", text=tidy(text))

    def points(self, items: list[str]) -> None:
        self._add("points", items=[tidy(t) for t in items])

    def equation(self, name: str, latex: str, *word: str) -> None:
        """The same equation twice: in LaTeX, and as Word's own format from the helpers in ``two_extremes.manuscript``."""
        self._add("equation", label=self._name("eq", name), latex=latex, word="".join(word))

    def figure(self, name: str, file: Path, caption: str, wide: bool = False) -> None:
        """`file` without its ending: the PDF goes into LaTeX, the PNG into Word."""
        self._add("figure", label=self._name("fig", name), file=Path(file), caption=tidy(caption), wide=wide)

    def table(self, name: str, title: str, header: list[str], rows: list[list], widths: list[float], note: str = "", align: str = "") -> None:
        """`widths` in cm, together at most one column; `align` one letter per column, l or c."""
        if sum(widths) > COLUMN + 0.01 or not len(widths) == len(header) or any(len(r) != len(header) for r in rows):
            raise ValueError(f"table {name}: {len(header)} columns, {sum(widths):.2f} cm")
        self._add("table", label=self._name("tab", name), title=title, header=[str(c) for c in header], rows=[[str(c) for c in r] for r in rows], widths=widths,
                  note=tidy(note), align=align or "l" * len(header))

    def live(self, name: str, table: str, write) -> None:
        """A part that is filled from the scores of the live forecasts and can be filled again later: ``write(p)`` adds its blocks.
        `table` is the name of the table it will hold; its number is kept free while there is nothing to put into it."""
        inside: list = []
        self._into = inside
        write(self)
        self._into = self.blocks
        if table not in self.names["tab"]:
            self.names["tab"].append(table)
        self.blocks.append(("live", {"name": name, "table": f"tab:{table}", "blocks": inside}))

    def references(self) -> None:
        self._add("references")

    def words(self) -> int:
        def count(blocks) -> int:
            return sum(count(b["blocks"]) if kind == "live" else sum(len(str(t).split()) for t in (b.get("text"), *(b.get("items") or ())) if t) for kind, b in blocks)
        return count(self.blocks)


# ---------------------------------------------------------------- marks -> pieces of text for Word

SIGNS = {"rho": "ρ", "Delta": "Δ", "times": "×", "le": "≤", "ge": "≥", "ln": "ln", "sum": "Σ", "div": "÷", "cdot": "·"}
MATH = re.compile(r"\\([A-Za-z]+)|([_^])(\{[^{}]*\}|\\[A-Za-z]+|.)|([A-Za-z])|(\s+)|(.)")


def math(tex: str, style: str = "") -> list[tuple[str, str]]:
    """'S_{i}=2' -> [('S', 'i'), ('i', 'i sub'), ('=2', '')]: letters italic, the rest upright."""
    out: list[tuple[str, str]] = []

    def put(text: str, how: str):
        if out and out[-1][1] == how:
            out[-1] = (out[-1][0] + text, how)
        else:
            out.append((text, how))
    for word, level, low, letter, space, sign in MATH.findall(tex):
        if word:
            put(SIGNS[word], style)
        elif level:
            for t, how in math(low.strip("{}"), "sub" if level == "_" else "sup"):
                put(t, how)
        elif letter:
            put(letter, f"i {style}".strip())
        elif space:
            put(" ", style)
        else:
            put(sign.replace("-", "−").replace("'", "′"), style)
    return out


def pieces(p: Paper, text: str) -> list[tuple[str, str]]:
    """(text, style); the style is a few of: b, i, sub, sup, todo."""
    out = []
    for part in MARK.split(text):
        if not part:
            continue
        if part.startswith("[@"):
            out.append((ranges([p.order.index(k) + 1 for k in KEY.findall(part)]), ""))
        elif part.startswith("[Authors: "):
            out.append((part, "todo"))
        elif re.fullmatch(r"<\w+:[\w-]+>", part):
            kind, number = part[1:].split(":")[0], p.number(part[1:-1])
            out.append(({"fig": "Fig.\u00a0{}", "tab": "Table\u00a0{}", "eq": "({})"}[kind].format(number), ""))
        elif part[0] == part[-1] == "$" and len(part) > 2:
            out += math(part[1:-1])
        elif part[0] == part[-1] == "`" and len(part) > 2:
            out.append((part[1:-1], ""))
        elif part.startswith("**") and len(part) > 4:
            out.append((part[2:-2], "b"))
        elif part[0] == part[-1] == "*" and len(part) > 2:
            out.append((part[1:-1], "i"))
        elif part[:2] in ("_{", "^{"):
            out.append((part[2:-1], "sub" if part[0] == "_" else "sup"))
        else:
            out.append((part, ""))
    return out


# ---------------------------------------------------------------- Word

def words(text: str) -> str:
    """Plain words inside one of Word's equations."""
    return (f'<m:r><m:rPr><m:nor/></m:rPr><w:rPr><w:rFonts w:ascii="{W.FONT}" w:hAnsi="{W.FONT}"/></w:rPr><m:t xml:space="preserve">{text}</m:t></m:r>')


class Word:
    """Writes the blocks into a Word document in two columns. The title stands above them; a wide figure stands in a frame at the top of its page,
    as in IEEE's own template, and the text flows around it."""

    def __init__(self, paper: Paper, doc=None):
        self.p, self.doc = paper, doc or self._page()
        self.columns, self.heads, self.subs = 1, 0, 0

    @staticmethod
    def _page():
        doc = W.base(margins=(SIDE, TOP))
        doc.sections[0].bottom_margin = Cm(BOTTOM)
        normal = doc.styles["Normal"].paragraph_format
        normal.space_before = normal.space_after = Pt(0)
        W._font(doc.styles["Normal"], 10)
        doc.settings.element.find(qn("w:defaultTabStop")).addnext(OxmlElement("w:autoHyphenation"))
        return doc

    def _columns(self, n: int) -> None:
        if n != self.columns:
            W.columns(self.doc, n)
            cols = self.doc.element.body.sectPr.find(qn("w:cols"))
            cols.set(qn("w:space"), str(round(GAP * 567)))
            self.columns = n

    def _runs(self, par, text: str, size: float, style: str = "") -> None:
        for t, how in pieces(self.p, text):
            how = f"{how} {style}".split()
            r = par.add_run(t)
            W._font(r, size, bold="b" in how, italic="i" in how)
            for level in {"sub", "sup"} & set(how):                             # one setting in Word: writing the other one, even as None, would undo it
                setattr(r.font, f"{level}erscript" if level == "sup" else "subscript", True)
            r.font.small_caps = ("caps" in how) or None
            if "todo" in how:
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW

    def _par(self, text: str = "", size: float = 10, align: str = "justify", first: float = 0, left: float = 0, before: float = 0, after: float = 0, style: str = "",
             line: float | None = None, keep: bool = False, par=None):
        par = par if par is not None else self.doc.add_paragraph()
        self._runs(par, text, size, style)
        f = par.paragraph_format
        f.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER, "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
        f.space_before, f.space_after, f.keep_with_next = Pt(before), Pt(after), keep
        f.first_line_indent, f.left_indent = Cm(first), Cm(left)
        f.line_spacing_rule, f.line_spacing = WD_LINE_SPACING.EXACTLY, Pt(line or size * 1.2)
        return par

    def write(self) -> Word:
        for kind, b in self.p.blocks:
            self._block(kind, b)
        return self

    def _block(self, kind: str, b: dict) -> None:
        getattr(self, f"_{kind}")(**{k: v for k, v in b.items()})

    def _front(self, title, authors, abstract, keywords) -> None:
        self._par(title, 24, "center", after=8, line=26)
        t = self.doc.add_table(rows=1, cols=len(authors))
        for cell, (name, lines) in zip(t.rows[0].cells, authors):
            self._par(name, 11, "center", par=cell.paragraphs[0])
            for k, x in enumerate(lines, 1):                                    # the space below is in the last line: LibreOffice drops the empty line at a change of columns
                self._par(x, 10, "center", after=10 * (k == len(lines)), par=cell.add_paragraph())
        self._par("", 8, after=4)
        self._columns(2)
        for head, text, after in (("Abstract", abstract, 4), ("Index Terms", keywords, 2)):
            par = self._par(f"*{head}*—", 9, style="b", first=0.35, line=10.4)
            self._par(text, 9, style="b", first=0.35, line=10.4, after=after, par=par)

    def _head(self, text, numbered) -> None:
        self.heads, self.subs = self.heads + numbered, 0
        h = self.doc.add_heading(level=1)
        self._par(f"{ROMAN[self.heads]}. {text}" if numbered else text, 10, "center", before=8, after=4, style="caps", keep=True, par=h)

    def _sub(self, text) -> None:
        self.subs += 1
        self._par(f"{chr(64 + self.subs)}. {text}", 10, "left", before=6, after=3, style="i", keep=True, par=self.doc.add_heading(level=2))

    def _text(self, text) -> None:
        self._par(text, first=0.35)

    def _on(self, text) -> None:
        self._par(text)

    def _points(self, items) -> None:
        for k, t in enumerate(items, 1):
            par = self._par(f"{k})\t{t}", first=-0.45, left=0.8)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(0.8))

    def _equation(self, label, latex, word) -> None:
        par = self._par("", 10, before=4, after=4, line=22, align="left")
        par.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        stops = par.paragraph_format.tab_stops
        stops.add_tab_stop(Cm(COLUMN / 2), WD_TAB_ALIGNMENT.CENTER)
        stops.add_tab_stop(Cm(COLUMN), WD_TAB_ALIGNMENT.RIGHT)
        W._font(par.add_run("\t"), 10)
        par._p.append(parse_xml(f'<m:oMath xmlns:m="{M}" xmlns:w="{WORD}">{word}</m:oMath>'))
        W._font(par.add_run(f"\t({self.p.number(label)})"), 10)

    def _figure(self, label, file, caption, wide) -> None:
        self.doc.add_picture(str(file.with_suffix(".png")), width=Cm(21.0 - 2 * SIDE if wide else COLUMN))
        picture = self.doc.paragraphs[-1]
        f = picture.paragraph_format
        f.alignment, f.keep_with_next, f.space_before, f.space_after = WD_ALIGN_PARAGRAPH.CENTER, True, Pt(0 if wide else 6), Pt(2)
        inline = self.doc.inline_shapes[-1]._inline
        inline.docPr.set("descr", "".join(t for t, _ in pieces(self.p, caption)))
        for side in "TBLR":
            inline.set(f"dist{side}", "0")                                      # where these are missing, LibreOffice moves the picture by 3 mm
        below = self._par(f"Fig. {self.p.number(label)}. {caption}", 8, after=8)
        if wide:
            for par in (picture, below):
                _frame(par)

    def _table(self, label, title, header, rows, widths, note, align) -> None:
        self._par(f"TABLE {self.p.number(label)}", 8, "center", before=6, keep=True)
        self._par(title, 8, "center", after=3, keep=True, style="caps")
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.autofit = False
        for k, (row, values) in enumerate(zip(t.rows, [header, *rows])):
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for cell, text, w, a in zip(row.cells, values, widths, align):
                cell.width = Cm(w)
                self._par(text, 8, "center" if a == "c" else "left", style="b" if k == 0 else "", par=cell.paragraphs[0], keep=k < len(rows), before=1, after=1)
        for col, w in zip(t.columns, widths):
            col.width = Cm(w)
        _rules(t)
        W._padding(t, 0.06)
        self._par(note, 8, before=2 if note else 0, after=6, line=None if note else 4)

    def _live(self, name, table, blocks) -> None:
        body = self.doc.element.body
        before = set(body)
        for kind, b in blocks:
            self._block(kind, b)
        new = [e for e in body if e not in before]
        box = control(name, self.p.number(table))
        new[0].addprevious(box)
        box.find(qn("w:sdtContent")).extend(new)

    def _references(self) -> None:
        self._head("References", False)
        for k, key in enumerate(self.p.order, 1):
            par = self._par(f"[{k}]\t{ieee(self.p.refs[key])}", 8, first=-0.6, left=0.6)
            par.paragraph_format.tab_stops.add_tab_stop(Cm(0.6))

    def save(self, path: Path) -> Path:
        return W.save(self.doc, path)


def _frame(par) -> None:
    """At the top of the page, across both columns; paragraphs with the same frame that follow each other share it."""
    ppr = par._p.get_or_add_pPr()
    frame = parse_xml(f'<w:framePr xmlns:w="{WORD}" w:w="{round((21.0 - 2 * SIDE) * 567)}" w:vSpace="120" w:wrap="notBeside" w:vAnchor="margin" w:hAnchor="margin" w:xAlign="center" w:yAlign="top"/>')
    before = [e for e in ppr if e.tag in {qn(f"w:{n}") for n in ("pStyle", "keepNext", "keepLines", "pageBreakBefore")}]
    before[-1].addnext(frame) if before else ppr.insert(0, frame)              # the schema fixes this order


def control(name: str, table: str):
    """An empty content control: a frame that Word keeps around a part of the text, by which the code finds it again."""
    return parse_xml(f'<w:sdt xmlns:w="{WORD}"><w:sdtPr><w:alias w:val="Filled by the code (Table {table})"/><w:tag w:val="{name}"/><w:id w:val="20270101"/></w:sdtPr>'
                     '<w:sdtContent/></w:sdt>')


def _rules(t) -> None:
    """Three lines, as in print: above and below the table and under its header."""
    tblpr = t._tbl.tblPr
    borders = parse_xml(f'<w:tblBorders xmlns:w="{WORD}">' + "".join(
        f'<w:{edge} w:val="single" w:sz="8" w:space="0" w:color="000000"/>' for edge in ("top", "bottom")) + "</w:tblBorders>")
    after = [e for e in tblpr if e.tag in {qn(f"w:{n}") for n in ("shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption")}]
    after[0].addprevious(borders) if after else tblpr.append(borders)
    for cell in t.rows[0].cells:
        cell._element.get_or_add_tcPr().append(parse_xml(f'<w:tcBorders xmlns:w="{WORD}"><w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/></w:tcBorders>'))


# ---------------------------------------------------------------- LaTeX

PLAIN = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&", "%": r"\%", "#": r"\#", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
         "–": "--", "—": "---", "−": r"\ensuremath{-}", "×": r"\ensuremath{\times}", "÷": r"\ensuremath{\div}", "±": r"\ensuremath{\pm}", "≥": r"\ensuremath{\geq}",
         "≤": r"\ensuremath{\leq}", "ρ": r"\ensuremath{\rho}", "Δ": r"\ensuremath{\Delta}", "°": r"\textdegree{}", "²": r"\textsuperscript{2}", "³": r"\textsuperscript{3}",
         "“": "``", "”": "''", "‘": "`", "’": "'", "…": r"\ldots{}", "\u00a0": "~", "\u202f": r"\,", "µ": r"\textmu{}", "→": r"\ensuremath{\rightarrow}", "′": r"\ensuremath{'}"}
HEAD = r"""\documentclass[conference,a4paper]{IEEEtran}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{amsmath}
\usepackage{newtxmath}
\usepackage{cite}
\usepackage{graphicx}
\usepackage{array,booktabs}
\usepackage{textcomp}
\usepackage{xcolor}
\usepackage{soul}
\usepackage{url}
\usepackage{microtype}
\urlstyle{same}
\newcommand{\fillin}[1]{\hl{#1}}
\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}
\setlength{\tabcolsep}{2.5pt}
"""


def plain(text: str) -> str:
    return "".join(PLAIN.get(c, c) for c in text)


def tex(p: Paper, text: str) -> str:
    out = []
    for part in MARK.split(text):
        if not part:
            continue
        if part.startswith("[@"):
            out.append(r"\cite{" + ",".join(KEY.findall(part)) + "}")
        elif part.startswith("[Authors: "):
            out.append(r"\fillin{" + plain(part) + "}")
        elif re.fullmatch(r"<\w+:[\w-]+>", part):
            p.number(part[1:-1])                                # stops at a name that does not exist
            out.append({"fig": r"Fig.~\ref{%s}", "tab": r"Table~\ref{%s}", "eq": r"(\ref{%s})"}[part[1:].split(":")[0]] % part[1:-1])
        elif part[0] == part[-1] == "$" and len(part) > 2:
            out.append(part)
        elif part[0] == part[-1] == "`" and len(part) > 2:
            out.append(r"\url{" + part[1:-1] + "}")
        elif part.startswith("**") and len(part) > 4:
            out.append(r"\textbf{" + plain(part[2:-2]) + "}")
        elif part[0] == part[-1] == "*" and len(part) > 2:
            out.append(r"\textit{" + plain(part[1:-1]) + "}")
        elif part[:2] in ("_{", "^{"):
            out.append((r"\textsubscript{" if part[0] == "_" else r"\textsuperscript{") + plain(part[2:-1]) + "}")
        else:
            out.append(plain(part))
    return "".join(out)


class Latex:
    """Writes the blocks as LaTeX: ``paper.tex``, the part that fills itself as ``live.tex``, and the figures beside them."""

    def __init__(self, paper: Paper, folder: Path):
        self.p, self.folder, self.out = paper, folder, []

    def write(self) -> Path:
        (self.folder / "figures").mkdir(parents=True, exist_ok=True)
        for kind, b in self.p.blocks:
            getattr(self, f"_{kind}")(**b)
        path = self.folder / "paper.tex"
        path.write_text(HEAD + "\n".join(self.out) + "\n\\end{document}\n")
        return path

    def _t(self, text: str) -> str:
        return tex(self.p, text)

    def _front(self, title, authors, abstract, keywords) -> None:
        people = "\n\\and\n".join(r"\IEEEauthorblockN{%s}" % self._t(name) + "\n" + r"\IEEEauthorblockA{%s}" % r"\\ ".join(self._t(x) for x in lines) for name, lines in authors)
        self.out += [r"\title{%s}" % self._t(title), r"\author{%s}" % people, r"\begin{document}", r"\maketitle", r"\begin{abstract}", self._t(abstract), r"\end{abstract}",
                     r"\begin{IEEEkeywords}", self._t(keywords), r"\end{IEEEkeywords}"]

    def _head(self, text, numbered) -> None:
        self.out.append(("\n\\section{%s}" if numbered else "\n\\section*{%s}") % self._t(text))

    def _sub(self, text) -> None:
        self.out.append("\n\\subsection{%s}" % self._t(text))

    def _text(self, text) -> None:
        self.out += ["", self._t(text)]

    def _on(self, text) -> None:
        self.out.append(self._t(text))

    def _points(self, items) -> None:
        self.out += ["", r"\begin{enumerate}", *[r"\item " + self._t(t) for t in items], r"\end{enumerate}"]

    def _equation(self, label, latex, word) -> None:
        self.out += [r"\begin{equation}", latex, r"\label{%s}" % label, r"\end{equation}"]

    def _figure(self, label, file, caption, wide) -> None:
        shutil.copyfile(file.with_suffix(".pdf"), self.folder / "figures" / f"{file.stem}.pdf")
        star = "*" if wide else ""
        self.out += ["", r"\begin{figure%s}[t]" % star, r"\centering", r"\includegraphics[width=%s]{figures/%s.pdf}" % (r"\textwidth" if wide else r"\columnwidth", file.stem),
                     r"\caption{%s}" % self._t(caption), r"\label{%s}" % label, r"\end{figure%s}" % star]

    def _table(self, label, title, header, rows, widths, note, align) -> None:
        room = 2 * 2.5 / 72.27 * 2.54                           # cm that LaTeX puts beside every column
        cols = "".join(f"{a.upper()}{{{w - room:.3f}cm}}" for a, w in zip(align, widths))
        lines = [(r"\addlinespace[1.5pt] " if k else "") + " & ".join(self._t(c) for c in r) + r" \\" for k, r in enumerate(rows)]
        self.out += ["", r"\begin{table}[t]", r"\caption{%s}" % self._t(title), r"\label{%s}" % label, r"\centering\footnotesize", r"\begin{tabular}{%s}" % cols, r"\toprule",
                     " & ".join(r"\textbf{%s}" % self._t(c) for c in header) + r" \\", r"\midrule", *lines, r"\bottomrule", r"\end{tabular}",
                     *([r"\par\vspace{3pt}\parbox{\columnwidth}{\footnotesize %s}" % self._t(note)] if note else []), r"\end{table}"]

    def _live(self, name, table, blocks) -> None:
        inside = Latex(self.p, self.folder)
        for kind, b in blocks:
            getattr(inside, f"_{kind}")(**b)
        (self.folder / "live.tex").write_text("\n".join(inside.out).strip() + "\n")
        self.out += ["", r"\input{live}"]

    def _references(self) -> None:
        self.out += ["", r"\begin{thebibliography}{%d}" % len(self.p.order), *[r"\bibitem{%s} %s" % (k, self._t(ieee(self.p.refs[k]))) for k in self.p.order], r"\end{thebibliography}"]


def typeset(folder: Path) -> dict:
    """Runs LaTeX and packs its sources; the PDF and the zip land beside `folder`. What to know about the result: pages, lines that stick out by more than
    2 pt, names that lead nowhere."""
    run = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "-outdir=build", "paper.tex"], cwd=folder, capture_output=True, text=True, errors="replace")
    log = (folder / "build" / "paper.log").read_text(errors="replace")
    if run.returncode:
        raise SystemExit("LaTeX stopped:\n" + "\n".join(x for x in log.splitlines() if x.startswith("!") or x.startswith("l."))[:2000])
    shutil.copyfile(folder / "build" / "paper.pdf", folder.parent / "paper.pdf")
    with zipfile.ZipFile(folder.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted([*folder.glob("*.tex"), *folder.glob("figures/*.pdf")]):
            z.write(f, f.relative_to(folder))
    return {"pages": int(re.search(r"Output written on (?:build/)?paper\.pdf \((\d+) page", log.replace("\n", "")).group(1)),
            "sticks out": [f"{w} pt" for w in re.findall(r"Overfull \\hbox \(([\d.]+)pt", log) if float(w) > 2], "undefined": sorted(set(re.findall(r"(?:Reference|Citation) `([^']+)'", log)))}


# ---------------------------------------------------------------- both

def make(text: Path, folder: Path) -> dict:
    p = Paper()
    load_text(text)[0](p)
    Word(p).write().save(folder / "paper.docx")
    Latex(p, folder / "latex").write()
    about = typeset(folder / "latex")
    return {"words": p.words(), "references": len(p.order), **{k: len(v) for k, v in p.names.items()}, **about}


def main(argv: list[str]) -> int:
    print(make(Path(argv[0]), Path(argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
