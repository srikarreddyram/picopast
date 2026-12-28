"""Which water a storm passed, when, how near and how strong: one row per storm and cell within 500 km of its track.

    python -m picopast.two_extremes.passages        # about a minute, once
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from picopast.config import Config, load_config
from picopast.two_extremes import world

FAR_KM = 500.0
FILE = world.OUT / "passages.npz"


def of_storm(lat: np.ndarray, lon: np.ndarray, wind: np.ndarray, hour: np.ndarray, r_km: float = FAR_KM) -> tuple[np.ndarray, ...]:
    """Cells within r_km of one track: flat index, nearest distance, the hour of the nearest approach and the wind then."""
    near = {}
    parts = [(i, *world.around(la, lo, r_km)) for i, (la, lo) in enumerate(zip(lat, lon))]
    cell = np.concatenate([c for _, c, _ in parts]) if parts else np.empty(0, int)
    if not cell.size:
        return (np.empty(0, int), *(np.empty(0) for _ in range(3)))
    d = np.concatenate([x for _, _, x in parts])
    k = np.concatenate([np.full(c.size, i) for i, c, _ in parts])
    order = np.lexsort((k, d, cell))                                   # nearest first inside each cell; ties go to the earlier hour
    first = np.r_[True, np.diff(cell[order]) != 0]
    near = order[first]
    return cell[near], d[near], hour[k[near]], wind[k[near]]


def build(cfg: Config, step_h: int = 2) -> dict:
    """Every storm of at least 34 kt since 1980. Positions every two hours: at most about 100 km apart."""
    t = world.tracks(cfg)
    t = t[(t["wind"] >= world.MIN_WIND_KT) & (t["time"].dt.hour % step_h == 0) & (t["lat"].abs() < 46)]
    keep = world.kept(cfg).ravel()
    hours = (t["time"] - pd.Timestamp("1970-01-01")).dt.total_seconds().to_numpy() / 3600
    out, sids = [], []
    for i, (sid, idx) in enumerate(t.groupby("sid", sort=True).indices.items()):
        c, d, h, w = of_storm(t["lat"].to_numpy()[idx], t["lon"].to_numpy()[idx], t["wind"].to_numpy()[idx], hours[idx])
        m = keep[c]
        out.append((np.full(m.sum(), i, np.int32), c[m].astype(np.int32), d[m].astype(np.float32), (h[m] // 24).astype(np.int32), w[m].astype(np.float32)))
        sids.append(sid)
    res = dict(zip(("storm", "cell", "km", "day", "wind"), (np.concatenate(x) for x in zip(*out))))
    res["sid"] = np.array(sids)
    world.OUT.mkdir(parents=True, exist_ok=True)
    np.savez(FILE, **res)
    return res


def load(cfg: Config) -> dict:
    return dict(np.load(FILE)) if FILE.exists() else build(cfg)


if __name__ == "__main__":
    p = build(load_config(None))
    print(f"{p['sid'].size:,} storms, {p['cell'].size:,} rows; within 150 km {np.sum(p['km'] <= 150):,}, within 300 km {np.sum(p['km'] <= 300):,}")
