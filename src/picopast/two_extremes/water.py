"""The two extremes in the water: BGC-Argo floats of all six oceans (analysis plan, Addendum A).

    python -m picopast.two_extremes.water fetch       # about 350 public files
    python -m picopast.two_extremes.water             # after stage.py

Each float is one line through time: a value every 8 days at the place where it drifted. The two regressions are those of the
satellite part; instead of a mean per ocean and period, which a few floats cannot give, each float has a level of its own and each
ocean its usual course through the year.
"""

from __future__ import annotations

import gzip
import json
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import xarray as xr

from picopast import floats
from picopast.config import Config, load_config
from picopast.two_extremes import balance as B
from picopast.two_extremes import stage, world

DEEP = 200.0
MIN_PERIODS = 10                                      # values a float needs
MAX_HOLE = 3                                          # periods without a profile over which the float's place is drawn as a line
LAYERS = ("chl20", "chl200", "bbp20", "bbp200")
MEASURES = {"chl20": "chl", "chl200": "chl", "bbp20": "bbp", "bbp200": "bbp", "sat_chl": "chl", "sat_bbp": "bbp"}     # and whose normal goes with it
MOVES = tuple(range(1, stage.YEARS))
AS_PLANNED = "six oceans, normal as planned"          # the check with the mean of all years; the others take the normal without the two extremes
OUT = world.OUT / "water"


# ---------------------------------------------------------------- the files

def index(cfg: Config) -> pd.DataFrame:
    """Every profile with chlorophyll in the study waters, from the index of the Argo data centre: file, time and place."""
    f = world.folder(cfg) / "argo_synthetic-profile_index.txt.gz"
    if not f.exists():
        r = requests.get(f"{floats.SERVER}/argo_synthetic-profile_index.txt.gz", timeout=170)
        r.raise_for_status()
        f.write_bytes(r.content)
    rows = []
    with gzip.open(f, "rt", encoding="latin-1") as lines:
        for line in lines:
            q = line.split(",")
            if len(q) > 7 and "CHLA" in q[7].split() and q[1] and q[2] and q[3]:
                rows.append((*q[0].split("/")[:2], q[1], float(q[2]), float(q[3]) % 360))
    d = pd.DataFrame(rows, columns=["dac", "wmo", "time", "lat", "lon"])
    d["time"] = pd.to_datetime(d["time"], format="%Y%m%d%H%M%S", errors="coerce")
    d["cell"] = cell_of(d["lat"], d["lon"])
    s = stage.study(cfg)
    inside = np.isin(d["cell"], s["cell"][np.abs(s["lat"]) <= stage.MAX_LAT])
    return d[inside & d["time"].dt.year.between(stage.FIRST, stage.LAST).to_numpy()]


def cell_of(lat, lon) -> np.ndarray:
    """Flat index on the grid, -1 beyond 40 degrees."""
    iy, ix = np.floor((np.asarray(lat, float) + 40) / 0.25), np.floor((np.asarray(lon, float) % 360) / 0.25)
    ok = (iy >= 0) & (iy < world.LAT.size)
    return np.where(ok, np.where(ok, iy, 0) * world.LON.size + np.minimum(ix, world.LON.size - 1), -1).astype(int)


def fetch(cfg: Config, workers: int = 4) -> list[str]:
    out = cfg.path("raw") / floats.FOLDER
    out.mkdir(parents=True, exist_ok=True)

    def one(job) -> str:
        dac, wmo = job
        f = out / f"{wmo}_Sprof.nc"
        if f.exists():
            return ""
        for _ in range(3):
            try:
                with requests.get(f"{floats.SERVER}/dac/{dac}/{wmo}/{wmo}_Sprof.nc", stream=True, timeout=120) as q:
                    q.raise_for_status()
                    with open(f.with_suffix(".part"), "wb") as h:
                        for c in q.iter_content(1 << 18):
                            h.write(c)
                    if int(q.headers.get("Content-Length", 0)) not in (0, f.with_suffix(".part").stat().st_size):
                        raise requests.ConnectionError("cut short")
                f.with_suffix(".part").rename(f)
                return ""
            except requests.RequestException as e:
                last = type(e).__name__
        return f"{wmo}: {last}"

    with ThreadPoolExecutor(workers) as pool:
        return [e for e in pool.map(one, sorted(set(zip(*(index(cfg)[c] for c in ("dac", "wmo")))))) if e]


