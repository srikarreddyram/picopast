"""The balance of heatwaves and cyclones, computed again by a second program.

Written on 29 December 2026 from the text of the rules (docs/habitat_preregistration.md, Part A, and the definitions of storms and
heatwaves in docs/cyclone_heatwave_preregistration.md), not from the code of the project. It imports nothing from picopast and starts from
the raw files: NOAA's daily temperatures, the storm tracks and the 0.25 degree index record. It finds the heatwaves itself.

    .venv/bin/python scripts/second_program/balance.py FOLDER [RECORD.npy] [without-the-trend]

FOLDER: the project; RECORD: made by record.py (default: the project's); without-the-trend: the warming of every cell is taken out of its
temperatures before the heatwaves are found (docs/accuracy_preregistration.md, Part M).
Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

EARTH = 6371.0
LAST = "2026-09-22"                 # start of the last period of the record
DRAWS = 2000


def km(lat1, lon1, lat2, lon2):
    a, b, c, d = (np.radians(np.asarray(x, dtype="float64")) for x in (lat1, lon1, lat2, lon2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 2 * EARTH * np.arcsin(np.minimum(1, np.sqrt(h)))


# ------------------------------------------------------------------ heatwaves, from the daily temperatures

def temperatures(root, first=1991):
    parts = [xr.open_dataset(root / f"data/raw/oisst/oisst_v2.1_box_{y}.nc")["sst"] for y in range(first, 2027)]
    sst = xr.concat(parts, dim="time")
    return pd.DatetimeIndex(sst.time.values), sst.lat.values, sst.lon.values, sst.values.reshape(sst.sizes["time"], -1)


def without_the_trend(days, t):
    """The temperatures from 1991 on without each cell's warming. The trend is the straight line through the means of the years 1982-2025: in the
    mean of a whole year the seasons cancel, so no normal is needed first. Changes ``t``. Also gives the warming in degrees per decade."""
    year = days.year.to_numpy()
    whole = np.arange(1982, 2026)
    c = whole - whole.mean()
    slope = c @ np.stack([t[year == y].mean(axis=0, dtype="float64") for y in whole]) / (c @ c)
    for y in range(1991, year.max() + 1):
        now = year == y
        t[now] -= (((days[now] - pd.Timestamp("2006-01-01")).days.to_numpy() / 365.25)[:, None] * slope).astype("float32")
    late = year >= 1991
    return days[late], t[late], 10 * slope


def leap_day_number(days):
    """1 to 366 in the calendar of a leap year, so that 1 March always has the same number."""
    n = days.dayofyear.to_numpy().copy()
    n[(~days.is_leap_year) & (n >= 60)] += 1
    return n


def warm_limit(days, t):
    """The 90th percentile of 1991-2020 for every cell and day of the year: 11-day window, then a 31-day running mean."""
    number, year = leap_day_number(days), days.year.to_numpy()
    base = (year >= 1991) & (year <= 2020)
    where = {(y, n): i for i, (y, n) in enumerate(zip(year, number))}
    first, last = np.flatnonzero(base)[[0, -1]]
    out = np.full((367, t.shape[1]), np.nan, dtype="float32")
    for n in range(1, 367):
        if n == 60:
            continue                                                                            # 29 February: from its neighbours, below
        rows = [i + d for y in range(1991, 2021) if (i := where.get((y, n))) is not None for d in range(-5, 6) if first <= i + d <= last]
        out[n] = np.percentile(t[rows], 90, axis=0)
    out[60] = (out[59] + out[61]) / 2
    ring = np.concatenate([out[1:][-15:], out[1:], out[1:][:15]])
    total = np.cumsum(np.concatenate([np.zeros((1, ring.shape[1])), ring]), axis=0, dtype="float64")
    return ((total[31:] - total[:-31]) / 31).astype("float32"), number                            # row 0 = day 1


def spells(hot):
    """At least five days in a row above the limit; two such spells with a gap of at most two days are one."""
    out = np.zeros_like(hot)
    for c in np.flatnonzero(hot.any(axis=0)):
        edge = np.diff(np.concatenate([[0], hot[:, c].astype("int8"), [0]]))
        runs = [(a, b) for a, b in zip(np.flatnonzero(edge == 1), np.flatnonzero(edge == -1)) if b - a >= 5]
        joined = []
        for a, b in runs:
            if joined and a - joined[-1][1] <= 2:
                joined[-1][1] = b
            else:
                joined.append([a, b])
        for a, b in joined:
            out[a:b, c] = True
    return out


# ------------------------------------------------------------------ storms

def tracks(root):
    t = pd.read_csv(root / "data/raw/ibtracs/ibtracs.NI.list.csv", skiprows=[1], low_memory=False, na_values=[" ", ""], keep_default_na=False)
    t["time"] = pd.to_datetime(t["ISO_TIME"])
    for c in ("LAT", "LON", "USA_WIND", "DIST2LAND"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    t = t[(t.time >= "2012-01-01") & t.time.dt.hour.isin([0, 6, 12, 18]) & (t.time.dt.minute == 0) & t.LAT.notna() & t.LON.notna()]
    t = t.assign(day=t.time.dt.normalize()).reset_index(drop=True)
    inside = t.LAT.between(0, 25) & t.LON.between(50, 100)
    return t, t[inside & (t.USA_WIND >= 34) & (t.DIST2LAND >= 50)].reset_index(drop=True)


# ------------------------------------------------------------------ main

def main(root, *options):
    flat = "without-the-trend" in options
    record = next((o for o in options if o.endswith(".npy")), None)
    days, lat, lon, t = temperatures(root, 1982 if flat else 1991)
    if flat:
        days, t, warming = without_the_trend(days, t)
    limit, number = warm_limit(days, t)
    late = np.flatnonzero(days >= "2011-10-01")
    hot = spells(t[late] > limit[number[late] - 1])
    ocean = np.isfinite(t[late]).all(axis=0)
    flag_day = {d: i for i, d in enumerate(days[late])}
    cell_lat, cell_lon = (x.ravel() for x in np.meshgrid(lat, lon, indexing="ij"))

    # the calendar: 46 periods a year, the last one cut at 31 December
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(2012, 2027) for k in range(46)])
    starts = starts[starts <= LAST]
    ends = pd.DatetimeIndex([min(s + pd.Timedelta(days=7), pd.Timestamp(s.year, 12, 31)) for s in starts])
    length, slot, year, month = (ends - starts).days.to_numpy() + 1, (starts.dayofyear.to_numpy() - 1) // 8, starts.year.to_numpy(), starts.month.to_numpy()
    T = len(starts)

    index = np.load(record) if record else xr.open_dataset(root / "data/interim/climate/cells_peuk_no_sst_snpp.nc")["peuk"].reindex(time=starts).values.reshape(T, -1)
    fixes, strong = tracks(root)
    strong = strong[strong.day <= ends[-1]].reset_index(drop=True)

    # waters
    near = np.zeros(len(cell_lat), bool)
    for a, b in zip(strong.LAT, strong.LON):
        near |= km(cell_lat, cell_lon, a, b) <= 300
    study = near & (cell_lat >= 5) & np.isfinite(index).any(axis=0)
    area = (0.25 * np.pi / 180 * EARTH) ** 2 * np.cos(np.radians(cell_lat))
    sea = (cell_lon >= 77.5).astype(int)                                                         # 0 Arabian Sea, 1 Bay of Bengal
    waters = area[study].sum()

    # zone and anomaly
    base = year <= 2019
    zone = np.full(index.shape, np.nan, dtype="float32")
    for s in (0, 1):
        c = study & (sea == s)
        middle = np.nanmedian(index[np.ix_(base, c)])
        v = index[:, c]
        zone[:, c] = np.where(np.isfinite(v), v > middle, np.nan)
    normal = np.full((46, zone.shape[1]), np.nan, dtype="float32")
    for k in range(46):
        rows = base & np.isin(slot, [(k - 1) % 46, k, (k + 1) % 46])
        n = np.isfinite(zone[rows]).sum(axis=0)
        with np.errstate(invalid="ignore"):
            normal[k] = np.where(n >= 6, np.nansum(zone[rows], axis=0) / np.maximum(n, 1), np.nan)
    A = zone - normal[slot]

    # share of the days of a period in a heatwave
    share = np.stack([hot[[flag_day[s + pd.Timedelta(days=d)] for d in range(n)]].mean(axis=0) for s, n in zip(starts, length)])
    share[:, ~ocean] = np.nan

    # storm fixes near a cell in a period
    period_of = np.searchsorted(starts.values, fixes.day.values, side="right") - 1
    ok = (fixes.day.values <= ends[-1].to_datetime64())
    storm_near = np.zeros((T, len(cell_lat)), bool)
    for p, a, b in zip(period_of[ok], fixes.LAT.values[ok], fixes.LON.values[ok]):
        storm_near[p] |= km(cell_lat, cell_lon, a, b) <= 500
    quiet = ~storm_near
    quiet[1:] &= ~storm_near[:-1]
    quiet[2:] &= ~storm_near[:-2]

    # ---------------- loss, by year
    season4 = np.select([month <= 2, month <= 6, month <= 8], [0, 1, 2], 3)
    Y = np.arange(2012, 2027)
    L = np.zeros((len(Y), 2, 4, 2, 2))                                                          # year, sea, season, [heatwave, normal], [weight, weight x A]
    X = np.zeros((len(Y), 2, 4))                                                                # exposure: km2 x days in a heatwave
    for i in range(T):
        y = year[i] - 2012
        for s in (0, 1):
            c = study & (sea == s)
            X[y, s, season4[i]] += area[c & (share[i] >= 0.5)].sum() * length[i]
            use = c & quiet[i] & np.isfinite(A[i])
            for g, which in enumerate((share[i] >= 0.5, share[i] < 0.1)):
                m = use & which
                L[y, s, season4[i], g] += area[m].sum(), (area[m] * A[i, m]).sum()

    def loss(w):
        level, x = np.tensordot(w, L, 1), np.tensordot(w, X, 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            e = level[..., 0, 1] / level[..., 0, 0] - level[..., 1, 1] / level[..., 1, 0]
        return np.nansum(np.where(x > 0, e * x, 0))

    # ---------------- discs
    def disc(a, b, r=150.0):
        return np.flatnonzero(study & (km(cell_lat, cell_lon, a, b) <= r))

    def value(p, c):
        if not 0 <= p < T or not len(c):
            return np.nan
        v = A[p, c]
        good = np.isfinite(v)
        return v[good].mean() if good.mean() >= 0.2 else np.nan

    def heat_class(day, a, b):
        c = ocean & (km(cell_lat, cell_lon, a, b) <= 150)
        e = hot[flag_day[day], c].mean()
        return 1 if e >= 0.5 else 0 if e < 0.1 else -1

    def season2(m):
        return 0 if 3 <= m <= 6 else 1 if m >= 9 else -1

    storm_discs = []
    for r in strong[strong.LAT >= 5].itertuples():
        c, se = disc(r.LAT, r.LON), season2(r.day.month)
        cl = heat_class(r.day - pd.Timedelta(days=3), r.LAT, r.LON)
        pre = np.searchsorted(ends.values, (r.day - pd.Timedelta(days=2)).to_datetime64(), side="right") - 1
        post = np.searchsorted(starts.values, (r.day + pd.Timedelta(days=1)).to_datetime64(), side="left")
        others = strong[(strong.SID != r.SID) & (strong.day >= r.day)]
        others = others[km(others.LAT, others.LON, r.LAT, r.LON) <= 150]
        until = others.day.min() if len(others) else pd.Timestamp("2100-01-01")
        lags = np.array([value(post + j, c) if post + j < T and ends[post + j] < until else np.nan for j in range(8)])
        both = [value(post, c), value(post + 1, c)]                                               # open: the first two periods count for Q2 and Q3 even if another storm follows
        storm_discs.append((r.SID, r.day.year - 2012, int(r.LON >= 77.5), se, cl, value(pre, c), np.nanmean(both) if np.isfinite(both).any() else np.nan, *lags))
    S = pd.DataFrame(storm_discs, columns=["sid", "y", "sea", "season", "cl", "pre", "post", *range(8)])

    free = []
    for a in np.arange(5.5, 25):                                                                 # open: centres at half degrees
        for b in np.arange(50.5, 100):
            if km(strong.LAT, strong.LON, a, b).min() > 300:
                continue
            c = disc(a, b)
            if len(c) < 20:
                continue
            close = np.zeros(T, bool)
            m = ok & (km(fixes.LAT.values, fixes.LON.values, a, b) <= 500)
            close[period_of[m]] = True
            v = np.array([value(p, c) for p in range(T)])
            around = ocean & (km(cell_lat, cell_lon, a, b) <= 150)
            for k in range(1, T - 1):
                se = season2(month[k])
                if se < 0 or close[k - 1:k + 1].any():
                    continue
                e = hot[flag_day[starts[k]], around].mean()
                cl = 1 if e >= 0.5 else 0 if e < 0.1 else -1
                if cl < 0:
                    continue
                run = 0
                while run < 8 and k + 1 + run < T and not close[k + 1 + run]:
                    run += 1
                after = [v[k + 1 + j] if j < run else np.nan for j in range(8)]
                two = after[:2] if run >= 2 else [np.nan] * 2
                free.append((year[k] - 2012, int(b >= 77.5), se, cl, v[k - 1], np.nanmean(two) if np.isfinite(two).any() else np.nan, *after))
    F = pd.DataFrame(free, columns=["y", "sea", "season", "cl", "pre", "post", *range(8)])

    # ---------------- gain
    crossed = np.zeros(len(Y))                                                                   # km2, once per storm, by year
    for _, g in strong.groupby("SID"):
        m = np.zeros(len(cell_lat), bool)
        for a, b in zip(g.LAT, g.LON):
            m |= km(cell_lat, cell_lon, a, b) <= 150
        crossed[g.day.min().year - 2012] += area[m & study].sum()

    def table(d, col):
        """Sums and numbers of (col - pre) by year, sea, season, class."""
        x = d[(d.season >= 0) & (d.cl >= 0)]
        x = x.assign(v=x[col] - x.pre if col != "pre" else x.pre).dropna(subset=["v"])
        out = np.zeros((len(Y), 2, 2, 2, 2))
        np.add.at(out, (x.y, x.sea, x.season, x.cl, 0), 1)
        np.add.at(out, (x.y, x.sea, x.season, x.cl, 1), x.v)
        return out
    TS, TF = {c: table(S, c) for c in ("post", *range(8))}, {c: table(F, c) for c in ("post", *range(8))}
    whole = F.dropna(subset=["pre", "post"])
    before = table(whole, "pre")

    def against(w, c, cl=None):
        s, f = np.tensordot(w, TS[c], 1), np.tensordot(w, TF[c], 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            f = f[..., 1] / f[..., 0]
        pick = slice(None) if cl is None else [cl]
        n, total = s[..., pick, 0], s[..., pick, 1] - s[..., pick, 0] * np.nan_to_num(f[..., pick])
        return total.sum() / n.sum()

    def take(w):
        f, s = np.tensordot(w, before, 1), np.tensordot(w, TS["post"], 1)[..., 0].sum(axis=-1)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = f[..., 1, 1] / f[..., 1, 0] - f[..., 0, 1] / f[..., 0, 0]
        good = np.isfinite(d)
        return (d[good] * s[good]).sum() / s[good].sum()

    def everything(w):
        e = np.array([against(w, c) for c in range(8)])
        lost, gained = loss(w), (w @ crossed) * 8 * e.sum()
        total = float(w @ np.array([length[year == y].sum() for y in Y]))
        return {"Q1 heatwaves take": 100 * take(w), "Q2 cyclones give, normal water": 100 * against(w, "post", 0), "Q3 cyclones give, heatwave water": 100 * against(w, "post", 1),
                "Q4 share given back": 100 * gained / -lost, "lost on an average day, km2": -lost / total, "gained on an average day, km2": gained / total,
                "reach of heatwaves": 100 * np.tensordot(w, X, 1).sum() / waters / total, "reach of cyclones": 100 * (w @ crossed) * 64 / waters / total,
                "strength of heatwaves": 100 * lost / np.tensordot(w, X, 1).sum(), "strength of cyclones": 100 * e.mean()}

    point = everything(np.ones(len(Y)))
    rng = np.random.default_rng(1)                                                               # not the seed of the project
    draws = pd.DataFrame([everything(np.bincount(rng.integers(0, 15, 15), minlength=15).astype(float)) for _ in range(DRAWS)])
    out = {k: [float(v), *(float(q) for q in draws[k].quantile([0.025, 0.975]))] for k, v in point.items()}
    used = S.dropna(subset=["pre", "post"])
    used = used[(used.season >= 0)]
    out |= {"study waters, million km2": waters / 1e6, "storms": int(strong.SID.nunique()), "storm points": len(strong),
            "storms on normal water": int(used[used.cl == 0].sid.nunique()), "storms on heatwave water": int(used[used.cl == 1].sid.nunique()), "storm-free discs": len(whole)}
    if flat:
        out["warming, degrees per decade"] = float(np.average(warming[ocean & (cell_lat >= 5)], weights=area[ocean & (cell_lat >= 5)]))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
