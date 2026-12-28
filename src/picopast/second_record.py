"""A second record of the picoeukaryote index, with more satellites: a check on the story's record.

Rules: ``docs/accuracy_preregistration.md``, Part B, "The second record" (committed 2026-12-28 before any map from the new
models existed for a year before 2024).

Two candidates came at least 3% closer to PACE than the present model: Suomi NPP with ESA's merged record (OC-CCI), and
Suomi NPP with OC-CCI, MODIS-Aqua and the neighbouring pixels together. Each gets a full record for 2012-2026, trained on
the same pixels with the same settings and shown in the present record's scale, wherever the present record has a value.

1. Steadiness: new minus present, per year and sea. A step of more than 0.10 SD could pass for a climate signal.
2. Choice: among the accurate and steady ones, the simplest within 1% of the best.
3. The story's four tests (Q1 to Q4) on the chosen record, nothing else changed. The gated forecast as information.

    picopast second-record         # one file per year, so it can be stopped and started again
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import new_inputs as N
from picopast import reconstruct as R
from picopast.config import Config

OUT = Path("data/interim/accuracy/second_record")
LIMIT = 0.10                     # SD: the largest yearly step that still counts as steady
SPLIT_LON = 77.5
SEAS = ("Arabian Sea", "Bay of Bengal")


def candidates(group: str = "peuk") -> list[str]:
    """The candidates that passed the accuracy test, simplest first."""
    c = json.loads((N.OUT / f"results_{group}.json").read_text())["candidates"]
    return [k for k in N.CANDIDATES if k in c and c[k]["passes"] and k not in N.INFORMATION_ONLY]


# ---------------------------------------------------------------- the maps

def train(cfg: Config, names: list[str], group: str = "peuk") -> tuple[dict, float, float]:
    """name -> (fitted model, its inputs), and the mean and SD of the training pixels, which are the present record's."""
    t = N.load_table(cfg, group)
    y = t[group].to_numpy()
    out = {}
    for name in names:
        X = pd.concat([t[N.PRESENT], *(N.extra(cfg, s, t)[0] for s in N.CANDIDATES[name][1])], axis=1)[N.features_of(name)]
        out[name] = R._lgbm().fit(X, y), N.features_of(name)
    return out, float(y.mean()), float(t[group].std())


def year_of(job) -> Path:
    """All maps of one year: 0.25 degree cells of every candidate, and per period and sea the sum of new minus present."""
    from picopast.climate_maps import CELL, coarsen
    from picopast.zone_hd import open_zones

    cfg, year, models, mean, sd, out = job
    lat, lon, _ = R._grid_and_offshore(cfg)
    west = np.broadcast_to(lon < SPLIT_LON, (lat.size, lon.size))
    zones = open_zones(cfg)
    ends = R.viirs_periods(cfg, "snpp").set_index("start")["end"]
    starts = pd.DatetimeIndex([t for t in pd.DatetimeIndex(zones["time"].values) if t.year == year])
    sources = sorted({s for _, inputs in models.values() for s in ("neighbours", "aqua", "occci") if set(N.columns(s)) & set(inputs)})
    got = {n: [] for n in models}
    total, count = np.zeros((len(models), len(starts), 2)), np.zeros((len(starts), 2))
    have = {s: np.zeros(len(starts), bool) for s in sources}
    for i, start in enumerate(starts):
        now = zones["index"].sel(time=start).values
        ok = np.isfinite(now)
        iy, ix = np.nonzero(ok)
        v = R.load_viirs(cfg, "snpp", start)
        X = R.features({k: a[ok] for k, a in v.items()}, np.zeros(iy.size, np.float32), lat[iy], lon[ix], start + (ends[start] - start) / 2)
        for s in sources:
            f = N.fields(cfg, s, start)
            have[s][i] = f is not None
            X = pd.concat([X, pd.DataFrame({c: np.full(iy.size, np.nan, np.float32) if f is None else f[c][ok] for c in N.columns(s)})], axis=1)
        for j, (n, (model, inputs)) in enumerate(models.items()):
            z = np.full(ok.shape, np.nan)
            if iy.size:
                z[ok] = (model.predict(X[inputs]) - mean) / sd
            got[n].append(coarsen(z, ok)[::-1])                                    # the cells of every record run south to north
            for k, sea in enumerate((west, ~west)):
                m = ok & sea
                total[j, i, k] = (z[m] - now[m]).sum()
        count[i] = (ok & west).sum(), (ok & ~west).sum()
    ds = xr.Dataset({**{f"cells_{n.replace(' ', '_')}": (("time", "lat", "lon"), np.stack(a).astype(np.float32)) for n, a in got.items()},
                     "difference": (("candidate", "time", "sea"), total), "pixels": (("time", "sea"), count),
                     **{f"has_{s}": (("time",), a) for s, a in have.items()}},
                    coords={"time": starts, "candidate": list(models), "sea": list(SEAS),
                            "lat": np.round(lat.reshape(-1, CELL).mean(1)[::-1], 4), "lon": np.round(lon.reshape(-1, CELL).mean(1), 4)})
    part = out.with_suffix(".part")
    ds.to_netcdf(part, encoding={v: {"zlib": True, "complevel": 4} for v in ds.data_vars if v.startswith("cells")})
    part.rename(out)
    return out


