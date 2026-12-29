"""Do instruments in the water see the story's two steps? The BGC-Argo floats, 2011 to 2026.

Rules: ``docs/accuracy_preregistration.md``, Part I (committed 2026-12-28 before any measured value was split by heatwave or
storm).

Floats drift in the Arabian Sea and the Bay of Bengal and measure chlorophyll (by its glow) and the light scattered by
particles, from the surface down, every 1 to 10 days. They do not count picoeukaryotes: this checks the direction and size of
the change in phytoplankton, not the group.

* Heatwaves: each float is compared with itself, in the same sea and month, in heatwave water and in normal water.
* Cyclones: the days after a storm passed within 150 km against the days before, minus the same around storm-free profiles.
* The satellite at the same places and dates, and how well the index ranks the water as the floats do.

    picopast floats --fetch            # 104 public files, about 510 MB
"""

from __future__ import annotations

import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import xarray as xr

from picopast import habitat as H
from picopast import storms, stress
from picopast.config import Config
from picopast.habitat_compare import summary, year_weights

OUT = Path("data/interim/accuracy/floats")
FOLDER = "bgc_argo"
SERVER = "https://data-argo.ifremer.fr"
GOOD = ("1", "2", "5", "8")                    # good, probably good, changed by the data centre, interpolated
LIMIT = 0.01                                   # mg m-3: below this the sensor says nothing
SURFACE, UPPER, STEP, MAX_GAP = 20.0, 100.0, 5.0, 25.0
DRHO = 0.03                                    # kg m-3 above the density at 10 m
BEFORE_DAYS = 24                               # storm-free: no fix within 500 km in the days before
PRE, POST = (-16.0, 0.0), (1.0, 17.0)          # days from D0
NEAR_IN_TIME = 10.0                            # days: the profile that gives a float's place when a storm passes
MIN_PROFILES = 10                              # matched profiles a float needs to rank them
N_BOOT, SEED = 2000, 0
SHIFTS = (*range(-20, 0), *range(1, 8))        # years: the placebo takes each profile's heatwave state from another year
MEASURES = {"chl20": "chlorophyll, 0–20 m", "chl100": "chlorophyll, 0–100 m", "bbp20": "light scatter by particles, 0–20 m",
            "mld": "mixed layer (m)", "sat_chl": "satellite chlorophyll at the same profiles", "sat_index": "our index at the same profiles (SD)"}
SEASONS = ("winter", "pre-monsoon", "SW monsoon", "post-monsoon")


# ---------------------------------------------------------------- the files

def fetch(cfg: Config, workers: int = 3) -> list[str]:
    """The merged file of every float with chlorophyll in the box, from the index of the Argo data centre."""
    out = cfg.path("raw") / FOLDER
    out.mkdir(parents=True, exist_ok=True)
    r = requests.get(f"{SERVER}/argo_synthetic-profile_index.txt.gz", timeout=170)
    r.raise_for_status()
    b, floats = cfg.box, set()
    for line in gzip.decompress(r.content).decode("latin-1").splitlines():
        p = line.split(",")
        if len(p) < 8 or "CHLA" not in p[7].split() or not p[2] or not p[3]:
            continue
        if b.lat_min <= float(p[2]) <= b.lat_max and b.lon_min <= float(p[3]) <= b.lon_max:
            floats.add(tuple(p[0].split("/")[:2]))

    def one(job) -> str:
        dac, wmo = job
        f = out / f"{wmo}_Sprof.nc"
        if f.exists():
            return ""
        try:
            with requests.get(f"{SERVER}/dac/{dac}/{wmo}/{wmo}_Sprof.nc", stream=True, timeout=120) as q:
                q.raise_for_status()
                with open(f.with_suffix(".part"), "wb") as h:
                    for c in q.iter_content(1 << 18):
                        h.write(c)
            f.with_suffix(".part").rename(f)
            return ""
        except requests.RequestException as e:
            return f"{wmo}: {type(e).__name__}"

    with ThreadPoolExecutor(workers) as pool:
        return [e for e in pool.map(one, sorted(floats)) if e]


# ---------------------------------------------------------------- one profile

