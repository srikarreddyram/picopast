"""WP2: the Indian Ocean ecosystem energy stress index ("hypothesised ecosystem energy stress").

Rules: ``docs/stress_index_preregistration.md`` (committed 2026-12-22 before any value here was computed).

Demand ln D = (SST' / 10) ln Q10; supply ln S = ln 10 * mean(chl', POC'); squeeze Q = ln D - ln S. Anomalies are
against a 2012-2019 (baseline-only) 8-day slot climatology on the 0.25 degree OISST grid. Regimes come from
per-region baseline percentiles of 150 km disc-mean anomalies. No fauna data are used or implied.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import storms
from picopast.config import Config, load_config

BASELINE = ("2012-01-01", "2019-12-31")
END = "2026-09-29"
Q10S = (2.0, 3.0)
BLOCK = 6                     # 4 km pixels per 0.25 degree cell side
MIN_SHARE = 0.2               # valid share for a cell and for a disc
MIN_CLIM = 6                  # baseline values needed for a climatology slot
R_KM = 150.0
PRIMARY = (90, 20)
SENSITIVITY = [(80, 20), (95, 20), (90, 10), (90, 30)]
LOG_VARS = {"chl": ("viirs_snpp_chl", "CHL.chlor_a", "chlor_a"),
            "poc": ("viirs_snpp_poc", "POC.poc", "poc"),
            "kd": ("viirs_snpp_kd", "KD.Kd_490", "Kd_490"),
            "par": ("viirs_snpp_par", "PAR.par", "par")}
REGIMES = ("neutral", "supply-stressed", "demand-stressed", "squeezed")
OUT = Path("data/interim/stress")


def regions(cfg: Config) -> dict:
    r = cfg["regions"]
    return {"Bay of Bengal": r["bay_of_bengal"], "central/eastern Arabian Sea": r["arabian_sea_central_east"]}


def region_of(lat, lon, cfg: Config) -> np.ndarray:
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    out = np.full(lat.shape, "rest of box", dtype=object)
    for name, b in regions(cfg).items():
        inside = (lat >= b["lat_min"]) & (lat <= b["lat_max"]) & (lon >= b["lon_min"]) & (lon <= b["lon_max"])
        out[inside] = name
    return out


# ---------------------------------------------------------------- cube

def coarsen(x: np.ndarray, block: int = BLOCK, min_share: float = MIN_SHARE) -> np.ndarray:
    """Mean of finite values over block x block tiles; NaN where fewer than min_share of the tile is finite."""
    ny, nx = x.shape[0] // block, x.shape[1] // block
    t = x[:ny * block, :nx * block].reshape(ny, block, nx, block)
    ok = np.isfinite(t)
    n = ok.sum(axis=(1, 3))
    s = np.where(ok, t, 0.0).sum(axis=(1, 3))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n >= min_share * block * block, s / np.maximum(n, 1), np.nan)


def periods(cfg: Config) -> pd.DataFrame:
    p = storms.chl_periods(cfg, "viirs_snpp_chl")
    return p[p["start"] <= pd.Timestamp(END)].reset_index(drop=True)


def _file(cfg: Config, var: str, start: pd.Timestamp, end: pd.Timestamp) -> Path:
    product, tag, _ = LOG_VARS[var]
    return (cfg.path("raw") / product /
            f"SNPP_VIIRS.{start:%Y%m%d}_{end:%Y%m%d}.L3m.8D.{tag}.4km.box.nc")


def missing_files(cfg: Config, per: pd.DataFrame) -> dict:
    return {v: int(sum(not _file(cfg, v, p.start, p.end).exists() for p in per.itertuples())) for v in LOG_VARS}


def build_cube(cfg: Config, refresh: bool = False) -> xr.Dataset:
    """(period, lat, lon) on the 0.25 degree OISST grid: SST (8-day mean, deg C) and log10 chl, POC, Kd490, PAR."""
    out = OUT / "cube.nc"
    if out.exists() and not refresh:
        return xr.open_dataset(out).load()
    from picopast.route_d import box_fields

    per = periods(cfg)
    missing = missing_files(cfg, per)
    if any(missing.values()):
        raise RuntimeError(f"input files missing (download first): {missing}")
    offshore = box_fields(cfg)["offshore"]
    oisst = xr.open_dataset(cfg.path("interim") / "storms" / "oisst_daily_mhw.nc")["sst"]
    olat, olon = oisst["lat"].values, oisst["lon"].values
    arrays = {v: np.full((len(per), olat.size, olon.size), np.nan, np.float32) for v in ["sst", *LOG_VARS]}
    for k, p in enumerate(per.itertuples()):
        arrays["sst"][k] = oisst.sel(time=slice(p.start, p.end)).mean("time").values
        for v, (_, _, name) in LOG_VARS.items():
            f = _file(cfg, v, p.start, p.end)
            if not f.exists():
                continue
            with xr.open_dataset(f) as ds:
                x = ds[name].values.astype(np.float64)
            with np.errstate(divide="ignore", invalid="ignore"):
                x = np.where((x > 0) & offshore, np.log10(x), np.nan)
            arrays[v][k] = coarsen(x)[::-1]          # 4 km grid runs north to south; OISST south to north
    ds = xr.Dataset({v: (("period", "lat", "lon"), a) for v, a in arrays.items()},
                    coords={"start": ("period", per["start"].values), "end": ("period", per["end"].values),
                            "lat": olat, "lon": olon})
    ds.attrs["note"] = "SST deg C (OISST 8-day mean); chl, poc, kd, par are log10 of VIIRS SNPP 8-day L3m"
    OUT.mkdir(parents=True, exist_ok=True)
    enc = {v: {"zlib": True, "complevel": 4} for v in arrays}
    ds.to_netcdf(out, encoding=enc)
    return ds


def slots(starts) -> np.ndarray:
    return np.array([storms.slot(pd.Timestamp(s)) for s in pd.DatetimeIndex(starts)])


def baseline_mask(starts) -> np.ndarray:
    s = pd.DatetimeIndex(starts)
    return np.asarray((s >= pd.Timestamp(BASELINE[0])) & (s <= pd.Timestamp(BASELINE[1])))


def climatology(x: np.ndarray, slot: np.ndarray, base: np.ndarray, min_n: int = MIN_CLIM) -> np.ndarray:
    """(46, ...) mean over baseline periods in slots s-1, s, s+1 (circular); NaN with fewer than min_n values."""
    out = np.full((46,) + x.shape[1:], np.nan, np.float32)
    for s in range(46):
        near = np.isin(slot, [(s - 1) % 46, s, (s + 1) % 46]) & base
        v = x[near]
        n = np.isfinite(v).sum(axis=0)
        with np.errstate(invalid="ignore"):
            m = np.nanmean(v, axis=0) if v.shape[0] else np.full(x.shape[1:], np.nan)
        out[s] = np.where(n >= min_n, m, np.nan)
    return out


def anomalies(cube: xr.Dataset) -> xr.Dataset:
    """Anomalies against the baseline-only slot climatology, for every variable in the cube."""
    sl, base = slots(cube["start"].values), baseline_mask(cube["start"].values)
    out = {}
    for v in cube.data_vars:
        x = cube[v].values
        clim = climatology(x, sl, base)
        out[v] = (("period", "lat", "lon"), (x - clim[sl]).astype(np.float32))
    return xr.Dataset(out, coords=cube.coords)


# ---------------------------------------------------------------- index

def ln_demand(sst_anom, q10: float):
    return np.asarray(sst_anom) / 10.0 * np.log(q10)


def ln_supply(chl_anom, poc_anom):
    """ln S from log10 anomalies; NaN unless both are valid."""
    return np.log(10.0) * (np.asarray(chl_anom) + np.asarray(poc_anom)) / 2.0


def squeeze(sst_anom, chl_anom, poc_anom, q10: float):
    return ln_demand(sst_anom, q10) - ln_supply(chl_anom, poc_anom)


def supply_anom(chl_anom, poc_anom):
    """S' in log10 units (the regime axis): mean of chl' and POC'."""
    return (np.asarray(chl_anom) + np.asarray(poc_anom)) / 2.0


