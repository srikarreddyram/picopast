"""Does the picoeukaryote index work in other seas?

Rules: ``docs/accuracy_preregistration.md``, Part C (committed 2026-12-28, details settled the same day, both before any
score). Three seas in the PACE years: the Arabian Sea, the Bay of Bengal and the South China Sea, which no model of ours
has ever seen. The yardstick is our own PACE estimate (MOANA) in each sea: a model, not a count.

- C1: the model as it is (learned in the two Indian seas), scored in all three.
- C2: one sea teaches another, with colour and light only.

    picopast other-seas            # South China Sea maps, table, scores, report
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import new_inputs as N
from picopast import reconstruct as R
from picopast.config import Config, load_config
from picopast.confusion import OUT, draws, matrix

SEAS = ("Arabian Sea", "Bay of Bengal", "South China Sea")
HOME, AWAY = SEAS[:2], SEAS[2]
SCS_CONFIG = "config/picopast_scs.yaml"
PER_SEA, SEED, SPLIT_LON = 5000, 0, 77.5
SCS_LIMITS = (0.0, 23.0, 105.0, 121.0)
#: the line along Palawan (lat, lon): the Sulu Sea lies east of it, the Celebes Sea east of 116.75°E south of it
PALAWAN = ((7.0, 116.75), (8.0, 117.05), (8.4, 117.2), (9.8, 118.6), (11.2, 119.4), (12.2, 120.0), (13.5, 120.4), (13.8, 120.6))
COLOUR = [f for f in N.PRESENT if f not in ("lat", "lon", "doy_sin", "doy_cos")]
SEASON = COLOUR + ["doy_sin", "doy_cos"]
#: name -> (seas it learns from, its inputs)
MODELS = {"as it is": (HOME, N.PRESENT), "as it is, taught in the South China Sea": ((AWAY,), N.PRESENT),
          **{f"colour, {s}": ((s,), COLOUR) for s in SEAS}, **{f"colour and season, {s}": ((s,), SEASON) for s in SEAS}}
RHO, RIGHT = 0.40, 0.60


# ---------------------------------------------------------------- the South China Sea

def scs_mask(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Pixels of the South China Sea box that count: inside the limits, west of the line along Palawan."""
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    y, x = np.array(PALAWAN).T
    edge = np.interp(la, y, x, left=x[0], right=np.inf)            # south of the line its first point applies, north of it none
    a, b, c, d = SCS_LIMITS
    return (la >= a) & (la <= b) & (lo >= c) & (lo <= d) & (lo <= edge)


