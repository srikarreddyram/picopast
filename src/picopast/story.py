"""One question, one answer, seven steps: the story every PicoPast document tells.

The five research questions of Review 0 are part of it: ``review0`` gives each one's answer and what the story takes from it.
``picopast story`` writes ``docs/storyline.md`` and the story block of ``README.md``. The article, the deck and the panel
answers read the same ``facts()``. Every number comes from a result file. Every step names the results it rests on, and
``check`` refuses to write the story when one of them no longer holds, so a document can never tell more than the
results support.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pandas as pd

from picopast import witnesses
from picopast.explorer.zone_data import days
from picopast.habitat_report import MINUS, lasting, minus, num, pts, share, span
from picopast.meta import PROJECT_TITLE, TITLE_STATUS

ROOT = Path("data/interim")
STORYLINE, README = Path("docs/storyline.md"), Path("README.md")
MARK = ("<!-- story:start (written by `picopast story`; change src/picopast/story.py, not this block) -->",
        "<!-- story:end -->")
FILES = {                       # name -> (file under data/interim, the command that writes it)
    "zone": ("habitat/comparison.json", "habitat-compare"),
    "forecast": ("habitat/forecast.json", "habitat-forecast"),
    "history": ("habitat/reach_history.json", "habitat-history"),
    "stress": ("stress/storms_results.json", "stress-storms"),
    "model": ("stress/model_results.json", "stress-model"),
    "bloom": ("storms/final_results.json", "final-test"),
    "ends": ("heatwave_end/results.json", "heatwave-end"),
    "gate": ("route_d/results.json", "route-d"),
    "ships": ("accuracy/ship_checks_new.json", "ship-checks"),
    "live": ("habitat/now/forecast_now.json", "forecast-now"),
}
RULER = {                       # how good is the ruler: the checks of 28 December 2026
    "inputs": ("accuracy/new_inputs/results_peuk.json", "new-inputs"),
    "elsewhere": ("accuracy/other_seas.json", "other-seas"),
    "settings": ("accuracy/settings/summary.json", "model-settings"),
}
SECOND = "accuracy/second_record/second_record.json"        # `picopast second-record`; the story can be told without it
REVIEW0 = {                     # the results that answer the five questions of Review 0
    "routes": ("reconstruct/validation_snpp_operational.csv", "reconstruct"),
    "scale": ("reconstruct/final_snpp_operational.json", "reconstruct"),
    "bands": ("rq2/scores.csv", "rq2"),
    "spectrum": ("route_b/scores.csv", "route-b"),
    "sensors": ("../products/reconstruction/snpp_vs_noaa20_8D.csv", "sensor-comparison"),
    "indices": ("climate/lag_correlations_no_sst_snpp.csv", "climate"),
    "phases": ("climate/monsoon_no_sst_snpp.csv", "climate"),
    "seas": ("check_c_by_sea_operational.json", "fallback-checks"),
}


class StoryError(RuntimeError):
    """A step of the story rests on a result that is missing or no longer holds."""


@dataclass(frozen=True)
class Step:
    title: str                                  # the claim, as a heading
    text: str                                   # two to four sentences
    short: str                                  # one sentence for the README
    rows: tuple[tuple[str, str, str, str], ...]  # (result, estimate, status, report under docs)
    needs: tuple[tuple[str, bool], ...]         # (result the claim rests on, does it hold)


@dataclass(frozen=True)
class Check:
    """One check of the ruler."""
    question: str
    answer: str
    report: str                                 # under docs


@dataclass(frozen=True)
class Asked:
    """One research question of Review 0."""
    id: str
    question: str                               # as asked at Review 0, in plain words
    answer: str
    use: str                                    # what the story takes from it
    report: str                                 # under docs
    holds: bool                                 # does the result still support the answer


# ---------------------------------------------------------------- numbers

def available(root: Path = ROOT) -> bool:
    return all((Path(root) / f).exists() for f, _ in FILES.values())


def _need(files: dict, root: Path) -> None:
    missing = [f"{f} (run `picopast {c}`)" for f, c in files.values() if not (Path(root) / f).exists()]
    if missing:
        raise StoryError("result files are missing: " + "; ".join(missing))


def load(root: Path = ROOT) -> dict:
    _need(FILES, root)
    return {k: json.loads((Path(root) / f).read_text()) for k, (f, _) in FILES.items()}


def _interval(x: dict, key: str = "effect") -> dict:
    """Any of the project's result records as {estimate, lo, hi}."""
    return {"estimate": x[key], "lo": x["lo"], "hi": x["hi"]}


def _percent(x: dict, down: bool = False, base: float = math.e) -> tuple[str, str]:
    """A difference in logs as a percentage change: ('11%', '[4–17%]'); `down` states a fall as a positive number."""
    v = [100 * (base ** x[k] - 1) for k in ("estimate", "lo", "hi")]
    if down:
        v = [-v[0], -v[2], -v[1]]
    mid, lo, hi = (round(x) for x in v)                                     # whole numbers: no "-0%"
    return minus(f"{mid}%"), f"[{lo}–{hi}%]" if lo >= 0 else minus(f"[{lo:+d}%, {hi:+d}%]")


def _whole(x: dict, scale: float = 100, sign: bool = False) -> str:
    return minus(f"{scale * x['estimate']:{'+' if sign else ''}.0f}")


