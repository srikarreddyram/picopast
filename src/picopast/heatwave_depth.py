"""Heatwave depth from Argo floats.

Rules: ``docs/cyclone_heatwave_preregistration.md``, section "Heatwave depth from Argo floats" (added 29 November
2026 and committed before any Argo profile was downloaded).

- H1 (primary): at heatwave points, survival to D0 + 5 against log2 of the pre-storm warm-layer depth h.
- H2-H4 (Holm): the heatwave x depth interaction on the bloom and on cooling, and the heatwave's effect on the
  storm's deepening of the warm layer (same-float pre/post profiles).
- K1-K3 checks, D1-D5 descriptive.

h is the isothermal layer depth: the first depth below 10 m where the temperature falls 0.5 C below its 10 m value.
Profiles are Argo GDAC single-profile core files; they are treated as untrusted data and only read as NetCDF.
"""

from __future__ import annotations

import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import final_test
from picopast.config import Config, load_config
from picopast.storms_analysis import storm_draws

GDAC = "https://data-argo.ifremer.fr/dac/"
USER_AGENT = "picopast/0.1"
INDEX_NAME = "ar_index_global_prof.txt.gz"
R_KM = 150.0
RADII = (75.0, 150.0, 300.0)
PRE = (-10, -1)
POST = (1, 10)
TOP_MAX_DBAR = 12.0
BOTTOM_MIN_DBAR = 200.0
MAX_GAP_DBAR = 30.0
REF_DEPTH = 10.0
DT_ILD = 0.5
DRHO_MLD = 0.125
GOOD_QC = {"1", "2"}
GOOD_POS_QC = {"1", "2", "5", "8"}
N_BOOT = 5000
SEED = 0
LEVEL = 0.95
MIN_STORMS = 15
SESOI = {"H1": 5.0, "H2": 0.05, "H3": 0.1, "H4": 2.0}
PHYS_COVS = ["wind", "speed_kmh", "abs_lat", "dist2land_km", "era_modis"]
EARTH_KM = 6371.0


# ---------------------------------------------------------------- paths and the sample

def paths(cfg: Config) -> dict[str, Path]:
    raw = cfg.path("raw")
    out = cfg.path("interim") / "heatwave_depth"
    return {"index": raw / "argo_index" / INDEX_NAME, "profiles": raw / "argo", "out": out,
            "woa": cfg.path("interim") / "virtual" / "woa23_indian_ocean.npz"}


def sample(cfg_n: Config, cfg_s: Config) -> pd.DataFrame:
    """The final-test points with a heatwave class (primary rule, both regions, 2002-2026)."""
    d = final_test.pooled_table(cfg_n, cfg_s)
    d = d[d["heatwave"].notna()].reset_index(drop=True)
    d["pid"] = np.arange(len(d))
    return d


def load_index(path: Path) -> pd.DataFrame:
    a = pd.read_csv(path, comment="#", usecols=["file", "date", "latitude", "longitude", "ocean"], dtype={"date": str})
    a = a[(a["ocean"] == "I") & a["latitude"].between(-45, 32) & a["longitude"].between(25, 125)].dropna()
    a["t"] = pd.to_datetime(a["date"].str[:14], format="%Y%m%d%H%M%S", errors="coerce")
    a = a.dropna(subset=["t"]).sort_values(["t", "file"]).reset_index(drop=True)
    a["day"] = a["t"].dt.floor("D")
    a["float"] = a["file"].str.split("/").str[1]
    return a[["file", "t", "day", "latitude", "longitude", "float"]]


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def candidates(points: pd.DataFrame, index: pd.DataFrame, r_km: float = max(RADII)) -> pd.DataFrame:
    """Every index profile within r_km of a point and dated D0 + PRE[0] to D0 + POST[1] (UTC days)."""
    days = index["day"].to_numpy()
    rows = []
    for p in points.itertuples():
        d0 = pd.Timestamp(p.d0).floor("D")
        i0 = np.searchsorted(days, np.datetime64(d0 + pd.Timedelta(days=PRE[0])))
        i1 = np.searchsorted(days, np.datetime64(d0 + pd.Timedelta(days=POST[1])), side="right")
        if i1 <= i0:
            continue
        sub = index.iloc[i0:i1]
        dist = haversine_km(p.lat, p.lon, sub["latitude"].to_numpy(), sub["longitude"].to_numpy())
        keep = dist <= r_km
        if keep.any():
            s = sub[keep].copy()
            s["pid"], s["dist_km"] = p.pid, dist[keep]
            s["lag"] = (s["day"] - d0).dt.days
            rows.append(s)
    cols = ["pid", "file", "float", "t", "lag", "dist_km"]
    return pd.concat(rows, ignore_index=True)[cols] if rows else pd.DataFrame(columns=cols)


