"""What other data say about the steps of the story: floats in the water, NOAA's heatwave maps, heatwaves without the warming, heatwave dates
from wrong years, other teams' plankton maps and the years before 2012.

Every file is optional: the story is told with those that exist, and each is told as it came out. A witness against the story gets the
same words as one for it. ``tell`` gives one question and answer per witness; ``story`` takes its single sentences and table rows
from ``facts``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from picopast.floats_report import size
from picopast.habitat_report import minus, pts, share

FILES = {                       # name -> (file under data/interim, its page under docs, the command that writes it)
    "floats": ("accuracy/floats/floats.json", "reports/floats.md", "floats"),
    "others": ("accuracy/other_products/other_products.json", "reports/other_products.md", "other-products"),
    "moving": ("accuracy/moving_normal/moving_normal.json", "reports/moving_normal.md", "moving-normal"),
    "wrong": ("habitat/wrong_years.json", "reports/habitat_comparison.md", "habitat-compare"),
    "early": ("accuracy/early_years/early_years.json", "reports/early_years.md", "early-years"),
}
SEEN = {"holds": "the same", "contradicts the story": "the opposite", "cannot tell": "nothing clear", "not enough data": "too little to say"}


@dataclass(frozen=True)
class Witness:
    question: str
    answer: str
    report: str                                 # under docs


def facts(root: Path) -> dict:
    """The numbers of every witness that exists, as text; None for one that does not."""
    R = {k: json.loads((Path(root) / f).read_text()) if (Path(root) / f).exists() else None for k, (f, _, _) in FILES.items()}
    return {k: make(R[k]) if R[k] else None for k, make in (("floats", floats), ("others", others), ("moving", moving), ("wrong", wrong), ("early", early))}


def floats(r: dict) -> dict:
    """Both steps in the water. The interval is the wider one, from wrong years and from storm-free moments (post hoc)."""
    c, h = r["cyclones"], r["heatwaves"]
    return {"heat": size(r["chance"]["heatwaves"]["interval"]), "storm": size(r["chance"]["cyclones"]["interval"]),
            "deep_loss": size(h["chl100"]), "deep_gain": size(c["chl100"]), "deep_clear": c["chl100"]["lo"] > 0,
            "floats": h["chl20"]["floats"], "storms": c["chl20"]["storms"], "scatter": _scatter(h, c) if (same := r.get("same_profiles")) is None or _scatter(same["heatwaves"], same["cyclones"]) else None,
            "agree": {k: r["reading"][k]["reading"] == "the floats agree" for k in ("heatwaves", "cyclones")}}


def _scatter(h: dict, c: dict) -> list[str] | None:
    """The change in light scatter by particles in heatwaves and after cyclones, where it is clearly smaller than that in chlorophyll both times: a sign
    that part of the change is pigment inside the cells. None otherwise."""
    if "bbp20" not in h or "bbp20" not in c:
        return None
    smaller = h["chl20"]["hi"] < h["bbp20"]["lo"] and c["bbp20"]["hi"] < c["chl20"]["lo"]
    return [size(h["bbp20"]), size(c["bbp20"])] if smaller else None


def others(r: dict) -> dict:
    """NOAA's heatwave maps in place of ours, and the Copernicus plankton groups at the ship stations."""
    h, checks = r["heatwaves"], {k: v for k, v in r["groups"]["checks"].items() if "reading" in v}
    q4 = h["tests"]["Q4"]["ratio"]
    return {"same": f"{100 * h['matrices'][0]['score']['right']['estimate']:.0f}%", "q1": pts(h["tests"]["Q1"]), "q2": pts(h["tests"]["Q2"]),
            "back": f"{100 * q4['estimate']:.0f}% [{100 * q4['lo']:.0f}–{100 * q4['hi']:.0f}%]", "holds": bool(h["holds"]),
            "checks": [{"where": k, "reading": v["reading"], "ours": _rho(v["ours"]), "theirs": [_rho(v[m]) for m in ("GREEN", "PICO")]}
                       for k, v in checks.items()]}


