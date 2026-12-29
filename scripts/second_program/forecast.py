"""The forecast of hospitable water, made and scored again by a second program.

Written on 29 December 2026 from the text of the rules (docs/habitat_preregistration.md, Part B), not from the code of the project. It
imports nothing from picopast. It builds its own inputs from the 0.25 degree index record and the storm tracks, trains its own trees on
2012-2019 and scores them on 2020-2026: the model that reads only the recent state and the season, beside the season and "no change".

    .venv/bin/python scripts/second_program/forecast.py FOLDER LEAD        FOLDER: the project; LEAD: 1 (days 1-8) or 2 (days 9-16)

Where the rules leave a detail open, the choice made here is marked "open:".
"""

import json
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import xarray as xr
from balance import km, tracks


def mean_around(maps, half):
    """Mean of the values within `half` cells to each side, clouds left out. maps: (time, lat, lon)."""
    good = np.isfinite(maps)
    v = np.where(good, maps, 0).astype("float64")
    pad = ((0, 0), (half + 1, half), (half + 1, half))

    def box(a):
        s = np.pad(a.astype("float64"), pad).cumsum(1).cumsum(2)
        w = 2 * half + 1
        return s[:, w:, w:] - s[:, :-w, w:] - s[:, w:, :-w] + s[:, :-w, :-w]
    n = box(good)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0.5, box(v) / n, np.nan).astype("float32")


def truth(root):
    """What the satellite saw: the calendar, the study waters, the index there and whether each cell was hospitable."""
    starts = pd.DatetimeIndex([pd.Timestamp(y, 1, 1) + pd.Timedelta(days=8 * k) for y in range(2012, 2027) for k in range(46)])
    starts = starts[starts <= "2026-09-22"]
    slot, year = (starts.dayofyear.to_numpy() - 1) // 8, starts.year.to_numpy()
    d = xr.open_dataset(root / "data/interim/climate/cells_peuk_no_sst_snpp.nc")["peuk"].reindex(time=starts)
    lat, lon = (x.ravel() for x in np.meshgrid(d.lat.values, d.lon.values, indexing="ij"))
    maps = d.values

    strong = tracks(root)[1]
    strong = strong[strong.day < "2026-09-30"]
    near = np.zeros(len(lat), bool)
    for a, b in zip(strong.LAT, strong.LON):
        near |= km(lat, lon, a, b) <= 300
    study = np.flatnonzero(near & (lat >= 5) & np.isfinite(maps).any(axis=0).ravel())
    index = maps.reshape(len(starts), -1)[:, study]
    sea = (lon[study] >= 77.5).astype("int8")
    base = year <= 2019
    middle = np.array([np.nanmedian(index[np.ix_(base, sea == s)]) for s in (0, 1)])[sea]
    zone = np.where(np.isfinite(index), index > middle, np.nan).astype("float32")
    return {"starts": starts, "slot": slot, "year": year, "base": base, "maps": maps, "lat": lat, "lon": lon, "study": study, "sea": sea, "middle": middle, "zone": zone}


def usual(values, years, slot, least=6):
    """Mean of the slot and its two neighbours over the given years: (46, cells)."""
    out = np.full((46, *values.shape[1:]), np.nan, dtype="float32")
    for k in range(46):
        v = values[years & np.isin(slot, [(k - 1) % 46, k, (k + 1) % 46])]
        n = np.isfinite(v).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[k] = np.where(n >= least, np.nansum(v, axis=0) / n, np.nan)
    return out


def main(root, lead):
    starts, slot, year, base, maps, lat, lon, study, sea, middle, zone = truth(root).values()

    def rows(targets, years):
        """Inputs and truth for the given target periods; `years`: the years behind every normal value."""
        F, C = usual(zone, years, slot), usual(maps, years, slot)
        flat = C.reshape(46, -1)[:, study]
        wide = maps - C[slot]                                                                    # open: neighbours outside the study waters count too
        three, seven = (mean_around(wide, h).reshape(len(starts), -1)[:, study] for h in (1, 3))
        a = wide.reshape(len(starts), -1)[:, study]
        X, y, rest = [], [], []
        for g in targets:
            k = g - lead
            if k < 3:
                continue
            last, age, state = np.full(len(study), np.nan), np.full(len(study), np.nan), np.full(len(study), np.nan)
            for back in range(3, -1, -1):
                seen = np.isfinite(a[k - back])
                last[seen], age[seen] = a[k - back][seen], back
                there = np.isfinite(zone[k - back])
                state[there] = zone[k - back][there]
            f = F[slot[g]]
            use = np.isfinite(zone[g]) & np.isfinite(f)
            angle = 2 * np.pi * slot[g] / 46
            x = np.column_stack([a[k], a[k - 1], three[k], seven[k], last, age, f, flat[slot[g]] - middle, lat[study], lon[study], sea, np.full(len(study), np.sin(angle)), np.full(len(study), np.cos(angle))])
            X.append(x[use].astype("float32"))
            y.append(zone[g][use])
            rest.append(np.column_stack([np.full(use.sum(), g), f[use], np.where(np.isfinite(state), state, f)[use]]))
        return np.concatenate(X), np.concatenate(y), np.concatenate(rest)

    X, y = [], []
    for held in range(2012, 2020):                                                               # the normal values of a training row leave out its own year
        x_, y_, _ = rows(np.flatnonzero(year == held), base & (year != held))
        X.append(x_)
        y.append(y_)
    X, y = np.concatenate(X), np.concatenate(y)
    if len(y) > 2_000_000:
        pick = np.random.default_rng(1).choice(len(y), 2_000_000, replace=False)
        X, y = X[pick], y[pick]
    model = lgb.train({"objective": "binary", "learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 200, "bagging_fraction": 0.8, "bagging_freq": 1, "feature_fraction": 0.8, "seed": 1,
                       "num_threads": 4, "verbose": -1}, lgb.Dataset(X, y), 400)
    Xt, yt, rest = rows(np.flatnonzero(year >= 2020), base)
    chance = {"second program": model.predict(Xt, num_threads=4), "season": rest[:, 1], "no change": rest[:, 2]}

    periods, where = np.unique(rest[:, 0], return_inverse=True)
    block = np.arange(len(periods)) // 8
    table = {m: np.stack([np.bincount(where, (q - yt) ** 2), np.bincount(where, (q >= 0.5) == (yt == 1)), np.bincount(where)]) for m, q in chance.items()}
    table = {m: np.stack([np.bincount(block, r) for r in v]) for m, v in table.items()}          # by block of 64 days
    n_block = block.max() + 1
    draws = np.stack([np.bincount(d, minlength=n_block) for d in np.random.default_rng(1).integers(0, n_block, (2000, n_block))])

    def score(w, m):
        s = table[m] @ w
        return s[0] / s[2], s[1] / s[2]
    one = np.ones(n_block)
    out = {"lead": lead, "training rows": len(y), "cells scored": len(yt), "periods": len(periods)}
    for m in chance:
        b, r = score(one, m)
        out[m] = {"brier": round(float(b), 6), "right": round(100 * float(r), 4)}
    for other in ("season", "no change"):
        skill = [1 - score(w, "second program")[0] / score(w, other)[0] for w in (one, *draws)]
        out[f"skill over {other}"] = [round(float(v), 3) for v in (skill[0], *np.quantile(skill[1:], [0.025, 0.975]))]
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
