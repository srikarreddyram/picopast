"""Other teams' maps beside ours: Copernicus' plankton groups at the ship stations, and NOAA's heatwaves in the story's tests.

Rules: ``docs/accuracy_preregistration.md``, Parts J and K (committed 2026-12-28 before either was put beside our index).

* Part J: at the stations of every ship check, does our index rank the cells better than the chlorophyll of green algae (GREEN) or
  of all cells below 2 micrometres (PICO) in the Copernicus Marine Service's daily maps?
* Part K: NOAA Coral Reef Watch's heatwave maps come from another temperature product, another code and an older normal. How well do
  our heatwave flags agree with them, and do the story's four tests hold with theirs in place of ours?

    picopast other-products --fetch
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config
from picopast.confusion import N_BOOT, SEED, Matrix, draws, scores
from picopast.insitu import new_counts as N

OUT = Path("data/interim/accuracy/other_products")
SHIPS = Path("data/interim/accuracy")
COUNT = N.CELLS["peuk"]
SHORT_RUNS = 0.05                # above this share of hot runs under five days, the files leave out the five-day rule
GROUPS = ("GREEN", "PICO")
EDGE = 0.15                      # degrees around the stations, for their 3 x 3 pixels
FIRST_DAY, LAST_DAY = "2011-11-01", "2026-11-14"      # the days of our own heatwave flags, from two months before the record


# ---------------------------------------------------------------- Part J: the stations and the days our value came from

def week(start) -> tuple[pd.Timestamp, pd.Timestamp]:
    """First and last day of the 8-day period that starts on ``start``."""
    s = pd.Timestamp(start)
    return s, min(s + pd.Timedelta(days=7), pd.Timestamp(s.year, 12, 31))


def used_period(s: pd.DataFrame) -> pd.Series:
    """Start of the 8-day period each station's satellite value was read from (0 its own, 1 the one before, 2 the one after)."""
    from picopast.check_e import beside

    return pd.Series([beside(pd.Timestamp(d))[int(k)] for d, k in zip(s["date"], s["period"])], index=s.index)


def i09n_period(cfg: Config, s: pd.DataFrame) -> pd.Series:
    """The same for I09N, whose table does not name the period: the first of the three in which the record has a value."""
    from picopast.check_e import beside, period_start
    from picopast.matchup import match
    from picopast.ship_checks import Fields

    f, m, got = Fields(cfg), cfg["matchup"], pd.Series(pd.NaT, index=s.index)
    for i, r in s.iterrows():
        for p in beside(period_start(r["time_utc"])):
            v = f.load("index", p)
            if v is not None and match(s.loc[[i]].assign(time_utc=p), f.frame([v], [p]), m["window_px"], m["min_valid_px"], (0,))["sat_value"].notna().all():
                got[i] = p
                break
    return got


def station_sets(cfg: Config) -> dict[str, dict]:
    """The stations of each ship check with our value already found there: ``table`` (cruise, lat, lon, count, ours, periods) and
    the unit that is redrawn."""
    def ready(d: pd.DataFrame, ours: str, periods) -> pd.DataFrame:
        d = d.assign(ours=d[ours], count=d[COUNT], periods=periods)
        return d.loc[np.isfinite(d["ours"]) & d["count"].notna() & d["periods"].notna(), ["cruise", "time_utc", "lat", "lon", "count", "ours", "periods"]].reset_index(drop=True)

    out = {}
    for name, file in (("Our two seas, 2015–2019 (four cruises)", "matchups_2015_2019.csv"), ("Arabian Sea, 2021 (SK374)", "matchups_indian_cruises.csv")):
        d = pd.read_csv(SHIPS / file, parse_dates=["time_utc"])
        d = d[d["cruise"] == N.SK374].reset_index(drop=True) if "indian" in file else d
        mean = d["cruise"].isin(N.WINDOWS)                       # a cruise mean; I09N has the week of each station
        periods = pd.Series(np.where(mean, "mean", None), index=d.index, dtype=object)
        if (~mean).any():
            periods[~mean] = [f"{p:%Y-%m-%d}" if pd.notna(p) else None for p in i09n_period(cfg, d[~mean])]
        d = ready(d, "index", periods)
        out[name] = {"table": d, "run": np.arange(len(d))}       # single stations are redrawn, as in Parts A3 and A4
    old = SHIPS / "early_years" / "matchups_old_counts.csv"
    if old.exists():
        d = pd.read_csv(old, parse_dates=["time_utc", "date"])
        d = ready(d, "peuk", [f"{p:%Y-%m-%d}" for p in used_period(d)])
        out["Our two seas, 2000–2005 (own week)"] = {"table": d, "run": None}
    for name, file, single in (("South China Sea, 2006–2012", "matchups_south_china_sea.csv", False), ("Tara Pacific, 2016–2018", "matchups_tara_pacific.csv", True)):
        d = pd.read_csv(SHIPS / file, parse_dates=["time_utc", "date"]).sort_values("time_utc", kind="stable") if single else pd.read_csv(SHIPS / file, parse_dates=["time_utc", "date"])
        out[name] = {"table": ready(d, "peuk", [f"{p:%Y-%m-%d}" for p in used_period(d)]), "run": None}
    return out