# ---------------------------------------------------------------- download

def _fetch(url: str, dest: Path, tries: int = 3) -> str:
    if dest.exists() and dest.stat().st_size > 0:
        return "have"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                f.write(r.read())
            tmp.replace(dest)
            return "got"
        except Exception as e:                       # noqa: BLE001 - logged and retried
            err = f"{type(e).__name__}: {e}"
            time.sleep(2 * (k + 1))
    return f"failed ({err})"


def download(files: list[str], root: Path, workers: int = 4, log: Path | None = None) -> dict[str, int]:
    """Fetch GDAC profile files to root/<dac>/<float>/profiles/<name>, skipping those already on disk."""
    status: dict[str, int] = {}
    failed = []
    with ThreadPoolExecutor(workers) as ex:
        for f, s in zip(files, ex.map(lambda f: _fetch(GDAC + f, root / f), files)):
            key = s.split(" ")[0]
            status[key] = status.get(key, 0) + 1
            if key == "failed":
                failed.append(f"{f}\t{s}")
            n = sum(status.values())
            if log is not None and (n % 500 == 0 or n == len(files)):
                with open(log, "a") as fh:
                    fh.write(f"{pd.Timestamp.now():%H:%M:%S} {n}/{len(files)} {status}\n")
    if log is not None and failed:
        log.with_name("download_failed.txt").write_text("\n".join(failed) + "\n")
    return status


def broken(files: list[str], root: Path) -> list[str]:
    """Files on disk that do not open as NetCDF (deleted, so the next download fetches them again)."""
    import netCDF4

    bad = []
    for f in files:
        path = root / f
        if not path.exists():
            continue
        try:
            with netCDF4.Dataset(path) as nc:
                nc.variables["TEMP"][0, :]
        except Exception:                            # noqa: BLE001 - any failure means fetch again
            bad.append(f)
            path.unlink()
    return bad


# ---------------------------------------------------------------- reading one profile

def _chars(v) -> np.ndarray:
    """A NetCDF char variable (masked bytes) as an array of one-character strings."""
    a = np.ma.filled(v, b" ")
    a = np.asarray(a)
    if a.dtype.kind == "S":
        return np.char.decode(a, "ascii", "replace")
    return a.astype(str)


def read_profile(path: Path) -> dict:
    """Good levels of the primary profile (N_PROF = 0): pressure, temperature, salinity (NaN where bad)."""
    import netCDF4

    with netCDF4.Dataset(path) as nc:
        nc.set_auto_mask(True)
        mode = _chars(nc.variables["DATA_MODE"][:]).ravel()[0].strip() if "DATA_MODE" in nc.variables else "R"
        pos_qc = _chars(nc.variables["POSITION_QC"][:]).ravel()[0].strip()
        juld_qc = _chars(nc.variables["JULD_QC"][:]).ravel()[0].strip()

        def var(name):
            adj = name + "_ADJUSTED"
            use_adj = mode in ("D", "A") and adj in nc.variables
            if use_adj:
                x = np.ma.filled(nc.variables[adj][0, :].astype(float), np.nan)
                if np.isfinite(x).any():
                    q = _chars(nc.variables[adj + "_QC"][0, :])
                    return x, q
            if name not in nc.variables:
                return None, None
            x = np.ma.filled(nc.variables[name][0, :].astype(float), np.nan)
            q = _chars(nc.variables[name + "_QC"][0, :])
            return x, q

        p, pq = var("PRES")
        t, tq = var("TEMP")
        s, sq = var("PSAL")
    out = {"mode": mode, "pos_qc": pos_qc, "juld_qc": juld_qc}
    if p is None or t is None:
        return out | {"p": np.array([]), "t": np.array([]), "s": np.array([])}
    good = np.isfinite(p) & np.isfinite(t) & np.isin(pq, list(GOOD_QC)) & np.isin(tq, list(GOOD_QC))
    sal = np.full_like(t, np.nan)
    if s is not None:
        ok = np.isfinite(s) & np.isin(sq, list(GOOD_QC))
        sal = np.where(ok, s, np.nan)
    order = np.argsort(p[good], kind="stable")
    return out | {"p": p[good][order], "t": t[good][order], "s": sal[good][order]}


