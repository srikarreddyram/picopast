"""PicoPast Explorer: the data layer (no Streamlit here, so it is testable without a browser).

``build`` condenses the Route A back-extension in ``data/products/reconstruction/snpp/8D`` (674 files, about 5.5 GB)
into one small file for a laptop: 0.25-degree monthly median, 5% and 95% and the out-of-range share per group, plus
the 0.25-degree 8-day median per group for the storm before/after view. ``synthetic`` writes a tiny file with the
same layout so the app and its tests run with no real data.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

GROUPS = ("peuk", "syn", "pro")
NAMES = {"peuk": "picoeukaryotes", "syn": "Synechococcus", "pro": "Prochlorococcus"}
UNITS = {"peuk": "log10 cells/mL", "syn": "log10 cells/mL", "pro": "1e5 cells/mL"}
TIERS = {"peuk": "relative index", "syn": "EXPLORATORY", "pro": "EXPLORATORY"}
LAYERS = {"median": "", "5%": "_lo", "95%": "_hi"}
COARSEN = 6                          # 1/24 degree -> 0.25 degree
_ENC = {"dtype": "int16", "scale_factor": 0.001, "_FillValue": -32768, "zlib": True, "complevel": 4}


# ---------------------------------------------------------------- building from the real products

def _coarse(a: np.ndarray, k: int = COARSEN) -> tuple[np.ndarray, np.ndarray]:
    """Block sums and counts of finite values, k x k blocks."""
    ny, nx = a.shape[0] // k * k, a.shape[1] // k * k
    a = a[:ny, :nx].reshape(ny // k, k, nx // k, k)
    ok = np.isfinite(a)
    return np.where(ok, a, 0).sum(axis=(1, 3)), ok.sum(axis=(1, 3))


def build(product_dir: Path, storms_path: Path | None, shap_path: Path | None, out_dir: Path, log=print) -> Path:
    files = sorted(Path(product_dir).glob("recon_*.nc"))
    if not files:
        raise FileNotFoundError(f"no recon_*.nc in {product_dir}")
    with xr.open_dataset(files[0]) as ds:
        lat = ds["lat"].values[: ds.sizes["lat"] // COARSEN * COARSEN].reshape(-1, COARSEN).mean(1)
        lon = ds["lon"].values[: ds.sizes["lon"] // COARSEN * COARSEN].reshape(-1, COARSEN).mean(1)
    ny, nx = lat.size, lon.size
    starts = [pd.Timestamp(f.stem.split("_")[-1]) for f in files]
    months = pd.DatetimeIndex(sorted({s.to_period("M").to_timestamp() for s in starts}))
    mi = {m: i for i, m in enumerate(months)}
    acc = {f"{g}{s}": (np.zeros((months.size, ny, nx)), np.zeros((months.size, ny, nx)))
           for g in GROUPS for s in LAYERS.values()}
    oor = {g: (np.zeros((months.size, ny, nx)), np.zeros((months.size, ny, nx))) for g in GROUPS}
    p8 = {g: np.full((len(files), ny, nx), np.nan, np.float32) for g in GROUPS}
    for k, (f, s) in enumerate(zip(files, starts)):
        i = mi[s.to_period("M").to_timestamp()]
        with xr.open_dataset(f) as ds:
            for g in GROUPS:
                for suf in LAYERS.values():
                    a = ds[f"{g}{suf}"].values[0].astype(np.float32)
                    sm, n = _coarse(a)
                    acc[f"{g}{suf}"][0][i] += sm
                    acc[f"{g}{suf}"][1][i] += n
                    if suf == "":
                        with np.errstate(invalid="ignore"):
                            p8[g][k] = np.where(n > 0, sm / np.maximum(n, 1), np.nan)
                        flag = (ds[f"{g}_out_of_range"].values[0] > 0) & np.isfinite(a)
                        fs, _ = _coarse(flag.astype(np.float32))
                        oor[g][0][i] += fs
                        oor[g][1][i] += n
        if log and k % 50 == 0:
            log(f"{k}/{len(files)} {s.date()}")
    data = {}
    with np.errstate(invalid="ignore", divide="ignore"):
        for key, (sm, n) in acc.items():
            data[key] = (("month", "lat", "lon"), np.where(n > 0, sm / n, np.nan).astype(np.float32))
        for g, (sm, n) in oor.items():
            data[f"{g}_oor"] = (("month", "lat", "lon"), np.where(n > 0, sm / n, np.nan).astype(np.float32))
    for g in GROUPS:
        data[f"{g}_8d"] = (("period", "lat", "lon"), p8[g])
    ds = xr.Dataset(data, coords={"month": months, "period": pd.DatetimeIndex(starts), "lat": lat, "lon": lon},
                    attrs={"source": "PicoPast Route A back-extension (VIIRS SNPP), condensed for the Explorer",
                           "tiers": json.dumps(TIERS)})
    return _write(ds, storms_path, shap_path, out_dir)


def _write(ds: xr.Dataset, storms_path, shap_path, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out_dir / "explorer.nc", encoding={v: _ENC for v in ds.data_vars})
    if storms_path is not None and Path(storms_path).exists():
        s = pd.read_parquet(storms_path)
        cols = [c for c in ("sid", "name", "time", "d0", "lat", "lon", "wind") if c in s.columns]
        s[cols].to_parquet(out_dir / "storms.parquet", index=False)
    if shap_path is not None and Path(shap_path).exists():
        r = json.loads(Path(shap_path).read_text())
        (out_dir / "shap.json").write_text(json.dumps({g: v["importance"] for g, v in r["route_a"].items()}))
    return out_dir


def synthetic(out_dir: Path, seed: int = 0) -> Path:
    """A tiny made-up Explorer data set with the real layout (two years, a 10 x 20 grid, two storms)."""
    rng = np.random.default_rng(seed)
    lat, lon = np.linspace(1.125, 23.625, 10), np.linspace(51.125, 98.625, 20)
    months = pd.date_range("2012-01-01", "2013-12-01", freq="MS")
    periods = pd.date_range("2012-01-01", "2013-12-31", freq="8D")
    base = {"peuk": 3.2, "syn": 3.7, "pro": 4.0}
    data = {}
    for g in GROUPS:
        m = base[g] + 0.2 * np.sin(np.arange(months.size) / 12 * 2 * np.pi)[:, None, None] \
            + 0.1 * rng.normal(size=(months.size, 10, 20))
        m[:, 0, 0] = np.nan                                     # a land/cloud cell
        data[g] = (("month", "lat", "lon"), m.astype(np.float32))
        data[f"{g}_lo"] = (("month", "lat", "lon"), (m - 0.3).astype(np.float32))
        data[f"{g}_hi"] = (("month", "lat", "lon"), (m + 0.3).astype(np.float32))
        data[f"{g}_oor"] = (("month", "lat", "lon"), rng.uniform(0, 0.3, m.shape).astype(np.float32))
        p = base[g] + 0.1 * rng.normal(size=(periods.size, 10, 20))
        data[f"{g}_8d"] = (("period", "lat", "lon"), p.astype(np.float32))
    ds = xr.Dataset(data, coords={"month": months, "period": periods, "lat": lat, "lon": lon},
                    attrs={"source": "SYNTHETIC test fixture: made-up values, not PicoPast results",
                           "tiers": json.dumps(TIERS)})
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out_dir / "explorer.nc", encoding={v: _ENC for v in ds.data_vars})
    t0, t1 = pd.Timestamp("2012-05-10"), pd.Timestamp("2013-11-02")
    storms = pd.DataFrame({
        "sid": ["S1"] * 4 + ["S2"] * 3, "name": ["ALPHA"] * 4 + ["BETA"] * 3,
        "time": [t0 + pd.Timedelta(hours=6 * k) for k in range(4)] + [t1 + pd.Timedelta(hours=6 * k) for k in range(3)],
        "d0": [t0] * 4 + [t1] * 3, "lat": [10, 11, 12, 13, 15, 16, 17], "lon": [85, 86, 87, 88, 65, 66, 67],
        "wind": [40, 50, 60, 55, 35, 45, 50]})
    storms.to_parquet(out_dir / "storms.parquet", index=False)
    (out_dir / "shap.json").write_text(json.dumps({
        "peuk": {"r486_551": 0.43, "sst": 0.15, "mbr": 0.14}, "syn": {"r443_551": 0.14, "lon": 0.14},
        "pro": {"r486_551": 0.18, "r443_551": 0.12}}))
    return out_dir


# ---------------------------------------------------------------- reading (used by the app)

@dataclass
class Frame:
    lat: np.ndarray
    lon: np.ndarray
    values: np.ndarray


class ExplorerData:
    def __init__(self, data_dir: Path):
        d = Path(data_dir)
        self.ds = xr.open_dataset(d / "explorer.nc").load()
        self.synthetic = "SYNTHETIC" in self.ds.attrs.get("source", "")
        self.tiers = json.loads(self.ds.attrs.get("tiers", json.dumps(TIERS)))
        self.storms = pd.read_parquet(d / "storms.parquet") if (d / "storms.parquet").exists() else pd.DataFrame()
        self.shap = json.loads((d / "shap.json").read_text()) if (d / "shap.json").exists() else {}

    @property
    def months(self) -> pd.DatetimeIndex:
        return pd.DatetimeIndex(self.ds["month"].values)

    def field(self, group: str, month, layer: str = "median") -> Frame:
        """One group's monthly map: median, 5%, 95% or 'interval width' (95% minus 5%)."""
        m = pd.Timestamp(month)
        if layer == "interval width":
            v = self.ds[f"{group}_hi"].sel(month=m).values - self.ds[f"{group}_lo"].sel(month=m).values
        else:
            v = self.ds[f"{group}{LAYERS[layer]}"].sel(month=m).values
        return Frame(self.ds["lat"].values, self.ds["lon"].values, v)

    def out_of_range(self, group: str, month) -> Frame:
        v = self.ds[f"{group}_oor"].sel(month=pd.Timestamp(month)).values
        return Frame(self.ds["lat"].values, self.ds["lon"].values, v)

    def out_of_range_share(self, group: str, month) -> float:
        v = self.out_of_range(group, month).values
        return float(np.nanmean(v)) if np.isfinite(v).any() else float("nan")

    def storm_list(self) -> pd.DataFrame:
        if self.storms.empty:
            return self.storms
        s = self.storms.groupby("sid").agg(name=("name", "first"), d0=("d0", "min"), wind=("wind", "max"))
        s = s[(s["d0"] >= self.months.min()) & (s["d0"] <= self.months.max() + pd.offsets.MonthEnd(1))]
        return s.sort_values("d0").reset_index()

    def track(self, sid: str) -> pd.DataFrame:
        return self.storms[self.storms["sid"] == sid].sort_values("time")

    def before_after(self, group: str, sid: str) -> dict:
        """The last 8-day period ending before D0 and the first starting after it, and their difference."""
        tr = self.track(sid)
        d0 = pd.Timestamp(tr["d0"].min())
        periods = pd.DatetimeIndex(self.ds["period"].values)
        before = periods[periods + pd.Timedelta(days=7) < d0]
        after = periods[periods > d0]
        if before.empty or after.empty:
            return {}
        b, a = before.max(), after.min()
        vb = self.ds[f"{group}_8d"].sel(period=b).values
        va = self.ds[f"{group}_8d"].sel(period=a).values
        lat, lon = self.ds["lat"].values, self.ds["lon"].values
        box = ((lat[:, None] >= tr["lat"].min() - 3) & (lat[:, None] <= tr["lat"].max() + 3)
               & (lon[None, :] >= tr["lon"].min() - 3) & (lon[None, :] <= tr["lon"].max() + 3))
        diff = va - vb
        near = diff[box & np.isfinite(diff)]
        return {"before": Frame(lat, lon, vb), "after": Frame(lat, lon, va), "diff": Frame(lat, lon, diff),
                "before_period": b, "after_period": a, "d0": d0,
                "mean_change_near_track": float(near.mean()) if near.size else float("nan"), "n_cells": int(near.size)}

    def shap_top(self, group: str, n: int = 8) -> pd.Series:
        s = pd.Series(self.shap.get(group, {}), dtype=float)
        return s.sort_values(ascending=False).head(n)