def periods_of_cruise(cruise: str) -> pd.DatetimeIndex:
    from picopast.ship_checks import periods_of

    return periods_of(H.calendar("1997-08-29", H.LAST)[0], *N.WINDOWS[cruise])


def windows(sets: dict) -> list[dict]:
    """The boxes and days to read: one per cruise mean, one per 8-day period and cluster of stations."""
    out = {}
    for check in sets.values():
        for (cruise, p), z in check["table"].groupby(["cruise", "periods"]):
            days = days_of(cruise, p)[0], week(days_of(cruise, p)[-1])[1]
            wide = z["lat"].max() - z["lat"].min() > 25 or z["lon"].max() - z["lon"].min() > 25
            for _, q in (z.groupby(np.arange(len(z))) if wide else [(0, z)]):
                name = f"{pd.Timestamp(days[0]):%Y%m%d}_{pd.Timestamp(days[1]):%Y%m%d}_{q['lat'].min():.2f}_{q['lon'].min():.2f}_{q['lat'].max():.2f}_{q['lon'].max():.2f}"
                out[name] = {"name": name, "start": f"{pd.Timestamp(days[0]):%Y-%m-%d}", "end": f"{pd.Timestamp(days[1]):%Y-%m-%d}",
                             "lat_min": float(q["lat"].min() - EDGE), "lat_max": float(q["lat"].max() + EDGE),
                             "lon_min": float(q["lon"].min() - EDGE), "lon_max": float(q["lon"].max() + EDGE)}
    return list(out.values())


def folder(cfg: Config) -> Path:
    return cfg.path("raw") / "copernicus" / "groups"


def weekly(ds: xr.Dataset, group: str, starts) -> np.ndarray:
    """log10 of the mean of the daily values in each 8-day period, (period, lat, lon)."""
    day, out = pd.DatetimeIndex(ds["time"].values), []
    for p in starts:
        a, b = week(p)
        v = ds[group].values[(day >= a) & (day <= b)]
        n = np.isfinite(v).sum(axis=0) if len(v) else np.zeros(ds[group].shape[1:], int)
        with np.errstate(invalid="ignore", divide="ignore"):
            out.append(np.where(n > 0, np.log10(np.nansum(v, axis=0) / np.maximum(n, 1)), np.nan) if len(v) else np.full(ds[group].shape[1:], np.nan))
    return np.stack(out)


def theirs(cfg: Config, d: pd.DataFrame) -> pd.DataFrame:
    """GREEN and PICO beside each station: the same weeks and the same 3 x 3 median as our value."""
    from picopast.matchup import match

    m, d = cfg["matchup"], d.assign(**{g: np.nan for g in GROUPS})
    for w in windows({"": {"table": d}}):
        f = folder(cfg) / f"{w['name']}.nc"
        if not f.exists():
            continue
        with xr.open_dataset(f) as ds:
            ds = ds.load().rename(latitude="lat", longitude="lon").sortby("lat", ascending=False)
        for (cruise, p), z in d.groupby(["cruise", "periods"]):
            starts = days_of(cruise, p)
            if f"{starts[0]:%Y-%m-%d}" != w["start"] or f"{week(starts[-1])[1]:%Y-%m-%d}" != w["end"]:
                continue
            here = z.index[z["lat"].between(w["lat_min"], w["lat_max"]) & z["lon"].between(w["lon_min"], w["lon_max"])]
            if here.empty:
                continue
            for g in GROUPS:
                v = weekly(ds, g, starts)
                n = np.isfinite(v).sum(axis=0)
                a = np.where(n >= (2 if p == "mean" else 1), np.nansum(v, axis=0) / np.maximum(n, 1), np.nan)
                field = xr.DataArray(a[None].astype(np.float32), dims=("time", "lat", "lon"), coords={"time": [pd.Timestamp("2000-01-01")], "lat": ds["lat"].values, "lon": ds["lon"].values})
                got = match(d.loc[here, ["lat", "lon"]].assign(time_utc=pd.Timestamp("2000-01-01")), field, m["window_px"], m["min_valid_px"], (0,))["sat_value"].to_numpy()
                d.loc[here, g] = np.where(np.isfinite(got), got, d.loc[here, g])
    return d