def passes(prof: dict) -> tuple[bool, str]:
    """The pre-registered profile rule."""
    if prof.get("pos_qc") not in GOOD_POS_QC or prof.get("juld_qc") not in GOOD_POS_QC:
        return False, "position or date QC"
    p = prof["p"]
    if p.size < 3:
        return False, "too few good levels"
    if p[0] > TOP_MAX_DBAR:
        return False, "no good level at or above 12 dbar"
    if p[-1] < BOTTOM_MIN_DBAR:
        return False, "does not reach 200 dbar"
    upper = p[p <= BOTTOM_MIN_DBAR]
    if np.any(np.diff(np.append(upper, p[p > BOTTOM_MIN_DBAR][:1])) > MAX_GAP_DBAR):
        return False, "gap over 30 dbar above 200 dbar"
    return True, "ok"


# ---------------------------------------------------------------- depth measures

def value_at(p: np.ndarray, x: np.ndarray, z: float) -> float:
    """x at depth z by linear interpolation; the shallowest level stands in when it lies between z and 12 m."""
    ok = np.isfinite(x)
    p, x = p[ok], x[ok]
    if p.size == 0:
        return np.nan
    if p[0] > z:
        return float(x[0]) if p[0] <= TOP_MAX_DBAR else np.nan
    return float(np.interp(z, p, x))


def crossing(p: np.ndarray, x: np.ndarray, level: float, below: bool = True, start: float = REF_DEPTH) -> float:
    """The first depth at or below `start` where x falls below (or rises above) `level`, interpolated."""
    ok = np.isfinite(x)
    p, x = p[ok], x[ok]
    m = p >= start
    if m.sum() < 1:
        return np.nan
    i0 = int(np.argmax(m))
    zs = np.concatenate([[start], p[i0:]]) if p[i0] > start else p[i0:]
    xs = np.concatenate([[value_at(p, x, start)], x[i0:]]) if p[i0] > start else x[i0:]
    hit = (xs < level) if below else (xs > level)
    if not hit.any():
        return np.nan
    j = int(np.argmax(hit))
    if j == 0:
        return float(zs[0])
    z0, z1, x0, x1 = zs[j - 1], zs[j], xs[j - 1], xs[j]
    return float(z0 + (level - x0) * (z1 - z0) / (x1 - x0)) if x1 != x0 else float(z1)


def ild(p: np.ndarray, t: np.ndarray) -> float:
    """Isothermal layer depth: the first depth below 10 m where T falls 0.5 C below T(10 m)."""
    t10 = value_at(p, t, REF_DEPTH)
    return crossing(p, t, t10 - DT_ILD) if np.isfinite(t10) else np.nan


def rho0(s: np.ndarray, t: np.ndarray) -> np.ndarray:
    """UNESCO (1981) density at zero pressure, kg m-3 (in-situ T stands in for potential T in the upper ocean)."""
    t2, t3, t4, t5 = t ** 2, t ** 3, t ** 4, t ** 5
    rw = 999.842594 + 6.793952e-2 * t - 9.095290e-3 * t2 + 1.001685e-4 * t3 - 1.120083e-6 * t4 + 6.536332e-9 * t5
    a = 8.24493e-1 - 4.0899e-3 * t + 7.6438e-5 * t2 - 8.2467e-7 * t3 + 5.3875e-9 * t4
    b = -5.72466e-3 + 1.0227e-4 * t - 1.6546e-6 * t2
    c = 4.8314e-4
    return rw + a * s + b * s ** 1.5 + c * s ** 2