def facts(root: Path = ROOT) -> dict:
    """Every number the story uses, as text, plus the raw results under 'raw'."""
    R = load(root)
    m, z, f, h = R["zone"]["main"], R["zone"], R["forecast"], R["history"]["sea"]["blocks"]
    q4, s = m["Q4"], R["stress"]["q2"]
    lnS, stress, relief, supply = (_interval(x) for x in (s["h1"]["lnS"], s["h1"]["Q"], s["h2a"]["dQ"], s["h2a"]["dlnS"]))
    t1, t4 = R["bloom"]["t1"], R["bloom"]["secondary"]["T4 storm minus no-storm control"]
    ends = {k: _interval(v, "value") for k, v in R["ends"]["W1"]["primary"]["north"]["all"].items()}
    right = {k: {n: f[k]["levels"][n]["right"]["estimate"] for n in ("full model", "climatology", "persistence")}
             for k in ("h1", "h2")}
    N = {
        # hospitable water
        "q1": pts(m["Q1"]), "q2": pts(m["Q2"]), "q3": pts(m["Q3"]), "interaction": pts(m["interaction"]),
        "take": _whole({"estimate": -m["Q1"]["estimate"]}), "give_normal": _whole(m["Q2"]), "give_hot": _whole(m["Q3"]),
        "before": _whole({"estimate": -m["before_storm"]["estimate"]}), "after": _whole(m["reset"]),
        "before_ci": pts(m["before_storm"]), "after_ci": pts(m["reset"]),
        "lasts_normal": lasting(z["class_lags"]["C"]), "lasts_hot": lasting(z["class_lags"]["B"]),
        "storms_normal": m["counts"]["C"]["storms"], "storms_hot": m["counts"]["B"]["storms"],
        # the balance
        "back": f"{100 * q4['ratio']['estimate']:.0f}%", "back_num": num(q4["ratio"], 2, sign=False),
        "back_ci": f"[{100 * q4['ratio']['lo']:.0f}–{100 * q4['ratio']['hi']:.0f}%]",
        "strength_heat": _whole(q4["strength"]["heatwave"], sign=True), "strength_heat_ci": pts(q4["strength"]["heatwave"]),
        "strength_cyclone": _whole(q4["strength"]["cyclone"], sign=True),
        "strength_cyclone_ci": pts(q4["strength"]["cyclone"]),
        "reach_heat": _whole(q4["reach"]["heatwave"]) + "%", "reach_cyclone": _whole(q4["reach"]["cyclone"]) + "%",
        "reach_heat_ci": share(q4["reach"]["heatwave"], 1), "reach_cyclone_ci": share(q4["reach"]["cyclone"], 1),
        "times": _whole(q4["reach"]["times"], 1), "times_ci": num(q4["reach"]["times"], 1, sign=False),
        "cells_first": pts(z["cell_by_cell"]["change"]["first_two"]), "cells_gain": _whole(z["cell_by_cell"]["change"]
                                                                                           ["first_two"], sign=True),
        "cells_back": _back(z["cell_by_cell"]["change"]), "level_back": _back(z["cell_by_cell"]["level"]),
        "cells_num": num(z["cell_by_cell"]["change"]["ratio"], 2, sign=False),
        "level_num": num(z["cell_by_cell"]["level"]["ratio"], 2, sign=False),
        "halves": [(k, _whole(x["cells"], sign=True)) for k, x in z["halves"].items()],
        "back_300": _back(z["sensitivity"]["discs of 300 km"]["Q4"]), "back_bay": _back(z["by_sea"]["Bay of Bengal"]["Q4"]),
        "same_as_chlorophyll": f"{100 * z['chlorophyll']['agreement']['share']:.0f}%",
        "placebo_normal": pts(z["placebo"]["Q2"]), "placebo_hot": pts(z["placebo"]["Q3"]),
        "thinner": f"{abs(z['mechanism']['mld']['Q1']['estimate']):.1f} m",
        "colder": f"{abs(z['mechanism']['t100']['Q2']['estimate']):.1f} °C",
        "waters": f"{z['facts']['study_area_km2'] / 1e6:.1f} million km²",
        # energy stress at storm points (Q10 = 2 unless said otherwise)
        "h1s": num(lnS, 3), "h2a": num(relief, 3), "h2b": num(_interval(s["h2b"]["dQ"]), 3),
        "h3": share(_interval(s["h3"])), "stress_up": _percent(stress), "supply_down": _percent(lnS, down=True),
        "relief": _percent(relief, down=True), "supply_up": _percent(supply),
        "stress_storms": R["stress"]["counts"]["storms"],
        # the final bloom test and the ending of heatwaves
        "bloom": num(_interval(t1), 3), "bloom_pct": _percent(_interval(t1), base=10), "bloom_storms": t1["n_storms"],
        "t4_pct": _percent(_interval(t4), down=True, base=10),
        "ends_times": f"{ends['hr']['estimate']:.1f}", "ends_times_ci": num(ends["hr"], 1, sign=False),
        "ends_share": share(ends["share"], 1), "ends_share_only": f"{100 * ends['share']['estimate']:.1f}%",
        "ends_touch": f"{100 * ends['exposed_share_of_days']['estimate']:.2f}%",
        # reach since 1982
        "blocks": [{"years": span(b), "heat": share(b["heatwave"], 1), "cyclone": share(b["cyclone"], 1),
                    "heat_only": f"{100 * b['heatwave']['estimate']:.0f}%",
                    "cyclone_only": f"{100 * b['cyclone']['estimate']:.0f}%",
                    "times": num(b["times"], 1, sign=False), "times_only": _whole(b["times"], 1)} for b in h],
        # the forecast
        "right1": f"{100 * right['h1']['full model']:.0f}%", "right2": f"{100 * right['h2']['full model']:.0f}%",
        "season": f"{100 * right['h1']['climatology']:.0f}%", "stays1": f"{100 * right['h1']['persistence']:.0f}%",
        "stays2": f"{100 * right['h2']['persistence']:.0f}%",
        "right_storm": f"{100 * f['h1']['conditions']['after cyclones']['level']['right']['estimate']:.0f}%",
        "right_quiet": f"{100 * f['h1']['conditions']['elsewhere']['level']['right']['estimate']:.0f}%",
        "better1": num(f["h1"]["versus"]["climatology"]["brier_skill"]),
        "better2": num(f["h2"]["versus"]["climatology"]["brier_skill"]),
        "ocean1": num(f["h1"]["versus"]["history model"]["brier_skill"]),
        "ocean2": num(f["h2"]["versus"]["history model"]["brier_skill"]),
        "perfect1": f"{100 * f['h1']['perfect_over_full']['brier_skill']['estimate']:.0f}%",
        "perfect2": f"{100 * f['h2']['perfect_over_full']['brier_skill']['estimate']:.0f}%",
        "tested_cells": f"{f['h1']['test_rows'] / 1e6:.1f} million",
        "live": live(R["live"]),
        # the record
        "gate": num(_interval(R["gate"]["groups"]["peuk"]["moana_stats"], "rho"), 2, sign=False),
        "model_skill": num(_interval(R["model"]["primary"]["temporal"]["skill"]["lgbm vs climatology"], "skill")),
        "raw": R,
    }
    asked = review0(N, root)                                                # names the missing files before they are read
    by_sea = json.loads((Path(root) / REVIEW0["seas"][0]).read_text())["peuk"]
    arabian, bay = by_sea["Arabian Sea"], by_sea["Bay of Bengal"]
    newer, cruise = next(x for x in R["ships"]["record"]["rows"] if x["estimate"] == "index"), R["ships"]["bay"]
    N |= {"review0": asked, "ship_stations": arabian["n"] + bay["n"], "ship_arabian": arabian["n"], "ship_bay": bay["n"],
          "gate_arabian": num(_interval(arabian, "rho"), 2, sign=False),
          "ship_new": num(_interval(newer, "rho"), 2, sign=False), "ship_new_n": newer["n"], "ship_new_cruises": newer["n_clusters"],
          "ship_new_holds": newer["verdict"] == "consistent",
          "ship_new_poor": R["ships"]["record"]["control"]["index_range"][1] < min(R["ships"]["record"]["control"]["thresholds"].values()), "ship_2025": cruise["groups"]["peuk"]["stats"]["n"]["value"],
          "ship_2025_days": cruise["station_days"], "ship_2025_clear": cruise["groups"]["peuk"]["verdict"] != "insufficient_matchups",
          "back_bay_chl": _back(z["chlorophyll"]["by_sea"]["Bay of Bengal"]["Q4"]), **other_waters(R["ships"])}
    N |= {"second": second(root), "witnesses": witnesses.facts(root)}
    return N | {"ruler": ruler(N, root)}


def second(root: Path = ROOT) -> dict | None:
    """The story's four tests on a full record made with more satellites; None where there is no such record or none was steady."""
    f = Path(root) / SECOND
    r = json.loads(f.read_text()) if f.exists() else {}
    if not r.get("chosen"):
        return None
    a, b = (r["tests"][k] for k in ("present", "second"))
    won = json.loads((Path(root) / RULER["inputs"][0]).read_text())["candidates"][r["chosen"]]
    return {"name": r["chosen"], "same": all(a["verdicts"][q]["reading"] == b["verdicts"][q]["reading"] for q in ("Q1", "Q2", "Q3", "Q4")),
            "back": _back(b["Q4"]), "ratio": b["Q4"], "closer": {t: f"{100 * won[t]['error_cut']['estimate']:.0f}%" for t in ("places", "times")}}


def other_waters(ships: dict) -> dict:
    """The colour rule behind the index against counts from the Pacific and the South China Sea, beside plain chlorophyll."""
    out = {}
    for name, key in (("pacific", "tara"), ("south", "south")):
        if not ships.get(key):
            raise StoryError(f"the check against counts from {'the Pacific' if key == 'tara' else 'the South China Sea'} is missing "
                             "(run `picopast ship-checks --fetch`)")
        x = ships[key]["groups"]["peuk"]
        a, d = x["all"], x["all"]["difference"]
        out |= {name: num(_interval(a["index"], "rho"), 2, sign=False), f"{name}_n": a["index"]["n"], f"{name}_holds": x["verdict"] == "consistent",
                f"{name}_chl": num(_interval(a["chl"], "rho"), 2, sign=False), f"{name}_adds": d["diff_lo"] > 0,
                f"{name}_versus": "better than plain chlorophyll" if d["diff_lo"] > 0 else "less well than plain chlorophyll" if d["diff_hi"] < 0 else
                "no better than plain chlorophyll"}
    south = ships["south"]["groups"]["peuk"]
    deep = south["deep"]
    return out | {"south_cruises": south["all"]["index"]["n_clusters"], "south_deep_adds": deep["difference"]["diff_lo"] > 0,
                  "south_deep": num(_interval(deep["index"], "rho"), 2, sign=False), "south_deep_chl": num(_interval(deep["chl"], "rho"), 2, sign=False)}