def side_by_side(d: pd.DataFrame, run: np.ndarray | None, n_boot: int = N_BOOT, names: tuple = ("ours", *GROUPS)) -> dict:
    """Spearman's rho inside cruises for every estimate in ``names`` on the shared stations, and the first minus each other. The
    same stations are redrawn for all: single stations or runs of ten, inside their own cruise."""
    from picopast.scs_check import runs_of
    from picopast.ship_checks import _centred

    ok = np.isfinite(d[list(names)]).all(axis=1).to_numpy()
    run = runs_of(d["cruise"].to_numpy())[ok] if run is None else np.asarray(run)[ok]
    q = d[ok].reset_index(drop=True)
    if len(q) < 10:
        return {"n": len(q)}
    y, xs, cruise = q["count"].to_numpy(float), [q[c].to_numpy(float) for c in names], q["cruise"].to_numpy()
    members = [[np.flatnonzero(run == r) for r in np.unique(run[cruise == c])] for c in pd.unique(cruise)]

    def rhos(rows) -> list[float]:
        b, out = np.concatenate([_centred(y[r]) for r in rows]), []
        for x in xs:
            a = np.concatenate([_centred(x[r]) for r in rows])
            out.append(float(a @ b / np.sqrt((a @ a) * (b @ b))) if a @ a > 0 and b @ b > 0 else np.nan)
        return out

    rng = np.random.default_rng(SEED)
    T = np.array([rhos([np.concatenate(m) for m in members])]
                 + [rhos([np.concatenate([m[i] for i in rng.integers(0, len(m), len(m))]) for m in members]) for _ in range(n_boot)])
    res = {"n": len(q), "stations": len(d), "cruises": len(members), **{k: C.summary(T[:, i]) for i, k in enumerate(names)},
           "minus": {g: C.summary(T[:, 0] - T[:, i + 1]) for i, g in enumerate(names[1:])}}
    lo, hi = zip(*[(v["lo"], v["hi"]) for v in res["minus"].values()])
    return res | {"reading": "better" if min(lo) > 0 else "worse" if min(hi) < 0 else "no clear difference"}


def days_of(cruise: str, periods: str) -> pd.DatetimeIndex:
    """The first day of every 8-day period behind a station's value."""
    return periods_of_cruise(cruise) if periods == "mean" else pd.DatetimeIndex([periods])


def why_east(cfg: Config, d: pd.DataFrame) -> dict:
    """Post hoc: do sea temperature, an index learned from more satellites (OC-CCI) or plain chlorophyll rank the stations of
    2015-2019, as Copernicus' maps do?"""
    from picopast import reconstruct as R
    from picopast.early_years import look, train
    from picopast.matchup import match

    with xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc") as ds:
        sst, day, la, lo = ds["sst"].values, pd.DatetimeIndex(ds["time"].values), ds["lat"].values, ds["lon"].values
    lat, lon, offshore = R._grid_and_offshore(cfg)
    near = np.zeros_like(offshore)
    for r in d.itertuples():                                     # only the pixels around the stations are worked out
        near |= (np.abs(lat - r.lat) < EDGE)[:, None] & (np.abs(lon - r.lon) < EDGE)[None, :]
    booster, m = train(cfg)["model"], cfg["matchup"]
    d = d.assign(temperature=np.nan, merged=np.nan)
    for (cruise, p), z in d.groupby(["cruise", "periods"]):
        starts, maps = days_of(cruise, p), []
        k = (day >= starts[0]) & (day <= week(starts[-1])[1])
        for i in z.index:
            box = sst[k][:, np.abs(la - d.at[i, "lat"]) < 0.38][:, :, np.abs(lo - d.at[i, "lon"]) < 0.38]
            d.loc[i, "temperature"] = float(np.nanmean(box)) if np.isfinite(box).any() else np.nan
        for a in starts:
            seen, v = look(cfg, a, week(a)[1], offshore & near, lat, lon), np.full(offshore.shape, np.nan, np.float32)
            if seen is not None and len(seen[1]):
                v[seen[0]] = booster.predict(seen[1], num_threads=4)
            maps.append(v)
        n = np.isfinite(maps).sum(axis=0)
        mean = np.where(n >= (2 if p == "mean" else 1), np.nansum(maps, axis=0) / np.maximum(n, 1), np.nan)
        field = xr.DataArray(mean[None].astype(np.float32), dims=("time", "lat", "lon"), coords={"time": [pd.Timestamp("2000-01-01")], "lat": lat, "lon": lon})
        d.loc[z.index, "merged"] = match(z[["lat", "lon"]].assign(time_utc=pd.Timestamp("2000-01-01")), field, m["window_px"], m["min_valid_px"], (0,))["sat_value"].to_numpy()
    alone = {k: side_by_side(d, np.arange(len(d)), names=(k, "ours")) for k in ("temperature", "merged")}
    return {k: {"n": r["n"], **r[k]} for k, r in alone.items()}


