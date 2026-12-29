"""``docs/paper/results.md``: every number of the paper in one place, written from the saved results.

    python -m picopast.two_extremes.report

``Facts`` is also what the manuscript takes its numbers from, so page and paper cannot differ.
"""

from __future__ import annotations

import json
from datetime import date
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.habitat_report import minus
from picopast.two_extremes import balance as B
from picopast.two_extremes import depths as D
from picopast.two_extremes import fetch, figures, run, stage, world
from picopast.two_extremes import lid as L
from picopast.two_extremes import water as W
from picopast.two_extremes.figures import readable

PAGE = Path("docs/paper/results.md")
FIG = Path("docs/paper/figures")
DAYS = 365.25


# ---------------------------------------------------------------- how numbers are written

def signed(v: float, digits: int = 1) -> str:
    t = f"{v:+.{digits}f}"
    return minus(t) if float(t) else f"{0:.{digits}f}"


def change(s: dict, digits: int = 1, unit: str = "%") -> str:
    """A difference of log10 as a change in percent with its interval: −7.1% [−8.9, −5.2]."""
    mid, lo, hi = (signed(100 * (10.0 ** s[k] - 1), digits) for k in ("estimate", "lo", "hi"))
    return f"{mid}{unit} [{lo}, {hi}]"


def part(s: dict, digits: int = 0) -> str:
    """A share as a percentage: 23% [15–35%]. An upper end that cannot be given is said to be open."""
    mid, lo, hi = (100 * s[k] for k in ("estimate", "lo", "hi"))
    if not np.isfinite(hi):
        return f"{mid:.{digits}f}% [from {lo:.{digits}f}%, no upper end]"
    return f"{minus(f'{mid:.{digits}f}')}% [{minus(f'{lo:.{digits}f}')}{'–' if lo >= 0 else ' to '}{minus(f'{hi:.{digits}f}')}%]"


def plain(s: dict, digits: int = 2) -> str:
    return f"{signed(s['estimate'], digits)} [{signed(s['lo'], digits)}, {signed(s['hi'], digits)}]"


def of_column(s: dict, whole: float = 1.0, digits: int = 1) -> str:
    """A part of the usual column, or of ``whole`` of it, in percent: −1.2% [−1.9, −0.4]."""
    mid, lo, hi = (signed(100 * s[k] / whole, digits) for k in ("estimate", "lo", "hi"))
    return f"{mid}% [{lo}, {hi}]"


def p_of(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def points(s: dict, digits: int = 0) -> str:
    """The change of a share, in points."""
    return plain({k: 100 * s[k] for k in ("estimate", "lo", "hi")}, digits)


def clear(s: dict) -> int:
    """1 or -1 if the interval lies wholly above or below 0, else 0."""
    return int(s["lo"] > 0) - int(s["hi"] < 0)


def share(b: dict) -> str:
    return part(b["share"]) if readable(b) else "cannot be read"


#: name with its unit, and digits, for the four measures of the lid; the mixed layer is a change in percent
LID = {"mld": ("Mixed layer", 1), "step": ("Density step, 0–20 to 200 m (kg m⁻³)", 2), "no3": ("Nitrate, 0–100 m (µmol kg⁻¹)", 2), "cline": ("Depth of the nitrate (m)", 1)}


def natural(s: dict, measure: str) -> str:
    """A change of the lid as one would say it: they are saved so that a sea that opens goes up, here a larger density step is a plus."""
    if L.OPENS[measure] < 0:
        s = {"estimate": -s["estimate"], "lo": -s["hi"], "hi": -s["lo"]}
    return change(s) if measure == "mld" else plain(s, LID[measure][1])


def words(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}" if names else "none"


# ---------------------------------------------------------------- the results

class Facts:
    """The saved results, with the few numbers that are worked out from them."""

    def __init__(self, where: Path | None = None):
        self.where, self.res = where, run.saved(where)
        self.oceans = [n for n in figures.ORDER if n in self.res]
        self.tested = [n for n in self.oceans if n != run.HOME]

    def _read(self, name: str) -> dict | None:
        return figures.read(name, self.where)

    @cached_property
    def planned(self) -> Facts | None:
        """The same analysis exactly as it was written before the first result, with the normal of all years."""
        got = Facts(run.AS_PLANNED) if self.where is None else None
        return got if got and got.all else None

    @cached_property
    def known(self) -> dict | None:
        return self._read("known")

    @cached_property
    def overlap(self) -> dict | None:
        return self._read("overlap")

    @cached_property
    def all(self) -> dict | None:
        return self._read("all")

    @cached_property
    def waters(self) -> dict | None:
        return self._read("waters")

    @cached_property
    def noaa(self) -> dict | None:
        return self._read("noaa")

    @cached_property
    def sensor(self) -> dict | None:
        """MODIS-Aqua alone (``aqua``), and OC-CCI at the same places and times (``same``)."""
        return self._read("one_sensor")

    @cached_property
    def history(self) -> dict | None:
        return self._read("history")

    @cached_property
    def growth(self) -> dict | None:
        """Days in a heatwave in the two halves of the record, as it is (``hot``) and without each cell's own warming trend (``hot_flat``)."""
        return self._read("growth")

    @cached_property
    def checks(self) -> dict[str, dict]:
        """The second calculation, for every ocean it was made for."""
        return {n: c for n in self.oceans if (c := self._read(f"check_{n.lower().replace(' ', '_')}"))}

    @cached_property
    def one_year(self) -> dict | None:
        """The balance without single years, and the second half without the record years (``run.one_year``)."""
        return self._read("one_year")

    def alone(self, kind: str, years: range | None = None) -> tuple[tuple[float, int], tuple[float, int]]:
        """The smallest and the largest share of all six oceans when one year is left out, each with that year."""
        got = [(s, stage.FIRST + i) for i, s in enumerate(self.one_year["one year left out"][kind]) if years is None or i in years]
        return min(got), max(got)

    @cached_property
    def pixels(self) -> dict | None:
        """The four satellite pixels of a cell that are read, against all 36 (``check.pixels``)."""
        return self._read("check_pixels")

    @cached_property
    def places(self) -> dict | None:
        return self._read("places")

    @cached_property
    def floats(self) -> dict | None:
        f = W.OUT / "water.json"
        return json.loads(f.read_text()) if f.exists() else None

    @cached_property
    def contrast(self) -> dict[str, float]:
        """What the usual column of the floats holds below the surface, against the surface (``water.contrast``)."""
        return W.contrast(pd.read_parquet(W.OUT / "profiles.parquet"))

    @cached_property
    def lid(self) -> dict | None:
        """Mixed layer, density step and nitrate of the floats; a sea that opens goes up."""
        return json.loads(L.OUT.read_text()) if L.OUT.exists() else None

    @cached_property
    def depths(self) -> dict | None:
        """Seven layers of the upper 200 m and their sums, as parts of the usual column."""
        return json.loads(D.OUT.read_text()) if D.OUT.exists() else None

    @cached_property
    def zones(self) -> dict | None:
        """The balance in km2 of hospitable water, on an average day (``zones``)."""
        return self._read("zones")

    @cached_property
    def timeline(self) -> dict | None:
        """The course of both extremes in steps of 8 days (``timeline``); chlorophyll in log10 units, hospitable water in shares."""
        return self._read("timeline")

    @cached_property
    def second_course(self) -> dict[str, dict]:
        """The timeline worked out again with plain code, for every ocean it was made for (``check timeline``)."""
        return {n: c for n in self.oceans if (c := self._read(f"check_timeline_{n.lower().replace(' ', '_')}"))}

    def main(self, ocean: str, y: str = "chl") -> dict:
        return self.res[ocean][y]["main"]

    def beta(self, ocean: str, y: str = "chl") -> dict:
        return self.res[ocean][y]["beta"]

    def averaged(self, ocean: str, what: str, y: str = "chl") -> dict:
        """Loss (negative) or gain, averaged over all study waters and all days of the year, in log10 units."""
        return self.over_all(self.main(ocean, y)[what], self.waters_km2(ocean), -1 if what == "loss" else 1)

    @staticmethod
    def over_all(s: dict, waters: float, sign: int = 1) -> dict:
        lo, hi = sorted((sign * s["lo"] / (waters * DAYS), sign * s["hi"] / (waters * DAYS)))
        return {"estimate": sign * s["estimate"] / (waters * DAYS), "lo": lo, "hi": hi}

    def waters_km2(self, ocean: str = "all") -> float:
        return sum(self.res[n]["chl"]["waters_km2"] for n in (self.oceans if ocean == "all" else (ocean,)))

    def half(self, ocean: str, k: int, y: str = "chl") -> dict:
        """The balance in the first (0) or second (1) half of the record; ``all``: the six oceans together."""
        return (self.all["together"][y] if ocean == "all" else self.res[ocean][y]["variations"])[run.HALVES[k][0]]

    def changed(self, ocean: str, y: str = "chl") -> dict:
        """Second half minus first: loss, gain and, where both can be read, the share."""
        return self.all["together"][y]["change"] if ocean == "all" else self.res[ocean][y]["change"]

    def peak(self, ocean: str, y: str = "chl") -> tuple[int, int, dict]:
        """Ring, lag and size of the largest lift after a passage."""
        t = self.res[ocean][y]["theta"]
        r, k = max(((r, k) for r in range(len(B.RINGS)) for k in range(B.LAGS)), key=lambda q: t[q[0]][q[1]]["estimate"])
        return r, k, t[r][k]

    def ratio(self, ocean: str, what: str) -> float:
        """Cyclone over heatwave, for strength or reach."""
        m = self.main(ocean)[what]
        return abs(m["cyclone"]["estimate"] / m["heatwave"]["estimate"])

    def shares(self, key: str) -> dict[str, dict]:
        """The balance of every ocean, and of all six together, in one version of the analysis. Empty if it has not been worked out."""
        if key == "planned":
            return self.planned.shares("main") if self.planned else {}
        if key in ("zone", "quarter"):
            got = {n: v if key == "zone" else v["richest quarter"] for n, v in (self.zones or {}).items()}
            return {figures.SIX if n == "all" else n: v for n, v in got.items()}
        if key in ("noaa", "aqua", "same"):
            got, y = (self.noaa, "chl") if key == "noaa" else (self.sensor, key)
            return {figures.SIX if n == "all" else n: v[y] for n, v in (got or {}).items()}
        y = "bbp" if key in ("bbp", "carbon") else "chl"
        got = {n: self.res[n][y]["main"] if key in ("main", "bbp") else self.res[n][y]["variations"].get(key) for n in self.oceans}
        if self.all:
            six = self.all["together"][y]
            got[figures.SIX] = six if key in ("main", "bbp") else six.get("versions", {}).get(key)
        return {n: v for n, v in got.items() if v}

    def versions(self) -> list[tuple[str, dict[str, dict]]]:
        """Every version of the analysis with its balances, the main one first."""
        return [(name, got) for k, name in figures.VERSIONS if (got := self.shares(k))]

    def wrong_gain(self, ocean: str, y: str = "chl") -> np.ndarray:
        """The gain in each of the 27 wrong years, averaged over all study waters and days, in log10 units."""
        return np.array(self.res[ocean][y]["moved"]["cyclone"]) / (self.waters_km2(ocean) * DAYS)

    def came_back(self, ocean: str, kind: str = run.FREE) -> float:
        """The part of a known lift that the method returned, mean of the two records it was added to."""
        return float(np.mean(self.known[ocean][kind]))

    def made_whole(self) -> float:
        """The share of all oceans together if the gain of every ocean is divided by the part of the known lift that came back there."""
        gain = sum(self.main(n)["gain"]["estimate"] / self.came_back(n) for n in self.oceans)
        return gain / sum(self.main(n)["loss"]["estimate"] for n in self.oceans)

    def holding(self, test: str, word: str = "holds") -> list[str]:
        return [n for n, v in self.all["verdicts"]["oceans"].items() if v[test]["word"] == word]


# ---------------------------------------------------------------- the page

def table(head: list[str], rows: list[list[str]]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + " --- |" * len(head), *("| " + " | ".join(r) + " |" for r in rows)])