def mld_density(p: np.ndarray, t: np.ndarray, s: np.ndarray) -> float:
    """Density mixed-layer depth: the first depth below 10 m where density exceeds its 10 m value by 0.125."""
    ok = np.isfinite(t) & np.isfinite(s)
    if ok.sum() < 3:
        return np.nan
    rho = rho0(s[ok], t[ok])
    r10 = value_at(p[ok], rho, REF_DEPTH)
    return crossing(p[ok], rho, r10 + DRHO_MLD, below=False) if np.isfinite(r10) else np.nan


def d26(p: np.ndarray, t: np.ndarray) -> float:
    """Depth of the 26 C isotherm (NaN if the surface is below 26 C or the profile never cools to it)."""
    t10 = value_at(p, t, REF_DEPTH)
    if not np.isfinite(t10) or t10 < 26.0:
        return np.nan
    return crossing(p, t, 26.0, start=0.0 if p[0] <= 0 else float(p[0]))


class WOA:
    """WOA23 monthly temperature on the virtual model's Indian Ocean grid."""

    def __init__(self, path: Path):
        z = np.load(path)
        self.T, self.lat, self.lon, self.depth = z["T"], z["lat"], z["lon"], z["depth"]

    def profile(self, month: int, lat: float, lon: float) -> np.ndarray:
        T = self.T[month - 1]
        valid = np.isfinite(T[0])
        la2, lo2 = np.meshgrid(self.lat, self.lon, indexing="ij")
        d = np.where(valid, (la2 - lat) ** 2 + ((lo2 - lon) * np.cos(np.radians(lat))) ** 2, np.inf)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        return T[:, i, j]


def anomaly_depth(p: np.ndarray, t: np.ndarray, woa_t: np.ndarray, woa_z: np.ndarray) -> tuple[float, float]:
    """(0-10 m anomaly, the first depth where the anomaly falls below half of it); depth only if a0 > 0.2 C."""
    ok = np.isfinite(woa_t)
    clim = np.interp(p, woa_z[ok], woa_t[ok], left=np.nan, right=np.nan)
    a = t - clim
    top = p <= REF_DEPTH
    a0 = float(np.nanmean(a[top])) if top.any() and np.isfinite(a[top]).any() else (
        float(a[0]) if p.size and p[0] <= TOP_MAX_DBAR else np.nan)
    if not np.isfinite(a0) or a0 <= 0.2:
        return a0, np.nan
    return a0, crossing(p, a, a0 / 2.0, start=REF_DEPTH)


def measures(prof: dict, woa: WOA | None = None, month: int | None = None, lat: float | None = None,
             lon: float | None = None) -> dict:
    p, t, s = prof["p"], prof["t"], prof["s"]
    out = {"h": ild(p, t), "mld": mld_density(p, t, s), "d26": d26(p, t), "t_top": float(t[0]),
           "p_top": float(p[0])}
    out["barrier"] = out["h"] - out["mld"] if np.isfinite(out["h"]) and np.isfinite(out["mld"]) else np.nan
    if woa is not None and month is not None:
        a0, ha = anomaly_depth(p, t, woa.profile(month, lat, lon), woa.depth)
        out["anom_top"], out["h_anom"] = a0, ha
    return out


# ---------------------------------------------------------------- choosing profiles for each point

