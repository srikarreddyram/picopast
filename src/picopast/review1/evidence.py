"""The numbers behind the Review I documents: the story's facts plus the details a panel asks for.

Everything is read from result files. ``facts`` refuses to return (``StoryError``) when a file is missing or when a result
no longer supports the story, so no document can be written on numbers that are not there.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from picopast import second_look, story
from picopast.explorer.zone_data import days
from picopast.forecast_deep import near_half
from picopast.habitat_report import km2, minus, num, pts
from picopast.shap_explain import FAMILY
from picopast.story import StoryError

EXTRA = {"cloud": ("stress/cloud_bias.json", "cloud-bias"),
         "record": ("climate/peuk_no_sst_snpp_validation.csv", "record-check"),
         "shap": ("shap/results.json", "shap"),
         "nasa": ("moana/atlantic_check.json", "moana-check 2025-01-15"),
         "maps": ("accuracy/zone_maps.json", "zone-maps"),
         "matrices": ("accuracy/confusion.json", "confusion")}
STRESS_TESTS = {"H1-S": "Before a storm, supply is lower over heatwaves than over normal water",
                "H2a": "Storms lower energy stress more than storm-free years do",
                "H2b": "That relief is larger over heatwaves",
                "H3": "Most places relieved after 8 days are still relieved 8 days later"}
ZONE_TESTS = {"Q1": "What heatwaves take: hospitable water, heatwave minus normal",
              "Q2": "What cyclones give, normal water: change against no cyclone",
              "Q3": "What cyclones give, heatwave water: change against no cyclone",
              "Q4": "Share of what heatwaves take that cyclones give back"}
BESIDE = Path("results/forecasts/network/scores.json")          # there once the best network forecasts live, too
UNCLEAR = "cannot be read: the gain alone is not clearly above zero"


def facts(root: Path = story.ROOT) -> dict:
    root = Path(root)
    N = story.facts(root)
    story.check(story.steps(N))
    story.check_review0(N["review0"])
    missing = [f"{f} (run `picopast {c}`)" for f, c in EXTRA.values() if not (root / f).exists()]
    if missing:
        raise StoryError("result files are missing: " + "; ".join(missing))
    R, z = N["raw"], N["raw"]["zone"]
    cloud = json.loads((root / EXTRA["cloud"][0]).read_text())["q1"]
    v = pd.read_csv(root / EXTRA["record"][0]).set_index("split")
    leans = json.loads((root / EXTRA["shap"][0]).read_text())["route_a"]["peuk"]["importance"]
    nasa = json.loads((root / EXTRA["nasa"][0]).read_text())["peuk"]
    ship, model = R["gate"]["groups"]["peuk"]["moana_stats"], R["model"]["primary"]
    q4, f = z["main"]["Q4"], z["facts"]
    adjusted = {"estimate": cloud["adjusted"]["heatwave"], **{k: cloud["adjusted"][k] for k in ("lo", "hi")}}
    against = {k: num(_same(model["temporal"]["skill"][f"{m} vs {b}"], "skill"))
               for k, m, b in (("model_stays", "lgbm", "persistence"), ("ridge_season", "ridge", "climatology"))
               if f"{m} vs {b}" in model["temporal"]["skill"]}
    N |= {
        "zone_tests": [[k, text, num(z["main"][k], 2, sign=False) if k == "Q4" else pts(z["main"][k]),
                        f"{z['verdicts'][k]['holm_p']:.3f}", z["verdicts"][k]["reading"]] for k, text in ZONE_TESTS.items()],
        "stress_tests": [_stress_row(R["stress"], h, text) for h, text in STRESS_TESTS.items()],
        "counted": counted(z, N["second"], N["witnesses"]["moving"]),
        # the ruler
        "stations": ship["n"], "cruises": ship["n_clusters"], "periods": f["periods"] - f["missing_periods"],
        "record_months": _record(v.loc["temporal"]), "record_places": _record(v.loc["spatial"]),
        "leans_colour": f"{100 * sum(x for k, x in leans.items() if FAMILY[k] == 'blue/green ratios'):.0f}%",
        "leans_sst": f"{100 * leans['sst']:.0f}%",
        "nasa_pixels": f"{nasa['n_compared']:,}", "nasa_gap": f"{100 * (10 ** nasa['median_abs_dlog10'] - 1):.1f}%",
        # the forecast's error against the season's, as a percentage
        "lower1": _brier(R["forecast"]["h1"]), "lower2": _brier(R["forecast"]["h2"]),
        # sizes
        "lost_km2": km2(q4["loss"]["estimate"]), "gained_km2": km2(q4["gain"]["estimate"]),
        "storms_in_record": f["storms_in_record"], "stress_points": R["stress"]["counts"]["points"],
        # what clouds do
        "cloud": pts(_same(cloud["diff"], "effect")), "cloud_adjusted": pts(adjusted),
        "gate_passed": bool(model["gate"]["passes"]), **against,
        # the backup slides on maps, matrices and other seas
        "storm_map": storm_map(json.loads((root / EXTRA["maps"][0]).read_text())),
        "matrices": matrices(json.loads((root / EXTRA["matrices"][0]).read_text())),
        "seas": seas(json.loads((root / story.RULER["elsewhere"][0]).read_text())),
        "six": six_oceans(root / "two_extremes"),
        "networks": networks(root / "accuracy/deep/summary.json"),
        "twice": second_look.told(root / "second"),
    }
    N["passed"] = sum(r["passes"] for r in N["stress_tests"])
    N["readable"] = sum(r["ratio"] is not None for r in N["counted"])
    shares = [100 * r["ratio"]["estimate"] for r in N["counted"] if r["ratio"]]
    N["lowest"], N["highest"] = f"{min(shares):.0f}%", f"{max(shares):.0f}%"
    N["highest_end"] = f"{max(100 * r['ratio']['hi'] for r in N['counted'] if r['ratio']):.0f}%"
    return N


def _pc(v: float) -> str:
    return f"{100 * v:.0f}%"


def _right(x: dict) -> str:
    return f"{_pc(x['estimate'])} [{100 * x['lo']:.0f}–{100 * x['hi']:.0f}%]"


def storm_map(z: dict, sea: str = "Bay of Bengal") -> dict:
    """The cyclone that the rule picked for the map at 4.6 km: hospitable share near its track, before and after, and in normal years."""
    c = next(c for c in z["cyclones"] if c["sea"] == sea)
    (before, after), (usual_before, usual_after) = c["share"], c["usual"]
    return {"name": c["name"], "file": c["file"], "before": _pc(before), "after": _pc(after), "usual_before": _pc(usual_before),
            "usual_after": _pc(usual_after), "compared": _pc(c["compared"])}


def matrices(r: dict) -> dict:
    """The matrices a panel asks for first, each with its share right; and the model whose share right misleads."""
    by = {m["name"]: m["score"] for m in r["matrices"]}
    out = {k: _right(by[name]["right"]) for k, name in (
        ("forecast", "Forecast, 8 days ahead"), ("record", "Record, picoeukaryotes: six months it never saw"), ("ships", "Ship counts of 1993–2005, picoeukaryotes"))}
    bad, best = by["Energy-stress model, each storm left out"], by["Forecast, 8 days ahead"]
    return out | {"found": _pc(best["hit"]["estimate"]), "found_not": _pc(best["no_caught"]["estimate"]), "stress": _pc(bad["right"]["estimate"]), "stress_found": _pc(bad["hit"]["estimate"])}


def seas(r: dict) -> dict:
    """How the model does in each sea, whether one sea teaches another, and the example map."""
    S, names = r["scores"], list(r["scores"]["as it is"])
    away = names[-1]
    pairs = [(a, b) for a in names for b in names if a != b]
    e = r["example"]
    return {"away": away, "right": _right(S["as it is"][away]["right"]), "season": _pc(S["as it is"][away]["season_right"]), "holds": S["as it is"][away]["carries_over"],
            "home": {s: _pc(S["as it is"][s]["right"]["estimate"]) for s in names[:-1]}, "taught_there": _pc(S[f"as it is, taught in the {away}"][away]["right"]["estimate"]),
            "pairs": len(pairs), "pairs_hold": sum(S[f"colour, {a}"][b]["carries_over"] for a, b in pairs),
            "map_days": days(e["start"], e["end"]), "map_right": _pc(e["right"])}


def networks(path: Path) -> dict | None:
    """The deep networks against the published forecast, one test on 2020-2026. None where `picopast forecast-deep` has not been run."""
    if not path.exists():
        return None
    r = json.loads(path.read_text())
    leads = [r["final"][h] for h in ("h1", "h2")]
    return {"tried": len(r["choice"]), "best": r["final"]["best"], "verdicts": [x["verdict"] for x in leads],
            "over": [num(x["everywhere"]["network_over"]["published"]["brier_skill"], 3) for x in leads],
            "right": [_pc(x["everywhere"]["level"]["network"]["right"]["estimate"]) for x in leads],
            "why": _map_or_method(r.get("control")), "live": BESIDE.exists()}


def _map_or_method(c: dict | None) -> str:
    """The control of rule L7 in one sentence: do the networks gain by seeing the map or by the way they learn?"""
    if not c:
        return ""
    reached = " and ".join("nothing" if c[h]["reached"] is None or c[h]["reached"] <= 0 else _pc(c[h]["reached"]) for h in ("h1", "h2"))
    seen = f"a control network that sees only one cell reached {reached} of the gain at the two leads before 2020"
    reads = {c[h]["reading"] for h in ("h1", "h2")}
    half = [when for h, when in (("h1", "days 1 to 8"), ("h2", "days 9 to 16")) if near_half(c[h]["reached"])]
    if half:                                                     # close to the line that the rule draws: say how close, not only on which side
        return f"{seen[0].upper()}{seen[1:]}. So for {' and '.join(half)} about half of the gain comes from seeing the map and half from the way networks learn" + (
            "." if len(half) == 2 else ", and for the other days " + {"the map": "seeing the map is what helps.", "not the map": "it is mostly the way they learn.", "not settled": "it is not settled."}[
                c["h1" if half == ["days 9 to 16"] else "h2"]["reading"]])
    return (f"Seeing the map is what helps: {seen}." if reads == {"the map"} else f"It is mostly the way networks learn that helps, not the map: {seen}." if reads == {"not the map"}
            else f"{seen[0].upper()}{seen[1:]}, so why networks gain is not settled.")


def six_oceans(folder: Path) -> dict | None:
    """The journal paper's question, asked of six oceans, for one slide. None where its results are not on this machine."""
    from picopast.two_extremes import run
    from picopast.two_extremes.figures import readable
    from picopast.two_extremes.report import Facts, change, part

    f, was = (Facts(folder / d.name) for d in (run.RESULTS, run.AS_PLANNED))
    if not (f.all and was.all):
        return None
    one, all_six = {n: f.main(n) for n in f.oceans}, f.all["together"]["chl"]
    told = sorted((n for n in one if readable(one[n])), key=lambda n: one[n]["share"]["estimate"])
    down = [100 * (1 - 10 ** f.beta(n)["estimate"]) for n in f.oceans]
    water = folder / "water" / "water.json"
    column = json.loads(water.read_text())["six oceans"]["chl200"] if water.exists() else None          # floats, 0-200 m
    return {"back": part(all_six["share"]), "planned": part(was.all["together"]["chl"]["share"]), "down": f"{min(down):.0f} to {max(down):.0f}%",
            "least": (told[0], part(one[told[0]]["share"])), "most": (told[-1], part(one[told[-1]]["share"])),
            "open": [n for n in f.oceans if n not in told or one[n]["share"]["hi"] >= 1],
            "halves": [(k.replace("-", "–"), part(all_six[k]["share"])) for k, _, _ in run.HALVES],
            "column": column and {"hot": change(column["beta"]), "storm": change(column["cyclone_first_24_days"]), "gain": column["cyclone_first_24_days"]["lo"] > 0},
            "stands": was.all["verdicts"]["claim_stands"], "undecided": len(was.all["verdicts"]["not_below_one"])}