def page(f: Facts) -> str:
    out = ["# Do tropical cyclones make up for marine heatwaves? The results", "",
           f"Written {date.today():%d %B %Y} from the saved results by `python -m picopast.two_extremes.report`. "
           "The questions, definitions and tests are in the [analysis plan](analysis_plan.md), which was fixed first.", ""]
    done = f.all is not None
    if done:
        out += _short(f)
    if done and f.planned:
        out += _fault(f)
    out += _oceans(f) + _balance(f)
    if done:
        out += _tests(f)
    out += _wrong(f) + _before(f) + _versions(f) + _strength(f) + (_sensor(f) if f.sensor else []) + _more(f)
    if done:
        out += _halves(f)
    if f.places:
        out += _where(f)
    if f.floats:
        out += _floats(f)
    if f.lid:
        out += _lid(f)
    if f.depths:
        out += _depths(f)
    if f.history:
        out += _history(f)
    if f.zones:
        out += _zones(f)
    if f.timeline:
        out += _timeline(f)
    if f.checks:
        out += _check(f)
    return "\n".join(out).rstrip() + "\n"


def _said(f: Facts) -> list[str]:
    """What the three tests and the claim came to."""
    v, t = f.all["verdicts"], f.all["together"]
    say, out = {"H1": "Heatwaves take", "H2": "Cyclones give", "H3": "Cyclones give back only part"}, []
    for k, text in say.items():
        yes, no = f.holding(k), f.holding(k, "contradicted")
        rest = [n for n in f.tested if n not in yes + no]
        out.append(f"- **{text}:** holds in " + ("all five oceans of the test" if len(yes) == 5 else f"{len(yes)} of the five oceans of the test") + (f" ({words(yes)})" if 0 < len(yes) < 5 else "")
                   + (f"; contradicted in {words(no)}" if no else "") + (f"; cannot be told in {words(rest)}" if rest else "") + ".")
    if t["chl"]["share"]["lo"] > 0:
        out.append(f"- **All six oceans together:** cyclones give back {part(t['chl']['share'])} of the chlorophyll that heatwaves take.")
    return [*out, f"- **The claim of the paper {'stands' if v['claim_stands'] else 'falls'}** by the rule written before "
                  f"(it falls if the share is not below 1 in more than one of the five oceans; here it is so in {len(v['not_below_one'])})."]


def _short(f: Facts) -> list[str]:
    if not f.planned:
        return ["**In short**", "", *_said(f), ""]
    return ["**In short: the analysis as planned.** The verdicts of the paper are these.", "", *_said(f.planned), "",
            "**In short: after the correction of the normal** (section 0). The best estimates we have; every table below is from here unless it says *as planned*.", "", *_said(f), ""]