def profile_table(cand: pd.DataFrame, root: Path, woa: WOA, index: pd.DataFrame) -> pd.DataFrame:
    """Read every candidate profile once: QC result and depth measures."""
    pos = index.drop_duplicates("file").set_index("file")[["latitude", "longitude", "t"]]
    rows = []
    for f in cand["file"].unique():
        path = root / f
        r = {"file": f}
        if not path.exists():
            rows.append(r | {"ok": False, "why": "not downloaded"})
            continue
        try:
            prof = read_profile(path)
        except Exception as e:                       # noqa: BLE001 - an unreadable file fails QC, counted in K1
            rows.append(r | {"ok": False, "why": f"unreadable ({type(e).__name__})"})
            continue
        ok, why = passes(prof)
        r |= {"ok": ok, "why": why, "mode": prof.get("mode")}
        if ok:
            lat, lon, t = pos.loc[f, ["latitude", "longitude", "t"]]
            r |= measures(prof, woa, int(pd.Timestamp(t).month), float(lat), float(lon))
        rows.append(r)
    return pd.DataFrame(rows)


def choose(cand: pd.DataFrame, prof: pd.DataFrame, r_km: float) -> pd.DataFrame:
    """Per point: the latest passing pre-storm profile within r_km (ties: nearest), and the same float's first
    passing profile on D0 + 1 to D0 + 10 within 150 km."""
    c = cand.merge(prof[["file", "ok"]], on="file", how="left")
    c["ok"] = c["ok"].fillna(False).astype(bool)
    pre = c[c["lag"].between(*PRE) & (c["dist_km"] <= r_km) & c["ok"]]
    pre = pre.sort_values(["pid", "t", "dist_km"], ascending=[True, False, True]).drop_duplicates("pid")
    pre = pre.rename(columns={"file": "file_pre", "t": "t_pre", "lag": "lag_pre", "dist_km": "dist_pre"})
    post = c[c["lag"].between(*POST) & (c["dist_km"] <= R_KM) & c["ok"]]
    post = post.merge(pre[["pid", "float"]], on=["pid", "float"])
    post = post.sort_values(["pid", "t", "dist_km"]).drop_duplicates("pid")
    post = post.rename(columns={"file": "file_post", "t": "t_post", "lag": "lag_post", "dist_km": "dist_post"})
    out = pre.merge(post[["pid", "file_post", "t_post", "lag_post", "dist_post"]], on="pid", how="left")
    meas = prof.set_index("file")
    cols = [c for c in ("h", "mld", "barrier", "d26", "t_top", "p_top", "anom_top", "h_anom") if c in meas]
    out = out.join(meas[cols], on="file_pre")
    out["h_post"] = out["file_post"].map(meas["h"]) if "h" in meas else np.nan
    return out


# ---------------------------------------------------------------- fitting

def fit(d: pd.DataFrame, response: str, terms: list[str], covs: list[str], n_boot: int = N_BOOT,
        seed: int = SEED) -> dict:
    """OLS estimates of `terms` with storm-resampled draws (final-test design: Bay and region-season indicators)."""
    need = list(dict.fromkeys([response, "heatwave"] + terms + covs))
    d = d.dropna(subset=need).reset_index(drop=True)
    out = {"response": response, "n_points": int(len(d)), "n_storms": int(d["sid"].nunique()),
           "storms_heatwave": int(d.loc[d["heatwave"] == 1, "sid"].nunique()),
           "storms_normal": int(d.loc[d["heatwave"] == 0, "sid"].nunique())}
    if len(d) < 30:
        return out | {"est": {}, "draws": {}}
    X, names = final_test.design(d, terms, covs)
    y = d[response].to_numpy(float)
    pos = [names.index(t) for t in terms]
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    draws = np.asarray([np.linalg.lstsq(X[i], y[i], rcond=None)[0][pos]
                        for i in storm_draws(d["sid"].to_numpy(), n_boot, seed)])
    return out | {"est": {t: float(beta[j]) for t, j in zip(terms, pos)},
                  "draws": {t: draws[:, k] for k, t in enumerate(terms)}}


def summarise(f: dict, term: str) -> dict:
    base = {k: v for k, v in f.items() if k not in ("est", "draws")}
    if term not in f.get("est", {}):
        return base | {"effect": np.nan, "lo": np.nan, "hi": np.nan, "p": np.nan}
    lo, hi = final_test.interval(f["draws"][term], LEVEL)
    return base | {"effect": f["est"][term], "lo": lo, "hi": hi, "p": final_test.pvalue(f["draws"][term])}