def sun_height(t: pd.DatetimeIndex, lat, lon) -> np.ndarray:
    """Height of the sun above the horizon in degrees (UTC times); good to about half a degree."""
    t = pd.DatetimeIndex(t)
    day = 2 * np.pi * (t.dayofyear.to_numpy() - 1 + (t.hour.to_numpy() - 12) / 24) / 365
    dec = (0.006918 - 0.399912 * np.cos(day) + 0.070257 * np.sin(day) - 0.006758 * np.cos(2 * day) + 0.000907 * np.sin(2 * day)
           - 0.002697 * np.cos(3 * day) + 0.00148 * np.sin(3 * day))
    late = 229.18 * (0.000075 + 0.001868 * np.cos(day) - 0.032077 * np.sin(day) - 0.014615 * np.cos(2 * day) - 0.040849 * np.sin(2 * day))
    minutes = t.hour.to_numpy() * 60 + t.minute.to_numpy() + late + 4 * np.asarray(lon, float)
    angle, la = np.radians(minutes / 4 - 180), np.radians(np.asarray(lat, float))
    return np.degrees(np.arcsin(np.clip(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(angle), -1, 1)))


def mixed_layer(p: np.ndarray, t: np.ndarray, s: np.ndarray) -> float:
    """First depth below 10 m where the density is DRHO above that at 10 m; NaN if there is none."""
    from picopast.heatwave_depth import REF_DEPTH, crossing, rho0, value_at

    ok = np.isfinite(p) & np.isfinite(t) & np.isfinite(s)
    if ok.sum() < 5:
        return np.nan
    p, rho = p[ok], rho0(s[ok], t[ok])
    r10 = value_at(p, rho, REF_DEPTH)
    return crossing(p, rho, r10 + DRHO, below=False) if np.isfinite(r10) else np.nan


def undo_quenching(p: np.ndarray, c: np.ndarray, mld: float) -> np.ndarray:
    """Strong sun dims the glow near the surface: above the depth of the largest chlorophyll inside the mixed layer, take that
    largest value (Xing et al. 2012)."""
    k = np.flatnonzero(np.isfinite(c) & (p <= mld))
    if not k.size:
        return c
    top = k[np.argmax(c[k])]
    return np.where(np.isfinite(c) & (p <= p[top]), c[top], c)


def upper_mean(p: np.ndarray, c: np.ndarray, bottom: float = UPPER) -> float:
    """Mean from the surface to ``bottom`` on a 5 m grid; NaN with fewer than 5 values or a gap above 25 m (both ends included)."""
    k = np.isfinite(c) & (p <= bottom + MAX_GAP)
    if (k & (p <= bottom)).sum() < 5:
        return np.nan
    z = np.sort(p[k])
    if z[0] > MAX_GAP or z[-1] < bottom - MAX_GAP or np.diff(z[z <= bottom + MAX_GAP]).max() > MAX_GAP:
        return np.nan
    grid, order = np.arange(0.0, bottom + 1, STEP), np.argsort(p[k])
    return float(np.interp(grid, p[k][order], c[k][order]).mean())


def values_of(p, t, s, c, b, day: bool) -> dict:
    """The four measures of one profile, chlorophyll and scatter still on their own scale."""
    mld = mixed_layer(p, t, s)
    c = np.where(np.isfinite(c), np.maximum(c, LIMIT), np.nan)
    if day:
        c = undo_quenching(p, c, mld) if np.isfinite(mld) else np.full_like(c, np.nan)
    top = p <= SURFACE
    n, m = int((np.isfinite(c) & top).sum()), int((np.isfinite(b) & top & (b > 0)).sum())
    return {"mld": mld, "chl20": float(np.nanmean(c[top])) if n >= 2 else np.nan, "chl100": upper_mean(p, c),
            "bbp20": float(np.median(b[top & np.isfinite(b) & (b > 0)])) if m >= 2 else np.nan}