def classify(sst_anom, s_anom, t_demand, t_supply) -> np.ndarray:
    """Regime codes 0..3 (REGIMES order); -1 where an input is missing."""
    sst_anom, s_anom = np.asarray(sst_anom, float), np.asarray(s_anom, float)
    hi = sst_anom > t_demand
    lo = s_anom < t_supply
    code = hi.astype(int) * 2 + lo.astype(int)
    return np.where(np.isfinite(sst_anom) & np.isfinite(s_anom) & np.isfinite(t_demand) & np.isfinite(t_supply),
                    code, -1)


# ---------------------------------------------------------------- discs

def ocean_cells(cube: xr.Dataset) -> np.ndarray:
    return np.isfinite(cube["chl"].values).any(axis=0)


def disc_index(lat, lon, centres_lat, centres_lon, ocean: np.ndarray, r_km: float = R_KM) -> list[np.ndarray]:
    nx = len(lon)
    out = []
    for la, lo in zip(centres_lat, centres_lon):
        iy, ix = storms.disc(lat, lon, la, lo, r_km, ocean)
        out.append((iy * nx + ix).astype(np.int64))
    return out


def disc_means(field: np.ndarray, idx: list[np.ndarray], min_share: float = MIN_SHARE) -> np.ndarray:
    """(period, centre) disc means of a (period, lat, lon) field; NaN below min_share valid cells."""
    flat = field.reshape(field.shape[0], -1)
    out = np.full((field.shape[0], len(idx)), np.nan, np.float32)
    for j, ii in enumerate(idx):
        if not ii.size:
            continue
        v = flat[:, ii]
        ok = np.isfinite(v)
        n = ok.sum(axis=1)
        with np.errstate(invalid="ignore"):
            m = np.where(ok, v, 0).sum(axis=1) / np.maximum(n, 1)
        out[:, j] = np.where(n >= min_share * ii.size, m, np.nan)
    return out