def scs_offshore(cfg: Config, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """At least 25 km from land by the CMC land mask, which was cut wider than the box."""
    from picopast.moana.track_run import offshore_mask

    with xr.open_dataset(cfg.path("raw") / "cmc_mask.nc") as ds:
        water = (ds["mask"].fillna(0).astype(int) & 1) > 0
        return offshore_mask(water, lat, lon, cfg["grid"]["coast_mask_km"]) & scs_mask(lat, lon)


def oisst_mean(cfg: Config, start: pd.Timestamp, end: pd.Timestamp) -> xr.DataArray:
    """OISST mean over the days of a period, deg C."""
    parts = []
    for y in range(start.year, end.year + 1):
        with xr.open_dataset(cfg.path("raw") / "oisst" / f"oisst_v2.1_box_{y}.nc") as ds:
            parts.append(ds["sst"].sel(time=slice(start, end + pd.Timedelta(hours=23))).load())
    return xr.concat(parts, "time").mean("time")


def _scs_file(path: Path) -> Path | None:
    from picopast.moana import box_run

    cfg = load_config(SCS_CONFIG)
    start, end, _ = box_run.scene_period(path)
    return box_run.run_file(cfg, path, sst=oisst_mean(cfg, start, end), sst_name="NOAA OISST v2.1, mean of the period")


def scs_maps(workers: int = 4) -> list[Path]:
    """MOANA for every South China Sea file on disk; finished maps are kept."""
    from concurrent.futures import ProcessPoolExecutor

    cfg = load_config(SCS_CONFIG)
    files = sorted((cfg.path("raw") / "pace_rrs").glob("PACE_OCI.*.L3m.8D.AOP.*.box.nc"))
    with ProcessPoolExecutor(workers) as pool:
        return [p for p in pool.map(_scs_file, files) if p]


def sst_choice(cfg: Config, every: int = 8) -> dict:
    """How far OISST instead of CMC changes the choice of pixels, measured on our own box (one period in `every`)."""
    from picopast.moana import box_run

    lat, lon, offshore = R._grid_and_offshore(cfg)
    cmc, n = box_run._cmc_files(cfg), np.zeros(4)
    files = sorted((cfg.path("raw") / "pace_rrs").glob("PACE_OCI.*.L3m.8D.AOP.*.box.nc"))[::every]
    luts_weight = None
    for f in files:
        start, end, _ = box_run.scene_period(f)
        old = cfg.path("interim") / "moana" / "operational" / "8D" / f"moana_{start:%Y%m%d}.nc"
        sst = box_run.sst_for_period(cfg, start, end, cmc)
        if sst is None or not old.exists():
            continue
        from picopast.grid import nearest_to_grid
        from picopast.moana.algorithm import load_luts

        luts_weight = luts_weight or load_luts().sst_coef
        with xr.open_dataset(old) as ds:
            cells = {g: ds[g].values[0].astype(float) for g in R.GROUPS}
            flags = ds["flags"].values[0]
        a, b = (nearest_to_grid(x, lat, lon).transpose("lat", "lon").values for x in (sst, oisst_mean(cfg, start, end)))
        with np.errstate(invalid="ignore", divide="ignore"):
            pro = cells["pro"] + luts_weight * (np.log10(b) - np.log10(a))    # the only place where temperature enters
        new_flags = np.where(np.isfinite(pro), (flags & ~np.uint8(1)) | (pro < 0), flags)
        was = R.usable_pixels(flags, cells, cfg["reconstruction"]["valid_range"]) & offshore
        now = R.usable_pixels(new_flags, {**cells, "pro": pro}, cfg["reconstruction"]["valid_range"]) & offshore
        n += [was.sum(), now.sum(), (was & now).sum(), (was | now).sum()]
    return {"periods": len(files), "cmc": int(n[0]), "oisst": int(n[1]), "in_both": float(n[2] / n[3])}


# ---------------------------------------------------------------- the pixels

def _sample(cfg: Config, path: Path, seas: dict[str, np.ndarray], lat, lon, rng) -> list[pd.DataFrame]:
    """Up to PER_SEA pixels per sea of one period where PACE and VIIRS both have a value."""
    with xr.open_dataset(path) as ds:
        start, end = pd.Timestamp(ds.attrs["period_start"]), pd.Timestamp(ds.attrs["period_end"])
        cells = {g: ds[g].values[0] for g in R.GROUPS}
        usable = R.usable_pixels(ds["flags"].values[0], cells, cfg["reconstruction"]["valid_range"])
    try:
        v = R.load_viirs(cfg, "snpp", start)
    except ValueError:                                             # a VIIRS band or sunlight is missing for this period
        return []
    ok = usable & R._inputs_valid(v, np.zeros_like(v["par"]))
    out, mid = [], start + (end - start) / 2
    for sea, m in seas.items():
        idx = np.flatnonzero((ok & m).ravel())
        n_all = idx.size
        if n_all > PER_SEA:
            idx = np.sort(rng.choice(idx, PER_SEA, replace=False))
        if not idx.size:
            continue
        iy, ix = np.unravel_index(idx, ok.shape)
        df = R.features({k: a.ravel()[idx] for k, a in v.items()}, np.zeros(idx.size, np.float32), lat[iy], lon[ix], mid)
        for g in R.GROUPS:
            df[g] = R.to_target(g, cells[g].ravel()[idx]).astype(np.float32)
        out.append(df.assign(sea=sea, time=start, month=mid.month, seen=n_all))
    return out


def _pixels(cfg: Config, files: list[Path], seas) -> list[pd.DataFrame]:
    """The samples of one box. ``seas(lat, lon)`` gives the mask of every sea in it."""
    rng = np.random.default_rng(SEED)
    with xr.open_dataset(files[0]) as ds:
        lat, lon = ds["lat"].values, ds["lon"].values
    masks = seas(lat, lon)
    return [part for f in files for part in _sample(cfg, f, masks, lat, lon, rng)]


def _maps(cfg: Config) -> list[Path]:
    return sorted((cfg.path("interim") / "moana" / "operational" / "8D").glob("moana_*.nc"))


def _home(cfg: Config):
    def seas(lat, lon):
        offshore = R._grid_and_offshore(cfg)[2]
        west = np.broadcast_to(lon < SPLIT_LON, offshore.shape)
        return {HOME[0]: offshore & west, HOME[1]: offshore & ~west}
    return seas


def home_pixels(cfg: Config) -> pd.DataFrame:
    """The samples of the two Indian seas alone, every period of the PACE years (cached until there are more maps)."""
    files, out = _maps(cfg), OUT / "home_pixels.parquet"
    if out.exists() and (t := pd.read_parquet(out)).attrs.get("maps") == len(files):
        return t
    t = pd.concat(_pixels(cfg, files, _home(cfg)), ignore_index=True)
    t.attrs["maps"] = len(files)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out, index=False)
    return t