def moving(r: dict) -> dict | None:
    """Heatwaves counted without the warming trend, and against the 30 years before each year; None if the control failed."""
    if r["control"]["flags_that_differ"] or not r["control"]["tests_same"]:
        return None
    t, sea = r["tests"], r["reach"]["sea"]
    flat, before, ours = (t[k]["Q4"] for k in ("flat", "moving", "fixed"))
    (then, _, now), (was, _, is_) = sea["flat"]["blocks"], sea["fixed"]["blocks"]
    grew = is_["heatwave"]["estimate"] - was["heatwave"]["estimate"]
    bay = t["flat"]["by_sea"]["Bay of Bengal"]["Q4"]
    return {"reading": r["verdict"]["flat"], "before_reading": r["verdict"]["moving"], "warming": f"{r['warming']['per_decade']:.1f}", "ratio": flat, "before_ratio": before,
            "back": _share(flat), "before": _share(before), "bay": _share(bay), "bay_open": not (bay["readable"] and bay["hi"] < 1),
            "reach": share(flat["reach"]["heatwave"]).split(" [")[0], "reach_ours": share(ours["reach"]["heatwave"]).split(" [")[0], "reach_before": share(before["reach"]["heatwave"]).split(" [")[0],
            "strength": f"{abs(100 * flat['strength']['heatwave']['estimate']):.0f}", "times": f"{flat['reach']['times']['estimate']:.1f}", "q1": pts(t["flat"]["Q1"]),
            "then": share(then["heatwave"], 1), "now": share(now["heatwave"], 1), "then_now": [f"{100 * b['heatwave']['estimate']:.0f}%" for b in (then, now)],
            "is_the_warming": now["heatwave"]["estimate"] - then["heatwave"]["estimate"] < 0.1 * grew}


def wrong(r: dict) -> dict:
    """The heatwave step with heatwave dates from 14 wrong years."""
    q = r["reading"]["Q1"]
    return {"stands": q["stands"], "years": q["years"], "lowest": _points(q["lowest"]), "highest": _points(q["highest"]),
            "interval": pts(q["interval"] if q["wider"] else q["own"])}


def early(r: dict) -> dict:
    """The years 1997 to 2011, which the index had never seen."""
    e, read, p = r["early"], r["reading"], r["prediction"]
    q4, now = e["Q4"], r["control"]["Q4"]
    return {"fit": r["fit"], "q1": pts(e["Q1"]), "q2": pts(e["Q2"]), "reads": {q: read[q]["reading"] for q in ("Q1", "Q2", "Q3")}, "readable": bool(q4["readable"]),
            "back": _share(q4), "back_now": _share(now), "hot_storms": e["counts"]["B"]["storms"],
            "expected": f"{100 * p['expected']:.0f}%", "borne_out": p["borne_out"], "storms": e["counts"]["C"]["storms"],
            "reach_heat": share(q4["reach"]["heatwave"], 1), "reach_cyclone": share(q4["reach"]["cyclone"], 1)}


def _share(q4: dict) -> str | None:
    return f"{100 * q4['estimate']:.0f}% [{100 * q4['lo']:.0f}–{100 * q4['hi']:.0f}%]" if q4["readable"] else None


def _rho(x: dict) -> str:
    return minus(f"{x['estimate']:+.2f}")


def _points(x: float) -> str:
    return minus(f"{100 * x:+.1f}")


# ---------------------------------------------------------------- the words

def tell(w: dict) -> list[Witness]:
    """One question and one answer per witness, in the order of the story."""
    out = []
    if f := w["floats"]:
        a = f["agree"]
        paler = f" Light scatter by particles falls by only {f['scatter'][0]}, so part of it can be less pigment in each cell and not fewer cells." if f["scatter"] else ""
        out += [Witness("Do instruments in the water see that heatwaves take?",
                        (f"Yes. {f['floats']} floats measure {f['heat']} less chlorophyll near the surface in heatwave water.{paler}" if a["heatwaves"] else
                         f"Not clearly: {f['floats']} floats, a change of {f['heat']} in chlorophyll near the surface."), FILES["floats"][1]),
                Witness("And that cyclones give?",
                        (f"Yes. In the 17 days after a storm they measure {f['storm']} more near the surface ({f['storms']} storms). " if a["cyclones"] else
                         f"Not clearly: a change of {f['storm']} near the surface ({f['storms']} storms). ")
                        + (f"The whole upper 100 m gains {f['deep_gain']}, so it is not only stirred up." if f["deep_clear"] else
                           "Over the whole upper 100 m no gain is clear, so it may only be stirred up."), FILES["floats"][1])]
    if n := w["others"]:
        out.append(Witness("Does it hang on our own heatwave dates?",
                           f"{'No' if n['holds'] else 'Yes'}. With NOAA's own heatwave maps the loss is {n['q1']} points, and cyclones give back {n['back']}. "
                           f"The two maps give the same answer for {n['same']} of all places and days.", FILES["others"][1]))
    if m := w["moving"]:
        out.append(Witness("And if the warming of the sea is not counted as heatwaves?", without_warming(m), FILES["moving"][1]))
    if x := w["wrong"]:
        out.append(Witness("Could heatwave dates picked by chance do the same?",
                           f"{'No' if x['stands'] else 'Yes, so the step is not safe'}. With the dates of {x['years']} wrong years the change is between {x['lowest']} and {x['highest']} points. "
                           f"Their spread gives the real loss the interval {x['interval']}.", FILES["wrong"][1]))
    if e := w["early"]:
        out.append(Witness("Was it so before 2012?", before(e), FILES["early"][1]))
    return out


