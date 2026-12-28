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
FIGURE, TARA_FIGURE, SOUTH_FIGURE = "ship_checks_new.png", "tara_pacific.png", "south_china_sea_counts.png"
VERDICTS = {"insufficient_matchups": "too few matchups", "usable_label": "usable label",
            "relative_index_only": "relative index only", "excluded": "excluded"}
WIDE = 3                         # a factor between poor and rich stations that counts as clearly different water
MIN_RUNS = 5                     # runs of stations below which no interval is shown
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


def _gap(message: str) -> str:
    """'TN440 20250102: no PACE file in the archive' as '2 January 2025 (TN440, PACE)'."""
    cruise, day, _, what = message.split()[:4]
    d = pd.Timestamp(day.rstrip(":"))
    return f"{d.day} {d:%B %Y} ({cruise}, {what})"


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
    if res.get("tara"):
        rows.append(("2016–2018, Pacific (colour rule)", res["tara"]["groups"]["peuk"]["all"]["index"], True))
    if res.get("south"):
        rows.insert(3, ("2006–2012, South China Sea (colour rule)", res["south"]["groups"]["peuk"]["all"]["index"], True))
    if res.get("five"):
        p = res["five"]["groups"]["peuk"]
        rows.append(("2025–2026, SeaFlow (PACE itself)", {**p["stats"]["spearman"], "n": p["stats"]["n"]["value"]}, True))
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
        colour = GIVE if round(s["lo"], 2) > 0 else TAKE if s["hi"] < 0.30 else "#8b8a83"      # 0.0004 is not "above 0"
        bx.plot([s["lo"], s["hi"]], [y, y], color=colour, linewidth=2.4 if main else 1.5, solid_capstyle="butt")
        bx.plot(v, y, "o", markersize=10 if main else 7, color=colour, markeredgecolor="white", markeredgewidth=1.4)
        bx.text(0.0, y - 0.24, label.strip(), va="bottom", ha="left", fontsize=12, transform=bx.get_yaxis_transform(),
                fontweight="bold" if main else "normal", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
        bx.text(1.17, y, minus(f"{v:+.2f}"), va="center", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
        bx.text(1.43, y, f"{s['n']:,}", va="center", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
    for x, word in ((1.17, "ρ"), (1.43, "stations")):
        bx.text(x, -0.62, word, va="bottom", ha="right", fontsize=12, transform=bx.get_yaxis_transform())
    bx.axvline(0, color="black", linewidth=0.8)
    bx.set(yticks=[], ylim=(len(rows) - 0.55, -0.75), xlim=(-0.6, 1.0), xticks=(-0.5, 0, 0.5, 1))
    bx.set_xlabel("rank agreement with the counts, 95% interval", fontsize=12)
    bx.xaxis.set_major_formatter(lambda v, _: minus(f"{v:.1f}") if v else "0")
    _bare(bx, "x")
    bx.spines["left"].set_visible(False)
    bx.set_title("Do satellite and ship rank stations alike?", loc="left", fontweight="bold", fontsize=13)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / FIGURE, dpi=220, facecolor="white")
    plt.close(fig)
    return FIG / FIGURE


def plot_tara(cfg: Config) -> Path:
    """The voyage twice, coloured by what the ship counted and by what the satellite saw, and the two beside each other."""
    from picopast.habitat_report import FIG, _ramp
    from picopast.tara_check import water

    plt = _plt()
    m = pd.read_csv(OUT / "matchups_tara_pacific.csv")
    ship, sky = m[N.CELLS["peuk"]].to_numpy(), m["peuk"].to_numpy()
    lon = m["lon"].to_numpy() % 360
    right = (ship > np.median(ship)) == (sky > np.median(sky))
    fig = plt.figure(figsize=(12.6, 5.55))
    w = water(cfg).isel(lat=slice(None, None, 2), lon=slice(None, None, 2))
    w = w.assign_coords(lon=w["lon"].values % 360).sortby("lon").sel(lat=slice(-40, 47), lon=slice(125, 359))
    ramp = _ramp("count", ["#eaf2fd", "#bcd7f7", "#6aa6ec", GIVE, "#0e3d7e"])
    for k, (title, v) in enumerate((("Counted on the ship", ship), ("Seen from space", sky))):
        ax = fig.add_axes((0.042, 0.535 - 0.475 * k, 0.485, 0.405))
        ax.pcolormesh(w["lon"], w["lat"], np.where(w.values, np.nan, 1.0), cmap=_ramp("land", ["#dcdad3", "#dcdad3"]), rasterized=True)
        rank = pd.Series(v).rank(pct=True).to_numpy()
        dots = ax.scatter(lon, m["lat"], c=rank, cmap=ramp, vmin=0, vmax=1, s=44, edgecolor="#33322e", linewidth=0.7, zorder=3)
        ax.set(xlim=(125, 359), ylim=(-40, 47), aspect="equal", yticks=(-30, 0, 30), xticks=(150, 180, 210, 240, 270, 300, 330))
        ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}°E" if x < 180 else "180°" if x == 180 else f"{360 - x:.0f}°W")
        ax.yaxis.set_major_formatter(lambda y, _: "0°" if not y else f"{abs(y):.0f}°{'N' if y > 0 else 'S'}")
        ax.tick_params(labelsize=11, length=3, labelbottom=bool(k))
        ax.set_title(title, loc="left", fontweight="bold", fontsize=13, pad=5)
    bar = fig.add_axes((0.30, 0.957, 0.085, 0.02))
    fig.colorbar(dots, cax=bar, orientation="horizontal", ticks=[])
    bar.text(-0.04, 0.5, "fewer", transform=bar.transAxes, ha="right", va="center", fontsize=12)
    bar.text(1.04, 0.5, "more picoeukaryotes", transform=bar.transAxes, ha="left", va="center", fontsize=12)
    bx = fig.add_axes((0.592, 0.105, 0.40, 0.835))
    home = pd.read_parquet(OUT / "home_pixels.parquet", columns=["peuk"])["peuk"]
    z = (sky - home.mean()) / home.std()
    bx.axvline(np.median(ship), color="#8b8a83", linewidth=1, linestyle=(0, (4, 3)))
    bx.axhline(np.median(z), color="#8b8a83", linewidth=1, linestyle=(0, (4, 3)))
    bx.scatter(ship[right], z[right], s=44, color=GIVE, edgecolor="white", linewidth=0.8, zorder=3)
    bx.scatter(ship[~right], z[~right], s=46, color=TAKE, marker="s", edgecolor="white", linewidth=0.8, zorder=3)
    bx.set_xscale("log")
    bx.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    bx.set_yticks(range(int(np.ceil(z.min())), int(np.floor(z.max())) + 1))
    bx.yaxis.set_major_formatter(lambda v, _: minus(f"{v:+.0f}") if v else "0")
    bx.tick_params(labelsize=12)
    _bare(bx, "both")
    bx.set_xlabel("counted on the ship (cells/mL)", fontsize=12)
    bx.set_ylabel("satellite index (SD against our own seas)", fontsize=12)
    bx.text(0.99, 0.02, f"dashed: the middle station\nblue: same side for both, {right.sum()}\norange: not, {(~right).sum()}", transform=bx.transAxes,
            ha="right", va="bottom", fontsize=12, bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    bx.set_title(f"{right.sum()} of {right.size} stations on the right side", loc="left", fontweight="bold", fontsize=13)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / TARA_FIGURE, dpi=220, facecolor="white")
    plt.close(fig)
    return FIG / TARA_FIGURE


def plot_south(res: dict) -> Path:
    """The South China Sea: where the stations lie, their place inside their cruise by count and by satellite, and rho cruise by cruise."""
    from matplotlib.lines import Line2D

    from picopast.habitat_report import FIG
    from picopast.ship_checks import high

    plt, r = _plt(), res["south"]["groups"]["peuk"]
    m = pd.read_csv(OUT / "matchups_south_china_sea.csv").dropna(subset=["peuk", "chl", "peuk_cells_ml"]).reset_index(drop=True)
    right = high(m["peuk_cells_ml"], m["cruise"]) == high(m["peuk"], m["cruise"])
    kinds = ((right, GIVE, "o", f"same half for both: {right.sum()}"), (~right, TAKE, "s", f"not: {(~right).sum()}"))
    fig = plt.figure(figsize=(12.8, 5.0))
    ax, bx, cx = fig.add_axes((0.04, 0.17, 0.285, 0.72)), fig.add_axes((0.385, 0.17, 0.262, 0.72)), fig.add_axes((0.70, 0.17, 0.20, 0.72))
    coast.draw(ax, land="#e4e2dc", shore="#8b8a83", width=0.5, zorder=1)
    ax.set(xlim=(108, 121.2), ylim=(10.4, 23.9), aspect="equal", xticks=(110, 115, 120), yticks=(12, 16, 20))
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}°E")
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}°N")
    rank = {c: m.groupby("cruise")[c].transform(lambda v: (v.rank() - 0.5) / v.size) for c in ("peuk_cells_ml", "peuk")}
    for pick, colour, mark, label in kinds:
        ax.scatter(m["lon"][pick], m["lat"][pick], s=26, color=colour, marker=mark, edgecolor="white", linewidth=0.6, zorder=3)
        bx.scatter(rank["peuk_cells_ml"][pick], rank["peuk"][pick], s=24, color=colour, marker=mark, edgecolor="white", linewidth=0.6, label=label, zorder=3)
    ax.set_title("Where the cells were counted", loc="left", fontweight="bold", fontsize=13)
    for line in (bx.axhline, bx.axvline):
        line(0.5, color="#8b8a83", linewidth=1, linestyle=(0, (4, 3)))
    bx.set(xlim=(-0.02, 1.02), ylim=(-0.02, 1.02), xticks=(0, 0.5, 1), yticks=(0, 0.5, 1))
    bx.set_xticklabels(["poorest", "middle", "richest"], fontsize=12)
    bx.set_yticklabels(["poorest", "middle", "richest"], fontsize=12, rotation=90)
    for k, (across, up) in enumerate((("left", "bottom"), ("center", "center"), ("right", "top"))):          # the end labels stay inside the axes
        bx.get_xticklabels()[k].set_horizontalalignment(across)
        bx.get_yticklabels()[k].set_verticalalignment(up)
    bx.set_xlabel("place inside its cruise, by count", fontsize=12)
    bx.set_ylabel("by satellite", fontsize=12)
    _bare(bx)
    bx.set_title(f"{right.sum()} of {right.size} stations in the correct half", loc="left", fontweight="bold", fontsize=13)
    bx.legend(loc="upper left", bbox_to_anchor=(-0.04, -0.15), ncol=2, frameon=False, handletextpad=0.1, columnspacing=1.2, fontsize=12)
    index, chl = r["all"]["index"], r["all"]["chl"]
    rows = [("all cruises", index, chl, index["n"])] + [(c, e, chl["each"][c], e["n"]) for c, e in index["each"].items()]
    for y, (label, a, b, n) in enumerate(rows):
        main = not y
        cx.plot(b["rho"], y, "o", markersize=9 if main else 7, markerfacecolor="white", markeredgecolor="#6b6a63", markeredgewidth=1.5, zorder=3)
        if main:
            cx.plot([a["lo"], a["hi"]], [y, y], color=GIVE, linewidth=2.4, solid_capstyle="butt", zorder=2)
        cx.plot(a["rho"], y, "o", markersize=10 if main else 7, color=GIVE, markeredgecolor="white", markeredgewidth=1.4, zorder=4)
        cx.text(0.0, y - 0.20, label, va="bottom", ha="left", fontsize=12, transform=cx.get_yaxis_transform(), fontweight="bold" if main else "normal",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
        cx.text(1.19, y, minus(f"{a['rho']:+.2f}"), va="center", ha="right", fontsize=12, transform=cx.get_yaxis_transform())
        cx.text(1.45, y, f"{n}", va="center", ha="right", fontsize=12, transform=cx.get_yaxis_transform())
    for x, word in ((1.19, "ρ"), (1.45, "stations")):
        cx.text(x, -0.66, word, va="bottom", ha="right", fontsize=12, transform=cx.get_yaxis_transform())
    low = min([0.0, *(q["rho"] for _, a, b, _ in rows for q in (a, b))])
    cx.axvline(0, color="black", linewidth=0.8)
    cx.set(yticks=[], ylim=(len(rows) - 0.5, -0.8), xlim=(low - 0.08, 1.0), xticks=[x for x in (-1, -0.5, 0, 0.5, 1) if x >= low - 0.08])
    cx.xaxis.set_major_formatter(lambda v, _: minus(f"{v:.1f}") if v else "0")
    _bare(cx, "x")
    cx.spines["left"].set_visible(False)
    cx.set_title("Rank agreement, cruise by cruise", loc="left", fontweight="bold", fontsize=13)
    cx.legend(handles=[Line2D([], [], linestyle="none", marker="o", markersize=8, color=GIVE, label="colour rule"),
                       Line2D([], [], linestyle="none", marker="o", markersize=7, markerfacecolor="white", markeredgecolor="#6b6a63", markeredgewidth=1.5,
                              label="chlorophyll")], loc="upper left", bbox_to_anchor=(-0.05, -0.06), ncol=2, frameon=False, handletextpad=0.1,
              columnspacing=1.2, fontsize=12)
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / SOUTH_FIGURE, dpi=220, facecolor="white")
    plt.close(fig)
    return FIG / SOUTH_FIGURE


