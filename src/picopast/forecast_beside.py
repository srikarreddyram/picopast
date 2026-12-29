"""The deep network's live forecast, beside the published one.

Rules: ``docs/habitat_preregistration.md``, Part C8 (committed 2026-12-29, before the final test of the networks was run). The networks that this
test stored see the same index from NOAA-20 as the published forecast and speak about the same days. Nothing is trained again, and the published
forecast depends on nothing here.

PyTorch and LightGBM crash or hang when they share a process on a Mac, so nothing here may load LightGBM: the published chances are read from the
stored forecasts, or they come from a process of their own (``forecast_deep.trees``).

    picopast forecast-beside
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import forecast_deep as D
from picopast import forecast_now as N
from picopast import habitat as H
from picopast import habitat_forecast as F
from picopast.config import Config

COUNTS = 2                                   # days 9 to 16: the only lead that the comparison is about
CHECK = "beside.json"                        # in the folder of forecast_now; it exists only if the rule is in force
MONTHS = ("2026-09-30", "2026-12-26")        # the periods after the study that no network has seen (C4)
PAGE = Path("docs/reports/forecast_beside.md")
WHO = {"network": "deep network", "published": "published forecast", "season": "the season", "stays": "last state seen"}


def folder() -> Path:
    return N.ISSUES / "network"


def why_not(final: dict) -> str | None:
    """What keeps the rule from coming into force, or None: the network has to win at days 9 to 16 and to need nothing but the index."""
    if (v := final[f"h{COUNTS}"]["verdict"]) != "better":
        return f"in the final test the network was not better for days 9 to 16 ({v})"
    if (use := D.CANDIDATES[final["best"]][2]) != "history":
        return f"the chosen network needs more than the index ({use} inputs), and the background job prepares only the index"
    return None


# ---------------------------------------------------------------- the network on NOAA-20

def chances(n20: dict, lead: int, targets, on: str | None = None) -> np.ndarray:
    """(target, study cell) mean chance of the stored networks; NaN where the study has no normal state."""
    m = D.maps(n20, lead, np.atleast_1d(targets), None, clim=n20["normal"])
    p = D.stored(D.OUT / f"networks_h{lead}.pt", m["x"], m["names"], n20["cells"], on)
    return np.where(np.isfinite(m["climatology"]), p, np.nan)


def side_by_side(n20: dict, lead: int, targets: np.ndarray) -> tuple[dict, np.ndarray, np.ndarray]:
    """The four forecasts of these periods from NOAA-20, row by row: (chances by name, period, study cell). The published one is its history model."""
    r = F.rows(n20, lead, targets, None, need_truth=False, clim=n20["normal"])
    hist = [r["names"].index(c) for c in F.columns(F.HISTORY)]
    p = {"network": chances(n20, lead, targets)[np.searchsorted(targets, r["target"]), r["cell"]],
         "published": D.trees(H.OUT / f"zone_history_model_h{lead}.txt", r["X"][:, hist]), "season": r["climatology"], "stays": r["persistence"]}
    return p, r["target"], r["cell"]


def tally(p: dict, y: np.ndarray) -> dict | None:
    """Share right and Brier score of every forecast on the cells that were seen."""
    ok = np.isfinite(y) & np.all([np.isfinite(v) for v in p.values()], axis=0)
    if not ok.any():
        return None
    return {"cells": int(ok.sum()), **{k: {"right": float(((v[ok] >= 0.5) == (y[ok] == 1)).mean()), "brier": float(((v[ok] - y[ok]) ** 2).mean())} for k, v in p.items()}}


def stand_in(d: dict, n20: dict, lead: int) -> dict:
    """The check of C3.1 for the networks: fed with NOAA-20, truth from Suomi NPP, every target period of the test years. The published history
    model is fed in the same way and scored on the same cells."""
    targets = np.flatnonzero((d["starts"] >= F.TEST_FROM) & (d["starts"] <= N.STUDY_LAST))
    p, t, c = side_by_side(n20, lead, targets)
    y, first, n = d["state"][t, c], int(targets[0]), len(targets)
    ok, W = np.isfinite(y), F.block_weights(n)
    assert all(np.isfinite(v[ok]).all() for v in p.values())
    s = {k: F.period_scores(v[ok], y[ok], t[ok], first, n) for k, v in p.items()}
    versus = {k: F.compare(s["network"], s[k], W) for k in ("published", "season", "stays")}
    return {"cells": int(ok.sum()), "periods": n, "level": {k: F.level(v, W) for k, v in s.items()}, "versus": versus,
            "passes": all(versus[k][m]["lo"] > 0 for k in ("season", "stays") for m in ("brier_skill", "right_gain"))}


def months(n20: dict, lead: int) -> dict:
    """The periods after the study, forecast from the periods before them, against what NOAA-20 then saw. Descriptive, no verdict."""
    first, last = map(pd.Timestamp, MONTHS)
    targets = np.flatnonzero((n20["starts"] >= first) & (n20["ends"] <= last) & np.isfinite(n20["state"]).any(axis=1))
    p, t, c = side_by_side(n20, lead, targets)
    y = n20["state"][t, c]
    by = [{"start": str(n20["starts"][k].date()), "end": str(n20["ends"][k].date()), "score": tally({n: v[t == k] for n, v in p.items()}, y[t == k])} for k in targets]
    return {"periods": len(targets), "all": tally(p, y), "by_period": by}


# ---------------------------------------------------------------- the forecasts

def issue(n20: dict, times: pd.DatetimeIndex, quick: np.ndarray, today: date | None = None) -> Path | None:
    """The network's forecast from the newest period, for the days of the published one, written once. None if its days 9 to 16 have begun, or
    if the series is over. It is computed on the processor, so that it does not depend on what a background job may use."""
    k = int(np.flatnonzero(np.isfinite(n20["state"]).any(axis=1))[-1])
    until, now = n20["ends"][k], datetime.now(timezone.utc)
    out = folder() / f"forecast_from_{until:%Y-%m-%d}.nc"
    if out.exists():
        return out
    if until > pd.Timestamp(N.LAST_ISSUE) or (today or now.date()) >= n20["starts"][k + COUNTS].date():
        return None
    maps = np.full((len(F.LEADS), *n20["cells"].shape), np.nan, np.float32)
    for m, h in zip(maps, F.LEADS):
        m[n20["cells"]] = chances(n20, h, [k + h], on="cpu")[0]
    kind = dict(zip(times, quick))
    used = [t for t in n20["starts"][max(0, k - F.MEMORY):k + 1] if t in kind]
    ds = xr.Dataset({"chance": (("lead", "lat", "lon"), maps, {"long_name": "chance of hospitable water"})},
                    coords={"lead": list(F.LEADS), "lat": n20["grid_lat"], "lon": n20["grid_lon"],
                            "start": ("lead", [n20["starts"][k + h] for h in F.LEADS]), "end": ("lead", [n20["ends"][k + h] for h in F.LEADS])},
                    attrs={"made_at_utc": f"{now:%Y-%m-%d %H:%M}", "data_until": f"{until:%Y-%m-%d}", "satellite": "NOAA-20 VIIRS",
                           "rules": "docs/habitat_preregistration.md, Part C8", "model": "mean of the five networks of the final test, docs/reports/forecast_deep.md",
                           "periods_used": ", ".join(f"{t:%Y-%m-%d} ({'near real time' if kind[t] else 'standard'})" for t in used),
                           "models_sha256": ", ".join(hashlib.sha256((D.OUT / f"networks_h{h}.pt").read_bytes()).hexdigest()[:16] for h in F.LEADS)})
    folder().mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    ds.to_netcdf(tmp, encoding={"chance": {"zlib": True, "complevel": 6}})
    tmp.rename(out)
    return out


def score(n20: dict) -> list[dict]:
    """Every network forecast beside the published one from the same data, on the cells that both speak about and the satellite saw."""
    rows, where = [], {t: i for i, t in enumerate(n20["starts"])}
    for path in sorted(folder().glob("forecast_from_*.nc")):
        if not (N.ISSUES / path.name).exists():
            continue
        with xr.open_dataset(path) as a, xr.open_dataset(N.ISSUES / path.name) as b:
            for j, h in enumerate(a["lead"].values):
                i = list(b["lead"].values).index(h)
                start, end = pd.Timestamp(a["start"].values[j]), pd.Timestamp(a["end"].values[j])
                assert start == pd.Timestamp(b["start"].values[i]), f"{path.name}: the two forecasts are for different days"
                p = {"network": a["chance"].values[j], **{k: b[v].values[i] for k, v in (("published", "chance"), ("season", "season"), ("stays", "stays"))}}
                p = {k: v[n20["cells"]] for k, v in p.items()}
                y = n20["state"][where[start]] if start in where else np.full(int(n20["cells"].sum()), np.nan)
                made = [x.attrs["made_at_utc"] for x in (a, b)]
                rows.append({"file": path.name, "made_at_utc": made[0], "data_until": a.attrs["data_until"], "lead": int(h), "start": str(start.date()), "end": str(end.date()),
                             "before_it_began": max(made)[:10] < str(start.date()), "score": tally(p, y)})
    return rows


def series(rows: list[dict], newest: str) -> dict:
    """The one comparison of C8: days 9 to 16 of every period of C7, counted per cell seen. The verdict waits for the end of the series."""
    starts, _ = H.calendar(*N.SERIES)
    made = {r["start"]: r["score"] for r in rows if r["lead"] == COUNTS and r["before_it_began"]}
    s = {k: np.zeros((len(starts), 3)) for k in WHO}
    for i, t in enumerate(starts):
        if q := made.get(str(t.date())):
            for k, v in s.items():
                v[i] = q["cells"] * np.array([q[k]["brier"], q[k]["right"], 1.0])
    seen = s["network"][:, 2] > 0
    out = {"periods": len(starts), "made": sum(str(t.date()) in made for t in starts), "scored": int(seen.sum()), "over": newest >= N.SERIES[1]}
    if not seen.any():
        return out
    out |= {"right": {k: float(v[:, 1].sum() / v[:, 2].sum()) for k, v in s.items()}, "brier": {k: float(v[:, 0].sum() / v[:, 2].sum()) for k, v in s.items()},
            "lower_brier_in": int((s["network"][seen, 0] < s["published"][seen, 0]).sum())}
    if out["over"]:
        out["versus"] = F.compare(s["network"], s["published"], F.block_weights(len(starts), block=N.SERIES_BLOCK))
        out["verdict"] = D.verdict(out["versus"]["brier_skill"]) if out["scored"] >= N.SERIES_MIN else None
    return out


# ---------------------------------------------------------------- the run and its page

def run(cfg: Config, new: bool = False) -> dict:
    """The check, once; with ``new`` the next forecast; and the scores of all of them. NOAA-20's index has to be there (``picopast forecast-now``)."""
    final = json.loads((D.OUT / "summary.json").read_text())["final"]
    if reason := why_not(final):
        raise SystemExit(f"no second live series (Part C8): {reason}")
    values, times, quick = N.choose(xr.load_dataset(N.OUT / "cells_noaa20.nc"))
    d = N.study(cfg, times[-1])
    n20, path = N.seen_by(d, values, times), N.OUT / CHECK
    if not path.exists():
        path.write_text(json.dumps({"best": final["best"], **{f"h{h}": stand_in(d, n20, h) for h in F.LEADS}, "months": {f"h{h}": months(n20, h) for h in F.LEADS}}, indent=1))
    check = json.loads(path.read_text())
    if new and all(check[f"h{h}"]["passes"] for h in F.LEADS):
        issue(n20, times, quick)
    newest = str(d["ends"][int(d["starts"].get_loc(times[-1]))].date())
    rows = score(n20)
    res = {"newest": newest, "check": check, "series": series(rows, newest), "issues": rows}
    folder().mkdir(parents=True, exist_ok=True)
    (folder() / "scores.json").write_text(json.dumps(res, indent=1))
    return res


