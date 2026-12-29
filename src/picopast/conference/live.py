"""The part of the conference paper that fills itself: how good the live forecasts have been so far.

    python -m picopast.conference.live PAPER.docx       a copy beside it, PAPER_with_scores.docx; everything else in it stays as it is. A paper that has
                                                        lost the frame around this part gets PAPER_live_part.docx, to be pasted in by hand
    python -m picopast.conference.live FOLDER/latex     live.tex anew, and the PDF

Without an argument: both, in ``docs/paper/draft/conference``. The rule is Part C7 of ``docs/habitat_preregistration.md``: only forecasts for
days 9 to 16 count, because they are written down before their days begin, and with fewer than 12 scored periods there is no verdict. Where the
deep network forecasts the same days (Part C8), its scores stand beside the others.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.oxml.ns import qn

from picopast.conference.paper import ROMAN, Latex, Paper, Word, typeset
from picopast.forecast_now import SERIES, SERIES_MIN

NAME, TABLE = "live-forecast", "live"
HERE = Path("docs/paper/draft/conference")
#: this copy of the project, and the background job's own copy on this Mac, which is the first to know
SCORES = (Path("results/forecasts/scores.json"), Path.home() / ".local/share/picopast/forecast_job/project/results/forecasts/scores.json")
ROWS = 8                                                        # more periods than this are shown month by month
NUMBER = 6                                                      # its table is Table VI in the paper as it was first set
SHOWN = (("p", "forecast"), ("season", "season"), ("stays", "no change"))
WITH_NETWORK = (("published", "trees"), ("network", "network"), ("season", "season"))


def newest(paths=SCORES) -> dict:
    """The scores that know most."""
    there = []
    for p in (p for p in paths if p.exists()):
        beside = p.parent / "network" / "scores.json"
        there.append(json.loads(p.read_text()) | ({"network": json.loads(beside.read_text())} if beside.exists() else {}))
    if not there:
        raise SystemExit("no scores found; `picopast forecast-now` writes them")
    return max(there, key=lambda s: tuple(x["series"][k] for x in (s, s.get("network", {"series": {"scored": 0, "made": 0}})) for k in ("scored", "made")))


def counted(scores: dict) -> list[dict]:
    """The forecasts that count and have been scored, in order."""
    rows = {r["start"]: r for r in scores["issues"] if r["lead"] == 2 and r["before_it_began"] and r["score"]}
    return [rows[k] for k in sorted(rows)]


def total(rows: list[dict], shown=SHOWN) -> dict:
    """Per cell seen, over several periods."""
    n = sum(r["score"]["cells"] for r in rows)
    return {"cells": n, **{k: {m: sum(r["score"]["cells"] * r["score"][k][m] for r in rows) / n for m in ("right", "brier")} for k, _ in shown}}


def network(scores: dict, rows: list[dict]) -> str:
    """One or two sentences on the deep network that forecasts the same days."""
    net = scores["network"]
    s, who = net["series"], net["check"]["best"]
    both = counted(net)
    start = f"The {who} of our comparison forecasts the same days beside it, also stored before they begin. How the two are compared was fixed before its test on past years"
    if not both:
        return f"{start}; none of its forecasts has been observed."
    t = total(both, WITH_NETWORK)
    if len(both) != s["scored"] or abs(t["network"]["brier"] - s["brier"]["network"]) > 1e-9:
        raise ValueError("the periods do not add up to the score of the network's series")
    said = (f"{start}. In {'the one period' if len(both) == 1 else f'the {word(len(both))} periods'} scored it called {_pc(t['network']['right'], 1)} of the cells right, against {_pc(t['published']['right'], 1)} for the published forecast, "
            f"and its Brier score was the lower one in {s['lower_brier_in']} of {len(both)}.")
    if not s["over"]:
        return said
    return said + (f" By the rule there is no verdict, because fewer than {SERIES_MIN} periods could be scored." if s["verdict"] is None else
                   f" By the rule {'there is no clear difference' if s['verdict'] == 'no clear difference' else 'the network is ' + s['verdict']}.")


def days(a: str, b: str) -> str:
    x, y = pd.Timestamp(a), pd.Timestamp(b)
    return f"{x.day}–{y.day} {y:%b}" if x.month == y.month else f"{x.day} {x:%b}–{y.day} {y:%b}"


def day(t: str) -> str:
    return f"{pd.Timestamp(t):%-d %B %Y}"


def word(n: int) -> str:
    return ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")[n] if n < 10 else str(n)


def _pc(x: float, digits: int = 0) -> str:
    return f"{100 * x:.{digits}f}%"


def write(p: Paper, scores: dict | None = None) -> None:
    """The paragraph, and a table as soon as one period has been scored."""
    scores = scores or newest()
    s, rows = scores["series"], counted(scores)
    if len(rows) != s["scored"]:
        raise ValueError(f"{len(rows)} scored forecasts, but the series says {s['scored']}")
    begin = (f"The live test began on {day(min(r['made_at_utc'][:10] for r in scores['issues']))}. Every 8 days a background job stores a new forecast in the public repository. "
             f"We count the forecasts for days 9–16, which are written down before their days begin: {s['periods']} periods from {day(SERIES[0]).rsplit(' ', 1)[0]} to {day(SERIES[1])}.")
    if not rows:
        p.text(f"{begin} So far {word(s['made'])} {'is' if s['made'] == 1 else 'are'} stored and none has been observed, so this version reports no live score.",
               *([network(scores, rows)] if "network" in scores else []))
        return
    t = total(rows)
    if abs(t["p"]["brier"] - s["brier"]["p"]) > 1e-9:
        raise ValueError("the periods do not add up to the score of the series")
    if not s["over"]:
        end = (f"Our rule asks for {SERIES_MIN} scored periods before a verdict, so there is none yet." if len(rows) < SERIES_MIN else "The verdict falls when the series is over.")
    else:
        end = {True: "By the rule fixed in advance the forecast holds: it beats the season on both scores.",
               False: "By the rule fixed in advance the forecast does not hold: it does not beat the season clearly on both scores.",
               None: f"Fewer than {SERIES_MIN} periods could be scored, so by our rule there is no verdict."}[s.get("holds")]
    p.text(f"{begin} So far {word(s['made'])} {'is' if s['made'] == 1 else 'are'} stored and {word(len(rows))} {'has' if len(rows) == 1 else 'have'} been scored (<tab:{TABLE}>). The forecast called {_pc(t['p']['right'])} of the cells "
           f"right, against {_pc(t['season']['right'])} for the season alone and {_pc(t['stays']['right'])} for no change. It was right more often than the season in "
           f"{sum(r['score']['p']['right'] > r['score']['season']['right'] for r in rows)} of {len(rows)} periods. {end}", *([network(scores, rows)] if "network" in scores else []))
    groups = [(days(r["start"], r["end"]), [r]) for r in rows]
    if len(rows) > ROWS:
        months = dict.fromkeys(pd.Timestamp(r["start"]).strftime("%B") for r in rows)
        groups = [(m, [r for r in rows if pd.Timestamp(r["start"]).strftime("%B") == m]) for m in months]
    if "network" in scores and (theirs := {r["start"]: r for r in counted(scores["network"])}):
        lines = []
        for name, g in [*groups, ("**All**", rows)]:
            q, n = total(g), [theirs[r["start"]] for r in g if r["start"] in theirs]
            n = total(n, WITH_NETWORK)["network"] if n else None
            lines.append([name, *[_pc(x["right"], 1) if x else "–" for x in (q["p"], n, q["season"])], *[f"{x['brier']:.3f}" if x else "–" for x in (q["p"], n, q["season"])]])
        missing = sum(r["start"] not in theirs for r in rows)
        p.table(TABLE, "Live forecasts for days 9–16, made before their days", ["Days of 2027", *[f"{what}: {k}" for what in ("Right", "Brier") for _, k in WITH_NETWORK]], lines,
                [1.65, 1.1, 1.35, 1.15, 1.1, 1.35, 1.15], align="lcccccc",
                note=f"Trees: the published forecast.{f' The network has no forecast for {word(missing)} of these periods.' if missing else ''}")
        return
    lines = [[name, f"{q['cells']:,}", *[_pc(q[k]["right"]) for k, _ in SHOWN], *[f"{q[k]['brier']:.3f}" for k, _ in SHOWN[:2]]]
             for name, q in [*((name, total(g)) for name, g in groups), ("**All**", t)]]
    p.table(TABLE, "Live forecasts for days 9–16, made before their days", ["Days of 2027", "Cells", "Right: forecast", "Right: season", "Right: no change", "Brier: forecast", "Brier: season"],
            lines, [1.7, 1.1, 1.25, 1.1, 1.45, 1.2, 1.05], align="lcccccc")


# ---------------------------------------------------------------- filling it again

def _alone(number: int, scores: dict) -> Paper:
    """A paper that holds nothing but this part, with the number its table has in the real one."""
    p = Paper({})
    p.names["tab"] = [f"before-{k}" for k in range(1, number)]
    write(p, scores)
    return p


def refresh_word(path: Path, scores: dict) -> Path:
    doc = Document(str(path))
    boxes = [e for e in doc.element.body.iter(qn("w:sdt")) if (tag := e.find(f"{qn('w:sdtPr')}/{qn('w:tag')}")) is not None and tag.get(qn("w:val")) == NAME]
    if not boxes:
        return part_alone(path, scores)
    if len(boxes) > 1:
        raise SystemExit(f"{path}: the part with the live scores is there {len(boxes)} times; delete all but one")
    box = boxes[0]
    number = ROMAN.index(re.search(r"Table (\w+)", box.find(f"{qn('w:sdtPr')}/{qn('w:alias')}").get(qn("w:val"))).group(1))
    body, inside = doc.element.body, box.find(qn("w:sdtContent"))
    before = set(body)
    w = Word(_alone(number, scores), doc)
    w.write()
    new = [e for e in body if e not in before]
    for old in list(inside):
        inside.remove(old)
    inside.extend(new)
    out = path.with_name(f"{path.stem}_with_scores.docx")
    doc.save(str(out))
    return out


def part_alone(path: Path, scores: dict) -> Path:
    """The live part in a file of its own, for a paper that has lost the frame around it."""
    p = Paper({})
    p.names["tab"] = [f"before-{k}" for k in range(1, NUMBER)]
    p.live(NAME, TABLE, lambda q: write(q, scores))
    out = path.with_name(f"{path.stem}_live_part.docx")
    Word(p).write().save(out)
    print(f"{path.name} has no frame around the live part any more (another template or Google Docs takes it out). The new text and table stand in {out.name}: "
          "copy all of it over the old ones, below the heading \"Forecasts Published Before Their Days\", and check the number of the table.")
    return out


def refresh_latex(folder: Path, scores: dict) -> Path:
    tex = Latex(_alone(1, scores), folder)
    for kind, b in tex.p.blocks:
        getattr(tex, f"_{kind}")(**b)
    (folder / "live.tex").write_text("\n".join(tex.out).strip() + "\n")
    print(typeset(folder))
    return folder.parent / "paper.pdf"


def main(argv: list[str]) -> int:
    scores = newest()
    print(f"{scores['series']['scored']} of {scores['series']['periods']} periods are scored")
    for path in map(Path, argv or [HERE / "paper.docx", HERE / "latex"]):
        print((refresh_latex if path.is_dir() else refresh_word)(path, scores))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