# ---------------------------------------------------------------- the report

def five_lines(five: dict) -> list[str]:
    """What carries the pooled number of the five SeaFlow cruises, and where it does not hold."""
    each = {c: e for c, e in five["groups"]["peuk"]["each"].items() if e["stats"]["n"]["value"]}
    n = {c: e["stats"]["n"]["value"] for c, e in each.items()}
    big = max(n, key=n.get)
    L = [f"- **One cruise carries it.** {big} holds {_n(n[big])} of the {_n(sum(n.values()))} station-days (ρ = {rho(each[big]['stats']['spearman'])}). When whole "
         "cruises are redrawn, some draws miss it. That is why the interval is wide."]
    against = [c for c, e in each.items() if e["stats"]["spearman"]["value"] < 0]
    if against:
        most = max(each[c]["ship"]["ratio"] for c in against)
        L.append("- **Not everywhere.** ρ is below 0 on " + " and ".join(f"{c} ({n[c]} station-days)" for c in against) + ". Picoeukaryote counts there differ by a "
                 f"factor of {most:.1f} at most between the 10th and the 90th percentile, so there was little to rank. On {big} the factor is "
                 f"{each[big]['ship']['ratio']:.0f}.")
    return L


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
        L.append(f"- **PACE itself, same day, 2025–2026 (five SeaFlow cruises, four of them in the Pacific; no verdict for our sea):** ρ = "
                 f"{rho(p['spearman'])} for picoeukaryotes over {_n(p['n']['value'])} station-days. One cruise carries most of it.")
    for key, title, what in (("south", "The colour rule in the South China Sea, 2006–2012", "real counts of seven cruises there, inside each cruise"),
                             ("tara", "The colour rule in another ocean, 2016–2018 (Tara Pacific)", "real counts along a voyage through the Pacific")):
        if res.get(key):
            t = res[key]["groups"]["peuk"]
            a, d = t["all"], t["all"]["difference"]
            L.append(f"- **{title}: {t['verdict']}.** Learned in our two seas only, it {'ranks' if t['verdict'] == 'consistent' else 'was put beside'} {what}: "
                     f"ρ = {rho(a['index'])}, {a['index']['n']} stations. Plain chlorophyll does "
                     + ("as well" if d["diff_lo"] <= 0 <= d["diff_hi"] else "better" if d["diff_hi"] < 0 else "worse") + f" there ({rho(a['chl'])})"
                     + (", except in water deeper than 200 m." if d["diff_lo"] > 0 and "deep" in t and t["deep"]["difference"]["diff_lo"] <= 0 else "."))
    L.append(f"- **What still stands:** check C, ρ = {rho(old)} against {old['n']} stations of 1993–2005, nearly all in the Arabian Sea. "
             "The support for the index from ship counts comes from there. In the Bay of Bengal and near the equator the index is not "
             "supported by ship counts.")
    if below:
        L.append(f"- **How far the new test reaches:** all {r['n']} stations lie in clear spring water that the index already calls not hospitable. "
                 "The test asks whether the index sorts stations inside poor water, and there it does not. It does not test the line between "
                 "poor and hospitable water.")
    return L


