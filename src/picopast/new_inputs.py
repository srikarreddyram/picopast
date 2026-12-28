"""Can other satellites make the picoeukaryote index more accurate?

Rules: ``docs/accuracy_preregistration.md``, Part B (committed 2026-12-28, details settled the same day, both before any
candidate was compared). The present model learns PACE's estimate from Suomi NPP: five bands, five ratios, sunlight,
place and season. Each candidate adds something to that and is tested on the same pixels, on places and on times it never
saw. It passes if its error is at least 3% lower in both, with both paired intervals clear of zero.

    picopast new-inputs            # what is on disk; reruns only do what is new
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import reconstruct as R
from picopast.config import Config
from picopast.ingest import occci

OUT = Path("data/interim/accuracy/new_inputs")
SEED, N_PARTS, RUN = 0, 5, 4
PASS, TIE = 0.03, 0.01           # at least 3% lower error; within 1% of the best counts as equal
WINDOWS = (3, 9)
PRESENT = [f for f in R.FEATURES["A"] if f != "sst"]
SHARED = ["par", "lat", "lon", "doy_sin", "doy_cos"]
#: bands of each extra satellite, and the five of them that stand for VIIRS's 410, 443, 486, 551 and 671 nm
SATELLITES = {"aqua": ((412, 443, 469, 488, 531, 547, 555, 645, 667, 678), (412, 443, 488, 547, 667)),
              "occci": ((412, 443, 490, 510, 560, 665), (412, 443, 490, 560, 665)),
              "noaa20": ((411, 445, 489, 556, 667), (411, 445, 489, 556, 667))}
#: candidate -> (inputs shared with the present model, added sources); the order is the order of simplicity in the rules
CANDIDATES = {"neighbours": (PRESENT, ("neighbours",)), "aqua": (PRESENT, ("aqua",)), "occci": (PRESENT, ("occci",)),
              "all": (PRESENT, ("neighbours", "aqua", "occci")), "occci alone": (SHARED, ("occci",)),
              "noaa20": (PRESENT, ("noaa20",))}
INFORMATION_ONLY = ("noaa20",)
LAST = {"aqua": pd.Timestamp("2026-05-17")}      # NASA lists no later 8-day files (checked 2026-12-28)
NAMES = {"present": "Present model (Suomi NPP)", "neighbours": "+ neighbouring pixels", "aqua": "+ MODIS-Aqua",
         "occci": "+ OC-CCI", "all": "+ all three", "occci alone": "OC-CCI in place of Suomi NPP", "noaa20": "+ NOAA-20"}


# ---------------------------------------------------------------- the added inputs

def ratios(b410, b443, b486, b551, b671) -> dict[str, np.ndarray]:
    """The five ratios of the present model from any satellite's nearest bands."""
    return {"r443_551": R._log_ratio(b443, b551), "r486_551": R._log_ratio(b486, b551), "r410_443": R._log_ratio(b410, b443),
            "r671_551": R._log_ratio(b671, b551), "mbr": R._log_ratio(np.maximum(b443, b486), b551)}


def columns(source: str) -> list[str]:
    if source == "neighbours":
        return [f"rrs{b}_mean{w}" for w in WINDOWS for b in R.BANDS]
    bands, _ = SATELLITES[source]
    return [f"{source}_{b}" for b in bands] + [f"{source}_{r}" for r in ("r443_551", "r486_551", "r410_443", "r671_551", "mbr")]


def features_of(candidate: str) -> list[str]:
    if candidate == "present":
        return list(PRESENT)
    shared, sources = CANDIDATES[candidate]
    return list(shared) + [c for s in sources for c in columns(s)]


def window_mean(a: np.ndarray, size: int) -> np.ndarray:
    """Mean of the valid pixels in the size x size window around each pixel; NaN where there is none."""
    from scipy.ndimage import uniform_filter

    ok = np.isfinite(a)
    kw = {"size": size, "mode": "constant"}
    total = uniform_filter(np.where(ok, a, 0.0).astype(np.float64), **kw)
    count = uniform_filter(ok.astype(np.float64), **kw)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0.5 / size ** 2, total / count, np.nan).astype(np.float32)