def table(cfg: Config, refresh: bool = False) -> pd.DataFrame:
    """The pixels of all three seas, one sample per sea and period (cached until the South China Sea has more maps)."""
    out, info = OUT / "other_seas_pixels.parquet", OUT / "other_seas_pixels.json"
    scs = load_config(SCS_CONFIG)
    key = [len(_maps(c)) for c in (cfg, scs)]
    if out.exists() and info.exists() and not refresh and json.loads(info.read_text()) == key:
        return pd.read_parquet(out)
    parts = _pixels(cfg, _maps(cfg), _home(cfg)) + _pixels(scs, _maps(scs), lambda lat, lon: {AWAY: scs_offshore(scs, lat, lon)})
    t = pd.concat(parts, ignore_index=True)
    common = set.intersection(*(set(t.loc[t["sea"] == s, "time"]) for s in SEAS))      # periods seen in all three seas
    t = t[t["time"].isin(common)].reset_index(drop=True)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out, index=False)
    info.write_text(json.dumps(key))
    return t


# ---------------------------------------------------------------- scores out of time

def estimates(t: pd.DataFrame, group: str = "peuk") -> pd.DataFrame:
    """Every model's estimate of every pixel in periods it never saw, with the middle values of its training periods."""
    y, sea = t[group].to_numpy(float), t["sea"].to_numpy()
    out = {"truth": y, "sea": sea, "time": t["time"].to_numpy()}
    cols = [*MODELS, "season"]
    for c in cols:
        out[c], out[f"{c} middle"] = np.full(len(t), np.nan), np.full(len(t), np.nan)
    out["truth middle"] = np.full(len(t), np.nan)
    for tr, te in N.time_parts(t["time"].values):
        for s in SEAS:
            a, b = tr[sea[tr] == s], te[sea[te] == s]
            out["truth middle"][b] = out["season middle"][b] = np.median(y[a])
            out["season"][b] = R.SeasonalClimatology().fit(t.iloc[a], y[a]).predict(t.iloc[b])
        for name, (teachers, inputs) in MODELS.items():
            fit = tr[np.isin(sea[tr], teachers)]
            m = R._lgbm().fit(t.iloc[fit][inputs], y[fit])
            out[name][te] = m.predict(t.iloc[te][inputs])
            own = m.predict(t.iloc[tr][inputs])                    # what it says in the training periods, sea by sea
            for s in SEAS:
                out[f"{name} middle"][te[sea[te] == s]] = np.median(own[sea[tr] == s])
    return pd.DataFrame(out)