def live(x: dict) -> dict:
    """The forecast that is written down before its days begin: the new satellite, the months after the record, every issue so far."""
    def pc(v):
        return f"{100 * v:.0f}%"

    def day(t):
        return f"{pd.Timestamp(t):%-d %B %Y}"
    S, A = x["stand_in"], x["after"]
    own = [r for r in x["issues"] if r["before_it_began"]]                  # an issue whose days had begun is shown, not counted
    scored = [r for r in own if r["score"]]
    cells = sum(r["score"]["cells"] for r in scored)
    out = {"right1": pc(S["h1"]["level"]["NOAA-20"]["right"]["estimate"]), "right2": pc(S["h2"]["level"]["NOAA-20"]["right"]["estimate"]),
           "right1_ci": share(S["h1"]["level"]["NOAA-20"]["right"]), "right2_ci": share(S["h2"]["level"]["NOAA-20"]["right"]),
           "stands": all(S[h]["passes"] for h in ("h1", "h2")), "season": pc(S["h1"]["level"]["season"]["right"]["estimate"]),
           "after1": pc(A["h1"]["all"]["p"]["right"]), "after2": pc(A["h2"]["all"]["p"]["right"]),
           "after_season": pc(A["h1"]["all"]["season"]["right"]), "after_n": A["h1"]["periods"],
           "after_days": days(A["h1"]["by_period"][0]["start"], A["h1"]["by_period"][-1]["end"]), "scored": len(scored), "days": None}
    if own:
        r = max(own, key=lambda r: (r["start"], r["made_at_utc"]))
        out |= {"days": days(r["start"], r["end"]), "made": day(r["made_at_utc"]), "until": day(r["data_until"]), "file": r["file"], "lead": r["lead"],
                "expected": {s: pc(v) for s, v in r["expected"].items()}, "normal": {s: pc(v) for s, v in r["normal"].items()}}
    if scored:
        out |= {f"score_{k}": pc(sum(r["score"][k]["right"] * r["score"]["cells"] for r in scored) / cells) for k in ("p", "season")}
    return out


def ahead(N: dict) -> str:
    """The forecast nobody could check when it was made, in one or two sentences; empty when there is none."""
    x = N["live"]
    if not x["days"]:
        return ""
    many = "one such forecast has" if x["scored"] == 1 else f"{x['scored']} such forecasts have"
    return (f"It also looks ahead: the forecast for {x['days']} was written down on {x['made']}, before those days began, and is never changed."
            + (f" So far {many} been scored: {x['score_p']} right, the season alone {x['score_season']}." if x["scored"] else ""))


def _back(q4: dict) -> str:
    x = q4.get("ratio", q4)
    return f"{100 * x['estimate']:.0f}% [{100 * x['lo']:.0f}–{100 * x['hi']:.0f}%]"


# ---------------------------------------------------------------- what each step needs

def _above(x: dict, null: float = 0.0) -> bool:
    return x["lo"] > null


def _below(x: dict, null: float = 0.0) -> bool:
    return x["hi"] < null


def _contains(x: dict, null: float = 0.0) -> bool:
    return x["lo"] <= null <= x["hi"]


