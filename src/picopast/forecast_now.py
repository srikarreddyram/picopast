"""A forecast of hospitable water for days that have not happened yet, from NOAA-20.

Rules: ``docs/habitat_preregistration.md``, Part C (committed 2026-12-28 before any number here was computed). Suomi NPP,
the satellite of the record, was switched off on 2 November 2026; its sister NOAA-20 stands in, on Suomi NPP's scale. The
models are the published history models of Part B. Nothing is trained on the forecast's own years.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import habitat_forecast as F
from picopast import stress
from picopast.config import Config

SENSOR = "noaa20"
PRODUCTS = ("viirs_noaa20_rrs", "viirs_noaa20_par", "viirs_noaa20_rrs_nrt", "viirs_noaa20_par_nrt")
STUDY_LAST = pd.Timestamp(H.LAST)            # the record's last period, 22 to 29 September 2026
AFTER = "2026-09-30"                         # the first day after the study
SAME_CALL = 0.95
LAST_ISSUE = "2027-05-24"                    # C7: no forecast is made from data after this day
SERIES = ("2027-01-01", "2027-06-09")        # the days that the comparison at the end is about: 20 periods
SERIES_BLOCK, SERIES_MIN = 4, 12             # periods per block, and how many have to be scored for a verdict
OUT = H.OUT / "now"
ISSUES = Path("results/forecasts")


# ---------------------------------------------------------------- the index from NOAA-20

def fetch(cfg: Config, until: str | None = None) -> int:
    """Download what NASA has published since the study: standard and near-real-time files, our box only."""
    from picopast.ingest import earthdata

    until = until or f"{datetime.now(timezone.utc):%Y-%m-%d}"
    return sum(len(earthdata.fetch(cfg, p, AFTER, until, "8D")) for p in PRODUCTS)


def index_maps(cfg: Config) -> xr.Dataset:
    """(item, lat, lon) index on 0.25 degree cells for every NOAA-20 period on disk and kind of file. Only new ones are made."""
    from picopast import climate
    from picopast import reconstruct as R
    from picopast.climate_maps import CELL, coarsen

    out = OUT / "cells_noaa20.nc"
    have = xr.load_dataset(out) if out.exists() else None
    done = set() if have is None else set(zip(pd.DatetimeIndex(have["time"].values), have["nrt"].values.astype(bool)))
    todo = [(p.start, p.end, nrt) for nrt in (False, True) for p in R.viirs_periods(cfg, SENSOR, nrt).itertuples()
            if (p.start, nrt) not in done]
    if not todo:
        return have
    estimate, _, _ = climate.sst_free_model(cfg, SENSOR)
    d = pd.read_parquet(cfg.path("interim") / "reconstruct" / "training_snpp_operational.parquet", columns=["peuk"])["peuk"].dropna()
    mean, sd = float(d.mean()), float(d.std())                                   # Suomi NPP's scale
    lat, lon, offshore = R._grid_and_offshore(cfg)
    lat2, lon2 = np.meshgrid(lat, lon, indexing="ij")
    sea = np.isfinite(R.Oisst(cfg, lat, lon).mean(STUDY_LAST, STUDY_LAST + pd.Timedelta(days=7)))   # OISST only marks the sea
    order = np.argsort(lat.reshape(-1, CELL).mean(1))
    maps = []
    for start, end, nrt in todo:
        v = R.load_viirs(cfg, SENSOR, start, nrt)
        ok = R._inputs_valid(v, np.where(sea, 0.0, np.nan)) & offshore
        z = estimate(v, ok, lat2, lon2, start + (end - start) / 2, mean, sd)
        maps.append(coarsen(z, np.isfinite(z))[order])
    new = xr.Dataset({"peuk": (("item", "lat", "lon"), np.stack(maps))},
                     coords={"time": ("item", [t[0] for t in todo]), "nrt": ("item", [int(t[2]) for t in todo]),
                             "lat": np.round(lat.reshape(-1, CELL).mean(1)[order], 4), "lon": np.round(lon.reshape(-1, CELL).mean(1), 4)})
    both = new if have is None else xr.concat([have, new], "item")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    both.to_netcdf(tmp, encoding={"peuk": {"zlib": True, "complevel": 4}})
    tmp.rename(out)
    return both


def choose(maps: xr.Dataset, nrt: bool | None = None) -> tuple[np.ndarray, pd.DatetimeIndex, np.ndarray]:
    """(values, times, near-real-time flag), one map per period: the standard file where there is one, else the quick one.
    With `nrt` given, only that kind of file."""
    t, q = pd.DatetimeIndex(maps["time"].values), maps["nrt"].values.astype(bool)
    if nrt is None:
        standard = set(t[~q])
        keep = np.array([not b or a not in standard for a, b in zip(t, q)])
    else:
        keep = q == nrt
    i = np.flatnonzero(keep)
    i = i[np.argsort(t[i])]
    return maps["peuk"].values[i], t[i], q[i]


# ---------------------------------------------------------------- the study's normal state, and NOAA-20 on it

def study(cfg: Config, newest: pd.Timestamp) -> dict:
    """Suomi NPP's record on the study cells, with thresholds and normal state of 2012-2019, on a calendar that runs two
    periods past the newest NOAA-20 period."""
    starts, ends = H.calendar(last=str((newest + pd.Timedelta(days=17)).date()))
    k = int(starts.get_loc(newest))
    starts, ends = starts[:k + 3], ends[:k + 3]
    values, lat, lon = H.load_record(cfg, "peuk_nosst", starts)
    cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), H.primary_points(cfg))
    base = H.baseline_mask(starts)
    thr = H.thresholds(values, cells, lon, base)
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    t = np.where(H.sea_of(lo[cells]) == H.SEAS[0], thr[H.SEAS[0]], thr[H.SEAS[1]])
    x = values[:, cells]
    blank = np.broadcast_to(np.float32(np.nan), x.shape)       # the history model never looks at these
    d = {"starts": starts, "ends": ends, "base": base, "cells": cells, "lat": la[cells], "lon": lo[cells], "grid_lat": lat,
         "grid_lon": lon, "threshold": t, "thresholds": thr, "index": x, "state": state(x, t),
         **{n: blank for n in ("sst", "hw", "mld", "t100", "sss", "wind150", "wind300", "since")}}
    slot = stress.slots(starts)
    none = np.broadcast_to(np.float32(np.nan), (46, x.shape[1]))
    d["normal"] = {n: stress.climatology(d[n], slot, base, H.MIN_CLIM) for n in ("index", "state")} | {
        n: none for n in ("sst", "mld", "t100", "sss")}
    return d


def state(x: np.ndarray, threshold: np.ndarray) -> np.ndarray:
    return np.where(np.isfinite(x), (x > threshold).astype(np.float32), np.nan).astype(np.float32)


def seen_by(d: dict, values: np.ndarray, times: pd.DatetimeIndex) -> dict:
    """The study with NOAA-20's index in place of Suomi NPP's; thresholds and normal state stay."""
    x = H.on_calendar(values, times, d["starts"])[:, d["cells"]]
    return d | {"index": x, "state": state(x, d["threshold"])}


def model(lead: int):
    import lightgbm as lgb

    return lgb.Booster(model_file=str(H.OUT / f"zone_history_model_h{lead}.txt"))


def forecast(d: dict, lead: int, targets) -> dict:
    """Probability, season and persistence for every study cell of the target periods."""
    r = F.rows(d, lead, np.atleast_1d(targets), None, need_truth=False, clim=d["normal"])
    hist = [r["names"].index(c) for c in F.columns(F.HISTORY)]
    return {"p": model(lead).predict(r["X"][:, hist]), "season": r["climatology"], "stays": r["persistence"], "target": r["target"],
            "cell": r["cell"]}


# ---------------------------------------------------------------- the two checks and the months after the study

def stand_in(d: dict, n20: dict, lead: int) -> dict:
    """C3.1: recent state from NOAA-20, truth from Suomi NPP, all target periods of the test years."""
    targets = np.flatnonzero((d["starts"] >= F.TEST_FROM) & (d["starts"] <= STUDY_LAST))
    a, b = forecast(n20, lead, targets), forecast(d, lead, targets)
    y = d["state"][a["target"], a["cell"]]
    ok, first, n = np.isfinite(y), int(targets[0]), len(targets)
    W = F.block_weights(n)
    s = {k: F.period_scores(v[ok], y[ok], a["target"][ok], first, n) for k, v in
         {"NOAA-20": a["p"], "Suomi NPP": b["p"], "season": a["season"], "persistence": a["stays"]}.items()}
    versus = {k: F.compare(s["NOAA-20"], s[k], W) for k in ("season", "persistence", "Suomi NPP")}
    return {"cells": int(ok.sum()), "periods": n, "level": {k: F.level(v, W) for k, v in s.items()}, "versus": versus,
            "passes": all(versus[k][m]["lo"] > 0 for k in ("season", "persistence") for m in ("brier_skill", "right_gain"))}


def quick_files(d: dict, maps: xr.Dataset) -> dict:
    """C3.2: the same periods from the standard and the near-real-time files: how often do cells get the same call?"""
    a, b = (seen_by(d, *choose(maps, kind)[:2]) for kind in (False, True))
    both = np.isfinite(a["state"]) & np.isfinite(b["state"])
    k = np.flatnonzero(both.any(axis=1))
    same = float((a["state"][both] == b["state"][both]).mean()) if len(k) else float("nan")
    return {"periods": len(k), "cells": int(both.sum()), "same_call": same, "enough": bool(same >= SAME_CALL),
            "difference": float(np.mean(b["index"][both] - a["index"][both])) if len(k) else float("nan"),
            "from": str(d["starts"][k[0]].date()) if len(k) else None, "to": str(d["ends"][k[-1]].date()) if len(k) else None}


def tally(f: dict, y: np.ndarray) -> dict:
    """Share right and Brier score of the forecast, the season and persistence on the cells that were seen."""
    ok = np.isfinite(y)
    out = {"cells": int(ok.sum())}
    for k in ("p", "season", "stays"):
        v = f[k][ok]
        out[k] = {"right": float(((v >= 0.5) == (y[ok] == 1)).mean()), "brier": float(((v - y[ok]) ** 2).mean())} if ok.any() else None
    return out


def after_study(n20: dict, lead: int) -> dict:
    """C4: every period since the study, forecast from the periods before it, against what NOAA-20 then saw."""
    seen = np.isfinite(n20["state"]).any(axis=1)
    targets = np.flatnonzero((n20["starts"] > STUDY_LAST) & seen)
    f = forecast(n20, lead, targets)
    y = n20["state"][f["target"], f["cell"]]
    by = []
    for t in targets:
        m = f["target"] == t
        by.append({"start": str(n20["starts"][t].date()), "end": str(n20["ends"][t].date()),
                   **tally({k: f[k][m] for k in ("p", "season", "stays")}, y[m])})
    return {"periods": len(targets), "all": tally(f, y), "by_period": by}


# ---------------------------------------------------------------- the forecasts

def _on_grid(d: dict, f: dict, name: str) -> np.ndarray:
    iy, ix = np.nonzero(d["cells"])
    g = np.full(d["cells"].shape, np.nan, np.float32)
    g[iy[f["cell"]], ix[f["cell"]]] = f[name]
    return g


def issue(cfg: Config, n20: dict, kind: np.ndarray, times: pd.DatetimeIndex, leads: list[int]) -> Path | None:
    """C5: the forecast from the newest period, written once. An issue that exists is never written again, and the series has an end (C7)."""
    k = int(np.flatnonzero(np.isfinite(n20["state"]).any(axis=1))[-1])
    until = n20["ends"][k]
    out = ISSUES / f"forecast_from_{until:%Y-%m-%d}.nc"
    if out.exists():
        return out
    if until > pd.Timestamp(LAST_ISSUE):
        return None
    fields = {n: [] for n in ("p", "season", "stays")}
    for h in leads:
        f = forecast(n20, h, [k + h])
        for n in fields:
            fields[n].append(_on_grid(n20, f, n))
    used = [t for t in n20["starts"][max(0, k - F.MEMORY):k + 1] if t in times]
    quick = dict(zip(times, kind))
    ds = xr.Dataset({"chance": (("lead", "lat", "lon"), np.stack(fields["p"]), {"long_name": "chance of hospitable water"}),
                     "season": (("lead", "lat", "lon"), np.stack(fields["season"]), {"long_name": "share of 2012-2019 that was hospitable"}),
                     "stays": (("lead", "lat", "lon"), np.stack(fields["stays"]), {"long_name": "last state seen"})},
                    coords={"lead": leads, "lat": n20["grid_lat"], "lon": n20["grid_lon"],
                            "start": ("lead", [n20["starts"][k + h] for h in leads]), "end": ("lead", [n20["ends"][k + h] for h in leads])},
                    attrs={"made_at_utc": f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M}", "data_until": f"{until:%Y-%m-%d}",
                           "satellite": "NOAA-20 VIIRS", "rules": "docs/habitat_preregistration.md, Part C",
                           "periods_used": ", ".join(f"{t:%Y-%m-%d} ({'near real time' if quick[t] else 'standard'})" for t in used),
                           "models_sha256": ", ".join(hashlib.sha256((H.OUT / f"zone_history_model_h{h}.txt").read_bytes()).hexdigest()[:16]
                                                      for h in leads)})
    ISSUES.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    ds.to_netcdf(tmp, encoding={v: {"zlib": True, "complevel": 6} for v in ds.data_vars})
    tmp.rename(out)
    return out


def score_issues(n20: dict) -> list[dict]:
    """Every issue with its lead periods; scored where the satellite has seen the days since."""
    rows = []
    where = {t: i for i, t in enumerate(n20["starts"])}
    for path in sorted(ISSUES.glob("forecast_from_*.nc")):
        with xr.open_dataset(path) as ds:
            for j, h in enumerate(ds["lead"].values):
                start, end = pd.Timestamp(ds["start"].values[j]), pd.Timestamp(ds["end"].values[j])
                row = {"file": path.name, "made_at_utc": ds.attrs["made_at_utc"], "data_until": ds.attrs["data_until"], "lead": int(h),
                       "start": str(start.date()), "end": str(end.date()), "before_it_began": ds.attrs["made_at_utc"][:10] < str(start.date())}
                f = {n: ds[v].values[j][n20["cells"]] for n, v in (("p", "chance"), ("season", "season"), ("stays", "stays"))}
                for s in H.SEAS:                    # the mean chance is the share of water expected to be hospitable, like the normal share
                    m = (H.sea_of(n20["lon"]) == s) & np.isfinite(f["p"]) & np.isfinite(f["season"])
                    for name, v in (("expected", f["p"]), ("called", f["p"] >= 0.5), ("normal", f["season"])):
                        row.setdefault(name, {})[s] = float(np.average(v[m], weights=np.cos(np.radians(n20["lat"][m]))))      # by area
                k = where.get(start)
                y = n20["state"][k] if k is not None else np.full(f["p"].shape, np.nan)
                y = np.where(np.isfinite(f["p"]), y, np.nan)
                row["score"] = tally(f, y) if np.isfinite(y).any() else None
                rows.append(row)
    return rows


def keep_seen(n20: dict, rows: list[dict]) -> Path | None:
    """What the satellite saw on the days of every scored forecast, so that anybody can lay the two maps side by side. It follows NASA's newest
    file for these days, as the scores do; the forecasts themselves never change."""
    spans = sorted({(r["start"], r["end"]) for r in rows if r["score"]})
    if not spans:
        return None
    maps = np.full((len(spans), *n20["cells"].shape), -1, np.int8)
    for m, (start, _) in zip(maps, spans):
        y = n20["state"][n20["starts"].get_loc(pd.Timestamp(start))]
        m[n20["cells"]] = np.where(np.isfinite(y), y, -1)
    ds = xr.Dataset({"hospitable": (("time", "lat", "lon"), maps, {"long_name": "1: the index is above the 2012-2019 median of its sea; 0: it is not; -1: not seen, or not studied"})},
                    coords={"lat": n20["grid_lat"], "lon": n20["grid_lon"], "start": ("time", pd.to_datetime([a for a, _ in spans])), "end": ("time", pd.to_datetime([b for _, b in spans]))},
                    attrs={"satellite": "NOAA-20 VIIRS", "rules": "docs/habitat_preregistration.md, Part C"})
    out = ISSUES / "seen.nc"
    tmp = out.with_suffix(".part")
    ds.to_netcdf(tmp, encoding={"hospitable": {"zlib": True, "complevel": 6}})
    tmp.rename(out)
    return out


def series(rows: list[dict], newest: str) -> dict:
    """C7: the forecasts for days 9 to 16 that were written down before their days, against the season and persistence. Everything is counted
    per cell seen, so the tallies of the periods are all that is needed. The verdict waits for the last period of the series."""
    starts, _ = H.calendar(*SERIES)
    made = {r["start"]: r["score"] for r in rows if r["lead"] == 2 and r["before_it_began"]}
    s = {k: np.zeros((len(starts), 3)) for k in ("p", "season", "stays")}
    for i, t in enumerate(starts):
        if q := made.get(str(t.date())):
            for k, v in s.items():
                v[i] = q["cells"] * np.array([q[k]["brier"], q[k]["right"], 1.0])
    seen = s["p"][:, 2] > 0
    out = {"periods": len(starts), "made": sum(str(t.date()) in made for t in starts), "scored": int(seen.sum()), "over": newest >= SERIES[1]}
    if not seen.any():
        return out
    out |= {"right": {k: float(v[:, 1].sum() / v[:, 2].sum()) for k, v in s.items()}, "brier": {k: float(v[:, 0].sum() / v[:, 2].sum()) for k, v in s.items()},
            "more_right_than_the_season_in": int((s["p"][seen, 1] > s["season"][seen, 1]).sum())}
    if out["over"]:
        W = F.block_weights(len(starts), block=SERIES_BLOCK)
        out["versus"] = {k: F.compare(s["p"], s[k], W) for k in ("season", "stays")}
        out["holds"] = all(x["lo"] > 0 for x in out["versus"]["season"].values()) if out["scored"] >= SERIES_MIN else None
    return out


def publish(res: dict) -> Path:
    """The scores beside the forecasts, small enough for git: what the app shows, and all that a reader without our data needs."""
    def right(x):
        return {k: x[k] for k in ("estimate", "lo", "hi")}
    leads = {}
    for h in F.LEADS:
        S, A = res["stand_in"][f"h{h}"], res["after"][f"h{h}"]
        leads[str(h)] = {"tested": {"periods": S["periods"], "right": right(S["level"]["NOAA-20"]["right"]), "season": right(S["level"]["season"]["right"])},
                         "after_study": {"from": A["by_period"][0]["start"], "to": A["by_period"][-1]["end"], "periods": A["periods"],
                                         "right": A["all"]["p"]["right"], "season": A["all"]["season"]["right"],
                                         "by_period": [{"start": r["start"], "end": r["end"], "right": r["p"]["right"], "season": r["season"]["right"]}
                                                       for r in A["by_period"]]}}
    out = ISSUES / "scores.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"source": "real", "leads": leads, "series": res["series"], "issues": res["issues"]}, indent=1))
    return out


# ---------------------------------------------------------------- the run

def run(cfg: Config, new: bool = False) -> dict:
    """Both checks, the months after the study, and the scores of every issue. With ``new`` first the next issue, if there is new data: that is
    the background job's part, so that two copies of the project never write down two forecasts for the same days."""
    maps = index_maps(cfg)
    values, times, quick = choose(maps)
    d = study(cfg, times[-1])
    n20 = seen_by(d, values, times)
    first = np.flatnonzero(d["starts"] >= F.TEST_FROM)[0] - F.MEMORY - 2
    checks = OUT / "stand_in.json"
    if checks.exists():
        C = json.loads(checks.read_text())
    else:
        C = {f"h{h}": stand_in(d, n20, h) for h in F.LEADS}
        checks.write_text(json.dumps(C, indent=1))
    res = {"newest": str(d["ends"][int(d["starts"].get_loc(times[-1]))].date()), "stand_in": C, "quick_files": quick_files(d, maps),
           "after": {f"h{h}": after_study(n20, h) for h in F.LEADS}, "thresholds": d["thresholds"],
           "missing_periods": [str(t.date()) for t in d["starts"][first:-2] if t not in set(times)]}
    passed = [h for h in F.LEADS if C[f"h{h}"]["passes"]]
    if passed and new:
        issue(cfg, n20, quick, times, passed)
    res["issues"] = score_issues(n20)
    keep_seen(n20, res["issues"])
    res["series"] = series(res["issues"], res["newest"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "forecast_now.json").write_text(json.dumps(res, indent=1))
    publish(res)
    return res
