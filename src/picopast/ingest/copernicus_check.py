"""How well do the Copernicus fields match floats and the World Ocean Atlas in this box?

``picopast copernicus-check`` compares the downloaded ARMOR3D fields with every usable Argo profile the project holds
(2012 onwards, 0-25N, 50-100E), and the analysis nitrate near 92 m with the World Ocean Atlas 2023 climatology.
ARMOR3D takes in Argo, so agreement shows it is usable here, not that it is independently right.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast.config import Config, load_config

OUT = Path("data/interim/habitat/copernicus_check.json")
REPORT = Path("docs/reports/copernicus_data.md")
VARS = {"mld": ("armor3d_mld", "mlotst", "Mixed-layer depth", "m"), "t100": ("armor3d_t100", "to", "Temperature at 100 m",
        "°C"), "sss": ("armor3d_sss", "so", "Salinity at the surface", "PSU")}
_FILE = re.compile(r"_(my|nrt)_(\d{8})_(\d{8})\.nc$")
#: One-off comparison of 27 December 2026 on about 60 profiles, read straight from the server (not regenerated here).
QUICK = [("ARMOR3D (used)", 54, -2.0, 0.77), ("GLORYS12 reanalysis", 60, -7.0, 0.51),
         ("reanalysis ensemble", 59, -3.4, 0.52), ("analysis and forecast", 60, -5.1, 0.52)]


def float_values(path: Path) -> tuple[float, float, float]:
    """(mixed-layer depth by a density step equal to 0.2 degC, temperature at 100 m, salinity at 10 m)."""
    from picopast.heatwave_depth import crossing, read_profile, rho0, value_at

    q = read_profile(path)
    p, t, s = (np.asarray(q[k], float) for k in ("p", "t", "s"))
    ok = np.isfinite(t) & np.isfinite(s)
    p, t, s = p[ok], t[ok], s[ok]
    if len(p) < 3:
        return np.nan, np.nan, np.nan
    t10, s10, r = value_at(p, t, 10.0), value_at(p, s, 10.0), rho0(s, t)
    step = float(rho0(np.array([s10]), np.array([t10 - 0.2]))[0] - rho0(np.array([s10]), np.array([t10]))[0])
    return crossing(p, r, value_at(p, r, 10.0) + step, below=False), value_at(p, t, 100.0), s10


def profiles(cfg: Config) -> pd.DataFrame:
    from picopast.heatwave_depth import load_index, paths

    where = paths(cfg)
    t = pd.read_parquet(where["out"] / "profiles.parquet")
    t = t[t["ok"]].merge(load_index(where["index"])[["file", "t", "latitude", "longitude"]], on="file")
    t = t[t["latitude"].between(0.07, 24.93) & t["longitude"].between(50.07, 99.93) & (t["t"] >= "2012-01-01")]
    t = t.drop_duplicates("file").sort_values("t").reset_index(drop=True)
    v = np.array([float_values(cfg.path("raw") / "argo" / f) for f in t["file"]])
    return t.assign(mld=v[:, 0], t100=v[:, 1], sss=v[:, 2])[["t", "latitude", "longitude", "mld", "t100", "sss"]]


def at_points(cfg: Config, item: str, var: str, d: pd.DataFrame) -> np.ndarray:
    """Field value on each profile's day and cell; multi-year where it exists, near-real-time after it ends."""
    out = np.full(len(d), np.nan)
    day = pd.DatetimeIndex(d["t"]).normalize()
    files = sorted((cfg.path("raw") / "copernicus" / item).glob("*.nc"), key=lambda f: _FILE.search(f.name).group(1) != "my")
    for f in files:
        _, a, b = _FILE.search(f.name).groups()
        k = np.flatnonzero((day >= a) & (day <= b) & ~np.isfinite(out))
        if not k.size:
            continue
        with xr.open_dataset(f) as ds:
            x = ds[var].isel(depth=0) if "depth" in ds[var].dims else ds[var]
            i = pd.DatetimeIndex(ds["time"].values).normalize().get_indexer(day[k])
            iy = np.rint((d["latitude"].to_numpy()[k] - 0.0625) / 0.125).astype(int)
            ix = np.rint((d["longitude"].to_numpy()[k] - 50.0625) / 0.125).astype(int)
            out[k] = np.where(i >= 0, x.values[np.maximum(i, 0), iy, ix], np.nan)
    return out


def agreement(field: np.ndarray, truth: np.ndarray) -> dict:
    ok = np.isfinite(field) & np.isfinite(truth)
    a, b = pd.Series(field[ok]), pd.Series(truth[ok])
    return {"n": int(ok.sum()), "float_median": float(b.median()), "field_median": float(a.median()),
            "bias": float((a - b).mean()), "typical_gap": float((a - b).abs().median()),
            "rank_correlation": float(a.corr(b, method="spearman"))}


