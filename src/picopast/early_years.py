"""The story in years the index has never seen, 1997 to 2011, and the older ship counts in their own week.

Rules: ``docs/accuracy_preregistration.md``, Parts G and H (committed 2026-12-28 before any picoeukaryote value of these
years existed for our two seas).

ESA's merged record (OC-CCI v6.0) starts in September 1997, fourteen years before Suomi NPP. A model that sees only its
six bands, their ratios, place and season learns PACE's estimate on the record's own training pixels. That gives an *early
record* for 1997 to 2026.

1. A control: does the early record give the story's results in the story's own years, 2012 to 2026?
2. The story's four tests (Q1 to Q4) in 1997 to 2011, with the storms, heatwaves and normal state of those years.
3. The ship counts of 2000, 2001, 2002 and 2005 beside the same week of the early record, with chlorophyll as the rival.

    picopast early-years --fetch       # 14 years of files, about 11 GB to download; then one file per year is made
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import new_inputs as I
from picopast import reconstruct as R
from picopast import storms
from picopast.config import Config
from picopast.ingest import occci

OUT = Path("data/interim/accuracy/early_years")
FIRST, LAST = "1997-08-29", "2011-12-27"      # the 8-day periods of the early years
MANY = "2002-07-04"                           # from here several satellites are up at once (MODIS-Aqua joins)
BANDS = [f"occci_{b}" for b in occci.BANDS]
INPUTS = ["lat", "lon", "doy_sin", "doy_cos", *I.columns("occci")]
TWICE = 2.0                                   # the prediction of the rules: at least twice the story's share given back


# ---------------------------------------------------------------- the early record

def look(cfg: Config, start: pd.Timestamp, end: pd.Timestamp, offshore: np.ndarray, lat, lon) -> tuple[np.ndarray, pd.DataFrame] | None:
    """(pixels that count, the model's inputs at them) of one 8-day period; None without a file."""
    f = I.fields(cfg, "occci", start)
    if f is None:
        return None
    ok = np.logical_and.reduce([np.isfinite(f[b]) for b in BANDS]) & offshore
    iy, ix = np.nonzero(ok)
    angle = 2 * np.pi * ((start + (end - start) / 2).day_of_year - 0.5) / 365.25
    X = {"lat": lat[iy].astype(np.float32), "lon": lon[ix].astype(np.float32), "doy_sin": np.full(iy.size, np.sin(angle), np.float32),
         "doy_cos": np.full(iy.size, np.cos(angle), np.float32), **{c: f[c][ok] for c in I.columns("occci")}}
    return ok, pd.DataFrame(X)[INPUTS]


def table(cfg: Config) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The record's training pixels and the early model's inputs at them."""
    t = I.load_table(cfg, "peuk")
    return t, pd.concat([t[INPUTS[:4]], I.extra(cfg, "occci", t)[0]], axis=1)[INPUTS]


def train(cfg: Config) -> dict:
    """The model on all training pixels, the scale of the present record, and the range of each input in training. Cached."""
    import lightgbm as lgb

    model, info = OUT / "model.txt", OUT / "model.json"
    if not (model.exists() and info.exists()):
        t, X = table(cfg)
        OUT.mkdir(parents=True, exist_ok=True)
        R._lgbm().fit(X, t["peuk"]).booster_.save_model(str(model))
        info.write_text(json.dumps({"mean": float(t["peuk"].mean()), "sd": float(t["peuk"].std()), "pixels": len(t),
                                    "ranges": {c: [float(q) for q in np.nanpercentile(X[c], (0.5, 99.5))] for c in I.columns("occci")}}))
    return {"model": lgb.Booster(model_file=str(model)), **json.loads(info.read_text())}


def accuracy(cfg: Config) -> dict:
    """G2: the early model on places and times it never saw, beside the present model (the tests of Part B)."""
    from picopast.confusion import draws

    t, X = table(cfg)
    y, out = t["peuk"].to_numpy(), OUT / "predictions.parquet"
    if out.exists():
        p = pd.read_parquet(out)
    else:
        got = {}
        for test, folds in I.splits(t, cfg["grid"]["block_deg"]).items():
            got[test] = np.full(len(y), np.nan, np.float32)
            for tr, te in folds:
                got[test][te] = R._lgbm().fit(X.iloc[tr], y[tr]).predict(X.iloc[te])
        p = pd.DataFrame(got)
        p.to_parquet(out, index=False)
    base, ref = I.predictions(cfg, "peuk", "present", t), I.references(cfg, "peuk", t)
    res = {}
    for test, block in I.blocks_of(t, cfg["grid"]["block_deg"]).items():
        args = (ref[f"{test} season"].to_numpy(), ref[f"{test} middle"].to_numpy(), block, draws(int(block.max()) + 1))
        a = base[test].to_numpy(float)
        res[test] = {"early": I.compare(y, a, p[test].to_numpy(float), *args), "present": I.compare(y, a, a, *args)}
    return res


def year_of(job) -> Path:
    """One year of the early record: 0.25 degree cells in the present record's scale, and how many pixels lay outside the range
    the model saw in training."""
    from picopast.climate_maps import CELL, coarsen

    cfg, year, out = job
    m = train(cfg)
    lat, lon, offshore = R._grid_and_offshore(cfg)
    starts, ends = H.calendar(max(FIRST, f"{year}-01-01"), min(H.LAST, f"{year}-12-31"))
    cells = np.full((len(starts), lat.size // CELL, lon.size // CELL), np.nan, np.float32)
    pixels, outside = np.zeros(len(starts), int), np.zeros(len(starts), int)
    for i, (a, b) in enumerate(zip(starts, ends)):
        seen = look(cfg, a, b, offshore, lat, lon)
        if seen is None or not len(seen[1]):
            continue
        ok, X = seen
        z = np.full(ok.shape, np.nan)
        z[ok] = (m["model"].predict(X, num_threads=3) - m["mean"]) / m["sd"]
        cells[i] = coarsen(z, ok)[::-1]                                  # the cells of every record run south to north
        pixels[i] = len(X)
        outside[i] = int(np.logical_or.reduce([(X[c] < lo) | (X[c] > hi) for c, (lo, hi) in m["ranges"].items()]).sum())
    ds = xr.Dataset({"peuk": (("time", "lat", "lon"), cells), "pixels": (("time",), pixels), "outside": (("time",), outside)},
                    coords={"time": starts, "lat": np.round(lat.reshape(-1, CELL).mean(1)[::-1], 4), "lon": np.round(lon.reshape(-1, CELL).mean(1), 4)})
    part = out.with_suffix(".part")
    ds.to_netcdf(part, encoding={"peuk": {"zlib": True, "complevel": 4}})
    part.rename(out)
    return out


def missing(cfg: Config) -> list[str]:
    return [f"{t:%Y-%m-%d}" for t in H.calendar(FIRST, H.LAST)[0] if occci.file_of(cfg, t) is None]


def build(cfg: Config, workers: int = 3) -> xr.Dataset:
    """The years that are not on disk yet, then the whole early record."""
    gone = missing(cfg)
    if gone:
        raise FileNotFoundError(f"{len(gone)} periods of OC-CCI are not on disk ({gone[0]} ...): run picopast early-years --fetch")
    folder = OUT / "years"
    folder.mkdir(parents=True, exist_ok=True)
    years = range(int(FIRST[:4]), int(H.LAST[:4]) + 1)
    todo = [y for y in years if not (folder / f"{y}.nc").exists()]
    if todo:
        train(cfg)
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            for p in pool.map(year_of, [(cfg, y, folder / f"{y}.nc") for y in todo]):
                print("done", p.name, flush=True)
    return xr.concat([xr.open_dataset(folder / f"{y}.nc").load() for y in years], "time")


# ---------------------------------------------------------------- storms and heatwaves of any years

def heat(cfg: Config, starts: pd.DatetimeIndex, ends: pd.DatetimeIndex) -> dict:
    """Daily heatwave flags since 1982 cut to the calendar (with ten days before it, for the state before a storm), and the share
    of heatwave days per 8-day period."""
    from picopast.heatwave_end import cube_dir

    g = np.load(cube_dir(cfg) / "grid.npz")
    days = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    a, b = days.get_loc(starts[0]) - 10, days.get_loc(min(ends[-1], days[-1])) + 1
    hot, days = np.asarray(np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")[a:b]), days[a:b]
    total = np.concatenate([np.zeros((1,) + hot.shape[1:], np.int32), np.cumsum(hot, axis=0, dtype=np.int32)])
    i, j = days.searchsorted(starts), days.searchsorted(ends + pd.Timedelta(days=1))
    share = (total[j] - total[i]) / np.maximum(j - i, 1)[:, None, None]
    return {"hot": hot, "hot_days": days, "hw": np.where(g["ocean"], share, np.nan).astype(np.float32), "is_ocean": g["ocean"],
            "lat": g["lat"], "lon": g["lon"]}


def storm_points(cfg: Config, h: dict, first, last) -> pd.DataFrame:
    """Primary storm points between two days with ``E``, the share of the 150 km disc in a heatwave three days before."""
    p = storms.track_points(cfg, str(pd.Timestamp(first).date()), str(pd.Timestamp(last).date()))
    p = p[p["primary"]].reset_index(drop=True)
    day, e = {d: i for i, d in enumerate(h["hot_days"])}, []
    for q in p.itertuples():
        iy, ix = storms.disc(h["lat"], h["lon"], q.lat, q.lon, storms.R_KM, h["is_ocean"])
        k = day.get(q.d0 - pd.Timedelta(days=storms.LAG))
        e.append(np.nan if k is None or not iy.size else float(h["hot"][k][iy, ix].mean()))
    return p.assign(E=e)


def years_of(cfg: Config, ds: xr.Dataset, first: str = FIRST, last: str = LAST, cells: np.ndarray | None = None) -> dict:
    """Everything the four tests read, for the early record between two periods: its own storms, heatwaves, waters and normal state."""
    starts, ends = H.calendar(first, last)
    h = heat(cfg, starts, ends)
    lat, lon = ds["lat"].values, ds["lon"].values
    if not (np.allclose(lat, h["lat"], atol=1e-3) and np.allclose(lon, h["lon"], atol=1e-3)):
        raise ValueError("the early record and the temperature grid do not share their cells")
    values, pts = H.on_calendar(ds["peuk"].values, ds["time"].values, starts), storm_points(cfg, h, starts[0], ends[-1])
    if cells is None:
        cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), pts)
    return {**h, "starts": starts, "ends": ends, "lat": lat, "lon": lon, "cells": cells, "pts": pts, "values": values,
            "fixes": storms.all_fixes(cfg, ("NI", "SI")), "base": np.ones(len(starts), bool)}


# ---------------------------------------------------------------- the four tests and how they are read

def four_tests(d: dict, anomaly: np.ndarray | None = None) -> tuple[dict, dict]:
    """Q1 to Q4 with whole years redrawn, and the draws of Q1 and Q2 for the difference between eras. ``anomaly``: a zone anomaly
    made elsewhere (another normal state)."""
    sc = C.scene(d["starts"], d["ends"], d["lat"], d["lon"], d["cells"], d["pts"], d["fixes"], d["hot"], d["hot_days"], d["is_ocean"], d["hw"])
    W = C.year_weights(len(sc["years"]))
    z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
    A = z["A"] if anomaly is None else anomaly
    v = C.disc_values(A, sc)
    t = C.tests(A, z["F"], sc, W, v=v)
    draws = {"Q1": C.q1(v, sc, W), "Q2": C.storm_minus_free(v, sc, W, 0)}
    more = {"same_year_Q1": C.summary(C.same_year_q1(v, sc, W)), "thresholds": z["thresholds"],
            "by_sea": {m: C._slim(C.tests(A, z["F"], sc, W, (m,), v=v)) for m in H.SEAS},
            "index_sd": C._slim(C.tests(H.index_anomaly(d["values"], d["cells"], d["starts"], d["base"]), None, sc, W)),
            "storms": int(len(sc["storm"]["sids"])), "years": [int(y) for y in sc["years"]]}
    return t | more, draws


def fit_to_test(t: dict) -> bool:
    """G3: in the story's own years heatwaves must take and cyclones give, both intervals clear of zero."""
    return bool(t["Q1"]["hi"] < 0 < t["Q2"]["lo"])


def read(t: dict, story: dict) -> dict:
    """G4: the reading of each test. Holm runs across the tests that are read."""
    from picopast.final_test import holm

    enough = t["counts"]["B"]["storms"] >= C.MIN_STORMS
    use = ["Q1", "Q2", *(["Q3"] if enough else []), *(["Q4"] if t["Q4"]["readable"] else [])]
    adjusted = holm({q: t[q]["p"] if np.isfinite(t[q]["p"]) else 1.0 for q in use})
    out = {}
    for q, sign in (("Q1", -1), ("Q2", 1), ("Q3", 1)):
        r = t[q]
        if q not in use:
            out[q] = {"reading": "not enough data"}
            continue
        side = 1 if r["lo"] > 0 else -1 if r["hi"] < 0 else 0
        word = "holds" if side == sign and adjusted[q] < 0.05 else "contradicts the story" if side == -sign else "cannot tell"
        out[q] = {"reading": word, "holm_p": adjusted[q], "story_inside": bool(r["lo"] <= story[q]["estimate"] <= r["hi"])}
    out["Q4"] = {"reading": "read" if "Q4" in use else "the balance cannot be read"} | ({"holm_p": adjusted["Q4"]} if "Q4" in use else {})
    return out


def expected_share(story: dict, reach: dict) -> float:
    """What the balance would be with the story's strengths and another era's reach."""
    s = story["Q4"]["strength"]
    return float(s["cyclone"]["estimate"] * reach["cyclone"]["estimate"] / (-s["heatwave"]["estimate"] * reach["heatwave"]["estimate"]))


def prediction(t: dict, story: dict, reach: dict) -> dict:
    """The rules' prediction: when heatwaves were rarer, cyclones gave back at least twice the story's share."""
    q = t["Q4"]
    return {"expected": expected_share(story, reach), "story": story["Q4"]["estimate"], "found": q["estimate"], "readable": q["readable"],
            "borne_out": bool(q["estimate"] >= TWICE * story["Q4"]["estimate"]) if q["readable"] else None}


def other_normal(ds: xr.Dataset, d: dict) -> np.ndarray:
    """The zone anomaly of the years in ``d`` against the story's normal state, 2012-2019, taken from the early record itself."""
    starts, _ = H.calendar(FIRST, H.LAST)
    z = H.zone(H.on_calendar(ds["peuk"].values, ds["time"].values, starts), d["cells"], d["lon"], starts, H.baseline_mask(starts))
    return z["A"][np.isin(starts, d["starts"])]


def story_again(cfg: Config, ds: xr.Dataset) -> dict:
    """Part G: the control in the story's years, the early years, and what stands beside them."""
    saved = json.loads((H.OUT / "comparison.json").read_text())
    story, own = saved["main"], C.inputs(cfg)
    reach = {(b["from"], b["to"]): b for b in json.loads((H.OUT / "reach_history.json").read_text())["sea"]["blocks"]}[1997, 2011]
    late = {**own, "values": H.on_calendar(ds["peuk"].values, ds["time"].values, own["starts"])}
    late["pts"] = own["pts"].assign(E=own["pts"]["E"])
    control, a = four_tests(late)
    d = years_of(cfg, ds)
    early, b = four_tests(d)
    slim = {"with several satellites (July 2002 to 2011)": four_tests(years_of(cfg, ds, MANY))[0],
            "in the story's own waters": four_tests({**d, "cells": own["cells"]})[0],
            "against the story's normal state (2012–2019)": four_tests(d, other_normal(ds, d))[0]}
    keep = ("Q1", "Q2", "Q3", "Q4", "counts", "same_year_Q1", "thresholds", "by_sea", "index_sd", "storms", "years", "interaction")
    state = {"record": H.zone(own["values"], own["cells"], own["lon"], own["starts"], own["base"])["I"],
             "early": H.zone(late["values"], own["cells"], own["lon"], own["starts"], own["base"])["I"]}
    at = H.sea_of(own["lon"])
    return {"story": {k: story[k] for k in ("Q1", "Q2", "Q3", "Q4", "counts")} | {"same_year_Q1": saved["same_year_Q1"]},
            "control": {k: control[k] for k in keep}, "fit": fit_to_test(control),
            "agreement": {m: C.agreement(state["record"], state["early"], own["cells"] & (at == m)) for m in H.SEAS},
            "early": {k: early[k] for k in keep}, "reading": read(early, story), "prediction": prediction(early, story, reach),
            "gap": {q: C.summary(b[q] - a[q]) for q in ("Q1", "Q2")},
            "beside": {k: C._slim(t) | {"same_year_Q1": t["same_year_Q1"]} for k, t in slim.items()},
            "waters_km2": float(H.cell_area_km2(d["lat"], d["lon"])[d["cells"]].sum()),
            "seen": coverage(ds, d["cells"])}


def coverage(ds: xr.Dataset, cells: np.ndarray) -> dict:
    """Per year: the share of the study cells with a value, and of the pixels with a colour outside the training range."""
    year = pd.DatetimeIndex(ds["time"].values).year
    seen = np.isfinite(ds["peuk"].values[:, cells]).mean(axis=1)
    return {int(y): {"cells": float(seen[year == y].mean()), "outside": float(ds["outside"].values[year == y].sum() / max(ds["pixels"].values[year == y].sum(), 1))}
            for y in np.unique(year)}


# ---------------------------------------------------------------- Part H: the older counts in their own week

def old_stations(cfg: Config) -> pd.DataFrame:
    """The picoeukaryote counts of check C from OC-CCI's years: one row per month, 8-day period and 4.6 km pixel."""
    from picopast.check_e import period_start
    from picopast.fallback_run import historical_surface_stations

    s = historical_surface_stations(cfg)
    s = s[(s["time_utc"] >= pd.Timestamp(FIRST)) & s["peuk_cells_ml"].notna()]
    lat, lon, offshore = R._grid_and_offshore(cfg)
    iy, ix = (np.abs(axis[:, None] - s[c].to_numpy()).argmin(0) for axis, c in ((lat, "lat"), (lon, "lon")))
    s = s.assign(iy=iy, ix=ix, date=s["time_utc"].map(period_start), samples=1)[offshore[iy, ix]]
    how = {"time_utc": "min", "lat": "median", "lon": "median", "peuk_cells_ml": "median", "samples": "sum"}
    return s.groupby(["cruise", "date", "iy", "ix"], as_index=False).agg(how).sort_values(["time_utc", "lat", "lon"]).reset_index(drop=True)


def own_week(cfg: Config, s: pd.DataFrame) -> pd.DataFrame:
    """The early record and OC-CCI's chlorophyll beside each station: its own period, then the one before, then the one after."""
    from picopast.check_e import beside
    from picopast.tara_check import at_stations

    m = train(cfg)
    lat, lon, offshore = R._grid_and_offshore(cfg)
    s = s.assign(period=np.nan, n_valid=0, n_inside=0, chl=np.nan, peuk=np.nan)
    for k in range(3):
        for own in pd.DatetimeIndex(s["date"].unique()):
            left, start = s.index[(s["date"] == own) & (s["n_valid"] == 0)], beside(own)[k]
            chl = occci.file_of(cfg, start, "chl") if len(left) else None
            seen = look(cfg, start, start + pd.Timedelta(days=7), offshore, lat, lon) if chl else None
            if seen is None:
                continue
            with xr.open_dataset(chl) as ds:
                view = {"ok": seen[0], "X": seen[1], "chl": ds["chlor_a"].values[seen[0]], "lat": lat, "lon": lon}
            at_stations(s, left, view, {"peuk": m["model"]}, m["ranges"], k, cfg["matchup"])
    return s


def old_counts(cfg: Config) -> dict:
    """Part H, scored as Part A6: ranks inside each month, runs of ten stations redrawn, chlorophyll as the rival."""
    from picopast.confusion import matrix
    from picopast.fallback import climatology_verdict
    from picopast.scs_check import inside_cruises, runs_of
    from picopast.ship_checks import high, spread

    s = own_week(cfg, old_stations(cfg))
    q = s[(s["n_valid"] > 0) & np.isfinite(s["chl"])].reset_index(drop=True)
    r = inside_cruises((q["peuk"], q["chl"]), q["peuk_cells_ml"], q["cruise"])
    up = {k: high(q[k], q["cruise"]) for k in ("peuk_cells_ml", "peuk", "chl")}
    x = matrix("Older ship counts in their own week, 2000–2005, picoeukaryotes", "ships", up["peuk_cells_ml"], up["peuk"], runs_of(q["cruise"].to_numpy()),
               yes="above the middle station", truth="cells counted on ships", guess="early record (OC-CCI), same week", unit="stations",
               blocks="runs of ten stations", strata=q["cruise"].to_numpy(), rivals={"chlorophyll alone": up["chl"]},
               note="2000–2005: the counts of check C from OC-CCI's years, high or low against the middle station of the same month.")
    OUT.mkdir(parents=True, exist_ok=True)
    q.to_csv(OUT / "matchups_old_counts.csv", index=False)
    return {"samples": int(s["samples"].sum()), "stations": len(s), "matched": len(q), **r,
            "verdict": climatology_verdict(r["index"], cfg["trust_gate"]["climatology_pattern"])[0].replace("pattern ", ""),
            "periods_used": {int(k): int(v) for k, v in q["period"].value_counts().items()},
            "outside": int((q["n_inside"] < cfg["matchup"]["min_valid_px"]).sum()), "ship": spread(q["peuk_cells_ml"]),
            "months": {c: {"n": len(z), "satellite": float(np.subtract(*np.percentile(z["peuk"], [90, 10]))), "ship": spread(z["peuk_cells_ml"])}
                       for c, z in q.groupby("cruise")},
            "matrices": [vars(x) | {"base": x.base, "constant": x.constant}]}


# ---------------------------------------------------------------- everything

def fetch(cfg: Config, workers: int = 6) -> list[str]:
    """OC-CCI's colours for 1997 to 2011, and its chlorophyll for the weeks of the older counts. Returns what is missing."""
    from picopast.check_e import beside

    _, failed = occci.fetch(cfg, FIRST, "2011-12-31", workers)
    for t in sorted({t for own in pd.DatetimeIndex(old_stations(cfg)["date"].unique()) for t in beside(own)}):
        failed += occci.fetch(cfg, f"{t:%Y-%m-%d}", f"{min(t + pd.Timedelta(days=7), pd.Timestamp(t.year, 12, 31)):%Y-%m-%d}", 1, "chl")[1]
    return failed + missing(cfg)


def run(cfg: Config, workers: int = 3) -> dict:
    ds = build(cfg, workers)
    res = {"accuracy": accuracy(cfg), **story_again(cfg, ds), "old_counts": old_counts(cfg)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "early_years.json").write_text(json.dumps(res, indent=1, default=float))
    return res