def files_of(cfg: Config, source: str, start: pd.Timestamp) -> list[Path] | None:
    """The files that hold a source's bands for the period that starts on `start`; None unless all are on disk."""
    raw, stamp = cfg.path("raw"), f"{start:%Y%m%d}"
    if source == "occci":
        one = occci.file_of(cfg, start)
        return [one] if one else None
    folder, prefix = {"aqua": ("modis_aqua_rrs", "AQUA_MODIS"), "noaa20": ("viirs_noaa20_rrs", "JPSS1_VIIRS"),
                      "neighbours": ("viirs_snpp_rrs", "SNPP_VIIRS")}[source]
    bands = R.SENSOR_BANDS["snpp"] if source == "neighbours" else SATELLITES[source][0]
    found = [next((raw / folder).glob(f"{prefix}.{stamp}_*.L3m.8D.RRS.Rrs_{b}.4km.box.nc"), None) for b in bands]
    return found if all(found) else None


def fields(cfg: Config, source: str, start: pd.Timestamp) -> dict[str, np.ndarray] | None:
    """The added inputs of one period as maps on the analysis grid, or None if a file is missing."""
    files = files_of(cfg, source, start)
    if files is None:
        return None
    if source == "neighbours":
        v = R.load_viirs(cfg, "snpp", start)
        return {f"rrs{b}_mean{w}": window_mean(v[f"rrs{b}"], w) for w in WINDOWS for b in R.BANDS}
    bands, like = SATELLITES[source]
    a = {}
    if source == "occci":
        with xr.open_dataset(files[0]) as ds:
            a = {b: ds[f"Rrs_{b}"].values.astype(np.float32) for b in bands}
    else:
        for b, f in zip(bands, files):
            with xr.open_dataset(f) as ds:
                a[b] = ds[f"Rrs_{b}"].values.astype(np.float32)
    return {**{f"{source}_{b}": x for b, x in a.items()},
            **{f"{source}_{k}": x for k, x in ratios(*(a[b] for b in like)).items()}}


def on_disk(cfg: Config, source: str, starts) -> list[str]:
    return [f"{t:%Y%m%d}" for t in starts if files_of(cfg, source, t)]


