"""The second calculation that the analysis plan asks for: the inputs and one regression again, from the raw files, with separate code.

    python -m picopast.two_extremes.check "North Indian"
    python -m picopast.two_extremes.check timeline "North Indian"
    python -m picopast.two_extremes.check pixels

Nothing of the main code is used here except the places of files and, at the end, the numbers it is compared with. The code is plain and
slow on purpose: single cells, pandas and loops. ``pixels`` answers another question: the study reads four of the 36 satellite pixels of a
cell; do they give the value that all 36 give?
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby

import numpy as np
import pandas as pd

from picopast.config import Config, load_config
from picopast.ingest.occci import subset
from picopast.two_extremes import fetch, stage, world

CELLS, SEED = 16, 7
START, END = pd.Timestamp("1998-01-01"), pd.Timestamp("2025-12-31")


def label(day: pd.Timestamp) -> str:
    """Year and number of the 8-day period of a day, as text."""
    return f"{day.year}-{min((day.dayofyear - 1) // 8, 45):02d}"


# ---------------------------------------------------------------- heatwaves of single cells

def leap_day(day: pd.Timestamp) -> int:
    return pd.Timestamp(2000, day.month, day.day).dayofyear


def heatwaves(sst: pd.Series) -> tuple[list[list[int]], np.ndarray, np.ndarray]:
    """First day and day after the last of every heatwave of a daily series, step by step after Hobday et al. (2016); and the 90th percentile and
    the mean of every day of the year."""
    base = sst["1991":"2020"]
    by_day: dict[int, list[float]] = {k: [] for k in range(1, 367)}
    for day, v in base.items():
        by_day[leap_day(day)].append(v)
    mean90, usual = {}, {}
    for k in range(1, 367):
        if k == 60:
            continue
        pool = [v for o in range(-5, 6) for v in by_day[(k + o - 1) % 366 + 1]]
        mean90[k], usual[k] = float(np.percentile(pool, 90)), float(np.mean(pool))
    for a in (mean90, usual):
        a[60] = (a[59] + a[61]) / 2
    line, normal = (pd.Series([a[k] for k in range(1, 367)] * 3).rolling(31, center=True).mean().iloc[366:732].to_numpy() for a in (mean90, usual))
    above = [v - line[leap_day(day) - 1] > 1e-6 for day, v in sst.items()]               # a day exactly on the line is not above it, whatever the rounding says
    runs, at = [], 0
    for state, g in groupby(above):
        n = len(list(g))
        if state and n >= 5:
            runs.append([at, at + n])
        at += n
    joined = runs[:1]
    for a, b in runs[1:]:
        if a - joined[-1][1] <= 2:
            joined[-1][1] = b
        else:
            joined.append([a, b])
    return joined, line, normal


def heatwave_share(sst: pd.Series) -> pd.DataFrame:
    """Shares of heatwave days and of strong heatwave days (Hobday et al. 2018) per period from a daily series. With the sign of the series
    turned round, ``hot`` are the days of cold spells."""
    joined, line, normal = heatwaves(sst)
    hot = np.zeros(len(sst))
    for a, b in joined:
        hot[a:b] = 1
    twice = np.array([v - normal[leap_day(day) - 1] >= 2 * (line[leap_day(day) - 1] - normal[leap_day(day) - 1]) for day, v in sst.items()])
    s = pd.DataFrame({"hot": hot, "strong": hot * twice}, index=sst.index)[START:END]
    return s.groupby([label(d) for d in s.index]).mean()


# ---------------------------------------------------------------- storms at single cells

def km(lat1, lon1, lat2, lon2) -> float:
    a, b = math.radians(lat1), math.radians(lat2)
    c = math.sin(a) * math.sin(b) + math.cos(a) * math.cos(b) * math.cos(math.radians(lon1 - lon2))
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


def approaches(cfg: Config, places: list[tuple[float, float]]) -> list[dict[str, float]]:
    """For each place the nearest storm of every period (km), straight from the table of IBTrACS."""
    t = pd.read_csv(world.folder(cfg) / "ibtracs.since1980.csv", skiprows=[1], low_memory=False, keep_default_na=False,
                    usecols=["SID", "ISO_TIME", "NATURE", "LAT", "LON", "USA_WIND"], na_values=["", " "])
    t["when"] = pd.to_datetime(t["ISO_TIME"])
    t = t[(t["when"] >= "1997-12-01") & (t["when"].dt.minute == 0) & (t["when"].dt.hour % 6 == 0)]
    for c in ("LAT", "LON", "USA_WIND"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    best: list[dict[str, float]] = [{} for _ in places]
    for _, g in t.sort_values("when").groupby("SID"):
        g = g.drop_duplicates("when").dropna(subset=["LAT", "LON"])
        track: list[tuple[pd.Timestamp, float, float]] = []
        rows = list(zip(g["when"], g["LAT"], g["LON"], g["USA_WIND"], g["NATURE"]))
        for i, (w, la, lo, v, kind) in enumerate(rows):
            if kind in ("ET", "DS"):
                continue
            track.append((w, la, lo, v))
            if i + 1 < len(rows) and rows[i + 1][4] not in ("ET", "DS") and (rows[i + 1][0] - w) <= pd.Timedelta(hours=12):
                w2, la2, lo2, v2, _ = rows[i + 1]
                n = int((w2 - w).total_seconds() / 3600)
                gap = (lo2 - lo + 180) % 360 - 180
                track += [(w + pd.Timedelta(hours=k), la + (la2 - la) * k / n, lo + gap * k / n, v + (v2 - v) * k / n) for k in range(1, n)]
        first = rows[0][0] if rows else None
        track = [q for q in track if q[3] >= 34 and q[0].hour % 2 == 0 and int((q[0] - first).total_seconds()) % 3600 == 0]
        for j, (la, lo) in enumerate(places):
            near = min(((km(la, lo, q[1], q[2]), q[0]) for q in track if abs(q[1] - la) < 6), default=(1e9, None))
            if near[0] <= 500 and START <= near[1] < END + pd.Timedelta(days=1):
                k = label(near[1])
                best[j][k] = min(best[j].get(k, 1e9), near[0])
    return best


# ---------------------------------------------------------------- the comparison

def some_cells(d: dict) -> np.ndarray:
    return np.sort(np.random.default_rng(SEED).choice(int(d["inner"]), CELLS, replace=False))


def inputs(cfg: Config, ocean: str) -> dict:
    """Sixteen cells of one ocean: heatwave days, storm distances, normals and anomalies against the stored ones."""
    from picopast.two_extremes import stage

    d, s = stage.load(ocean), stage.study(cfg)
    pick = some_cells(d)
    column, order = s["column"][d["index"][pick]], sorted({label(t) for t in pd.date_range(START, END)})
    years = range(1991, 2026)
    sst = pd.DataFrame(np.concatenate([np.load(world.folder(cfg) / "oisst" / f"{y}.npz")["sst"][:, column] for y in years]) / 100.0,
                       index=pd.date_range("1991-01-01", "2025-12-31"))
    out = {"cells": CELLS, "periods": len(order)}
    warm, cold = ({j: heatwave_share(sign * sst[j]).loc[order] for j in sst} for sign in (1, -1))
    for name, plain in (("hot", {j: q["hot"] for j, q in warm.items()}), ("strong", {j: q["strong"] for j, q in warm.items()}), ("cold", {j: q["hot"] for j, q in cold.items()})):
        out[f"share_of_{name}_days_largest_difference"] = float(np.abs(pd.DataFrame(plain).to_numpy() - d[name][:, pick]).max())
    near = approaches(cfg, list(zip(d["lat"][pick], d["lon"][pick])))
    ours, bad, passes = d["near"][:, pick], [], 0
    for j, b in enumerate(near):
        for i, k in enumerate(order):
            x, y = b.get(k, math.inf), float(ours[i, j])
            passes += math.isfinite(x)
            if math.isfinite(x) != math.isfinite(y) or (math.isfinite(x) and abs(x - y) > 0.5):
                bad.append([k, int(j), x, y])
    out |= {"storm_passages_compared": passes, "storm_differences": bad[:20], "storm_differences_number": len(bad)}
    files = sorted((world.folder(cfg) / "occci").glob("*.npz"))
    raw: dict[str, dict[str, np.ndarray]] = {"chl": {}, "bbp": {}}
    for f in files:
        day = pd.Timestamp(f.stem)
        if START <= day <= END:
            with np.load(f) as z:
                for k, shift in (("chl", 0.0), ("bbp", 2.5)):
                    v = z[k][column].astype(float)
                    raw[k][label(day)] = np.where(v == -32768, np.nan, v / 10_000 - shift)
    for k in raw:
        x = pd.DataFrame(raw[k]).T.loc[order]
        slot = np.array([int(q[-2:]) for q in order])
        a = np.full(x.shape, np.nan)
        for i in range(46):
            pool = x[np.isin(slot, [(i - 1) % 46, i, (i + 1) % 46])]
            a[slot == i] = x[slot == i] - pool.mean().where(pool.count() >= 15)
        ours = d[k][:, pick]
        out[f"{k}_missing_differs"] = int((np.isfinite(a) != np.isfinite(ours)).sum())
        out[f"{k}_largest_difference"] = float(np.nanmax(np.abs(a - ours)))
    return out


def cleaned(ocean: str) -> dict:
    """What heatwaves and storms add to the normal of the same sixteen cells, value by value: the effects the main code ended with, summed
    over the storms of the last nine periods, and averaged over the years wherever there is colour."""
    from picopast.two_extremes import stage

    d, out = stage.load(ocean), {}
    for y in ("chl", "bbp"):
        f = stage.folder(ocean) / "normal" / f"{y}_free.npz"
        if not f.exists():
            continue
        z, worst, compared = np.load(f), 0.0, 0
        step, lift, ours = float(z["beta"]), z["theta"], z["own"]
        for c in some_cells(d):
            v, h, near = (np.asarray(d[k][:, c], float) for k in (y, "hot", "near"))
            of_slot: dict[int, list[float]] = {k: [] for k in range(46)}
            for t in range(v.size):
                if math.isnan(v[t]):
                    continue
                e = step * h[t]
                for lag in range(min(9, t + 1)):
                    km_away = near[t - lag]
                    if km_away < 500:
                        e += lift[3 if km_away >= 300 else int(km_away // 100), lag]
                for k in (t % 46 - 1, t % 46, t % 46 + 1):
                    of_slot[k % 46].append(e)
            for k, e in of_slot.items():
                plain, stored = np.mean(e) if len(e) >= 15 else math.nan, float(ours[k, c])
                if math.isnan(plain) != math.isnan(stored):
                    worst = math.inf
                elif not math.isnan(plain):
                    worst, compared = max(worst, abs(plain - stored)), compared + 1
        out |= {f"{y}_largest_difference": worst, f"{y}_normals_compared": compared, f"{y}_largest_correction": float(np.nanmax(np.abs(ours)))}
    return out


def regression(ocean: str, every: int = 9, lag: int = 2) -> dict:
    """Every ninth cell of the ocean as one long table: the heatwave step and the lift at one lag from ordinary least squares on
    differences from the period's mean, against the main code on the same cells. Values against the cleaned normal, where there is one."""
    from picopast.two_extremes import balance, stage

    d = stage.load(ocean)
    c = np.arange(0, int(d["inner"]), every)
    y, h, near = (np.asarray(d[k][:, c], float) for k in ("chl", "hot", "near"))
    free = stage.folder(ocean) / "normal" / "chl_free.npz"
    if free.exists():
        y = y + np.tile(np.load(free)["own"][:, c], (y.shape[0] // 46, 1))
    w, T = d["area"][c].astype(float), y.shape[0]
    rows = pd.DataFrame({"t": np.repeat(np.arange(T), c.size), "c": np.tile(np.arange(c.size), T), "y": y.ravel(), "h": h.ravel()})
    terms = ["h"]
    for k in range(9):
        past = np.full(y.shape, np.inf)
        past[k:] = near[:T - k]
        for r, (a, b) in enumerate(((0, 100), (100, 200), (200, 300))):
            rows[f"s{r}{k}"] = ((past >= a) & (past < b)).ravel().astype(float)
            terms.append(f"s{r}{k}")
    rows = rows[(rows["t"] >= 8) & rows["y"].notna()].assign(w=lambda q: w[q["c"]])
    step = _plain(rows, terms)[0]
    A, b = balance.heat_sums(y, h, balance.ring_of(near), w, d["block"])
    out = {"cells": int(c.size), "heatwave_step": [float(step), float(balance.solve(A, b, np.ones((1, 28)))[0, 0])]}
    # the lift: each cell on its own, period by period
    table = []
    for j in range(c.size):
        n, v, heat = near[:, j], y[:, j], h[:, j]
        for t in range(2, T - lag):
            window = n[t - 2:t + lag + 1]
            rest = np.delete(window, 2)
            if n[t] < 300 and rest.min() >= 300:
                ring = int(n[t] // 100)
            elif window.min() >= 500:
                ring = -1
            else:
                continue
            two = v[t - 2:t]
            if np.isfinite(two).any() and np.isfinite(v[t + lag]):
                table.append((t, j, v[t + lag], ring, np.nanmean(two), heat[t - 1]))
    q = pd.DataFrame(table, columns=["t", "c", "y", "ring", "pre", "h"])
    q = q[q.groupby("t")["ring"].transform("max") >= 0]
    for r in range(3):
        q[f"r{r}"] = (q["ring"] == r).astype(float)
    q = q[q.groupby("t")["y"].transform("size") >= balance.MIN_CELLS].assign(w=lambda z: w[z["c"]])
    lift = _plain(q, ["r0", "r1", "r2", "pre", "h"])[:3]
    g = balance.lift_sums(y, h, near, w, d["block"], lag)
    return out | {"lift_lag": lag, "lift": [lift.tolist(), balance.solve(g["A"], g["b"], np.ones((1, 28)))[0, :3].tolist()], "passages": int((q["ring"] >= 0).sum())}


def _step(day: int, a: int, b: int, first: int, last: bool) -> str | None:
    """Where a day stands in the life of a heatwave from day ``a`` to the day before ``b``, in steps of eight days."""
    if day < a:
        return f"before {(a - day - 1) // 8 + 1}" if a - day <= 32 else None
    if day >= b:
        return f"after {(day - b) // 8 + 1}" if day - b < 72 else None
    if last and b - day <= 8:
        return "last"
    return f"first {(day - a) // 8 + 1}" if day - a < 8 * first else "during"


def course(ocean: str, every: int = 60) -> dict:
    """The timeline once more for every 60th cell: heatwaves day by day from the sea temperature, a table with one row per cell and period, and
    ordinary least squares; against the main code on the same cells."""
    from picopast.two_extremes import balance, heat, run, timeline

    d = stage.load(ocean)
    pick = slice(0, int(d["inner"]), every)
    cells, T = np.arange(int(d["inner"]))[pick], d["near"].shape[0]
    first = json.loads((world.OUT / "heat.json").read_text())
    days = pd.date_range(f"{first['first_year']}-01-01", periods=first["days"])
    number = {k: i for i, k in enumerate(dict.fromkeys(label(x) for x in days if START <= x <= END))}
    period = np.array([number.get(label(x), -1) for x in days])
    size, start = np.bincount(period[period >= 0]), int(np.flatnonzero(period >= 0)[0])
    sst = np.load(world.OUT / heat.SST.name, mmap_mode="r")[:, d["index"][cells]]
    near, w = np.asarray(d["near"][:, pick], float), d["area"][pick].astype(float)
    y = np.asarray(d["chl"][:, pick], float) + np.tile(np.load(stage.folder(ocean) / "normal" / "chl_free.npz")["own"][:, pick], (T // 46, 1))
    kinds = {"length": (("short", 0, False), ("medium", 1, True), ("long", 4, True)), "all": (("all", 0, False),), "end": (("without a storm", 0, True), ("with a storm", 0, True))}
    tables, counted, other = {way: {} for way in kinds}, timeline.heatwave_days(d["index"][cells]), 0
    for j in range(cells.size):
        runs = heatwaves(pd.Series(sst[:, j].astype(float), index=days))[0]
        hot = np.zeros(len(days), bool)
        for a, b in runs:
            hot[a:b] = True
        other += int((hot != counted[:, j]).sum())                                  # a day exactly on the line: rounding decides in the main code
        for a, b in runs:
            if b < start - 80:
                continue
            p = (b - 1 - start) // 8 if b - 1 < start else period[b - 1]
            storm = any(0 <= q < T and near[q, j] < 300 for q in (p - 1, p, p + 1))
            which = {"length": 0 if b - a <= 15 else 1 if b - a <= 40 else 2, "all": 0, "end": int(storm)}
            for way, k in which.items():
                name, told_apart, last = kinds[way][k]
                for day in range(max(a - 32, start), min(b + 72, len(days))):
                    if s := _step(day, a, b, told_apart, last):
                        key = (f"{name}: {s}", period[day], j)
                        tables[way][key] = tables[way].get(key, 0) + 1 / size[period[day]]
    base = pd.DataFrame({"t": np.repeat(np.arange(T), cells.size), "c": np.tile(np.arange(cells.size), T), "y": y.ravel()})
    storms = []
    for k in range(9):
        past = np.full(y.shape, np.inf)
        past[k:] = near[:T - k]
        for r, (lo, hi) in enumerate(((0, 100), (100, 200), (200, 300))):
            base[f"s{r}{k}"] = ((past >= lo) & (past < hi)).ravel().astype(float)
            storms.append(f"s{r}{k}")
    use = [t for t in range(8, T - 4) if np.isfinite(y[t]).sum() >= balance.MIN_CELLS]
    had, timeline.MEASURES = timeline.MEASURES, ("chl",)
    try:
        ours, one, out = timeline.piece((ocean, pick, use, (0, 5))), np.ones((1, run.stage.YEARS)), {"cells": int(cells.size), "days": int(cells.size * len(days)), "days_counted_differently": other}   # 5: any wrong year
    finally:
        timeline.MEASURES = had
    for way, got in tables.items():
        terms = [f"{name}: {s}" for name, c in timeline.WAYS[way].items() for s in c.steps]
        rows = base.copy()
        for term in terms:
            rows[term] = 0.0
        for (term, t, j), v in got.items():
            rows.iat[t * cells.size + j, rows.columns.get_loc(term)] = v
        rows = rows[rows["t"].isin(use) & rows["y"].notna()].assign(w=lambda q: w[q["c"]])
        plain = _plain(rows, [*terms, *storms])[:len(terms)]
        main_code = timeline.solved(ours, way, d["block"], one)["draws"][0, :len(terms), 0]
        out[way] = {"steps": len(terms), "largest_difference": float(np.abs(plain - main_code).max()), "largest_step": float(np.abs(plain).max())}
    return out


def _plain(q: pd.DataFrame, terms: list[str]) -> np.ndarray:
    """Least squares with a level for every period, by differences from weighted period means."""
    v = q[["y", *terms]].mul(q["w"], axis=0)
    mean = v.groupby(q["t"]).transform("sum").div(q.groupby("t")["w"].transform("sum"), axis=0)
    z = (q[["y", *terms]] - mean).mul(np.sqrt(q["w"]), axis=0)
    return np.linalg.lstsq(z[terms].to_numpy(), z["y"].to_numpy(), rcond=None)[0]


def pixels(dates: tuple[str, ...] = ("2001-02-10", "2008-05-16", "2015-08-13", "2022-11-17"), side: int = 20) -> dict:
    """Do the four pixels that the study reads stand for all 36 of a cell? In every ocean the square of 20 degrees with the most study
    cells, read in full at four dates: the mean logarithm of the four against that of all valid ones."""
    jobs = []
    for name in world.BASINS:
        d = stage.load(name)
        lat, lon = np.asarray(d["lat"][:d["inner"]]), np.asarray(d["lon"][:d["inner"]])
        lon = np.where(lon >= 180, lon - 360, lon)                                 # as on the server
        boxes = Counter(zip(np.floor(lat / side).tolist(), np.floor(lon / side).tolist()))
        south, west = (side * k for k in boxes.most_common(1)[0][0])
        jobs += [(name, pd.Timestamp(t), south, west, lat, lon) for t in dates]

    def one(job):
        name, start, south, west, lat, lon = job
        at = (np.arange(24 * side) + 0.5) / 24
        got = subset(start, tuple(fetch.COLOUR.values()), south + side - at, west + at)
        r, c = np.floor((south + side - lat) * 4).astype(int), np.floor((lon - west) * 4).astype(int)
        inside, rows = (r >= 0) & (r < 4 * side) & (c >= 0) & (c < 4 * side), []
        for y, field in fetch.COLOUR.items():
            v = np.asarray(got[field], float)
            x = np.log10(np.where((v > 0) & (v < 1e30), v, np.nan)).reshape(4 * side, 6, 4 * side, 6).transpose(0, 2, 1, 3)[r[inside], c[inside]]
            few, every = x[:, 1::3, 1::3].reshape(len(x), -1), x.reshape(len(x), -1)          # the same four as in fetch.py
            seen, all_seen = np.isfinite(few).any(axis=1), np.isfinite(every).any(axis=1)
            rows.append({"ocean": name, "y": y, "cells": len(x), "seen": int(seen.sum()), "seen_by_36": int(all_seen.sum()),
                         "apart": np.nanmean(few[seen], axis=1) - np.nanmean(every[seen], axis=1)})
        return rows

    with ThreadPoolExecutor(4) as pool:
        t = pd.DataFrame([r for rows in pool.map(one, jobs) for r in rows])
    out = {"dates": list(dates), "side": side}
    for (y, name), q in [*((k, q) for k, q in t.groupby(["y", "ocean"])), *(((y, "all"), q) for y, q in t.groupby("y"))]:
        e = np.concatenate(q["apart"].to_list())
        out.setdefault(name, {})[y] = {"values": int(e.size), "mean": float(e.mean()), "rms": float(np.sqrt((e**2).mean())), "missed": float(1 - q["seen"].sum() / q["seen_by_36"].sum())}
    (world.OUT / "results" / "check_pixels.json").write_text(json.dumps(out, indent=1))
    return out


def main(ocean: str) -> dict:
    out = {"ocean": ocean, "inputs": inputs(load_config(None), ocean), "cleaned_normal": cleaned(ocean), "regression": regression(ocean)}
    f = world.OUT / "results" / f"check_{ocean.lower().replace(' ', '_')}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, indent=1, default=float))
    return out


def second_course(ocean: str) -> dict:
    out = course(ocean)
    (world.OUT / "results" / f"check_timeline_{ocean.lower().replace(' ', '_')}.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    asked = sys.argv[1:] or ["North Indian"]
    done = pixels() if asked == ["pixels"] else second_course(asked[1]) if asked[0] == "timeline" else main(asked[0])
    print(json.dumps(done, indent=1, default=float))
