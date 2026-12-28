"""The colour rule against real counts in another ocean: Tara Pacific, 2016 to 2018.

Rules: ``docs/accuracy_preregistration.md``, Part A5 (committed 2026-12-28 before any count was put beside a satellite value).

The record needs our box: it knows place and season. Its core does not. Here a model that sees only the five bands of
Suomi NPP, their ratios and sunlight learns PACE's estimate in the Arabian Sea and the Bay of Bengal. Then it ranks the
stations of a voyage through the Pacific, where cells were counted. Its rival is chlorophyll from the same satellite,
pixels and dates.

    picopast ship-checks --fetch       # small windows along the voyage (2016-2018), with the other ship checks
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import reconstruct as R
from picopast.check_e import beside, period_start
from picopast.config import Config
from picopast.confusion import OUT, matrix
from picopast.fallback import climatology_verdict, paired_spearman_difference, spearman_bootstrap
from picopast.insitu import new_counts as N
from picopast.matchup import match
from picopast.moana import track_run as T
from picopast.other_seas import COLOUR, home_pixels

RUN = 10                         # consecutive stations that are redrawn together
#: input -> (product, variable in its files)
FILES = {**{f"rrs{b}": ("viirs_snpp_rrs", f"Rrs_{b}") for b in R.BANDS}, "par": ("viirs_snpp_par", "par"),
         "chl": ("viirs_snpp_chl", "chlor_a")}
GROUPS = ("peuk", "syn", "pro")


# ---------------------------------------------------------------- the satellite along the voyage

def folder(cfg: Config) -> Path:
    return cfg.path("interim") / "tara"


def water(cfg: Config) -> xr.DataArray:
    """Water by the land mask of the CMC temperature files (0.1 degree, the whole globe)."""
    out = folder(cfg) / "cmc_water.nc"
    if not out.exists():
        from picopast.ingest import earthdata

        out.parent.mkdir(parents=True, exist_ok=True)
        url = earthdata.find(cfg, "cmc_sst", "2018-01-01", "2018-01-01")[0].url
        with T._session().open(url, block_size=2**20) as f, xr.open_dataset(f, engine="h5netcdf") as h:
            w = (h["mask"].isel(time=0, drop=True).fillna(0).astype(int) & 1).astype(np.uint8).load()
        w.rename("water").to_netcdf(out, encoding={"water": {"zlib": True, "complevel": 4}})
    with xr.open_dataset(out) as ds:
        return ds["water"].load() > 0


def stations(cfg: Config, quality: int = 3) -> pd.DataFrame:
    """The voyage's open-ocean surface stations at least 25 km from land, in the order of sailing."""
    s, w, step = N.tara_pacific(cfg, quality), water(cfg), cfg["grid"]["resolution_deg"]
    far = []
    for la, lo in zip(s["lat"], s["lon"]):
        at = (np.array([90.0 - (np.floor((90.0 - la) / step) + 0.5) * step]), np.array([-180.0 + (np.floor((lo + 180.0) / step) + 0.5) * step]))
        far.append(bool(T.offshore_mask(w, *at, cfg["grid"]["coast_mask_km"], step)[0, 0]))
    s = s[far].sort_values("time_utc").reset_index(drop=True)
    return s.assign(date=s["time_utc"].map(period_start))


def path(cfg: Config, own: pd.Timestamp, part: int, k: int) -> Path:
    """The window of the stations of the period ``own``, seen in that period (k = 0), the one before (1) or after (2)."""
    return folder(cfg) / f"snpp_{own:%Y%m%d}_{part}_{k}.nc"


def _one(job) -> str:
    """Read one window of one period from the seven files and write it. Returns "" or what went wrong."""
    cfg, out, box, urls = job
    from picopast.ingest.earthdata import read_box_chunked

    error = ""
    for attempt in range(4):
        try:
            fs = T._session()
            v = {name: read_box_chunked(fs, url, [FILES[name][1]], box)[FILES[name][1]] for name, url in urls.items()}
            ds = xr.Dataset({name: (("lat", "lon"), a.transpose("lat", "lon").values.astype(np.float32)) for name, a in v.items()},
                            coords={"lat": v["par"]["lat"].values, "lon": v["par"]["lon"].values})
            ds["offshore"] = (("lat", "lon"), T.offshore_mask(water(cfg), ds["lat"].values, ds["lon"].values,
                                                             cfg["grid"]["coast_mask_km"]).astype(np.uint8))
            part = out.with_suffix(".part")
            ds.to_netcdf(part, encoding={k: {"zlib": True, "complevel": 4} for k in ds.data_vars})
            part.rename(out)
            return ""
        except Exception as e:                                       # the archive drops connections; anything else shows up again
            error = f"{out.name}: {type(e).__name__}: {e}"
            T._session.cache_clear()
            time.sleep(5 * (attempt + 1))
    return error