def build(cfg: Config, workers: int = 2) -> xr.Dataset:
    """The years that are not on disk yet, then everything in one dataset."""
    names = candidates()
    folder = OUT / "years"
    folder.mkdir(parents=True, exist_ok=True)
    from picopast.zone_hd import open_zones

    years = sorted(set(pd.DatetimeIndex(open_zones(cfg)["time"].values).year))
    todo = [y for y in years if not (folder / f"{y}.nc").exists()]
    if todo:
        models, mean, sd = train(cfg, names)
        jobs = [(cfg, y, models, mean, sd, folder / f"{y}.nc") for y in todo]
        with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
            for p in pool.map(year_of, jobs):
                print("done", p.name, flush=True)
    return xr.concat([xr.open_dataset(folder / f"{y}.nc").load() for y in years], "time", data_vars="minimal")


# ---------------------------------------------------------------- steady or not

def steadiness(total: np.ndarray, count: np.ndarray, starts: pd.DatetimeIndex) -> dict:
    """Yearly means of new minus present and their distance from the mean of all years. The last year is not complete: it is
    compared with the same months of the others."""
    year, month, last = starts.year.to_numpy(), starts.month.to_numpy(), int(starts.year.max())
    full = [int(y) for y in np.unique(year) if y < last]
    months = month <= month[year == last].max()

    def mean(keep) -> float:
        return float(total[keep].sum() / count[keep].sum())

    whole = {y: mean(year == y) for y in full}
    same = {y: mean((year == y) & months) for y in full}
    middle = float(np.mean(list(whole.values())))
    off = {y: whole[y] - middle for y in full} | {last: mean((year == last) & months) - float(np.mean(list(same.values())))}
    worst = max(off, key=lambda y: abs(off[y]))
    return {"mean": middle, "years": whole | {last: mean(year == last)}, "distance": off, "worst": worst, "largest": abs(off[worst]),
            "steady": bool(abs(off[worst]) <= LIMIT)}


def judge(ds: xr.Dataset, group: str = "peuk") -> dict:
    """Steadiness of every candidate in both seas, and the choice by the rule."""
    starts = pd.DatetimeIndex(ds["time"].values)
    res = {"candidates": {}, "periods": len(starts), "missing_inputs": {k.removeprefix("has_"): int((~ds[k].values.astype(bool)).sum())
                                                                       for k in ds.data_vars if k.startswith("has_")}}
    for name in ds["candidate"].values:
        d = ds["difference"].sel(candidate=name).values
        res["candidates"][str(name)] = {s: steadiness(d[:, k], ds["pixels"].values[:, k], starts) for k, s in enumerate(SEAS)}
    scores = json.loads((N.OUT / f"results_{group}.json").read_text())["candidates"]
    ok = {n: scores[n] for n, r in res["candidates"].items() if all(r[s]["steady"] for s in SEAS)}
    return res | {"steady": list(ok), "chosen": N.choose(ok)}