def _record(x) -> dict:
    """The record against the PACE estimate, where the model saw nothing: error below the season's, rank link, right side."""
    return {"better": f"{100 * x['skill']:.0f}%", "rho": f"{x['spearman']:.2f}", "side": f"{100 * x['right_side']:.0f}%",
            "side_season": f"{100 * x['right_side_season']:.0f}%"}


def _brier(lead: dict) -> str:
    x = lead["versus"]["climatology"]["brier_skill"]
    return f"{100 * x['estimate']:.0f}% [{100 * x['lo']:.0f}–{100 * x['hi']:.0f}%]"


def _same(x: dict, key: str) -> dict:
    return {"estimate": x[key], "lo": x["lo"], "hi": x["hi"]}


def _stress_row(s: dict, h: str, text: str) -> dict:
    """One pre-registered energy-stress test: its estimate for Q10 = 2 and whether it passes for 2 and 3."""
    got = {"H1-S": lambda r: r["h1"]["lnS"], "H2a": lambda r: r["h2a"]["dQ"], "H2b": lambda r: r["h2b"]["dQ"], "H3": lambda r: r["h3"]}[h]
    ok = [bool(s[q]["confirmatory"][h]["passes"]) for q in ("q2", "q3")]
    return {"id": h, "text": text, "estimate": num(_same(got(s["q2"]), "effect"), 2 if h == "H3" else 3, sign=h != "H3"),
            "p": f"{s['q2']['confirmatory'][h]['p_holm']:.3f}", "q2": "passes" if ok[0] else "fails",
            "q3": "passes" if ok[1] else "fails", "passes": all(ok)}