def _fault(f: Facts) -> list[str]:
    """The planned analysis beside the corrected one, and what showed that a correction was needed."""
    p, rows, why = f.planned, [], []
    pc = lambda x: signed(100 * (10.0 ** float(x) - 1), 2) + "%"                                           # noqa: E731
    for n in (*f.oceans, "all"):
        w, two = f.waters_km2(n), [q.all["together"]["chl"] if n == "all" else q.main(n) for q in (p, f)]
        others = f.all["together"]["chl"].get("versions", {}) if n == "all" else f.res[n]["chl"]["variations"]
        more = [share(others[k]) if k in others else "" for k in ("500 km", "all storms at once")]
        rows.append(["**All six**" if n == "all" else n, *(change(f.over_all(b["loss"], w, -1), 2) for b in two), *(change(f.over_all(b["gain"], w), 2) for b in two),
                     *(share(b) for b in two), *more])
    for n in f.oceans:
        a, b = p.wrong_gain(n), f.wrong_gain(n)
        known = [f"{100 * f.came_back(n, k):.0f}%" for k in (run.PLANNED, run.FREE)] if f.known and n in f.known else ["", ""]
        why.append([n, f"{pc(a.mean())} (below 0 in {(a < 0).sum()} of {a.size})", f"{pc(b.mean())} (below 0 in {(b < 0).sum()} of {b.size})", *known, f"×{f.res[n]['chl']['widen']['scale']:.2f}"])
    return ["## 0. A fault in the planned method, and its correction", "",
            "The normal of a cell was its mean over all years, so it already held the blooms of its own storms. Where storms are frequent, storm-free water then lies below its normal, and part of "
            "what a storm gives is hidden. The wrong years showed it: they should scatter around 0. After the correction the normal is that of water without the two extremes "
            "(change log of the [analysis plan](analysis_plan.md), 28 December 2026).", "",
            table(["Ocean", "Heatwaves, all waters and days: as planned", "Corrected", "Cyclones, all waters and days: as planned", "Corrected", "Share given back: as planned", "Corrected",
                   "Corrected, within 500 km", "All storms in one regression"], rows), "",
            "What showed the fault, and what the correction does to it:", "",
            table(["Ocean", "Gain in wrong years, mean: as planned", "Corrected", "Part of a known lift that came back: as planned", "Corrected", "Gain scaled by"], why), "",
            "The known lift was added to real chlorophyll of a wrong year at the places and times of the real storms (`run known`). The regression with all storms at once does not use the "
            "corrected normal; it takes the means of every cell and time of year out of both sides instead.", "", *_missing(f)]


def _missing(f: Facts) -> list[str]:
    """Why the known lift does not come back in full everywhere, and what it would change."""
    if not (f.known and f.overlap):
        return []
    part_of = lambda kind: [f"{100 * np.mean(f.overlap[n][kind]):.0f}%" for n in f.oceans]                                       # noqa: E731
    return ["What is still missing after the correction is the wake of the storm before: where storms follow one another, the water in front of a storm may still be greener than usual, and the "
            "regression starts from that state. The same test on top of a perfect normal, on every ninth cell (`run overlap`), shows it:", "",
            table(["Part of a known lift that comes back", *f.oceans],
                  [["from all passages of the study", *part_of("all passages")], ["only from water no storm had touched in the 72 days before", *part_of("untouched water")]]), "",
            f"If the gain of every ocean is divided by the part that came back after the correction, cyclones give back {100 * f.made_whole():.0f}% in all six oceans together instead of "
            f"{100 * f.all['together']['chl']['share']['estimate']:.0f}%.", ""]


def _oceans(f: Facts) -> list[str]:
    head = ["Ocean", "Study waters (million km²)", "Storms 1998–2025", "Days in a heatwave", "Days within 72 days of a passage", "Usual chlorophyll (mg m⁻³)", "Colour seen"]
    rows = []
    for n in f.oceans:
        w, r = (f.waters or {}).get(n), f.main(n)["reach"]
        rows.append([n, f"{f.res[n]['chl']['waters_km2'] / 1e6:.1f}", f"{w['storms']:,}" if w else "", part(r["heatwave"], 1), part(r["cyclone"], 1),
                     f"{w['normal_chl']:.3f}" if w else "", f"{100 * w['seen']['chl']:.0f}%" if w else ""])
    return ["## 1. The oceans", "", "![Where they strike](figures/fig1_where.png)", "" if (FIG / "fig1_where.png").exists() else "", table(head, rows), "",
            "Passages within 300 km. Every passage is credited with 72 days in full, also where wakes overlap, so the reach of cyclones is counted generously.", ""]


def _balance(f: Facts) -> list[str]:
    out = ["## 2. Two effects and one balance", "", "![Effects](figures/fig2_effects.png)", "", "![Balance](figures/fig3_balance.png)", ""]
    for y, name in (("chl", "Chlorophyll"), ("bbp", "Backscattering by particles (443 nm)")):
        rows = []
        for n in f.oceans:
            m = f.main(n, y)
            rows.append([n, change(f.beta(n, y)), change(m["strength"]["cyclone"]), change(f.averaged(n, "loss", y), 2), change(f.averaged(n, "gain", y), 2),
                         f"**{part(m['share'])}**" if m["readable"] else "cannot be read"])
        out += [f"**{name}**", "", table(["Ocean", "In a heatwave", "After a passage, mean of 72 days and 300 km", "Heatwaves, all waters and days",
                                           "Cyclones, all waters and days", "Share given back"], rows), ""]
    return out


def _tests(f: Facts) -> list[str]:
    out = ["## 3. The tests", ""]
    for q, name in ((f.planned, "**As planned: the verdicts**"), (f, "**After the correction**" if f.planned else "")):
        if q is None:
            continue
        v, rows = q.all["verdicts"], []
        for n in q.tested:
            o = v["oceans"][n]
            rows.append([n, *(f"{o[k]['word']} (p {p_of(o[k]['p'])})" for k in ("H1", "H2", "H3"))])
        t = q.all["together"]
        out += [name, "", table(["Ocean", "H1: heatwaves take", "H2: cyclones give", "H3: only part comes back"], rows), "",
                f"Largest share among the five: {v['largest_share']} (predicted: Western Pacific). All six oceans together: {part(t['chl']['share'])} in chlorophyll" +
                (f", {part(t['bbp']['share'])} in backscattering." if t["bbp"]["share"]["lo"] > 0 else "; in backscattering it cannot be read."), ""]
    return [*out, "p after Holm's correction over the five oceans inside each column. The North Indian Ocean is where the idea comes from and is not a test.", ""]


def _wrong(f: Facts) -> list[str]:
    rows = []
    for n in f.oceans:
        r = f.res[n]["chl"]
        h, g, w = np.array(r["moved"]["heatwave"]), np.array(r["moved"]["cyclone"]) / (r["waters_km2"] * DAYS), r["widen"]
        pc = lambda x: signed(100 * (10.0 ** float(x) - 1), 2)                                             # noqa: E731
        rows.append([n, f"{pc(h.min())} to {pc(h.max())}%", signed(100 * (10.0 ** r["beta"]["estimate"] - 1), 2) + "%", f"×{w['heatwave']:.2f}",
                     f"{pc(g.min())} to {pc(g.max())}%", signed(100 * (10.0 ** f.averaged(n, 'gain')['estimate'] - 1), 2) + "%", f"×{w['cyclone']:.2f}"])
    return ["## 4. Events moved to a wrong year", "", "Both effects were worked out 27 more times with the heatwaves or the storms of another year, where nothing should be "
            "found. Where these spread more than the draws of years, every interval of this page is that much wider.", "",
            table(["Ocean", "Heatwave effect, 27 wrong years", "Real", "Interval", "Cyclone gain, 27 wrong years", "Real", "Interval"], rows), "",
            "![Wrong years](figures/figS1_wrong_years.png)", ""]