def report(res: dict | None = None) -> Path:
    from picopast.habitat_report import num, share

    res = res or json.loads((folder() / "scores.json").read_text())
    C, S = res["check"], res["series"]
    L = ["# The deep network's live forecast beside the published one", "",
         f"Generated {date.today().isoformat()} by `picopast forecast-beside`. Rules: `docs/habitat_preregistration.md`, Part C8, committed before the networks' final test was run.", "",
         f"The {C['best']} won its one test on past years (`forecast_deep.md`). A test on past years can be run only once, so the two meet again on days that had not happened yet: from the same data, "
         "for the same days, both stored on GitHub before days 9 to 16 begin. The published forecast stays the forecast of this project (`forecast_now.md`).", "",
         "## Can NOAA-20 feed the networks?", "",
         "They learned from Suomi NPP, which was switched off in November 2026. So they were fed with NOAA-20's index for every period from January 2020 to September 2026, with Suomi NPP as the truth. "
         "The published history model was fed in the same way.", "",
         "| Days ahead | Forecast | Cells right | Brier score | Network's Brier skill over it |", "| --- | --- | --- | --- | --- |"]
    for h in F.LEADS:
        c = C[f"h{h}"]
        for k, name in WHO.items():
            over = "" if k == "network" else num(c["versus"][k]["brier_skill"], 3)
            L.append(f"| {'1 to 8' if h == 1 else '9 to 16'} | {name} | {share(c['level'][k]['right'], 1)} | {c['level'][k]['brier']['estimate']:.4f} | {over} |")
    ok = all(C[f"h{h}"]["passes"] for h in F.LEADS)
    L += ["", f"{'**It can.** The networks beat the season and the last state seen on both scores, at both leads' if ok else '**It cannot**, so there is no second series'}. "
          f"{C['h1']['cells']:,} and {C['h2']['cells']:,} cells in {C['h1']['periods']} periods; intervals from 2,000 redraws of blocks of eight periods.", "",
          "## The months after the study", "",
          f"No network has seen the {C['months']['h1']['periods']} periods from {MONTHS[0]} to {MONTHS[1]}. They were forecast afterwards from the periods before them, and NOAA-20 is also the truth. No verdict: they are few.", "",
          "| Days ahead | Cells | Right: network | published | season | last state seen | Brier: network | published | season | Lower Brier score than the published model |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for h in F.LEADS:
        m = C["months"][f"h{h}"]
        a, by = m["all"], [r["score"] for r in m["by_period"] if r["score"]]
        L.append(f"| {'1 to 8' if h == 1 else '9 to 16'} | {a['cells']:,} | " + " | ".join([*(f"{100 * a[k]['right']:.1f}%" for k in WHO), *(f"{a[k]['brier']:.4f}" for k in ("network", "published", "season"))])
                 + f" | in {sum(r['network']['brier'] < r['published']['brier'] for r in by)} of {len(by)} periods |")
    L += ["", "## The forecasts", ""]
    if not res["issues"]:
        L += ["None yet.", ""]
    else:
        L += ["| Days | Days ahead | Written (UTC) | Before they began? | Network right | Published right | Season right | Brier: network | Brier: published |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in sorted(res["issues"], key=lambda r: (r["start"], r["lead"])):
            q = r["score"]
            cells = [f"{100 * q[k]['right']:.1f}%" for k in ("network", "published", "season")] + [f"{q[k]['brier']:.4f}" for k in ("network", "published")] if q else ["not seen yet", *[""] * 4]
            L.append(f"| {r['start']} to {r['end']} | {'1 to 8' if r['lead'] == 1 else '9 to 16'} | {r['made_at_utc']} | {'yes' if r['before_it_began'] else 'no'} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## The one comparison", "", f"Days 9 to 16 of {S['periods']} periods, {N.SERIES[0]} to {N.SERIES[1]}. Stored so far: {S['made']}; seen by the satellite: {S['scored']}."]
    if S["scored"]:
        L += ["", f"So far the network called {100 * S['right']['network']:.1f}% of the cells right, the published forecast {100 * S['right']['published']:.1f}% and the season {100 * S['right']['season']:.1f}%. "
              f"Brier scores: {S['brier']['network']:.4f} and {S['brier']['published']:.4f}. The network had the lower one in {S['lower_brier_in']} of {S['scored']} periods."]
    if S["over"]:
        v = S.get("versus")
        L += ["", f"**Result: {S['verdict'] or 'no verdict, because fewer than ' + str(N.SERIES_MIN) + ' periods were scored'}.** Brier skill over the published forecast {num(v['brier_skill'], 3)}." if v else "**No forecast could be scored.**"]
    else:
        L += ["", f"There is no verdict before the last of these days has been seen, and none with fewer than {N.SERIES_MIN} scored periods."]
    PAGE.write_text("\n".join(L) + "\n")
    return PAGE
