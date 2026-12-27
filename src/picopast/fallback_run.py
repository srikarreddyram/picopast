"""Run the pre-registered fallback checks A (pigment proxy), B (phycoerythrin, exploratory) and C (climatology).

Inputs: SeaBASS HPLC and flow-through (CLS) files in ``data/insitu/seabass/``
and daily MOANA maps from ``picopast moana-run``. Output: a Markdown report
in ``docs/reports/`` and the matchup tables in ``data/interim/``.

The rules (matchup, masks, metrics, verdicts) are those of
``docs/trust_gate_preregistration.md``; nothing here may change them.
"""

from __future__ import annotations

import glob
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import spearmanr

from picopast.config import Config
from picopast.fallback import pigment_proxy_verdict, spearman_bootstrap
from picopast.grid import coast_mask, nearest_to_grid
from picopast.insitu.pigments import load_hplc, station_days
from picopast.insitu.seabass import read_sb
from picopast.matchup import match

SENSITIVITY = [(1, 1), (3, 5), (5, 13)]  # (window_px, min_valid_px): pixel, rule, wider


def _moana_days(cfg: Config, mapping: str, days: pd.DatetimeIndex) -> xr.Dataset | None:
    paths = []
    for d in days:
        p = cfg.path("interim") / "moana" / mapping / "DAY" / f"moana_{d:%Y%m%d}.nc"
        if p.exists():
            paths.append(p)
    return xr.open_mfdataset(paths, combine="by_coords").load() if paths else None