def read_float(path: Path, cfg: Config) -> list[dict]:
    box = cfg.box

    def field(ds, name, i):
        """Adjusted values with a good mark; a temperature or salt that was never adjusted is taken as measured."""
        for v in (f"{name}_ADJUSTED", *([name] if name in ("TEMP", "PSAL") else [])):
            if v in ds and np.isfinite(ds[v].values[i]).any():
                return np.where(np.isin(ds[f"{v}_QC"].values[i].astype(str), GOOD), ds[v].values[i], np.nan).astype(float)
        return np.full(ds["PRES"].shape[1], np.nan)

    rows = []
    with xr.open_dataset(path, decode_times=False) as ds:
        ds = ds[[v for v in ds.data_vars if v.split("_")[0] in ("PRES", "TEMP", "PSAL", "CHLA", "BBP700", "JULD", "LATITUDE", "LONGITUDE", "POSITION", "CYCLE")]].load()
        when = pd.Timestamp("1950-01-01") + pd.to_timedelta(ds["JULD"].values, unit="D")
        lat, lon = ds["LATITUDE"].values, ds["LONGITUDE"].values
        high = sun_height(when.fillna(pd.Timestamp("2000-01-01")), np.nan_to_num(lat), np.nan_to_num(lon))
        for i in range(ds.sizes["N_PROF"]):
            if not (box.lat_min <= lat[i] <= box.lat_max and box.lon_min <= lon[i] <= box.lon_max) or pd.isna(when[i]):
                continue
            p = np.where(np.isfinite(ds["PRES"].values[i]), ds["PRES"].values[i], np.inf).astype(float)
            c, b = field(ds, "CHLA", i), field(ds, "BBP700", i)
            if not np.isfinite(c).any() and not np.isfinite(b).any():
                continue
            order = np.argsort(p, kind="stable")
            v = values_of(*(a[order] for a in (p, field(ds, "TEMP", i), field(ds, "PSAL", i), c, b)), bool(high[i] > 0))
            rows.append({"wmo": path.name.split("_")[0], "cycle": int(ds["CYCLE_NUMBER"].values[i]), "time": when[i], "lat": float(lat[i]),
                         "lon": float(lon[i]), "day": bool(high[i] > 0), **v})
    return rows


def profiles(cfg: Config, refresh: bool = False) -> pd.DataFrame:
    """Every profile with chlorophyll or light scatter in the box, one row each. Cached."""
    out = OUT / "profiles.parquet"
    if out.exists() and not refresh:
        return pd.read_parquet(out)
    files = sorted((cfg.path("raw") / FOLDER).glob("*_Sprof.nc"))
    d = pd.DataFrame([r for f in files for r in read_float(f, cfg)])
    d = d.sort_values(["wmo", "time"]).drop_duplicates(["wmo", "time"]).reset_index(drop=True)
    for c in ("chl20", "chl100", "bbp20"):
        d[c] = np.log10(d[c])
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_parquet(out, index=False)
    return d


# ---------------------------------------------------------------- where the profile was: heatwave, storm, satellite

def nearest_storm(t, lat, lon, fixes: pd.DataFrame, before: float, after: float) -> np.ndarray:
    """Distance in km to the closest storm fix of any strength from ``before`` days before to ``after`` days after each profile."""
    ft = fixes["time"].to_numpy("datetime64[ns]")
    order = np.argsort(ft)
    ft, fa, fo = ft[order], fixes["lat"].to_numpy(float)[order], fixes["lon"].to_numpy(float)[order]
    t = pd.DatetimeIndex(t)
    i, j = ft.searchsorted((t - pd.Timedelta(days=before)).to_numpy()), ft.searchsorted((t + pd.Timedelta(days=after)).to_numpy(), side="right")
    return np.array([storms.haversine_km(a, b, fa[u:v], fo[u:v]).min() if v > u else np.inf for a, b, u, v in zip(np.asarray(lat, float), np.asarray(lon, float), i, j)])