def reference_centres(cfg: Config) -> pd.DataFrame:
    la, lo = np.meshgrid(np.arange(0.5, 25.0, 1.0), np.arange(50.5, 100.0, 1.0), indexing="ij")
    d = pd.DataFrame({"lat": la.ravel(), "lon": lo.ravel()})
    d["region"] = region_of(d["lat"], d["lon"], cfg)
    return d


def thresholds(ref: dict, base: np.ndarray, region: np.ndarray, settings) -> dict:
    """{(p_d, p_s): {region: (t_demand, t_supply)}} from baseline reference disc values."""
    out = {}
    for pd_, ps in settings:
        out[(pd_, ps)] = {}
        for r in np.unique(region):
            cols = region == r
            sst = ref["sst"][base][:, cols].ravel()
            s = ref["s"][base][:, cols].ravel()
            out[(pd_, ps)][r] = (float(np.nanpercentile(sst, pd_)), float(np.nanpercentile(s, ps)))
    return out


# ---------------------------------------------------------------- run

def redundancy(anom: xr.Dataset, base: np.ndarray) -> dict:
    names = ["sst", "chl", "poc", "kd", "par"]
    X = np.column_stack([anom[v].values[base].ravel() for v in names])
    X = X[np.isfinite(X).all(axis=1)]
    if len(X) < 10:
        return {"rows": int(len(X))}
    r = np.corrcoef(X, rowvar=False)
    Z = (X - X.mean(0)) / X.std(0)
    w, v = np.linalg.eigh(np.cov(Z, rowvar=False))
    order = np.argsort(w)[::-1]
    return {"rows": int(len(X)), "names": names, "corr": r.round(3).tolist(),
            "pca_explained": (w[order] / w.sum()).round(3).tolist(),
            "pca_loadings_pc1": dict(zip(names, v[:, order[0]].round(3).tolist())),
            "pca_loadings_pc2": dict(zip(names, v[:, order[1]].round(3).tolist())),
            "kd_redundant": bool(abs(r[0 + 3, 1]) > 0.8)}