def rho_interval(x: np.ndarray, y: np.ndarray, block: np.ndarray, W: np.ndarray) -> dict:
    """Spearman's rho with the runs of periods redrawn and the ranks kept fixed (`W`: row 0 is the data)."""
    from scipy.stats import rankdata

    a, b = rankdata(x), rankdata(y)
    a, b = (a - a.mean()) / a.std(), (b - b.mean()) / b.std()
    k = W.shape[1]
    n, sa, sb, saa, sbb, sab = (W @ np.bincount(block, v, minlength=k) for v in (np.ones_like(a), a, b, a * a, b * b, a * b))
    return N.interval((n * sab - sa * sb) / np.sqrt((n * saa - sa ** 2) * (n * sbb - sb ** 2)))


def score(e: pd.DataFrame, model: str, sea: str, n_boot: int = 2000) -> dict:
    """One model in one sea: agreement in rank, error against the sea's own season, and the zone."""
    q = e[(e["sea"] == sea) & np.isfinite(e[model])]
    y, p, s = (q[c].to_numpy(float) for c in ("truth", model, "season"))
    block = pd.factorize(q["time"], sort=True)[0] // N.RUN
    W = draws(int(block.max()) + 1, n_boot)
    e1, es = (W @ np.bincount(block, (v - y) ** 2, minlength=W.shape[1]) for v in (p, s))
    up = y > q["truth middle"].to_numpy()

    def zone(name, guess):
        return matrix(name, "seas", up, guess, block, yes="above the middle value", truth="PACE estimate (a model, not a count)",
                      guess="VIIRS model", unit="pixels of 4.6 km", blocks="32-day blocks",
                      rivals={"the season alone": s > q["season middle"].to_numpy()}, n_boot=n_boot)

    own, fixed = zone("own", p > q[f"{model} middle"].to_numpy()), zone("fixed", p > q["truth middle"].to_numpy())
    r = {"pixels": len(q), "periods": int(q["time"].nunique()), "rho": rho_interval(p, y, block, W),
         "rho_season": rho_interval(s, y, block, W), "skill": N.interval(1 - np.sqrt(e1 / es)), "rmse": float(np.sqrt(np.mean((p - y) ** 2))),
         "bias": float(np.mean(p - y)), "zone": vars(own) | {"base": own.base, "constant": own.constant}, "right": own.score["right"],
         "balanced": own.score["balanced"], "fixed_right": fixed.score["right"], "fixed_balanced": fixed.score["balanced"],
         "season_right": own.rivals["the season alone"]["right"], "season_balanced": own.rivals["the season alone"]["balanced"]}
    r["carries_over"] = bool(r["rho"]["estimate"] >= RHO and r["rho"]["lo"] > 0 and r["balanced"]["estimate"] >= RIGHT and r["balanced"]["lo"] > 0.5)
    return r