def steps(N: dict) -> list[Step]:
    R = N["raw"]
    m, v, q4 = R["zone"]["main"], R["zone"]["verdicts"], R["zone"]["main"]["Q4"]
    holds = {h: R["stress"]["q2"]["confirmatory"][h]["passes"] and R["stress"]["q3"]["confirmatory"][h]["passes"]
             for h in ("H1-S", "H2a", "H2b", "H3")}
    gates = [R["forecast"][k]["gates"] for k in ("h1", "h2")]
    first, last = R["history"]["sea"]["blocks"][0], R["history"]["sea"]["blocks"][-1]
    lose, gain, by_cell = q4["strength"]["heatwave"], q4["strength"]["cyclone"], R["zone"]["cell_by_cell"]
    groups = R["gate"]["groups"]
    a, c = N["blocks"][0], N["blocks"][-1]
    zone, stress = "reports/habitat_comparison.md", "reports/stress_storms.md"
    return [
        Step("First we built a ruler",
             "NASA's PACE satellite lets us estimate the smallest phytoplankton, but only since 2024. We checked its "
             "estimates against ship counts of 1993–2005, most of them from the Arabian Sea, and one group of three passed: "
             f"the picoeukaryotes (ρ {N['gate']}). We then carried that group back to 2012 with an older satellite, one map "
             f"every 8 days. {newer_ships(N)} {other_counts(N)} Water is **hospitable** where the index is above that sea's normal level.",
             "**We built a ruler:** a satellite record of the picoeukaryotes from 2012 to 2026, the only group of three "
             f"whose estimates passed our check against ship counts (1993–2005, mostly the Arabian Sea). {newer_in_short(N)}",
             (("PACE picoeukaryote estimate against ship counts of 1993–2005, Spearman ρ", N["gate"], "passes the trust gate",
               "reports/trust_gate_fallback.md"),
              (f"The record against ship counts of 2015–2019 in the east, {N['ship_new_n']} stations, Spearman ρ", N["ship_new"],
               "pre-registered, " + ("consistent" if N["ship_new_holds"] else "not consistent"), "reports/ship_checks_new.md"),
              (f"Its colour rule against ship counts of 2016–2018 in the Pacific, {N['pacific_n']} stations, Spearman ρ", N["pacific"],
               "pre-registered, " + ("consistent" if N["pacific_holds"] else "not consistent"), "reports/ship_checks_new.md"),
              (f"The same rule against ship counts of 2006–2012 in the South China Sea, {N['south_n']} stations, Spearman ρ within a cruise", N["south"],
               "pre-registered, " + ("consistent" if N["south_holds"] else "not consistent"), "reports/ship_checks_new.md")),
             (("picoeukaryotes pass the trust gate", groups["peuk"]["moana_verdict"] == "pattern consistent"),
              ("the other two groups do not",
               all(groups[g]["moana_verdict"] != "pattern consistent" for g in ("syn", "pro"))))),
        Step("Heatwaves take",
             f"In heatwave water, {N['take']} percentage points less of the sea is hospitable. Energy stress compares "
             "the energy that warm water makes ocean life demand with the phytoplankton there to supply it. Before a "
             f"storm it is {N['stress_up'][0]} {N['stress_up'][1]} higher in heatwave water. The demand half is true by "
             f"definition, because heatwaves are warm, so we tested the supply half: it is {N['supply_down'][0]} "
             f"{N['supply_down'][1]} lower.{in_the_water(N, 'heatwaves')}",
             f"**Heatwaves take:** {N['take']} points less of the sea is hospitable, and phytoplankton supply is "
             f"{N['supply_down'][0]} lower.",
             (("Q1: hospitable water, heatwave minus normal (points)", N["q1"], "pre-registered, clear", zone),
              ("H1-S: supply before a storm, heatwave minus normal (ln)", N["h1s"], "pre-registered, passes", stress), *heatwave_rows(N)),
             (("Q1 is clear and negative", v["Q1"]["clear"] and _below(m["Q1"])), ("H1-S passes", holds["H1-S"]),
              ("stress is higher in heatwaves", _above(R["stress"]["q2"]["h1"]["Q"])))),
        Step("Cyclones give back",
             f"After a cyclone passes, hospitable water rises by {N['give_normal']} points compared with similar waters "
             f"that had no cyclone. Energy stress falls by {N['relief'][0]} {N['relief'][1]}, mostly because supply rises by "
             f"{N['supply_up'][0]}. It lasts: {N['h3'].split(' ')[0]} of relieved places are still relieved 8 days "
             f"later. The extra hospitable water is clear for {N['lasts_normal']} days, or {N['lasts_hot']} days over "
             f"heatwave water.{in_the_water(N, 'cyclones')}",
             f"**Cyclones give back:** hospitable water rises by {N['give_normal']} points for a few weeks, and energy "
             f"stress falls by {N['relief'][0]}.",
             (("Q2: change after a cyclone, normal water (points)", N["q2"], "pre-registered, clear", zone),
              ("H2a: change in energy stress, storm minus no-storm years (ln)", N["h2a"], "pre-registered, passes", stress),
              ("H3: relieved places still relieved one period later", N["h3"], "pre-registered, passes", stress), *cyclone_rows(N)),
             (("Q2 is clear and positive", v["Q2"]["clear"] and _above(m["Q2"])), ("H2a passes", holds["H2a"]),
              ("H3 passes", holds["H3"]),
              ("the gain is there cell by cell, in both halves of the record", _above(by_cell["change"]["first_two"])
               and all(_above(x["cells"]) for x in R["zone"]["halves"].values())), ("the gain lasts a few weeks", 16 <= N["lasts_hot"] <= N["lasts_normal"] <= 40),
              ("supply carries most of the relief", abs(R["stress"]["q2"]["h2a"]["dlnS"]["effect"])
               > abs(R["stress"]["q2"]["h2a"]["dlnD"]["effect"])))),
        Step("We found no sign that a heatwave spoils the gift",
             f"Three tests looked for a difference and none found one: in energy stress, in hospitable water, and in the "
             f"chlorophyll bloom. Only the bloom test is precise enough to rule out a meaningful effect "
             f"({N['bloom_pct'][0]} {N['bloom_pct'][1]}, {N['bloom_storms']} storms, whole Indian Ocean). Heatwave water "
             f"that a cyclone hits goes from {N['before']} points below normal to {N['after']} points above it.",
             f"**A heatwave does not spoil the gift,** as far as we can see: three tests found no difference, and heated "
             f"water goes from {N['before']} points below normal to {N['after']} above.",
             (("Q3: change after a cyclone, heatwave water (points)", N["q3"], "pre-registered, clear", zone),
              ("Heatwave minus normal water in that change (points)", N["interaction"], "no detectable difference", zone),
              ("H2b: heatwave minus normal in the relief (ln)", N["h2b"], "pre-registered, fails", stress),
              (f"T1: heatwave effect on the bloom, {N['bloom_storms']} storms (log10, 99%)", N["bloom"],
               "final: no meaningful effect", "reports/cyclone_heatwave_final.md")),
             (("Q3 is clear and positive", v["Q3"]["clear"] and _above(m["Q3"])),
              ("no difference in hospitable water", _contains(m["interaction"])), ("H2b does not pass", not holds["H2b"]),
              ("T1 finds no meaningful effect", R["bloom"]["t1"]["verdict"] == "no meaningful effect"),
              ("heated water starts below normal", _below(m["before_storm"])),
              ("and ends above it", _above(m["reset"])))),
        Step("Yet the books do not balance",
             f"Cyclones give back only about **{N['back']}** {N['back_ci']} of what heatwaves take. The reason is mostly "
             f"reach. Where they strike, a heatwave takes {N['strength_heat'].lstrip(MINUS)} points and a cyclone, averaged "
             f"over two months, adds {N['strength_cyclone'].lstrip('+')}. But on an average day {N['reach_heat']} of "
             f"these waters is in a heatwave, while only {N['reach_cyclone']} has had a cyclone within the past two "
             f"months. {without_warming(N)}The heat itself tells the same story: "
             f"heatwave water under a cyclone is {N['ends_times']} times as likely to leave the heatwave that day, yet "
             f"cyclones account for only {N['ends_share_only']} of heatwave endings in the North Indian Ocean since 1982.",
             f"**Yet the books do not balance:** only about {N['back']} {N['back_ci']} comes back, mostly because "
             f"heatwaves reach about {N['times']} times as much water.{without_warming(N, short=True)}",
             (("Q4: share given back", N["back_num"], "pre-registered, clear", zone),
              ("Strength where it happens: heatwave (points)", N["strength_heat_ci"], "descriptive", zone),
              ("Strength where it happens: cyclone (points)", N["strength_cyclone_ci"], "descriptive", zone),
              ("Reach: heatwaves ÷ cyclones", N["times_ci"], "descriptive", zone),
              ("Q4 counted cell by cell: as a change; as a level", f"{N['cells_num']}; {N['level_num']}", "post-hoc check",
               zone), *balance_rows(N),
              ("Heatwave ending rate under a storm ÷ elsewhere, 1982–2026", N["ends_times_ci"], "pre-registered, clear",
               "appendix_cyclone_heatwave/heatwave_end.md"),
              ("Share of heatwave endings due to storms", N["ends_share"], "pre-registered",
               "appendix_cyclone_heatwave/heatwave_end.md")),
             (("Q4 is clear and below 1", v["Q4"]["clear"] and _below(q4["ratio"], 1.0)),
              ("so do both cell-by-cell counts", all(_below(by_cell[k]["ratio"], 1.0) for k in ("change", "level"))),
              ("heatwaves reach further", _above(q4["reach"]["times"], 1.0)),
              ("reach explains more of the gap than strength", all(
                  q4["reach"]["times"]["estimate"] > -lose["estimate"] / x > 0
                  for x in (gain["estimate"], by_cell["change"]["strength"]["estimate"],
                            by_cell["level"]["strength"]["estimate"]))),
              ("storms make heatwaves end more often",
               R["ends"]["W1"]["primary"]["north"]["verdict"] == "storms make heatwaves end more often"),
              ("but cause under 1% of the endings", R["ends"]["W1"]["primary"]["north"]["all"]["share"]["hi"] < 0.01))),
        Step("The gap in reach is recent" + (", and it comes from the warming" if the_warming(N) else ""),
             f"In {a['years']} heatwaves and cyclones reached about the same share of the sea on an average day "
             f"({a['heat_only']} and {a['cyclone_only']}). In {c['years']} heatwaves reach {c['heat_only']} and cyclones "
             f"still {c['cyclone_only']}. {rise(N)}{balance_then(N)}",
             f"**The gap is recent:** in {a['years']} both reached about the same share of the sea; in {c['years']} "
             f"heatwaves reach {c['heat_only']} and cyclones {c['cyclone_only']}.{rise(N, short=True)}{balance_then(N, short=True)}",
             (*((f"Reach {b['years']}: heatwaves; cyclones", f"{b['heat']}; {b['cyclone']}", "descriptive, post-hoc", zone)
                for b in N["blocks"]), *rise_rows(N), *then_rows(N)),
             (("reach was not detectably different at first", _contains(first["times"], 1.0)),
              ("heatwaves reach further now", _above(last["times"], 1.0)),
              ("the reach of cyclones has not clearly changed", first["cyclone"]["lo"] <= last["cyclone"]["hi"]
               and last["cyclone"]["lo"] <= first["cyclone"]["hi"]))),
        Step("We can see it coming, though less well after a cyclone",
             f"A forecast made from the recent state and the season calls {N['right1']} of the sea right for the next 8 "
             f"days and {N['right2']} for days 9 to 16; the season alone gets {N['season']}. It is weakest where a cyclone "
             f"has passed: {N['right_storm']} right against {N['right_quiet']} in quiet water, and beyond 8 days no "
             f"better there than the season. Adding today's ocean state did not help, so we do not claim it does. {ahead(N)}".rstrip(),
             f"**We can see it coming, though less well after a cyclone:** the forecast is right for {N['right1']} of "
             f"the sea over the next 8 days and {N['right2']} for days 9 to 16; the season alone gets {N['season']}."
             + (f" The forecast for {N['live']['days']} was written down before those days began." if N["live"]["days"] else ""),
             (("F1: error against the season, next 8 days; days 9–16 (Brier skill)", f"{N['better1']}; {N['better2']}",
               "gate passes", "reports/habitat_forecast.md"),
              ("F2: gain from today's ocean state (Brier skill)", f"{N['ocean1']}; {N['ocean2']}", "gate fails",
               "reports/habitat_forecast.md"),
              ("The same forecast from NOAA-20, called right: next 8 days; days 9–16", f"{N['live']['right1_ci']}; {N['live']['right2_ci']}",
               "pre-registered, passes", "reports/forecast_now.md"),
              (f"In the {N['live']['after_n']} periods after the record ended; the season alone",
               f"{N['live']['after1']}, {N['live']['after2']}; {N['live']['after_season']}", "descriptive", "reports/forecast_now.md")),
             (("F1 passes at both leads", all(g["F1"] for g in gates)), ("F2 fails at both leads",
                                                                         not any(g["F2"] for g in gates)),
              ("the forecast is weakest after cyclones", R["forecast"]["h1"]["conditions"]["after cyclones"]["level"]
               ["right"]["hi"] < R["forecast"]["h1"]["conditions"]["elsewhere"]["level"]["right"]["lo"]),
              ("NOAA-20 can stand in for Suomi NPP", N["live"]["stands"]),
              ("and there no better than the season at days 9 to 16", _contains(
                  R["forecast"]["h2"]["conditions"]["after cyclones"]["versus"]["climatology"]["brier_skill"])))),
    ]