def in_short(w: dict) -> str:
    """The witnesses in one or two sentences for the README, for and against; empty where there is none."""
    yes, no = [], []
    if f := w["floats"]:
        (yes if f["agree"]["heatwaves"] else no).append(f"floats in the water ({f['heat']} less chlorophyll in heatwaves)" if f["agree"]["heatwaves"] else "floats in heatwave water")
        (yes if f["agree"]["cyclones"] else no).append(f"the same floats after a cyclone ({f['storm']} more)" if f["agree"]["cyclones"] else "floats after a cyclone")
    if n := w["others"]:
        (yes if n["holds"] else no).append(f"NOAA's own heatwave maps ({n['back']} given back)" if n["holds"] else "NOAA's own heatwave maps")
    if (e := w["early"]) and e["fit"]:
        both = e["reads"]["Q1"] == e["reads"]["Q2"] == "holds"
        (yes if both else no).append("the years 1997–2011")
    said = [f"**Other data agree:** {_and(yes)}."] if yes else []
    return " ".join(said + ([f"**Not clearly in:** {_and(no)}."] if no else []))


def _and(x: list[str]) -> str:
    return x[0] if len(x) == 1 else f"{', '.join(x[:-1])} and {x[-1]}"


PART = {"holds": "still only a part", "open": "and the data cannot tell that from all of it", "falls": "more than heatwaves take"}


def without_warming(m: dict) -> str:
    """The balance with each place's warming trend taken out first, in two or three sentences."""
    said = (f"Then heatwaves reach {m['reach']} of these waters on an average day instead of {m['reach_ours']}, and cyclones give back {m['back']}: {PART[m['reading']]}. " if m["back"] else
            f"Then heatwaves reach {m['reach']} of these waters on an average day instead of {m['reach_ours']}, and the balance cannot be read. ")
    return said + (f"Against a normal that always takes the last 30 years it is {m['before']}." if m["before"] else "Against a normal that always takes the last 30 years the balance cannot be read.")


def before(e: dict) -> str:
    """The years 1997 to 2011 in two or three sentences."""
    if not e["fit"]:
        return "We cannot say. The longer satellite record does not show both steps even in the years we know, so it cannot test the years before."
    a, b = SEEN[e["reads"]["Q1"]], SEEN[e["reads"]["Q2"]]
    said = (f"Yes. In 1997–2011 heatwave water has {e['q1']} points and a cyclone adds {e['q2']}, seen by a longer satellite record. " if a == b == "the same" else
            f"In part. In 1997–2011 the longer satellite record shows {a} for heatwaves ({e['q1']} points) and {b} for cyclones ({e['q2']}). ")
    if not e["readable"]:
        return said + "The balance of those years cannot be read."
    return said + (f"Cyclones gave back {e['back']} then. We had expected about {e['expected']}, because heatwaves were rarer: that prediction "
                   f"{'came true' if e['borne_out'] else 'did not come true'}.")


def plankton_maps(n: dict) -> str:
    """The Copernicus plankton groups against ours at the ship stations: where ours is better, worse and the same."""
    said = {"better": "Ours ranks the counts better in", "worse": "theirs rank them better in", "no clear difference": "no clear difference in"}
    where = {"Our two seas, 2015": "the east of our own seas in 2015–2019", "Our two seas, 2000": "our own seas in 2000–2005", "South China Sea": "the South China Sea",
             "Tara Pacific": "the Pacific"}
    parts = []
    for reading, words in said.items():
        got = [f"{next((v for k, v in where.items() if c['where'].startswith(k)), c['where'])} (ρ {c['ours']} against {' and '.join(c['theirs'])})"
               for c in n["checks"] if c["reading"] == reading]
        if got:
            parts.append(f"{words} {' and '.join(got)}")
    text = "; ".join(parts) + "."
    return text[0].upper() + text[1:]
