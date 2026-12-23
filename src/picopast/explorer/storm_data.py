"""Data layer of the Storm Explorer (WP8): one folder per data set.

Files: ``points.parquet`` (one row per storm point: storm traits, heatwave flag, index values before and after,
regimes, recovery, held-out model prediction and SHAP), ``tracks.parquet`` (every fix of the included storms),
``fields.nc`` (anomaly maps of SST, chlorophyll-a, POC, PAR, Kd490 and the squeeze in a 12 x 12 degree window around
each storm's peak point, for the pre, post1 and post2 8-day periods) and ``meta.json`` (source, thresholds, tiers, model
gate). ``build`` makes it from the WP2-WP4 outputs; ``synthetic`` makes a small made-up set for the demo and tests.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

VARS = ("sst", "chl", "poc", "par", "kd", "Q")
VAR_LABELS = {"sst": "SST anomaly (°C)", "chl": "chlorophyll-a anomaly (log10)", "poc": "POC anomaly (log10)",
              "par": "PAR anomaly (log10)", "kd": "Kd490 anomaly (log10)", "Q": "squeeze Q (ln, Q10 = 2)"}
PHASES = ("pre", "post1", "post2")
HALF = 24                       # cells either side of the centre (0.25 degree): a 12 degree window
REGIMES = ("neutral", "supply-stressed", "demand-stressed", "squeezed")
TIERS = {"peuk": "relative index", "syn": "EXPLORATORY", "pro": "EXPLORATORY"}
GROUP_NAMES = {"peuk": "picoeukaryotes", "syn": "Synechococcus", "pro": "Prochlorococcus"}
POINT_COLS = ["sid", "name", "point", "time", "d0", "lat", "lon", "wind", "speed_kmh", "basin", "season", "heatwave",
              "E", "region", "regime_pre", "regime_post", "lnD_pre_q2", "lnS_pre_q2", "Q_pre_q2", "lnD_post_q2",
              "lnS_post_q2", "Q_post_q2", "dQ_q2", "dQ_q2_control", "d_peuk", "d_syn", "d_pro",
              "rec_peuk_nosst", "recpre_peuk_nosst", "rec_syn_nosst", "recpre_syn_nosst", "rec_pro_nosst",
              "recpre_pro_nosst"]


# ---------------------------------------------------------------- build from real outputs

def window(lat: np.ndarray, lon: np.ndarray, lat0: float, lon0: float):
    """Indices of the grid cell nearest to (lat0, lon0)."""
    iy = int(np.abs(lat - lat0).argmin())
    ix = int(np.abs(lon - lon0).argmin())
    return iy, ix


def crop(field: np.ndarray, iy: int, ix: int, half: int = HALF) -> np.ndarray:
    """(2 half + 1) square crop with NaN padding outside the field."""
    n = 2 * half + 1
    out = np.full((n, n), np.nan, np.float32)
    y0, x0 = iy - half, ix - half
    ys, xs = slice(max(y0, 0), min(y0 + n, field.shape[0])), slice(max(x0, 0), min(x0 + n, field.shape[1]))
    out[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0] = field[ys, xs]
    return out


def build(out_dir: Path, q10: float = 2.0) -> Path:
    from picopast import stress, stress_storms
    from picopast.config import load_config
    from picopast.stress_model import features

    cfg = load_config()
    interim = stress.OUT
    pts = pd.read_parquet(interim / "points.parquet")
    keep = [c for c in POINT_COLS if c in pts.columns]
    table = pts[keep].copy()
    rec = stress_storms.recovery(pts)
    pred_path = interim / "loso_predictions.parquet"
    if pred_path.exists():
        table = table.merge(pd.read_parquet(pred_path), on=["sid", "point"], how="left")
    table["recovery_days"] = np.nan
    if len(rec):
        # days to recovery for relieved points; censored values (not recovered in the window) stay missing
        got = rec[rec["event"]].set_index("point")["days"]
        table["recovery_days"] = table["point"].map(got)
    cube = stress.build_cube(cfg)
    anom = stress.anomalies(cube)
    starts = pd.DatetimeIndex(cube["start"].values)
    ends = pd.DatetimeIndex(cube["end"].values)
    lat, lon = cube["lat"].values, cube["lon"].values
    peaks = table.sort_values("wind", ascending=False).drop_duplicates("sid").sort_values("d0")
    n = 2 * HALF + 1
    arr = np.full((len(peaks), len(PHASES), len(VARS), n, n), np.nan, np.float32)
    period_start = np.full((len(peaks), len(PHASES)), np.datetime64("NaT"), "datetime64[ns]")
    lat0, lon0 = np.zeros(len(peaks)), np.zeros(len(peaks))
    for i, p in enumerate(peaks.itertuples()):
        k_pre, posts = stress_storms.windows(starts, ends, pd.Timestamp(p.d0))
        ks = [k_pre] + posts[:2]
        iy, ix = window(lat, lon, p.lat, p.lon)
        lat0[i], lon0[i] = lat[iy], lon[ix]
        for j, k in enumerate(ks):
            if k < 0:
                continue
            period_start[i, j] = starts[k]
            a = {v: anom[v].values[k] for v in ("sst", "chl", "poc", "par", "kd")}
            a["Q"] = stress.squeeze(a["sst"], a["chl"], a["poc"], q10)
            for m, v in enumerate(VARS):
                arr[i, j, m] = crop(a[v], iy, ix)
    ds = xr.Dataset({"anomaly": (("storm", "phase", "var", "y", "x"), arr),
                     "period_start": (("storm", "phase"), period_start),
                     "lat0": ("storm", lat0), "lon0": ("storm", lon0)},
                    coords={"storm": peaks["sid"].to_numpy(), "phase": list(PHASES), "var": list(VARS),
                            "y": np.arange(-HALF, HALF + 1) * 0.25, "x": np.arange(-HALF, HALF + 1) * 0.25})
    ds.attrs["source"] = "PicoPast WP2-WP4 outputs (VIIRS SNPP, OISST; anomalies vs 2012-2019)"
    out_dir.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out_dir / "fields.nc", encoding={"anomaly": {"zlib": True, "complevel": 4}})
    table.to_parquet(out_dir / "points.parquet", index=False)
    st = pd.read_parquet(cfg.path("interim") / "storms" / "storm_table.parquet")
    st[st["sid"].isin(table["sid"])][["sid", "time", "lat", "lon", "wind"]].to_parquet(out_dir / "tracks.parquet",
                                                                                       index=False)
    idx = json.loads((interim / "index_results.json").read_text())
    model_path = interim / "model_results.json"
    model = json.loads(model_path.read_text()) if model_path.exists() else {}
    meta = {"source": "real", "thresholds": idx["thresholds"]["90/20"], "tiers": TIERS, "features": features(),
            "gate": model.get("primary", {}).get("gate", {}), "q10": q10}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return out_dir


# ---------------------------------------------------------------- synthetic fixture

def synthetic(out_dir: Path, seed: int = 0) -> Path:
    """Three made-up storms with smooth random fields. For the demo and tests only; never a result."""
    from picopast.stress_model import features

    rng = np.random.default_rng(seed)
    storms = [("SYN01", "ALPHA", "2021-05-14", 15.0, 88.0, 1.0), ("SYN02", "BETA", "2022-11-02", 12.0, 66.0, 0.0),
              ("SYN03", "GAMMA", "2023-10-20", 17.0, 70.0, 0.0)]
    rows, tracks = [], []
    feats = features()
    for sid, name, day, la, lo, hw in storms:
        d0 = pd.Timestamp(day)
        for k in range(4):
            t = d0 + pd.Timedelta(hours=6 * k)
            lat, lon = la + 0.4 * k, lo - 0.3 * k
            wind = 50 + 15 * k
            qpre = rng.normal(0.4 if hw else 0.0, 0.1)
            r = {"sid": sid, "name": name, "point": len(rows), "time": t, "d0": t, "lat": lat, "lon": lon,
                 "wind": float(wind), "speed_kmh": float(rng.uniform(8, 20)),
                 "basin": "Bay of Bengal" if lo > 77.5 else "Arabian Sea", "season": "post-monsoon",
                 "heatwave": hw, "E": 0.7 if hw else 0.02, "region": "rest of box",
                 "regime_pre": 2 if hw else 0, "regime_post": 0,
                 "lnD_pre_q2": 0.12 if hw else 0.0, "lnS_pre_q2": -0.2 if hw else 0.0, "Q_pre_q2": qpre,
                 "lnD_post_q2": -0.05, "lnS_post_q2": 0.1, "Q_post_q2": qpre - 0.3,
                 "dQ_q2": -0.3, "dQ_q2_control": 0.0, "d_peuk": 0.15, "d_syn": 0.1, "d_pro": -0.1,
                 "pred_lgbm": qpre - 0.25, "pred_ridge": qpre - 0.2, "recovery_days": 24.0}
            for f in feats:
                r[f"shap_{f}"] = float(rng.normal(0, 0.05))
            rows.append(r)
            tracks.append({"sid": sid, "time": t, "lat": lat, "lon": lon, "wind": float(wind)})
    n = 2 * HALF + 1
    yy, xx = np.meshgrid(np.arange(n) - HALF, np.arange(n) - HALF, indexing="ij")
    arr = np.zeros((len(storms), len(PHASES), len(VARS), n, n), np.float32)
    for i in range(len(storms)):
        for j in range(len(PHASES)):
            wake = np.exp(-(yy ** 2 + xx ** 2) / 60.0) * (0 if j == 0 else 1)
            arr[i, j, 0] = 0.5 - 1.5 * wake + rng.normal(0, 0.1, (n, n))            # SST cools in the wake
            arr[i, j, 1] = 0.3 * wake + rng.normal(0, 0.05, (n, n))                 # chl rises
            arr[i, j, 2] = 0.2 * wake + rng.normal(0, 0.05, (n, n))                 # POC rises
            arr[i, j, 3] = -0.05 * wake + rng.normal(0, 0.02, (n, n))
            arr[i, j, 4] = 0.1 * wake + rng.normal(0, 0.02, (n, n))
            arr[i, j, 5] = arr[i, j, 0] / 10 * np.log(2) - np.log(10) * (arr[i, j, 1] + arr[i, j, 2]) / 2
    period = np.array([[np.datetime64(pd.Timestamp(s[2]) + pd.Timedelta(days=d), "ns") for d in (-9, 3, 11)]
                       for s in storms])
    ds = xr.Dataset({"anomaly": (("storm", "phase", "var", "y", "x"), arr),
                     "period_start": (("storm", "phase"), period),
                     "lat0": ("storm", np.array([s[3] for s in storms])),
                     "lon0": ("storm", np.array([s[4] for s in storms]))},
                    coords={"storm": [s[0] for s in storms], "phase": list(PHASES), "var": list(VARS),
                            "y": np.arange(-HALF, HALF + 1) * 0.25, "x": np.arange(-HALF, HALF + 1) * 0.25})
    ds.attrs["source"] = "SYNTHETIC made-up data for the demo and tests; not PicoPast results"
    out_dir.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(out_dir / "fields.nc")
    pd.DataFrame(rows).to_parquet(out_dir / "points.parquet", index=False)
    pd.DataFrame(tracks).to_parquet(out_dir / "tracks.parquet", index=False)
    meta = {"source": "SYNTHETIC", "tiers": TIERS, "features": feats, "q10": 2.0,
            "thresholds": {r: [1.0, -0.1] for r in ("Bay of Bengal", "central/eastern Arabian Sea", "rest of box")},
            "gate": {"passes": None, "conditions": {}}}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
    return out_dir


# ---------------------------------------------------------------- access

class StormData:
    def __init__(self, path: Path):
        path = Path(path)
        self.points = pd.read_parquet(path / "points.parquet")
        self.tracks = pd.read_parquet(path / "tracks.parquet")
        self.fields = xr.open_dataset(path / "fields.nc").load()
        self.meta = json.loads((path / "meta.json").read_text())
        self.synthetic = self.meta.get("source") == "SYNTHETIC"

    def storm_list(self) -> pd.DataFrame:
        """One row per storm: sid, name, start date, peak wind, any heatwave point, points with a complete change."""
        g = self.points.groupby("sid")
        out = pd.DataFrame({"name": g["name"].first(), "d0": g["d0"].min(), "wind": g["wind"].max(),
                            "heatwave": g["heatwave"].max(), "points": g.size(),
                            "with_dQ": g["dQ_q2"].count()}).reset_index()
        out = out[out["sid"].isin(self.fields["storm"].values)]
        return out.sort_values("d0", ascending=False).reset_index(drop=True)

    def track(self, sid: str) -> pd.DataFrame:
        return self.tracks[self.tracks["sid"] == sid].sort_values("time")

    def storm_points(self, sid: str) -> pd.DataFrame:
        return self.points[self.points["sid"] == sid].sort_values("time")

    def field(self, sid: str, phase: str, var: str) -> xr.DataArray:
        """Anomaly map in absolute lat/lon for one storm, phase and variable."""
        a = self.fields["anomaly"].sel(storm=sid, phase=phase, var=var)
        la, lo = float(self.fields["lat0"].sel(storm=sid)), float(self.fields["lon0"].sel(storm=sid))
        return a.assign_coords(lat=("y", la + a["y"].values), lon=("x", lo + a["x"].values)).swap_dims(
            {"y": "lat", "x": "lon"})

    def period(self, sid: str, phase: str):
        v = self.fields["period_start"].sel(storm=sid, phase=phase).values
        return None if pd.isna(v) else pd.Timestamp(v)

    def summary(self, sid: str) -> dict:
        p = self.storm_points(sid)
        hw = p["heatwave"]
        return {"name": p["name"].iloc[0], "first": pd.Timestamp(p["time"].min()), "points": int(len(p)),
                "peak_wind": float(p["wind"].max()), "mean_speed": float(p["speed_kmh"].mean()),
                "heatwave_points": int((hw == 1).sum()), "normal_points": int((hw == 0).sum()),
                "mean_dQ": float(p["dQ_q2"].mean()) if p["dQ_q2"].notna().any() else np.nan,
                "recovery_days": float(np.nanmedian(p["recovery_days"])) if "recovery_days" in p and
                p["recovery_days"].notna().any() else np.nan}

    def thresholds_ln(self, region: str) -> tuple[float, float]:
        """Primary regime thresholds of a region on the (ln D, ln S) axes."""
        td, ts = self.meta["thresholds"].get(region, [np.nan, np.nan])
        return td / 10 * np.log(self.meta.get("q10", 2.0)), np.log(10) * ts

    def shap(self, point: int) -> pd.Series:
        row = self.points[self.points["point"] == point]
        cols = [c for c in self.points.columns if c.startswith("shap_")]
        if row.empty or not cols:
            return pd.Series(dtype=float)
        s = row[cols].iloc[0].astype(float).rename(lambda c: c[5:])
        return s.reindex(s.abs().sort_values(ascending=False).index)

    def group_changes(self, sid: str) -> pd.DataFrame:
        p = self.storm_points(sid)
        rows = []
        for g in ("peuk", "syn", "pro"):
            viirs = (p.get(f"rec_{g}_nosst") - p.get(f"recpre_{g}_nosst")) if f"rec_{g}_nosst" in p else None
            rows.append({"group": GROUP_NAMES[g], "tier": TIERS[g],
                         "VIIRS record change (log10)": float(np.nanmean(viirs)) if viirs is not None and
                         np.isfinite(viirs).any() else np.nan,
                         "PACE MOANA change (log10)": float(np.nanmean(p[f"d_{g}"])) if f"d_{g}" in p and
                         p[f"d_{g}"].notna().any() else np.nan})
        return pd.DataFrame(rows)