# ---------------------------------------------------------------- what other data say about a step: told only where the result exists

def in_the_water(N: dict, what: str) -> str:
    """One sentence on the floats, which owe nothing to a satellite."""
    f = N["witnesses"]["floats"]
    if not f:
        return ""
    if not f["agree"][what]:
        return " Floats that measure chlorophyll in the water do not show this clearly."
    if what == "heatwaves":
        return f" Floats in the water see it too: {f['heat']} less chlorophyll near the surface."
    return f" Floats in the water see it too: {f['storm']} more chlorophyll near the surface" + (
        f", and {f['deep_gain']} more over the upper 100 m, so it is not only stirred up." if f["deep_clear"] else ", though not clearly over the upper 100 m.")


def _float_row(N: dict, what: str, words: str, key: str) -> list[tuple]:
    f = N["witnesses"]["floats"]
    return [(words, f[key], f"pre-registered, {'agrees' if f['agree'][what] else 'does not agree'}; interval post-hoc", witnesses.FILES["floats"][1])] if f else []


def heatwave_rows(N: dict) -> list[tuple]:
    x, e = N["witnesses"]["wrong"], N["witnesses"]["early"]
    return _float_row(N, "heatwaves", "Floats: less chlorophyll near the surface in heatwave water", "heat") + \
        ([(f"Q1 with the interval that heatwave dates from {x['years']} wrong years give (points)", x["interval"], "post-hoc check", witnesses.FILES["wrong"][1])] if x else []) + \
        ([("Q1 in 1997–2011, from a longer satellite record (points)", e["q1"], f"pre-registered, {e['reads']['Q1']}", witnesses.FILES["early"][1])] if e and e["fit"] else [])


def cyclone_rows(N: dict) -> list[tuple]:
    e = N["witnesses"]["early"]
    return _float_row(N, "cyclones", "Floats: more chlorophyll near the surface after a cyclone", "storm") + \
        ([("Q2 in 1997–2011, from a longer satellite record (points)", e["q2"], f"pre-registered, {e['reads']['Q2']}", witnesses.FILES["early"][1])] if e and e["fit"] else [])


def balance_rows(N: dict) -> list[tuple]:
    n, m, words = N["witnesses"]["others"], N["witnesses"]["moving"], {"holds": "holds", "open": "open", "falls": "does not hold"}
    return ([("Q4 with NOAA's own heatwave maps: share given back", n["back"], f"pre-registered, {'holds' if n['holds'] else 'does not hold'}", witnesses.FILES["others"][1])] if n else []) + \
        ([(what, m[k] or "cannot be read", f"added later, rule written first; {words[m[r]]}", witnesses.FILES["moving"][1])
          for what, k, r in (("Q4 with each place's warming trend taken out first: share given back", "back", "reading"),
                             ("Q4 with heatwaves counted against the 30 years before each year: share given back", "before", "before_reading"))] if m else [])


def without_warming(N: dict, short: bool = False) -> str:
    """The share given back when the warming itself is not counted as heatwaves; ends with a blank (``short``: starts with one), empty where it was not worked out."""
    m = N["witnesses"]["moving"]
    if not m:
        return ""
    if short:
        return f" If the warming itself is not counted as heatwaves, it is {m['back']}." if m["back"] else ""
    if not m["back"]:
        return f"If the warming of the sea is not counted as heatwaves, they reach {m['reach']} of these waters, and the balance cannot be read. "
    ends = {"holds": "more, but still only a part", "open": "the data cannot tell that from all of it", "falls": "more than they take"}[m["reading"]]
    return f"If the warming of the sea is not counted as heatwaves, they reach {m['reach']} of these waters and cyclones give back {m['back']}: {ends}. "


def the_warming(N: dict) -> bool:
    """Whether the growth of the reach vanishes when each place's warming trend is taken out."""
    return bool(N["witnesses"]["moving"] and N["witnesses"]["moving"]["is_the_warming"])


def rise(N: dict, short: bool = False) -> str:
    """Why heatwaves reach more of the sea than they did."""
    m = N["witnesses"]["moving"]
    if not m:
        return "" if short else "Part of that rise is the warming itself, because a heatwave is counted against a fixed 1991–2020 normal."
    then, now = m["then_now"]
    both = f"{now} then and now" if then == now else f"{then} then and {now} now"
    if short:
        return f" With each place's warming trend taken out, heatwaves reach {both}."
    return (f"{'That rise is' if m['is_the_warming'] else 'Part of that rise is'} the warming itself. This sea warms by {m['warming']} °C per decade, and a heatwave is counted against a fixed "
            f"1991–2020 normal. With each place's warming trend taken out, heatwaves reach {both}.")


def rise_rows(N: dict) -> list[tuple]:
    m = N["witnesses"]["moving"]
    return [("Reach of heatwaves with each place's warming trend taken out, 1982–1996; 2012–2026", f"{m['then']}; {m['now']}", "descriptive, rule written first", witnesses.FILES["moving"][1])] if m else []


def then_rows(N: dict) -> list[tuple]:
    e = N["witnesses"]["early"]
    if not e or not e["fit"]:
        return []
    told = "" if e["borne_out"] is None else f"; predicted about {e['expected']}: {'borne out' if e['borne_out'] else 'not borne out'}"
    return [("Q4 in 1997–2011: share given back", e["back"] or "cannot be read", f"pre-registered{told}", witnesses.FILES["early"][1])]


def balance_then(N: dict, short: bool = False) -> str:
    """The balance of the years before the record, where it can be read."""
    e = N["witnesses"]["early"]
    if not e or not e["fit"] or not e["readable"]:
        return ""
    if short:
        return f" In 1997–2011 cyclones gave back {e['back']}."
    return (f" The balance moved with it. A longer satellite record shows that in 1997–2011 cyclones gave back {e['back']}. From the reach alone we had predicted about {e['expected']}."
            + ("" if e["borne_out"] else " The prediction was not borne out."))