def run(cfg: Config | None = None, refresh: bool = False) -> dict:
    cfg = cfg or load_config()
    cube = build_cube(cfg, refresh)
    anom = anomalies(cube)
    starts = cube["start"].values
    base = baseline_mask(starts)
    test = ~base
    sl = slots(starts)
    lat, lon = cube["lat"].values, cube["lon"].values
    ocean = ocean_cells(cube)
    centres = reference_centres(cfg)
    idx = disc_index(lat, lon, centres["lat"], centres["lon"], ocean)
    ref = {v: disc_means(anom[v].values, idx) for v in ("sst", "chl", "poc", "kd", "par")}
    ref["s"] = supply_anom(ref["chl"], ref["poc"])
    region = centres["region"].to_numpy()
    th = thresholds(ref, base, region, [PRIMARY] + SENSITIVITY)
    res: dict = {"periods": int(len(starts)), "baseline_periods": int(base.sum()), "test_periods": int(test.sum()),
                 "coverage": {v: float(np.isfinite(cube[v].values[:, ocean]).mean()) for v in cube.data_vars},
                 "redundancy": redundancy(anom, base),
                 "thresholds": {f"{k[0]}/{k[1]}": v for k, v in th.items()}}
    # regime frequencies (reference discs), baseline and test, per setting and region
    freq = {}
    for key, per_region in th.items():
        td = np.array([per_region[r][0] for r in region])
        ts = np.array([per_region[r][1] for r in region])
        code = classify(ref["sst"], ref["s"], td[None, :], ts[None, :])
        f = {}
        for r in list(np.unique(region)) + ["all"]:
            cols = np.ones(region.size, bool) if r == "all" else region == r
            for name, rows in (("baseline", base), ("test", test)):
                c = code[rows][:, cols]
                valid = c >= 0
                f[f"{r} | {name}"] = {REGIMES[i]: float((c == i).sum() / max(valid.sum(), 1)) for i in range(4)}
        freq[f"{key[0]}/{key[1]}"] = f
        if key == PRIMARY:
            primary_code = code
    res["regime_frequency"] = freq
    # seasonal cycles per region (Q10 = 2), baseline and test
    cyc = {}
    for r in regions(cfg):
        cols = region == r
        for name, rows in (("baseline", base), ("test", test)):
            ld = ln_demand(ref["sst"][:, cols], 2.0)
            ls = np.log(10.0) * ref["s"][:, cols]
            q = ld - ls
            tab = {}
            for s in range(46):
                m = rows & (sl == s)
                tab[s] = [float(np.nanmean(a[m])) if np.isfinite(a[m]).any() else None for a in (ld, ls, q)]
            cyc[f"{r} | {name}"] = tab
    res["seasonal_cycle"] = cyc
    # maps (1 degree reference discs): mean Q (Q10 = 2) and squeezed frequency, baseline and test
    q2 = ln_demand(ref["sst"], 2.0) - np.log(10.0) * ref["s"]
    maps = xr.Dataset(
        {"q_mean_baseline": (("lat", "lon"), np.nanmean(np.where(base[:, None], q2, np.nan), 0).reshape(25, 50)),
         "q_mean_test": (("lat", "lon"), np.nanmean(np.where(test[:, None], q2, np.nan), 0).reshape(25, 50)),
         "squeezed_baseline": (("lat", "lon"), _share(primary_code, base, 3).reshape(25, 50)),
         "squeezed_test": (("lat", "lon"), _share(primary_code, test, 3).reshape(25, 50)),
         "demand_baseline": (("lat", "lon"), _share(primary_code, base, 2).reshape(25, 50)),
         "demand_test": (("lat", "lon"), _share(primary_code, test, 2).reshape(25, 50))},
        coords={"lat": np.arange(0.5, 25.0, 1.0), "lon": np.arange(50.5, 100.0, 1.0)})
    maps.to_netcdf(OUT / "maps.nc")
    (OUT / "index_results.json").write_text(json.dumps(res, indent=2, default=float))
    return res


