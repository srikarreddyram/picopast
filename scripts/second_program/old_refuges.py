"""The refuges in 1997 to 2011, computed again by a second program.

Written on 31 December 2026 from the text of the rules (docs/accuracy_preregistration.md, Part W), after the results were known, and not from
the code of the project. It imports nothing from picopast. From the project it takes the map of refuges that is being tested, and the early
index record. With the word "colour" it takes no index record at all, but the blue and green light in the raw files of ESA.

    .venv/bin/python scripts/second_program/old_refuges.py FOLDER [colour]

Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import extremes as X
import numpy as np
import pandas as pd
import xarray as xr
from balance import LAST, km, spells, temperatures, tracks, warm_limit
from record import far_from_land

X.YEARS = 30                                                                                       # 1997 to 2026
FIRST = "1997-08-29"


def light(path):
    """Green over the strongest blue of one period, or None."""
    with xr.open_dataset(path) as d:
        blue = np.nanmax(np.stack([d[f"Rrs_{b}"].values for b in (443, 490, 510)]), axis=0)
        green = d["Rrs_560"].values
    return np.where((blue > 0) & (green > 0), np.log10(np.where(green > 0, green, 1) / np.where(blue > 0, blue, 1)), np.nan).astype("float32")


def wet(path):
    return np.isfinite(light(path))


def cells(job):
    """Mean of every 0.25 degree cell with at least a quarter of its 36 pixels."""
    path, sea = job
    if path is None:
        return np.full(20000, np.nan, "float32")
    v = light(path)
    i, j = np.nonzero(np.isfinite(v) & sea)
    at = (599 - i) // 6 * 200 + j // 6
    n = np.bincount(at, minlength=20000)
    return np.where(n >= 9, np.bincount(at, v[i, j], 20000) / np.maximum(n, 1), np.nan).astype("float32")


def colour(root, starts):
    files = [root / f"data/raw/occci_rrs/occci_v6.0_8D_{s:%Y%m%d}.nc" for s in starts]
    files = [f if f.exists() else None for f in files]                                             # open: the few files named after another day are left out
    with ProcessPoolExecutor(5) as pool:
        sea = far_from_land(np.logical_or.reduce(list(pool.map(wet, [f for f in files[::8] if f]))))
        return np.stack(list(pool.map(cells, [(f, sea) for f in files], chunksize=8)))


def main(root, what=None):
    rng = np.random.default_rng(11)
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(1997, 2027) for k in range(46)])
    starts = starts[(starts >= FIRST) & (starts <= LAST)]
    ends = pd.DatetimeIndex([min(s + pd.Timedelta(days=7), pd.Timestamp(s.year, 12, 31)) for s in starts])
    T, year, slot = len(starts), starts.year.to_numpy(), (starts.dayofyear.to_numpy() - 1) // 8
    if what == "colour":
        index = colour(root, starts)
    else:
        with xr.open_mfdataset(sorted((root / "data/interim/accuracy/early_years/years").glob("*.nc")), combine="nested", concat_dim="time") as d:
            index = d["peuk"].reindex(time=starts).values.reshape(T, -1)

    # the story's waters, and the squares of the map
    days, lat, lon, t = temperatures(root)
    la, lo = (x.ravel() for x in np.meshgrid(lat, lon, indexing="ij"))
    _, strong = tracks(root)
    reach = np.zeros(la.size, bool)
    for a, b in zip(strong.LAT, strong.LON):
        reach |= km(la, lo, a, b) <= 300
    study = np.flatnonzero(reach & (la >= 5) & np.isfinite(index).any(axis=0))
    la, lo, index, t = la[study], lo[study], index[:, study], t[:, study]
    N, area, sea = len(study), np.cos(np.radians(la)), (lo >= 77.5).astype(int)
    saved = json.loads((root / "data/interim/accuracy/refuges/refuges.json").read_text())
    number_of = {tuple(int(v) for v in c): i for i, c in enumerate(saved["corner"])}
    third, often, loss, side = np.array(saved["map"]["third"]), np.nan_to_num(np.array(saved["map"]["usual"], float)), np.array(saved["map"]["first"], float), np.array(saved["place_sea"])
    P = len(third)
    square = np.array([number_of.get((int(np.floor(a)), int(np.floor(b))), -1) for a, b in zip(la, lo)])
    able = np.flatnonzero(third >= 0)
    rank_often = np.zeros(P, int)
    for s in (0, 1):
        mine = able[side[able] == s]
        rank_often[mine] = X.in_thirds(often[mine])

    # heatwaves and storms of all thirty years
    limit, number = warm_limit(days, t)
    from_ = np.flatnonzero(days >= "1997-06-01")
    hot = spells(t[from_] > limit[number[from_] - 1])
    where = pd.Series(np.arange(len(from_)), index=days[from_])
    share = np.stack([hot[where[a]:where[b] + 1].mean(axis=0) for a, b in zip(starts, ends)])
    del t, hot
    f = pd.read_csv(root / "data/raw/ibtracs/ibtracs.NI.list.csv", skiprows=[1], low_memory=False, na_values=[" ", ""], keep_default_na=False, usecols=["ISO_TIME", "LAT", "LON"])
    when = pd.to_datetime(f.ISO_TIME)
    f = f[(when >= starts[0]) & (when < ends[-1] + pd.Timedelta(days=1)) & when.dt.hour.isin([0, 6, 12, 18]) & (when.dt.minute == 0) & f.LAT.notna()]
    p = np.searchsorted(starts.values, when[f.index].values, side="right") - 1                     # open: storms of the southern ocean are not used; they stay south of 5 N
    close = np.zeros((T, N), bool)
    for i, a, b in zip(p, f.LAT, f.LON):
        close[i] |= km(la, lo, float(a), float(b)) <= 500
    quiet = ~(close | np.roll(close, 1, axis=0) | np.roll(close, 2, axis=0))
    quiet[:2] = False

    season = np.select([starts.month <= 2, starts.month <= 6, starts.month <= 8], [0, 1, 2], 3)
    refuge, other = able[third[able] == 2], able[third[able] < 2]

    def odd(base):
        """Good water minus its usual share, for a normal state from the periods ``base``."""
        good = np.full(index.shape, np.nan, "float32")
        for s in (0, 1):
            x = index[:, sea == s]
            good[:, sea == s] = np.where(np.isfinite(x), x > np.nanmedian(x[base]), np.nan)
        usual = np.full((46, N), np.nan, "float32")
        for k in range(46):
            x = good[base & np.isin((slot - k + 1) % 46, (0, 1, 2))]
            n = np.isfinite(x).sum(axis=0)
            usual[k] = np.where(n >= 6, np.nansum(x, axis=0) / np.maximum(n, 1), np.nan)
        return good - usual[slot]

    def table(value, shares, use):
        """Sums by year, square with season, and heat."""
        heat = np.select([shares >= 0.5, shares < 0.1], [1, 0], -1)
        i, c = np.nonzero(use[:, None] & quiet & (heat >= 0) & np.isfinite(value) & (square >= 0))
        q = pd.DataFrame({"y": year[i] - 1997, "key": square[c] * 4 + season[i], "heat": heat[i, c], "area": area[c], "v": value[i, c]})
        return X.tally(q, "v", "key", "heat", 4 * P)

    def answers(sums, w):
        d, k = (x.reshape(-1, P, 4) for x in X.step(sums, w))

        def among(z):
            return X.pooled(d[:, z], k[:, z], (1, 2)), k[:, z].sum(axis=(1, 2))

        def apart(stratum):
            parts = []
            for v in np.unique(stratum[able]):
                a, b = (z[stratum[z] == v] for z in (refuge, other))
                if len(a) and len(b):
                    (r, kr), (o, ko) = among(a), among(b)
                    parts.append((r - o, kr * ko / (kr + ko)))
            return X.pooled(*(np.nan_to_num(np.stack(z, axis=1)) for z in zip(*parts)))

        z = X.pooled(d, k, axis=2)[:, able]
        rank = [np.corrcoef(X.ranks(loss[able][ok]), X.ranks(row[ok]))[0, 1] for row in z for ok in [np.isfinite(row)]]
        return {"rank": np.array(rank), "gap": apart(side), "alike": apart(side * 3 + rank_often), "refuges": among(refuge)[0], "others": among(other)[0]}

    old, new = year <= 2011, year >= 2020
    own, story = odd(old), odd((year >= 2012) & (year <= 2019))
    w_old, w_new = X.redraw(rng, np.arange(15)), X.redraw(rng, np.arange(23, 30))

    def wrong(value, part, use, w, last):
        """The same with the heatwaves of other years of the same part of the record."""
        out = []
        for n in range(1, last + 1):
            x = share.copy()
            x[part] = np.roll(share[part], 46 * n, axis=0)
            out.append(answers(table(value, x, use), w[:1]))
        return out

    past, past_off = answers(table(own, share, old), w_old), wrong(own, old, old, w_old, 13)
    then, then_off = answers(table(story, share, old), w_old), wrong(story, old, old, w_old, 13)
    now, now_off = answers(table(story, share, new), w_new), wrong(story, ~old, new, w_new, 13)

    def tell(x, off, k):
        return X.told(x[k], [float(o[k][0]) for o in off])

    out = {"W1 same places, rank correlation": tell(past, past_off, "rank"), "W2 refuges minus the others, 1997-2011": tell(past, past_off, "gap"),
           "W3 the same among equally good places": tell(past, past_off, "alike"),
           "W4 refuges, 2020-2026 minus 1997-2011": X.told(now["refuges"] - then["refuges"], [float(b["refuges"][0] - a["refuges"][0]) for a, b in zip(then_off, now_off)]),
           "refuges, 1997-2011": tell(past, past_off, "refuges"), "others, 1997-2011": tell(past, past_off, "others"), "control: refuges minus the others, 2020-2026": tell(now, now_off, "gap"),
           "cells": N, "refuges": len(refuge)}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