def h1_verdict(s: dict, sesoi: float = SESOI["H1"]) -> str:
    lo, hi = s["lo"], s["hi"]
    if not np.isfinite(lo):
        return "not enough data"
    if lo > 0 or hi < 0:
        word = "more" if lo > 0 else "less"
        small = (hi < sesoi) if lo > 0 else (lo > -sesoi)
        return f"deeper heatwaves survive storms {word} often" + (
            f" (by less than {sesoi:g} points per doubling)" if small else "")
    if -sesoi < lo and hi < sesoi:
        return "no meaningful dependence on depth"
    return "inconclusive"


def interaction_verdict(s: dict, sesoi: float, more: str, less: str) -> str:
    lo, hi = s["lo"], s["hi"]
    if not np.isfinite(lo):
        return "not enough data"
    if hi < 0:
        return more
    if lo > 0:
        return less
    if -sesoi < lo and hi < sesoi:
        return "no meaningful dependence on depth"
    return "no detectable dependence on depth"


def h4_verdict(s: dict, sesoi: float = SESOI["H4"]) -> str:
    lo, hi = s["lo"], s["hi"]
    if not np.isfinite(lo):
        return "not enough data"
    if hi < 0:
        return "storms mix heatwave water less deeply"
    if lo > 0:
        return "storms mix heatwave water more deeply"
    if -sesoi < lo and hi < sesoi:
        return "no meaningful difference"
    return "inconclusive"


def enough(s: dict, need_normal: bool) -> bool:
    return s.get("storms_heatwave", 0) >= MIN_STORMS and (not need_normal or s.get("storms_normal", 0) >= MIN_STORMS)


def add_terms(d: pd.DataFrame, depth: str = "h") -> pd.DataFrame:
    d = d.copy()
    d["log2h"] = np.log2(d[depth].where(d[depth] > 0))
    d["log2h_c"] = d["log2h"] - d["log2h"].median()
    d["hw_x_log2h"] = d["heatwave"] * d["log2h_c"]
    d["survival_pct"] = 100 * d["survival_storm"]
    d["dh"] = d["h_post"] - d["h"] if "h_post" in d else np.nan
    return d


def h1(d: pd.DataFrame, n_boot: int, covs_extra: tuple[str, ...] = ()) -> dict:
    hw = d[d["heatwave"] == 1]
    s = summarise(fit(hw, "survival_pct", ["log2h"], PHYS_COVS + ["excess_pre", *covs_extra], n_boot), "log2h")
    s["verdict"] = h1_verdict(s) if enough(s, False) else "not enough data"
    return s