def record_table(rows: list[dict], cruises: dict[str, str]) -> list[str]:
    """One line per group and estimate; ``cruises``: name -> the heading of its column."""
    L = ["| Counted on the ship | Estimate beside it | ρ inside cruises [95%] | Stations | " + " | ".join(cruises.values()) + " |",
         "| --- | --- | --- | --- |" + " --- |" * len(cruises)]
    order = list(cruises)
    for x in rows:
        each = [minus(f"{x['each'][c]['rho']:+.2f}") + f" ({x['each'][c]['n']})" if c in x["each"] else "–" for c in order]
        name = f"**{PLAIN[x['group']]}**" if "verdict" in x else PLAIN[x["group"]]
        L.append(f"| {name} | {x['words']} | {rho(x)} | {x['n']} | " + " | ".join(each) + " |")
    return L


def indian_section(res: dict) -> list[str]:
    """A4: three cruises that are too small for a verdict, and what they say about the exploratory groups."""
    r, old = res["indian"], next(x for x in res["record"]["rows"] if x["estimate"] == "index")
    main = next(x for x in r["rows"] if x["estimate"] == "index")
    zero, of = r["zeros_and_counts"][N.SK373]["peuk"]
    syn = {x["estimate"]: x for x in r["rows"] if x["group"] == "syn"}
    chl, day = r["chlorophyll"], [pd.Timestamp(t) for t in r["days"][N.SK364]]
    L = ["## §. Three Indian cruises, 2019 to 2021", "",
         f"Counts of the Physical Research Laboratory, Ahmedabad: {N.SK364.split()[0]} (Arabian Sea, {day[0]:%B %Y} to {day[1]:%B %Y}, without "
         f"picoeukaryotes), {N.SK373.split()[0]} (Bay of Bengal and Andaman Sea, autumn 2021) and {N.SK374.split()[0]} (Arabian Sea, November 2021). They were "
         "found after section 1 was computed. How to use them was written down first.", "",
         f"- **Picoeukaryotes: no verdict.** Cloud left a satellite value at {main['n']} of {N.SK374.split()[0]}'s {r['zeros_and_counts'][N.SK374]['peuk'][1]} stations "
         f"(ρ = {rho(main)}), which says nothing. {N.SK373.split()[0]} cannot rank its stations: {zero} of its {of} counts are 0.",
         f"- **With {N.SK374.split()[0]} as a fifth cruise** the result of section 1 stays the same: ρ = {rho(main['with_2015_2019'])} at "
         f"{main['with_2015_2019']['n']} stations, against {rho(old)} without it."]
    if turned(res):
        better = "and so does plain satellite chlorophyll" if chl["syn"]["lo"] > 0 else "and plain satellite chlorophyll does not"
        L.append(f"- ***Synechococcus* (exploratory):** Route D ranks these stations as the counts do, ρ = {rho(syn['syn_d'])}, {better} "
                 f"(ρ = {rho(chl['syn'])}, looked at afterwards). The version learned from PACE does not: ρ = {rho(syn['syn'])}.")
    L += ["", *record_table([x for x in r["rows"] if x["group"] != "peuk"], {c: c for c in (N.SK364, N.SK373, N.SK374)}), ""]
    return L