# ---------------------------------------------------------------- the story's tests on the chosen record

def cells_of(ds: xr.Dataset, name: str, starts, lat, lon) -> np.ndarray:
    """The 0.25 degree cells of one candidate on the study calendar, after checking that they lie where the caller expects."""
    from picopast import habitat as H

    if not (np.allclose(ds["lat"], lat, atol=1e-3) and np.allclose(ds["lon"], lon, atol=1e-3)):
        raise ValueError("the second record and the study grid do not share their cells")
    return H.on_calendar(ds[f"cells_{name.replace(' ', '_')}"].values, ds["time"].values, starts)


def story_tests(cfg: Config, ds: xr.Dataset, name: str) -> dict:
    """Q1 to Q4 on the present and on the second record: same waters, storms, discs, normal state and draws."""
    from picopast import habitat as H
    from picopast import habitat_compare as C

    d = C.inputs(cfg)
    sc = C.scene_for(d)
    W = C.year_weights(len(sc["years"]))
    new = cells_of(ds, name, d["starts"], d["lat"], d["lon"])
    out, state = {}, {}
    for label, values in (("present", d["values"]), ("second", new)):
        z = H.zone(values, d["cells"], d["lon"], d["starts"], d["base"])
        v = C.disc_values(z["A"], sc)
        t = C.tests(z["A"], z["F"], sc, W, v=v)
        out[label] = C._slim(t) | {"verdicts": C.confirm(t), "thresholds": z["thresholds"], "same_year_Q1": C.summary(C.same_year_q1(v, sc, W)),
                                   "cell_by_cell": C.cell_by_cell(z["A"], sc, W),
                                   "by_sea": {m: C._slim(C.tests(z["A"], z["F"], sc, W, (m,), v=v)) for m in H.SEAS}}
        state[label] = z["I"]
    at = H.sea_of(d["lon"])
    return out | {"agreement": {m: C.agreement(state["present"], state["second"], d["cells"] & (at == m)) for m in H.SEAS}}


def forecast_test(cfg: Config, ds: xr.Dataset, name: str) -> dict:
    """The gated forecast (F1) trained and scored on the second record's own zone. Information only."""
    from picopast import habitat as H
    from picopast import habitat_forecast as F

    d = F.load(cfg)
    x = cells_of(ds, name, d["starts"], d["grid_lat"], d["grid_lon"])
    thr = H.thresholds(x, d["cells"], d["grid_lon"], d["base"])
    t = np.where(H.sea_of(d["lon"]) == H.SEAS[0], thr[H.SEAS[0]], thr[H.SEAS[1]])
    x = x[:, d["cells"]]
    d |= {"index": x, "threshold": t, "state": np.where(np.isfinite(x), (x > t).astype(np.float32), np.nan).astype(np.float32)}
    folder = OUT / "forecast"
    folder.mkdir(parents=True, exist_ok=True)
    return {f"h{lead}": F.run_lead(cfg, lead, d=d, out=folder) for lead in F.LEADS}


def run(cfg: Config, workers: int = 2) -> dict:
    ds = build(cfg, workers)
    res = judge(ds)
    print("steady:", res["steady"], "| chosen:", res["chosen"], flush=True)
    if res["chosen"]:
        res["tests"] = story_tests(cfg, ds, res["chosen"])
        res["forecast"] = forecast_test(cfg, ds, res["chosen"])
    (OUT / "second_record.json").write_text(json.dumps(res, indent=1, default=float))
    return res