def surroundings(cfg: Config, d: pd.DataFrame) -> pd.DataFrame:
    """Beside each profile: the heatwave share of its 150 km disc that day, storms near it, the satellite's value in its cell and
    8-day period, and the satellite's usual value for the place and time of year (the story's normal state, 2012-2019)."""
    from picopast.heatwave_end import cube_dir

    g, hot = np.load(cube_dir(cfg) / "grid.npz"), np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")
    days = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    k, share = days.get_indexer(d["time"].dt.normalize()), np.full(len(d), np.nan)
    for i, (a, b) in enumerate(zip(d["lat"], d["lon"])):
        iy, ix = storms.disc(g["lat"], g["lon"], a, b, storms.R_KM, g["ocean"])
        if k[i] >= 0 and iy.size:
            share[i] = np.asarray(hot[k[i]])[iy, ix].mean()
    fixes = storms.all_fixes(cfg, ("NI", "SI"))
    starts, ends = H.calendar()
    base, slot, at = H.baseline_mask(starts), stress.slots(starts), H.period_index(d["time"], starts, ends)
    d = d.assign(heat=H.heatwave_class(share), free=nearest_storm(d["time"], d["lat"], d["lon"], fixes, BEFORE_DAYS, 0) > H.FREE_KM,
                 calm=nearest_storm(d["time"], d["lat"], d["lon"], fixes, -PRE[0], POST[1]) > H.FREE_KM, sea=H.sea_of(d["lon"]),
                 season=H.four_seasons(d["time"].dt.month), month=d["time"].dt.month, year=d["time"].dt.year)
    own_slot = ((d["time"].dt.dayofyear - 1) // 8).to_numpy()
    for name, record in (("sat_chl", "chl"), ("sat_index", "peuk_nosst")):
        v, lat, lon = H.load_record(cfg, record, starts)
        usual = stress.climatology(v, slot, base)
        iy = np.abs(lat[:, None] - d["lat"].to_numpy()).argmin(0)
        ix = np.abs(lon[:, None] - d["lon"].to_numpy()).argmin(0)
        d[name] = np.where(at >= 0, v[np.maximum(at, 0), iy, ix], np.nan)
        d[f"{name}_usual"] = usual[own_slot, iy, ix]
    return d


# ---------------------------------------------------------------- heatwaves: each float against itself

def design(d: pd.DataFrame, level: str) -> np.ndarray:
    """Columns: the float's own level (or float and year), sea and month, the satellite's usual chlorophyll per sea."""
    a, b = pd.factorize(d[level])[0], pd.factorize(d["sea"] + d["month"].astype(str))[0]
    west = (d["sea"] == H.SEAS[0]).to_numpy(float)
    u = d["sat_chl_usual"].to_numpy(float)
    return np.column_stack([np.eye(a.max() + 1)[a], np.eye(b.max() + 1)[b], u * west, u * (1 - west)])


def heat_effect(d: pd.DataFrame, measure: str, level: str = "wmo", by_sea: bool = False, n_boot: int = N_BOOT) -> dict:
    """The heatwave effect on one measure at 5 degrees north or higher, storm-free. Whole calendar years are redrawn."""
    q = d[(d["lat"] >= H.LAT_MIN) & d["free"] & d["heat"].notna() & np.isfinite(d[measure]) & np.isfinite(d["sat_chl_usual"])].reset_index(drop=True)
    y, h = q[measure].to_numpy(float), q["heat"].to_numpy(float)
    X = design(q, level)
    west = (q["sea"] == H.SEAS[0]).to_numpy(float)
    X = np.column_stack([X, h * west, h * (1 - west)] if by_sea else [X, h])
    years = np.unique(q["year"])
    A = np.stack([X[(q["year"] == t).to_numpy()].T @ X[(q["year"] == t).to_numpy()] for t in years])
    B = np.stack([X[(q["year"] == t).to_numpy()].T @ y[(q["year"] == t).to_numpy()] for t in years])
    W, tiny = year_weights(len(years), n_boot, SEED), 1e-6 * np.eye(X.shape[1])
    got = np.array([np.linalg.solve(np.tensordot(w, A, 1) + tiny, w @ B) for w in W])
    n = {"profiles_heatwave": int(h.sum()), "profiles_normal": int((h == 0).sum()), "floats": int(q["wmo"].nunique()),
         "floats_heatwave": int(q.loc[h == 1, "wmo"].nunique()), "years": len(years)}
    if by_sea:
        return {s: summary(got[:, -2 + i]) | {"profiles_heatwave": int((h * (west if i == 0 else 1 - west)).sum())} for i, s in enumerate(H.SEAS)}
    return summary(got[:, -1]) | n


# ---------------------------------------------------------------- cyclones: after against before

def passes(d: pd.DataFrame, pts: pd.DataFrame, km: float = storms.R_KM) -> pd.DataFrame:
    """One row per storm and float: D0 is the storm's primary point closest to the float, whose place is that of its profile
    nearest in time (at most 10 days away)."""
    rows = []
    track = {w: (z["time"].to_numpy("datetime64[ns]"), z["lat"].to_numpy(), z["lon"].to_numpy()) for w, z in d.groupby("wmo")}
    for sid, p in pts[pts["lat"] >= H.LAT_MIN].groupby("sid"):
        when = p["time"].to_numpy("datetime64[ns]")
        for w, (t, la, lo) in track.items():
            j = np.abs(t[None, :] - when[:, None]).argmin(1)
            soon = np.abs(t[j] - when) <= np.timedelta64(int(NEAR_IN_TIME * 24), "h")
            if not soon.any():
                continue
            km_away = np.where(soon, storms.haversine_km(la[j], lo[j], p["lat"].to_numpy(float), p["lon"].to_numpy(float)), np.inf)
            i = int(km_away.argmin())
            if km_away[i] <= km:
                rows.append({"sid": sid, "wmo": w, "d0": when[i], "km": float(km_away[i]), "sea": H.SEAS[int(lo[j[i]] >= storms.SPLIT_LON)],
                             "season": str(H.four_seasons([pd.Timestamp(when[i]).month])[0])})
    return pd.DataFrame(rows)


def change_around(d: pd.DataFrame, wmo: str, d0, value: np.ndarray, groups: dict) -> tuple[float, int, int]:
    """Mean of the days after minus mean of the days before, for one float and one moment."""
    if wmo not in groups:                                        # a float without a profile in this selection
        return np.nan, 0, 0
    k = groups[wmo]
    dt = (d["time"].to_numpy("datetime64[ns]")[k] - np.datetime64(d0)) / np.timedelta64(1, "D")
    v = value[k]
    a, b = v[(dt >= PRE[0]) & (dt < PRE[1]) & np.isfinite(v)], v[(dt >= POST[0]) & (dt <= POST[1]) & np.isfinite(v)]
    return (float(b.mean() - a.mean()) if a.size and b.size else np.nan), a.size, b.size


def storm_effect(d: pd.DataFrame, events: pd.DataFrame, measure: str, n_boot: int = N_BOOT) -> dict:
    """The change around storms minus the mean change around storm-free profiles of the same sea and season."""
    usual = {"chl20": "sat_chl_usual", "chl100": "sat_chl_usual", "sat_chl": "sat_chl_usual", "sat_index": "sat_index_usual"}.get(measure)
    value = d[measure].to_numpy(float) - (d[usual].to_numpy(float) if usual else 0.0)
    groups = {w: np.asarray(k) for w, k in d.groupby("wmo").indices.items()}
    calm = d.index[d["calm"] & (d["lat"] >= H.LAT_MIN)]
    c = pd.DataFrame({"x": [change_around(d, d.at[i, "wmo"], d.at[i, "time"], value, groups)[0] for i in calm], "sea": d.loc[calm, "sea"].to_numpy(),
                      "season": d.loc[calm, "season"].to_numpy()}).dropna()
    ref = c.groupby(["sea", "season"])["x"].agg(["mean", "size"])
    e = events.assign(x=[change_around(d, r.wmo, r.d0, value, groups)[0] for r in events.itertuples()]).dropna(subset=["x"])
    e["x"] -= [ref["mean"].get((r.sea, r.season), np.nan) for r in e.itertuples()]
    e = e.dropna(subset=["x"])
    per = e.groupby("sid")["x"].mean().to_numpy()
    if per.size < 5:
        return {"estimate": float(per.mean()) if per.size else np.nan, "lo": np.nan, "hi": np.nan, "p": np.nan, "storms": int(per.size), "pairs": len(e)}
    rng = np.random.default_rng(SEED)
    draws = np.concatenate([[per.mean()], [per[rng.integers(0, per.size, per.size)].mean() for _ in range(n_boot)]])
    return summary(draws) | {"storms": int(per.size), "pairs": len(e), "floats": int(e["wmo"].nunique()), "calm_profiles": int(len(c)),
                             "by_sea": {s: {"mean": float(z.groupby("sid")["x"].mean().mean()), "storms": int(z["sid"].nunique())} for s, z in e.groupby("sea")}}


# ---------------------------------------------------------------- how large is chance? (post hoc)

def wrong_years(cfg: Config, d: pd.DataFrame) -> dict:
    """The heatwave effect with the heatwave state of the same place and day in 27 other years. It should be zero; its spread says
    how far the effect moves by chance."""
    from picopast.heatwave_end import cube_dir

    g, hot = np.load(cube_dir(cfg) / "grid.npz"), np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")
    days = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    q = d[(d["lat"] >= H.LAT_MIN) & d["free"] & d["heat"].notna() & np.isfinite(d["chl20"]) & np.isfinite(d["sat_chl_usual"])].reset_index(drop=True)
    discs = [storms.disc(g["lat"], g["lon"], a, b, storms.R_KM, g["ocean"]) for a, b in zip(q["lat"], q["lon"])]
    got = {}
    for s in SHIFTS:
        k, share = days.get_indexer((q["time"] + pd.DateOffset(years=s)).dt.normalize()), np.full(len(q), np.nan)
        for i in np.argsort(k):
            if k[i] >= 0 and discs[i][0].size:
                share[i] = np.asarray(hot[k[i]])[discs[i]].mean()
        got[s] = heat_effect(q.assign(heat=H.heatwave_class(share)), "chl20", n_boot=1)["estimate"]
    v = np.array(list(got.values()))
    return {"by_shift": got, "mean": float(v.mean()), "sd": float(v.std(ddof=1)), "lowest": float(v.min()), "highest": float(v.max()), "years": len(v)}


def calm_moments(d: pd.DataFrame, events: pd.DataFrame, n_draws: int = N_BOOT) -> dict:
    """The cyclone effect with every storm passage replaced by a storm-free profile of the same sea and season, drawn by chance."""
    value = d["chl20"].to_numpy(float) - d["sat_chl_usual"].to_numpy(float)
    groups = {w: np.asarray(k) for w, k in d.groupby("wmo").indices.items()}
    calm = d.index[d["calm"] & (d["lat"] >= H.LAT_MIN)]
    c = pd.DataFrame({"x": [change_around(d, d.at[i, "wmo"], d.at[i, "time"], value, groups)[0] for i in calm], "sea": d.loc[calm, "sea"].to_numpy(),
                      "season": d.loc[calm, "season"].to_numpy()}).dropna()
    pool = {k: z.to_numpy() - z.mean() for k, z in c.groupby(["sea", "season"])["x"]}
    seen = np.array([np.isfinite(change_around(d, r.wmo, r.d0, value, groups)[0]) and (r.sea, r.season) in pool for r in events.itertuples()], bool)
    e, rng = events[seen], np.random.default_rng(SEED)
    storm = pd.factorize(e["sid"])[0]
    X = np.stack([rng.choice(pool[r.sea, r.season], n_draws) for r in e.itertuples()])
    per = np.stack([X[storm == i].mean(axis=0) for i in range(storm.max() + 1)]).mean(axis=0)
    return {"mean": float(per.mean()), "sd": float(per.std(ddof=1)), "lowest": float(per.min()), "highest": float(per.max()), "draws": n_draws, "storms": int(storm.max() + 1)}


def with_chance(effect: dict, chance: dict) -> dict:
    """An effect with the wider interval that the spread of the placebo gives."""
    e, w = effect["estimate"], 1.96 * chance["sd"]
    return {"estimate": e, "lo": e - w, "hi": e + w}


# ---------------------------------------------------------------- does the index rank the water as the floats do?

def inside_floats(d: pd.DataFrame, departures: bool, n_boot: int = N_BOOT) -> dict:
    """Spearman's rho inside floats between the float's surface chlorophyll and (a) our index, (b) satellite chlorophyll.
    ``departures``: each minus the satellite's usual value for the place and time of year. Whole floats are redrawn."""
    from picopast.confusion import matrix
    from picopast.ship_checks import _centred

    need = ["chl20", "sat_index", "sat_chl", "sat_chl_usual", "sat_index_usual"]
    q = d[(d["lat"] >= H.LAT_MIN) & np.isfinite(d[need]).all(axis=1)]
    q = q[q.groupby("wmo")["time"].transform("size") >= MIN_PROFILES].reset_index(drop=True)
    y = q["chl20"] - (q["sat_chl_usual"] if departures else 0)
    xs = [q["sat_index"] - (q["sat_index_usual"] if departures else 0), q["sat_chl"] - (q["sat_chl_usual"] if departures else 0)]
    r = [pd.Series(v).groupby(q["wmo"]).transform(lambda z: _centred(z.to_numpy())).to_numpy() for v in (y, *xs)]
    code, floats = pd.factorize(q["wmo"])
    S = np.stack([np.bincount(code, a * b, len(floats)) for a, b in ((r[0], r[0]), (r[1], r[1]), (r[2], r[2]), (r[0], r[1]), (r[0], r[2]))], axis=1)
    rng = np.random.default_rng(SEED)
    T = np.stack([S.sum(0)] + [S[rng.integers(0, len(floats), len(floats))].sum(0) for _ in range(n_boot)])
    index, chl = T[:, 3] / np.sqrt(T[:, 0] * T[:, 1]), T[:, 4] / np.sqrt(T[:, 0] * T[:, 2])

    def high(v):
        return (v > v.groupby(q["wmo"]).transform("median")).to_numpy()

    what = "departures from normal" if departures else "values"
    m = matrix(f"Index against floats in the water, {what}", "floats", high(y), high(xs[0]), code, yes="above the float's own middle value",
               truth="chlorophyll measured by floats, 0–20 m", guess="our index at the same place and week", unit="profiles", blocks="floats",
               rivals={"satellite chlorophyll": high(xs[1])}, note="Floats measure chlorophyll, not picoeukaryotes: this checks the direction, not the group.")
    return {"index": summary(index), "chl": summary(chl), "difference": summary(index - chl), "profiles": len(q), "floats": len(floats),
            "matrix": vars(m) | {"base": m.base, "constant": m.constant}}


# ---------------------------------------------------------------- everything

def read(heat: dict, storm: dict) -> dict:
    """The two tests of the rules, Holm across them."""
    from picopast.final_test import holm

    adjusted = holm({"heatwaves": heat["p"], "cyclones": storm["p"]})
    out = {}
    for name, r, sign in (("heatwaves", heat, -1), ("cyclones", storm, 1)):
        side = 1 if r["lo"] > 0 else -1 if r["hi"] < 0 else 0
        word = "the floats agree" if side == sign and adjusted[name] < 0.05 else "the floats disagree" if side == -sign else "cannot tell"
        out[name] = {"reading": word, "holm_p": adjusted[name]}
    return out


def same_profiles(d: pd.DataFrame, events: pd.DataFrame) -> dict:
    """Chlorophyll and light scatter only where one profile has both, so that different floats cannot make the difference between them. Added after the results."""
    both = np.isfinite(d["chl20"]) & np.isfinite(d["bbp20"])
    q = d.assign(chl20=d["chl20"].where(both), bbp20=d["bbp20"].where(both))
    return {"heatwaves": {m: heat_effect(q, m) for m in ("chl20", "bbp20")}, "cyclones": {m: storm_effect(q, events, m) for m in ("chl20", "bbp20")}}


def run(cfg: Config) -> dict:
    d = surroundings(cfg, profiles(cfg))
    pts = H.primary_points(cfg)
    near, wide = passes(d, pts), passes(d, pts, 300.0)
    heat = {m: heat_effect(d, m) for m in MEASURES}
    storm = {m: storm_effect(d, near, m) for m in MEASURES}
    night = d[~d["day"]].reset_index(drop=True)
    d["float_year"] = d["wmo"] + "_" + d["year"].astype(str)
    beside = {"night profiles only": {"heatwaves": heat_effect(night, "chl20"), "cyclones": storm_effect(night, near, "chl20")},
              "inside one year only": {"heatwaves": heat_effect(d, "chl20", "float_year")},
              "storms within 300 km": {"cyclones": storm_effect(d, wide, "chl20")}}
    chance = {"heatwaves": wrong_years(cfg, d), "cyclones": calm_moments(d, near)}
    for k, r in (("heatwaves", heat["chl20"]), ("cyclones", storm["chl20"])):
        chance[k]["interval"] = with_chance(r, chance[k])
    res = {"profiles": len(d), "floats": int(d["wmo"].nunique()), "first": f"{d['time'].min():%Y-%m-%d}", "last": f"{d['time'].max():%Y-%m-%d}",
           "with_value": {m: int(np.isfinite(d[m]).sum()) for m in MEASURES}, "day_share": float(d["day"].mean()),
           "heatwaves": heat, "heatwaves_by_sea": {m: heat_effect(d, m, by_sea=True) for m in ("chl20", "chl100", "bbp20", "sat_chl")},
           "cyclones": storm, "reading": read(heat["chl20"], storm["chl20"]), "beside": beside, "chance": chance, "same_profiles": same_profiles(d, near),
           "ranks": {"values": inside_floats(d, False), "departures": inside_floats(d, True)}}
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT / "profiles_beside.parquet", index=False)
    near.to_csv(OUT / "storm_float_pairs.csv", index=False)
    (OUT / "floats.json").write_text(json.dumps(res, indent=1, default=float))
    return res