def turned(res: dict) -> bool:
    """Do the Indian cruises back Route D's *Synechococcus* and not the version learned from PACE?"""
    syn = {x["estimate"]: x for x in res["indian"]["rows"] if x["group"] == "syn"}
    return syn["syn_d"]["lo"] > 0 >= syn["syn"]["lo"]


def versus(d: dict) -> str:
    """The colour rule against chlorophyll, from the interval of the difference."""
    return ("It says more than chlorophyll does" if d["diff_lo"] > 0 else "Chlorophyll alone does better" if d["diff_hi"] < 0 else
            "It says no more than chlorophyll alone")


def gap(d: dict) -> str:
    return minus(f"{d['diff']:+.2f} [{d['diff_lo']:+.2f}, {d['diff_hi']:+.2f}]")


def tara_section(res: dict) -> list[str]:
    """A5: the colour rule along a voyage through the Pacific, against counts and against chlorophyll."""
    r, c = res["tara"], res["record"]["control"]
    x, d = r["groups"]["peuk"], r["groups"]["peuk"]["all"]["difference"]
    m = next(m for m in r["matrices"] if WORDS["peuk"] in m["name"])
    first, last = (pd.Timestamp(r[k]) for k in ("first", "last"))
    reading = {"consistent": "The rule learned in our two seas also ranks water in another ocean, by real counts.",
               "not consistent": "The rule learned in our two seas does not rank water in this ocean.",
               "inconclusive": "The stations cannot settle it."}[x["verdict"]]
    ok = x["marked_ok"]["index"]
    L = ["## §. The colour rule in another ocean: Tara Pacific, 2016 to 2018", "",
         "Our record knows place and season, so it cannot leave our box. Here a model that sees only Suomi NPP's five colours and sunlight learned "
         f"from PACE in the Arabian Sea and the Bay of Bengal ({_n(r['training_pixels'])} pixels). Then it ranked the stations of a voyage in another ocean, "
         f"{first:%B %Y} to {last:%B %Y}. One laboratory counted the cells of all of them. {r['matched'] - r['atlantic']} stations lie in the Pacific and "
         f"{r['atlantic']} in the Atlantic, on the way out and back.", "",
         f"- **Verdict: {x['verdict']}.** {reading} ρ = {rho(x['all']['index'])} at {x['all']['index']['n']} stations, redrawn in "
         f"{x['all']['index']['n_clusters']} runs of ten.",
         f"- **{versus(d)}.** Chlorophyll from the same pixels: ρ = {rho(x['all']['chl'])}. Difference: {gap(d)}.",
         f"- High or low side of the middle station: right for {ci(m['score']['right'])} of the stations; chlorophyll alone is right for "
         f"{100 * m['rivals']['chlorophyll alone']['right']:.0f}%.", "",
         f"![Tara Pacific](figures/{TARA_FIGURE})", "",
         f"- At {r['outside']} of {r['matched']} stations the colours lie outside what the model saw in our seas. Without them: ρ = {rho(x['inside']['index'])} "
         f"({x['inside']['index']['n']} stations).",
         f"- Without the Atlantic stations: ρ = {rho(x['pacific']['index'])} ({x['pacific']['index']['n']} stations, looked at afterwards).",
         "- With the samples the authors mark \"OK\" only: " + (
             f"ρ = {rho(ok)} ({ok['n']} stations)." if ok["n_clusters"] >= MIN_RUNS else
             minus(f"ρ = {ok['rho']:+.2f} at {ok['n']} stations, too few for an interval.")),
         f"- {r['matched']} of {r['stations']} open-ocean stations have a satellite value. Their counts run from {_n(x['ship']['p10'])} to {_n(x['ship']['p90'])} "
         f"cells/mL (10th to 90th percentile), a factor of {x['ship']['ratio']:.0f}. In check C it is {c['ship_spread_check_c']['ratio']:.0f}. A wide range is "
         "easier to rank.",
         "- This is a verdict on the colour rule in another ocean. It does not say that the index is right in the Bay of Bengal.", "",
         "| Group | Colour rule, ρ [95%] | Chlorophyll, ρ [95%] | Difference [95%] | Stations |", "| --- | --- | --- | --- | --- |"]
    for g in GROUPS:
        a = r["groups"][g]["all"]
        L.append(f"| {PLAIN[g]} | {rho(a['index'])} | {rho(a['chl'])} | {gap(a['difference'])} | {a['index']['n']} |")
    return L + [""]


