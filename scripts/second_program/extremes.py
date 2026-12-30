"""How heatwaves and cyclones change the water, computed again by a second program: strength, fresh water, tipping and refuges.

Written on 30 December 2026 from the text of the rules (docs/accuracy_preregistration.md, Parts N, O, S and T), after their results were known,
and not from the code of the project. It imports nothing from picopast and starts from the raw files: NOAA's daily temperatures, the storm
tracks, the daily salinity of Copernicus and the 0.25 degree index record. All sums are taken over one long table of cells and periods.

    .venv/bin/python scripts/second_program/extremes.py FOLDER [RECORD.npy]

Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from balance import LAST, km, spells, temperatures, tracks, warm_limit

DRAWS, YEARS = 2000, 15


# ------------------------------------------------------------------ arithmetic

def tally(frame, value, keys, group, n_keys, n_groups=2):
    """Area and area x value by year, key and group."""
    v = frame[value].to_numpy(float)
    ok = np.isfinite(v)
    f = frame[ok]
    at = (f["y"].to_numpy() * n_keys + f[keys].to_numpy()) * n_groups + f[group].to_numpy()
    size = YEARS * n_keys * n_groups
    out = [np.bincount(at, x, size).reshape(YEARS, n_keys, n_groups) for x in (f["area"], f["area"] * v[ok])]
    return np.stack(out, axis=-1)


def step(t, w):
    """Group 1 minus group 0 for each key, and the weight a b / (a + b), for every row of ``w`` (draws x years)."""
    s = np.tensordot(w, t, 1)
    a, b = s[:, :, 1, 0], s[:, :, 0, 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        d, k = s[:, :, 1, 1] / a - s[:, :, 0, 1] / b, a * b / (a + b)
    good = np.isfinite(d) & np.isfinite(k)
    return np.where(good, d, 0), np.where(good, k, 0)


def pooled(d, k, axis=1):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (d * k).sum(axis=axis) / k.sum(axis=axis)


def redraw(rng, which):
    """First row: every year of ``which`` once; the others: as many years drawn from them with replacement."""
    w = np.zeros((DRAWS + 1, YEARS))
    w[0, which] = 1
    for i in range(1, DRAWS + 1):
        np.add.at(w[i], rng.choice(which, len(which)), 1)
    return w


def told(x, moved=()):
    """Estimate and 95% interval in the wider of two ways: years drawn anew, or the spread of the same number with heatwaves moved to wrong years."""
    lo, hi = np.nanpercentile(x[1:], [2.5, 97.5])
    if len(moved):
        half = 1.96 * np.std(moved, ddof=1)
        if 2 * half > hi - lo:
            lo, hi = x[0] - half, x[0] + half
    return [float(x[0]), float(lo), float(hi)]


def ranks(a):
    return pd.Series(a).rank().to_numpy()


def in_thirds(values):
    """0, 1, 2 from the lowest to the highest third."""
    return np.minimum((pd.Series(values).rank(method="first").to_numpy() - 1) * 3 // len(values), 2).astype(int)


# ------------------------------------------------------------------ inputs

def salinity(root, starts, ends, lat, lon):
    """Mean of every period at the given cells. The late files are shifted by their mean difference from the early ones where both have the day."""
    row, col = np.round((lat - 0.125) / 0.25).astype(int) * 2, np.round((lon - 50.125) / 0.25).astype(int) * 2
    found = {"my": {}, "nrt": {}}
    for kind, days in found.items():
        for f in sorted((root / "data/raw/copernicus/armor3d_sss").glob(f"armor3d_sss_{kind}_*.nc")):
            with xr.open_dataset(f) as ds:
                box = ds["so"].isel(depth=0) if "depth" in ds["so"].dims else ds["so"]
                box = box.values
                four = np.stack([box[:, row + i, col + j] for i in (0, 1) for j in (0, 1)])
                n = np.isfinite(four).sum(axis=0)
                mean = np.where(n >= 2, np.nansum(four, axis=0) / np.maximum(n, 1), np.nan)
                for d, x in zip(pd.DatetimeIndex(ds.time.values).normalize(), mean):
                    days.setdefault(d, x)
    early, late = found["my"], found["nrt"]
    shift = np.nanmean([late[d] - early[d] for d in early if d in late and d <= pd.Timestamp("2025-06-30")], axis=0)
    out = np.full((len(starts), len(lat)), np.nan)
    for i, (a, b) in enumerate(zip(starts, ends)):
        x = [early[d] if d < pd.Timestamp("2025-07-01") else late[d] - shift for d in pd.date_range(a, b) if d in (early if d < pd.Timestamp("2025-07-01") else late)]
        if x:
            n = np.isfinite(x).sum(axis=0)
            out[i] = np.where(n > 0, np.nansum(x, axis=0) / np.maximum(n, 1), np.nan)
    return out


def warmth(days, t, number, limit):
    """For every day from 2012 on: distance from the normal of 1991-2020 as a share of the distance between normal and limit."""
    year = days.year.to_numpy()
    base = (year >= 1991) & (year <= 2020)
    daily = pd.DataFrame(t[base]).rolling(11, center=True, min_periods=1).mean().to_numpy()                # open: the window is cut at both ends of the 30 years
    mean = np.stack([daily[number[base] == n].mean(axis=0) if n != 60 else np.full(t.shape[1], np.nan) for n in range(1, 367)])
    mean[59] = (mean[58] + mean[60]) / 2
    mean = pd.DataFrame(np.concatenate([mean[-15:], mean, mean[:15]])).rolling(31, center=True).mean().to_numpy()[15:-15]
    late = year >= 2012
    n = number[late] - 1
    gap = limit[n] - mean[n]
    return days[late], np.where(gap > 0, (t[late] - mean[n]) / np.where(gap > 0, gap, 1), np.nan)


# ------------------------------------------------------------------ main

def main(root, record=None):
    rng = np.random.default_rng(5)                                                               # not the seed of the project
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(2012, 2027) for k in range(46)])
    starts = starts[starts <= LAST]
    ends = pd.DatetimeIndex([min(s + pd.Timedelta(days=7), pd.Timestamp(s.year, 12, 31)) for s in starts])
    T, year, slot = len(starts), starts.year.to_numpy(), (starts.dayofyear.to_numpy() - 1) // 8
    index = np.load(record) if record else xr.open_dataset(root / "data/interim/climate/cells_peuk_no_sst_snpp.nc")["peuk"].reindex(time=starts).values.reshape(T, -1)

    # waters
    days, lat, lon, t = temperatures(root)
    la, lo = (x.ravel() for x in np.meshgrid(lat, lon, indexing="ij"))
    fixes, strong = tracks(root)
    strong = strong[strong.day <= ends[-1]]
    reach = np.zeros(la.size, bool)
    for a, b in zip(strong.LAT, strong.LON):
        reach |= km(la, lo, a, b) <= 300
    study = np.flatnonzero(reach & (la >= 5) & np.isfinite(index).any(axis=0))
    la, lo, index, t = la[study], lo[study], index[:, study], t[:, study]
    N, area, sea = len(study), np.cos(np.radians(la)), (lo >= 77.5).astype(int)

    # good or poor, and how often good
    base = year <= 2019
    good = np.full(index.shape, np.nan)
    for s in (0, 1):
        x = index[:, sea == s]
        good[:, sea == s] = np.where(np.isfinite(x), x > np.nanmedian(x[base]), np.nan)
    usual = np.full((46, N), np.nan)
    for k in range(46):
        x = good[base & np.isin((slot - k + 1) % 46, (0, 1, 2))]
        n = np.isfinite(x).sum(axis=0)
        usual[k] = np.where(n >= 6, np.nansum(x, axis=0) / np.maximum(n, 1), np.nan)
    usual = usual[slot]

    # heatwaves
    limit, number = warm_limit(days, t)
    from_ = np.flatnonzero(days >= "2011-10-01")
    hot = spells(t[from_] > limit[number[from_] - 1])
    where = pd.Series(np.arange(len(from_)), index=days[from_])
    share = np.stack([hot[where[a]:where[b] + 1].mean(axis=0) for a, b in zip(starts, ends)])
    day12, strength = warmth(days, t, number, limit)
    where = pd.Series(np.arange(len(day12)), index=day12)
    strength = np.stack([strength[where[a]:where[b] + 1].mean(axis=0) for a, b in zip(starts, ends)])
    del t, hot

    # storms
    p = np.searchsorted(starts.values, fixes.day.values, side="right") - 1
    inside = fixes.day.values <= ends[-1].to_datetime64()
    close = np.zeros((T, N), bool)
    for i, a, b in zip(p[inside], fixes.LAT.values[inside], fixes.LON.values[inside]):
        close[i] |= km(la, lo, a, b) <= 500
    quiet = ~(close | np.roll(close, 1, axis=0) | np.roll(close, 2, axis=0))
    quiet[:2] = False                                                                            # open: the two periods before are not known at the start

    season = np.select([starts.month <= 2, starts.month <= 6, starts.month <= 8], [0, 1, 2], 3)
    i, c = (x.ravel() for x in np.meshgrid(np.arange(T), np.arange(N), indexing="ij"))
    f = pd.DataFrame({"i": i, "c": c, "y": year[i] - 2012, "area": area[c], "sea": sea[c], "season": season[i], "good": good.ravel(), "usual": usual.ravel(), "quiet": quiet.ravel(), "share": share.ravel()})
    f["odd"], f["often"] = f.good - f.usual, np.select([f.usual < 1 / 3, f.usual <= 2 / 3], [0, 1], 2)
    f["before"] = np.concatenate([np.full(N, np.nan), good[:-1].ravel()])
    f["heat"] = np.select([f.share >= 0.5, f.share < 0.1], [1, 0], -1)
    every, out = redraw(rng, np.arange(YEARS)), {}
    f["place_season"] = f.sea * 4 + f.season

    # ---------------- Part N: the strongest third of heatwave water against the weakest
    h = f[f.heat == 1].copy()
    h["power"] = strength.ravel()[h.index]
    h = h[np.isfinite(h.power)]
    h["third"] = in_thirds(h.power.to_numpy())
    ends_only = h[h.quiet & (h.third != 1)]
    out["N1 strongest minus weakest third"] = told(pooled(*step(tally(ends_only.assign(g=ends_only.third // 2), "odd", "place_season", "g", 8), every)))
    n = f[f.quiet & (f.heat == 0)]
    for j, name in ((0, "weakest"), (2, "strongest")):
        both = pd.concat([n.assign(g=0), h[h.quiet & (h.third == j)].assign(g=1)])
        out[f"N1 {name} third against normal water"] = told(pooled(*step(tally(both, "odd", "place_season", "g", 8), every)))
    del h, n

    # ---------------- Part O: heatwaves over the freshest and the saltiest third of the Bay
    bay = np.flatnonzero(sea == 1)
    salt = np.full((T, N), np.nan)
    salt[:, bay] = salinity(root, starts, ends, la[bay], lo[bay])
    b = f[f.sea == 1].copy()
    b["salt"] = salt.ravel()[b.index]
    b = b[np.isfinite(b.salt)]
    b["third"] = 0
    for s in range(4):
        m = b.season == s
        b.loc[m, "third"] = in_thirds(b.salt[m].to_numpy())
    b = b[b.quiet & (b.heat >= 0)]
    b["key"] = b.season * 3 + b.third
    s = np.tensordot(every, tally(b, "odd", "key", "heat", 12), 1).reshape(-1, 4, 3, 2, 2)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = s[..., 1, 1] / s[..., 1, 0] - s[..., 0, 1] / s[..., 0, 0]
    least = s[..., 0][:, :, [0, 2]].min(axis=(2, 3))
    out["O1 freshest minus saltiest third"] = told(pooled(np.nan_to_num(d[..., 0] - d[..., 2]), least))
    del b, salt

    # ---------------- Part S: tipped over or held down
    f["key"] = f.place_season * 3 + f.often

    def ways(x):
        x = x[x.quiet & (x.heat >= 0) & np.isfinite(x.usual)]
        return {"S1 good water turns poor in heatwaves": tally(x[x.before == 1].assign(v=lambda q: 1 - q.good), "v", "key", "heat", 24),
                "S2 poor water recovers in heatwaves": tally(x[x.before == 0].assign(v=lambda q: q.good), "v", "key", "heat", 24)}

    def moved(n):
        """The heatwaves of other years, n years on."""
        x = np.roll(share, 46 * n, axis=0).ravel()
        return np.select([x >= 0.5, x < 0.1], [1, 0], -1)

    wrong = [moved(n) for n in range(1, 15)]
    slim = f[["y", "area", "good", "before", "quiet", "usual", "key"]]
    true = {k: pooled(*step(v, every)) for k, v in ways(f).items()}
    off = [{k: pooled(*step(v, every[:1]))[0] for k, v in ways(slim.assign(heat=w)).items()} for w in wrong]
    for k, x in true.items():
        out[k] = told(x, [o[k] for o in off])

    rows = []
    for _, g in strong[strong.LAT >= 5].groupby("SID"):
        first, last = np.full(N, T), np.full(N, -1)
        for r in g.itertuples():
            under = km(la, lo, r.LAT, r.LON) <= 150
            before = np.searchsorted(ends.values, (r.day - pd.Timedelta(days=2)).to_datetime64(), side="right") - 1
            after = np.searchsorted(starts.values, (r.day + pd.Timedelta(days=1)).to_datetime64(), side="left")
            first[under], last[under] = np.minimum(first[under], before), np.maximum(last[under], after)
        c = np.flatnonzero((first >= 0) & (last > first) & (last < T))
        rows.append(pd.DataFrame({"a": first[c], "b": last[c], "c": c}))
    hit = pd.concat(rows)
    hit = hit[(hit.b - hit.a).isin((2, 3))]
    crossings = []
    for gap in (2, 3):
        calm = np.logical_and.reduce([~close[j:T - gap + j] for j in range(gap + 1)])
        a, c = np.nonzero(calm)
        crossings += [pd.DataFrame({"a": a, "b": a + gap, "c": c, "g": 0}), hit[hit.b - hit.a == gap].assign(g=1)]
    x = pd.concat(crossings)
    a, b, c = (x[k].to_numpy() for k in "abc")
    x = x.assign(y=year[b] - 2012, area=area[c], was=good[a, c], now=good[b, c], use=usual[b, c])
    x["key"] = (((b - a) - 2) * 8 + sea[c] * 4 + season[b]) * 3 + np.select([x.use < 1 / 3, x.use <= 2 / 3], [0, 1], 2)
    x = x[np.isfinite(x.use)]
    out["S3 poor water recovers after a cyclone"] = told(pooled(*step(tally(x[x.was == 0], "now", "key", "g", 48), every)))
    out["S4 good water turns poor after a cyclone"] = told(pooled(*step(tally(x[x.was == 1].assign(v=lambda q: 1 - q.now), "v", "key", "g", 48), every)))
    del x, crossings

    # ---------------- Part T: refuges, from 2012-2019, tested on 2020-2026
    corner = pd.MultiIndex.from_arrays([np.floor(la).astype(int), np.floor(lo).astype(int)])
    square, names = pd.factorize(corner, sort=True)
    P = len(names)
    side = (pd.Series(area * sea).groupby(square).sum() / pd.Series(area).groupby(square).sum() >= 0.5).to_numpy().astype(int)
    q = f[f.quiet & np.isfinite(f.odd)][["c", "y", "area", "season", "good", "odd", "heat"]].copy()
    q["key"] = square[q.c] * 4 + q.season
    old, new = np.arange(8), np.arange(8, YEARS)

    def lost(t, w):
        d, k = step(t, w)
        return d.reshape(-1, P, 4), k.reshape(-1, P, 4)

    now = q[q.heat >= 0]
    sums = tally(now, "odd", "key", "heat", 4 * P)
    early = now[now.y < 8]
    calm = early[early.heat == 0].assign(p=lambda z: square[z.c], v=lambda z: z.area * z.good).groupby("p")[["v", "area"]].sum().reindex(range(P))
    often = (calm.v / calm.area).fillna(0).to_numpy()
    seen = now[now.heat == 1].assign(p=lambda z: square[z.c], half=lambda z: z.y >= 8).groupby(["half", "p"]).size().unstack(fill_value=0).reindex(columns=range(P), fill_value=0)
    able = np.flatnonzero((often >= 1 / 3) & (seen.min(axis=0).to_numpy() >= 100))
    w1, w2 = redraw(rng, old), redraw(rng, new)
    first = pooled(*lost(sums, w1), axis=2)
    refuge, rank_often = np.zeros(P, bool), np.zeros(P, int)
    for s in (0, 1):
        mine = able[side[able] == s]
        refuge[mine[in_thirds(first[0, mine]) == 2]] = True
        rank_often[mine] = in_thirds(often[mine])
    other = np.setdiff1d(able, np.flatnonzero(refuge))

    def gap(d, k, stratum):
        """Refuges minus the other candidates within each stratum of squares."""
        parts = []
        for v in np.unique(stratum[able]):
            mine = [z[stratum[z] == v] for z in (np.flatnonzero(refuge), other)]
            if min(map(len, mine)):
                (r, kr), (o, ko) = ((pooled(d[:, z], k[:, z], (1, 2)), k[:, z].sum(axis=(1, 2))) for z in mine)
                parts.append((r - o, kr * ko / (kr + ko)))
        return pooled(*(np.nan_to_num(np.stack(z, axis=1)) for z in zip(*parts)))

    def alike(x, z):
        ok = np.isfinite(x) & np.isfinite(z)
        return np.corrcoef(ranks(x[ok]), ranks(z[ok]))[0, 1]

    def tests(t, w, start):
        d, k = lost(t, w)
        z = pooled(d, k, axis=2)
        return {"T1 same places, rank correlation": np.array([alike(start[j][able], z[j][able]) for j in range(len(w))]),
                "T2 refuges minus the others": gap(d, k, side), "T3 the same among equally good places": gap(d, k, side * 3 + rank_often)}, d, k

    true, d, k = tests(sums, w2, first)
    off = []
    for w in wrong:
        g = w[q.index]
        m = g >= 0
        off.append({n: v[0] for n, v in tests(tally(q[m].assign(heat=g[m]), "odd", "key", "heat", 4 * P), w2[:1], first)[0].items()})
    for n, v in true.items():
        out[n] = told(v, [o[n] for o in off])
    for n, z in (("refuges", np.flatnonzero(refuge)), ("others", other)):
        out[f"T {n}, change in heatwaves"] = told(pooled(d[:, z], k[:, z], (1, 2)))
    out["squares"] = [[int(v) for v in names[j]] for j in np.flatnonzero(refuge)]
    out["candidates"] = len(able)
    out["storm crossings"] = len(hit)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
