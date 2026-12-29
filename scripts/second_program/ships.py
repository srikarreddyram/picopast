"""The test against ship counts (check C), computed again by a second program.

Written on 29 December 2026 from the text of the rules (docs/trust_gate_preregistration.md, check C), not from the code of the project. It
imports nothing from picopast. It reads the table of counts (PANGAEA and BCO-DMO, 1993-2005) and our 8-day maps of MOANA from PACE.

    .venv/bin/python scripts/second_program/ships.py FOLDER        FOLDER: the project

Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

GROUPS = {"peuk": "picoeukaryotes", "syn": "Synechococcus", "pro": "Prochlorococcus"}


def surface(root):
    """One row per station: the shallowest sample in the upper 10 m. BCO-DMO only where PANGAEA has no station that day within 0.05 degrees."""
    d = pd.read_csv(root / "data/insitu/historical_counts_box.csv", low_memory=False)
    d["day"] = pd.to_datetime(d.time_utc, format="mixed", errors="coerce").dt.normalize()
    d = d.dropna(subset=["day", "lat", "lon", "depth_m"])
    a, b = d[d.source == "pangaea"], d[d.source == "bcodmo"]
    known = a[["day", "lat", "lon"]].drop_duplicates()
    m = b.reset_index().merge(known, on="day", suffixes=("", "_p"))
    twice = m[((m.lat - m.lat_p).abs() <= 0.05) & ((m.lon - m.lon_p).abs() <= 0.05)]["index"].unique()
    d = pd.concat([a, b.drop(index=twice)])
    d = d[d.depth_m <= 10]
    d["place"] = d.day.astype(str) + d.lat.round(3).astype(str) + "," + d.lon.round(3).astype(str)      # open: a station is a day and a position
    return d


def one(path):
    d = xr.open_dataset(path)
    good = d["flags"].values[0] == 0
    start, end = pd.Timestamp(d.attrs["period_start"]), pd.Timestamp(d.attrs["period_end"])
    middle = start + (end - start) / 2                                                                   # open: a period belongs to the month of its middle
    return middle.month, {g: np.where(good & (d[g].values[0] > 0), d[g].values[0], np.nan).astype("float32") for g in GROUPS}


def far_from_land(ever, lat):
    near = ~ever
    out, step = near.copy(), 25 / 600 * 111.195
    for dy in range(-6, 7):
        for dx in range(-7, 8):
            s = np.zeros_like(near)
            s[max(dy, 0):600 + min(dy, 0), max(dx, 0):1200 + min(dx, 0)] = near[max(-dy, 0):600 + min(-dy, 0), max(-dx, 0):1200 + min(-dx, 0)]
            out |= s & (np.hypot(dy * step, dx * step * np.cos(np.radians(lat))[:, None]) < 25)
    return ~out


def rank(a):
    return pd.Series(a).rank().to_numpy()


def rho(a, b):
    return float(np.corrcoef(rank(a), rank(b))[0, 1])


def main(root):
    paths = sorted((root / "data/interim/moana/operational/8D").glob("moana_*.nc"))
    lat, lon = (xr.open_dataset(paths[0])[c].values for c in ("lat", "lon"))
    total, count, ever = {(g, m): np.zeros((600, 1200)) for g in GROUPS for m in range(1, 13)}, {(g, m): np.zeros((600, 1200)) for g in GROUPS for m in range(1, 13)}, np.zeros((600, 1200), bool)
    with ProcessPoolExecutor(6) as pool:
        for month, maps in pool.map(one, paths, chunksize=4):
            for g, v in maps.items():
                good = np.isfinite(v)
                total[g, month] += np.where(good, v, 0)
                count[g, month] += good
            ever |= np.isfinite(maps["peuk"])
    sea = far_from_land(ever, lat)
    d, out = surface(root), {}
    for g, name in GROUPS.items():
        col = f"{g}_cells_ml"
        x = d[pd.to_numeric(d[col], errors="coerce") > 0].copy()
        x[col] = pd.to_numeric(x[col])
        x = x.sort_values("depth_m").groupby("place", as_index=False).first()
        rows = []
        for r in x.itertuples():
            i, j = int(np.abs(lat - r.lat).argmin()), int(np.abs(lon - r.lon).argmin())
            if not sea[i, j]:
                continue
            block = np.s_[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2]
            n = count[g, r.day.month][block]
            v = np.where(n > 0, total[g, r.day.month][block] / np.maximum(n, 1), np.nan)
            if np.isfinite(v).sum() >= 5:
                rows.append((r.cruise, r.lon, getattr(r, col), np.nanmedian(v)))
        m = pd.DataFrame(rows, columns=["cruise", "lon", "count", "pace"])

        def test(m):
            of = [np.flatnonzero(m.cruise.to_numpy() == c) for c in m.cruise.unique()]
            rng, draws = np.random.default_rng(1), []
            for _ in range(2000):
                i = np.concatenate([of[k] for k in rng.integers(0, len(of), len(of))])
                draws.append(rho(m["count"].to_numpy()[i], m.pace.to_numpy()[i]))
            return {"stations": len(m), "cruises": len(of), "rho": [round(v, 2) for v in (rho(m["count"], m.pace), *np.nanquantile(draws, [0.025, 0.975]))]}
        out[name] = test(m)
        if g == "peuk":
            out[name + ", Arabian Sea"] = test(m[m.lon < 77.5].reset_index(drop=True))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