def secondary(d: pd.DataFrame, n_boot: int) -> dict:
    f2 = fit(d, "bloom", ["heatwave", "log2h_c", "hw_x_log2h"], final_test.COVS, n_boot)
    h2 = summarise(f2, "hw_x_log2h")
    h2["verdict"] = interaction_verdict(h2, SESOI["H2"], "the heatwave weakens the bloom more where it is deeper",
                                        "the heatwave weakens the bloom less where it is deeper") \
        if enough(h2, True) else "not enough data"
    if f2.get("est"):
        h2["effect_at_h"] = {}
        sub = d.dropna(subset=["bloom", "log2h_c"])
        for label, q in zip(("25th percentile of h", "75th percentile of h"),
                            np.nanpercentile(sub["log2h_c"], [25, 75])):
            dr = f2["draws"]["heatwave"] + q * f2["draws"]["hw_x_log2h"]
            lo, hi = final_test.interval(dr, LEVEL)
            h2["effect_at_h"][label] = {"h_m": float(2 ** (q + d["log2h"].median())),
                                        "effect": f2["est"]["heatwave"] + q * f2["est"]["hw_x_log2h"],
                                        "lo": lo, "hi": hi}
    h3 = summarise(fit(d, "cooling", ["heatwave", "log2h_c", "hw_x_log2h"], PHYS_COVS, n_boot), "hw_x_log2h")
    h3["verdict"] = interaction_verdict(h3, SESOI["H3"], "the heatwave's extra cooling grows where it is deeper",
                                        "the heatwave's extra cooling fades where it is deeper") \
        if enough(h3, True) else "not enough data"
    h4 = summarise(fit(d, "dh", ["heatwave", "log2h"], PHYS_COVS, n_boot), "heatwave")
    h4["verdict"] = h4_verdict(h4) if enough(h4, True) else "not enough data"
    tests = {"H2 bloom x depth": h2, "H3 cooling x depth": h3, "H4 storm deepening of the warm layer": h4}
    ok = {k: v["p"] for k, v in tests.items() if np.isfinite(v.get("p", np.nan))}
    for k, p in final_test.holm(ok).items():
        tests[k]["p_holm"] = p
    for k, v in tests.items():                      # a direction counts only if it survives Holm
        if v.get("p_holm", np.nan) >= 0.05 and (v["lo"] > 0 or v["hi"] < 0):
            ses = SESOI[k.split(" ")[0]]
            inside = -ses < v["lo"] and v["hi"] < ses
            if k.startswith("H4"):
                v["verdict"] = "no meaningful difference" if inside else "inconclusive"
            else:
                v["verdict"] = "no meaningful dependence on depth" if inside else "no detectable dependence on depth"
            v["not_after_holm"] = True
    return tests


# ---------------------------------------------------------------- checks and descriptive

def checks(points: pd.DataFrame, cand: pd.DataFrame, prof: pd.DataFrame, chosen: pd.DataFrame) -> dict:
    from scipy.stats import spearmanr

    k1 = {}
    pre = cand[cand["lag"].between(*PRE) & (cand["dist_km"] <= R_KM)]
    why = pre.merge(prof[["file", "ok", "why"]], on="file", how="left")
    for hw, label in ((1.0, "heatwave"), (0.0, "normal")):
        ids = points.loc[points["heatwave"] == hw, "pid"]
        w = why[why["pid"].isin(ids)].drop_duplicates("file")
        ch = chosen[chosen["pid"].isin(ids)]
        k1[label] = {"points": int(len(ids)), "points_with_candidate": int(pre[pre["pid"].isin(ids)]["pid"].nunique()),
                     "candidate_profiles": int(len(w)), "failed": w.loc[~w["ok"].fillna(False).astype(bool), "why"]
                     .value_counts().to_dict(), "points_chosen": int(len(ch)),
                     "storms_chosen": int(points.loc[points["pid"].isin(ch["pid"]), "sid"].nunique()),
                     "points_with_post": int(ch["file_post"].notna().sum())}
    m = chosen.merge(points[["pid", "sst_pre", "heatwave"]], on="pid").dropna(subset=["t_top", "sst_pre"])
    rho = spearmanr(m["t_top"], m["sst_pre"]).statistic if len(m) > 3 else np.nan
    k2 = {"n": int(len(m)), "mean_argo_minus_oisst": float((m["t_top"] - m["sst_pre"]).mean()),
          "spearman": float(rho)}
    k3 = {}
    for hw, label in ((1.0, "heatwave"), (0.0, "normal")):
        a = m.loc[m["heatwave"] == hw, "anom_top"].dropna()
        k3[label] = {"n": int(a.size), "mean": float(a.mean()), "share_above_0": float((a > 0).mean())}
    return {"K1": k1, "K2": k2, "K3": k3}


def describe(d: pd.DataFrame) -> dict:
    out = {}
    for col in ("h", "mld", "barrier", "d26", "dh"):
        if col not in d:
            continue
        out[col] = {}
        for hw, label in ((1.0, "heatwave"), (0.0, "normal")):
            x = d.loc[d["heatwave"] == hw, col].dropna()
            out[col][label] = {"n": int(x.size), "median": float(x.median()) if x.size else np.nan,
                               "q25": float(x.quantile(0.25)) if x.size else np.nan,
                               "q75": float(x.quantile(0.75)) if x.size else np.nan}
    return out