def counted(z: dict, second: dict | None = None, moving: dict | None = None) -> list[dict]:
    """The share given back under every choice we tried, main result first. `ratio` is None where the rule forbids reading it."""
    def q4(x):
        return x.get("Q4", x)
    s, rec = z["sensitivity"], z["records"]
    rows = [("Main result: water within 150 km, for 64 days", z["main"]["Q4"]),
            ("Water within 300 km of the track", q4(s["discs of 300 km"])),
            ("Water within 75 km of the track", q4(s["discs of 75 km"])),
            ("Followed for 32 days", z["lags_32_days"]),
            ("Cyclone seasons only", z["post_hoc"]["cyclone_seasons_only"]),
            ("Heatwave loss compared within each year", z["post_hoc"]["same_year_loss"]),
            ("Hospitable means the top 40% of the index", q4(s["threshold at the 60th percentile"])),
            ("Hospitable means the top 25%", q4(s["threshold at the 75th percentile"])),
            ("The index itself, no threshold", q4(z["index_sd"])),
            ("Hospitable zone built from chlorophyll", q4(z["chlorophyll"])),
            ("Record that also uses sea temperature", q4(rec["main record (with sea temperature), SNPP"])),
            ("Every crossed cell once: change", z["cell_by_cell"]["change"]),
            ("Every crossed cell once: level afterwards", z["cell_by_cell"]["level"]),
            ("Bay of Bengal alone", q4(z["by_sea"]["Bay of Bengal"])),
            ("Arabian Sea alone", q4(z["by_sea"]["Arabian Sea"])),
            ("2018–2026 alone (VIIRS on SNPP)", q4(rec["main record, SNPP, 2018-2026 only"])),
            ("2018–2026 alone (VIIRS on NOAA-20)", q4(rec["main record, NOAA-20, 2018-2026"]))]
    if second:
        rows.insert(11, ("Record made with more satellites", second["ratio"]))
    if moving:
        rows[5:5] = [("Heatwaves after the warming trend is taken out", moving["ratio"]), ("Heatwaves against the 30 years before each year", moving["before_ratio"])]
    out = []
    for label, x in rows:
        ratio = x.get("ratio", x)
        out.append({"label": label, "ratio": {k: ratio[k] for k in ("estimate", "lo", "hi")} if x.get("readable", True) else None,
                    "note": UNCLEAR})
    return out


def examples(folder: Path = Path("data/products/zone_explorer"), names=("AMPHAN", "MOCHA", "MONTHA")) -> list[dict]:
    """What the app shows for named cyclones: hospitable water against normal before the cyclone and after it."""
    if not (Path(folder) / "zones.nc").exists():
        return []
    from picopast.explorer.zone_data import ZoneData

    data, out = ZoneData(folder), []
    storms = data.storm_list().assign(key=lambda d: d["name"].str.upper()).drop_duplicates("key").set_index("key")
    for name in names:
        if name in storms.index:
            k = int(storms.loc[name, "period"])
            row = data.by_water(k).iloc[0]
            out.append({"name": name.title(), "span": data.span(k), "before": level(row["before the cyclone"]), "after": level(row["now"])})
    return out


def level(points: float) -> str:
    return minus(f"{round(points):+d}") if round(points) else "0"