def groups_at_ships(cfg: Config) -> dict:
    res, east = {}, None
    for name, check in station_sets(cfg).items():
        d = theirs(cfg, check["table"])
        d.to_csv(OUT / f"groups_{len(res)}.csv", index=False)
        res[name] = side_by_side(d, check["run"])
        east = why_east(cfg, d) if "2015–2019" in name else east
    return {"checks": res, "why_east": east}


# ---------------------------------------------------------------- Part K: NOAA's heatwaves

def cell_flags(category: np.ndarray, k: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """5 km categories as 0.25 degree cells: (at least half of the water pixels in category 1 or higher, any water at all)."""
    a = category.reshape(category.shape[0] // k, k, category.shape[1] // k, k)
    water, hot = (a >= 0).sum(axis=(1, 3)), (a >= 1).sum(axis=(1, 3))
    return (2 * hot >= water) & (water > 0), water > 0


def noaa_flags(cfg: Config) -> dict:
    """NOAA's heatwave flag per 0.25 degree cell and day of 2012-2026: at least half of the cell's water pixels in category 1 or
    higher. ``short`` is the share of hot runs that last under five days: if there are many, the files leave out the rule of five days
    in a row, and it is applied here (``event_days``), as for our own flags."""
    from picopast import mhw
    from picopast.ingest import coral_reef_watch as W

    out = OUT / "noaa_flags.npz"
    if out.exists():
        z = np.load(out)
        return {"days": pd.DatetimeIndex(z["days"].astype("datetime64[ns]")), "hot": z["hot"], "raw": z["raw"], "water": z["water"], "short": float(z["short"])}
    days = pd.date_range(FIRST_DAY, LAST_DAY)
    raw = np.zeros((len(days), 100, 200), np.uint8)
    for i, day in enumerate(days):
        raw[i], water = cell_flags(np.load(W.path_of(cfg, day))["category"])
    runs, first, hot = [], raw.astype(bool), raw.copy()
    first[1:] &= raw[:-1] == 0
    for r in range(0, 100, 20):                                  # twenty rows at a time: the run lengths need a lot of memory
        rows = np.s_[:, r:r + 20]
        runs.append(mhw._run_length(raw[rows] > 0)[first[rows]])
    short = float((np.concatenate(runs) < 5).mean())
    if short > SHORT_RUNS:
        for r in range(0, 100, 20):
            hot[:, r:r + 20] = mhw.event_days(raw[:, r:r + 20] > 0)
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, days=days.values.astype("datetime64[D]"), hot=hot, raw=raw, water=water, short=short)
    return {"days": days, "hot": hot, "raw": raw, "water": water, "short": short}


def flags_matrix(name: str, ours: np.ndarray, noaa: np.ndarray, cells: np.ndarray, year: np.ndarray, note: str = "") -> Matrix:
    """Every cell and day: NOAA's map is the truth, ours the guess. Whole years are redrawn."""
    years = np.unique(year)
    t = np.zeros((len(years), 4))
    for i, y in enumerate(years):
        a, b = ours[year == y][:, cells] > 0, noaa[year == y][:, cells] > 0
        t[i] = (a & b).sum(), (a & ~b).sum(), (~a & b).sum(), (~a & ~b).sum()
    s = {}
    for k, v in scores(draws(len(years)) @ t).items():
        d = v[1:][np.isfinite(v[1:])]
        lo, hi = np.percentile(d, [2.5, 97.5]) if d.size > 100 and len(years) > 1 else (np.nan, np.nan)
        s[k] = {"estimate": float(v[0]), "lo": float(lo), "hi": float(hi)}
    return Matrix(name, "heatwaves", "in a heatwave", "NOAA Coral Reef Watch's heatwave map", "our heatwave flags", "cells of 0.25° and days", t.sum(axis=0).tolist(), s,
                  "calendar years", len(years), note)


def heatwaves(cfg: Config) -> dict:
    """K1 to K3."""
    from picopast.early_years import four_tests

    d, theirs_ = C.inputs(cfg), noaa_flags(cfg)
    days = pd.DatetimeIndex(d["hot_days"])
    days = days[(days >= theirs_["days"][0]) & (days <= theirs_["days"][-1])]
    i, j = pd.DatetimeIndex(d["hot_days"]).get_indexer(days), theirs_["days"].get_indexer(days)
    ours, noaa, year = d["hot"][i], theirs_["hot"][j], days.year.to_numpy()
    both = (days >= pd.Timestamp("2012-01-01"))
    sea = d["is_ocean"] & theirs_["water"] & (np.broadcast_to(d["lat"][:, None], d["is_ocean"].shape) >= H.LAT_MIN)
    at = np.broadcast_to(H.sea_of(d["lon"]), sea.shape)
    note = "Two sea-temperature products, two codes and two normals (ours 1991–2020, NOAA's 1985–2012)."
    m = [flags_matrix("Our heatwave flags against NOAA's, 2012–2026", ours[both], noaa[both], sea, year[both], note)]
    m += [flags_matrix(f"Our heatwave flags against NOAA's: {s}", ours[both], noaa[both], sea & (at == s), year[both], note) for s in H.SEAS]
    yearly = [{"year": int(y), "ours": float(ours[year == y][:, sea].mean()), "noaa": float(noaa[year == y][:, sea].mean()),
               "right": float((ours[year == y][:, sea] == noaa[year == y][:, sea]).mean())} for y in np.unique(year[both])]
    # the story with NOAA's flags
    starts, ends = d["starts"], d["ends"]
    total = np.concatenate([np.zeros((1,) + noaa.shape[1:], np.int32), np.cumsum(noaa, axis=0, dtype=np.int32)])
    a, b = days.searchsorted(starts), days.searchsorted(ends + pd.Timedelta(days=1))
    hw = np.where(np.isfinite(d["hw"]), (total[b] - total[a]) / np.maximum(b - a, 1)[:, None, None], np.nan).astype(np.float32)
    day, e = {x: k for k, x in enumerate(days)}, []
    for q in d["pts"].itertuples():
        iy, ix = storms.disc(d["lat"], d["lon"], q.lat, q.lon, storms.R_KM, d["is_ocean"])
        k = day.get(q.d0 - pd.Timedelta(days=storms.LAG))
        e.append(np.nan if k is None or not iy.size else float(noaa[k][iy, ix].mean()))
    t, _ = four_tests({**d, "hot": noaa, "hot_days": days, "hw": hw, "pts": d["pts"].assign(E=e)})
    saved = json.loads((H.OUT / "comparison.json").read_text())["main"]
    keep = ("Q1", "Q2", "Q3", "Q4", "counts", "same_year_Q1", "by_sea")
    holds = bool(t["Q1"]["hi"] < 0 and t["Q4"]["readable"] and t["Q4"]["hi"] < 1)
    return {"matrices": [vars(x) | {"base": x.base, "constant": x.constant} for x in m], "yearly": yearly, "short_runs": theirs_["short"],
            "rule_applied": theirs_["short"] > SHORT_RUNS, "tests": {k: t[k] for k in keep}, "story": {k: saved[k] for k in ("Q1", "Q2", "Q3", "Q4", "counts")}, "holds": holds}


# ---------------------------------------------------------------- everything

def fetch(cfg: Config) -> list[str]:
    """NOAA's maps, then the Copernicus windows in their own environment. Returns what is missing."""
    from picopast.ingest import coral_reef_watch as W

    failed = W.fetch(cfg, FIRST_DAY, LAST_DAY)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "windows.json").write_text(json.dumps(windows(station_sets(cfg)), indent=1))
    python = Path(".venv-copernicus/bin/python")
    if not python.exists():
        return failed + ["Copernicus: .venv-copernicus is missing (see picopast fetch-copernicus)"]
    script = Path(__file__).parent / "ingest" / "copernicus_groups.py"
    done = subprocess.run([str(python), str(script), str(OUT / "windows.json"), str(folder(cfg))], stdout=sys.stdout)
    return failed + ([] if done.returncode == 0 else ["Copernicus: some windows are missing"])


def run(cfg: Config) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"groups": groups_at_ships(cfg), "heatwaves": heatwaves(cfg)}
    (OUT / "other_products.json").write_text(json.dumps(res, indent=1, default=float))
    return res