def nitrate(cfg: Config) -> dict:
    """Monthly means of the analysis nitrate at its level near 92 m against WOA23 at the same depth."""
    files = sorted((cfg.path("raw") / "copernicus" / "anfc_no3").glob("*.nc"))
    parts = []
    for f in files:
        with xr.open_dataset(f) as ds:
            parts.append(ds["no3"].isel(depth=0).resample(time="MS").mean().load())
            depth = float(ds["depth"][0])
    m = xr.concat(parts, "time").groupby("time.month").mean("time")
    field, atlas, west = [], [], []
    for month in range(1, 13):
        f = cfg.path("raw") / "woa23_nitrate" / f"woa23_all_n{month:02d}_01.nc"
        if not f.exists():
            continue
        with xr.open_dataset(f, decode_times=False) as w:
            a = w["n_an"].isel(time=0).interp(depth=depth).sel(lat=slice(0, 25), lon=slice(50, 100)).load() * 1.025
        c = m.sel(month=month).interp(latitude=a["lat"].values, longitude=a["lon"].values)
        lon2 = np.broadcast_to(a["lon"].values, a.shape)
        field.append(c.values.ravel())
        atlas.append(a.values.ravel())
        west.append(lon2.ravel() < 77.5)
    x, y, w = (np.concatenate(v) for v in (field, atlas, west))
    ok = np.isfinite(x) & np.isfinite(y)
    out = {"depth_m": depth, "months": len(field), "n": int(ok.sum()), "r": float(np.corrcoef(x[ok], y[ok])[0, 1])}
    for name, side in (("Arabian Sea", w), ("Bay of Bengal", ~w)):
        k = ok & side
        out[name] = {"field_median": float(np.median(x[k])), "atlas_median": float(np.median(y[k]))}
    return out


def run(cfg: Config) -> dict:
    d = profiles(cfg)
    res = {"profiles": int(len(d)), "first": str(d["t"].min())[:10], "last": str(d["t"].max())[:10], "fields": {}}
    for k, (item, var, _, _) in VARS.items():
        x = at_points(cfg, item, var, d)
        res["fields"][k] = {"all": agreement(x, d[k].to_numpy())}
        for name, m in (("Arabian Sea", d["longitude"] < 77.5), ("Bay of Bengal", d["longitude"] >= 77.5),
                        ("near-real-time (from July 2025)", d["t"] >= "2025-07-01")):
            res["fields"][k][name] = agreement(x[m.to_numpy()], d.loc[m, k].to_numpy())
    res["nitrate"] = nitrate(cfg)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    return res


def report(res: dict) -> Path:
    from picopast.meta import PROJECT_TITLE

    def sign(v, d):
        return f"{v:+.{d}f}".replace("-", "−")

    L = ["# Copernicus Marine data: what we use and why", "", f"*{PROJECT_TITLE}*", "",
         f"Generated {date.today().isoformat()} by `picopast copernicus-check`. Download: `picopast fetch-copernicus` "
         "(needs the user's own free Copernicus Marine login).", "", "## In short", "",
         "- We use **ARMOR3D**, which is built from satellites and floats, for the water column: mixed-layer depth, "
         "temperature at 100 m and surface salinity, daily, 2012–2026.",
         "- It explains the results. No test or gate depends on it alone.",
         "- It takes in Argo floats, so agreeing with them shows it is usable here, not that it is independently right.", "",
         f"## ARMOR3D against {res['profiles']:,} Argo profiles in the study box", "",
         f"Profiles from {res['first']} to {res['last']}, the ones the project had already collected around storms. Same "
         "day, nearest 1/8° cell.", "",
         "| Field | Where | Profiles | Median, float | Median, ARMOR3D | Mean difference | Typical gap | Rank correlation |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for k, (_, _, name, unit) in VARS.items():
        nd = 1 if k == "mld" else 2
        for where, a in res["fields"][k].items():
            L.append(f"| {name} ({unit}) | {where} | {a['n']:,} | {a['float_median']:.{nd}f} | {a['field_median']:.{nd}f} | "
                     f"{sign(a['bias'], nd)} | {a['typical_gap']:.{nd}f} | {a['rank_correlation']:.2f} |")
    n = res["nitrate"]
    L += ["", "The float salinity is at 10 m, where profiles start; ARMOR3D's is at the surface.", "",
          "## Why not another product", "",
          "A one-off check on 27 December 2026 on about 60 profiles before storms (mixed-layer depth):", "",
          "| Product | Profiles | Mean difference (m) | Rank correlation |", "| --- | --- | --- | --- |"]
    L += [f"| {a} | {b} | {sign(c, 1)} | {r:.2f} |" for a, b, c, r in QUICK]
    L += ["", "## Nitrate: downloaded, not used in any test", "",
          f"- The analysis nitrate near {n['depth_m']:.0f} m (from November 2021) against the World Ocean Atlas 2023, "
          f"{n['months']} months: correlation {n['r']:.2f}.",
          f"- Medians, model against atlas (mmol/m³): Arabian Sea {n['Arabian Sea']['field_median']:.1f} and "
          f"{n['Arabian Sea']['atlas_median']:.1f}; Bay of Bengal {n['Bay of Bengal']['field_median']:.1f} and "
          f"{n['Bay of Bengal']['atlas_median']:.1f}.",
          "- The longer hindcast is not used. In the same one-off check its nitrate near 100 m was about half the atlas "
          "value or less, with no match in space (correlation −0.03).", "", "## Past forecasts are not kept", "",
          "Copernicus replaces each day's 10-day forecast with the next one, and the files carry no issue date. A fair "
          "test of a forecast driven by it needs each day's forecast saved as it is issued. We do that from late December "
          "2026 (`scripts/copernicus_archive.py`).", ""]
    REPORT.write_text("\n".join(L).rstrip() + "\n")
    return REPORT


def main() -> Path:
    return report(run(load_config()))