# ---------------------------------------------------------------- one float

def smooth(v: np.ndarray) -> np.ndarray:
    """Running median of five measured values: single spikes are large particles, not phytoplankton."""
    k = np.flatnonzero(np.isfinite(v))
    out = np.full(v.shape, np.nan)
    if k.size >= 5:
        w = np.lib.stride_tricks.sliding_window_view(np.pad(v[k], 2, mode="edge"), 5)
        out[k] = np.median(w, axis=1)
    return out


def glow(p, t, s, c, day: bool) -> np.ndarray:
    """Chlorophyll of one profile, not below what the sensor can tell and, by day, without the dimming by the sun."""
    c = np.where(np.isfinite(c), np.maximum(c, floats.LIMIT), np.nan)
    if not day:
        return c
    mld = floats.mixed_layer(p, t, s)
    return floats.undo_quenching(p, c, mld) if np.isfinite(mld) else np.full_like(c, np.nan)


def layers(p, t, s, c, b, day: bool) -> dict[str, float]:
    """Mean chlorophyll and scatter of 0-20 m and 0-200 m of one profile, sorted by depth, on their own scale."""
    c = glow(p, t, s, c, day)
    b, top = smooth(np.where(b > 0, b, np.nan)), p <= floats.SURFACE
    n, m = int((np.isfinite(c) & top).sum()), int((np.isfinite(b) & top).sum())
    return {"chl20": float(np.nanmean(c[top])) if n >= 2 else np.nan, "chl200": floats.upper_mean(p, c, DEEP),
            "bbp20": float(np.nanmean(b[top])) if m >= 2 else np.nan, "bbp200": floats.upper_mean(p, b, DEEP)}


def casts(path: Path, kinds: tuple[str, ...]):
    """Every profile of a float within 40 degrees of the equator that has a value of one of the kinds, sorted by depth: time, place, whether the sun
    is up, depths, and the values with a good mark. Adjusted values only; temperature and salt as measured where there are none."""
    physics = ("TEMP", "PSAL")
    with xr.open_dataset(path, decode_times=False) as ds:
        ds = ds[[v for v in ds.data_vars if v.split("_")[0] in ("PRES", *physics, *kinds, "JULD", "LATITUDE", "LONGITUDE")]].load()

        def field(name: str, i: int) -> np.ndarray:
            for v in (f"{name}_ADJUSTED", *([name] if name in physics else [])):
                if v in ds and np.isfinite(ds[v].values[i]).any():
                    return np.where(np.isin(ds[f"{v}_QC"].values[i].astype(str), floats.GOOD), ds[v].values[i], np.nan).astype(float)
            return np.full(ds["PRES"].shape[1], np.nan)

        when = pd.Timestamp("1950-01-01") + pd.to_timedelta(ds["JULD"].values, unit="D")
        lat, lon = ds["LATITUDE"].values.astype(float), ds["LONGITUDE"].values.astype(float)
        high = floats.sun_height(when.fillna(pd.Timestamp("2000-01-01")), np.nan_to_num(lat), np.nan_to_num(lon))
        for i in range(ds.sizes["N_PROF"]):
            if pd.isna(when[i]) or not (abs(lat[i]) < 40 and np.isfinite(lon[i]) and stage.FIRST <= when[i].year <= stage.LAST):
                continue
            v = {k: field(k, i) for k in kinds}
            if not any(np.isfinite(x).any() for x in v.values()):
                continue
            v |= {k: field(k, i) for k in physics if k not in v}
            p = np.where(np.isfinite(ds["PRES"].values[i]), ds["PRES"].values[i], np.inf).astype(float)
            o = np.argsort(p, kind="stable")
            yield {"wmo": path.name.split("_")[0], "time": when[i], "lat": lat[i], "lon": lon[i] % 360}, bool(high[i] > 0), p[o], {k: x[o] for k, x in v.items()}


def read_float(path: Path) -> pd.DataFrame:
    """Chlorophyll and scatter of both layers for every profile of one float."""
    return pd.DataFrame([where | layers(p, v["TEMP"], v["PSAL"], v["CHLA"], v["BBP700"], day) for where, day, p, v in casts(path, ("CHLA", "BBP700"))])