def _before(f: Facts) -> list[str]:
    days = [f"{8 * k} days before" for k in range(run.EARLY, 0, -1)]
    w, main = {n: f.res[n]["chl"]["weeks_before"] for n in f.oceans}, {n: f.main(n)["strength"] for n in f.oceans}
    storm = [[n, *(change(x) for x in w[n]["storm"]), change(w[n]["storm_mean"]), change(main[n]["cyclone"])] for n in f.oceans]
    heat = [[n, *(change(x) for x in w[n]["heatwave"]), change(main[n]["heatwave"])] for n in f.oceans]
    off = lambda k, i: words([n for n in f.oceans if clear(w[n][k][i])])                                  # noqa: E731
    return ["## 4b. The weeks before", "", "Was the water already different? A difference that is there long before the event cannot be its effect.", "",
            "**Before a storm** (the storm is said to have come 32 days early; mean of 300 km):", "",
            table(["Ocean", *days, "Mean of the four", "After the passage, mean of 72 days"], storm), "",
            "**Before a heatwave** (water that is in a heatwave so many days later, beside the heatwave step):", "", table(["Ocean", *days, "In the heatwave"], heat), "",
            f"Written down before: before a storm close to 0, if anything slightly below (the mean of the four is clearly not 0 in {words([n for n in f.oceans if clear(w[n]['storm_mean'])])}); "
            f"before a heatwave below 0 in the last 8 days (clearly in {off('heatwave', -1)}) and close to 0 at 32 days (clearly not 0 in {off('heatwave', 0)}).", ""]


def _versions(f: Facts) -> list[str]:
    names = [*f.oceans, *([figures.SIX] if f.all else [])]
    rows = [[name, *(share(got[n]) if n in got else "" for n in names)] for name, got in f.versions()]
    return ["## 5. Other choices", "", "Share given back in every version of the analysis. A star marks what was added after the planned results were known.", "", table(["Version", *names], rows), "",
            "![Versions](figures/figS2_versions.png)", ""]


def _sensor(f: Facts) -> list[str]:
    """One satellite sensor alone beside the joined record, and what became of the prediction."""
    rows, all_six = [], f.sensor["all"]
    for n in f.oceans:
        a, b = f.sensor[n]["aqua"], f.sensor[n]["same"]
        rows.append([n, *(change(q["beta"]) for q in (a, b)), *(change(q["strength"]["cyclone"]) for q in (a, b)), *(share(q) for q in (a, b))])
    rows.append(["**All six**", "", "", "", "", *(share(all_six[k]) for k in ("aqua", "same"))])
    turned = [n for n in f.oceans if any(f.sensor[n]["aqua"][k]["estimate"] * f.sensor[n]["same"][k]["estimate"] < 0 for k in ("beta", "gain"))]
    s = [all_six[k]["share"] for k in ("aqua", "same")]
    inside = all(p["lo"] <= q["estimate"] <= p["hi"] for p, q in (s, s[::-1]))
    first, last = fetch.AQUA_YEARS
    return ["## 5c. One satellite sensor alone", "", f"The main version with the chlorophyll of MODIS-Aqua, {first}–{last}, and with OC-CCI where and when both have a value (Addendum B of the plan).", "",
            table(["Ocean", "In a heatwave: MODIS-Aqua", "OC-CCI", "After a passage, mean of 72 days and 300 km: MODIS-Aqua", "OC-CCI", "Share given back: MODIS-Aqua", "OC-CCI"], rows), "",
            f"Written down before: the same signs in both records (another sign in {words(turned)}), and for all six oceans together each share inside the interval of the other "
            f"({'so it is' if inside else 'it is not so'}).", "",
            "For all six oceans together MODIS-Aqua gives "
            + " and ".join(f"{a['estimate'] / b['estimate']:.2f} times the {k} of OC-CCI ({'inside' if b['lo'] <= a['estimate'] <= b['hi'] else 'outside'} its interval)"
                           for k, a, b in ((k, all_six["aqua"][k], all_six["same"][k]) for k in ("loss", "gain"))) + ".", ""]


def _strength(f: Facts) -> list[str]:
    rows, spells, first, second = [], [], *(k for k, _, _ in run.HALVES)
    for n in f.oceans:
        r = f.res[n]["chl"]
        s, within = r["by_strength"], r["variations"]["same place, same year"]["strength"]["heatwave"]
        only = r["variations"]["strong heatwaves only"]
        rows.append([n, change(s["moderate"]), change(s["strong"]), f"{100 * only['reach']['heatwave']['estimate'] / r['main']['reach']['heatwave']['estimate']:.0f}%", share(only),
                     change(within)])
    for n in (*f.oceans, "all"):
        if n == "all" and f.all is None:
            continue
        c = f.all["together"]["chl, cold spells"] if n == "all" else f.res[n]["chl"]["cold_spells"]
        whole = c if n == "all" else c["all"]
        two = ["", ""] if n == "all" else [change(whole["strength"]["cyclone"]), part(whole["reach"]["cyclone"], 1)]
        spells.append(["**All six**" if n == "all" else n, *two, share(whole), share(c[first]), share(c[second]), points(c["change"]["share"]) + " points" if "share" in c["change"] else "cannot be told"])
    bigger = [n for n in f.oceans if clear(f.res[n]["chl"]["by_strength"]["difference"]) < 0]
    still = [n for n in f.oceans if clear(f.res[n]["chl"]["variations"]["same place, same year"]["strength"]["heatwave"]) < 0]
    cold = {n: f.res[n]["chl"]["cold_spells"] for n in f.oceans}
    raise_, more = [n for n, c in cold.items() if clear(c["all"]["gain"]) > 0], [n for n, c in cold.items() if c["all"]["share"]["estimate"] > f.main(n)["share"]["estimate"]]
    lower = [n for n, c in cold.items() if "share" in c["change"] and clear(c["change"]["share"]) < 0]
    return ["## 5b. Strong heatwaves, the same place in the same year, and cold spells", "",
            table(["Ocean", "Heatwave days that are not strong", "Strong days (category 2 and above)", "Strong days among heatwave days", "Share given back against strong days alone",
                   "Heatwave step, same place and year"], rows), "",
            f"Written down before: the step is larger on strong days (clearly so in {words(bigger)}); it stays below 0 when each place is compared with itself in the same year (in {words(still)}).", "",
            table(["Ocean", "In a cold spell", "Days in a cold spell", "Share of the loss that cold spells give back", first.replace("-", "–"), second.replace("-", "–"), "Change"], spells), "",
            f"Written down before: cold spells raise chlorophyll in every ocean (clearly so in {words(raise_)}), give back more than cyclones (in {words(more)}), and give back less in the "
            f"second half (clearly so in {words(lower)}). Heatwaves and cold spells are compared here with water in neither.", ""]