def _share(code: np.ndarray, rows: np.ndarray, which: int) -> np.ndarray:
    c = code[rows]
    valid = (c >= 0).sum(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(valid > 0, (c == which).sum(axis=0) / np.maximum(valid, 1), np.nan)


# ---------------------------------------------------------------- report

def figures(res: dict, out: Path = Path("docs/reports/figures")) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "Times New Roman", "text.color": "black", "axes.labelcolor": "black",
                         "xtick.color": "black", "ytick.color": "black"})
    out.mkdir(parents=True, exist_ok=True)
    maps = xr.open_dataset(OUT / "maps.nc")
    paths = []
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), constrained_layout=True)
    for ax, (v, title, cmap) in zip(axes.ravel(), [
            ("q_mean_baseline", "Mean squeeze Q, 2012-2019 (Q10 = 2)", "RdBu_r"),
            ("q_mean_test", "Mean squeeze Q, 2020-2026 (Q10 = 2)", "RdBu_r"),
            ("squeezed_baseline", "Share of periods squeezed, 2012-2019", "Greys"),
            ("squeezed_test", "Share of periods squeezed, 2020-2026", "Greys")]):
        a = maps[v]
        lim = float(np.nanmax(np.abs(maps[["q_mean_baseline", "q_mean_test"]].to_array().values)))
        kw = {"vmin": -lim, "vmax": lim} if v.startswith("q_") else {"vmin": 0,
                                                                     "vmax": float(np.nanmax(
                                                                         maps[["squeezed_baseline",
                                                                               "squeezed_test"]].to_array().values))}
        im = ax.pcolormesh(a["lon"], a["lat"], a.values, cmap=cmap, shading="auto", **kw)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Longitude (°E)")
        ax.set_ylabel("Latitude (°N)")
        fig.colorbar(im, ax=ax, shrink=0.85)
    p = out / "stress_index_maps.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    paths.append(p)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True, sharey=True)
    for ax, r in zip(axes, ("Bay of Bengal", "central/eastern Arabian Sea")):
        for name, ls in (("baseline", "-"), ("test", "--")):
            tab = res["seasonal_cycle"][f"{r} | {name}"]
            x = np.array(sorted(int(k) for k in tab)) * 8 + 4
            for j, (lab, col) in enumerate((("ln D (demand)", "0.6"), ("ln S (supply)", "0.35"),
                                            ("Q (squeeze)", "black"))):
                y = [tab[k][j] if tab[k][j] is not None else np.nan for k in sorted(tab, key=int)]
                ax.plot(x, y, ls, color=col, lw=1.5, label=f"{lab}, {'2012-2019' if name == 'baseline' else '2020-2026'}")
        ax.axhline(0, color="0.8", lw=0.8)
        ax.set_title(r, fontsize=10)
        ax.set_xlabel("Day of year")
    axes[0].set_ylabel("Anomaly (natural log units)")
    axes[1].legend(fontsize=7, frameon=False, loc="upper right")
    p = out / "stress_index_seasonal.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    paths.append(p)
    return paths