def fetch(cfg: Config, workers: int = 4) -> list[str]:
    """The windows of every station's own period; those before and after only where a station is still without a match."""
    from picopast.ingest import earthdata

    s, missing = stations(cfg), []
    first, last = s["date"].min() - pd.Timedelta(days=16), s["date"].max() + pd.Timedelta(days=24)
    urls: dict[tuple[str, str], str] = {}
    for product in ("viirs_snpp_rrs", "viirs_snpp_par", "viirs_snpp_chl"):
        for g in earthdata.find(cfg, product, f"{first:%Y-%m-%d}", f"{last:%Y-%m-%d}", "8D"):
            urls[g.name.split(".")[1][:8], g.name.split(".4km")[0].rsplit(".", 1)[1]] = g.url
    for k in range(3):
        left, jobs = matchups(cfg, s)["n_valid"] == 0, []
        for _, own, part, box in T.windows(s):
            out, want = path(cfg, own, part, k), {n: urls.get((f"{beside(own)[k]:%Y%m%d}", v)) for n, (_, v) in FILES.items()}
            if out.exists() or not (left & (s["date"] == own) & s["lon"].between(box.lon_min, box.lon_max)).any():
                continue
            if all(want.values()):
                jobs.append((cfg, out, box, want))
            else:
                missing.append(f"{out.name}: " + ", ".join(n for n, u in want.items() if not u) + f": no {T.GAP}")
        with ProcessPoolExecutor(workers) as pool:
            missing += [e for e in pool.map(_one, jobs) if e]
    if all(m.endswith(T.GAP) for m in missing):
        (folder(cfg) / "fetched.json").write_text(json.dumps({"no_file": missing}, indent=1))
    return missing


# ---------------------------------------------------------------- the model and its estimate at the stations

def colour_models(cfg: Config) -> tuple[dict, dict]:
    """One model per group, learned from PACE in the two Indian seas together, and the range of each input in training."""
    t = home_pixels(cfg)
    ranges = {f: tuple(np.nanpercentile(t[f], (0.5, 99.5))) for f in COLOUR}
    return {g: R._lgbm().fit(t[COLOUR], t[g]) for g in GROUPS}, ranges


def at_stations(s: pd.DataFrame, rows: pd.Index, seen: dict, models: dict, ranges: dict | None, k: int, m_cfg: dict) -> None:
    """Fill the stations ``rows`` of ``s`` from one map (3 x 3 median): the pixels with a view, how many of them lie inside the
    range the models saw in training, log10 chlorophyll and every model's estimate.

    ``seen``: ``ok`` (mask on ``lat`` and ``lon``), ``X`` (the models' inputs at those pixels) and ``chl`` (at those pixels)."""
    ok, X, day = seen["ok"], seen["X"], pd.Timestamp("2000-01-01")               # one map, so any day will do
    here = s.loc[rows, ["lat", "lon"]].assign(time_utc=day)

    def at(values, least) -> pd.DataFrame:
        a = np.full(ok.shape, np.nan)
        a[ok] = values
        field = xr.DataArray(a[None], dims=("time", "lat", "lon"), coords={"time": [day], "lat": seen["lat"], "lon": seen["lon"]})
        return match(here, field, m_cfg["window_px"], least, (0,))

    view = at(np.ones(int(ok.sum())), m_cfg["min_valid_px"])
    got = view["sat_value"].notna().to_numpy()
    s.loc[rows[got], "n_valid"], s.loc[rows[got], "period"] = view["sat_n_valid"].to_numpy()[got], k
    if ranges is None or not ok.any():
        return
    inside = np.logical_and.reduce([(X[c] >= a) & (X[c] <= b) for c, (a, b) in ranges.items()])
    s.loc[rows[got], "n_inside"] = at(np.where(inside, 1.0, np.nan), 1)["sat_n_valid"].to_numpy()[got]
    with np.errstate(divide="ignore", invalid="ignore"):
        s.loc[rows[got], "chl"] = at(np.where(seen["chl"] > 0, np.log10(seen["chl"]), np.nan), 1)["sat_value"].to_numpy()[got]
    for g, model in models.items():
        s.loc[rows[got], g] = at(model.predict(X), m_cfg["min_valid_px"])["sat_value"].to_numpy()[got]


def matchups(cfg: Config, s: pd.DataFrame, models: dict | None = None, ranges: dict | None = None) -> pd.DataFrame:
    """Beside each station: every model's estimate, log10 chlorophyll at the same pixels, the period used (0 own, 1 before,
    2 after), the pixels with a view and how many of them lie inside the range the models saw in training."""
    models = models or {}
    s = s.assign(period=np.nan, n_valid=0, n_inside=0, chl=np.nan, **{g: np.nan for g in models})
    for k in range(3):
        for _, own, part, box in T.windows(s):
            left = s.index[(s["date"] == own) & s["lon"].between(box.lon_min, box.lon_max) & (s["n_valid"] == 0)]
            f = path(cfg, own, part, k)
            if left.empty or not f.exists():
                continue
            with xr.open_dataset(f) as ds:
                ds = ds.load()
            v, lat, lon = {n: ds[n].values for n in FILES if n != "chl"}, ds["lat"].values, ds["lon"].values
            ok = R._inputs_valid(v, np.zeros_like(v["par"])) & (ds["offshore"].values == 1)
            iy, ix = np.nonzero(ok)
            X = R.features({n: a[ok] for n, a in v.items()}, np.zeros(iy.size, np.float32), lat[iy], lon[ix], own)[COLOUR]
            at_stations(s, left, {"ok": ok, "X": X, "chl": ds["chl"].values[ok], "lat": lat, "lon": lon}, models, ranges, k, cfg["matchup"])
    return s