def profiles(cfg: Config, workers: int = 6, name: str = "profiles", read=read_float) -> pd.DataFrame:
    f = OUT / f"{name}.parquet"
    if f.exists():
        return pd.read_parquet(f)
    files = [p for w in sorted(set(index(cfg)["wmo"])) if (p := cfg.path("raw") / floats.FOLDER / f"{w}_Sprof.nc").exists()]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        d = pd.concat([x for x in pool.map(read, files) if len(x)], ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_parquet(f, index=False)
    return d


def contrast(d: pd.DataFrame) -> dict[str, float]:
    """How many times as much a cubic metre of 0-200 m holds as one of 0-20 m: chlorophyll and scatter, geometric mean over the floats. It tells what
    mixing alone would do to the surface."""
    out = {}
    for y in ("chl", "bbp"):
        ratio = np.log10(d[f"{y}200"].where(d[f"{y}200"] > 0) / d[f"{y}20"].where(d[f"{y}20"] > 0))
        out[y] = float(10 ** ratio.groupby(d["wmo"]).mean().mean())
    return out


# ---------------------------------------------------------------- every float as a line through the periods

def paths(d: pd.DataFrame, logs: tuple[str, ...] = LAYERS, plain: tuple[str, ...] = ()) -> dict[str, np.ndarray]:
    """Floats x periods: the mean of each measure (as log10, or as it is) and the place (interpolated over up to three periods without a profile)."""
    d = d.assign(t=stage.period_of(d["time"]))
    d = d[d["t"] >= 0].copy()
    for k in logs:
        d[k] = np.log10(d[k].where(d[k] > 0))
    names, T = np.sort(d["wmo"].unique()), stage.YEARS * stage.SLOTS
    out = {k: np.full((names.size, T), np.nan) for k in ("lat", "lon", *logs, *plain)}
    for i, (_, q) in enumerate(d.groupby("wmo", sort=True)):
        q = q.sort_values("time")
        q = q.assign(lon=np.degrees(np.unwrap(np.radians(q["lon"].to_numpy()))))
        m = q.groupby("t")[list(out)].mean()
        for k in out:
            out[k][i, m.index] = m[k]
        t = m.index.to_numpy()
        for a, b in zip(t[:-1], t[1:]):
            if 1 < b - a <= MAX_HOLE + 1:
                for k in ("lat", "lon"):
                    out[k][i, a + 1:b] = np.interp(np.arange(a + 1, b), (a, b), out[k][i, [a, b]])
    return out | {"wmo": names}


def surroundings(z: dict) -> dict[str, np.ndarray]:
    """At each float's place and period: the ocean, the cell's column there, h, the satellite's value and its normal, once without the two
    extremes (``run.clean``) and once as planned."""
    where = np.full(world.LAT.size * world.LON.size, -1)
    T = z["lat"].shape[1]
    cell = np.where(np.isfinite(z["lat"]), cell_of(np.nan_to_num(z["lat"], nan=99.0), np.nan_to_num(z["lon"])), -1)
    out = {k: np.full(cell.shape, np.nan) for k in ("h", "chl_normal", "bbp_normal", "chl_planned", "bbp_planned", "sat_chl", "sat_bbp")}
    out |= {"ocean": np.full(cell.shape, -1), "col": np.full(cell.shape, -1)}
    t, slot = np.arange(T), np.arange(T) % stage.SLOTS
    for i, name in enumerate(world.BASINS):
        d = stage.load(name)
        where[:] = -1
        where[d["cell"][:int(d["inner"])]] = np.arange(int(d["inner"]))
        f, k = np.nonzero((cell >= 0) & (where[np.maximum(cell, 0)] >= 0))
        j = where[cell[f, k]]
        out["ocean"][f, k], out["col"][f, k] = i, j
        out["h"][f, k] = d["hot"][k, j]
        for y in ("chl", "bbp"):
            own = np.load(stage.folder(name) / "normal" / f"{y}_free.npz")["own"]
            out[f"{y}_planned"][f, k] = d[f"{y}_normal"][slot[k], j]
            out[f"{y}_normal"][f, k] = out[f"{y}_planned"][f, k] - own[slot[k], j]
            out[f"sat_{y}"][f, k] = d[y][k, j] + d[f"{y}_normal"][slot[k], j]
    out["month"] = np.broadcast_to(stage.calendar().month.to_numpy() - 1, cell.shape).copy()
    out["year"] = np.broadcast_to(t // stage.SLOTS, cell.shape).copy()
    return out


def at_places(x: dict, key: str, shift: int = 0, moved: int = 0) -> np.ndarray:
    """A variable of the stage at the float's cell, ``shift`` periods later, taken from ``moved`` years on (in a circle). Before 1998: NaN."""
    T = x["ocean"].shape[1]
    out = np.full(x["ocean"].shape, np.nan)
    for i, name in enumerate(world.BASINS):
        f, t = np.nonzero(x["ocean"] == i)
        u = t + shift
        ok = (u >= 0) & (u < T)
        f, t, u = f[ok], t[ok], (u[ok] - stage.SLOTS * moved) % T
        out[f, t] = np.load(stage.folder(name) / f"{key}.npy", mmap_mode="r")[u, x["col"][f, t]]
    return out


def events(x: dict) -> tuple[dict, dict]:
    """Distances to storms and heatwave days along the paths, as they were and from every wrong year; under "rings" the storm history of the cell."""
    near = {k: at_places(x, "near", moved=k) for k in (0, *MOVES)}
    near["rings"] = [B.ring_of(np.nan_to_num(at_places(x, "near", -lag), nan=np.inf)) for lag in range(B.LAGS)]
    return near, {k: at_places(x, "hot", moved=k) for k in (0, *MOVES)}


def reach(names: list[str]) -> tuple[float, np.ndarray, float]:
    """Area x days a year in heatwaves, and after passages (rings x lags), of these oceans together, from the satellite part; and their area."""
    from picopast.two_extremes.run import exposures

    e = [exposures(n) for n in names]
    return sum(q[0].sum() for q in e) / stage.YEARS, sum(q[1].sum(axis=0) for q in e) / stage.YEARS, sum(q[2] for q in e)


# ---------------------------------------------------------------- the two regressions

def by_year(X: np.ndarray, y: np.ndarray, year: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    A, b = np.zeros((stage.YEARS, X.shape[1], X.shape[1])), np.zeros((stage.YEARS, X.shape[1]))
    for k in np.unique(year):
        q = X[year == k]
        A[k], b[k] = q.T @ q, q.T @ y[year == k]
    return A, b


def draws(A: np.ndarray, b: np.ndarray, first: int, n_boot: int) -> np.ndarray:
    """The first coefficients for the data as they are and for draws of the years that have any."""
    years = np.flatnonzero(np.einsum("kii->k", A) > 0)
    W = B.weights(years.size, n_boot)
    tiny = 1e-7 * np.einsum("kii->i", A[years]).max() * np.eye(A.shape[1])
    return np.array([np.linalg.solve(np.tensordot(w, A[years], 1) + tiny, w @ b[years])[:first] for w in W])


def dummies(k: np.ndarray) -> np.ndarray:
    return (k[:, None] == np.unique(k)[None]).astype(float)


def heat_rows(z: dict, x: dict, measure: str, use: np.ndarray, rings: list[np.ndarray], h: np.ndarray, more: tuple[str, ...] = ()) -> tuple:
    """Design, value, float and period: h, the storm history, the float's own level, ocean x month, the satellite's normal (a slope per ocean) and,
    if asked for, further measures of the same float and period."""
    y = (x if measure.startswith("sat") else z)[measure]
    normal = x[f"{MEASURES.get(measure, 'chl')}_normal"]
    ok = use & np.isfinite(y) & np.isfinite(h) & np.isfinite(normal)
    ok &= (np.isfinite(y) & (x["ocean"] >= 0)).sum(axis=1, keepdims=True) >= MIN_PERIODS
    f, t = np.nonzero(ok)
    o, m = x["ocean"][f, t], x["month"][f, t]
    past = np.concatenate([(rings[lag][f, t][:, None] == np.arange(3)[None]).astype(float) for lag in range(B.LAGS)], axis=1)
    X = np.column_stack([h[f, t], past, dummies(f), dummies(12 * o + m), dummies(o) * normal[f, t][:, None], *(z[k][f, t] for k in more)])
    return X, y[f, t], f, t


def lift_rows(z: dict, x: dict, measure: str, use: np.ndarray, lag: int, near: np.ndarray, real: np.ndarray | None = None,
              more: tuple[str, ...] = (), state: tuple[str, ...] = ()) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Passages (three rings) and storm-free water, followed along each float's path; plus the number of passages. ``more``: further measures, each
    as it is at t+lag and, like the value itself, as it was before. ``state``: the measures that stand for the state before, if not the value itself."""
    y, normal = (x if measure.startswith("sat") else z)[measure], x[f"{MEASURES.get(measure, 'chl')}_normal"]
    F, T = y.shape
    t = np.arange(2, T - lag)
    known = ~np.isnan(near)                                                             # infinite: no storm; NaN: the float's place is not known
    span = np.nan_to_num(np.stack([near[:, t + k] for k in range(-2, lag + 1)]), nan=0.0, posinf=np.inf)       # nearest storm from t-2 to t+lag
    seen = np.all([known[:, t + k] for k in range(-2, lag + 1)], axis=0)
    others = np.delete(span, 2, axis=0).min(axis=0)
    ring = B.ring_of(span[2])
    hit, quiet = (ring >= 0) & (others > max(B.RINGS)), span.min(axis=0) > B.FAR_KM
    if real is not None:
        free = np.nan_to_num(np.stack([real[:, t + k] for k in range(-2, lag + 1)]), nan=0.0, posinf=np.inf).min(axis=0) > B.FAR_KM
        hit, quiet = hit & free, quiet & free

    def before(v: np.ndarray) -> np.ndarray:
        two = np.stack([v[:, t - 1], v[:, t - 2]])
        n = np.isfinite(two).sum(axis=0)
        return np.where(n > 0, np.nansum(two, axis=0) / np.maximum(n, 1), np.nan)

    pre = [before(z[q]) for q in state] or [before(y)]
    change = normal[:, t + lag] - 0.5 * (normal[:, t - 1] + normal[:, t - 2])
    ok = (hit | quiet) & seen & use[:, t] & np.isfinite(y[:, t + lag]) & np.isfinite(pre).all(axis=0) & np.isfinite(change) & np.isfinite(x["h"][:, t - 1])
    f, k = np.nonzero(ok)
    r, o, m = ring[f, k], x["ocean"][f, t[k]], x["month"][f, t[k]]
    X = np.column_stack([(r[:, None] == np.arange(3)[None]) & hit[f, k][:, None], *(q[f, k] for q in pre), x["h"][f, t[k] - 1], change[f, k], dummies(12 * o + m),
                         *(v for q in more for v in (z[q][f, t[k] + lag], before(z[q])[f, k]))]).astype(float)
    return X, y[f, t[k] + lag], x["year"][f, t[k]], int(hit[f, k].sum())


def effects(z: dict, x: dict, near: dict, hot: dict, measure: str, use: np.ndarray, n_boot: int = 0, more: tuple[str, ...] = (), moves: tuple | None = None,
            state: tuple[str, ...] = ()) -> dict:
    """Both effects of one measure as they are, and 27 times from the wrong year. ``near``: moved years -> distances along the path (its
    history in the cell under "rings", one array per lag); ``hot``: moved years -> h; ``more``: further measures as terms of both regressions;
    ``state``: see lift_rows."""
    n_boot, moves = n_boot or B.N_BOOT, MOVES if moves is None else moves
    X, y, f, t = heat_rows(z, x, measure, use, near["rings"], hot[0], more)
    year = x["year"][f, t]
    beta = draws(*by_year(X, y, year), 1, n_boot)[:, 0]
    heat_moved = []
    for k in moves:
        X[:, 0] = hot[k][f, t]
        heat_moved.append(draws(*by_year(X, y, year), 1, 0)[0, 0])
    theta, theta_moved, n = [], [], []
    for lag in range(B.LAGS):
        X1, y1, year1, hits = lift_rows(z, x, measure, use, lag, near[0], more=more, state=state)
        theta.append(draws(*by_year(X1, y1, year1), 3, n_boot))
        n.append(hits)
        theta_moved.append([draws(*by_year(*lift_rows(z, x, measure, use, lag, near[k], near[0], more, state)[:3]), 3, 0)[0] for k in moves])
    return {"beta": beta, "heat_moved": np.array(heat_moved), "theta": np.stack(theta, axis=2), "theta_moved": np.array(theta_moved).reshape(B.LAGS, len(moves), 3).transpose(1, 2, 0),
            "values": int(y.size), "floats": int(np.unique(f).size), "passages": n}


def numbers(e: dict, H: float, S: np.ndarray, waters: float) -> dict:
    """The balance in the water with the satellite's areas and days per year (S: rings x lags)."""
    from picopast.two_extremes.run import wrong

    gain, moved = (e["theta"] * S).sum(axis=(1, 2)), (e["theta_moved"] * S).sum(axis=(1, 2))
    widen = wrong(e["beta"], e["heat_moved"]), wrong(gain, moved)
    beta, gain = (d[0] + (d - d[0]) * w for d, w in ((e["beta"], widen[0]), (gain, widen[1])))
    loss = -beta * H
    r = np.where(loss > 0, gain / np.where(loss > 0, loss, 1.0), np.inf)
    lo, hi = np.percentile(r[1:], [2.5, 97.5], method="inverted_cdf")
    out = {"beta": B.summary(beta), "gain": B.summary(gain), "loss": B.summary(loss), "net": B.summary(gain - loss), "cyclone": B.summary(gain / S.sum()),
           "share": {"estimate": float(r[0]), "lo": float(lo), "hi": float(hi)}, "widen": widen, "values": e["values"], "floats": e["floats"],
           "passages": e["passages"], "theta": [[B.summary(e["theta"][:, r, k]) for k in range(B.LAGS)] for r in range(3)]}
    out["readable"] = bool(out["loss"]["lo"] > 0 and out["gain"]["lo"] > 0)
    early, early_moved = ((v[:, :, :3] * S[:, :3]).sum(axis=(1, 2)) / S[:, :3].sum() for v in (e["theta"], e["theta_moved"]))
    out["cyclone_first_24_days"] = B.summary(early, wrong(early, early_moved))
    return out


_mine: dict = {}


def _start(shared: dict) -> None:
    _mine.update(shared)


def _one(job) -> tuple[str, str, dict]:
    measure, which = job
    x = _mine["x"]
    if which == AS_PLANNED:
        x = x | {f"{y}_normal": x[f"{y}_planned"] for y in ("chl", "bbp")}
    return measure, which, effects(_mine["z"], x, _mine["near"], _mine["hot"], measure, _mine["parts"][which])


def run(cfg: Config, workers: int = 6) -> dict:
    z = paths(profiles(cfg))
    x = surroundings(z)
    near, hot = events(x)
    inside, home = x["ocean"] >= 0, list(world.BASINS).index("North Indian")
    parts = {"six oceans": inside, "without the North Indian": inside & (x["ocean"] != home), "North Indian": inside & (x["ocean"] == home), AS_PLANNED: inside}
    all_six, tested = list(world.BASINS), [n for n in world.BASINS if n != "North Indian"]
    areas = {w: reach(names) for w, names in (("six oceans", all_six), ("without the North Indian", tested), ("North Indian", ["North Indian"]))}
    areas[AS_PLANNED] = areas["six oceans"]
    res: dict = {w: {} for w in parts}
    shared = {"z": z, "x": x, "near": near, "hot": hot, "parts": parts}
    with ProcessPoolExecutor(workers, get_context("spawn"), _start, (shared,)) as pool:
        for measure, which, got in pool.map(_one, [(m, w) for w in parts for m in MEASURES]):
            res[which][measure] = numbers(got, *areas[which])
    res["floats_per_ocean"] = {n: int((x["ocean"] == i).any(axis=1).sum()) for i, n in enumerate(world.BASINS)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "water.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    c = load_config(None)
    if len(sys.argv) > 1 and sys.argv[1] == "fetch":
        bad = fetch(c)
        print(f"{len(bad)} failed", *bad, sep="\n")
    else:
        for which, r in run(c).items():
            if which != "floats_per_ocean":
                for m, q in r.items():
                    print(f"{which} {m}: heat {q['beta']['estimate']:+.3f} [{q['beta']['lo']:+.3f}, {q['beta']['hi']:+.3f}], cyclone {q['cyclone']['estimate']:+.3f} "
                          f"[{q['cyclone']['lo']:+.3f}, {q['cyclone']['hi']:+.3f}], share {q['share']['estimate']:.2f} [{q['share']['lo']:.2f}, {q['share']['hi']:.2f}]")
