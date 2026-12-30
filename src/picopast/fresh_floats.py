"""Do floats in the water see that heatwaves take less in the fresh part of the Bay of Bengal?

Rules: ``docs/accuracy_preregistration.md``, Part P, written before any measured value was split by salinity. Part of ``picopast fresh-lid``.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from picopast import floats as F
from picopast import habitat as H
from picopast import storms
from picopast.config import Config, load_config
from picopast.fresh_lid import OUT

SEEN = 2.8                                       # spreads by chance: what a test at 5% finds four times in five


def with_thirds(cfg: Config, d: pd.DataFrame) -> pd.DataFrame:
    """The profiles of the Bay with the salinity third of their cell and 8 days, by the cut points of Part O."""
    from picopast import habitat_ocean as O
    from picopast.habitat_compare import FOUR

    ocean, (starts, ends) = O.build(cfg), H.calendar()
    at = H.period_index(d["time"], starts, ends)
    iy = np.abs(ocean["lat"].values[:, None] - d["lat"].to_numpy()).argmin(0)
    ix = np.abs(ocean["lon"].values[:, None] - d["lon"].to_numpy()).argmin(0)
    salt = np.where(at >= 0, ocean["sss"].values[np.maximum(at, 0), iy, ix], np.nan)
    cuts = np.array(json.loads((OUT / "fresh_lid.json").read_text())["O1"]["cuts"])[d["season"].map({s: i for i, s in enumerate(FOUR)}).to_numpy(int)]
    third = np.where(np.isfinite(salt), (salt > cuts[:, 0]).astype(int) + (salt > cuts[:, 1]), -1)
    d = d.assign(salinity=salt, third=third)
    return d[(d["sea"] == H.SEAS[1]) & (d["lat"] >= H.LAT_MIN) & d["free"] & d["heat"].notna() & (third >= 0) & np.isfinite(d["sat_chl_usual"])].reset_index(drop=True)


def steps(q: pd.DataFrame, measure, n_boot: int = F.N_BOOT) -> np.ndarray:
    """(draws, 3): the heatwave step of each salinity third, with a level per float, month and third. ``measure``: a column or values."""
    y = (q[measure] if isinstance(measure, str) else pd.Series(measure)).to_numpy(float)
    ok = np.isfinite(y)
    q, y = q[ok].reset_index(drop=True), y[ok]
    t = np.eye(3)[q["third"].to_numpy(int)]
    a, b = pd.factorize(q["wmo"])[0], pd.factorize(q["month"])[0]
    X = np.column_stack([np.eye(a.max() + 1)[a], np.eye(b.max() + 1)[b], q["sat_chl_usual"], t, t * q["heat"].to_numpy(float)[:, None]])
    year = q["year"].to_numpy()
    years = np.unique(year)
    A = np.stack([X[year == k].T @ X[year == k] for k in years])
    B = np.stack([X[year == k].T @ y[year == k] for k in years])
    tiny = 1e-6 * np.eye(X.shape[1])
    got = np.array([np.linalg.solve(np.tensordot(w, A, 1) + tiny, w @ B)[-3:] for w in F.year_weights(len(years), n_boot, F.SEED)])
    for i in range(3):                           # a draw without a heatwave in a third says nothing about it
        n = np.array([(q["heat"].to_numpy() * t[:, i])[year == k].sum() for k in years])
        got[(F.year_weights(len(years), n_boot, F.SEED) @ n) == 0, i] = np.nan
    return got


def states(cfg: Config, q: pd.DataFrame) -> dict[int, np.ndarray]:
    """The heatwave class of each profile's place and day in 27 other years."""
    from picopast.heatwave_end import cube_dir

    g, hot = np.load(cube_dir(cfg) / "grid.npz"), np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")
    days = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    discs = [storms.disc(g["lat"], g["lon"], a, b, storms.R_KM, g["ocean"]) for a, b in zip(q["lat"], q["lon"])]
    out = {}
    for s in F.SHIFTS:
        k, share = days.get_indexer((q["time"] + pd.DateOffset(years=s)).dt.normalize()), np.full(len(q), np.nan)
        for i in np.argsort(k):
            if k[i] >= 0 and discs[i][0].size:
                share[i] = np.asarray(hot[k[i]])[discs[i]].mean()
        out[s] = H.heatwave_class(share)
    return out


def quoted(draws: np.ndarray, chance: list[float]) -> dict:
    """The estimate with the wider of its two intervals: from redrawn years, or from the spread over wrong years."""
    r, sd = F.summary(draws), float(np.nanstd(chance, ddof=1))
    wide = {"lo": r["estimate"] - 1.96 * sd, "hi": r["estimate"] + 1.96 * sd}
    narrow = {"lo": r["lo"], "hi": r["hi"]}
    pick = max((narrow, wide), key=lambda i: i["hi"] - i["lo"])
    return {"estimate": r["estimate"], **pick, "years_redrawn": narrow, "wrong_years": wide, "sd_by_chance": sd}


def reading(p1: dict, fresh: dict, p2: dict) -> str:
    sees, hides = p1["lo"] > 0, fresh["hi"] < 0 and p2["hi"] < 0
    return "both" if sees and hides else "the floats see the shelter" if sees else "the satellite hides a loss" if hides else "the floats cannot tell"


def run(cfg: Config | None = None, n_boot: int = F.N_BOOT) -> dict:
    cfg = cfg or load_config()
    q = with_thirds(cfg, pd.read_parquet(F.OUT / "profiles_beside.parquet"))
    other = states(cfg, q)

    def by_chance(measure) -> np.ndarray:
        rows = []
        for h in other.values():
            z = q.assign(heat=h)
            keep = z["heat"].notna().to_numpy()
            m = measure if isinstance(measure, str) else np.asarray(measure)[keep]
            rows.append(steps(z[keep].reset_index(drop=True), m, 1)[0])
        return np.array(rows)

    def full(measure) -> dict:
        real, chance = steps(q, measure, n_boot), by_chance(measure)
        return {"steps": [quoted(real[:, i], chance[:, i]) for i in range(3)], "difference": quoted(real[:, 0] - real[:, 2], chance[:, 0] - chance[:, 2])}

    both = np.isfinite(q["chl20"]) & np.isfinite(q["sat_chl"])
    res = {"floats": full("chl20"), "satellite": full("sat_chl"), "scatter": full("bbp20"), "night": full(np.where(q["day"], np.nan, q["chl20"])),
           "floats, profiles with both": full(np.where(both, q["chl20"], np.nan)), "satellite, profiles with both": full(np.where(both, q["sat_chl"], np.nan)),
           "floats minus satellite": full(np.where(both, q["chl20"] - q["sat_chl"], np.nan))}
    p1, fresh, p2 = res["floats"]["difference"], res["floats"]["steps"][0], res["floats minus satellite"]["steps"][0]
    ok = q[np.isfinite(q["chl20"])]
    n = ok.groupby(["third", "heat"]).agg(profiles=("wmo", "size"), floats=("wmo", "nunique")).reset_index().to_dict("records")
    out = {"reading": reading(p1, fresh, p2), "measures": res, "could_show": SEEN * p1["sd_by_chance"], "counts": n}
    (OUT / "fresh_floats.json").write_text(json.dumps(out, indent=1, default=float))
    return out