def _more(f: Facts) -> list[str]:
    rows = []
    for n in f.oceans:
        r, m = f.res[n], f.res[n]["mirror"]
        worth, gain = m["worth"]["estimate"], r["chl"]["main"]["gain"]["estimate"]
        cold = min((m["cooling"][0][k] for k in range(B.LAGS)), key=lambda s: s["estimate"])
        rows.append([n, plain(m["heatwave_warmth"]) + " °C", plain(cold) + " °C", f"{m['heatwave_km2_days_ended_per_year']['estimate'] / 1e6:,.1f}",
                     f"{100 * worth / gain:.0f}%" if gain > 0 else "", change(r["chl"]["heat_before"])])
    return ["## 6. Smaller questions", "", table(["Ocean", "Warmer in a heatwave", "Coldest after a passage (0–100 km)", "Heatwave area ended by storms (million km² × days a year)",
                                                    "Part of the gain that comes from it", "Lift if a heatwave came before"], rows), "",
            "The last column is the extra lift after storms that follow a full heatwave, against storms that follow none.", ""]


def _halves(f: Facts) -> list[str]:
    first, second = (k.replace("-", "–") for k, _, _ in run.HALVES)
    rows, moves = [], []
    for n in (*f.oceans, "all"):
        w, c, halves = f.waters_km2(n), f.changed(n), [f.half(n, k) for k in (0, 1)]
        cells = []
        for what, sign in (("loss", -1), ("gain", 1)):
            cells += [change(f.over_all(h[what], w, sign), 2) for h in halves] + [change(f.over_all(c[what], w, sign), 2)]
        shares = [share(h) for h in halves]
        rows.append(["**All six**" if n == "all" else n, *cells])
        moves.append(["**All six**" if n == "all" else n, *shares, points(c["share"]) + " points" if "share" in c else "cannot be told"])
    grown = [n for n in f.oceans if clear(f.changed(n)["loss"]) > 0]
    moved = [n for n in f.oceans if clear(f.changed(n)["gain"])]
    lower = [n for n in f.oceans if "share" in f.changed(n) and clear(f.changed(n)["share"]) < 0]
    return ["## 7. Has the balance tipped?", "", f"The same balance in the two halves of the record, years drawn separately in each. Changes are {second} minus {first}.", "",
            table(["Ocean", f"Heatwaves, {first}", second, "Change", f"Cyclones, {first}", second, "Change"], rows), "",
            table(["Ocean", f"Share given back, {first}", second, "Change"], moves), "",
            f"Written down before: the loss has grown in every ocean (clearly so in {words(grown)}); the gain has not changed clearly (it has in {words(moved)}); "
            f"the share is lower in the second half (clearly so in {words(lower)}).", "", "![The two halves](figures/fig6_halves.png)", "", *(_growth(f) if f.growth else []), *(_one_year(f) if f.one_year else [])]


def _growth(f: Facts) -> list[str]:
    """Is the spread of heatwaves the warming? A description added after the results."""
    first, second = (k.replace("-", "–") for k, _, _ in run.HALVES)
    rows = [["**All six**" if n == "all" else n, *(f"{100 * v:.1f}%" for k in ("hot", "hot_flat") for v in f.growth[n][k])] for n in (*f.oceans, "all")]
    return ["**Is the spread of heatwaves the warming?** Added on 29 December 2026, after the results; no verdict. Share of waters and days in a heatwave, as it is and with each cell's own warming trend (1991–2025) taken out first.", "",
            table(["Ocean", first, second, f"Without the trend, {first}", second], rows), ""]


def _one_year(f: Facts) -> list[str]:
    """Addendum E: does one year, or do the two record years, decide?"""
    x, rows, late = f.one_year, [], run.HALVES[1][0].replace("-", "–")
    left = " and ".join(map(str, x["left out"]))
    for n in (*f.oceans, "all"):
        w, c = f.waters_km2(n), x[n]["change"]
        rows.append(["**All six**" if n == "all" else n, f"{100 * x[n]['hot']:.1f}%", change(f.over_all(f.half(n, 1)["loss"], w, -1), 2), change(f.over_all(x[n]["loss"], w, -1), 2),
                     change(f.over_all(c["loss"], w, -1), 2), share(f.half(n, 1)), share(x[n]), points(c["share"]) + " points" if "share" in c else "cannot be told"])
    said = lambda kind, years=None: " to ".join(f"{100 * s:.0f}% (without {y})" for s, y in f.alone(kind, years))                    # noqa: E731
    halves = "; ".join(f"{k.replace('-', '–')}: {said('own half', range(a, b))}" for k, a, b in run.HALVES)
    whole, six = f.all["together"]["chl"]["share"]["estimate"], x["all"]
    far = max(abs(s - whole) for s, _ in f.alone("whole record"))
    held = lambda yes: "yes" if yes else "no"                                                                                         # noqa: E731
    gone = [n for n in f.oceans if clear(f.changed(n)["loss"]) > 0 >= clear(x[n]["change"]["loss"])]
    return ["### Does one year decide?", "", f"The second half again without {left}, the two years with the most heatwave days (Addendum E of the plan). In the south these are the years that begin in July {left}.", "",
            table(["Ocean", f"Days in a heatwave without {left}", f"Heatwaves, {late}", f"without {left}", f"Change from {run.HALVES[0][0].replace('-', '–')}", f"Share given back, {late}", f"without {left}",
                   f"Change from {run.HALVES[0][0].replace('-', '–')}"], rows), "",
            f"One year left out at a time, share of all six oceans together. Whole record: {said('whole record')}; {halves}.", "",
            f"Written down before: no single year moves the share of the whole record by more than 5 points ({held(far <= 0.05)}, at most {100 * far:.1f}). Without {left} the share of the second half lies between 30 and 45% "
            f"({held(0.30 <= six['share']['estimate'] <= 0.45)}), and all six oceans together still differ clearly from the first half in loss ({held(clear(six['change']['loss']) > 0)}) and share "
            f"({held(clear(six['change']['share']) < 0)}). Oceans in which the growth of the loss is no longer clear without them: {words(gone) if gone else 'none'}.", ""]


def _where(f: Facts) -> list[str]:
    rows = [["**All six**" if n == "all" else n, part(f.places[n], 1)] for n in (*f.oceans, "all")]
    return ["## 8. Where in each ocean?", "", "Share of the study waters in which cyclones give more than heatwaves take: each cell's own heatwave days and passages times the effects "
            "of its ocean.", "", table(["Ocean", "Cyclones give more"], rows), "", "Written down before: only a minority of the waters.", "", "![Where](figures/fig7_places.png)", ""]