def extra(cfg: Config, source: str, table: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """The added inputs at the rows of the training table (same order), and the number of periods they cover."""
    out, info = OUT / f"extra_{source}.parquet", OUT / f"extra_{source}.json"
    starts = pd.DatetimeIndex(np.sort(table["time"].unique()))
    have = on_disk(cfg, source, starts)
    if out.exists() and info.exists() and json.loads(info.read_text()) == have:
        return pd.read_parquet(out), len(have)
    lat, lon, _ = R._grid_and_offshore(cfg)
    step = cfg["grid"]["resolution_deg"]
    x = {c: np.full(len(table), np.nan, np.float32) for c in columns(source)}
    for t, rows in table.groupby("time").indices.items():
        f = fields(cfg, source, pd.Timestamp(t)) if f"{pd.Timestamp(t):%Y%m%d}" in have else None
        if f is None:
            continue
        iy = np.round((lat[0] - table["lat"].to_numpy(float)[rows]) / step).astype(int)
        ix = np.round((table["lon"].to_numpy(float)[rows] - lon[0]) / step).astype(int)
        for c in x:
            x[c][rows] = f[c][iy, ix]
    df = pd.DataFrame(x)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    info.write_text(json.dumps(have))
    return df, len(have)


# ---------------------------------------------------------------- places and times the model never saw

def time_parts(time, n_parts: int = N_PARTS, gap: int = 1):
    """Yield (train, test) rows: consecutive parts of the periods, each predicted from the others; `gap` periods on each
    side of the test part are used in neither."""
    code, starts = pd.factorize(np.asarray(time), sort=True)
    for part in np.array_split(np.arange(len(starts)), n_parts):
        near = (code >= part[0] - gap) & (code <= part[-1] + gap)
        yield np.flatnonzero(~near), np.flatnonzero((code >= part[0]) & (code <= part[-1]))


def splits(d: pd.DataFrame, block_deg: float) -> dict[str, list]:
    from picopast.splits import spatial_block_folds

    return {"places": list(spatial_block_folds(d["lat"].values, d["lon"].values, 5, block_deg)), "times": list(time_parts(d["time"].values))}


def load_table(cfg: Config, group: str) -> pd.DataFrame:
    """The training table of the record: the pixels every candidate is tested on."""
    t = pd.read_parquet(cfg.path("interim") / "reconstruct" / "training_snpp_operational.parquet")
    return t[np.isfinite(t[group])].reset_index(drop=True)


def predictions(cfg: Config, group: str, candidate: str, table: pd.DataFrame, refresh: bool = False) -> pd.DataFrame:
    """Out-of-sample estimates of one candidate on both tests (columns "places" and "times"); cached until its files change."""
    sources = () if candidate == "present" else CANDIDATES[candidate][1]
    parts = [extra(cfg, s, table) for s in sources]
    key = {"rows": len(table), "periods": {s: n for s, (_, n) in zip(sources, parts)}, "inputs": features_of(candidate)}
    name = candidate.replace(" ", "_")
    out, info = OUT / f"pred_{group}_{name}.parquet", OUT / f"pred_{group}_{name}.json"
    if out.exists() and info.exists() and not refresh and json.loads(info.read_text()) == key:
        return pd.read_parquet(out)
    X = pd.concat([table[PRESENT], *(x for x, _ in parts)], axis=1)[features_of(candidate)]
    y, got = table[group].to_numpy(), {}
    for test, folds in splits(table, cfg["grid"]["block_deg"]).items():
        p = np.full(len(y), np.nan, np.float32)
        for tr, te in folds:                                       # everything is fitted on the training part only
            p[te] = R._lgbm().fit(X.iloc[tr], y[tr]).predict(X.iloc[te])
        got[test] = p
    df = pd.DataFrame(got)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    info.write_text(json.dumps(key))
    return df


def references(cfg: Config, group: str, table: pd.DataFrame) -> pd.DataFrame:
    """Season alone, and the middle value of each training part, on both tests."""
    y, out = table[group].to_numpy(), {}
    for test, folds in splits(table, cfg["grid"]["block_deg"]).items():
        season, middle = np.full(len(y), np.nan), np.full(len(y), np.nan)
        for tr, te in folds:
            season[te] = R.SeasonalClimatology().fit(table.iloc[tr], y[tr]).predict(table.iloc[te])
            middle[te] = np.median(y[tr])
        out[f"{test} season"], out[f"{test} middle"] = season, middle
    return pd.DataFrame(out)


# ---------------------------------------------------------------- the comparison

def blocks_of(table: pd.DataFrame, block_deg: float) -> dict[str, np.ndarray]:
    from picopast.grid import block_id

    return {"places": np.unique(block_id(table["lat"], table["lon"], block_deg), return_inverse=True)[1],
            "times": pd.factorize(table["time"], sort=True)[0] // RUN}


def interval(d: np.ndarray) -> dict:
    lo, hi = np.percentile(d[1:], [2.5, 97.5])
    return {"estimate": float(d[0]), "lo": float(lo), "hi": float(hi)}


def compare(y: np.ndarray, present: np.ndarray, other: np.ndarray, season: np.ndarray, middle: np.ndarray,
            block: np.ndarray, W: np.ndarray) -> dict:
    """Paired comparison on the same pixels: `W` holds the number of times each block is drawn (row 0 is the data)."""
    from scipy.stats import spearmanr

    n = np.bincount(block, minlength=W.shape[1]).astype(float)

    def per_block(v):
        return W @ np.bincount(block, v, minlength=W.shape[1])

    e0, e1, es = (per_block((p - y) ** 2) for p in (present, other, season))
    up = y > middle
    right = {k: per_block(((p > middle) == up).astype(float)) / (W @ n) for k, p in (("present", present), ("other", other), ("season", season))}
    return {"rmse": float(np.sqrt(e1[0] / n.sum())), "error_cut": interval(1 - np.sqrt(e1 / e0)),
            "skill": interval(1 - np.sqrt(e1 / es)), "right": interval(right["other"]),
            "right_gain": interval(right["other"] - right["present"]), "right_season": float(right["season"][0]),
            "rho": float(spearmanr(other, y)[0]), "n": int(n.sum()), "blocks": int(W.shape[1])}


def passes(r: dict) -> bool:
    """At least 3% lower error in both tests, both intervals clear of zero."""
    return all(r[t]["error_cut"]["estimate"] >= PASS and r[t]["error_cut"]["lo"] > 0 for t in ("places", "times"))


def choose(results: dict) -> str | None:
    """The simplest passing candidate whose error is at most 1% above that of the best passing one, in both tests."""
    ok = [c for c in CANDIDATES if c in results and c not in INFORMATION_ONLY and results[c]["passes"]]
    if not ok:
        return None
    best = min(ok, key=lambda c: results[c]["places"]["rmse"] + results[c]["times"]["rmse"])
    return next(c for c in ok if all(results[c][t]["rmse"] <= (1 + TIE) * results[best][t]["rmse"] for t in ("places", "times")))


def complete(coverage: dict[str, int], starts: pd.DatetimeIndex) -> tuple[list[str], dict[str, int]]:
    """Candidates whose files are all on disk (two periods may be lost), and how many periods each archive holds at all."""
    exists = {s: int((starts <= LAST.get(s, starts[-1])).sum()) for s in coverage}
    return [c for c, (_, sources) in CANDIDATES.items() if all(coverage[s] >= exists[s] - 2 for s in sources)], exists


def run(cfg: Config, group: str = "peuk", only: tuple[str, ...] | None = None, refresh: bool = False) -> dict:
    """Every candidate whose files are complete (or those in `only`), against the present model."""
    from picopast.confusion import draws

    table = load_table(cfg, group)
    starts = pd.DatetimeIndex(np.sort(table["time"].unique()))
    y = table[group].to_numpy()
    coverage = {s: len(on_disk(cfg, s, starts)) for s in ("neighbours", *SATELLITES)}
    ready, exists = complete(coverage, starts)
    names = [c for c in CANDIDATES if c in (only or ready)]
    ref, block = references(cfg, group, table), blocks_of(table, cfg["grid"]["block_deg"])
    W = {t: draws(int(b.max()) + 1) for t, b in block.items()}
    base = predictions(cfg, group, "present", table, refresh)
    res = {"group": group, "pixels": len(table), "periods": len(starts), "coverage": coverage, "exists": exists, "candidates": {}}
    for c in ("present", *names):
        p = base if c == "present" else predictions(cfg, group, c, table, refresh)
        r = {t: compare(y, base[t].to_numpy(float), p[t].to_numpy(float), ref[f"{t} season"].to_numpy(), ref[f"{t} middle"].to_numpy(), block[t], W[t])
             for t in ("places", "times")}
        r["passes"] = c != "present" and passes(r)
        sources = () if c == "present" else CANDIDATES[c][1]
        r["seen"] = {s: float(extra(cfg, s, table)[0].iloc[:, 0].notna().mean()) for s in sources}
        res["candidates"][c] = r
        print(f"{group} {c}: error {r['places']['rmse']:.4f} / {r['times']['rmse']:.4f}, "
              f"cut {r['places']['error_cut']['estimate']:+.1%} / {r['times']['error_cut']['estimate']:+.1%}", flush=True)
    res["chosen"] = choose(res["candidates"])
    res["missing"] = [c for c in CANDIDATES if c not in names]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"results_{group}.json").write_text(json.dumps(res, indent=1))
    return res