# ---------------------------------------------------------------- main

def analyse(points, cand, prof, n_boot: int) -> dict:
    res: dict = {"radius_km": R_KM}
    chosen = {r: choose(cand, prof, r) for r in RADII}
    d = add_terms(points.merge(chosen[R_KM], on="pid"))
    res["checks"] = checks(points, cand, prof, chosen[R_KM])
    res["h1"] = h1(d, n_boot)
    res["secondary"] = secondary(d, n_boot)
    res["describe"] = describe(d)
    dd = {}
    da = add_terms(points.merge(chosen[R_KM], on="pid"), depth="h_anom")
    dd["D1 anomaly depth"] = h1(da, n_boot)
    for r in (75.0, 300.0):
        dr = add_terms(points.merge(chosen[r], on="pid"))
        dd[f"D2 {r:g} km: H1"] = h1(dr, n_boot)
        for k, v in secondary(dr, n_boot).items():
            if not k.startswith("H4"):
                v.pop("p_holm", None)                  # descriptive: no Holm family
                dd[f"D2 {r:g} km: {k.split(' ')[0]}"] = v
    dd["D4 float-confirmed heatwaves"] = h1(d[(d["heatwave"] == 0) | (d["anom_top"] > 0)], n_boot)
    dd["D5 with sea-level anomaly"] = h1(d, n_boot, covs_extra=("ssha_cm",))
    res["descriptive"] = dd
    res["binned"] = binned(d)
    return res


def binned(d: pd.DataFrame) -> dict:
    """Mean survival of heatwave points by quartile of h (for the figure)."""
    hw = d[(d["heatwave"] == 1)].dropna(subset=["h", "survival_pct"])
    if len(hw) < 8:
        return {}
    q = pd.qcut(hw["h"], 4, duplicates="drop")
    g = hw.groupby(q, observed=True)
    return {"h_median": g["h"].median().tolist(), "survival_mean": g["survival_pct"].mean().tolist(),
            "n": g.size().tolist(), "storms": g["sid"].nunique().tolist()}


def main(download_only: bool = False, refresh: bool = False, n_boot: int = N_BOOT, workers: int = 4) -> Path:
    cfg_n, cfg_s = load_config("config/picopast.yaml"), load_config(final_test.SOUTH_CONFIG)
    P = paths(cfg_n)
    P["out"].mkdir(parents=True, exist_ok=True)
    points = sample(cfg_n, cfg_s)
    index = load_index(P["index"])
    cpath = P["out"] / "candidates.parquet"
    if refresh or not cpath.exists():
        candidates(points, index).to_parquet(cpath)
    cand = pd.read_parquet(cpath)
    files = sorted(cand["file"].unique())
    status = download(files, P["profiles"], workers=workers, log=P["out"] / "download.log")
    bad = broken(files, P["profiles"])
    if bad:
        download(bad, P["profiles"], workers=workers, log=P["out"] / "download.log")
        status["refetched_broken"] = len(bad)
        status["still_broken"] = len(broken(bad, P["profiles"]))
    (P["out"] / "download_status.json").write_text(json.dumps(status, indent=1))
    if download_only:
        return P["out"] / "download_status.json"
    ppath = P["out"] / "profiles.parquet"
    if refresh or not ppath.exists():
        profile_table(cand, P["profiles"], WOA(P["woa"]), index).to_parquet(ppath)
    prof = pd.read_parquet(ppath)
    res = analyse(points, cand, prof, n_boot)
    res["download"] = status
    out = P["out"] / "results.json"
    out.write_text(json.dumps(_jsonable(res), indent=1))
    frame = add_terms(points.merge(choose(cand, prof, R_KM), on="pid"))
    frame.drop(columns=[c for c in frame.columns if frame[c].dtype == object and c not in ("sid", "basin", "season")]
               ).to_parquet(P["out"] / "points_depth.parquet")
    from picopast import heatwave_depth_report

    return heatwave_depth_report.report(cfg_n, json.loads(out.read_text()), frame)


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.ndarray):
        return _jsonable(x.tolist())
    return x