def _floats(f: Facts) -> list[str]:
    rows = []
    label = {"sat_chl": "Satellite chlorophyll at the floats", "chl20": "Chlorophyll 0–20 m", "chl200": "Chlorophyll 0–200 m", "sat_bbp": "Satellite backscattering at the floats",
             "bbp20": "Backscattering 0–20 m (700 nm)", "bbp200": "Backscattering 0–200 m (700 nm)"}
    for k, name in label.items():
        q = f.floats["six oceans"][k]
        rows.append([name, change(q["beta"]), change(q["cyclone_first_24_days"]), change(q["cyclone"]), part(q["share"]) if q["readable"] else "cannot be read", f"{q['floats']:,}", f"{q['values']:,}"])
    out = ["## 9. In the water", "", f"BGC-Argo floats: {words([f'{v} in the {n}' for n, v in f.floats['floats_per_ocean'].items()])}.", "",
           table(["Six oceans together", "In a heatwave", "First 24 days after a passage", "Mean of 72 days", "Share given back", "Floats", "Values"], rows), "",
           "![Floats](figures/fig4_water.png)", ""]
    rows = []
    for w in ("without the North Indian", "North Indian", W.AS_PLANNED):
        for k in ("chl20", "chl200", "bbp20", "bbp200"):
            q = f.floats[w][k]
            rows.append([w, label[k], change(q["beta"]), change(q["cyclone"]), part(q["share"]) if q["readable"] else "cannot be read", f"{q['floats']:,}"])
    more = f.contrast
    return [*out, table(["Waters", "Measure", "In a heatwave", "Mean of 72 days after a passage", "Share given back", "Floats"], rows), "",
            f"Over all profiles a cubic metre of 0–200 m holds {more['chl']:.2f} times as much chlorophyll as one of 0–20 m, and {more['bbp']:.2f} times as much backscattering (geometric means over the floats): "
            "mixing alone raises chlorophyll at the surface and lowers backscattering there.", ""]


def _lid(f: Facts) -> list[str]:
    q, usual, rows, more = f.lid, f.lid["usual"], [], []
    near = [[name if m != "mld" else f"{name} (changes in %)", ring, *(natural(q["six oceans"][m]["theta"][r][k], m) for k in range(3))]
            for m, (name, _) in LID.items() for r, ring in enumerate(figures.RING_NAMES)]
    for which in ("six oceans", "without the North Indian"):
        for m, (name, digits) in LID.items():
            r = q[which][m]
            rows.append([which, name if m != "mld" else f"{name} (m; changes in %)", f"{usual[m]:.{digits}f}", natural(r["beta"], m), natural(r["cyclone_first_24_days"], m), natural(r["cyclone"], m),
                         share(r), f"{r['floats']:,}", f"{r['values']:,}"])
        for y, layer in zip(L.CHLOROPHYLL, ("0–20 m", "0–200 m")):
            for k, name in (("beta", "in a heatwave"), ("cyclone", "after a passage, mean of 72 days")):
                r = q[which]["goes with the lid"][y][k]
                more.append([which, f"Chlorophyll {layer}, {name}", change(r["alone"]), change(r["beside"]), part(r["part"]) if r["readable"] else "cannot be read", f"{q[which]['goes with the lid'][y]['values']:,}"])
    return ["## 9b. The lid itself", "", "What both extremes do to the layers of the sea, from the same floats and the same two regressions.", "",
            table(["Waters", "Measure", "Usual, no heatwave", "In a heatwave", "First 24 days after a passage", "Mean of 72 days", "Cyclones undo", "Floats", "Values"], rows), "",
            "Written down before: in a heatwave a thinner mixed layer, a larger density step, less nitrate and nitrate further down; after a cyclone the opposite, more so in the "
            "first 24 days; cyclones undo less than heatwaves do, for the mixed layer and the density step.", "",
            "After a passage, by distance from the track (six oceans; intervals from the draws of years alone):", "",
            table(["Measure", "Distance", "Days 0–8", "Days 8–16", "Days 16–24"], near), "",
            "**How much of the change in chlorophyll goes with the lid?** The regressions of the chlorophyll once more with density step and mixed layer as terms, on the same values:", "",
            table(["Waters", "Change", "Without the lid", "With the lid as a term", "Goes with the lid", "Values"], more), "",
            "Written down before: with the lid among the terms both effects at 0–20 m are smaller.", "", "![The lid](figures/fig8_lid.png)", ""]


def _depths(f: Facts) -> list[str]:
    rows = []
    for which in ("six oceans", "without the North Indian"):
        q = f.depths[which]
        for k in (*D.LAYERS, *D.SUMS):
            own = sum(q["usual"][n] for n in D.SUMS.get(k, (k,)))
            rows.append([which, f"{'**' if k in D.SUMS else ''}{k.replace('-', '–')} m{'**' if k in D.SUMS else ''}", f"{100 * own:.0f}%",
                         *(t for e in ("beta", "cyclone_first_24_days", "cyclone") for t in (of_column(q[k][e]), of_column(q[k][e], own)))])
    q = f.depths["six oceans"]
    return ["## 9c. Moved or gone", "", "The same two regressions for seven layers of the upper 200 m, each a part of the float's own usual column, so that the layers add up.", "",
            table(["Waters", "Layer", "Usual share of the column", "In a heatwave: % of the column", "% of the layer", "First 24 days after a passage: % of the column", "% of the layer",
                   "Mean of 72 days: % of the column", "% of the layer"], rows), "",
            f"{q['0-20']['floats']:,} floats, {q['0-20']['values']:,} values; usual column {q['usual']['column']:.0f} mg m⁻². Of what heatwaves take above 60 m, {part(q['found below'])} is found again "
            "between 60 and 200 m (interval from the draws of years alone).", "",
            "Written down before: in a heatwave every layer down to 80 m loses, most strongly at the top in percent of its own, and below 100 m nothing is clear; in the first 24 days after "
            "a cyclone 0–60 m gains and 60–200 m loses.", ""]


def _history(f: Facts) -> list[str]:
    h, rows = f.history, []
    y = np.array(h["years"])
    parts = ((y[0], 1996), (1997, 2011), (2012, y[-1]))
    for n in (*f.oceans, "all"):
        a = [np.array(h[n][k]) for k in ("heatwave", "cyclone", "cold")]
        rows.append(["All six" if n == "all" else n, *(" / ".join(f"{100 * v[(y >= p) & (y <= q)].mean():.1f}%" for v in a) for p, q in parts),
                     *(f"{plain({k: 100 * h[n][f'{e}_per_decade'][k] for k in ('estimate', 'lo', 'hi')}, 1)}" for e in ("heatwave", "cyclone", "cold"))])
    return [f"## 10. Reach since {y[0]}", "", "Share of waters and days in a heatwave / within 72 days of a passage / in a cold spell.", "",
            table(["Ocean", *(f"{p}–{q}" for p, q in parts), "Heatwaves, points per decade", "Cyclones, points per decade", "Cold spells, points per decade"], rows), "",
            "Trends are Theil–Sen slopes with 95% intervals.", "", "![Since 1982](figures/fig5_since_1982.png)", ""]


def km2(s: dict, sign: int = 1, unit: float = 1e3, digits: int = 0) -> str:
    """An area on an average day, in thousands of km2: −116 [−174, −69]."""
    lo, hi = sorted((sign * s["lo"] / unit, sign * s["hi"] / unit))
    return plain({"estimate": sign * s["estimate"] / unit, "lo": lo, "hi": hi}, digits)


def held(yes: bool) -> str:
    return "yes" if yes else "no"