def example(cfg: Config, t: pd.DataFrame, group: str = "peuk") -> dict:
    """The South China Sea in the period with the most pixels seen by both satellites: PACE's estimate beside that of the model
    as it is, fitted without this sea and without the months around this period. Both as SD above the sea's middle value."""
    scs, when, sea, y = load_config(SCS_CONFIG), t["time"].to_numpy(), t["sea"].to_numpy(), t[group].to_numpy(float)
    start = pd.Timestamp(t[sea == AWAY].groupby("time")["seen"].first().idxmax())
    teachers, inputs = MODELS["as it is"]
    tr = next(a for a, b in N.time_parts(when) if (when[b] == np.datetime64(start)).any())
    fit, there = tr[np.isin(sea[tr], teachers)], tr[sea[tr] == AWAY]
    m = R._lgbm().fit(t.iloc[fit][inputs], y[fit])
    with xr.open_dataset(scs.path("interim") / "moana" / "operational" / "8D" / f"moana_{start:%Y%m%d}.nc") as ds:
        lat, lon, end = ds["lat"].values, ds["lon"].values, pd.Timestamp(ds.attrs["period_end"])
        cells = {g: ds[g].values[0] for g in R.GROUPS}
        ok = R.usable_pixels(ds["flags"].values[0], cells, scs["reconstruction"]["valid_range"])
    v = R.load_viirs(scs, "snpp", start)
    ok = ok & R._inputs_valid(v, np.zeros_like(v["par"])) & scs_offshore(scs, lat, lon)
    iy, ix = np.nonzero(ok)
    X = R.features({k: a[ok] for k, a in v.items()}, np.zeros(iy.size, np.float32), lat[iy], lon[ix], start + (end - start) / 2)
    truth, guess, sd = np.full(ok.shape, np.nan), np.full(ok.shape, np.nan), float(y[there].std())
    truth[ok] = (R.to_target(group, cells[group][ok]) - np.median(y[there])) / sd
    guess[ok] = (m.predict(X[inputs]) - np.median(m.predict(t.iloc[there][inputs]))) / sd
    np.savez_compressed(OUT / "other_seas_example.npz", truth=truth.astype(np.float32), guess=guess.astype(np.float32), lat=lat, lon=lon)
    both = np.isfinite(truth)
    return {"start": f"{start:%Y-%m-%d}", "end": f"{end:%Y-%m-%d}", "pixels": int(both.sum()),
            "right": float(((truth > 0) == (guess > 0))[both].mean()), "high_truth": float((truth[both] > 0).mean()),
            "high_guess": float((guess[both] > 0).mean())}


def matrices(res: dict) -> list[dict]:
    """For the confusion-matrix report: the model as it is in each sea, and each sea taught by another."""
    out = []
    for s in SEAS:
        out.append(res["scores"]["as it is"][s]["zone"] | {
            "name": f"{s}: the model as it is", "part": "seas", "guess": "the model learned in the two Indian seas, months it never saw",
            "note": "The South China Sea was never in this model's training."})
    for teacher in SEAS:
        for s in SEAS:
            if s != teacher:
                out.append(res["scores"][f"colour, {teacher}"][s]["zone"] | {
                    "name": f"{teacher} teaches {s}", "part": "seas detail", "guess": "colour and light only, months it never saw",
                    "note": "High or low against the middle value of the model's own estimates in that sea."})
    return out


def run(cfg: Config, refresh: bool = False, group: str = "peuk") -> dict:
    t = table(cfg, refresh)
    e = estimates(t, group)
    res = {"group": group, "periods": int(t["time"].nunique()), "first": f"{t['time'].min():%Y-%m-%d}", "last": f"{t['time'].max():%Y-%m-%d}",
           "pixels": {s: int((t["sea"] == s).sum()) for s in SEAS},
           "middle": {s: float(t.loc[t["sea"] == s, group].median()) for s in SEAS},
           "spread": {s: [float(v) for v in t.loc[t["sea"] == s, group].quantile([0.1, 0.9])] for s in SEAS},
           "scores": {m: {s: score(e, m, s) for s in SEAS} for m in MODELS}}
    res["sst_choice"] = sst_choice(cfg)
    res["example"] = example(cfg, t, group) if group == "peuk" else None
    OUT.mkdir(parents=True, exist_ok=True)
    e.to_parquet(OUT / f"other_seas_estimates_{group}.parquet", index=False)
    if group == "peuk":
        (OUT / "other_seas.json").write_text(json.dumps(res | {"matrices": matrices(res)}, indent=1, default=float))
    else:
        (OUT / f"other_seas_{group}.json").write_text(json.dumps(res, indent=1, default=float))
    return res
