"""Figure and report for ``picopast ship-checks`` (rules: ``docs/accuracy_preregistration.md``, Part A)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import coast
from picopast.config import Config
from picopast.confusion import GROUPS as WORDS
from picopast.confusion import OUT
from picopast.confusion_report import ci
from picopast.habitat_report import GIVE, TAKE, _bare, _plt, minus
from picopast.insitu import new_counts as N
from picopast.ship_checks import BAY, GROUPS

REPORT = Path("docs/reports/ship_checks_new.md")
FIGURE = "ship_checks_new.png"
VERDICTS = {"insufficient_matchups": "too few matchups", "usable_label": "usable label",
            "relative_index_only": "relative index only", "excluded": "excluded"}
PLAIN = {"peuk": "Picoeukaryotes", "syn": "*Synechococcus* (exploratory)", "pro": "*Prochlorococcus* (exploratory)"}


def load() -> dict:
    return json.loads((OUT / "ship_checks_new.json").read_text())


def rho(s: dict, digits: int = 2) -> str:
    """An estimate with its interval, whichever of the two layouts it comes in."""
    v = s["rho"] if "rho" in s else s["value"]
    if v is None or not np.isfinite(v):
        return "n/a"
    if not np.isfinite(s["lo"]):
        return minus(f"{v:+.{digits}f}")
    return minus(f"{v:+.{digits}f} [{s['lo']:+.{digits}f}, {s['hi']:+.{digits}f}]")


def _n(x: float) -> str:
    return f"{x:,.0f}"


# ---------------------------------------------------------------- the figure

def forest_rows(cfg: Config, res: dict) -> list[tuple[str, str, dict, bool]]:
    """(label, stations, interval, decides) of every picoeukaryote ship check, oldest counts first."""
    old = json.loads((cfg.path("interim") / "check_c_by_sea_operational.json").read_text())["peuk"]
    m = pd.read_csv(cfg.path("interim") / "matchups_check_c_peuk_operational.csv").dropna(subset=["sat_value", "peuk_cells_ml"])
    from picopast.fallback import spearman_bootstrap

    every = spearman_bootstrap(m["sat_value"], m["peuk_cells_ml"], m["cruise"])
    rows = [("1993–2005, all (check C)", every, True), *((f"   {s}", old[s], False) for s in old)]
    r = next(x for x in res["record"]["rows"] if x["estimate"] == "index")
    rows += [("2015–2019, east (record)", r, True)]
    if res.get("five"):
        p = res["five"]["groups"]["peuk"]
        rows.append(("2025–2026, five SeaFlow cruises", {**p["stats"]["spearman"], "n": p["stats"]["n"]["value"]}, True))
    return rows


def plot(cfg: Config, res: dict) -> Path:
    from matplotlib.lines import Line2D

    from picopast.habitat_report import FIG

    plt = _plt()
    old = pd.read_csv(cfg.path("interim") / "matchups_check_c_peuk_operational.csv").dropna(subset=["sat_value", "peuk_cells_ml"])
    new = pd.read_csv(OUT / "matchups_2015_2019.csv")
    bay = pd.read_csv(OUT / "matchups_tn444_peuk.csv")
    fig = plt.figure(figsize=(12.8, 5.0))
    ax, bx = fig.add_axes((0.045, 0.16, 0.55, 0.74)), fig.add_axes((0.655, 0.16, 0.235, 0.74))
    coast.draw(ax, land="#e4e2dc", shore="#8b8a83", width=0.5, zorder=1)
    b = cfg.box
    ax.set(xlim=(b.lon_min, b.lon_max), ylim=(b.lat_min - 0.7, b.lat_max), aspect="equal", anchor="W",
           xticks=range(50, 101, 10), yticks=range(0, 26, 5))
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}°E")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}°N")
    ax.axvline(77.5, color="#6b6a63", linewidth=0.8, linestyle=(0, (4, 3)))
    ax.scatter(old["lon"], old["lat"], s=26, color=GIVE, edgecolor="white", linewidth=0.7, zorder=3)
    ax.scatter(new["lon"], new["lat"], s=30, color=TAKE, marker="s", edgecolor="white", linewidth=0.7, zorder=3)
    ax.plot(bay["lon"], bay["lat"], linestyle="none", marker="o", markersize=2.6, color="black", zorder=4)
    ax.text(86.3, 12.0, f"{BAY}, 2025", ha="right", va="center", fontsize=12, zorder=5)
    ax.legend(handles=[
        Line2D([], [], linestyle="none", marker="o", markersize=7, color=GIVE, label=f"1993–2005: {len(old)} stations"),
        Line2D([], [], linestyle="none", marker="s", markersize=7, color=TAKE, label=f"2015–2019: {len(new)} stations"),
        Line2D([], [], linestyle="none", marker="o", markersize=4, color="black", label="2025: one cruise, cloudy")],
        loc="upper left", bbox_to_anchor=(-0.02, -0.06), ncol=3, frameon=False, handletextpad=0.2, columnspacing=1.6, fontsize=12)
    ax.set_title("Where the picoeukaryote counts come from", loc="left", fontweight="bold", fontsize=13)
    rows = forest_rows(cfg, res)
    for y, (label, s, main) in enumerate(rows):
        v = s["rho"] if "rho" in s else s["value"]
        colour = GIVE if s["lo"] > 0 else TAKE if s["hi"] < 0.30 else "#8b8a83"
        bx.plot([s["lo"], s["hi"]], [y, y], color=colour, linewidth=2.4 if main else 1.5, solid_capstyle="butt")
        bx.plot(v, y, "o", markersize=10 if main else 7, color=colour, markeredgecolor="white", markeredgewidth=1.4)
        bx.text(0.0, y - 0.24, label.strip(), va="bottom", ha="left", fontsize=12, transform=bx.get_yaxis_transform(),
                fontweight="bold" if main else "normal", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
        bx.text(1.17, y, minus(f"{v:+.2f}"), va="center", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
        bx.text(1.43, y, f"{s['n']:,}", va="center", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
    for x, word in ((1.17, "ρ"), (1.43, "stations")):
        bx.text(x, -0.62, word, va="bottom", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
    bx.axvline(0, color="black", linewidth=0.8)
    bx.set(yticks=[], ylim=(len(rows) - 0.55, -0.75), xlim=(-0.6, 0.8), xticks=(-0.5, 0, 0.5))
    bx.set_xlabel("rank agreement with the counts, 95% interval", fontsize=12)
    bx.xaxis.set_major_formatter(lambda v, _: minus(f"{v:.1f}") if v else "0")
    _bare(bx, "x")
    bx.spines["left"].set_visible(False)
    bx.set_title("Do satellite and ship rank stations alike?", loc="left", fontweight="bold", fontsize=13)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / FIGURE, dpi=220, facecolor="white")
    plt.close(fig)
    return FIG / FIGURE


# ---------------------------------------------------------------- the report

def gate_table(b: dict) -> list[str]:
    L = ["| Group | Station-days with a match | Dates | ρ | Error (log10) | Bias (log10) | Within a factor of 2 | Verdict |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for g in GROUPS:
        r = b["groups"][g]
        s = r["stats"]
        n = s["n"]["value"]
        if not n:
            L.append(f"| {PLAIN[g]} | 0 | 0 | n/a | n/a | n/a | n/a | {VERDICTS[r['verdict']]} |")
            continue
        L.append(f"| {PLAIN[g]} | {n} of {r['matched'] + r['unmatched']} | {r['n_blocks']} | {rho(s['spearman'])} | {s['log_rmse']['value']:.2f} | "
                 f"{minus('{:+.2f}'.format(s['log_bias']['value']))} | {100 * s['within_factor_2']['value']:.0f}% | **{VERDICTS[r['verdict']]}** |")
    return L


def summary(cfg: Config, res: dict) -> list[str]:
    """The lines every other document can lean on."""
    r = next(x for x in res["record"]["rows"] if x["estimate"] == "index")
    b, c = res["bay"]["groups"]["peuk"], res["record"]["control"]
    below = c["index_range"][1] < min(c["thresholds"].values())
    old = next(s for name, s, _ in forest_rows(cfg, res) if "check C" in name)
    L = [f"- **The record in its own years (2015–2019): {r['verdict']}.** At {r['n']} stations of {r['n_clusters']} cruises in the east of our "
         f"box, the picoeukaryote index does not rank the stations as the counts do: ρ = {rho(r)}." if r["verdict"] == "not consistent" else
         f"- **The record in its own years (2015–2019): {r['verdict']}**, ρ = {rho(r)}, {r['n']} stations of {r['n_clusters']} cruises.",
         f"- **Bay of Bengal, May–June 2025: {VERDICTS[b['verdict']]}.** Cloud left {b['stats']['n']['value']} station-days on {b['n_blocks']} dates "
         f"out of {res['bay']['station_days']}, so the cruise cannot answer the question."
         if b["verdict"] == "insufficient_matchups" else
         f"- **Bay of Bengal, May–June 2025: {VERDICTS[b['verdict']]}** (provisional, one cruise)."]
    if res.get("five"):
        p = res["five"]["groups"]["peuk"]["stats"]
        L.append(f"- **Five SeaFlow cruises of 2025–2026, four of them in the Pacific (no verdict for our sea):** ρ = {rho(p['spearman'])} for "
                 f"picoeukaryotes over {_n(p['n']['value'])} station-days.")
    L.append(f"- **What still stands:** check C, ρ = {rho(old)} against {old['n']} stations of 1993–2005, nearly all in the Arabian Sea. "
             "The support for the index from ship counts comes from there. In the Bay of Bengal and near the equator the index is not "
             "supported by ship counts.")
    if below:
        L.append(f"- **How far the new test reaches:** all {r['n']} stations lie in clear spring water that the index already calls not hospitable. "
                 "The test asks whether the index sorts stations inside poor water, and there it does not. It does not test the line between "
                 "poor and hospitable water.")
    return L


def record_table(res: dict) -> list[str]:
    L = ["| Counted on the ship | Estimate beside it | ρ inside cruises [95%] | Stations | 2015 | 2016 | 2019 | I09N 2016 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    order = [*N.SPRING, N.I09N]
    for x in res["record"]["rows"]:
        each = [minus(f"{x['each'][c]['rho']:+.2f}") + f" ({x['each'][c]['n']})" if c in x["each"] else "–" for c in order]
        name = f"**{PLAIN[x['group']]}**" if "verdict" in x else PLAIN[x["group"]]
        L.append(f"| {name} | {x['words']} | {rho(x)} | {x['n']} | " + " | ".join(each) + " |")
    return L


def report(cfg: Config, res: dict | None = None) -> Path:
    res = res or load()
    plot(cfg, res)
    main = next(x for x in res["record"]["rows"] if x["estimate"] == "index")
    b, a, c, about = res["bay"], res["bay_atbd"], res["record"]["control"], res["record"]["about"]
    matrices = {m["name"]: m for m in json.loads((OUT / "ships_new.json").read_text())["matrices"]}
    side = matrices[f"Record in 2015–2019, {WORDS['peuk']}"]
    L = ["# New ship checks", "",
         f"Generated {date.today().isoformat()} by `picopast ship-checks`. Rules: `docs/accuracy_preregistration.md`, Part A, committed before any "
         "of these counts was put beside a satellite value.", "",
         "**In short**", "", *summary(cfg, res), "", f"![Ship checks](figures/{FIGURE})", "",
         "Left: every ship station used so far. Blue circles are the old counts of check C, orange squares the new ones of 2015–2019, black "
         "triangles the 2025 cruise. Right: ρ is the rank agreement; 0 is none and 1 is perfect. Blue: the interval lies above 0. "
         "Orange: it ends below 0.30. Grey: undecided.", "",
         "## 1. The record in its own years, 2015 to 2019", "",
         "Three spring cruises of the Chinese Eastern Indian Ocean programme (2015, 2016, 2019) and I09N (2016). Stations and estimates are "
         "ranked inside each cruise, because each cruise has its own instrument. The first row decides; the others are for comparison.", "",
         *record_table(res), "",
         f"- **Verdict for the picoeukaryote index: {main['verdict']}** (the interval ends {'below' if main['hi'] < 0.3 else 'above'} 0.30).",
         f"- Without I09N, whose bottles come from about 20 m: {rho(main['without_i09n'])} ({main['without_i09n']['n']} stations).",
         f"- Without the stations on the equator, the edge of our map: {rho(main['without_edge'])} ({main['without_edge']['n']} stations).",
         f"- High or low side of the middle station: right for {ci(side['score']['right'])} of the stations; 50% is guessing.",
         "- The two exploratory groups turn round compared with check C: here the versions learned from PACE agree weakly with the counts and "
         "Route D does not. With one check each way, neither version can be called checked.", "",
         "| Cruise | Stations in the box | Offshore | 8-day periods used | Picoeukaryotes, cells/mL (10th, middle, 90th percentile) |",
         "| --- | --- | --- | --- | --- |"]
    for cruise in [*N.SPRING, N.I09N]:
        p, s = about["periods"][cruise], res["record"]["spread"][cruise]["peuk"]
        L.append(f"| {cruise} | {about['in_box'][cruise]} | {about['offshore'][cruise]} | {len(p)}, from {p[0]} to {p[-1]} | "
                 f"{_n(s['p10'])}, {_n(s['median'])}, {_n(s['p90'])} |")
    L += ["", "### Could these stations have shown an agreement? (post hoc)", "",
          "Looked at after the verdict. It does not change it.", "",
          f"- **Little to rank.** Satellite chlorophyll runs from {c['chl_range'][0]:.2f} to {c['chl_range'][1]:.2f} mg/m³ over all {main['n']} "
          f"stations. In check C the satellite estimate differs by a factor of {c['satellite_spread_check_c']['ratio']:.0f} between the 10th and the "
          "90th percentile.",
          f"- **The index calls all of them poor water:** it runs from {minus('{:.2f}'.format(c['index_range'][0]))} to "
          f"{minus('{:.2f}'.format(c['index_range'][1]))}; hospitable starts at "
          + " and ".join(f"{minus(f'{v:.2f}')} ({k})" for k, v in c["thresholds"].items()) + ".",
          f"- **A control also fails.** Satellite chlorophyll against the chlorophyll measured in the same bottles: ρ = "
          f"{rho(c['satellite_vs_ship_chl'])} ({c['satellite_vs_ship_chl']['n']} stations). Either the stations differ too little, or a bottle "
          "and a satellite mean over weeks do not describe the same water. In both cases this test had little chance of showing an agreement.",
          f"- The ship's own chlorophyll says little about picoeukaryotes here: ρ = {rho(c['ship_chl_vs_peuk'])}.",
          f"- North of 5°N, where the story's study waters begin: ρ = {rho(c['index_north_of_5N'])} ({c['index_north_of_5N']['n']} stations).",
          "- The three spring cruises have no usable date per station, so a two-month mean stands beside a single bottle.", "",
          "## 2. The Bay of Bengal in 2025, under the trust gate", "",
          f"SeaFlow cruise {BAY}, {b['first']} to {b['last']}: {_n(b['samples'])} three-minute samples, {b['station_days']} station-days (one date in one "
          "4.6 km pixel). Matched with our daily PACE maps: same day, then the day before, then the day after.", "",
          *gate_table(b), "",
          f"- The gate asks for 30 station-days on 5 dates. PACE had a clear view on {b['groups']['peuk']['n_blocks']} dates only.",
          "- Counts at the matched stations (10th to 90th percentile): " + "; ".join(
              f"{WORDS[g].split(' (')[0]} {_n(b['groups'][g]['ship']['p10'])} to {_n(b['groups'][g]['ship']['p90'])}" for g in GROUPS) + " cells/mL.",
          "- PACE estimates there: " + "; ".join(
              f"{WORDS[g].split(' (')[0]} {_n(b['groups'][g]['satellite']['p10'])} to {_n(b['groups'][g]['satellite']['p90'])}" for g in GROUPS)
          + " cells/mL. On average PACE's number is " + ", ".join(
              f"{10 ** b['groups'][g]['stats']['log_bias']['value']:.1f} times the count for {WORDS[g].split(' (')[0]}" for g in GROUPS)
          + ". This is why we use a relative index and never cells/mL.",
          f"- Negative *Prochlorococcus* retrievals along the track: {100 * b['negative_pro']:.0f}%.",
          "- With the other coefficient mapping (ATBD): " + "; ".join(
              f"{WORDS[g].split(' (')[0]} {VERDICTS[a['groups'][g]['verdict']]}" for g in GROUPS) + ".", "",
          "Station-days with a match, by how many pixels are asked for:", "",
          "| Pixels | " + " | ".join(PLAIN[g] for g in GROUPS) + " |", "| --- | --- | --- | --- |"]
    for w in b["groups"]["peuk"]["windows"]:
        L.append(f"| {w.replace(' x ', ' × ')} | " + " | ".join(str(b["groups"][g]["windows"][w]["n"]) for g in GROUPS) + " |")
    L.append("")
    if res.get("five"):
        L += ["## 3. All five SeaFlow cruises of 2025–2026", "",
              "MOANA was fitted in the Atlantic. Four of these cruises sailed in the Pacific, one in the Bay of Bengal. They say something about "
              "MOANA in warm seas it was not fitted to; they give no verdict for ours.", "",
              "| Group | Cruises | Station-days | ρ, whole cruises redrawn | Error (log10) | Bias (log10) | Within a factor of 2 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for g in GROUPS:
            r = res["five"]["groups"][g]
            s = r["stats"]
            L.append(f"| {PLAIN[g]} | {r['n_blocks']} | {_n(s['n']['value'])} | {rho(s['spearman'])} | {s['log_rmse']['value']:.2f} | "
                     f"{minus('{:+.2f}'.format(s['log_bias']['value']))} | {100 * s['within_factor_2']['value']:.0f}% |")
        L += ["", "Each cruise alone (ρ, dates redrawn; matched station-days in brackets):", "",
              "| Cruise | " + " | ".join(PLAIN[g] for g in GROUPS) + " |", "| --- | --- | --- | --- |"]
        for cruise in N.PACE_CRUISES:
            cells = []
            for g in GROUPS:
                e = res["five"]["groups"][g]["each"].get(cruise)
                n = e["stats"]["n"]["value"] if e else 0
                cells.append(f"{rho(e['stats']['spearman'])} ({n})" if n else "no match")
            L.append(f"| {cruise} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## What this changes", "",
          "- Wherever we say the index was checked against ship counts, we also say where: in the Arabian Sea, with counts of 1993–2005. The "
          "check of 2015–2019 in the east did not support it.",
          "- *Synechococcus* and *Prochlorococcus* stay exploratory.",
          "- The hospitable zones of the Bay of Bengal rest on PACE's estimate alone. New counts from hospitable water in the Bay (November to "
          "February) would test them.", "",
          "## Sources", "",
          "SeaFlow v2.0 (Zenodo 25534888, CC BY 4.0). I09N 2016: BCO-DMO dataset 723191, station dates from CCHDO (33RR20160321). Spring "
          "cruises 2015, 2016 and 2019: tables in the authors' public repositories (github.com/Picophytoplankton), read from there and not "
          "copied into ours because they carry no licence. The 2015 table carries one dilution factor for all samples, so ranks inside the "
          "cruise do not depend on it. SeaFlow's \"picoeukaryotes\" are small eukaryotes up to about 5 to 10 µm, a slightly wider group than "
          "MOANA's.", ""]
    REPORT.write_text("\n".join(L))
    return REPORT