def report(res: dict, path: Path = Path("docs/reports/stress_index.md")) -> Path:
    from picopast.meta import PROJECT_TITLE

    figures(res)
    red = res["redundancy"]
    lines = ["# Ecosystem energy stress index (WP2)", "",
             f"*{PROJECT_TITLE}*", "",
             f"Generated {date.today().isoformat()} by `picopast stress-index`. Rules: "
             "`docs/stress_index_preregistration.md` (committed before any value here was computed).", "",
             "**What this is.** Hypothesised ecosystem energy stress: demand (SST through the Q10 rule) against supply "
             "(chlorophyll-a and POC), each against its own 2012-2019 seasonal climatology. No fauna data are used; "
             "nothing here measures an effect on animals.", "",
             "**Circularity.** Heatwaves are defined from SST and demand is built from SST, so demand is high in "
             "heatwaves by construction. Supply and the net change are the informative parts.", "",
             "## Data", "",
             f"- {res['periods']} VIIRS SNPP 8-day periods (2012-01 to 2026-09): {res['baseline_periods']} baseline "
             f"(2012-2019, every climatology and threshold), {res['test_periods']} test (2020-2026).",
             "- Valid share of ocean cell-periods (0.25°): " +
             ", ".join(f"{k} {100 * v:.0f}%" for k, v in res["coverage"].items()) + ".", "",
             "## Redundancy (baseline cell-periods)", ""]
    if "corr" in red:
        names = red["names"]
        lines += ["| | " + " | ".join(names) + " |", "| --- " * (len(names) + 1) + "|"]
        for n, row in zip(names, red["corr"]):
            lines.append(f"| {n} | " + " | ".join(f"{x:+.2f}" for x in row) + " |")
        lines += ["", f"- Rows with all five valid: {red['rows']:,}.",
                  "- PCA explained variance: " + ", ".join(f"{100 * x:.0f}%" for x in red["pca_explained"]) + ".",
                  "- PC1 loadings: " + ", ".join(f"{k} {v:+.2f}" for k, v in red["pca_loadings_pc1"].items()) + ".",
                  f"- Pre-registered rule: Kd490 is redundant with chlorophyll if |r| > 0.8: "
                  f"**{'redundant' if red['kd_redundant'] else 'not redundant'}** "
                  f"(r = {red['corr'][3][1]:+.2f}). Supply uses chl and POC only, as fixed in advance.",
                  f"- chl and POC: r = {red['corr'][1][2]:+.2f}. Supply is their mean, so they are not counted twice."]
    lines += ["", "## Thresholds (baseline 150 km reference discs, per region)", "",
              "| setting (P_d / P_s) | region | SST' above (°C) | S' below (log10) |", "| --- | --- | --- | --- |"]
    for k, per in res["thresholds"].items():
        for r, (td, ts) in per.items():
            lines.append(f"| {k}{' (primary)' if k == '90/20' else ''} | {r} | {td:+.2f} | {ts:+.3f} |")
    lines += ["", "## Regime frequencies (reference discs)", "",
              "| setting | region | period | neutral | supply-stressed | demand-stressed | squeezed |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for k, f in res["regime_frequency"].items():
        for rp, v in f.items():
            if k != "90/20" and not rp.startswith("all"):
                continue
            lines.append(f"| {k} | {rp} | " + " | ".join(f"{100 * v[g]:.1f}%" for g in REGIMES) + " |")
    lines += ["", "Baseline frequencies follow from the percentile rule (about 10% demand-high, 20% supply-low); the "
              "test-period rows show how often the same thresholds are crossed after 2019. That rise is descriptive and "
              "mixes the warming trend (demand) with any drift in VIIRS SNPP chlorophyll-a and POC (supply); sensor "
              "drift was found earlier in the SNPP cyanobacteria records, so it cannot be ruled out here. The storm "
              "tests do not depend on it: they compare each storm with controls from the same calendar periods.", "",
              "## Maps and seasonal cycle", "",
              "![maps](figures/stress_index_maps.png)", "",
              "![seasonal cycle](figures/stress_index_seasonal.png)", "",
              "Seasonal cycles are of anomalies, so a flat line near zero is expected in the baseline years; the test "
              "years show departures from 2012-2019."]
    path.write_text("\n".join(lines) + "\n")
    return path


def main(refresh: bool = False) -> Path:
    return report(run(refresh=refresh))