def water_mask(cfg: Config, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """True over water on the analysis grid, from the land flag of CMC's 0.1 degree ``mask``.

    CMC fills ``analysed_sst`` over land too, so SST gaps cannot mark the coast.
    The mask is a GHRSST flag field: bit 1 = water, bit 2 = land.
    """
    for path in sorted((cfg.path("raw") / "cmc_sst").glob("*CMC*.nc")):
        with xr.open_dataset(path) as ds:
            if "mask" not in ds:
                continue
            flags = nearest_to_grid(ds["mask"].isel(time=0), lat, lon).transpose("lat", "lon").values
        return np.nan_to_num(flags).astype(int) & 1 > 0
    raise FileNotFoundError("no CMC file with a land mask; fetch cmc_sst with variables [analysed_sst, mask]")


def _offshore(cfg: Config, maps: xr.Dataset) -> np.ndarray:
    """Pixels at least the coast-mask distance from land."""
    water = water_mask(cfg, maps["lat"].values, maps["lon"].values)
    return coast_mask(water, maps["lat"].values, cfg["grid"]["resolution_deg"], cfg["grid"]["coast_mask_km"])


def _valid(maps: xr.Dataset, group: str, offshore: np.ndarray) -> xr.DataArray:
    """Pre-registered pixel rule: MOANA flags zero (a negative Prochlorococcus is flagged), offshore."""
    return maps[group].where((maps["flags"] == 0) & offshore)


def _station_points(sd: pd.DataFrame, offshore: np.ndarray, maps: xr.Dataset) -> pd.DataFrame:
    lat, lon = maps["lat"].values, maps["lon"].values
    iy = np.abs(lat[None, :] - sd["lat"].values[:, None]).argmin(1)
    ix = np.abs(lon[None, :] - sd["lon"].values[:, None]).argmin(1)
    return sd.assign(offshore=offshore[iy, ix])


def check_a(cfg: Config, mapping: str = "operational") -> dict:
    """Check A: MOANA Prochlorococcus vs HPLC DVChl a at PACE-era surface station-days."""
    m_cfg, rule = cfg["matchup"], cfg["trust_gate"]["pigment_proxy"]
    samples = load_hplc(sorted(Path(p) for p in glob.glob(str(cfg.path("insitu") / "seabass" / "*HPLC*.sb"))))
    sd = station_days(samples, cfg.box, start=cfg["periods"]["pace"]["start"],
                      max_depth_m=m_cfg["max_depth_m"], resolution_deg=cfg["grid"]["resolution_deg"])
    days = pd.DatetimeIndex(sorted(set(sd["date"]) | set(sd["date"] - pd.Timedelta(days=1))
                                   | set(sd["date"] + pd.Timedelta(days=1))))
    maps = _moana_days(cfg, mapping, days)
    if maps is None:
        raise FileNotFoundError(f"no {mapping} MOANA maps for the station days; run picopast moana-run")
    offshore = _offshore(cfg, maps)
    sd = _station_points(sd, offshore, maps)
    stations = sd[sd["offshore"]]
    pro = _valid(maps, "pro", offshore)

    res = {"mapping": mapping, "n_station_days": int(len(sd)), "n_coastal_excluded": int((~sd["offshore"]).sum()),
           "maps_available": int(maps.sizes["time"]), "days_needed": int(len(days))}
    rows = []
    for window, min_valid in SENSITIVITY:
        m = match(stations, pro, window, min_valid, tuple(m_cfg["day_offsets"]))
        s = spearman_bootstrap(m["sat_value"], m["dv_chl_a"], m["station_day"],
                               n_boot=cfg["trust_gate"]["n_bootstrap"])
        rows.append({"window_px": window, "min_valid_px": min_valid, **s})
        if (window, min_valid) == (m_cfg["window_px"], m_cfg["min_valid_px"]):
            res["stats"] = s
            res["verdict"], res["reasons"] = pigment_proxy_verdict(s, rule)
            res["matchups"] = m
            res["day_offsets"] = m["sat_day_offset"].value_counts(dropna=False).to_dict()
            z = m[["sat_value", "zea"]].dropna()
            res["zea_rho_descriptive"] = spearman_bootstrap(z["sat_value"], z["zea"], m.loc[z.index, "station_day"],
                                                            n_boot=cfg["trust_gate"]["n_bootstrap"])["rho"]
            m_un = m[m["sat_value"].isna()]
            res["unmatched_by_cruise"] = m_un.groupby("cruise").size().to_dict()
    res["sensitivity"] = pd.DataFrame(rows)
    retrieved = maps["pro"].where(offshore)
    n_ret = int(np.isfinite(retrieved).sum())
    res["negative_pro_share"] = float((retrieved < 0).sum() / n_ret) if n_ret else float("nan")
    return res


def check_b(cfg: Config, mapping: str = "operational") -> dict:
    """Check B (exploratory, no verdict): MOANA Synechococcus vs flow-through phycoerythrin Fpe565."""
    m_cfg, res_deg = cfg["matchup"], cfg["grid"]["resolution_deg"]
    frames = []
    for p in sorted(glob.glob(str(cfg.path("insitu") / "seabass" / "*_CLS.sb"))):
        header, df = read_sb(p)
        df = df.assign(cruise=header.get("cruise", Path(p).stem),
                       time_utc=pd.to_datetime(df["date"].astype("Int64").astype(str) + " " + df["time"].astype(str),
                                               format="%Y%m%d %H:%M:%S", errors="coerce"))
        frames.append(df[["cruise", "time_utc", "lat", "lon", "Fpe565"]])
    ft = pd.concat(frames, ignore_index=True).dropna()
    ft = ft[(ft["time_utc"] >= pd.Timestamp(cfg["periods"]["pace"]["start"]))
            & ft["lat"].between(cfg.box.lat_min, cfg.box.lat_max)
            & ft["lon"].between(cfg.box.lon_min, cfg.box.lon_max)]
    ft = ft.assign(date=ft["time_utc"].dt.normalize(),
                   iy=np.floor((90 - ft["lat"]) / res_deg).astype(int),
                   ix=np.floor((ft["lon"] + 180) / res_deg).astype(int))
    pts = ft.groupby(["date", "iy", "ix"], as_index=False).agg(
        Fpe565=("Fpe565", "median"), lat=("lat", "mean"), lon=("lon", "mean"),
        time_utc=("time_utc", "min"), cruise=("cruise", "first"))
    pts["station_day"] = pts["date"].dt.strftime("%Y%m%d") + "_" + pts["iy"].astype(str) + "_" + pts["ix"].astype(str)
    days = pd.DatetimeIndex(sorted(set(pts["date"]) | set(pts["date"] - pd.Timedelta(days=1))
                                   | set(pts["date"] + pd.Timedelta(days=1))))
    maps = _moana_days(cfg, mapping, days)
    if maps is None:
        raise FileNotFoundError(f"no {mapping} MOANA maps for the flow-through days")
    offshore = _offshore(cfg, maps)
    pts = _station_points(pts, offshore, maps)
    m = match(pts[pts["offshore"]], _valid(maps, "syn", offshore), m_cfg["window_px"],
              m_cfg["min_valid_px"], tuple(m_cfg["day_offsets"]))
    s = spearman_bootstrap(m["sat_value"], m["Fpe565"], m["station_day"], n_boot=cfg["trust_gate"]["n_bootstrap"])
    return {"mapping": mapping, "n_pixel_days": int(len(pts)), "stats": s, "matchups": m}


def historical_surface_stations(cfg: Config) -> pd.DataFrame:
    """1993-2005 surface counts in the box, one row per station (its shallowest sample <= max depth).

    Zero and negative counts are dropped per group, as the pre-registered data
    rule says; they are counted in the report because zeros can be real absences.
    """
    from picopast.insitu.historical import historical_counts

    h = historical_counts(pd.read_csv(cfg.path("insitu") / "bcodmo_global_compilation_box.csv"),
                          pd.read_csv(cfg.path("insitu") / "pangaea_counts_box.csv"))
    b = cfg.box
    h = h[(h["depth_m"] <= cfg["matchup"]["max_depth_m"]) & h["lat"].between(b.lat_min, b.lat_max)
          & h["lon"].between(b.lon_min, b.lon_max) & (h["time_utc"] < pd.Timestamp("2012-01-01"))]
    h = h.assign(station_key=h["cruise"].astype(str) + "_" + h["time_utc"].dt.strftime("%Y%m%d") + "_"
                 + h["lat"].round(3).astype(str) + "_" + h["lon"].round(3).astype(str))
    return h.sort_values("depth_m").groupby("station_key", as_index=False).first()


def _monthly_climatology(cfg: Config, mapping: str, offshore: np.ndarray | None = None):
    """PACE-era MOANA climatology by calendar month from the 8-day maps (month of each period's middle day)."""
    paths = sorted((cfg.path("interim") / "moana" / mapping / "8D").glob("moana_*.nc"))
    if not paths:
        return None
    ds = xr.open_mfdataset(paths, combine="by_coords")
    with xr.open_dataset(paths[0]) as first:
        span = pd.Timestamp(first.attrs["period_end"]) - pd.Timestamp(first.attrs["period_start"])
    mids = pd.DatetimeIndex(ds["time"].values) + span / 2
    ds = ds.assign_coords(month=("time", mids.month))
    if offshore is None:
        offshore = _offshore(cfg, ds.isel(time=0))
    clim = {}
    for g in ("pro", "syn", "peuk"):
        valid = ds[g].where((ds["flags"] == 0) & offshore)
        clim[g] = valid.groupby("month").mean("time").load()
    return clim, offshore


def check_c(cfg: Config, mapping: str = "operational") -> dict:
    """Check C: same-calendar-month PACE-era MOANA climatology vs 1993-2005 surface counts, per group."""
    out = _monthly_climatology(cfg, mapping)
    if out is None:
        raise FileNotFoundError(f"no {mapping} 8-day MOANA maps; run picopast moana-run --period 8D")
    clim, offshore = out
    return {"mapping": mapping, **check_c_fields(cfg, clim, offshore)}


def check_c_fields(cfg: Config, fields: dict[str, xr.DataArray], offshore: np.ndarray) -> dict:
    """Check C's matching, statistics and verdict for any same-calendar-month fields (dims month, lat, lon).

    Used for MOANA and, unchanged, for any alternative (Route D), so all are scored identically.
    """
    from picopast.fallback import climatology_verdict

    m_cfg, rule = cfg["matchup"], cfg["trust_gate"]["climatology_pattern"]
    first = next(iter(fields.values()))
    st = historical_surface_stations(cfg)
    st = _station_points(st, offshore, first)
    res = {"n_stations_total": int(len(st)), "n_coastal_excluded": int((~st["offshore"]).sum()),
           "months_in_climatology": sorted(int(m) for m in first["month"].values), "groups": {}}
    st = st[st["offshore"]]
    for g, clim in fields.items():
        col = f"{g}_cells_ml"
        s = st[st[col].notna()]
        n_zero = int((s[col] <= 0).sum())
        s = s[s[col] > 0]
        # Same-month lookup through the matchup code: a dummy year, months as days, no day offsets.
        field = clim.rename(month="time").assign_coords(
            time=pd.to_datetime([f"2000-{int(m):02d}-01" for m in clim["month"].values]))
        s = s.assign(time_utc=pd.to_datetime("2000-" + s["time_utc"].dt.strftime("%m") + "-01"))
        m = match(s, field, m_cfg["window_px"], m_cfg["min_valid_px"], (0,))
        stats = spearman_bootstrap(m["sat_value"], m[col], m["cruise"], n_boot=cfg["trust_gate"]["n_bootstrap"])
        verdict, reasons = climatology_verdict(stats, rule)
        res["groups"][g] = {"stats": stats, "verdict": verdict, "reasons": reasons, "n_zero_dropped": n_zero,
                            "n_unmatched": int(m["sat_value"].isna().sum()), "matchups": m}
    return res


def viirs_monthly_climatology(cfg: Config, like: xr.DataArray, offshore: np.ndarray, product: str = "chl",
                              log: bool = True) -> xr.DataArray:
    """PACE-era VIIRS SNPP 8-day product averaged by calendar month (log10 first if `log`), offshore pixels.

    product: "chl" (chlor_a) or "par" (par). Periods are grouped by the month of their middle day, as the
    MOANA climatology is.
    """
    import re

    var = {"chl": "chlor_a", "par": "par"}[product]
    pace = cfg["periods"]["pace"]
    rx = re.compile(r"\.(\d{8})_(\d{8})\.L3m\.8D\.")
    total, count = {}, {}
    for path in sorted((cfg.path("raw") / f"viirs_snpp_{product}").glob(f"SNPP_VIIRS.*.L3m.8D.*.{var}.4km.box.nc")):
        a, b = (pd.Timestamp(x) for x in rx.search(path.name).groups())
        if a < pd.Timestamp(pace["start"]) or a > pd.Timestamp(pace["end"]):
            continue
        month = (a + (b - a) / 2).month
        with xr.open_dataset(path) as ds:
            x = ds[var].values.astype(np.float64)
        with np.errstate(divide="ignore", invalid="ignore"):
            v = np.where((x > 0) & offshore, np.log10(x) if log else x, np.nan)
        total[month] = total.get(month, 0) + np.nan_to_num(v)
        count[month] = count.get(month, 0) + np.isfinite(v)
    if not total:
        raise FileNotFoundError(f"no PACE-era VIIRS SNPP 8-day {product}; fetch viirs_snpp_{product} --period 8D")
    months = sorted(total)
    with np.errstate(invalid="ignore"):
        data = np.stack([np.where(count[m] > 0, total[m] / count[m], np.nan) for m in months])
    return xr.DataArray(data, dims=("month", "lat", "lon"),
                        coords={"month": months, "lat": like["lat"].values, "lon": like["lon"].values})


def _chl_monthly_climatology(cfg: Config, like: xr.DataArray, offshore: np.ndarray) -> xr.DataArray:
    """PACE-era VIIRS SNPP chlorophyll climatology by calendar month: mean log10(chl), offshore pixels."""
    return viirs_monthly_climatology(cfg, like, offshore, "chl", log=True)


def chlorophyll_comparison(cfg: Config, mapping: str = "operational") -> Path:
    """Does MOANA tell more about the 1993-2005 counts than chlorophyll alone? (descriptive, not a verdict)

    Same stations, same-month matching and same 3x3 rule as check C; a same-month
    VIIRS chlorophyll climatology replaces the MOANA one. Reported: rho for each,
    their difference and the partial rank correlation of MOANA with chlorophyll
    held fixed, with intervals from resampling whole cruises.
    """
    from picopast.fallback import paired_spearman_difference

    c = check_c(cfg, mapping)
    clim, offshore = _monthly_climatology(cfg, mapping)
    chl = _chl_monthly_climatology(cfg, clim["peuk"], offshore)
    field = chl.rename(month="time").assign_coords(
        time=pd.to_datetime([f"2000-{int(m):02d}-01" for m in chl["month"].values]))
    m_cfg = cfg["matchup"]
    L = ["# Does MOANA add to chlorophyll? Check C with a chlorophyll climatology", "",
         f"Generated {date.today().isoformat()} by `picopast chl-comparison` ({mapping} mapping). Descriptive, added "
         "17 November 2026 after the trust-gate verdicts; it does not change them. Same stations, same-month "
         "matching and same 3×3 rule as check C, with a PACE-era VIIRS SNPP chlorophyll climatology (mean "
         "log10 chlorophyll by calendar month) in place of MOANA. Intervals: 95%, resampling whole cruises; "
         "only stations matched by both are used.", "",
         "| group | stations | cruises | ρ MOANA | ρ chlorophyll | MOANA − chlorophyll | partial ρ, MOANA given chlorophyll |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    notes: list[str] = []
    for g, r in c["groups"].items():
        m = r["matchups"]
        base = m.drop(columns=[k for k in ("sat_value", "sat_n_valid", "sat_day_offset") if k in m])
        with_chl = match(base, field, m_cfg["window_px"], m_cfg["min_valid_px"], (0,))
        d = paired_spearman_difference(m["sat_value"].values, with_chl["sat_value"].values,
                                       m[f"{g}_cells_ml"].values, m["cruise"].values,
                                       n_boot=cfg["trust_gate"]["n_bootstrap"])
        L.append(f"| {_NAMES[g]} | {d['n']} | {d['n_clusters']} | {d['rho_a']:.2f} | {d['rho_b']:.2f} | "
                 f"{d['diff']:+.2f} [{d['diff_lo']:+.2f}, {d['diff_hi']:+.2f}] | "
                 f"{d['partial']:.2f} [{d['partial_lo']:.2f}, {d['partial_hi']:.2f}] |")
        if d["rho_b"] < 0:  # e.g. Prochlorococcus: abundant where water is clear and chlorophyll low
            inv = paired_spearman_difference(m["sat_value"].values, -with_chl["sat_value"].values,
                                             m[f"{g}_cells_ml"].values, m["cruise"].values,
                                             n_boot=cfg["trust_gate"]["n_bootstrap"])
            notes.append(f"- {_NAMES[g]}: counts fall as chlorophyll rises (ρ {d['rho_b']:.2f}), so the fair "
                         f"baseline is *low* chlorophyll. Against it, MOANA − baseline = {inv['diff']:+.2f} "
                         f"[{inv['diff_lo']:+.2f}, {inv['diff_hi']:+.2f}]: low chlorophyll alone ranks the "
                         f"stations {'better' if inv['diff_hi'] < 0 else 'as well or better'}. The partial ρ "
                         "does not depend on the baseline's sign.")
    L += [""] + notes + (["" ] if notes else [])
    L += ["Reading: a difference interval above zero means MOANA ranks the stations better than chlorophyll "
          "does; a partial ρ interval above zero means MOANA carries information about the counts that "
          "chlorophyll does not. Counts are 1993–2005; the climatologies are 2024–2026.", ""]
    out = cfg.path("reports") / "chlorophyll_comparison.md"
    out.write_text("\n".join(L))
    return out


def _fmt(s: dict) -> str:
    return f"ρ = {s['rho']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}], n = {s['n']}"


def leave_one_cruise_out(matchups: pd.DataFrame, count_col: str) -> tuple[float, float]:
    """Smallest and largest Spearman rho when each cruise in turn is left out (descriptive)."""
    m = matchups.dropna(subset=["sat_value", count_col])
    rhos = [spearmanr(r[count_col], r["sat_value"])[0]
            for cruise in m["cruise"].unique() if len(r := m[m["cruise"] != cruise]) > 2]
    return (min(rhos), max(rhos)) if rhos else (float("nan"), float("nan"))


def check_c_by_sea(matchups: pd.DataFrame, count_col: str, n_boot: int = 2000) -> dict:
    """Check C within the Arabian Sea and the Bay of Bengal (post-hoc: descriptive, changes no verdict)."""
    from picopast.habitat import SEAS, sea_of

    m = matchups.dropna(subset=["sat_value", count_col])
    out = {}
    for sea in SEAS:
        s = m[sea_of(m["lon"]) == sea]
        out[sea] = spearman_bootstrap(s["sat_value"], s[count_col], s["cruise"], n_boot=n_boot) | {
            "northernmost": float(s["lat"].max()) if len(s) else None}
    return out


def decision(verdicts: dict) -> dict:
    """Which groups go to the reconstruction, from the primary (operational) mapping's verdicts.

    Pre-registration: a group is reconstructed as a standardised relative index only if
    check C is "pattern consistent" and, for Prochlorococcus, check A is not "not supported".
    """
    out = {}
    for g in ("pro", "syn", "peuk"):
        c = verdicts.get(("C", g))
        a = verdicts.get(("A", "pro"))
        ok = c == "pattern consistent" and (g != "pro" or (a is not None and a != "not supported"))
        why = [f"C: {c}"] + ([f"A: {a}"] if g == "pro" else [])
        out[g] = (ok, "; ".join(why))
    return out


_NAMES = {"pro": "Prochlorococcus", "syn": "Synechococcus", "peuk": "picoeukaryotes"}


def _by_sea_lines(res: dict, out: Path) -> list[str]:
    out.write_text(json.dumps(res, indent=1, default=float))
    L = ["Within each sea (post-hoc, 27 December 2026; descriptive, changes no verdict):", "",
         "| group | sea | ρ | interval | stations | cruises | northernmost station |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for g, seas in res.items():
        L += [f"| {g} | {sea} | {s['rho']:.2f} | [{s['lo']:.2f}, {s['hi']:.2f}] | {s['n']} | {s['n_clusters']} | {s['northernmost']:.1f}°N |"
              for sea, s in seas.items()]
    return L + ["", "Most stations are in the Arabian Sea. The few in the Bay of Bengal lie along its southern edge and cannot test the "
                "estimates there on their own.", ""]


def report(cfg: Config, mappings=("operational", "atbd")) -> Path:
    """Run A, B and C under each mapping that has maps, and write the report."""
    lines = ["# Trust-gate fallback checks A, B and C", "",
             f"Generated {date.today().isoformat()} by `picopast fallback-checks`, under the rule fixed in "
             "`docs/trust_gate_preregistration.md` (16 November 2026). Check A can support Prochlorococcus "
             "only as a relative index, never as a cells/mL label; check B is exploratory and gives no verdict; "
             "check C tests patterns against 1993–2005 counts. The operational coefficient mapping is the "
             "pre-registered one; ATBD results are reported as a sensitivity check and do not change the decision.",
             ""]
    summary_at = len(lines)
    verdicts: dict = {}
    out_dir = cfg.path("interim")
    for mapping in mappings:
        try:
            a = check_a(cfg, mapping)
        except FileNotFoundError as e:
            lines += [f"## {mapping} mapping", "", f"Not run: {e}", ""]
            continue
        a["matchups"].to_csv(out_dir / f"matchups_check_a_{mapping}.csv", index=False)
        if mapping == "operational":
            verdicts[("A", "pro")] = a["verdict"]
        lines += [f"## {mapping} mapping", "", "### A. Prochlorococcus vs HPLC divinyl chlorophyll a", "",
                  f"**Verdict: {a['verdict']}**" + (f" ({'; '.join(a['reasons'])})" if a["reasons"] else ""), "",
                  f"- Station-days: {a['n_station_days']} ({a['n_coastal_excluded']} within "
                  f"{cfg['grid']['coast_mask_km']:.0f} km of land, excluded); MOANA maps found for "
                  f"{a['maps_available']} of {a['days_needed']} days needed.",
                  f"- Spearman, MOANA Prochlorococcus vs DVChl a: {_fmt(a['stats'])} station-days matched "
                  "(95% interval, station-day bootstrap).",
                  f"- Day used: {a['day_offsets']} (0 = same day; NaN = unmatched). Unmatched by cruise: "
                  f"{a['unmatched_by_cruise']}.",
                  f"- Zeaxanthin (descriptive only): ρ = {a['zea_rho_descriptive']:.2f}.",
                  f"- Share of negative Prochlorococcus retrievals among offshore retrieved pixels on these days: "
                  f"{a['negative_pro_share']:.1%}.", "", "Sensitivity to the block rule:", "",
                  "| window | min valid | ρ | interval | n |", "| --- | --- | --- | --- | --- |"]
        for r in a["sensitivity"].itertuples():
            lines.append(f"| {r.window_px}×{r.window_px} | {r.min_valid_px} | {r.rho:.2f} | [{r.lo:.2f}, {r.hi:.2f}] | {r.n} |")
        try:
            b = check_b(cfg, mapping)
            b["matchups"].to_csv(out_dir / f"matchups_check_b_{mapping}.csv", index=False)
            lines += ["", "### B. Synechococcus vs flow-through phycoerythrin (Fpe565), exploratory", "",
                      f"- Pixel-days with flow-through data: {b['n_pixel_days']}; {_fmt(b['stats'])} matched.", ""]
        except FileNotFoundError as e:
            lines += ["", f"### B. Not run: {e}", ""]
        try:
            c = check_c(cfg, mapping)
        except FileNotFoundError as e:
            lines += ["", f"### C. Not run: {e}", ""]
            continue
        lines += ["", "### C. Same-month climatology vs 1993–2005 surface counts", "",
                  f"Stations: {c['n_stations_total']} ({c['n_coastal_excluded']} coastal, excluded). Months covered "
                  f"by the PACE-era climatology: {c['months_in_climatology']}. The counts are 20+ years older than "
                  "the satellite record; this tests where and when values are high or low, not today's values.", "",
                  "| group | verdict | ρ | interval | stations | cruises | zeros dropped | unmatched "
                  "| ρ, leaving out one cruise |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for g, r in c["groups"].items():
            s = r["stats"]
            r["matchups"].to_csv(out_dir / f"matchups_check_c_{g}_{mapping}.csv", index=False)
            if mapping == "operational":
                verdicts[("C", g)] = r["verdict"]
            lo, hi = leave_one_cruise_out(r["matchups"], f"{g}_cells_ml")
            why = f" ({'; '.join(r['reasons'])})" if r["reasons"] else ""
            lines.append(f"| {g} | {r['verdict']}{why} | {s['rho']:.2f} | [{s['lo']:.2f}, {s['hi']:.2f}] | {s['n']} | "
                         f"{s['n_clusters']} | {r['n_zero_dropped']} | {r['n_unmatched']} | {lo:.2f} to {hi:.2f} |")
        lines += [""] + _by_sea_lines({g: check_c_by_sea(r["matchups"], f"{g}_cells_ml", cfg["trust_gate"]["n_bootstrap"])
                                       for g, r in c["groups"].items()}, out_dir / f"check_c_by_sea_{mapping}.json")
    if verdicts:
        summary = ["## Decision (operational mapping)", "",
                   "A group is reconstructed, as a standardised relative index and never in cells/mL, only if check "
                   "C is *pattern consistent* and, for Prochlorococcus, check A is not *not supported*.", "",
                   "| group | reconstructed | because |", "| --- | --- | --- |"]
        for g, (ok, why) in decision(verdicts).items():
            summary.append(f"| {_NAMES[g]} | {'yes, relative index' if ok else 'no'} | {why} |")
        lines[summary_at:summary_at] = summary + [""]
    out = cfg.path("reports") / "trust_gate_fallback.md"
    out.write_text("\n".join(lines) + "\n")
    return out