def review0(N: dict, root: Path = ROOT) -> list[Asked]:
    """The five questions of Review 0: the answer to each, and what the story takes from it."""
    _need(REVIEW0, root)
    T = {k: Path(root) / f for k, (f, _) in REVIEW0.items()}
    T = {k: json.loads(p.read_text()) if p.suffix == ".json" else pd.read_csv(p) for k, p in T.items()}
    months = {k: T[k].query("group == 'peuk' and split == 'temporal'") for k in ("routes", "bands", "spectrum")}   # months never seen
    skill = {"direct": months["routes"].set_index("model")["skill"]["A"], "niche": months["routes"].set_index("model")["skill"]["C"],
             "rebuilt": months["spectrum"].set_index("inputs")["skill"]["real-trained"]}
    seen = months["bands"].query("model == 'LightGBM'").set_index("inputs")["skill"]
    skill |= {"full": seen["full PACE spectrum"], "bands": seen["virtual VIIRS (5 bands)"]}
    pct = {k: minus(f"{100 * v:.0f}%") for k, v in skill.items()}
    s = T["sensors"]
    agree, gap = s["peuk_in_snpp_interval"].sum() / s["peuk_n"].sum(), s["peuk_diff"].abs().median() / T["scale"]["peuk"]["index_sd"]
    box = T["indices"].query("region == 'study_box' and group == 'peuk'")
    link = {k: d.loc[d["r"].abs().idxmax()] for k, d in box.groupby("index")}
    phase = T["phases"].query("region == 'study_box'").set_index("phase")
    high, low = phase["difference"].idxmax(), phase["difference"].idxmin()
    groups = {g: v["moana_verdict"] == "pattern consistent" for g, v in N["raw"]["gate"]["groups"].items()}
    return [
        Asked("RQ1", "Can PACE's estimates of the three groups be trusted here?",
              f"One of the three can, with limits: the picoeukaryotes follow the ship counts of 1993–2005 (ρ {N['gate']}), most of them "
              "from the Arabian Sea.", "The ruler uses this group only.", "reports/trust_gate_fallback.md",
              groups == {"peuk": True, "syn": False, "pro": False} and T["seas"]["peuk"]["Arabian Sea"]["lo"] > 0
              and sum(x["n"] for x in T["seas"]["peuk"].values()) == N["raw"]["gate"]["groups"]["peuk"]["moana_stats"]["n"]),
        Asked("RQ2", "How much of the signal is left in the older satellite's five bands?",
              f"Most of it for this group: the error is {pct['bands']} below the season's, against {pct['full']} with PACE's full "
              "spectrum.", "It can be carried back, with less detail.", "reports/rq2_information.md",
              0.5 < skill["bands"] / skill["full"] < 1),
        Asked("RQ3", "Which way of carrying it back to 2012 works best?",
              f"Learning straight from the older satellite: error {pct['direct']} below the season's. Rebuilding PACE's spectrum "
              f"first: {pct['rebuilt']}. Without ocean colour: {pct['niche']}.", "The record since 2012 is made this way.",
              "reports/route_b.md", skill["direct"] > skill["rebuilt"] > skill["niche"]),
        Asked("RQ4", "Do two satellites tell the same story?",
              f"Yes: {100 * agree:.0f}% of the values agree within their uncertainty, and the typical gap is {gap:.2f} SD.",
              "The index does not hang on one satellite.", "reports/sensor_comparison.md", agree >= 0.8 and gap < 0.05),
        Asked("RQ5", "What goes with the monsoon, El Niño, the Indian Ocean Dipole and heatwaves?",
              f"The index is highest {PHASE[high]} and lowest {PHASE[low]}. It is lower in El Niño (r "
              f"{minus(format(link['ONI'].r, '.2f'))}), in a positive Dipole (r {minus(format(link['DMI'].r, '.2f'))}) and in heatwaves.",
              "This became the main question, with cyclones added.", "reports/climate.md",
              all(x.r < 0 and x.p_fdr < 0.05 for x in link.values()) and phase["lo"][high] > 0 > phase["hi"][low]
              and _below(N["raw"]["zone"]["main"]["Q1"])),
    ]


def _right(x: dict) -> str:
    return f"{100 * x['estimate']:.0f}% [{100 * x['lo']:.0f}–{100 * x['hi']:.0f}%]"


def newer_ships(N: dict) -> str:
    """The check of the record in its own years, in one sentence."""
    where = f"{N['ship_new_n']} stations of {N['ship_new_cruises']} cruises in the east, 2015–2019"
    return (f"It also ranks the newer counts ({where}; ρ {N['ship_new']})." if N["ship_new_holds"] else
            f"Newer counts do not support it: it does not rank {where} (ρ {N['ship_new']}).")


def _not_deep(N: dict) -> str:
    """Where the rule's lead over chlorophyll in the South China Sea ends: said wherever the lead is."""
    return ", except in water deeper than 200 m" if N["south_adds"] and not N["south_deep_adds"] else ""


def other_counts(N: dict) -> str:
    """The colour rule in other waters, in words that never leave out chlorophyll."""
    told = {"pacific": "counts from a voyage through the Pacific, 2016–2018",
            "south": f"counts from {N['south_cruises']} cruises in the South China Sea, 2006–2012"}
    told = {k: f"{where} ({N[k + '_n']} stations; ρ {N[k]}{' within a cruise' if k == 'south' else ''})" for k, where in told.items()}
    yes = [f"{what}, {N[k + '_versus']}{_not_deep(N) if k == 'south' else ''}" for k, what in told.items() if N[k + "_holds"]]
    no = [what for k, what in told.items() if not N[k + "_holds"]]
    say = [f"The colour rule behind it does rank {', and '.join(yes)}."] if yes else []
    return " ".join(say + ([f"{'It' if yes else 'The colour rule behind it'} does not rank {' or '.join(no)}."] if no else []))


def against_chlorophyll(N: dict) -> str:
    """The colour rule beside plain chlorophyll in both waters; follows "does"."""
    return (f"{N['pacific_versus']} in the Pacific (ρ {N['pacific'].split(' [')[0]} and {N['pacific_chl'].split(' [')[0]}) and "
            f"{N['south_versus'].removesuffix(' than plain chlorophyll')} in the South China Sea ({N['south'].split(' [')[0]} and {N['south_chl'].split(' [')[0]})"
            f"{_not_deep(N)}")


def newer_in_short(N: dict) -> str:
    """The newer checks in one line, for the README: where they hold, and where chlorophyll does as well."""
    far = {k: name for k, name in (("pacific", "the Pacific"), ("south", "the South China Sea")) if N[f"{k}_holds"]}
    east = f"Newer counts in the eastern Indian Ocean {'support' if N['ship_new_holds'] else 'do not support'} the index"
    if not far:
        return f"{east if N['ship_new_holds'] else 'Newer counts do not support it'}."
    same = [name for k, name in far.items() if not N[f"{k}_adds"]] + (["the deep South China Sea"] if "south" in far and _not_deep(N) else [])
    beside = f", but plain chlorophyll does {'at least' if any('less' in N[k + '_versus'] for k in far) else 'about'} as well in {' and '.join(same)}" if same else \
        ", and it does better than plain chlorophyll"
    return f"Counts from {' and '.join(far.values())} support its colour rule{beside}. {east}."