def foretold(p: dict) -> str:
    """The prediction that was written down before the South China Sea counts were compared, and what became of it."""
    if p["borne_out"] is None:
        return "On none of these cruises does the satellite see a factor of 3, so it could not be tested."
    others = "one other" if p["n_narrow"] == 1 else f"other {p['n_narrow']}"
    rest = f"; on the {others} it is {minus(format(p['narrow'], '+.2f'))}" if p["narrow"] is not None else ""
    last = min((c for c in p["cruises"] if c["satellite"] >= WIDE), key=lambda c: c["rho"])
    return (f"**{'It holds' if p['borne_out'] else 'It fails'}:** on the {p['n_wide']} cruises where the satellite sees a factor of 3 or more, the middle ρ is "
            f"{minus(format(p['wide'], '+.2f'))}{rest}. The rule asked for at least +0.50 and more than on the others."
            + (f" Not every cruise follows: {last['cruise']} has only {minus(format(last['rho'], '+.2f'))}." if last["rho"] < 0.3 else "")
            + (" With one cruise on the other side, the second half was hardly tested." if p["n_narrow"] == 1 else ""))


def south_section(res: dict) -> list[str]:
    """A6: the colour rule, seen by OC-CCI, against seven cruises through the South China Sea."""
    r = res["south"]
    x, p, npp = r["groups"]["peuk"], r["prediction"], r["npp"]
    a, t, deep, inside = x["all"], x["together"], x["deep"], x["inside"]["index"]
    m = next(m for m in r["matrices"] if WORDS["peuk"] in m["name"])
    reading = {"consistent": "The rule learned in our two seas also ranks real cells there.",
               "not consistent": "The rule learned in our two seas does not rank real cells there.",
               "inconclusive": "The stations cannot settle it."}[x["verdict"]]
    L = ["## §. Cells counted in the South China Sea, 2006 to 2012", "",
         f"Seven cruises counted picoeukaryotes there (Chen and others, 2020). They sailed before PACE, and all but the last before Suomi NPP. ESA's merged "
         "record OC-CCI saw all of them and the PACE years too, on one scale. So a model that sees only its six colours learned PACE's estimate in the Arabian "
         f"Sea and the Bay of Bengal ({_n(r['model']['pixels'])} pixels). Then it ranked {r['matched']} stations in the South China Sea, each inside its own cruise.", "",
         f"- **Verdict: {x['verdict']}.** {reading} ρ = {rho(a['index'])} at {a['index']['n']} stations of {a['index']['n_clusters']} cruises; runs of ten "
         "stations are redrawn.",
         f"- **{versus(a['difference'])}.** OC-CCI's chlorophyll at the same pixels: ρ = {rho(a['chl'])}. Difference: {gap(a['difference'])}.",
         f"- High or low half of the cruise: right for {ci(m['score']['right'])} of the stations; chlorophyll alone is right for "
         f"{100 * m['rivals']['chlorophyll alone']['right']:.0f}%.", "",
         f"![South China Sea counts](figures/{SOUTH_FIGURE})", "",
         "Middle: each station's place inside its cruise, by count and by satellite. Right: ρ cruise by cruise, for the colour rule and for chlorophyll.", "",
         f"- All stations in one list, where the seasons count as well: ρ = {rho(t['index'])}; chlorophyll {rho(t['chl'])}.",
         f"- Deep water only (deeper than 200 m): ρ = {rho(deep['index'])} ({deep['index']['n']} stations); chlorophyll {rho(deep['chl'])}.",
         f"- At {r['outside']} of {r['matched']} stations the colours lie outside what the model saw in our seas. Without them: ρ = {rho(inside)} "
         f"({inside['n']} stations).",
         "- The last cruise seen by Suomi NPP itself, with the model of the Pacific check: " + (
             f"ρ = {rho(npp['index'])} at {npp['index']['n']} stations; chlorophyll {rho(npp['chl'])}." if "index" in npp else f"only {npp['n']} stations, too few."),
         f"- **Control:** satellite chlorophyll against the chlorophyll measured in the same bottles: ρ = {rho(r['control'])}. "
         + ("The satellite does see the water of the bottles." if r["control"]["lo"] > 0 else "The satellite hardly sees the water of the bottles."),
         f"- At home, on months it did not see, this colour-only model agrees with PACE at ρ = {r['model']['home_rho']:.2f}.",
         "- **A prediction, written down before the comparison:** where the satellite sees clearly different water inside a cruise, the ships confirm the "
         f"order. {foretold(p)}",
         "- This is a verdict on the colour rule in this sea, seen by another satellite record. It is not one on our maps, and it does not say that the index "
         "is right in the Bay of Bengal.", "",
         "| Cruise | Stations | Satellite sees a factor of | Ship counts a factor of | ρ, colour rule | ρ, chlorophyll |", "| --- | --- | --- | --- | --- | --- |"]
    for c in p["cruises"]:
        L.append(f"| {c['cruise']} | {c['n']} | {c['satellite']:.1f} | " + ("–" if c["ship"] is None else f"{c['ship']:.1f}")
                 + f" | {minus(format(a['index']['each'][c['cruise']]['rho'], '+.2f'))} | {minus(format(a['chl']['each'][c['cruise']]['rho'], '+.2f'))} |")
    L += ["", "| Group | Colour rule, ρ [95%] | Chlorophyll, ρ [95%] | Difference [95%] | Stations |", "| --- | --- | --- | --- | --- |"]
    for g in GROUPS:
        b = r["groups"][g]["all"]
        L.append(f"| {PLAIN[g]} | {rho(b['index'])} | {rho(b['chl'])} | {gap(b['difference'])} | {b['index']['n']} |")
    return L + [""]


