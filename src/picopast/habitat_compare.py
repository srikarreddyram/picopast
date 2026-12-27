"""What heatwaves take from the picoeukaryote zone and what cyclones give back: the four-condition comparison.

Rules: ``docs/habitat_preregistration.md``, Part A (committed 2026-12-27 before any value here was computed).

Normal (N), Heatwave only (H), Cyclone only (C) and Both (B) are 150 km discs. Storm discs are compared with storm-free
discs of the same sea and season. Every interval resamples whole calendar years, so storms, heatwaves and storm-free
discs of a year move together.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import storms, stress
from picopast.final_test import holm, pvalue

SEASONS = ("pre-monsoon", "post-monsoon")
FOUR = ("winter", "pre-monsoon", "SW monsoon", "post-monsoon")
STRATA = [(m, s) for m in H.SEAS for s in SEASONS]
N_BOOT, SEED = 2000, 0
LAGS = 8                 # periods followed after a storm (64 days)
MIN_STORMS = 15
CONFIRMATORY = ("Q1", "Q2", "Q3", "Q4")


# ---------------------------------------------------------------- resampling

def year_weights(n_years: int, n_boot: int = N_BOOT, seed: int = SEED) -> np.ndarray:
    """(1 + n_boot, years) multiplicities: row 0 is the data as they are, the rest are draws of whole years."""
    rng = np.random.default_rng(seed)
    draws = [np.bincount(rng.integers(0, n_years, n_years), minlength=n_years) for _ in range(n_boot)]
    return np.vstack([np.ones(n_years), np.array(draws)]).astype(float)


def sums(values, block, group, n_blocks: int, n_groups: int) -> tuple[np.ndarray, np.ndarray]:
    """(sum, count) of the finite values per block (a year or a storm) and group; group -1 is left out."""
    v, b, g = (np.asarray(x).ravel() for x in (values, block, group))
    ok = np.isfinite(v) & (g >= 0) & (b >= 0)
    key = b[ok].astype(int) * n_groups + g[ok].astype(int)
    shape = (n_blocks, n_groups)
    return (np.bincount(key, v[ok].astype(float), n_blocks * n_groups).reshape(shape),
            np.bincount(key, minlength=n_blocks * n_groups).reshape(shape).astype(float))


def mean_of(total: np.ndarray, count: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count > 0, total / count, np.nan)


def weighted(diff: np.ndarray, weight: np.ndarray) -> np.ndarray:
    """Weighted mean over groups per draw; groups without a value on both sides are left out."""
    ok = np.isfinite(diff) & (weight > 0)
    w = np.where(ok, weight, 0.0)
    return mean_of((np.where(ok, diff, 0.0) * w).sum(axis=1), w.sum(axis=1))


def summary(draws: np.ndarray, level: float = 0.95) -> dict:
    """Estimate (row 0), percentile interval and two-sided bootstrap p from the remaining rows."""
    est, d = float(draws[0]), np.asarray(draws[1:], float)
    d = d[np.isfinite(d)]
    if not np.isfinite(est) or d.size < 100:
        return {"estimate": est, "lo": np.nan, "hi": np.nan, "p": np.nan}
    a = (1 - level) / 2 * 100
    lo, hi = np.percentile(d, [a, 100 - a])
    return {"estimate": est, "lo": float(lo), "hi": float(hi), "p": pvalue(d)}


# ---------------------------------------------------------------- the scene: everything that does not depend on the zone

def scene(starts, ends, lat, lon, cells, pts: pd.DataFrame, fixes: pd.DataFrame, hot: np.ndarray, hot_days,
          is_ocean: np.ndarray, hw: np.ndarray, r_km: float = H.R_KM) -> dict:
    """Discs, classes, windows, storm-free masks and areas for one disc radius.

    ``hot`` is the daily 0/1 heatwave flag on ``hot_days``; ``hw`` the share of heatwave days per period, on the
    calendar. ``pts`` holds every primary point (sid, d0, lat, lon, season and the heatwave share ``E`` at this
    radius). Points south of 5 degrees or outside the cyclone seasons enter areas and drop-outs, not the effects.
    """
    starts, ends = pd.DatetimeIndex(starts), pd.DatetimeIndex(ends)
    T = len(starts)
    years = np.unique(starts.year)
    y_of = {y: i for i, y in enumerate(years)}
    pts = pts[pts["d0"] <= ends[-1]].reset_index(drop=True)
    day = {d: i for i, d in enumerate(pd.DatetimeIndex(hot_days))}

    # storm discs
    storm_idx = stress.disc_index(lat, lon, pts["lat"], pts["lon"], cells, r_km)
    roles = np.array([storms.pre_post(starts, ends, d) for d in pts["d0"]]).reshape(-1, 3)
    sea = np.where(pts["lon"].to_numpy() < storms.SPLIT_LON, 0, 1)
    seas = pts["season"].map({s: i for i, s in enumerate(SEASONS)}).fillna(-1).to_numpy(int)
    sids, sid_i = np.unique(pts["sid"].to_numpy(str), return_inverse=True)
    enters = (seas >= 0) & (pts["lat"].to_numpy() >= H.LAT_MIN)
    storm = {"cls": H.heatwave_class(pts["E"]), "stratum": np.where(enters, sea * 2 + seas, -1), "sea": sea,
             "year": np.array([y_of[y] for y in pts["d0"].dt.year]), "sid": sid_i, "sids": sids,
             "pre": roles[:, 0], "post1": roles[:, 1], "next_storm": next_storm(pts, r_km)}

    # storm-free discs
    refs, ref_idx = H.reference_discs(lat, lon, cells, pts, r_km)
    dist = H.nearest_fix_km(refs["lat"], refs["lon"], fixes, starts, ends)
    oidx = stress.disc_index(lat, lon, refs["lat"], refs["lon"], is_ocean, r_km)
    rows = np.array([day.get(s, -1) for s in starts])
    share = np.full((T, len(refs)), np.nan, np.float32)
    share[rows >= 0] = stress.disc_means(hot[rows[rows >= 0]].astype(np.float32), oidx, 0.0)
    season2 = pd.Series(storms.season(starts.month)).map({s: i for i, s in enumerate(SEASONS)}).fillna(-1).to_numpy(int)
    ref_sea = (refs["sea"].to_numpy() == H.SEAS[1]).astype(int)
    ref = {"cls": H.heatwave_class(share),
           "stratum": np.where(season2[:, None] >= 0, ref_sea[None, :] * 2 + season2[:, None], -1),
           "year": np.broadcast_to(np.array([y_of[y] for y in starts.year])[:, None], share.shape),
           "free": {n: H.free_window(dist, 1, n) for n in range(1, LAGS + 1)}}

    # cells, for the balance
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    area = H.cell_area_km2(lat, lon)
    cell_dist = H.nearest_fix_km(la[cells], lo[cells], fixes, starts, ends)
    cell_free = np.zeros((T, int(cells.sum())), bool)
    for k in range(2, T):
        cell_free[k] = (cell_dist[k - 2:k + 1] > H.FREE_KM).all(axis=0)
    cell_sea = (lo[cells] >= storms.SPLIT_LON).astype(int)
    foot = np.zeros((len(years), 2))
    flat_area, flat_sea = area.ravel(), (lo.ravel() >= storms.SPLIT_LON).astype(int)
    for i in range(len(sids)):
        mine = np.flatnonzero(sid_i == i)
        u = np.unique(np.concatenate([storm_idx[j] for j in mine]))
        if u.size:
            foot[storm["year"][mine[0]]] += np.bincount(flat_sea[u], flat_area[u], 2)
    return {"starts": starts, "ends": ends, "lat": np.asarray(lat), "lon": np.asarray(lon), "cells": cells,
            "years": years, "year_of_period": np.array([y_of[y] for y in starts.year]),
            "days": ((ends - starts).days + 1).to_numpy(float), "pts": pts, "storm": storm, "storm_idx": storm_idx,
            "refs": refs, "ref_idx": ref_idx, "ref": ref, "area": area, "cell_free": cell_free, "cell_dist": cell_dist, "cell_sea": cell_sea,
            "hw_cells": hw[:, cells], "footprint_km2": foot, "r_km": r_km, "is_ocean": is_ocean, "hot": hot,
            "hot_day": day, "fixes": fixes}


def next_storm(pts: pd.DataFrame, r_km: float) -> np.ndarray:
    """First day on or after D0 on which another storm's primary point comes within r_km of each disc centre."""
    out = np.full(len(pts), np.datetime64("NaT", "ns"))
    d0, sid = pts["d0"].to_numpy("datetime64[ns]"), pts["sid"].to_numpy(str)
    la, lo = pts["lat"].to_numpy(float), pts["lon"].to_numpy(float)
    for i in range(len(pts)):
        other = (sid != sid[i]) & (d0 >= d0[i])
        near = other & (storms.haversine_km(la[i], lo[i], la, lo) <= r_km)
        if near.any():
            out[i] = d0[near].min()
    return out