def ruler(N: dict, root: Path = ROOT) -> list[Check]:
    """How good is the ruler? Every check of the picoeukaryote index, with the answer read from its result."""
    _need(RULER, root)
    T = {k: json.loads((Path(root) / f).read_text()) for k, (f, _) in RULER.items()}
    base, can = T["inputs"]["candidates"]["present"]["times"], T["inputs"]["candidates"]
    tried = {c: r for c, r in can.items() if c not in ("present", "noaa20")}
    cut = {c: min(r[t]["error_cut"]["estimate"] for t in ("places", "times")) for c, r in tried.items()}
    best = max(cut, key=cut.get)
    more = {t: tried[best][t]["error_cut"]["estimate"] for t in ("places", "times")}
    chosen = T["inputs"]["chosen"]
    seas = T["elsewhere"]["scores"]["as it is"]
    away = next(k for k in seas if k not in ("Arabian Sea", "Bay of Bengal"))
    x, own = seas[away], T["elsewhere"]["scores"][f"as it is, taught in the {away}"][away]
    order, final = T["settings"]["ranking"], T["settings"]["final"]
    name = {"neighbours": "the pixels next door", "aqua": "MODIS-Aqua", "occci": "OC-CCI, a blend of all satellites", "all": "all of them together",
            "occci alone": "OC-CCI instead of VIIRS"}
    present = 1 / min(order.values()) - 1                                   # the present settings' error above the best one's
    return [
        Check("Does it agree with PACE in months it never saw?",
              f"Yes. {_right(base['right'])} of pixels fall on the right side of the middle; the season alone gets {100 * base['right_season']:.0f}%.",
              "reports/confusion_matrices.md"),
        Check("Does it agree with cells counted on ships?",
              f"In the Arabian Sea in 1993–2005, yes (ρ {N['gate_arabian']}, {N['ship_arabian']} stations). In the east in 2015–2019, "
              + ("yes" if N["ship_new_holds"] else "no") + f" (ρ {N['ship_new']}, {N['ship_new_n']} stations)."
              + ("" if N["ship_2025_clear"] else " A cruise of 2025 in the Bay of Bengal was too cloudy to tell."), "reports/ship_checks_new.md"),
        Check("Does its colour rule work in another ocean?",
              f"{'Yes' if N['pacific_holds'] else 'No'}, against cells counted on a voyage through the Pacific in 2016–2018 (ρ {N['pacific']}, "
              f"{N['pacific_n']} stations). It does {N['pacific_versus']} (ρ {N['pacific_chl']}).", "reports/ship_checks_new.md"),
        Check("And against cells counted in the South China Sea?",
              f"{'Yes' if N['south_holds'] else 'No'}, within {N['south_cruises']} cruises of 2006–2012 (ρ {N['south']}, {N['south_n']} stations). It does "
              f"{N['south_versus']} (ρ {N['south_chl']}){_not_deep(N)}.", "reports/ship_checks_new.md"),
        *other_maps(N),
        Check(f"Does it work in a sea it never saw, the {away}?",
              ("Yes, against PACE: " if x["carries_over"] else "Not by our rule: ") + f"{_right(x['right'])} of pixels are on the right side; that sea's own "
              f"season gets {100 * x['season_right']:.0f}%, and a model trained there {_right(own['right'])}.", "reports/other_seas.md"),
        Check("Would more satellites make it better?",
              (f"Yes: with {name[chosen]} the error falls by {100 * more['places']:.1f}% in new places and {100 * more['times']:.1f}% in new months."
               + (f" On a full record made with more satellites the story's four tests {'say the same' if N['second']['same'] else 'do not all say the same'}: "
                  f"{N['second']['back']} given back." if N["second"] else "")
               if chosen else f"A little, too little to change it. The best addition ({name[best]}) lowers the error by {100 * more['places']:.1f}% in new "
               f"places and {100 * more['times']:.1f}% in new months; our rule asks for 3% in both."), "reports/new_inputs.md"),
        Check("Are the model's settings right?",
              f"Yes. None of {len(order) - 1} alternatives is better." if order["present settings"] <= min(order.values()) else
              f"Close to it. Of {len(order) - 1} alternatives the best is {100 * present:.1f}% better on average, and "
              + ("it held up on data kept aside." if final["replaces"] else "it did not hold up on data kept aside, so the settings stay."),
              "reports/model_settings.md"),
    ]


def other_maps(N: dict) -> list[Check]:
    """Other teams' plankton maps at the ship stations, where the comparison exists."""
    n = N["witnesses"]["others"]
    return [Check("Do other teams' plankton maps do better?", witnesses.plankton_maps(n), witnesses.FILES["others"][1])] if n else []


def check(S: list[Step]) -> list[Step]:
    broken = [f"\"{s.title}\" rests on \"{what}\", which no longer holds" for s in S for what, ok in s.needs if not ok]
    if broken:
        raise StoryError("the results no longer support the story: " + "; ".join(broken))
    return S


def check_review0(asked: list[Asked]) -> list[Asked]:
    broken = [a.id for a in asked if not a.holds]
    if broken:
        raise StoryError("the results no longer support the answers to the questions of Review 0: " + ", ".join(broken))
    return asked


# ---------------------------------------------------------------- the words around the steps

PHASE = {"ne_monsoon": "in the north-east monsoon", "spring_intermonsoon": "just before the summer monsoon",
         "sw_monsoon": "in the summer monsoon", "fall_intermonsoon": "just after the summer monsoon"}
SETTING = ("A marine heatwave puts a warm lid on the sea and keeps nutrients below. A cyclone breaks the lid. The North "
           "Indian Ocean gets both.")
QUESTION = ("Can cyclones undo what marine heatwaves do to phytoplankton, the microscopic algae that feed the sea?")


def answer(N: dict) -> str:
    return (f"Where a cyclone strikes, yes, for a few weeks. Across the sea, no. Heatwaves reach about {N['times']} times as "
            f"much water as cyclones do, so cyclones give back only about {N['back']} of the hospitable water that heatwaves "
            "take.")


def meaning(N: dict) -> str:
    return ("At today's reach, cyclones cannot make up for heatwaves. What a cyclone leaves behind is a pocket of better "
            "water that lasts a few weeks, not a recovery of the sea.")


def forecast_note(N: dict) -> str:
    """The forecast's record in four sentences, for a caption under its map."""
    return (f"Since 2020 the forecast has been right for {N['right1']} of the sea for the next 8 days and {N['right2']} for "
            f"days 9 to 16. The season alone gets {N['season']}. It is weakest where a cyclone has passed "
            f"({N['right_storm']}). It uses the recent state and the season; adding today's ocean state did not help.")


def failures(N: dict) -> list[str]:
    """What did not work. Reported everywhere the story is told."""
    return [f"**The ocean state adds nothing to the forecast.** Gate F2 failed at both leads. Told the ocean state of the "
            f"target days, the error falls by {N['perfect1']} to {N['perfect2']}, so a real ocean forecast might help. "
            "Copernicus does not keep its past forecasts, so a scheduled job has been saving them since 27 December 2026.",
            f"**Predicting energy stress after a storm** failed its gate: skill over the season {N['model_skill']}.",
            "**Forecasting the index 1–3 months ahead** failed its gate.",
            "**Matching the old satellite to PACE** (harmonisation) failed its gate for every group.",
            "***Synechococcus* and *Prochlorococcus*** did not pass the check against ship counts. Results on them are "
            "EXPLORATORY.",
            "**The balance in the Arabian Sea alone** cannot be read: too few cyclones there. In the Bay of Bengal the "
            f"share given back is {N['back_bay']}."]


def heatwave_choice(N: dict) -> list[str]:
    """The limit that moves the number most: what counts as a heatwave."""
    m = N["witnesses"]["moving"]
    if not m or not m["back"]:
        return []
    bay = f" In the Bay of Bengal alone it is {m['bay']}, which the data cannot tell from all of it." if m["bay"] and m["bay_open"] else ""
    return [f"**What counts as a heatwave is the choice that moves the number most.** Against a fixed normal the warming of the sea counts as heatwaves. With each place's warming trend taken out first, "
            f"{m['back']} comes back instead of {N['back']}.{bay} We keep the fixed normal, the usual definition, because phytoplankton live in the water as it is."]


def years_before(N: dict) -> str:
    """What is known about the years before the record."""
    e = N["witnesses"]["early"]
    if not e:
        return "**No phytoplankton before 2012.** The reach since 1982 is known; the balance in those years is not."
    if not e["fit"]:
        return "**The years before 2012 cannot be tested.** A longer satellite record goes back to 1997, but it does not show both steps even in the years we know."
    return ("**The years before 2012 are seen through another record.** It goes back to 1997 and learned from the same PACE estimates, so it is a second look with the same idea, not an "
            "independent one. " + (f"Its balance for 1997–2011 is uncertain ({e['back']}), and only " if e["back"] else "Its balance for 1997–2011 cannot be read, and only ")
            + f"{e['hot_storms']} storms met heatwave water then. Before 1997 we know the reach, not the balance.")


def look_back(N: dict) -> str:
    """The balance of the years before the record, for the slides and the article: one to three sentences."""
    e = N["witnesses"]["early"]
    if not e or not e["fit"] or not e["back"]:
        return "We have no phytoplankton record before 2012 that can be read, so we know the reach in those years, not the balance."
    return (f"A longer satellite record goes back to 1997. On it, cyclones gave back {e['back']} in 1997–2011"
            + (f" and {e['back_now']} in 2012–2026" if e["back_now"] else "") + ". Before 1997 we know the reach, not the balance.")


