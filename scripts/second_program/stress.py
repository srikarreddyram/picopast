"""Energy stress along the storms, computed again by a second program.

Written on 29 December 2026 from the text of the rules (docs/stress_index_preregistration.md, sections 1, 2 and 4), not from the code of
the project. It imports nothing from picopast and starts from the raw files: chlorophyll and organic carbon of Suomi NPP at 4.6 km, NOAA's
daily temperatures and the storm tracks. Land is what the satellite never saw as water, so the coast is its own as well.

    .venv/bin/python scripts/second_program/stress.py FOLDER        FOLDER: the project

Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from balance import km, spells, temperatures, tracks, warm_limit

DRAWS = 2000
PIXEL = 25 / 600 * 111.195                       # km from one row to the next


def read(path):
    """The logarithm of one map, south at the top as in the temperatures."""
    d = xr.open_dataset(path)
    v = d[next(iter(d.data_vars))].sortby("lat").sortby("lon").values.astype("float32")
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(v > 0, np.log10(v), np.nan).astype("float32")


def seen(path):
    return np.isfinite(read(path))


def offshore(ever):
    """Pixels at least 25 km from the nearest pixel that was never water."""
    land, near = ~ever, ~ever
    phi = np.radians((np.arange(600) + 0.5) * 25 / 600)[:, None]
    near = near.copy()
    for dy in range(-6, 7):
        for dx in range(-7, 8):
            shifted = np.zeros_like(land)
            a, b = slice(max(dy, 0), 600 + min(dy, 0)), slice(max(dx, 0), 1200 + min(dx, 0))
            c, d = slice(max(-dy, 0), 600 + min(-dy, 0)), slice(max(-dx, 0), 1200 + min(-dx, 0))
            shifted[a, b] = land[c, d]
            near |= shifted & (np.hypot(dy * PIXEL, dx * PIXEL * np.cos(phi)) < 25)
    return ~near


def cells(job):
    """Mean of the logarithm over the offshore pixels of each 0.25 degree cell, if at least 20% of its 36 pixels are valid."""
    path, mask = job
    v = np.where(mask, read(path), np.nan).reshape(100, 6, 200, 6)
    n = np.isfinite(v).sum(axis=(1, 3))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= 0.2 * 36, np.nansum(v, axis=(1, 3)) / n, np.nan).astype("float32").ravel()


def main(root):
    files = {v: {pd.Timestamp(p.name.split(".")[1][:8]): p for p in sorted((root / f"data/raw/viirs_snpp_{v}").glob("SNPP_VIIRS.*.8D.*.nc"))} for v in ("chl", "poc")}
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(2012, 2027) for k in range(46)])
    starts = starts[starts <= "2026-09-22"]
    ends = pd.DatetimeIndex([min(s + pd.Timedelta(days=7), pd.Timestamp(s.year, 12, 31)) for s in starts])
    slot, year, T = (starts.dayofyear.to_numpy() - 1) // 8, starts.year.to_numpy(), len(starts)
    with ProcessPoolExecutor(8) as pool:
        ever = np.zeros((600, 1200), bool)
        for s in pool.map(seen, [files["chl"][d] for d in starts if d in files["chl"]], chunksize=16):
            ever |= s
        mask = offshore(ever)
        maps = {}
        for v in ("chl", "poc"):
            there = [d for d in starts if d in files[v]]
            m = np.full((T, 20000), np.nan, dtype="float32")
            m[starts.get_indexer(there)] = list(pool.map(cells, [(files[v][d], mask) for d in there], chunksize=16))
            maps[v] = m

    days, lat, lon, t = temperatures(root)
    limit, number = warm_limit(days, t)
    late = np.flatnonzero(days >= "2011-10-01")
    hot, ocean = spells(t[late] > limit[number[late] - 1]), np.isfinite(t[late]).all(axis=0)
    flag_day = {d: i for i, d in enumerate(days[late])}
    where = {d: i for i, d in enumerate(days)}
    maps["sst"] = np.stack([t[[where[s + pd.Timedelta(days=j)] for j in range((e - s).days + 1)]].mean(axis=0) for s, e in zip(starts, ends)])
    cell_lat, cell_lon = (x.ravel() for x in np.meshgrid(lat, lon, indexing="ij"))

    base = year <= 2019
    odd = {}
    for v, m in maps.items():
        usual = np.full((46, m.shape[1]), np.nan, dtype="float32")
        for k in range(46):
            x = m[base & np.isin(slot, [(k - 1) % 46, k, (k + 1) % 46])]
            n = np.isfinite(x).sum(axis=0)
            with np.errstate(invalid="ignore", divide="ignore"):
                usual[k] = np.where(n >= 6, np.nansum(x, axis=0) / n, np.nan)
        odd[v] = m - usual[slot]

    fixes, strong = tracks(root)
    fix_days = fixes.day.values

    def value(v, p, c):
        if not 0 <= p < T:
            return np.nan
        x = odd[v][p, c]
        good = np.isfinite(x)
        return x[good].mean() if good.mean() >= 0.2 else np.nan

    def state(p, c):
        """ln demand for Q10 = 1 per e-fold, and ln supply."""
        chl, poc, sst = (value(v, p, c) for v in ("chl", "poc", "sst"))
        return sst / 10, np.log(10) * (chl + poc) / 2

    def two(p, c):
        x = np.array([state(p, c), state(p + 1, c)])
        good = np.isfinite(x).all(axis=1)
        return x[good].mean(axis=0) if good.any() else np.array([np.nan, np.nan])

    def heat_class(day, c):
        if day not in flag_day:
            return -1
        e = hot[flag_day[day], c].mean()
        return 1 if e >= 0.5 else 0 if e < 0.1 else -1

    out = []
    for r in strong.itertuples():
        c = np.flatnonzero(ocean & (km(cell_lat, cell_lon, r.LAT, r.LON) <= 150))
        pre = np.searchsorted(ends.values, (r.day - pd.Timedelta(days=2)).to_datetime64(), side="right") - 1
        post = np.searchsorted(starts.values, (r.day + pd.Timedelta(days=1)).to_datetime64(), side="left")
        cl = heat_class(r.day - pd.Timedelta(days=3), c)
        close = fix_days[km(fixes.LAT.values, fixes.LON.values, r.LAT, r.LON) <= 500]
        other = []
        for y in range(2012, 2027):
            shift = 46 * (y - r.day.year)
            a, b = pre + shift, post + shift
            if y == r.day.year or a < 0 or b + 1 >= T:
                continue
            if ((close >= starts[a].to_datetime64()) & (close <= ends[b + 1].to_datetime64())).any():
                continue
            d = r.day - pd.Timedelta(days=3)
            twin = pd.Timestamp(y, d.month, 28 if (d.month, d.day) == (2, 29) else d.day)
            if cl < 0 or heat_class(twin, c) != cl:
                continue
            change = two(b, c) - np.array(state(a, c))
            if np.isfinite(change).all():
                other.append(change)
        first, second = np.array(state(post, c)), np.array(state(post + 1, c))
        out.append((r.SID, cl, *state(pre, c), *two(post, c), *first, *second, *(np.mean(other, axis=0) if other else (np.nan, np.nan))))
    P = pd.DataFrame(out, columns=["sid", "cl", "d0", "s0", "d1", "s1", "da", "sa", "db", "sb", "dc", "sc"])

    def results(P, q10):
        w = np.log(q10)
        before, change, usual = w * P.d0 - P.s0, w * (P.d1 - P.d0) - (P.s1 - P.s0), w * P.dc - P.sc
        net, hw = change - usual, P.cl == 1
        a, b = w * P.da - P.sa, w * P.db - P.sb
        good = P.cl >= 0
        first = a.where(np.isfinite(a), b)
        relieved = np.isfinite(before) & (first < before) & np.isfinite(b)
        return {"H1 supply before a storm, heatwave minus normal (ln)": P.s0[hw].mean() - P.s0[P.cl == 0].mean(),
                "stress before a storm, heatwave minus normal (ln)": before[hw].mean() - before[P.cl == 0].mean(),
                "H2 change of stress, storm minus storm-free years (ln)": net[good].mean(),
                "supply in the same comparison (ln)": ((P.s1 - P.s0) - P.sc)[good].mean(),
                "H3 the same, heatwave minus normal (ln)": net[hw].mean() - net[P.cl == 0].mean(),
                "H4 still relieved 8 days later (%)": 100 * (b < before)[relieved].mean()}
    storms = P.sid.unique()
    of = {s: np.flatnonzero(P.sid.to_numpy() == s) for s in storms}
    rng = np.random.default_rng(1)
    picks = [np.concatenate([of[s] for s in rng.choice(storms, len(storms))]) for _ in range(DRAWS)]
    report = {"points": len(P), "storms": len(storms), "pixels at least 25 km from land": int(mask.sum())}
    for q in (2, 3):
        point, draws = results(P, q), pd.DataFrame([results(P.iloc[i].reset_index(drop=True), q) for i in picks])
        report[f"Q10 = {q}"] = {k: [round(float(v), 3), *(round(float(x), 3) for x in draws[k].quantile([0.025, 0.975]))] for k, v in point.items()}
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