# ---------------------------------------------------------------- scores

def in_atlantic(lat, lon) -> np.ndarray:
    """The voyage crossed the Atlantic on its way out and back; its stations off Panama's south coast are Pacific."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    return (lon > -80) & (lon < 20) & ~((lon < -77) & (lat < 8.5))


def score(m: pd.DataFrame, group: str) -> dict:
    """Rank agreement with the counts, that of chlorophyll at the same stations, and the difference. Runs of RUN stations redrawn."""
    c = N.CELLS[group]
    q = m[np.isfinite(m[group]) & np.isfinite(m["chl"]) & m[c].notna()].sort_values("time_utc")
    run = np.arange(len(q)) // RUN
    return {"index": spearman_bootstrap(q[group], q[c], run), "chl": spearman_bootstrap(q["chl"], q[c], run),
            "difference": paired_spearman_difference(q[group], q["chl"], q[c], run)}


def ready(cfg: Config) -> bool:
    """Has ``fetch`` finished?"""
    return (folder(cfg) / "fetched.json").exists()


def run(cfg: Config, taught: tuple[dict, dict] | None = None) -> dict | None:
    """A5. None until ``fetch`` has finished. ``taught``: the models and ranges of ``colour_models``, if they are at hand."""
    from picopast.ship_checks import spread

    if not ready(cfg):
        return None
    models, ranges = taught or colour_models(cfg)
    s = stations(cfg)
    m = matchups(cfg, s, models, ranges)
    seen = m[m["n_valid"] > 0].reset_index(drop=True)
    inside = seen["n_inside"] >= cfg["matchup"]["min_valid_px"]
    fine = set(N.tara_pacific(cfg, 4)["station"])
    # with only the samples marked OK an event's median can change, so the counts are read again
    good = seen[seen["station"].isin(fine)].drop(columns=list(N.CELLS.values())).merge(
        N.tara_pacific(cfg, 4)[["station", *N.CELLS.values()]], on="station")
    res = {"stations": len(s), "matched": len(seen), "first": f"{s['time_utc'].min():%Y-%m-%d}", "last": f"{s['time_utc'].max():%Y-%m-%d}",
           "periods_used": {int(k): int(v) for k, v in seen["period"].value_counts().items()}, "outside": int((~inside).sum()),
           "atlantic": int(in_atlantic(seen["lat"], seen["lon"]).sum()),
           "training_pixels": int(len(home_pixels(cfg))), "groups": {}, **json.loads((folder(cfg) / "fetched.json").read_text())}
    pacific = seen[~in_atlantic(seen["lat"], seen["lon"])]                         # looked at afterwards
    for g in GROUPS:
        r = {"all": score(seen, g), "inside": score(seen[inside], g), "marked_ok": score(good, g), "pacific": score(pacific, g),
             "ship": spread(seen.loc[seen[N.CELLS[g]].notna(), N.CELLS[g]])}
        if g == "peuk":
            r["verdict"] = climatology_verdict(r["all"]["index"], cfg["trust_gate"]["climatology_pattern"])[0].replace("pattern ", "")
        res["groups"][g] = r
    OUT.mkdir(parents=True, exist_ok=True)
    seen.to_csv(OUT / "matchups_tara_pacific.csv", index=False)
    return res | {"matrices": matrices(seen)}


def matrices(m: pd.DataFrame) -> list[dict]:
    """High or low against the middle station of the voyage, chlorophyll as the rival."""
    out = []
    for g, name in (("peuk", "picoeukaryotes"), ("syn", "Synechococcus (exploratory)"), ("pro", "Prochlorococcus (exploratory)")):
        q = m[np.isfinite(m[g]) & np.isfinite(m["chl"]) & (m[N.CELLS[g]] > 0)].sort_values("time_utc")
        up = {k: (q[k] > q[k].median()).to_numpy() for k in (N.CELLS[g], g, "chl")}
        x = matrix(f"Tara Pacific, 2016–2018, {name}", "ships", up[N.CELLS[g]], up[g], np.arange(len(q)) // RUN, yes="above the middle station",
                   truth="cells counted on ships", guess="colour rule learned in the two Indian seas", unit="stations",
                   blocks="runs of ten stations", rivals={"chlorophyll alone": up["chl"]},
                   note="Tara Pacific is a voyage through another ocean: it tests the colour rule, not our maps.")
        out.append(vars(x) | {"base": x.base, "constant": x.constant})
    return out