def look_back_in_short(N: dict) -> str:
    """The same as one line on a slide."""
    e = N["witnesses"]["early"]
    if not e or not e["fit"] or not e["back"]:
        return "**No phytoplankton before 2012.** We know the reach in the 1980s, not the balance."
    return f"**Before 2012 it is less sure.** Another record gives {e['back']} given back in 1997–2011."


def limits(N: dict) -> list[str]:
    newer = [N["ship_new_holds"], N["pacific_holds"], N["south_holds"]]
    return ["**Associations, not causes.** Weak winds or El Niño can bring both a heatwave and poorer water.",
            f"**One group, seen from space.** It is a relative index, not a cell count. The zone agrees with a zone built "
            f"from chlorophyll on {N['same_as_chlorophyll']} of cell-periods. Against ship counts its colour rule does {against_chlorophyll(N)}. "
            "So the result is as much about greener water as about one group.",
            f"**The ruler was checked mostly in the Arabian Sea.** {N['ship_arabian']} of the {N['ship_stations']} ship stations of 1993–2005 "
            f"are there, and they pass on their own (ρ {N['gate_arabian']}). The other {N['ship_bay']} lie along the southern edge of the "
            "Bay of Bengal, too few to test it. A zone built from chlorophyll, which does not need that check, gives "
            f"{N['back_bay_chl']} back in the Bay, next to {N['back_bay']} in the main result.",
            f"**The newer counts {'agree' if all(newer) else 'are mixed' if any(newer) else 'do not agree'}.** "
            f"{newer_ships(N)} " + ("" if N["ship_new_holds"] or not N["ship_new_poor"] else "All of those stations lie in water the index already calls not "
                                    "hospitable, so the line between the two kinds of water was not tested there. ") + other_counts(N),
            "**Energy stress is a hypothesis** about ecosystems. No animals were measured.",
            f"**Few heated storms.** Only {N['storms_hot']} cyclones over heatwave water have usable maps, mostly because of "
            "cloud.",
            f"**One secondary test disagrees a little.** Against storm-free years, the storm's own bloom was "
            f"{N['t4_pct'][0]} weaker over heatwaves (T4). That is below the size we had fixed as meaningful, and the "
            "decisive test stands.",
            "**How the gain is counted is a choice too.** The main result averages over points along each track. Counting "
            f"every crossed cell once instead gives {N['cells_gain']} points in the first 16 days and {N['cells_back']} given "
            f"back. Counting only the level afterwards, not the change, gives {N['level_back']}. Every way of counting says "
            "that only a small part comes back.",
            *heatwave_choice(N),
            f"**How far a cyclone reaches is a choice.** We count water within 150 km for 64 days. With 300 km the share "
            f"given back is {N['back_300']}: larger, still well short of all of it.",
            years_before(N),
            "**The satellite of the record is gone.** Suomi NPP was switched off on 2 November 2026, and our record ends on 29 September. The forecast "
            f"goes on with its sister, NOAA-20, and is as good there: {N['live']['right1']} and {N['live']['right2']} right."]


# ---------------------------------------------------------------- the documents

def elsewhere(N: dict) -> list[str]:
    """The section on other data; nothing where none of them exists."""
    told = witnesses.tell(N["witnesses"])
    return ["## What do other data say?", "", "The steps rest on one satellite record and on our own heatwave dates. These checks bring other data or other dates.", "",
            "| We asked | Answer |", "| --- | --- |", *(f"| {w.question} | [{w.answer}]({w.report}) |" for w in told), ""] if told else []


def storyline(N: dict) -> list[str]:
    S, asked = check(steps(N)), check_review0(N["review0"])
    L = ["# The story", "", f"*{PROJECT_TITLE}*  ", f"({TITLE_STATUS})", "",
         f"Written {date.today().isoformat()} by `picopast story` from the result files. **Every other document tells this "
         "story with these numbers.** If a result stops supporting a step, the command fails instead of writing it.", "",
         "## The question", "", f"{SETTING} **{QUESTION}**", "", "## The answer", "", f"**{answer(N)}**", "",
         "![Strength, reach and balance](reports/figures/habitat_balance.png)", "", "## Seven steps", ""]
    for i, s in enumerate(S, 1):
        L += [f"**{i}. {s.title}.** {s.text}", ""]
    L += [f"**What it means.** {meaning(N)}", "", "## Where the five questions of Review 0 went", "",
          "Review 0 asked five questions about the satellite estimates. The answers to the first four are the ruler of this story. "
          "The fifth became its main question.", "",
          "| Review 0 asked | Answer | What the story takes from it |", "| --- | --- | --- |"]
    L += [f"| **{a.id}.** {a.question} | [{a.answer}]({a.report}) | {a.use} |" for a in asked]
    L += ["", "Errors are for months the models never saw, for the picoeukaryotes, against the PACE estimate.", "",
          "## How good is the ruler?", "", "| We asked | Answer |", "| --- | --- |"]
    L += [f"| {c.question} | [{c.answer}]({c.report}) |" for c in N["ruler"]]
    L += ["", "PACE's estimate is a model and not a count, so only the lines about ship counts are tests against the cells themselves.", "", *elsewhere(N),
          "## What each step rests on", "",
          "| Step | Result | Estimate [95%] | Status |", "| --- | --- | --- | --- |"]
    for i, s in enumerate(S, 1):
        for k, (what, est, status, report) in enumerate(s.rows):
            L.append(f"| {i if k == 0 else ''} | [{what}]({report}) | {est} | {status} |")
    L += ["", "*Pre-registered* means the rule was committed before the result was computed. *ln* values are natural logs, "
          "for Q10 = 2; H1-S, H2a and H3 also pass, and H2b also fails, with Q10 = 3.", "",
          "## What did not work", ""] + [f"- {x}" for x in failures(N)]
    L += ["", "## Limits we state ourselves", ""] + [f"- {x}" for x in limits(N)]
    L += ["", "## Data", "",
          f"North Indian Ocean, 0–25°N and 50–100°E, 2012–2026; the balance covers {N['waters']} of sea that cyclones "
          "reach. All open: VIIRS and PACE ocean colour (NASA), OISST sea temperature (NOAA), cyclone tracks (IBTrACS), "
          "Argo floats, ship counts, and the Copernicus ARMOR3D water column.", "",
          "## Rules for telling it", "",
          "- Say \"associated with\", not \"caused by\". \"Take\" and \"give back\" are shorthand for the measured "
          "differences.",
          "- Only picoeukaryotes are a *relative index*. *Synechococcus* and *Prochlorococcus* are always *EXPLORATORY*.",
          "- Novelty: \"limited evidence in the literature we reviewed\". Le Grix et al. (2021) already mapped hot and "
          "low-chlorophyll extremes together.",
          "- The heatwave effect on the post-cyclone bloom is final and is not reopened.",
          "- The title is set in one place, `src/picopast/meta.py`; the guide decides on it (`guide_note_title.md`).", ""]
    return L


def readme_block(N: dict) -> list[str]:
    S = check(steps(N))
    L = [MARK[0], "", f"{SETTING} **{QUESTION}**", "", f"**{answer(N)}**", "",
         "![Heatwaves and cyclones: strength, reach and balance](docs/reports/figures/habitat_balance.png)", ""]
    L += [f"{i}. {s.short}" for i, s in enumerate(S, 1)]
    other = witnesses.in_short(N["witnesses"])
    return L + ["", *([other, ""] if other else []), f"{meaning(N)} These are associations, not causes.", "", MARK[1]]


def put_block(text: str, block: list[str]) -> str:
    """Replace the marked block of a document; the markers must be there exactly once and in order."""
    a, b = text.find(MARK[0]), text.find(MARK[1])
    if a < 0 or b < a or text.count(MARK[0]) != 1 or text.count(MARK[1]) != 1:
        raise StoryError("the story markers are missing or out of order in the document")
    return text[:a] + "\n".join(block) + text[b + len(MARK[1]):]


def main(root: Path = ROOT) -> list[Path]:
    N = facts(root)
    STORYLINE.write_text("\n".join(storyline(N)).rstrip() + "\n")
    README.write_text(put_block(README.read_text(), readme_block(N)))
    return [STORYLINE, README]