def elsewhere(res: dict) -> list[str]:
    """What the counts from other waters add, beside chlorophyll."""
    holds = {place: res[key]["groups"]["peuk"] for place, key in (("the Pacific", "tara"), ("the South China Sea", "south"))
             if res.get(key) and res[key]["groups"]["peuk"]["verdict"] == "consistent"}
    if not holds:
        return []
    more = {place: x for place, x in holds.items() if x["all"]["difference"]["diff_lo"] > 0}
    same = " and ".join(place for place in holds if place not in more)
    L = [f"- The colour rule behind the index ranks real counts in {' and '.join(holds)}, outside the seas it learned from."]
    if same:
        L.append(f"- In {same} chlorophyll does as well, so those counts do not show that the index knows more than chlorophyll.")
    for place, x in more.items():
        deep = x.get("deep", {}).get("difference")
        L.append(f"- In {place} the rule does better than chlorophyll, by {minus(format(x['all']['difference']['diff'], '+.2f'))} in ρ"
                 + (", but not in deep water. That is a first sign from counts that the index knows more than chlorophyll, not a proof."
                    if deep and deep["diff_lo"] <= 0 else ". That is a sign from counts that the index knows more than chlorophyll."))
    return L


def contrast_section(res: dict) -> list[str]:
    """Post hoc: the checks sorted by how different the water was."""
    rows = res["contrast"]
    wide, narrow = [r for r in rows if r["satellite"] >= WIDE], [r for r in rows if r["satellite"] < WIDE]
    low, high = min(r["rho"] for r in wide), max(r["rho"] for r in wide)
    L = ["## What the checks have in common (seen afterwards)", "",
         "How different was the water that each check had to sort? The middle columns give the factor between poor and rich stations (10th to 90th percentile).", "",
         "| Check | Satellite sees a factor of | Ship counts a factor of | ρ | Stations |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {r['name']} | {r['satellite']:.1f} | " + ("–" if r["ship"] is None else f"{r['ship']:.1f}") + f" | {minus(format(r['rho'], '+.2f'))} | {_n(r['n'])} |"
          for r in rows]
    if low > max(np.median([r["rho"] for r in narrow]), 0):
        L += ["", f"- Where the satellite sees clearly different waters (a factor of {WIDE} or more), the ships confirm the order: ρ is {minus(f'{low:+.2f}')} to "
              f"{minus(f'{high:+.2f}')} in {len(wide)} checks out of {len(wide)}.",
              f"- Where it sees nearly the same water everywhere, the order inside that water means little: ρ runs from "
              f"{minus(format(min(r['rho'] for r in narrow), '+.2f'))} to {minus(format(max(r['rho'] for r in narrow), '+.2f'))} in the other {len(narrow)}."
              + (" All cruises of section 1 are of this kind." if all(r in narrow for r in rows if r["name"].endswith("(record)")) else "")]
        blind = [r for r in narrow if r["ship"] is not None and r["ship"] >= 10]
        if blind:
            L.append(f"- **The other possible reading:** on {len(blind)} of these cruises the ships did count very different water, a factor of "
                     + " and ".join(f"{r['ship']:.0f}" for r in blind) + " between poor and rich stations, where the satellite saw "
                     + " and ".join(f"{r['satellite']:.1f}" for r in blind) + " (" + ", ".join(r["name"].removesuffix(" (record)") for r in blind)
                     + "). Either single bottles vary far more than the water over weeks, or the index misses real differences there. These data cannot say which.")
        L.append("- This fits an index that tells rich from poor water but cannot rank waters that look alike. The zones ask the first question.")
        south = res.get("south")
        L.append(f"- It was seen after these checks were done. As a prediction it was then put to seven other cruises, in the South China Sea. {foretold(south['prediction'])}"
                 if south else "- All of this was seen after the checks were done. It is a reading of them, not a test.")
    return L + [""]


