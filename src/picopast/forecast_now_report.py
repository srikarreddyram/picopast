"""Page and map for the forecast of days that have not happened yet. Every number is read from ``forecast_now.run``."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import xarray as xr

from picopast import forecast_now as N
from picopast import habitat as H
from picopast.explorer.zone_data import days as span
from picopast.habitat_report import GIVE, TAKE, _land, _map, _plt, _ramp, _save, _title, pts, share

PAGE = Path("docs/reports/forecast_now.md")
FIGURE = "forecast_now.png"
AHEAD = {1: "the next 8 days", 2: "days 9 to 16"}
RULES = "`docs/habitat_preregistration.md`, Part C"


def newest_issue() -> Path:
    return sorted(N.ISSUES.glob("forecast_from_*.nc"))[-1]


def draw(path: Path, leads: list[int] | None = None):
    """The figure of one issue. One row per target period: the forecast, and what is normal for these days."""
    plt = _plt()
    colours = _ramp("d", ["#8c3a12", TAKE, "#efefef", GIVE, "#173f73"])
    with xr.open_dataset(path) as ds:
        ds = ds.sel(lead=leads or ds["lead"].values).load()
    land, lat, lon, n = _land(), ds["lat"].values, ds["lon"].values, ds.sizes["lead"]
    made = pd.Timestamp(ds.attrs["made_at_utc"])
    high = 2.75 * n + 0.45
    fig = plt.figure(figsize=(10.4, high))
    for j in range(n):
        when = span(ds["start"].values[j], ds["end"].values[j])
        for x, field, title in ((0.045, "chance", f"Forecast for {when}, made {made:%-d %B %Y}"),
                                (0.545, "season", "Normal for these days, 2012–2019")):
            ax = fig.add_axes([x, (0.95 + 2.75 * (n - 1 - j)) / high, 0.44, 1.85 / high])
            im = _map(ax, lat, lon, 100 * ds[field].values[j], land, colours, 0, 100, title)
    fig.colorbar(im, cax=fig.add_axes([0.35, 0.44 / high, 0.30, 0.11 / high]), orientation="horizontal",
                 label="chance of hospitable water (%); right: share of the years in which it was")
    return fig


def plot(path: Path | None = None) -> Path:
    return _save(draw(path or newest_issue()), FIGURE)


def _pc(x: float, digits: int = 0) -> str:
    return f"{100 * x:.{digits}f}%"


def _score(row: dict) -> str:
    s = row["score"]
    if s is None:
        return "not seen yet"
    return f"{_pc(s['p']['right'])} right of {s['cells']:,} cells (season {_pc(s['season']['right'])})"


def lines(res: dict) -> list[str]:
    S, A, Q = res["stand_in"], res["after"], res["quick_files"]
    ok = [h for h in AHEAD if S[f"h{h}"]["passes"]]
    L = ["# Hospitable water in the coming days", "", f"*{_title()}*", "",
         f"Generated {date.today().isoformat()} by `picopast forecast-now`. Rules: {RULES}, committed before any number here existed.", ""]
    if not Q["enough"]:
        L += [f"**Experimental.** NASA's quick files and its standard files give the same call for only {_pc(Q['same_call'], 1)} of cells; "
              f"we had asked for {_pc(N.SAME_CALL)}.", ""]
    L += ["**In short**", ""]
    issues = res["issues"]
    last = [r for r in issues if r["data_until"] == max(r["data_until"] for r in issues)] if issues else []
    ahead = [r for r in last if r["before_it_began"]]
    for r in ahead:
        a, b = H.SEAS
        L.append(f"- **{span(r['start'], r['end'])}:** the forecast expects {_pc(r['expected'][a])} of the study waters in the Arabian Sea and "
                 f"{_pc(r['expected'][b])} in the Bay of Bengal to be hospitable. Normal for these days: {_pc(r['normal'][a])} and {_pc(r['normal'][b])}.")
    if last:
        L.append(f"- **It was written down first.** Made on {pd.Timestamp(last[0]['made_at_utc']):%-d %B %Y} from satellite data up to "
                 f"{pd.Timestamp(last[0]['data_until']):%-d %B %Y}. It is stored in `results/forecasts/` and never changed; when the satellite has seen "
                 "the days, its score appears below, whatever it is.")
    if ok:
        L.append("- **It runs on another satellite.** Suomi NPP, which made our record, was switched off on 2 November 2026. NOAA-20 stands in. On "
                 f"2020–2026 it can: {' and '.join(share(S[f'h{h}']['level']['NOAA-20']['right']).split(' ')[0] + f' ({AHEAD[h]})' for h in ok)} of cells right, "
                 f"against {share(S[f'h{ok[0]}']['level']['season']['right']).split(' ')[0]} for the season alone.")
    a1, a2 = (A[f"h{h}"]["all"] for h in (1, 2))
    L.append(f"- **It held after the study ended.** For the {A['h1']['periods']} periods from {span(A['h1']['by_period'][0]['start'], A['h1']['by_period'][-1]['end'])}, "
             f"which no model had seen, it called {_pc(a1['p']['right'])} ({AHEAD[1]}) and {_pc(a2['p']['right'])} ({AHEAD[2]}) of cells right; the season "
             f"alone {_pc(a1['season']['right'])}." if min(a1["p"]["right"], a2["p"]["right"]) > a1["season"]["right"] else
             f"- **After the study ended it did not beat the season.** For the {A['h1']['periods']} periods from "
             f"{span(A['h1']['by_period'][0]['start'], A['h1']['by_period'][-1]['end'])} it called {_pc(a1['p']['right'])} ({AHEAD[1]}) and "
             f"{_pc(a2['p']['right'])} ({AHEAD[2]}) of cells right; the season alone {_pc(a1['season']['right'])}.")
    if issues:
        L += ["", f"![Forecast](figures/{FIGURE})", "",
              "Left: the forecast chance that the water is hospitable. Right: what is normal for the same days. Blue: likely hospitable. Orange: "
              "likely not. White: no view, or outside the study waters.", "", "## Every forecast we have made", "",
              "| Made on | Data up to | For | Ahead | Arabian Sea, forecast (normal) | Bay of Bengal, forecast (normal) | Score |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in reversed(issues):
            seas = " | ".join(f"{_pc(r['expected'][s])} ({_pc(r['normal'][s])})" for s in H.SEAS)
            began = "" if r["before_it_began"] else ", already running when it was made"
            L.append(f"| {pd.Timestamp(r['made_at_utc']):%-d %b %Y} | {pd.Timestamp(r['data_until']):%-d %b %Y} | {span(r['start'], r['end'])}{began} | "
                     f"{AHEAD[r['lead']]} | {seas} | {_score(r)} |")
    L += ["", "The percentages are the share of the study waters expected to be hospitable (the mean chance over all cells), and in brackets the share that is "
          "normal for these days. A cell counts as called hospitable when its chance is 50% or more; the score is the share of cells called right.", "",
          *_series(res["series"]),
          *(["The deep network of `forecast_deep.md` forecasts the same days beside this one, under a rule of its own: `forecast_beside.md`.", ""] if (N.ISSUES / "network").exists() else []),
          "## Can NOAA-20 stand in for Suomi NPP?", "",
          "The recent state comes from NOAA-20, the truth from Suomi NPP. Target periods from January 2020 to September 2026, "
          f"{S['h1']['periods']} of them.", "",
          "| Ahead | Cells | Right, NOAA-20 | Right, Suomi NPP | Right, season | Right, persistence | More right than the season (points) | "
          "Brier skill over the season | Over persistence | Verdict |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for h, name in AHEAD.items():
        r = S[f"h{h}"]
        v = r["level"]
        L.append(f"| {name} | {r['cells']:,} | {share(v['NOAA-20']['right'], 1)} | {share(v['Suomi NPP']['right'], 1)} | {share(v['season']['right'], 1)} | "
                 f"{share(v['persistence']['right'], 1)} | {pts(r['versus']['season']['right_gain'])} | {_num(r['versus']['season']['brier_skill'])} | "
                 f"{_num(r['versus']['persistence']['brier_skill'])} | {'**it can**' if r['passes'] else '**it cannot**; no forecast at this lead'} |")
    L += ["", "NOAA-20 minus Suomi NPP, in points of cells called right: "
          + " and ".join(f"{pts(S[f'h{h}']['versus']['Suomi NPP']['right_gain'])} ({AHEAD[h]})" for h in AHEAD) + ".", "",
          "## Are NASA's quick files good enough?", "",
          f"NASA publishes a file within a day or two and replaces it about five weeks later with the standard one. For the {Q['periods']} periods that have "
          f"both ({span(Q['from'], Q['to'])}), {_pc(Q['same_call'], 1)} of {Q['cells']:,} cells get the same call. We had asked for {_pc(N.SAME_CALL)}: "
          f"**{'good enough' if Q['enough'] else 'not good enough'}**. The index differs by {Q['difference']:+.3f} SD on average.".replace("-0.", "−0."), "",
          "## The months after the study", "",
          "Our record ends on 29 September 2026. Every 8-day period since then was forecast from the periods before it and compared with what NOAA-20 then "
          "saw. No verdict: the periods are few, and the truth comes from the same satellite as the input.", "",
          "| Days | Cells seen | Right, made the day before | Right, made 8 days before | Season | Persistence |", "| --- | --- | --- | --- | --- | --- |"]
    two = {r["start"]: r for r in A["h2"]["by_period"]}
    for r in A["h1"]["by_period"]:
        q = two.get(r["start"])
        L.append(f"| {span(r['start'], r['end'])} | {r['cells']:,} | {_pc(r['p']['right'])} | {_pc(q['p']['right']) if q else '–'} | {_pc(r['season']['right'])} | "
                 f"{_pc(r['stays']['right'])} |")
    L += [f"| **All** | {a1['cells']:,} | **{_pc(a1['p']['right'], 1)}** | **{_pc(a2['p']['right'], 1)}** | {_pc(a1['season']['right'], 1)} | "
          f"{_pc(a1['stays']['right'], 1)} |", "",
          f"Brier score (0 is perfect): {a1['p']['brier']:.3f} and {a2['p']['brier']:.3f}, against {a1['season']['brier']:.3f} for the season.", "",
          "## How it is made", "",
          "1. NOAA-20's 8-day colour and sunlight files, cut to our box.",
          "2. The picoeukaryote index without sea temperature, from a model trained on NOAA-20 and PACE, on Suomi NPP's scale.",
          "3. The two published forecast models of `habitat_forecast.md`, unchanged. They read the last four periods, the season and the place.",
          "4. Hospitable means the same as everywhere here: above the sea's 2012–2019 median.", "",
          "A background job on the project's Mac renews this page and puts it on GitHub (`scripts/forecast_job.sh status` says what it did last). By "
          "hand, after a `git pull`: `picopast forecast-now --fetch`; it scores the forecasts and leaves the next one to the job.", "",
          "## Limits", "",
          "- It forecasts a satellite index of one phytoplankton group. It says nothing about fish, catches or cell counts, and it is not a warning service.",
          "- The index was checked against ship counts in the Arabian Sea (1993–2005). Counts from the east (2015–2019) did not support it.",
          "- It does not know which cyclones will come. It is weakest after one.",
          "- The first days of a forecast have often begun before the satellite files of the period before are out.", ""]
    if res["missing_periods"]:
        L[-1:-1] = [f"- NOAA-20 has no complete file for {len(res['missing_periods'])} periods since 2019: {', '.join(res['missing_periods'])}."]
    return L


def _series(s: dict) -> list[str]:
    """The live series of C7: how far it is, how good it was so far, and at the end the one comparison that was fixed before."""
    L = ["## The live series", "",
         f"One forecast is made from every 8-day period until 24 May 2027 (rules: Part C7). What counts are the forecasts for days 9 to 16, because they are "
         f"written down before their days begin: {s['periods']} periods from 1 January to 9 June 2027. So far {s['made']} "
         f"{'is' if s['made'] == 1 else 'are'} written down and {s['scored'] or 'none'} {'is' if s['scored'] <= 1 else 'are'} scored."]
    if s["scored"]:
        r, b = s["right"], s["brier"]
        L += ["", "| | Forecast | Season | Persistence |", "| --- | --- | --- | --- |", f"| Cells called right | {_pc(r['p'], 1)} | {_pc(r['season'], 1)} | {_pc(r['stays'], 1)} |",
              f"| Brier score (0 is perfect) | {b['p']:.3f} | {b['season']:.3f} | {b['stays']:.3f} |", "",
              f"More cells right than the season in {s['more_right_than_the_season_in']} of {s['scored']} periods."]
    if s["over"]:
        v = s.get("versus")
        word = {True: "**The forecast holds:** it beats the season on both scores", False: "**The forecast does not hold** by the rule: it does not beat the season clearly on "
                "both scores", None: "**No verdict:** fewer than 12 periods were scored"}[s.get("holds")]
        L += ["", word + (f". Against the season {pts(v['season']['right_gain'])} points of cells right and a Brier skill of {_num(v['season']['brier_skill'])}; against persistence "
                          f"{pts(v['stays']['right_gain'])} points and {_num(v['stays']['brier_skill'])}. The intervals come from five blocks of periods and are rough." if v else ".")]
    else:
        L += ["", "Whether the forecast holds is decided once, when the last of these periods has been seen."]
    return [*L, ""]


def _num(s: dict) -> str:
    return f"{s['estimate']:+.2f} [{s['lo']:+.2f}, {s['hi']:+.2f}]".replace("-", "−")


def report(res: dict | None = None) -> Path:
    res = res or json.loads((N.OUT / "forecast_now.json").read_text())
    if res["issues"]:
        plot()
    PAGE.write_text("\n".join(lines(res)).rstrip() + "\n")
    return PAGE
