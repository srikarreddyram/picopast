"""The index record, built again by a second program from the raw satellite files.

Written on 29 December 2026 from the description of the method, not from the code of the project. It imports nothing from picopast. It
trains its own trees on our 8-day maps of MOANA from PACE and the colours of Suomi NPP, reads every map since 2012 and averages to 0.25
degrees. The result goes to balance.py, which then computes the balance of heatwaves and cyclones on it. About eight minutes on ten cores.

    .venv/bin/python scripts/second_program/record.py FOLDER OUT.npy        FOLDER: the project

Where the description leaves a detail open, the choice made here is marked "open:".
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import xarray as xr

BANDS = (410, 443, 486, 551, 671)
STEP = 25 / 600
LAT, LON = np.arange(600)[::-1] * STEP + STEP / 2, 50 + np.arange(1200) * STEP + STEP / 2           # north at the top, as in the files


def stamp(start):
    end = min(start + pd.Timedelta(days=7), pd.Timestamp(start.year, 12, 31))
    return f"{start:%Y%m%d}_{end:%Y%m%d}"


def colours(root, start):
    """Five bands and sunlight of one period: (6, 600, 1200), or None."""
    out = []
    for folder, name in [("rrs", f"RRS.Rrs_{b}") for b in BANDS] + [("par", "PAR.par")]:
        path = root / f"data/raw/viirs_snpp_{folder}/SNPP_VIIRS.{stamp(start)}.L3m.8D.{name}.4km.box.nc"
        if not path.exists():
            return None
        d = xr.open_dataset(path)
        out.append(d[name.split(".")[1]].values.astype("float32"))
    return np.stack(out)


def inputs(v, i, j, start):
    """Five bands, five ratios, sunlight, position, season for the pixels i, j."""
    b, par = v[:5, i, j].astype("float64"), v[5, i, j]
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = [np.log10(b[p] / b[q]) for p, q in ((0, 3), (1, 3), (2, 3), (4, 3), (1, 2))]           # open: which five ratios
    ratio = [np.where(np.isfinite(r), r, np.nan) for r in ratio]
    angle = 2 * np.pi * (start.dayofyear + 3.5) / 365.25
    return np.column_stack([*b, *ratio, par, LAT[i], LON[j], np.full(len(i), np.sin(angle)), np.full(len(i), np.cos(angle))]).astype("float32")


def ever(job):
    v = colours(*job)
    return np.isfinite(v[3]) if v is not None else np.zeros((600, 1200), bool)


def far_from_land(water):
    near = ~water
    out = near.copy()
    for dy in range(-6, 7):
        for dx in range(-7, 8):
            s = np.zeros_like(near)
            s[max(dy, 0):600 + min(dy, 0), max(dx, 0):1200 + min(dx, 0)] = near[max(-dy, 0):600 + min(-dy, 0), max(-dx, 0):1200 + min(-dx, 0)]
            out |= s & (np.hypot(dy, dx * np.cos(np.radians(LAT))[:, None]) * STEP * 111.195 < 25)
    return ~out


def lesson(job):
    root, path, sea = job
    d = xr.open_dataset(path)
    start = pd.Timestamp(d.attrs["period_start"])
    v = colours(root, start)
    if v is None:
        return None
    y = d["peuk"].values[0]
    good = sea & (d["flags"].values[0] == 0) & (y > 0) & np.isfinite(v).all(axis=0)
    i, j = np.nonzero(good)
    pick = np.random.default_rng(start.toordinal()).permutation(len(i))[:10_000]
    return inputs(v, i[pick], j[pick], start), np.log10(y[i[pick], j[pick]])


def begin(root, text, sea, low, high):
    global ROOT, MODEL, SEA, LOW, HIGH
    ROOT, MODEL, SEA, LOW, HIGH = root, lgb.Booster(model_str=text), sea, low, high


def record(start):
    """The mean index of every 0.25 degree cell in one period. open: from every second pixel each way, 9 of 36, at least two of them valid."""
    v = colours(ROOT, start)
    out = np.full(20000, np.nan, dtype="float32")
    if v is None:
        return out
    use = np.zeros((600, 1200), bool)
    use[::2, ::2] = True
    i, j = np.nonzero(use & SEA & np.isfinite(v).all(axis=0))
    if not len(i):
        return out
    x = inputs(v, i, j, start)
    inside = ((x[:, :11] >= LOW) & (x[:, :11] <= HIGH) | np.isnan(x[:, :11])).all(axis=1)              # colours never met in training are left out
    i, j = i[inside], j[inside]
    p = MODEL.predict(x[inside], num_threads=1)
    cell = (599 - i) // 6 * 200 + j // 6                                                              # south at the top, as in the temperatures
    n = np.bincount(cell, minlength=20000)
    s = np.bincount(cell, p, minlength=20000)
    good = n >= 2
    out[good] = s[good] / n[good]
    return out


def main(root, target):
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(2012, 2027) for k in range(46)])
    starts = starts[starts <= "2026-09-22"]
    with ProcessPoolExecutor(8) as pool:
        water = np.logical_or.reduce(list(pool.map(ever, [(root, s) for s in starts[::4]], chunksize=8)))
        sea = far_from_land(water)
        lessons = [x for x in pool.map(lesson, [(root, p, sea) for p in sorted((root / "data/interim/moana/operational/8D").glob("moana_*.nc"))], chunksize=4) if x is not None]
    X, y = np.concatenate([a for a, _ in lessons]), np.concatenate([b for _, b in lessons])
    model = lgb.train({"objective": "regression", "learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 200, "bagging_fraction": 0.8, "bagging_freq": 1, "feature_fraction": 0.8, "seed": 1,
                       "num_threads": 9, "verbose": -1}, lgb.Dataset(X, y), 400)
    low, high = np.nanmin(X[:, :11], axis=0), np.nanmax(X[:, :11], axis=0)
    with ProcessPoolExecutor(8, initializer=begin, initargs=(root, model.model_to_string(), sea, low, high)) as pool:
        out = np.stack(list(pool.map(record, starts, chunksize=4)))
    np.save(target, out)
    first = xr.open_dataset(root / "data/interim/climate/cells_peuk_no_sst_snpp.nc")["peuk"].reindex(time=starts).values.reshape(len(starts), -1)
    both = np.isfinite(out) & np.isfinite(first)
    r = np.corrcoef(out[both], first[both])[0, 1]
    print(json.dumps({"periods learned from": len(lessons), "pixels learned from": len(y), "cell-periods in both": int(both.sum()), "share of the first record found again": round(float(both.sum() / np.isfinite(first).sum()), 4),
                      "correlation with the first record": round(float(r), 4)}, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