def report(cfg: Config, res: dict | None = None) -> Path:
    res = res or load()
    plot(cfg, res)
    if res.get("tara"):
        plot_tara(cfg)
    if res.get("south"):
        plot_south(res)
    main = next(x for x in res["record"]["rows"] if x["estimate"] == "index")
    b, a, c, about = res["bay"], res["bay_atbd"], res["record"]["control"], res["record"]["about"]
    matrices = {m["name"]: m for m in json.loads((OUT / "ships_new.json").read_text())["matrices"]}
    side = matrices[f"Record in 2015–2019, {WORDS['peuk']}"]
    L = ["# New ship checks", "",
         f"Generated {date.today().isoformat()} by `picopast ship-checks`. Rules: `docs/accuracy_preregistration.md`, Part A, committed before any "
         "of these counts was put beside a satellite value.", "",
         "**In short**", "", *summary(cfg, res), "", f"![Ship checks](figures/{FIGURE})", "",
         "Left: every ship station used so far. Blue circles are the old counts of check C, orange squares the new ones of 2015–2019, black "
         "dots the 2025 cruise. Right: ρ is the rank agreement; 0 is none and 1 is perfect. Blue: the interval lies above 0. "
         "Orange: it ends below 0.30. Grey: undecided.", "",
         "## §. The record in its own years, 2015 to 2019", "",
         "Three spring cruises of the Chinese Eastern Indian Ocean programme (2015, 2016, 2019) and I09N (2016). Stations and estimates are "
         "ranked inside each cruise, because each cruise has its own instrument. The first row decides; the others are for comparison.", "",
         *record_table(res["record"]["rows"], dict(zip([*N.SPRING, N.I09N], ("2015", "2016", "2019", N.I09N)))), "",
         f"- **Verdict for the picoeukaryote index: {main['verdict']}** (the interval ends {'below' if main['hi'] < 0.3 else 'above'} 0.30).",
         f"- Without I09N, whose bottles come from about 20 m: {rho(main['without_i09n'])} ({main['without_i09n']['n']} stations).",
         f"- Without the stations on the equator, the edge of our map: {rho(main['without_edge'])} ({main['without_edge']['n']} stations).",
         f"- High or low side of the middle station: right for {ci(side['score']['right'])} of the stations; 50% is guessing.",
         "- The two exploratory groups turn round compared with check C: here the versions learned from PACE agree weakly with the counts and "
         "Route D does not. " + ("Section 2 turns it round again for *Synechococcus*. " if turned(res) else "") +
         "With checks that contradict each other, neither version can be called checked.", "",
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
          *indian_section(res), "## §. The Bay of Bengal in 2025, under the trust gate", "",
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
        L += ["## §. All five SeaFlow cruises of 2025–2026", "",
              "MOANA was fitted in the Atlantic. Four of these cruises sailed in the Pacific, one in the Bay of Bengal. They say something about "
              "MOANA in warm seas it was not fitted to; they give no verdict for ours.", "",
              "| Group | Cruises | Station-days | ρ, whole cruises redrawn | Error (log10) | Bias (log10) | Within a factor of 2 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for g in GROUPS:
            r = res["five"]["groups"][g]
            s = r["stats"]
            L.append(f"| {PLAIN[g]} | {r['n_blocks']} | {_n(s['n']['value'])} | {rho(s['spearman'])} | {s['log_rmse']['value']:.2f} | "
                     f"{minus('{:+.2f}'.format(s['log_bias']['value']))} | {100 * s['within_factor_2']['value']:.0f}% |")
        L += ["", *five_lines(res["five"]), "", "Each cruise alone (ρ, dates redrawn; matched station-days in brackets):", "",
              "| Cruise | " + " | ".join(PLAIN[g] for g in GROUPS) + " |", "| --- | --- | --- | --- |"]
        for cruise in N.PACE_CRUISES:
            cells = []
            for g in GROUPS:
                e = res["five"]["groups"][g]["each"].get(cruise)
                n = e["stats"]["n"]["value"] if e else 0
                cells.append(f"{rho(e['stats']['spearman'])} ({n})" if n else "no match")
            L.append(f"| {cruise} | " + " | ".join(cells) + " |")
        if res["five"]["no_file"]:
            L += ["", "The archive has no file for " + "; ".join(_gap(m) for m in res["five"]["no_file"]) + "."]
        L.append("")
    if res.get("tara"):
        L += tara_section(res)
    if res.get("south"):
        L += south_section(res)
    L += [*contrast_section(res), "## What this changes", "",
          "- Wherever we say the index was checked against ship counts, we also say where: in the Arabian Sea, with counts of 1993–2005. The "
          "check of 2015–2019 in the east did not support it.",
          *elsewhere(res),
          "- *Synechococcus* and *Prochlorococcus* stay exploratory.",
          "- The hospitable zones of the Bay of Bengal rest on PACE's estimate alone. New counts from hospitable water in the Bay (November to "
          "February) would test them.", "",
          "## Sources", "",
          "SeaFlow v2.0 (Zenodo 25534888, CC BY 4.0). I09N 2016: BCO-DMO dataset 723191, station dates from CCHDO (33RR20160321). Spring "
          "cruises 2015, 2016 and 2019: tables in the authors' public repositories (github.com/Picophytoplankton), read from there and not "
          "copied into ours because they carry no licence. The 2015 table carries one dilution factor for all samples, so ranks inside the "
          "cruise do not depend on it. SK364, SK373 and SK374: figshare 18599195, 18599192 and 28630697, read from there for the same reason. "
          "Tara Pacific: Marie and Romac (2022), PANGAEA 944490, CC BY 4.0. South China Sea: Chen, Liu, Xiao, Wang and Huang (2020), Progress in "
          "Oceanography 189, 102456, table from the authors' repository (github.com/BingzhangChen/SCSPicophytoplankton, MIT licence); colours and chlorophyll "
          "from ESA OC-CCI v6.0. SeaFlow's \"picoeukaryotes\" are small eukaryotes up to "
          "about 5 to 10 µm, a slightly wider group than "
          "MOANA's.", ""]
    number = iter(range(1, 10))                                      # a section that is not there yet leaves no gap in the numbers
    REPORT.write_text("\n".join(line.replace("§", str(next(number)), 1) if line.startswith("## §") else line for line in L))
    return REPORT
