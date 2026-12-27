"""How much of the sea heatwaves and cyclones reach, year by year, 1982-2026.

Added on 27 December 2026 after the comparison was seen (change log of ``docs/habitat_preregistration.md``). It is
descriptive and uses exposure only: daily heatwave flags against the fixed 1991-2020 normal, and storm tracks. No
phytoplankton is measured before 2012 and nothing is tested.

Waters: every sea cell of the box at 5 degrees north or higher. The comparison's study waters were chosen by the storm
tracks of 2012-2026, which would favour the recent years; they are reported as a check only.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from picopast import habitat as H
from picopast import storms
from picopast.habitat_compare import LAGS, N_BOOT, SEED, summary, year_weights

BLOCKS = ((1982, 1996), (1997, 2011), (2012, 2026))     # three equal blocks; the last one is the study period
LIFT_DAYS = 8 * LAGS                                    # a cyclone counts for 64 days, as in the balance


def heatwave_reach(hot: np.ndarray, days: pd.DatetimeIndex, weight: np.ndarray, chunk: int = 365) -> pd.Series:
    """{year: area-days in a heatwave / all area-days}, from daily 0/1 flags (day, lat, lon) and cell weights."""
    w = np.asarray(weight, float).ravel()
    daily = np.concatenate([hot[i:i + chunk].reshape(-1, w.size) @ w for i in range(0, len(days), chunk)]) / w.sum()
    return pd.Series(daily, index=days).groupby(days.year).mean()


def cyclone_reach(pts: pd.DataFrame, lat, lon, weight: np.ndarray, days: pd.DatetimeIndex, r_km: float = H.R_KM,
                  lift_days: int = LIFT_DAYS) -> pd.Series:
    """{year: area-days within `lift_days` after a storm passed within `r_km` / all area-days}. Each storm's area is
    counted once and belongs to the year of its first point, as in the balance."""
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    w = np.asarray(weight, float).ravel()
    n = pd.Series(1, index=days).groupby(days.year).sum()
    out = pd.Series(0.0, index=n.index)
    p = pts[(pts["time"] >= days[0]) & (pts["time"] < days[-1] + pd.Timedelta(days=1))]
    for _, q in p.groupby("sid"):
        hit = H.near_any(la, lo, q["lat"], q["lon"], r_km)
        out[q["time"].min().year] += w[hit].sum() * lift_days
    return out / (w.sum() * n)


def blocks(hw: pd.Series, cy: pd.Series, n_days: pd.Series, which=BLOCKS, n_boot: int = N_BOOT) -> list[dict]:
    """Per block of years: both shares and their ratio, weighted by the days of each year, whole years resampled."""
    out = []
    for a, b in which:
        n = n_days.loc[a:b].to_numpy(float)
        W = year_weights(n.size, n_boot, SEED) * n
        share = {k: (W @ s.loc[a:b].to_numpy(float)) / W.sum(axis=1) for k, s in (("heatwave", hw), ("cyclone", cy))}
        out.append({"from": a, "to": b, "years": int(n.size), "heatwave": summary(share["heatwave"]),
                    "cyclone": summary(share["cyclone"]), "times": summary(share["heatwave"] / share["cyclone"])})
    return out


def run(cfg) -> dict:
    """Writes ``reach_history.json``; needs the daily flags that ``picopast heatwave-end`` builds."""
    from picopast.habitat_compare import inputs
    from picopast.heatwave_end import cube_dir

    g = np.load(cube_dir(cfg) / "grid.npz")
    lat, lon, days = g["lat"], g["lon"], pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    hot = np.load(cube_dir(cfg) / "hot.npy", mmap_mode="r")
    pts = storms.track_points(cfg, start=str(days[0].date()))
    pts = pts[pts["primary"]]
    area = H.cell_area_km2(lat, lon)
    sea = g["ocean"] & (np.broadcast_to(lat[:, None], area.shape) >= H.LAT_MIN)
    n = pd.Series(1, index=days).groupby(days.year).sum()
    res = {"record": [str(days[0].date()), str(days[-1].date())], "lift_days": LIFT_DAYS, "radius_km": H.R_KM,
           "area_km2": float(area[sea].sum()), "storms": int(pts["sid"].nunique())}
    for name, cells in (("sea", sea), ("study_waters", inputs(cfg)["cells"])):
        w = np.where(cells, area, 0.0)
        hw, cy = heatwave_reach(hot, days, w), cyclone_reach(pts, lat, lon, w, days)
        res[name] = {"blocks": blocks(hw, cy, n),
                     "yearly": [{"year": int(y), "heatwave": float(hw[y]), "cyclone": float(cy[y])} for y in hw.index]}
    H.OUT.mkdir(parents=True, exist_ok=True)
    (H.OUT / "reach_history.json").write_text(json.dumps(res, indent=1, default=float))
    return res