def _zones(f: Facts) -> list[str]:
    """Addendum F: the same balance, counted in km2 of hospitable water."""
    z, rows, two, both = f.zones, [], [], f.shares("main")
    first, second = (k for k, _, _ in run.HALVES)
    for n in (*f.oceans, "all"):
        r, name, whole = z[n], "**All six**" if n == "all" else n, sum(z[o]["waters_km2"] for o in f.oceans)
        own = [f"{z['all']['usual_km2'] / 1e6:.1f} ({100 * z['all']['usual_km2'] / whole:.0f}%)", "", "", ""] if n == "all" else [
            f"{r['usual'] * r['waters_km2'] / 1e6:.1f} ({100 * r['usual']:.0f}%)", f"{r['level']:.3f}", points(r["beta"], 1), points(r["strength"]["cyclone"], 1)]
        rows.append([name, *own, km2(r["loss"], -1), km2(r["gain"]), f"**{share(r)}**", share(both[figures.SIX if n == "all" else n])])
        c = r["change"]
        two.append([name, km2(r[first]["loss"], -1), km2(r[second]["loss"], -1), km2(r[first]["gain"]), km2(r[second]["gain"]), share(r[first]), share(r[second]),
                    points(c["share"]) + " points" if "share" in c else "cannot be told", share(r["richest quarter"])])
    six, chl, home = z["all"], both[figures.SIX]["share"], z[run.HOME]["beta"]["estimate"]
    mid = six["share"]["estimate"]
    return ["## 11. Hospitable water", "", "The same balance once more, counted in km² (Addendum F of the plan). Water is called hospitable when its chlorophyll lies above the median of its ocean, so half of what was seen is "
            "hospitable. It is a name for the richer half and says nothing about the needs of a species.", "",
            table(["Ocean", "Usually hospitable (million km²)", "Chlorophyll above (mg m⁻³)", "In a heatwave (points)", "After a passage, mean of 72 days and 300 km (points)", "Heatwaves take (1,000 km² on an average day)",
                   "Cyclones add", "Share given back", "Share in chlorophyll"], rows), "",
            "The two halves of the record, and the richest quarter of the waters instead of the richer half:", "",
            table(["Ocean", f"Heatwaves take, {first.replace('-', '–')}", second.replace("-", "–"), f"Cyclones add, {first.replace('-', '–')}", second.replace("-", "–"), f"Share given back, {first.replace('-', '–')}",
                   second.replace("-", "–"), "Change", "Share, richest quarter"], two), "",
            f"Written down before: heatwaves take hospitable water in all six oceans, clearly ({held(all(clear(z[n]['beta']) < 0 for n in f.oceans))}); in the North Indian Ocean the step lies between 10 and 20 points "
            f"({held(-0.2 <= home <= -0.1)}, {signed(100 * home)}); cyclones add some in every ocean ({held(all(z[n]['gain']['estimate'] > 0 for n in f.oceans))}; clearly so in "
            f"{words([n for n in f.oceans if clear(z[n]['gain']) > 0])}); for all six together the share lies between 25 and 60% ({held(0.25 <= mid <= 0.6)}, {100 * mid:.0f}%), clearly below 100% ({held(six['share']['hi'] < 1)}), "
            f"and is lower in the second half ({held(six['change'].get('share', {'hi': 1})['hi'] < 0)}).", "",
            f"The rule for the paper: does the share lie outside the interval of the share in chlorophyll, {part(chl)}? {held(not chl['lo'] <= mid <= chl['hi']).capitalize()}: {100 * mid:.1f}% against an upper end of "
            f"{100 * chl['hi']:.1f}%.", "", "![Hospitable water](figures/fig9_zones.png)", ""]


def when(step: str, told: bool = False) -> str:
    """A step of the timeline in words. ``told``: the first or last days of the heatwave have steps of their own."""
    kind, _, k = step.partition(" ")
    days = f"{8 * int(k) - 7}–{8 * int(k)}" if k else ""
    return {"before": f"{days} days before the start", "first": f"days {days} of the heatwave", "during": "the days between" if told else "in the heatwave", "last": "its last 8 days",
            "after": f"{days} days after the end"}[kind]


def waited(s: dict, last: int = 9) -> str:
    """The step in which something has happened, as days: 8 [8–16]; beyond the last step: more than 72."""
    say = lambda k: f"{8 * int(round(k))}" if k <= last else f"more than {8 * last}"                       # noqa: E731
    return f"{say(s['estimate'])} [{say(s['lo'])}–{say(s['hi'])}]"


def _timeline(f: Facts) -> list[str]:
    """Addendum G: the course of both extremes in steps of 8 days."""
    t = f.timeline
    lengths, ends = ("short", "medium", "long", "all"), ("without a storm", "with a storm")
    title = {"short": "Short (5–15 days)", "medium": "Medium (16–40)", "long": "Long (more than 40)", "all": "All in one curve", "without a storm": "No storm at the end", "with a storm": "A storm at the end"}
    write = {"chl": change, "zone": lambda s: points(s, 1)}
    order = ["before 4", "before 3", "before 2", "before 1", "first 1", "first 2", "first 3", "first 4", "during", "last", *(f"after {k}" for k in range(1, 10))]
    name = {"during": "in the heatwave (medium, long: the days between)"}
    out = ["## 12. The timeline", "", "How the loss builds up and how long it stays (Addendum G of the plan). Every day has its place in the life of each heatwave near it; every place is one term of the heatwave regression. All six oceans together, "
           "each counting by its heatwave area and days.", ""]
    for y, what in (("chl", "Chlorophyll"), ("zone", "Hospitable water, in points")):
        c, w = t["all"][y], write[y]
        out += [f"**{what}, by the length of the heatwave**", "", table(["When", *(title[k] for k in lengths)], [[name.get(s, when(s)), *(w(c[k]["steps"][s]) if s in c[k]["steps"] else "" for k in lengths)] for s in order]), ""]
        rows = [[name.get(s, when(s)) if s != "during" else "in the heatwave, before its last 8 days", *(w(c[k]["steps"][s]) for k in (*ends, "difference"))] for s in order if s in c[ends[0]]["steps"]]
        out += [f"**{what}, by how the heatwave ends**", "", table(["When", *(title[k] for k in ends), "Difference"], rows), ""]
    lift = t["cyclone"]["all"]
    rows = [[f"{8 * k - 7}–{8 * k} days before", *(write[y](lift[y]["before"][4 - k]) for y in write)] for k in range(4, 0, -1)]
    rows += [[f"{8 * k}–{8 * k + 7} days after", *(write[y](lift[y]["after"][k]) for y in write)] for k in range(9)]
    out += ["**The cyclone on the same axis**, mean over 300 km:", "", table(["Passage", "Chlorophyll", "Hospitable water (points)"], rows), "", "**Read off by the rules of the plan**", ""]
    rows = []
    for y, what in (("chl", "Chlorophyll"), ("zone", "Hospitable water")):
        for k in (*lengths, *ends):
            r = t["all"][y][k]
            rows.append([what if k == lengths[0] else "", title[k], write[y](r["in the heatwave"]), waited(r["half gone"]), f"{8 * r['clearly below for']} days" if r["clearly below for"] else "not at all", part(r["tail"]), part(r["before"])])
    out += [table(["Measure", "Heatwaves", "In the heatwave, all days", "Less than half of the loss left within (days)", "Clearly below zero for", "Loss of the 72 days after, part of the loss during (below 0: a gain)", "Loss 25–32 days before, part of the loss during"], rows), ""]
    rows = [[what, write[y](q["full"]), part(q["first 8 days"]), waited(q["half there"], 4), write[y](q["growth"])] for y, what in (("chl", "Chlorophyll"), ("zone", "Hospitable water")) for q in (t["all"][y]["long"],)]
    out += ["Long heatwaves: how the loss builds up.", "", table(["Measure", "Full loss, from day 33 on", "There in the first 8 days", "Half there within (days)", "Days 25–32 less days 1–8"], rows), ""]
    rows = []
    for n in f.oceans:
        c, d = t[n]["chl"]["all"], t[n]["chl"]["difference"]["steps"]
        rows.append([n, *(change(c["steps"][s]) for s in ("before 4", "during", "after 1", "after 3", "after 9")), waited(c["half gone"]), part(c["tail"]), change(d["after 1"]), change(d["after 3"])])
    out += ["Ocean by ocean, chlorophyll, all heatwaves in one curve:", "", table(["Ocean", "25–32 days before", "In the heatwave", "1–8 days after", "17–24 days after", "65–72 days after", "Less than half left within (days)",
                                                                                       "Loss of the 72 days after, part of the loss during", "With less without a storm, 1–8 days after", "17–24 days after"], rows), ""]
    return [*out, *_foretold(f), "![The timeline](figures/fig10_course.png)", "", "The same for hospitable water: ![The timeline of hospitable water](figures/figS3_course_zone.png)", ""]