# ---------------------------------------------------------------- disc values of one anomaly field

def _shift(x: np.ndarray, n: int) -> np.ndarray:
    """x at period k + n, on row k (NaN outside the calendar)."""
    out = np.full_like(x, np.nan)
    if n >= 0:
        out[:x.shape[0] - n] = x[n:]
    else:
        out[-n:] = x[:n]
    return out


def _mean2(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Mean of the valid ones of two values."""
    n = np.isfinite(a).astype(float) + np.isfinite(b)
    return mean_of(np.nan_to_num(a) + np.nan_to_num(b), n)


def _at(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    """x[k[j], j], NaN where k is outside the calendar."""
    ok = (k >= 0) & (k < x.shape[0])
    return np.where(ok, x[np.where(ok, k, 0), np.arange(x.shape[1])], np.nan)


def disc_values(field: np.ndarray, sc: dict) -> dict:
    """pre, post, change and the change at each lag, for storm discs and for storm-free discs."""
    ref = stress.disc_means(field, sc["ref_idx"])
    st = stress.disc_means(field, sc["storm_idx"])
    pre, post = _shift(ref, -1), _mean2(_shift(ref, 1), _shift(ref, 2))
    ok = np.isfinite(pre) & np.isfinite(post)
    use = ok & sc["ref"]["free"][2] & np.isfinite(sc["ref"]["cls"]) & (sc["ref"]["stratum"] >= 0)
    group = np.where(np.isfinite(sc["ref"]["cls"]) & (sc["ref"]["stratum"] >= 0),
                     sc["ref"]["stratum"] + 4 * np.nan_to_num(sc["ref"]["cls"]), -1).astype(int)
    r = {"pre": np.where(use, pre, np.nan), "post": np.where(use, post, np.nan), "group": group,
         "lag": {n: np.where(sc["ref"]["free"][n], _shift(ref, n) - pre, np.nan) for n in range(1, LAGS + 1)}}
    r["change"] = r["post"] - r["pre"]

    s, p1 = sc["storm"], sc["storm"]["post1"]
    spre = _at(st, s["pre"])
    second = np.where(p1 >= 0, p1 + 1, -1)
    spost = _mean2(_at(st, p1), _at(st, second))
    both = np.isfinite(spre) & np.isfinite(spost)
    sgroup = np.where(np.isfinite(s["cls"]) & (s["stratum"] >= 0), s["stratum"] + 4 * np.nan_to_num(s["cls"]),
                      -1).astype(int)
    ends = sc["ends"].to_numpy("datetime64[ns]")
    lag = {}
    for n in range(1, LAGS + 1):
        k = np.where(p1 >= 0, p1 + n - 1, -1)
        inside = (k >= 0) & (k < len(ends))
        free = np.isnat(s["next_storm"]) | (ends[np.where(inside, k, 0)] < s["next_storm"])
        lag[n] = np.where(inside & free, _at(st, k) - spre, np.nan)
    return {"ref": r, "storm": {"pre": np.where(both, spre, np.nan), "post": np.where(both, spost, np.nan),
                                "change": np.where(both, spost - spre, np.nan), "lag": lag, "group": sgroup},
            "storm_series": st}


# ---------------------------------------------------------------- the tests

def _ref_sums(v: dict, key, sc: dict) -> tuple[np.ndarray, np.ndarray]:
    x = v["ref"]["lag"][key] if isinstance(key, int) else v["ref"][key]
    return sums(x, sc["ref"]["year"], v["ref"]["group"], len(sc["years"]), 8)


def _storm_sums(v: dict, key, sc: dict, by: str = "year") -> tuple[np.ndarray, np.ndarray]:
    x = v["storm"]["lag"][key] if isinstance(key, int) else v["storm"][key]
    n = len(sc["years"]) if by == "year" else len(sc["storm"]["sids"])
    return sums(x, sc["storm"][by], v["storm"]["group"], n, 8)


def _strata(seas) -> np.ndarray:
    return np.array([i for i, (m, _) in enumerate(STRATA) if m in seas])


def q1(v: dict, sc: dict, W: np.ndarray, seas=H.SEAS, key: str = "pre") -> np.ndarray:
    """Heatwave minus normal storm-free level; strata weighted as the storm discs are."""
    g = _strata(seas)
    s, n = (W @ x for x in _ref_sums(v, key, sc))
    _, w = _storm_sums(v, "change", sc)
    w = W @ w
    diff = mean_of(s[:, g + 4], n[:, g + 4]) - mean_of(s[:, g], n[:, g])
    return weighted(diff, w[:, g] + w[:, g + 4])


def storm_minus_free(v: dict, sc: dict, W: np.ndarray, cls: int, ref_cls: int | None = None, seas=H.SEAS,
                     key="change", by: str = "year") -> np.ndarray:
    """Storm discs of one class minus the storm-free mean of ``ref_cls`` in their own stratum, averaged over storm
    discs. ``by='sid'`` resamples whole storms and leaves the storm-free means as they are."""
    g = _strata(seas)
    rc = cls if ref_cls is None else ref_cls
    s, n = (W @ x for x in _storm_sums(v, key, sc, by))
    rs, rn = _ref_sums(v, key, sc)
    if by == "year":
        rs, rn = W @ rs, W @ rn
    else:
        rs, rn = rs.sum(axis=0, keepdims=True), rn.sum(axis=0, keepdims=True)
    diff = mean_of(s[:, g + 4 * cls], n[:, g + 4 * cls]) - mean_of(rs[:, g + 4 * rc], rn[:, g + 4 * rc])
    return weighted(diff, n[:, g + 4 * cls])


def lag_effect(v: dict, sc: dict, W: np.ndarray, n: int, seas=H.SEAS, classes=(0, 1)) -> np.ndarray:
    """E at lag n: change from pre, storm disc minus the storm-free mean of its own class and stratum."""
    g = np.concatenate([_strata(seas) + 4 * c for c in classes])
    s, k = (W @ x for x in _storm_sums(v, n, sc))
    rs, rk = (W @ x for x in _ref_sums(v, n, sc))
    return weighted(mean_of(s[:, g], k[:, g]) - mean_of(rs[:, g], rk[:, g]), k[:, g])


def loss_sums(field: np.ndarray, sc: dict) -> dict:
    """Per year and sea x season: area-weighted anomaly sums in heatwave (h) and normal (n) cell-periods without a
    storm nearby, their areas, and the area-days of all heatwave cell-periods."""
    cells, Y = sc["cells"], len(sc["years"])
    w = sc["area"][cells]
    four = pd.Series(H.four_seasons(sc["starts"].month)).map({s: i for i, s in enumerate(FOUR)}).to_numpy(int)
    A = field[:, cells]
    f, free = sc["hw_cells"], sc["cell_free"]
    z = {k: np.zeros((Y, 8)) for k in ("sh", "wh", "sn", "wn", "exposure")}
    for t in range(A.shape[0]):
        y, g = sc["year_of_period"][t], sc["cell_sea"] * 4 + four[t]
        hotc, norm = f[t] >= storms.HOT, f[t] < storms.NORMAL
        ok = np.isfinite(A[t]) & free[t]
        for s_, w_, m in (("sh", "wh", ok & hotc), ("sn", "wn", ok & norm)):
            z[s_][y] += np.bincount(g[m], (w * A[t])[m], 8)
            z[w_][y] += np.bincount(g[m], w[m], 8)
        z["exposure"][y] += np.bincount(g[hotc], w[hotc], 8) * sc["days"][t]
    return z


def record_years(sc: dict, W: np.ndarray) -> np.ndarray:
    """Length of each draw in years of 365.25 days (the last year of the record is not complete)."""
    return (W @ np.bincount(sc["year_of_period"], sc["days"], len(sc["years"]))) / 365.25


def loss(field: np.ndarray, freq: np.ndarray | None, sc: dict, W: np.ndarray, seas=H.SEAS, z: dict | None = None,
         same_year: bool = False, seasons=FOUR) -> dict:
    """Area-days per year taken in heatwaves (negative = lost), and the normal hospitable area. ``same_year`` compares
    heatwave and normal water only within one year; ``seasons`` limits the count (both post-hoc checks)."""
    z = z or loss_sums(field, sc)
    group = np.arange(8)
    keep = np.isin(group // 4, [H.SEAS.index(m) for m in seas]) & np.isin(group % 4, [FOUR.index(s) for s in seasons])
    if same_year:
        d = mean_of(z["sh"], z["wh"]) - mean_of(z["sn"], z["wn"])
        with np.errstate(invalid="ignore", divide="ignore"):
            k = np.where(np.isfinite(d), z["wh"] * z["wn"] / (z["wh"] + z["wn"]), 0.0)
        eff = mean_of(W @ (np.nan_to_num(d) * k), W @ k)
    else:
        eff = mean_of(W @ z["sh"], W @ z["wh"]) - mean_of(W @ z["sn"], W @ z["wn"])
    X, years = W @ z["exposure"], record_years(sc, W)
    out = {"per_year": np.nansum(np.where(keep, eff * X, 0.0), axis=1) / years,
           "exposure_per_year": X[:, keep].sum(1) / years}
    if freq is not None:
        w = sc["area"][sc["cells"]]
        F = np.nansum(np.where(np.isin(sc["cell_sea"], [H.SEAS.index(m) for m in seas]),
                               freq[stress.slots(sc["starts"])][:, sc["cells"]] * w, 0.0), axis=1)
        out["normal_area_km2"] = float((F * sc["days"]).sum() / sc["days"].sum())
    return out


def gain(v: dict, sc: dict, W: np.ndarray, seas=H.SEAS, lags: int = LAGS) -> dict:
    """Area-days per year given back after cyclones over `lags` periods."""
    E = np.stack([lag_effect(v, sc, W, n, seas) for n in range(1, lags + 1)], axis=1)
    keep = [H.SEAS.index(m) for m in seas]
    foot = W @ sc["footprint_km2"][:, keep].sum(axis=1) / record_years(sc, W)
    return {"per_year": E.sum(axis=1) * 8 * foot, "footprint_per_year": foot, "lags": E}


def balance(field: np.ndarray, freq, v: dict, sc: dict, W: np.ndarray, seas=H.SEAS, lags: int = LAGS) -> dict:
    """Q4: R = gain / loss, tested against 1 through gain + loss (the same question, defined for every draw)."""
    lo, ga = loss(field, freq, sc, W, seas), gain(v, sc, W, seas, lags)
    L, G = summary(lo["per_year"]), summary(ga["per_year"])
    readable = bool(L["hi"] < 0 and G["lo"] > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(lo["per_year"] < 0, ga["per_year"] / -lo["per_year"], np.inf)
    R = {"estimate": float(ratio[0]), "lo": float(np.percentile(ratio[1:], 2.5)),
         "hi": float(np.percentile(ratio[1:], 97.5))}
    R["p"] = summary(ga["per_year"] + lo["per_year"])["p"] if readable else 1.0
    out = {"loss": L, "gain": G, "ratio": R, "readable": readable,
           "net": summary(ga["per_year"] + lo["per_year"]),
           "heatwave_km2_days_per_year": float(lo["exposure_per_year"][0]),
           "footprint_km2_per_year": float(ga["footprint_per_year"][0]),
           "lags": [summary(ga["lags"][:, i]) for i in range(lags)], "lag_periods": lags}
    # the same totals split into strength (points per area-day) and reach (share of the study waters on an average day)
    waters = sc["area"][sc["cells"]][np.isin(sc["cell_sea"], [H.SEAS.index(m) for m in seas])].sum() * 365.25
    lift_days = ga["footprint_per_year"] * 8 * lags
    out["strength"] = {"heatwave": summary(lo["per_year"] / lo["exposure_per_year"]),
                       "cyclone": summary(ga["per_year"] / lift_days)}
    out["reach"] = {"heatwave": summary(lo["exposure_per_year"] / waters), "cyclone": summary(lift_days / waters),
                    "times": summary(lo["exposure_per_year"] / lift_days)}
    if "normal_area_km2" in lo:
        out["normal_area_km2"] = lo["normal_area_km2"]
        for k, src in (("loss", L), ("gain", G)):
            out[f"{k}_share_of_normal"] = {q: src[q] / 365.25 / lo["normal_area_km2"] for q in ("estimate", "lo", "hi")}
    return out


def counts(v: dict, sc: dict, cls: int, seas=H.SEAS, key="change") -> dict:
    g = _strata(seas) + 4 * cls
    x = v["storm"]["lag"][key] if isinstance(key, int) else v["storm"][key]
    m = np.isfinite(x) & np.isin(v["storm"]["group"], g)
    rx = v["ref"]["lag"][key] if isinstance(key, int) else v["ref"][key]
    rm = np.isfinite(rx) & np.isin(v["ref"]["group"], g)
    return {"discs": int(m.sum()), "storms": int(np.unique(sc["storm"]["sid"][m]).size),
            "years": int(np.unique(sc["storm"]["year"][m]).size), "storm_free_discs": int(rm.sum()),
            "storm_free_periods": int(rm.any(axis=1).sum())}


def tests(field: np.ndarray, freq, sc: dict, W: np.ndarray, seas=H.SEAS, lags: int = LAGS, with_balance: bool = True,
          v: dict | None = None) -> dict:
    """Q1-Q4 (and the reset and interaction results) for one anomaly field."""
    v = v or disc_values(field, sc)
    a, b, c = q1(v, sc, W, seas), storm_minus_free(v, sc, W, 0, seas=seas), storm_minus_free(v, sc, W, 1, seas=seas)
    out = {"Q1": summary(a), "Q2": summary(b), "Q3": summary(c),
           "reset": summary(storm_minus_free(v, sc, W, 1, 0, seas, "post")),
           "before_storm": summary(storm_minus_free(v, sc, W, 1, 0, seas, "pre")),
           "interaction": summary(c - b),
           "counts": {"C": counts(v, sc, 0, seas), "B": counts(v, sc, 1, seas)}}
    if with_balance:
        q4 = balance(field, freq, v, sc, W, seas, lags)
        out["Q4"] = q4
        out["Q4"].update({k: q4["ratio"][k] for k in ("estimate", "lo", "hi", "p")})
    return out


def confirm(t: dict) -> dict:
    """Holm across the four confirmatory tests and the pre-registered reading of each."""
    p = {q: t[q]["p"] for q in CONFIRMATORY}
    adj = holm({q: (x if np.isfinite(x) else 1.0) for q, x in p.items()})
    out = {}
    for q in CONFIRMATORY:
        r, null = t[q], 1.0 if q == "Q4" else 0.0
        clear = bool(adj[q] < 0.05 and (r["lo"] > null or r["hi"] < null))
        if q == "Q4" and not r["readable"]:
            text = "the balance could not be estimated"
        elif q == "Q4":
            text = ("we cannot tell which is larger" if not clear else
                    "cyclones give back only part of what heatwaves take" if r["hi"] < 1 else
                    "cyclones give back more than heatwaves take")
        elif not clear:
            text = "no detectable effect"
        else:
            text = "as expected" if (r["estimate"] < 0) == (q == "Q1") else "opposite to what was expected"
        out[q] = {"p": p[q], "holm_p": adj[q], "clear": clear, "reading": text}
    return out


# ---------------------------------------------------------------- secondary results

def same_year_q1(v: dict, sc: dict, W: np.ndarray, seas=H.SEAS) -> np.ndarray:
    """Heatwave minus normal level with both taken from the same year, sea and season."""
    g = _strata(seas)
    s, n = _ref_sums(v, "pre", sc)
    diff = mean_of(s[:, g + 4], n[:, g + 4]) - mean_of(s[:, g], n[:, g])                  # (year, stratum)
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(np.isfinite(diff), n[:, g + 4] * n[:, g] / (n[:, g + 4] + n[:, g]), 0.0)
    per_stratum = mean_of(W @ (np.nan_to_num(diff) * w), W @ w)
    _, k = _storm_sums(v, "change", sc)
    k = W @ k
    return weighted(per_stratum, k[:, g] + k[:, g + 4])


def placebo(v: dict, sc: dict, W: np.ndarray) -> dict:
    """Storm discs moved to the same calendar periods of other years without a storm within 500 km; each takes the
    class of the water it finds there and is compared with the storm-free mean of that class."""
    st, s, starts = v["storm_series"], sc["storm"], sc["starts"]
    slot = stress.slots(starts)
    key = {(a.year, b): k for k, (a, b) in enumerate(zip(starts, slot))}
    dist = H.nearest_fix_km(sc["pts"]["lat"], sc["pts"]["lon"], sc["fixes"], starts, sc["ends"])
    far = dist > H.FREE_KM
    oidx = stress.disc_index(sc["lat"], sc["lon"], sc["pts"]["lat"], sc["pts"]["lon"], sc["is_ocean"], sc["r_km"])
    hot = sc["hot"].reshape(sc["hot"].shape[0], -1)
    val, year, group = [], [], []
    for j, d0 in enumerate(sc["pts"]["d0"]):
        a, b = s["pre"][j], s["post1"][j]
        if s["stratum"][j] < 0 or a < 0 or b < 0 or b + 1 >= len(starts) or not oidx[j].size:
            continue
        for y in sc["years"]:
            dy = int(y) - d0.year
            if dy == 0:
                continue
            k = [key.get((starts[i].year + dy, slot[i]), -1) for i in (a, b, b + 1)]
            day = sc["hot_day"].get(d0 - pd.Timedelta(days=storms.LAG) + pd.DateOffset(years=dy), -1)
            if min(k) < 0 or day < 0 or not far[k[0]:k[2] + 1, j].all():
                continue
            c = H.heatwave_class(hot[day, oidx[j]].mean())
            x = _mean2(st[k[1], j], st[k[2], j]) - st[k[0], j]
            if np.isfinite(c) and np.isfinite(x):
                val.append(float(x))
                year.append(int(np.searchsorted(sc["years"], y)))
                group.append(int(s["stratum"][j] + 4 * int(c)))
    ps, pn = (W @ x for x in sums(np.array(val), np.array(year), np.array(group, int), len(sc["years"]), 8))
    rs, rn = (W @ x for x in _ref_sums(v, "change", sc))
    out = {}
    for name, c in (("Q2", 0), ("Q3", 1)):
        g = np.arange(4) + 4 * c
        out[name] = summary(weighted(mean_of(ps[:, g], pn[:, g]) - mean_of(rs[:, g], rn[:, g]), pn[:, g]))
        out[name]["discs"] = int(pn[0, g].sum())
    return out


def plain_means(v: dict, sc: dict) -> dict:
    """Unadjusted disc averages of the four conditions (for the table only)."""
    out = {}
    for name, src, c in (("N", "ref", 0), ("H", "ref", 1), ("C", "storm", 0), ("B", "storm", 1)):
        g = v[src]["group"]
        m = (g >= 4 * c) & (g < 4 * c + 4)
        out[name] = {k: float(np.nanmean(v[src][k][m])) for k in ("pre", "post", "change")}
        out[name]["discs"] = int(np.isfinite(v[src]["change"][m]).sum())
    return out


def agreement(a: np.ndarray, b: np.ndarray, cells: np.ndarray) -> dict:
    """Share of study cell-periods seen by both records on which two 0/1 zones agree."""
    x, y = a[:, cells], b[:, cells]
    ok = np.isfinite(x) & np.isfinite(y)
    return {"share": float((x[ok] == y[ok]).mean()), "cell_periods": int(ok.sum())}


# ---------------------------------------------------------------- the run on the real record

def inputs(cfg) -> dict:
    """Everything the comparison reads, on the study calendar and grid."""
    import xarray as xr

    starts, ends = H.calendar()
    values, lat, lon = H.load_record(cfg, "peuk_nosst", starts)
    pts = H.primary_points(cfg)
    cells = H.study_cells(lat, lon, np.isfinite(values).any(axis=0), pts)
    with xr.open_dataset(cfg.path("interim") / "climate" / "heatwave_cells_8D.nc") as d:
        hw = H.on_calendar(d["heatwave_fraction"].values, d["time"].values, starts)
    with xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc") as d:
        hot, hot_days = d["hot"].values, pd.DatetimeIndex(d["time"].values)
        is_ocean = np.isfinite(d["sst"].isel(time=slice(None, None, 8)).values).mean(axis=0) > 0.5
    return {"starts": starts, "ends": ends, "lat": lat, "lon": lon, "cells": cells, "pts": pts, "values": values,
            "fixes": storms.all_fixes(cfg, ("NI", "SI")), "hot": hot, "hot_days": hot_days, "is_ocean": is_ocean,
            "hw": hw, "base": H.baseline_mask(starts)}


def scene_for(d: dict, r_km: float = H.R_KM) -> dict:
    e = {75.0: "E_r75", 150.0: "E", 300.0: "E_r300"}[float(r_km)]
    return scene(d["starts"], d["ends"], d["lat"], d["lon"], d["cells"], d["pts"].assign(E=d["pts"][e]), d["fixes"],
                 d["hot"], d["hot_days"], d["is_ocean"], d["hw"], r_km)


def _sea_gap(a: np.ndarray, b: np.ndarray) -> dict:
    return summary(a - b)


def post_hoc(field: np.ndarray, v: dict, sc: dict, W: np.ndarray) -> dict:
    """Checks added on 2026-12-27 after the main result was seen (see the change log); none changes a verdict."""
    z, g = loss_sums(field, sc), gain(v, sc, W)["per_year"]
    out = {}
    for name, kw in (("same_year_loss", {"same_year": True}), ("cyclone_seasons_only", {"seasons": SEASONS})):
        L = loss(field, None, sc, W, z=z, **kw)["per_year"]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(L < 0, g / -L, np.inf)
        out[name] = {"loss": summary(L), "ratio": {"estimate": float(r[0]), "lo": float(np.percentile(r[1:], 2.5)),
                                                   "hi": float(np.percentile(r[1:], 97.5))}}
    late = [np.mean([lag_effect(v, sc, W, n, classes=(c,)) for n in range(3, LAGS + 1)], axis=0) for c in (0, 1)]
    out["late_lift"] = {"C": summary(late[0]), "B": summary(late[1]), "C_minus_B": summary(late[0] - late[1])}
    return out


# ---------------------------------------------------------------- the cyclone's gain cell by cell (post-hoc)

MEASURES = ("change", "level")


def crossed(sc: dict) -> pd.DataFrame:
    """Every study cell a storm crossed, once per storm: the last period before the storm came within reach of the cell
    (``pre``), the first one after it left (``post1``), and the ``pre`` of the next storm to cross the same cell."""
    s, flat = sc["storm"], np.full(sc["cells"].size, -1)
    flat[np.flatnonzero(sc["cells"].ravel())] = np.arange(int(sc["cells"].sum()))
    use = np.flatnonzero((s["pre"] >= 0) & (s["post1"] >= 0) & np.array([i.size > 0 for i in sc["storm_idx"]]))
    size = [sc["storm_idx"][j].size for j in use]
    t = pd.DataFrame({k: np.repeat(np.asarray(s[k])[use], size) for k in ("sid", "pre", "post1", "year")})
    t["season"] = np.repeat(np.where(s["stratum"] >= 0, s["stratum"] % 2, -1)[use], size)
    t["cell"] = flat[np.concatenate([sc["storm_idx"][j] for j in use])]
    t = t[t["cell"] >= 0].groupby(["sid", "cell"], as_index=False).agg(
        pre=("pre", "min"), post1=("post1", "max"), year=("year", "min"), season=("season", "max"))
    t = t.sort_values(["cell", "post1"]).reset_index(drop=True)
    t["next_pre"] = t.groupby("cell")["pre"].shift(-1).fillna(len(sc["starts"])).astype(int)
    return t


def cell_sums(field: np.ndarray, sc: dict, lags: int = LAGS) -> dict:
    """{(measure, lag): (storm sums, storm areas, storm-free sums, storm-free areas)} per year and stratum x class.

    Every crossed cell counts once per storm, by its area, as every heated cell does in the loss. Its class is its own
    heatwave share in the ``pre`` period. Storm-free cells take period k as the storm's: pre k - 1, value k + lag."""
    A, area, sea = field[:, sc["cells"]], sc["area"][sc["cells"]], sc["cell_sea"]
    T, Y, year = A.shape[0], len(sc["years"]), sc["year_of_period"]
    cls, free = H.heatwave_class(sc["hw_cells"]), sc["cell_dist"] > H.FREE_KM
    season = pd.Series(storms.season(sc["starts"].month)).map({x: i for i, x in enumerate(SEASONS)}).fillna(-1).to_numpy(int)
    r = {k: v.to_numpy() for k, v in crossed(sc).items()}
    before, c = A[r["pre"], r["cell"]], cls[r["pre"], r["cell"]]
    group = np.where((r["season"] >= 0) & np.isfinite(c), 2 * sea[r["cell"]] + r["season"] + 4 * np.nan_to_num(c), -1).astype(int)
    out = {}
    for n in range(1, lags + 1):
        k = r["post1"] + n - 1
        ok = (k < T) & (k <= r["next_pre"]) & np.isfinite(before)
        now = np.where(ok, A[np.where(ok, k, 0), r["cell"]], np.nan)
        w = area[r["cell"]]
        free_sum = {m: np.zeros((Y, 8)) for m in MEASURES}
        free_area = np.zeros((Y, 8))
        for t in np.flatnonzero(season[1:T - n] >= 0) + 1:
            use = np.isfinite(A[t + n]) & np.isfinite(A[t - 1]) & np.isfinite(cls[t - 1]) & free[t - 1:t + n + 1].all(axis=0)
            g = (2 * sea + season[t] + 4 * np.nan_to_num(cls[t - 1])).astype(int)[use]
            free_sum["level"][year[t]] += np.bincount(g, (area * A[t + n])[use], 8)
            free_sum["change"][year[t]] += np.bincount(g, (area * (A[t + n] - A[t - 1]))[use], 8)
            free_area[year[t]] += np.bincount(g, area[use], 8)
        seen = sums(np.where(np.isfinite(now), w, np.nan), r["year"], group, Y, 8)[0]
        for m, x in (("level", now), ("change", now - before)):
            out[m, n] = (sums(x * w, r["year"], group, Y, 8)[0], seen, free_sum[m], free_area)
    return out


def cell_effect(cs: dict, W: np.ndarray, measure: str, n: int) -> np.ndarray:
    """Crossed minus storm-free cells of the same sea, season and class at lag n, weighted by the crossed area."""
    s, a, fs, fa = (W @ x for x in cs[measure, n])
    return weighted(mean_of(s, a) - mean_of(fs, fa), a)


def cell_by_cell(field: np.ndarray, sc: dict, W: np.ndarray, cs: dict | None = None) -> dict:
    """The gain measured like the loss: over the area crossed, not averaged over storm points. ``change`` is against the
    same cells before the storm; ``level`` leaves out where they started."""
    cs, L = cs or cell_sums(field, sc), loss(field, None, sc, W)["per_year"]
    foot = W @ sc["footprint_km2"].sum(axis=1) / record_years(sc, W)
    out = {}
    for m in MEASURES:
        E = np.stack([cell_effect(cs, W, m, n) for n in range(1, LAGS + 1)], axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(L < 0, E.sum(axis=1) * 8 * foot / -L, np.inf)
        out[m] = {"first_two": summary(E[:, :2].mean(axis=1)), "strength": summary(E.mean(axis=1)),
                  "ratio": {"estimate": float(r[0]), "lo": float(np.percentile(r[1:], 2.5)),
                            "hi": float(np.percentile(r[1:], 97.5))}}
    return out


def halves(v: dict, sc: dict, cs: dict, n_boot: int = N_BOOT, split: int = 2020) -> dict:
    """Q1-Q3 and the cell-by-cell change (first two periods) before and from `split`, each with its own years resampled."""
    out, years = {}, np.asarray(sc["years"])
    for mine in (np.flatnonzero(years < split), np.flatnonzero(years >= split)):
        w = np.zeros((n_boot + 1, years.size))
        w[:, mine] = year_weights(mine.size, n_boot)
        out[f"{years[mine[0]]}–{years[mine[-1]]}"] = {
            "Q1": summary(q1(v, sc, w)), "Q2": summary(storm_minus_free(v, sc, w, 0)),
            "Q3": summary(storm_minus_free(v, sc, w, 1)),
            "cells": summary(np.mean([cell_effect(cs, w, "change", n) for n in (1, 2)], axis=0))}
    return out


def _slim(t: dict) -> dict:
    """A sensitivity row: the four tests without the detail."""
    keep = ("estimate", "lo", "hi", "p")
    out = {q: {k: t[q][k] for k in keep} for q in ("Q1", "Q2", "Q3") if q in t}
    if "Q4" in t:
        out["Q4"] = {k: t["Q4"][k] for k in keep} | {"readable": t["Q4"]["readable"], "loss": t["Q4"]["loss"],
                                                     "gain": t["Q4"]["gain"]}
    return out | {"counts": t["counts"]}


def storm_changes(v: dict, sc: dict) -> np.ndarray:
    """Per storm: the mean over its discs of (disc change minus the storm-free mean of its class and stratum)."""
    rs, rn = _ref_sums(v, "change", sc)
    ref = mean_of(rs.sum(axis=0), rn.sum(axis=0))
    g = v["storm"]["group"]
    x = np.where(g >= 0, v["storm"]["change"] - ref[np.maximum(g, 0)], np.nan)
    s, n = sums(x, sc["storm"]["sid"], np.zeros_like(g), len(sc["storm"]["sids"]), 1)
    return mean_of(s[:, 0], n[:, 0])


def spearman(x: np.ndarray, y: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Rank correlation over storms with a storm-resampled interval."""
    from scipy.stats import rankdata

    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    rng = np.random.default_rng(seed)

    def r(i):
        return np.corrcoef(rankdata(x[i]), rankdata(y[i]))[0, 1]

    draws = np.array([r(np.arange(x.size))] + [r(rng.integers(0, x.size, x.size)) for _ in range(n_boot)])
    return summary(draws) | {"storms": int(x.size)}


def mechanism(cfg, d: dict, sc: dict, v: dict, W: np.ndarray) -> dict:
    """A8: the same contrasts for the water column, on the same discs, and how storm changes go together."""
    from picopast import habitat_ocean as O

    ocean = O.build(cfg)
    out, change = {}, {"zone": storm_changes(v, sc)}
    for name in O.ITEMS:
        x = O.anomaly(ocean[name].values, d["starts"], d["base"])
        w = disc_values(np.where(d["cells"], x, np.nan), sc)
        for side in ("ref", "storm"):                       # only the discs the zone results rest on
            gone = ~np.isfinite(v[side]["change"])
            for k in ("pre", "post", "change"):
                w[side][k] = np.where(gone, np.nan, w[side][k])
        out[name] = {"unit": O.UNITS[name], "Q1": summary(q1(w, sc, W)),
                     "Q2": summary(storm_minus_free(w, sc, W, 0)), "Q3": summary(storm_minus_free(w, sc, W, 1)),
                     "reset": summary(storm_minus_free(w, sc, W, 1, 0, key="post")),
                     "nrt_shift": [float(np.nanmean(ocean[f"{name}_nrt_shift"].values[d["cells"]])),
                                   float(np.nanstd(ocean[f"{name}_nrt_shift"].values[d["cells"]]))]}
        change[name] = storm_changes(w, sc)
    out["correlations"] = {n: spearman(change["zone"], change[n]) for n in O.ITEMS}
    out["overlap_days"] = int(ocean.attrs["mld_overlap_days"])
    return out


def run(cfg, n_boot: int = N_BOOT) -> dict:
    """Part A of the pre-registration, start to finish; writes comparison.json and the map file."""
    import json

    d = inputs(cfg)
    sc = scene_for(d)
    W = year_weights(len(sc["years"]), n_boot)
    z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
    v = disc_values(z["A"], sc)
    main = tests(z["A"], z["F"], sc, W, v=v)
    res = {"main": main, "verdicts": confirm(main), "thresholds": z["thresholds"], "plain": plain_means(v, sc),
           "facts": {"study_cells": {m: int((d["cells"] & (H.sea_of(d["lon"]) == m)).sum()) for m in H.SEAS},
                     "study_area_km2": float(sc["area"][d["cells"]].sum()), "periods": len(d["starts"]),
                     "missing_periods": int((~np.isfinite(d["values"]).any(axis=(1, 2))).sum()),
                     "storms_in_record": int(len(sc["storm"]["sids"])), "discs_in_record": int(len(sc["pts"])),
                     "storm_free_centres": sc["refs"]["sea"].value_counts().to_dict(), "years": len(sc["years"]),
                     "n_boot": n_boot}}
    # by sea
    res["by_sea"] = {m: tests(z["A"], z["F"], sc, W, (m,), v=v) for m in H.SEAS}
    a, b = H.SEAS
    res["sea_gap"] = {"Q1": _sea_gap(q1(v, sc, W, (a,)), q1(v, sc, W, (b,))),
                      "Q2": _sea_gap(storm_minus_free(v, sc, W, 0, seas=(a,)), storm_minus_free(v, sc, W, 0, seas=(b,)))}
    # guards
    res["same_year_Q1"] = summary(same_year_q1(v, sc, W))
    Ws = year_weights(len(sc["storm"]["sids"]), n_boot)
    res["storm_resampled"] = {q: summary(storm_minus_free(v, sc, Ws, c, by="sid")) for q, c in (("Q2", 0), ("Q3", 1))}
    res["placebo"] = placebo(v, sc, W)
    res["lags_32_days"] = balance(z["A"], z["F"], v, sc, W, lags=4)
    res["class_lags"] = {n: [summary(lag_effect(v, sc, W, k, classes=(c,))) for k in range(1, LAGS + 1)]
                         for n, c in (("C", 0), ("B", 1))}
    res["post_hoc"] = post_hoc(z["A"], v, sc, W)
    cs = cell_sums(z["A"], sc)
    res["cell_by_cell"], res["halves"] = cell_by_cell(z["A"], sc, W, cs), halves(v, sc, cs, n_boot)
    # other choices
    sens = {}
    for q in (60.0, 75.0):
        zq = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"], q)
        sens[f"threshold at the {q:.0f}th percentile"] = _slim(tests(zq["A"], zq["F"], sc, W))
    for r in (75.0, 300.0):
        sens[f"discs of {r:.0f} km"] = _slim(tests(z["A"], z["F"], scene_for(d, r), W))
    res["sensitivity"] = sens
    res["index_sd"] = _slim(tests(H.index_anomaly(d["values"], d["cells"], d["starts"], d["base"]), None, sc, W))
    # other records, on the same study cells
    rec = {}
    main18 = pd.DatetimeIndex(d["starts"]) >= pd.Timestamp("2018-01-01")
    for name, label, base in (("peuk_main", "main record (with sea temperature), SNPP", d["base"]),
                              ("peuk_main", "main record, SNPP, 2018-2026 only", main18),
                              ("peuk_noaa20", "main record, NOAA-20, 2018-2026", main18)):
        x, _, _ = H.load_record(cfg, name, d["starts"])
        if base is main18:
            x = np.where(main18[:, None, None], x, np.nan)
        zr = H.zone(x, d["cells"], d["lon"], d["starts"], base)
        rec[label] = _slim(tests(zr["A"], zr["F"], sc, W))
    res["records"] = rec
    chl, _, _ = H.load_record(cfg, "chl", d["starts"])
    zc = H.zone(chl, d["cells"], d["lon"], d["starts"], d["base"])
    vc, at = disc_values(zc["A"], sc), H.sea_of(d["lon"])
    res["chlorophyll"] = _slim(tests(zc["A"], zc["F"], sc, W, v=vc)) | {
        "agreement": agreement(z["I"], zc["I"], d["cells"]),
        "by_sea": {m: _slim(tests(zc["A"], zc["F"], sc, W, (m,), v=vc)) | {               # post-hoc, see the change log
            "agreement": agreement(z["I"], zc["I"], d["cells"] & (at == m))} for m in H.SEAS}}
    res["exploratory"] = {}
    for name in ("syn_nosst", "pro_nosst"):
        x, _, _ = H.load_record(cfg, name, d["starts"])
        zx = H.zone(x, d["cells"], d["lon"], d["starts"], d["base"])
        res["exploratory"][name] = _slim(tests(zx["A"], zx["F"], sc, W))
    res["mechanism"] = mechanism(cfg, d, sc, v, W)
    H.OUT.mkdir(parents=True, exist_ok=True)
    (H.OUT / "comparison.json").write_text(json.dumps(res, indent=1, default=float))
    write_maps(d, z, sc)
    return res


def lift_periods(sc: dict, lags: int = LAGS) -> np.ndarray:
    """(period, lat, lon) True in the `lags` periods after a primary storm point passed within r_km of the cell."""
    out = np.zeros((len(sc["starts"]), sc["cells"].size), bool)
    for j, p1 in enumerate(sc["storm"]["post1"]):
        if p1 >= 0:
            out[p1:p1 + lags, sc["storm_idx"][j]] = True
    return out.reshape((-1,) + sc["cells"].shape)


def write_maps(d: dict, z: dict, sc: dict) -> None:
    """Per cell, for the figures: how often the water is hospitable, the mean anomaly in heatwaves, and the reach of
    each event (share of days in a heatwave, share of days in the 64 days after a cyclone)."""
    import xarray as xr

    month = d["starts"].month
    out = {}
    for name, keep in (("pre-monsoon", (month >= 3) & (month <= 6)), ("post-monsoon", month >= 9), ("all year", month > 0)):
        F = z["F"][z["slot"][keep & d["base"]]]
        out[f"normal {name}"] = (("lat", "lon"), np.nanmean(F, axis=0))
    free = np.zeros(z["A"].shape, bool)
    free[:, d["cells"]] = sc["cell_free"]
    hotc, norm = d["hw"] >= storms.HOT, d["hw"] < storms.NORMAL
    for name, m in (("heatwave", hotc), ("normal", norm)):
        x = np.where(m & free, z["A"], np.nan)
        n = np.isfinite(x).sum(axis=0)
        out[f"{name} anomaly"] = (("lat", "lon"), np.where(n >= 10, np.nanmean(x, axis=0), np.nan))
        out[f"{name} n"] = (("lat", "lon"), n)
    for name, m in (("heatwave reach", hotc), ("cyclone reach", lift_periods(sc))):
        share = (m * sc["days"][:, None, None]).sum(axis=0) / sc["days"].sum()
        out[name] = (("lat", "lon"), np.where(d["cells"], share, np.nan))
    xr.Dataset(out, coords={"lat": d["lat"], "lon": d["lon"]}).to_netcdf(H.OUT / "zone_maps.nc")
