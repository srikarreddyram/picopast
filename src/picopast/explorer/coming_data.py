"""Data layer of "The coming days": the forecasts that were written down before their days, and their scores.

Reads ``results/forecasts`` (kept in git, written by ``picopast forecast-now``): one ``forecast_from_*.nc`` per issue,
``scores.json``, and ``seen.nc`` with what the satellite saw on the days that have been scored. The deep network that forecasts the same days
(rule C8) keeps its own files in ``network``; the page works without them. The land comes from the "Hospitable water" view's folder.
``synthetic`` makes a small made-up set for the demo and the tests.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.explorer.zone_data import ZoneData, days
from picopast.forecast_now import SERIES
from picopast.habitat import SEAS, calendar, sea_of

AHEAD = {1: "next 8 days", 2: "days 9 to 16"}
BESIDE = "network"                # the folder of the deep network's forecasts


class Forecasts:
    """Every forecast that was written down, the furthest days first."""

    def __init__(self, folder: Path, zone: Path):
        folder = Path(folder)
        kept = json.loads((folder / "scores.json").read_text())
        self.synthetic, self.leads, self.series = kept["source"] == "SYNTHETIC", kept["leads"], kept.get("series", {})
        with xr.open_dataset(Path(zone) / "zones.nc", mask_and_scale=False) as z:
            self.lat, self.lon, self.land = z["lat"].values, z["lon"].values, z["land"].values.astype(bool)
        seen = {}
        if (folder / "seen.nc").exists():
            with xr.open_dataset(folder / "seen.nc") as ds:
                maps = ds["hospitable"].values[:, ds["lat"].values > self.lat.min() - 0.01].astype(np.float32)
                seen = {str(t)[:10]: np.where(m < 0, np.nan, m) for t, m in zip(ds["start"].values, maps)}
        self.beside = json.loads((folder / BESIDE / "scores.json").read_text()) if (folder / BESIDE / "scores.json").exists() else None
        network = {(r["file"], r["lead"]): r for r in self.beside["issues"]} if self.beside else {}
        self.items = []
        for row in kept["issues"]:
            other = network.get((row["file"], row["lead"]))
            self.items.append(row | {"chance": self._map(folder / row["file"], "chance", row["lead"]), "usual": self._map(folder / row["file"], "season", row["lead"]),
                                     "seen": seen.get(row["start"]) if row["score"] else None,
                                     "network": self._map(folder / BESIDE / row["file"], "chance", row["lead"]) if other else None, "network_score": other["score"] if other else None,
                                     "network_made": other["made_at_utc"] if other else None})
        self.items.sort(key=lambda r: (r["start"], r["made_at_utc"]), reverse=True)

    def _map(self, path: Path, name: str, lead: int) -> np.ndarray:
        """One map of a stored forecast in percent, on the grid of this page."""
        with xr.open_dataset(path) as ds:
            return 100 * ds[name].values[list(ds["lead"].values).index(lead)][ds["lat"].values > self.lat.min() - 0.01]

    def label(self, k: int) -> str:
        """'1 to 8 January 2027', and the date it was written down when the same days were forecast twice."""
        r = self.items[k]
        twice = sum(x["start"] == r["start"] for x in self.items) > 1
        return days(r["start"], r["end"]) + (f" (written down {self.made(k)})" if twice else "")

    def made(self, k: int) -> str:
        return f"{pd.Timestamp(self.items[k]['made_at_utc']):%-d %b %Y}"

    def record(self) -> list[str]:
        """How good the method has been, in sentences."""
        def pair(what, key):
            return [f"{100 * _middle(self.leads[h][what][key]):.0f}%" for h in ("1", "2")]
        a, b = pair("tested", "right"), pair("after_study", "right")
        t, s, live = self.leads["1"]["tested"], self.leads["1"]["after_study"], self.series
        now = [f"**Live, written down before the days began** ({live['scored']} of {live['periods']} periods so far): {100 * live['right']['p']:.0f}% right. The "
               f"season alone got {100 * live['right']['season']:.0f}%."] if live.get("scored") else []
        return [*now, f"**On 2020–2026** ({t['periods']} periods) it called {a[0]} of the water right for the next 8 days and {a[1]} for days 9 to 16. "
                f"The season alone gets {pair('tested', 'season')[0]}.",
                f"**In the {s['periods']} periods after our record ended** ({days(s['from'], s['to'])}) it called {b[0]} and {b[1]} right. The season "
                f"alone got {pair('after_study', 'season')[0]}.", *self._network_record()]

    def _network_record(self) -> list[str]:
        """The deep network beside the forecast, on the same past periods, from the same satellite."""
        if not self.beside:
            return []
        n, p = ([f"{100 * self.beside['check'][h]['level'][who]['right']['estimate']:.1f}%" for h in ("h1", "h2")] for who in ("network", "published"))
        return [f"**A deep network forecasts the same days beside it.** On 2020–2026 it called {n[0]} and {n[1]} right, this forecast {p[0]} and {p[1]}. "
                "The two are compared once on days that had not happened yet, in June 2027."]

    def running(self) -> pd.DataFrame:
        """Share right for days 9 to 16, period by period: first the periods before the live series, which the same fixed models forecast afterwards, then the
        periods of the series. The ones that nobody has seen yet are there too, without a number. "network": NaN where no deep network forecast the period."""
        live = {r["start"]: r for r in self.items if r["lead"] == 2 and r["before_it_began"]}
        spans = [(str(a.date()), str(b.date())) for a, b in zip(*calendar(*SERIES))] if self.series else sorted((r["start"], r["end"]) for r in live.values())
        first = min([a for a, _ in spans], default="9999")
        beside = self.beside or {"check": {"months": {"h2": {"by_period": []}}}, "issues": []}
        network = {r["start"]: 100 * r["score"]["network"]["right"] for r in (*beside["check"]["months"]["h2"]["by_period"],
                                                                              *(r for r in beside["issues"] if r["lead"] == 2 and r["before_it_began"])) if r["score"]}
        rows = [{"start": r["start"], "end": r["end"], "live": False, "forecast": 100 * r["right"], "season": 100 * r["season"], "network": network.get(r["start"], np.nan)}
                for r in self.leads["2"]["after_study"].get("by_period", []) if r["start"] < first]
        for a, b in spans:
            s = live.get(a, {}).get("score")
            rows.append({"start": a, "end": b, "live": True, **{k: 100 * s[f]["right"] if s else np.nan for k, f in (("forecast", "p"), ("season", "season"))},
                         "network": network.get(a, np.nan)})
        return pd.DataFrame(rows, columns=["start", "end", "live", "forecast", "season", "network"])

    def table(self) -> pd.DataFrame:
        """Every forecast with its score, newest days first."""
        def pc(x):
            return f"{100 * x:.0f}%"
        rows = []
        for k, r in enumerate(self.items):
            s = r["score"]
            rows.append({"forecast for": days(r["start"], r["end"]), "written down": self.made(k),
                         "ahead": AHEAD[r["lead"]] + ("" if r["before_it_began"] else ", already running"),
                         **{f"{sea}: expected (normal)": f"{pc(r['expected'][sea])} ({pc(r['normal'][sea])})" for sea in SEAS},
                         "called right": pc(s["p"]["right"]) if s else "not seen yet",
                         "the season alone": pc(s["season"]["right"]) if s else "",
                         **({"a deep network": pc(n["network"]["right"]) if (n := r["network_score"]) else ""} if self.beside else {})})
        return pd.DataFrame(rows)


def _middle(x) -> float:
    return x["estimate"] if isinstance(x, dict) else x


# ---------------------------------------------------------------- made-up set

def synthetic(out_dir: Path, zone: Path, seed: int = 0) -> Path:
    """Two made-up issues on the grid of the made-up zone set: the older one has been scored, the newer one has not."""
    rng, out_dir, D = np.random.default_rng(seed), Path(out_dir), ZoneData(zone)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / BESIDE).mkdir(exist_ok=True)
    sea, rows, seen, deep = np.broadcast_to(sea_of(D.lon), D.cells.shape), [], [], []
    for made, until, spans in (("2022-12-20 09:00", "2022-12-18", (("2022-12-19", "2022-12-26"), ("2022-12-27", "2022-12-31"))),
                               ("2023-01-01 09:00", "2022-12-31", (("2023-01-01", "2023-01-08"), ("2023-01-09", "2023-01-16")))):
        usual = np.stack([D.maps(int(D.starts.searchsorted(pd.Timestamp(a) - pd.Timedelta(days=366))))["normal"] / 100 for a, _ in spans])
        chance = np.where(D.cells, np.clip(usual + rng.normal(0, 0.08, usual.shape), 0, 1), np.nan).astype(np.float32)
        name = f"forecast_from_{until}.nc"
        xr.Dataset({"chance": (("lead", "lat", "lon"), chance), "season": (("lead", "lat", "lon"), np.where(D.cells, usual, np.nan))},
                   coords={"lead": [1, 2], "lat": D.lat, "lon": D.lon, "start": ("lead", pd.to_datetime([a for a, _ in spans])),
                           "end": ("lead", pd.to_datetime([b for _, b in spans]))},
                   attrs={"made_at_utc": made, "data_until": until}).to_netcdf(out_dir / name)
        other = np.where(D.cells, np.clip(usual + np.random.default_rng(seed + 1).normal(0, 0.06, usual.shape), 0, 1), np.nan).astype(np.float32)
        xr.Dataset({"chance": (("lead", "lat", "lon"), other)}, coords={"lead": [1, 2], "lat": D.lat, "lon": D.lon}).to_netcdf(out_dir / BESIDE / name)
        for j, (a, b) in enumerate(spans):
            by = {k: {s: float(np.nanmean(v[j][sea == s])) for s in SEAS} for k, v in (("expected", chance), ("normal", np.where(D.cells, usual, np.nan)))}
            score = {"cells": 500, "p": {"right": 0.85, "brier": 0.1}, "season": {"right": 0.8, "brier": 0.13}, "stays": {"right": 0.79, "brier": 0.2}}
            rows.append({"file": name, "made_at_utc": made, "data_until": until, "lead": j + 1, "start": a, "end": b,
                         "before_it_began": made[:10] < a, **by, "score": score if a < "2023" else None})
            deep.append({k: rows[-1][k] for k in ("file", "made_at_utc", "lead", "start", "end", "before_it_began")}
                        | {"score": {"network": {"right": 0.87, "brier": 0.095}, "published": score["p"]} if a < "2023" else None})
            if a < "2023":
                seen.append((a, b, np.where(D.cells & (rng.random(D.cells.shape) > 0.2), rng.random(D.cells.shape) < np.nan_to_num(chance[j]), -1)))
    xr.Dataset({"hospitable": (("time", "lat", "lon"), np.stack([m for *_, m in seen]).astype(np.int8))},
               coords={"lat": D.lat, "lon": D.lon, "start": ("time", pd.to_datetime([a for a, *_ in seen])),
                       "end": ("time", pd.to_datetime([b for _, b, _ in seen]))}).to_netcdf(out_dir / "seen.nc")
    each = [{"start": str(t.date()), "end": str((t + pd.Timedelta(days=7)).date()), "right": 0.84 + 0.02 * rng.normal(), "season": 0.8}
            for t in pd.date_range("2022-10-08", periods=9, freq="8D")]
    lead = {"tested": {"periods": 90, "right": {"estimate": 0.86}, "season": {"estimate": 0.8}},
            "after_study": {"from": "2022-10-08", "to": "2022-12-18", "periods": 9, "right": 0.84, "season": 0.8, "by_period": each}}
    (out_dir / "scores.json").write_text(json.dumps({"source": "SYNTHETIC", "leads": {"1": lead, "2": lead}, "issues": rows}, indent=1))
    past = {"level": {"network": {"right": {"estimate": 0.873}}, "published": {"right": {"estimate": 0.86}}}}
    months = {"by_period": [{"start": r["start"], "end": r["end"], "score": {"network": {"right": r["right"] + 0.01}}} for r in each]}
    (out_dir / BESIDE / "scores.json").write_text(json.dumps({"check": {"h1": past, "h2": past, "months": {"h1": months, "h2": months}}, "issues": deep}, indent=1))
    return out_dir