def _foretold(f: Facts) -> list[str]:
    """What was written down before for the timeline, line by line, and what the rules for reading it say."""
    out = []
    for y, what in (("chl", "Chlorophyll"), ("zone", "Hospitable water")):
        c = f.timeline["all"][y]
        long, after, late = c["long"], c["with a storm"], c["difference"]["steps"]
        s, inside = long["steps"], {k: c[k]["in the heatwave"]["estimate"] for k in ("short", "long")}
        grows = all(s[f"first {k + 1}"]["estimate"] < s[f"first {k}"]["estimate"] for k in (1, 2, 3))
        out.append(f"- **{what}.** Long heatwaves take more per day than short ones ({held(inside['long'] < inside['short'])}). Their loss grows over the first 32 days "
                   f"({held(clear(long['growth']) < 0)}; in every step: {held(grows)}). At least half of the full loss is there in the first 8 days ({held(long['first 8 days']['estimate'] >= 0.5)}). "
                   f"Less than half is left within 24 days after the end ({held(all(c[k]['half gone']['estimate'] <= 3 for k in ('short', 'medium', 'long', 'all')))}). After long ones something is clearly missing 40 days after "
                   f"({held(clear(s['after 5']) < 0)}), and nothing is clear at 65–72 days ({held(not clear(s['after 9']))}). With a storm at the end less than half is left within 8 days ({held(after['half gone']['estimate'] <= 1)}); "
                   f"the water is clearly greener than without one in each of the first three steps ({held(all(clear(late[f'after {k}']) > 0 for k in (1, 2, 3)))}: "
                   f"{', '.join(held(clear(late[f'after {k}']) > 0) for k in (1, 2, 3))}); no clear difference is left in the last 24 of the 72 days ({held(not any(clear(late[f'after {k}']) for k in (7, 8, 9)))}).")
        early = max(c[k]["before"]["estimate"] for k in ("short", "medium", "long", "all"))
        left = [k for k in ("short", "medium", "long", "all", "without a storm", "with a storm") if c[k]["half gone"]["estimate"] > 9]
        out.append(f"  The rules for reading: a loss 25–32 days before of more than half of the loss in the heatwave ({held(early > 0.5)}, at most {100 * early:.0f}%); more than half left after 72 days "
                   f"({words(left) if left else 'no'}); no clear difference between the two kinds of end in the first 24 days ({held(not any(clear(late[f'after {k}']) for k in (1, 2, 3)))}).")
    return ["**Written down before, and what came of it**", "", *out, ""]


def _check(f: Facts) -> list[str]:
    tiny = lambda x: "0" if x == 0 else f"{x:.0e}"                                                          # noqa: E731
    rows, slopes = [], []
    for n, c in f.checks.items():
        i, z, r = c["inputs"], c.get("cleaned_normal", {}), c["regression"]
        days = max(v for k, v in i.items() if k.startswith("share_of"))
        rows.append([n, f"{i['cells']} × {i['periods']:,}", tiny(days), f"{i['storm_passages_compared']:,}, of which {i['storm_differences_number']} differ",
                     *(f"{tiny(i[f'{y}_largest_difference'])}, {i[f'{y}_missing_differs']} gaps differ" for y in ("chl", "bbp")),
                     tiny(max(v for k, v in z.items() if k.endswith("largest_difference"))) if z else ""])
        pairs = [("Heatwave step", r["heatwave_step"]), *((f"Lift, ring {k + 1}, after {8 * r['lift_lag']} days", v) for k, v in enumerate(zip(*r["lift"])))]
        slopes += [[n if k == 0 else "", f"{r['cells']:,}" if k == 0 else "", name, *(minus(f"{v:.6f}") for v in two)] for k, (name, two) in enumerate(pairs)]
    return ["## 13. The second calculation", "", "Heatwave days, storm distances, anomalies, the correction of the normal and one of each regression were worked out again from the raw files with separate, plain code "
            "(`src/picopast/two_extremes/check.py`). Largest differences from the main code:", "",
            table(["Ocean", "Cells × periods", "Share of heatwave, strong and cold days", "Storm passages compared", "Chlorophyll anomaly (log10)", "Backscattering anomaly (log10)", "Correction of the normal (log10)"], rows), "",
            "The two regressions, every ninth cell, in log10:", "", table(["Ocean", "Cells", "Effect", "Plain code", "Main code"], slopes), "", *(_course_again(f) if f.second_course else []),
            *(_pixels(f.pixels) if f.pixels else [])]


def _course_again(f: Facts) -> list[str]:
    rows = [[n if way == "length" else "", f"{c['cells']}" if way == "length" else "", {"length": "by length", "all": "all in one curve", "end": "by how they end"}[way], f"{c[way]['steps']}", f"{c[way]['largest_difference']:.0e}",
             f"{c[way]['largest_step']:.3f}"] for n, c in f.second_course.items() for way in ("length", "all", "end")]
    days, other = (sum(c[k] for c in f.second_course.values()) for k in ("days", "days_counted_differently"))
    return ["The timeline, every 60th cell: heatwaves followed day by day in a plain loop, ordinary least squares on a table with one row per cell and period. "
            f"{other} of the {days:,} days compared are counted differently: the temperature is stored in hundredths of a degree and can lie exactly on the threshold; the plain code then says not above it, in the main code rounding decides.", "",
            table(["Ocean", "Cells", "Curves", "Steps", "Largest difference from the main code (log10)", "Largest step (log10)"], rows), ""]


def _pixels(t: dict) -> list[str]:
    said = lambda q: [signed(100 * (10.0 ** q["mean"] - 1), 2) + "%", f"{100 * (10.0 ** q['rms'] - 1):.1f}%"]             # noqa: E731
    return ["### Four pixels for 36", "", f"The study reads four of the 36 satellite pixels of a cell. In the square of {t['side']}° of every ocean that holds the most study cells all 36 were read as well, "
            f"for the periods that start on {', '.join(t['dates'])}. Mean of the four against the mean of all valid ones:", "",
            table(["Ocean", "Values", "Chlorophyll: average difference", "in a single value (root mean square)", "Backscattering: average difference", "in a single value", "Values that only 36 pixels give"],
                  [["All six" if n == "all" else n, f"{t[n]['chl']['values']:,}", *said(t[n]["chl"]), *said(t[n]["bbp"]), f"{100 * t[n]['chl']['missed']:.1f}%"] for n in (*world.BASINS, "all")]), ""]


def main() -> Path:
    f = Facts()
    figures.main(f.versions())
    PAGE.write_text(page(f))
    return PAGE


if __name__ == "__main__":
    print(main(), stage.YEARS, "years", len(world.BASINS), "oceans")
