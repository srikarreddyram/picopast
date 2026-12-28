"""Data layer of the "Hospitable water" view: one folder per data set.

Files: ``zones.nc`` (per 8-day period from 2020 on and 0.25 degree cell: the chance forecast at both leads, what the
satellite then saw, the relative index, the share of days in a heatwave, whether a cyclone passed in the last 64 days and
how the water stood against normal before it did; and how often each cell is hospitable in each season), ``tracks.parquet`` (the cyclones) and ``meta.json`` (the story, the
balance, the source). ``build`` makes it from the result files; ``synthetic`` makes a small made-up set for the demo and
the tests. Percentages are stored as whole numbers in one byte, with 255 for "no value"; differences with -128.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import storms

NONE, NO_DIFF = 255, -128
LEADS = {1: "next 8 days", 2: "days 9 to 16"}
RECENT_DAYS = 64                                # how long a cyclone counts, as in the comparison
WATERS = ("after a cyclone", "in a heatwave", "neither")
MIN_CELLS = 50                                  # fewer cells seen than this: no reading for that water


def days(start, end) -> str:
    """'16 to 23 October 2025', '28 November to 5 December 2025', or '27 December 2026 to 3 January 2027'."""
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    first = f"{a.day}" if (a.year, a.month) == (b.year, b.month) else f"{a.day} {a:%B}" if a.year == b.year else f"{a.day} {a:%B %Y}"
    return f"{first} to {b.day} {b:%B %Y}"


def pack(share: np.ndarray) -> np.ndarray:
    """0-1 shares as whole percentages in one byte; NaN becomes 255."""
    x = np.asarray(share, float)
    return np.where(np.isfinite(x), np.round(100 * np.clip(x, 0, 1)), NONE).astype(np.uint8)


def unpack(byte: np.ndarray) -> np.ndarray:
    """Percentages 0-100 as float, 255 back to NaN."""
    return np.where(byte == NONE, np.nan, byte).astype(np.float32)


def before_cyclone(r: pd.DataFrame, anomaly: np.ndarray, mask: np.ndarray, lags: int = RECENT_DAYS // 8) -> np.ndarray:
    """(period, cell) points above or below normal in the last period before the cyclone, for the periods after it.

    `r` lists the crossed cells (``habitat_compare.crossed``), `anomaly` is hospitable minus normal (-1 to 1) and `mask`
    marks the cell-periods after a cyclone. Each cyclone counts until the next one reaches the same cell."""
    out = np.full(anomaly.shape, NO_DIFF, np.int8)
    cell, pre, post1, stop = (r[k].to_numpy() for k in ("cell", "pre", "post1", "next_pre"))
    x = anomaly[pre, cell]
    x = np.where(np.isfinite(x), np.round(100 * x), NO_DIFF).astype(np.int8)
    for step in range(int((post1 - pre).max()) + lags):                     # from the period after `pre` on
        k = pre + 1 + step
        ok = (k < post1 + lags) & (k <= stop) & (k < len(out))
        out[k[ok], cell[ok]] = x[ok]
    return np.where(mask, out, NO_DIFF).astype(np.int8)


def balance_meta(comparison: dict) -> dict:
    """The three pairs of the balance chart: strength (points), reach (% of the sea), water (thousand km2)."""
    q = comparison["main"]["Q4"]

    def tri(x, scale):
        return [scale * x[k] for k in ("estimate", "lo", "hi")]
    day = 1 / 365.25 / 1000
    return {"strength": [tri(q["strength"][k], 100) for k in ("heatwave", "cyclone")],
            "reach": [tri(q["reach"][k], 100) for k in ("heatwave", "cyclone")],
            "water": [tri(q[k], day) for k in ("loss", "gain")], "share_back": tri(q["ratio"], 100)}


def write(out_dir: Path, arrays: dict, starts, ends, lat, lon, tracks: pd.DataFrame, meta: dict) -> Path:
    dims = ("time", "lat", "lon")
    ds = xr.Dataset({k: (dims, v) for k, v in arrays.items() if v.ndim == 3 and k != "normal"},
                    coords={"time": pd.DatetimeIndex(starts), "lat": lat, "lon": lon})
    ds["end"] = ("time", pd.DatetimeIndex(ends))
    ds["normal"] = (("slot", "lat", "lon"), arrays["normal"])
    for k in ("cells", "land"):
        ds[k] = (("lat", "lon"), arrays[k].astype(np.uint8))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out_dir / "zones.nc", encoding={k: {"zlib": True, "complevel": 4} for k in ds.data_vars if k != "end"})
    tracks.to_parquet(out_dir / "tracks.parquet", index=False)
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=1))
    return out_dir


# ---------------------------------------------------------------- build from real outputs

def build(out_dir: Path) -> Path:
    from picopast import story
    from picopast.config import load_config
    from picopast.habitat_compare import crossed, inputs, lift_periods, scene_for

    cfg = load_config()
    d = inputs(cfg)
    z = H.zone(d["values"], d["cells"], d["lon"], d["starts"], d["base"])
    sc = scene_for(d)
    lifted = lift_periods(sc)
    before = np.full(lifted.shape, NO_DIFF, np.int8)
    before[:, d["cells"]] = before_cyclone(crossed(sc), z["A"][:, d["cells"]], lifted[:, d["cells"]])
    maps = {}
    for lead in LEADS:
        with xr.open_dataset(H.OUT / f"forecast_maps_h{lead}.nc") as m:
            maps[lead], times = m["probability"].values, pd.DatetimeIndex(m["time"].values)
    k = np.flatnonzero(d["starts"].isin(times))
    if len(k) != len(times):
        raise ValueError("the forecast maps and the study calendar do not match; rerun `picopast habitat-forecast`")
    north = d["lat"] >= H.LAT_MIN
    with xr.open_dataset(H.OUT / "sst_8D.nc") as s:
        land = ~np.isfinite(s["sst"].isel(time=slice(0, 20)).values).any(axis=0)
    cells = d["cells"]
    index = np.where(cells & np.isfinite(d["values"][k]), np.round(100 * d["values"][k]), np.iinfo(np.int16).min)
    arrays = {"forecast_1": pack(maps[1]), "forecast_2": pack(maps[2]), "observed": pack(z["I"][k]),
              "heatwave": pack(np.where(cells, d["hw"][k], np.nan)), "cyclone": (lifted[k] & cells).astype(np.uint8),
              "before": before[k], "index": index.astype(np.int16), "normal": pack(z["F"]), "cells": cells, "land": land}
    arrays = {n: a[..., north, :] for n, a in arrays.items()}
    first, last = times[0] - pd.Timedelta(days=RECENT_DAYS), d["ends"][k][-1]
    f = d["fixes"]
    box = cfg.box
    f = f[f["sid"].isin(d["pts"]["sid"].unique()) & (f["time"] >= first) & (f["time"] < last + pd.Timedelta(days=1))
          & f["lat"].between(H.LAT_MIN, box.lat_max) & f["lon"].between(box.lon_min, box.lon_max)]
    N = story.facts()
    story.check(story.steps(N))
    meta = {"source": "real", "question": story.QUESTION, "answer": story.answer(N), "meaning": story.meaning(N),
            "forecast": story.forecast_note(N), "balance": balance_meta(N["raw"]["zone"])}
    return write(out_dir, arrays, times, d["ends"][k], d["lat"][north], d["lon"],
                 f[["sid", "name", "time", "lat", "lon", "wind"]].reset_index(drop=True), meta)


# ---------------------------------------------------------------- made-up set

def synthetic(out_dir: Path, seed: int = 0) -> Path:
    """Two made-up years on a coarse grid: a hospitable north, one heatwave patch and two storms. Never a result."""
    rng = np.random.default_rng(seed)
    starts, ends = H.calendar("2021-01-01", "2022-12-31")
    lat, lon = np.arange(5.5, 25.0, 1.0), np.arange(50.5, 100.0, 1.0)
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    land = (la > 12) & (abs(lo - 78) < 0.6 * (la - 8))
    cells = ~land & (la < 23)
    normal = np.clip((la - 6) / 14, 0.05, 0.95)
    T, shape = len(starts), la.shape
    hot = np.zeros((T,) + shape, np.float32)
    hot[10:16, 6:14, 4:16] = 1.0
    rows = []
    for sid, name, day, y0, x0 in (("DEMO1", "ALPHA", "2021-05-14", 9.0, 88.0), ("DEMO2", "BETA", "2022-11-02", 8.0, 66.0)):
        for i in range(12):
            rows.append((sid, name, pd.Timestamp(day) + pd.Timedelta(hours=6 * i), y0 + 0.7 * i, x0 - 0.2 * i,
                         float(35 + 5 * min(i, 8))))
    tracks = pd.DataFrame(rows, columns=["sid", "name", "time", "lat", "lon", "wind"])
    cyc = np.zeros((T,) + shape, bool)
    for _, g in tracks.groupby("sid"):
        k = int(starts.searchsorted(g["time"].max()))
        cyc[k:k + 8] |= H.near_any(la, lo, g["lat"], g["lon"], 400.0).reshape(shape)
    chance = np.clip(normal + 0.35 * cyc - 0.3 * hot, 0.02, 0.98)
    before = np.where(cyc & cells & (rng.random((T,) + shape) > 0.25), rng.integers(-15, 6, (T,) + shape), NO_DIFF)
    seen = cells & (rng.random((T,) + shape) > 0.25)
    observed = np.where(seen, rng.random((T,) + shape) < chance, np.nan)
    f1 = np.where(cells, np.clip(chance + rng.normal(0, 0.05, (T,) + shape), 0, 1), np.nan)
    f2 = np.where(cells, np.clip(0.5 * chance + 0.5 * normal, 0, 1), np.nan)
    index = np.where(seen, np.round(100 * (chance - 0.5) * 2), np.iinfo(np.int16).min).astype(np.int16)
    arrays = {"forecast_1": pack(f1), "forecast_2": pack(f2), "observed": pack(observed),
              "heatwave": pack(np.where(cells, hot, np.nan)), "cyclone": (cyc & cells).astype(np.uint8), "index": index,
              "before": before.astype(np.int8),
              "normal": pack(np.broadcast_to(np.where(cells, normal, np.nan), (46,) + shape)), "cells": cells,
              "land": land}
    meta = {"source": "SYNTHETIC", "question": "Can cyclones undo what marine heatwaves do?",
            "answer": "Demo mode: the numbers and maps below are made up.", "meaning": "Made-up numbers.",
            "forecast": "Made-up forecast.",
            "balance": {"strength": [[-10, -12, -8], [10, 5, 15]], "reach": [[20, 15, 25], [5, 4, 6]],
                        "water": [[-100, -140, -60], [25, 10, 40]], "share_back": [25, 10, 40]}}
    return write(out_dir, arrays, starts, ends, lat, lon, tracks, meta)


# ---------------------------------------------------------------- access

class ZoneData:
    """One data folder in memory, with the numbers the view shows for a period."""

    def __init__(self, path: Path):
        path = Path(path)
        with xr.open_dataset(path / "zones.nc", mask_and_scale=False) as ds:
            ds = ds.load()
        self.starts, self.ends = pd.DatetimeIndex(ds["time"].values), pd.DatetimeIndex(ds["end"].values)
        self.lat, self.lon = ds["lat"].values, ds["lon"].values
        self.cells, self.land = ds["cells"].values.astype(bool), ds["land"].values.astype(bool)
        self._ds = ds
        self.tracks = pd.read_parquet(path / "tracks.parquet")
        self.meta = json.loads((path / "meta.json").read_text())
        self.synthetic = self.meta["source"] == "SYNTHETIC"
        self.area = H.cell_area_km2(self.lat, self.lon)
        self.dots = max(1, round(0.75 / abs(float(self.lat[1] - self.lat[0]))))    # one heatwave dot per 0.75 degrees

    def maps(self, k: int, lead: int = 1) -> dict[str, np.ndarray]:
        """The fields of period `k`: percentages, the index in SD units, and the change from normal in points."""
        get = self._ds
        slot = (self.starts[k].dayofyear - 1) // 8
        normal, seen = unpack(get["normal"].values[slot]), unpack(get["observed"].values[k])
        index = get["index"].values[k].astype(np.float32)
        return {"forecast": unpack(get[f"forecast_{lead}"].values[k]), "observed": seen, "normal": normal,
                "change": seen - normal, "heatwave": unpack(get["heatwave"].values[k]),
                "cyclone": get["cyclone"].values[k].astype(bool),
                "before": np.where(get["before"].values[k] == NO_DIFF, np.nan, get["before"].values[k]).astype(np.float32),
                "index": np.where(index == np.iinfo(np.int16).min, np.nan, index / 100)}

    def span(self, k: int) -> str:
        return days(self.starts[k], self.ends[k])

    def hot(self, k: int) -> np.ndarray:
        """Cells in a heatwave on at least half of the days of period `k`."""
        return self.cells & (unpack(self._ds["heatwave"].values[k]) >= 100 * storms.HOT)

    def _share(self, x: np.ndarray, where: np.ndarray) -> float:
        """Area-weighted mean of a percentage over cells that have one."""
        ok = where & np.isfinite(x)
        return float(np.average(x[ok], weights=self.area[ok])) if ok.any() else float("nan")

    def numbers(self, k: int, lead: int = 1) -> dict[str, float]:
        """For the cells the satellite saw: hospitable now, normal and forecast shares, and the calls that were right."""
        m = self.maps(k, lead)
        seen = self.cells & np.isfinite(m["observed"]) & np.isfinite(m["normal"])
        both = seen & np.isfinite(m["forecast"])

        def right(p):
            return 100 * float(((p[both] >= 50) == (m["observed"][both] >= 50)).mean()) if both.any() else float("nan")
        return {"hospitable": self._share(m["observed"], seen), "normal": self._share(m["normal"], seen),
                "right": right(m["forecast"]), "season_right": right(m["normal"]),
                "in_heatwave": self._share(100.0 * self.hot(k), self.cells),
                "after_cyclone": self._share(100.0 * m["cyclone"], self.cells),
                "seen": self._share(100.0 * np.isfinite(m["observed"]), self.cells), "cells": int(both.sum())}

    def by_water(self, k: int) -> pd.DataFrame:
        """Hospitable water against normal, by what has happened to the water. A cyclone counts before a heatwave.

        Water a cyclone crossed is also shown as it stood before the cyclone, over the same cells: the study measures the
        change a cyclone brings, because cyclones tend to cross water that is already poor."""
        m = self.maps(k)
        cyc = m["cyclone"] & self.cells
        hot = self.hot(k) & ~cyc
        rows = []
        for name, w in zip(WATERS, (cyc, hot, self.cells & ~cyc & ~hot)):
            seen = w & np.isfinite(m["change"]) & (np.isfinite(m["before"]) if name == WATERS[0] else True)
            rows.append({"water": name, "share of the sea": self._share(100.0 * w, self.cells),
                         "before the cyclone": self._share(m["before"], seen) if name == WATERS[0] else float("nan"),
                         "now": self._share(m["change"], seen), "cells seen": int(seen.sum())})
        return pd.DataFrame(rows)

    def reading(self, k: int) -> str:
        """The period in words, from the same numbers as the chart."""
        def level(x):
            return "about normal" if abs(x) < 2 else f"{abs(x):.0f} points {'above' if x > 0 else 'below'} normal"
        W = self.by_water(k).set_index("water")
        c, h = (W.loc[w] for w in WATERS[:2])
        said = []
        if h["share of the sea"] < 0.5:
            said.append("There was almost no heatwave.")
        elif h["cells seen"] < MIN_CELLS:
            said.append("Clouds hid most of the heatwave water.")
        else:
            said.append(f"Heatwave water was {level(h['now'])}.")
        if c["share of the sea"] < 0.5:
            said.append("Almost no water had seen a cyclone in the two months before.")
        elif c["cells seen"] < MIN_CELLS:
            said.append("Clouds hid most of the water that cyclones had crossed, now or before them.")
        else:
            said.append(f"Water that cyclones had crossed went from {level(c['before the cyclone'])} before them to "
                        f"{level(c['now'])}.")
        return " ".join(said)

    def balance_table(self) -> pd.DataFrame:
        b, rows = self.meta["balance"], []
        for key, name in (("strength", "strength (points)"), ("reach", "reach (% of the sea)"),
                          ("water", "balance (thousand km²)")):
            for who, (v, lo, hi) in zip(("heatwaves", "cyclones"), b[key]):
                rows.append({"measure": name, "of": who, "estimate": round(v, 1), "low": round(lo, 1), "high": round(hi, 1)})
        v, lo, hi = b["share_back"]
        rows.append({"measure": "share given back (%)", "of": "cyclones", "estimate": round(v, 1), "low": round(lo, 1),
                     "high": round(hi, 1)})
        return pd.DataFrame(rows)

    def recent_tracks(self, k: int, days: int = RECENT_DAYS) -> pd.DataFrame:
        """Fixes of 34 kt or more in the `days` before the end of period `k`; `now` marks the period itself."""
        t, end = self.tracks, self.ends[k] + pd.Timedelta(days=1)
        t = t[(t["time"] < end) & (t["time"] >= end - pd.Timedelta(days=days)) & (t["wind"] >= storms.MIN_WIND_KT)]
        return t.assign(now=t["time"] >= self.starts[k]).sort_values(["sid", "time"])

    def storm_list(self) -> pd.DataFrame:
        """Newest first: each cyclone with the first period that starts after its last strong fix, and how many crossed
        cells the satellite saw both then and before."""
        t = self.tracks[self.tracks["wind"] >= storms.MIN_WIND_KT]
        g = t.groupby("sid")
        out = pd.DataFrame({"name": g["name"].first(), "last": g["time"].max(), "wind": g["wind"].max()}).reset_index()
        out["period"] = self.starts.searchsorted(out["last"], side="right")
        inside = (out["last"] >= self.starts[0]) & (out["period"] < len(self.starts))      # its first days are in the record
        out = out[inside].sort_values("last", ascending=False).reset_index(drop=True)
        out["seen"] = [int(self.by_water(k)["cells seen"].iloc[0]) for k in out["period"]]
        return out

    def opening(self) -> int:
        """The period the view opens on, by rule: the newest with at least 60% of the sea seen, 10% of it in a heatwave
        and 3% after a cyclone; otherwise the best-seen period."""
        best = (-1.0, 0)
        for k in range(len(self.starts) - 1, -1, -1):
            n = self.numbers(k)
            if n["seen"] >= 60 and n["in_heatwave"] >= 10 and n["after_cyclone"] >= 3:
                return k
            best = max(best, (n["seen"], k))
        return best[1]
