"""The new ship counts beside the satellite estimates.

Rules: ``docs/accuracy_preregistration.md``, Part A (committed 2026-12-28 before any of these counts was put beside a
satellite value).

* A1: the Bay of Bengal in 2025 (SeaFlow cruise TN444) against our daily PACE maps, under the trust gate of 16 November.
* A2: all five PACE-era SeaFlow cruises, four of them in the Pacific. No verdict for our sea.
* A3: the record itself against four cruises of 2015-2019, ranks inside each cruise.
* A4: the same for three Indian cruises of 2019-2021. Too few stations for a verdict.
* A5: the colour rule against the Tara Pacific voyage (``tara_check``).

``picopast ship-checks`` writes ``data/interim/accuracy/ship_checks_new.json`` and ``ships_new.json`` (the matrices).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from scipy.stats import rankdata

from picopast import metrics, trust_gate
from picopast.config import Config
from picopast.confusion import N_BOOT, OUT, SEED, matrix
from picopast.fallback import climatology_verdict
from picopast.insitu import new_counts as N
from picopast.matchup import match

GROUPS = ("peuk", "syn", "pro")
NAMES = {"peuk": "picoeukaryotes", "syn": "Synechococcus (exploratory)", "pro": "Prochlorococcus (exploratory)"}
BAY = "TN444"
MIN_DATES = 5
EDGE = 1e-3                      # degrees: a station on the box's edge belongs to the pixel just inside it


# ---------------------------------------------------------------- stations

def station_days(samples: pd.DataFrame, resolution_deg: float = 1 / 24) -> pd.DataFrame:
    """One row per cruise, UTC date and 4.6 km pixel: the median of its samples, zero counts left out."""
    d = samples.assign(date=samples["time_utc"].dt.normalize(),
                       iy=np.floor((90.0 - samples["lat"]) / resolution_deg).astype(int),
                       ix=np.floor((samples["lon"] + 180.0) / resolution_deg).astype(int))
    cells = list(N.CELLS.values())
    d[cells] = d[cells].where(d[cells] > 0)
    how = {c: "median" for c in cells} | {"lat": "mean", "lon": "mean", "time_utc": "min", "depth_m": "size"}
    return d.groupby(["cruise", "date", "iy", "ix"], as_index=False).agg(how).rename(columns={"depth_m": "n_samples"})


def spread(cells) -> dict:
    """How much there was to rank: the 10th, 50th and 90th percentile and the ratio of the outer two."""
    v = np.asarray(cells, float)
    v = v[np.isfinite(v)]
    lo, mid, hi = np.percentile(v, [10, 50, 90])
    return {"p10": float(lo), "median": float(mid), "p90": float(hi), "ratio": float(hi / lo) if lo > 0 else None}


# ---------------------------------------------------------------- A1: the trust gate in the Bay of Bengal, 2025

def gate(cfg: Config, m: pd.DataFrame, group: str, block: str, n_boot: int = N_BOOT) -> dict:
    """The gate's four numbers with intervals from whole blocks, and its verdict."""
    c = N.CELLS[group]
    q = m[(m["sat_value"] > 0) & (m[c] > 0)]
    if q.empty:
        return {"stats": {"n": {"value": 0}}, "n_blocks": 0, "verdict": "insufficient_matchups", "reasons": ["no matchup"]}
    stats = metrics.cruise_bootstrap(np.log10(q["sat_value"]), np.log10(q[c]), q[block].astype(str), n_boot=n_boot, seed=SEED)
    decision, reasons = trust_gate.verdict(stats, cfg["trust_gate"])
    n_blocks = int(q[block].nunique())
    if block == "date" and n_blocks < MIN_DATES:
        decision, reasons = "insufficient_matchups", [f"{n_blocks} dates < {MIN_DATES}"]
    return {"stats": stats, "n_blocks": n_blocks, "verdict": decision, "reasons": reasons,
            "ship": spread(q[c]), "satellite": spread(q["sat_value"])}


def bay_2025(cfg: Config, mapping: str = "operational") -> tuple[dict, dict[str, pd.DataFrame]]:
    """A1: TN444 against our daily MOANA maps. Returns (results, matchups of the three groups)."""
    from picopast import fallback_run as F

    samples = N.seaflow(cfg)
    sd = station_days(samples[samples["cruise"] == BAY], cfg["grid"]["resolution_deg"])
    b = cfg.box
    sd = sd[sd["lat"].between(b.lat_min, b.lat_max) & sd["lon"].between(b.lon_min, b.lon_max)]
    days = pd.date_range(sd["date"].min() - pd.Timedelta(days=1), sd["date"].max() + pd.Timedelta(days=1))
    maps = F._moana_days(cfg, mapping, days)
    if maps is None or maps.sizes["time"] < len(days) - 2:
        raise FileNotFoundError(f"daily {mapping} MOANA maps for {days[0]:%Y-%m-%d} to {days[-1]:%Y-%m-%d} are missing: "
                                "run picopast fetch pace_rrs and cmc_sst, then picopast moana-run")
    offshore = F._offshore(cfg, maps)
    sd = F._station_points(sd, offshore, maps)
    s = sd[sd["offshore"]].reset_index(drop=True)
    area = (maps["lat"] >= sd["lat"].min()) & (maps["lat"] <= sd["lat"].max()) & (maps["lon"] >= sd["lon"].min()) \
        & (maps["lon"] <= sd["lon"].max())
    seen = maps["pro"].where(area).values
    m_cfg, res, found = cfg["matchup"], {}, {}
    for g in GROUPS:
        field = F._valid(maps, g, offshore)
        have = s[s[N.CELLS[g]].notna()]
        found[g] = match(have, field, m_cfg["window_px"], m_cfg["min_valid_px"], tuple(m_cfg["day_offsets"]))
        r = gate(cfg, found[g], g, "date")
        r["matched"], r["unmatched"] = int(found[g]["sat_value"].notna().sum()), int(found[g]["sat_value"].isna().sum())
        r["day_offsets"] = {int(k): int(v) for k, v in found[g]["sat_day_offset"].value_counts().items()}
        r["windows"] = {}
        if mapping == "operational":
            for window, least in F.SENSITIVITY:
                w = gate(cfg, match(have, field, window, least, tuple(m_cfg["day_offsets"])), g, "date", n_boot=500)
                r["windows"][f"{window} x {window}, at least {least} valid"] = {
                    "n": w["stats"]["n"]["value"], "spearman": w["stats"].get("spearman", {}).get("value", float("nan")),
                    "log_bias": w["stats"].get("log_bias", {}).get("value", float("nan")), "verdict": w["verdict"]}
        res[g] = r
    return {"mapping": mapping, "groups": res, "samples": int((samples["cruise"] == BAY).sum()), "station_days": int(len(sd)),
            "coastal": int((~sd["offshore"]).sum()), "first": f"{sd['date'].min():%Y-%m-%d}", "last": f"{sd['date'].max():%Y-%m-%d}",
            "negative_pro": float(np.nansum(seen < 0) / np.isfinite(seen).sum())}, found


# ---------------------------------------------------------------- A3: the record in its own years

def periods_of(starts: pd.DatetimeIndex, first: str, last: str) -> pd.DatetimeIndex:
    """The 8-day periods whose middle day lies inside the cruise's dates."""
    middle = starts + pd.Timedelta(days=3.5)
    return starts[(middle >= pd.Timestamp(first)) & (middle < pd.Timestamp(last) + pd.Timedelta(days=1))]


class Fields:
    """The satellite estimates of A3, one 8-day map at a time."""

    KINDS = {"index": "record without sea temperature (the story's index)", "main": "main record (with sea temperature)",
             "chl": "VIIRS chlorophyll alone", "syn": "record learned from PACE", "pro": "record learned from PACE",
             "syn_d": "Route D", "pro_d": "Route D"}

    def __init__(self, cfg: Config):
        from picopast.route_d_reconstruct import chl_par_periods
        from picopast.zone_hd import open_zones

        self.zones, self.root = open_zones(cfg), cfg.path("products") / "reconstruction"
        self.starts = pd.DatetimeIndex(self.zones["time"].values)
        self.lat, self.lon = self.zones["lat"].values, self.zones["lon"].values
        p = chl_par_periods(cfg, "snpp")
        self.chl = dict(zip(p["start"], p["chl"]))

    def load(self, kind: str, start: pd.Timestamp) -> np.ndarray | None:
        if kind == "index":
            return self.zones["index"].sel(time=start).values if start in self.starts else None
        if kind == "chl":
            if start not in self.chl:
                return None
            with xr.open_dataset(self.chl[start]) as ds, np.errstate(divide="ignore", invalid="ignore"):
                v = ds["chlor_a"].values.astype(float)
                return np.where(v > 0, np.log10(v), np.nan)
        group, route_d = {"main": ("peuk", False)}.get(kind, (kind.split("_")[0], kind.endswith("_d")))
        path = self.root / ("snpp_route_d/8D/recon_d_" if route_d else "snpp/8D/recon_")
        path = path.with_name(f"{path.name}{start:%Y%m%d}.nc")
        if not path.exists():
            return None
        with xr.open_dataset(path) as ds:
            return ds[group].isel(time=0).values

    def frame(self, maps: list[np.ndarray], times) -> xr.DataArray:
        """Maps as one array with a rim of missing pixels, so that a station at the box's edge still has its nine."""
        d = np.pad(np.stack(maps).astype(np.float32), ((0, 0), (1, 1), (1, 1)), constant_values=np.nan)
        dy, dx = self.lat[1] - self.lat[0], self.lon[1] - self.lon[0]
        lat = np.concatenate([[self.lat[0] - dy], self.lat, [self.lat[-1] + dy]])
        lon = np.concatenate([[self.lon[0] - dx], self.lon, [self.lon[-1] + dx]])
        return xr.DataArray(d, dims=("time", "lat", "lon"), coords={"time": pd.DatetimeIndex(times), "lat": lat, "lon": lon})


def record_matchups(cfg: Config, kinds=tuple(Fields.KINDS), stations: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """A3 and A4: every station in the box and offshore, with each estimate beside its counts. A3's stations if none are given."""
    from picopast.check_e import beside, period_start
    from picopast.reconstruct import _grid_and_offshore

    f, b, m_cfg = Fields(cfg), cfg.box, cfg["matchup"]
    s = N.record_years(cfg) if stations is None else stations
    all_stations = s.groupby("cruise").size().to_dict()
    s = s[s["lat"].between(b.lat_min, b.lat_max) & s["lon"].between(b.lon_min, b.lon_max)].reset_index(drop=True)
    in_box = s.groupby("cruise").size().to_dict()
    s["edge"] = (s["lat"] < b.lat_min + 1 / 24) | (s["lon"] > b.lon_max - 1 / 24)
    s["lat"] = s["lat"].clip(b.lat_min + EDGE, b.lat_max - EDGE)
    s["lon"] = s["lon"].clip(b.lon_min + EDGE, b.lon_max - EDGE)
    lat, lon, offshore = _grid_and_offshore(cfg)
    iy = np.abs(lat[None, :] - s["lat"].to_numpy()[:, None]).argmin(1)
    ix = np.abs(lon[None, :] - s["lon"].to_numpy()[:, None]).argmin(1)
    s = s[offshore[iy, ix]].reset_index(drop=True)
    used = {}
    for kind in kinds:
        s[kind] = np.nan
        for cruise, rows in s.groupby("cruise").groups.items():
            here = s.loc[rows]
            if cruise not in N.WINDOWS:                               # its own period, then the one before, then the one after
                own = here["time_utc"].map(period_start)
                near = own.map(beside)
                for k in range(3):
                    left = rows[s.loc[rows, kind].isna()]
                    when = pd.to_datetime(near[left].str[k])
                    maps = {p: v for p in sorted(set(when)) if (v := f.load(kind, p)) is not None}
                    if maps:
                        got = match(here.loc[left].assign(time_utc=when), f.frame(list(maps.values()), list(maps)), m_cfg["window_px"],
                                    m_cfg["min_valid_px"], (0,))
                        s.loc[left, kind] = got["sat_value"].to_numpy()
                used[cruise] = [f"{p:%Y-%m-%d}" for p in sorted(set(own))]
            else:                                                     # no day per station: the mean over the cruise
                want = periods_of(f.starts, *N.WINDOWS[cruise])
                stack = np.stack([v for v in (f.load(kind, p) for p in want) if v is not None])
                n = np.isfinite(stack).sum(axis=0)
                mean = np.where(n >= 2, np.nansum(stack, axis=0) / np.maximum(n, 1), np.nan)
                field = f.frame([mean], [want[0]])
                got = match(here.assign(time_utc=want[0]), field, m_cfg["window_px"], m_cfg["min_valid_px"], (0,))
                s.loc[rows, kind] = got["sat_value"].to_numpy()
                used[cruise] = [f"{p:%Y-%m-%d}" for p in want]
    return s, {"stations": all_stations, "in_box": in_box, "offshore": s.groupby("cruise").size().to_dict(), "periods": used}


def _centred(v: np.ndarray) -> np.ndarray:
    return (rankdata(v) - (v.size + 1) / 2) / v.size


def within_cruises(x, y, cruise, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Spearman's rho inside cruises: ranks within each cruise, pooled. Stations are redrawn inside their own cruise."""
    x, y, cruise = np.asarray(x, float), np.asarray(y, float), np.asarray(cruise)
    ok = np.isfinite(x) & np.isfinite(y)
    parts = [(c, x[ok & (cruise == c)], y[ok & (cruise == c)]) for c in np.unique(cruise[ok])]

    def rho(pairs) -> float:
        a, b = np.concatenate([_centred(p) for p, _ in pairs]), np.concatenate([_centred(q) for _, q in pairs])
        return float((a @ b) / np.sqrt((a @ a) * (b @ b))) if (a @ a) > 0 and (b @ b) > 0 else float("nan")

    pairs, rng, d = [(a, b) for _, a, b in parts], np.random.default_rng(seed), []
    for _ in range(n_boot):
        i = [rng.integers(0, a.size, a.size) for a, _ in pairs]
        d.append(rho([(a[k], b[k]) for (a, b), k in zip(pairs, i)]))
    d = np.array(d)[np.isfinite(d)]
    lo, hi = np.percentile(d, [2.5, 97.5]) if d.size > 100 else (np.nan, np.nan)
    return {"rho": rho(pairs), "lo": float(lo), "hi": float(hi), "n": int(ok.sum()), "n_clusters": len(parts),
            "each": {str(c): {"rho": rho([(a, b)]), "n": int(a.size)} for c, a, b in parts}}


#: (group counted on the ship, estimate, does it decide anything)
RECORD_ROWS = (("peuk", "index", True), ("peuk", "main", False), ("peuk", "chl", False), ("syn", "syn", False),
               ("syn", "syn_d", False), ("pro", "pro", False), ("pro", "pro_d", False))


def record_2015_2019(cfg: Config) -> tuple[dict, pd.DataFrame]:
    s, about = record_matchups(cfg)
    rows = []
    for g, kind, decides in RECORD_ROWS:
        r = {"group": g, "estimate": kind, "words": Fields.KINDS[kind], **within_cruises(s[kind], s[N.CELLS[g]], s["cruise"])}
        if decides:
            r["verdict"] = climatology_verdict(r, cfg["trust_gate"]["climatology_pattern"])[0].replace("pattern ", "")
            r["without_i09n"] = within_cruises(*(s.loc[s["cruise"] != N.I09N, c] for c in (kind, N.CELLS[g], "cruise")))
            r["without_edge"] = within_cruises(*(s.loc[~s["edge"], c] for c in (kind, N.CELLS[g], "cruise")))
        rows.append(r)
    return {"rows": rows, "about": about,
            "spread": {c: {g: spread(z[N.CELLS[g]]) for g in GROUPS} for c, z in s.groupby("cruise")}}, s


def indian(cfg: Config, before: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """A4: SK364, SK373 and SK374 beside the record. ``before``: the stations of A3, which SK374 joins as a fifth cruise.

    A cruise with no cells at more than half of its counted stations cannot rank them and is left out for that group."""
    every = N.indian(cfg)
    s, about = record_matchups(cfg, stations=every)
    rows = []
    for g, kind, main in RECORD_ROWS:
        c = N.CELLS[g]
        empty = every.groupby("cruise")[c].agg(lambda v: (v.dropna() == 0).mean())
        use = s[s["cruise"].map(empty) <= 0.5]
        r = {"group": g, "estimate": kind, "words": Fields.KINDS[kind], "left_out": empty.index[empty > 0.5].tolist(),
             **within_cruises(use[kind], use[c], use["cruise"])}
        if main:
            both = pd.concat([before, use], ignore_index=True)
            r["with_2015_2019"] = within_cruises(both[kind], both[c], both["cruise"])
        rows.append(r)
    counted = {c: {g: [int((z[N.CELLS[g]] == 0).sum()), int(z[N.CELLS[g]].count())] for g in GROUPS} for c, z in every.groupby("cruise")}
    days = every.dropna(subset=["time_utc"]).groupby("cruise")["time_utc"].agg(["min", "max"])
    return {"rows": rows, "about": about, "zeros_and_counts": counted, "days": {c: [f"{t:%Y-%m-%d}" for t in r] for c, r in days.iterrows()},
            # looked at afterwards: does plain chlorophyll rank these stations as well as the maps of the two exploratory groups?
            "chlorophyll": {g: within_cruises(s["chl"], s[N.CELLS[g]], s["cruise"]) for g in ("syn", "pro")}}, s


def control(cfg: Config, s: pd.DataFrame) -> dict:
    """Post hoc, looked at after the verdict: could these stations have shown an agreement at all?

    Satellite chlorophyll is put beside the chlorophyll measured on the ship at the same stations, and the index of the
    stations beside the two zone thresholds."""
    from picopast.zone_hd import open_zones, thresholds_of

    m = s.merge(N.ship_chlorophyll(cfg), on=["cruise", "station"], how="left")
    c = N.CELLS["peuk"]
    north = m["lat"] >= 5
    old = pd.read_csv(cfg.path("interim") / "matchups_check_c_peuk_operational.csv").dropna(subset=["sat_value", c])
    return {"satellite_vs_ship_chl": within_cruises(m["chl"], m["chl_ship"], m["cruise"]),
            "ship_chl_vs_peuk": within_cruises(m["chl_ship"], m[c], m["cruise"]),
            "index_north_of_5N": within_cruises(*(m.loc[north, k] for k in ("index", c, "cruise"))),
            "index_range": [float(m["index"].min()), float(m["index"].max())], "thresholds": thresholds_of(open_zones(cfg)),
            "chl_range": [float(10 ** m["chl"].min()), float(10 ** m["chl"].max())],
            "satellite_spread_check_c": spread(old["sat_value"]), "ship_spread_check_c": spread(old[c])}


# ---------------------------------------------------------------- A2: five SeaFlow cruises, four of them in the Pacific

def pacific_days(cfg: Config) -> pd.DataFrame:
    sd = station_days(N.seaflow(cfg))
    return sd[sd["cruise"] != BAY].reset_index(drop=True)


def _fetched(cfg: Config) -> Path:
    """Written once every window the archive can give is on disk. It names the days for which the archive has no file."""
    return cfg.path("interim") / "moana" / "tracks" / "fetched.json"


def fetch(cfg: Config, workers: int = 2) -> list[str]:
    """The count files, and satellite windows along the four Pacific cruises: the same day for every station, the day
    before and the day after only for the dates where a station is still without a match. Then the voyage of Tara Pacific
    in the same way, and the weeks of the South China Sea cruises. Returns what is missing."""
    from picopast import scs_check, tara_check
    from picopast.moana import track_run as T

    N.fetch(cfg)
    sd, m_cfg, missing = pacific_days(cfg), cfg["matchup"], []
    for offset in m_cfg["day_offsets"]:
        left = T.match_tracks(cfg, sd, "peuk", m_cfg["window_px"], m_cfg["min_valid_px"], tuple(m_cfg["day_offsets"]))
        todo = left.loc[left["sat_value"].isna(), ["cruise", "date"]].drop_duplicates()
        missing += T.run(cfg, sd.merge(todo, on=["cruise", "date"]), offset, workers=workers)
    missing = sorted(set(missing))
    if all(m.endswith(T.GAP) for m in missing):
        _fetched(cfg).write_text(json.dumps({"no_file": missing}, indent=1))
    return missing + tara_check.fetch(cfg, workers) + scs_check.fetch(cfg, workers)


def seaflow_all(cfg: Config, bay: dict[str, pd.DataFrame]) -> tuple[dict, dict[str, pd.DataFrame]] | None:
    """A2: whole cruises resampled, and every cruise alone (dates resampled). None until ``fetch`` has finished."""
    from picopast.moana import track_run as T

    if not _fetched(cfg).exists():
        return None
    sd = pacific_days(cfg)
    m_cfg, res, found = cfg["matchup"], {}, {}
    for g in GROUPS:
        far = T.match_tracks(cfg, sd[sd[N.CELLS[g]].notna()].reset_index(drop=True), g, m_cfg["window_px"], m_cfg["min_valid_px"],
                             tuple(m_cfg["day_offsets"]))
        m = pd.concat([far, bay[g]], ignore_index=True)
        found[g] = m
        r = gate(cfg, m, g, "cruise")
        r["each"] = {c: gate(cfg, z, g, "date") | {"station_days": len(z)} for c, z in m.groupby("cruise")}
        res[g] = r
    return {"groups": res, **json.loads(_fetched(cfg).read_text())}, found


def contrast(cfg: Config, record: pd.DataFrame, control: dict, five: dict | None, tara: pd.DataFrame | None) -> list[dict]:
    """Looked at after all checks: how different was the water? For each check the ratio between the 90th and the 10th
    percentile of the satellite estimate and of the counts, beside its rank agreement. Widest first."""
    old = json.loads((cfg.path("interim") / "check_c_by_sea_operational.json").read_text())["peuk"]
    m = pd.read_csv(cfg.path("interim") / "matchups_check_c_peuk_operational.csv").dropna(subset=["sat_value", N.CELLS["peuk"]])
    sd = pd.read_parquet(cfg.path("interim") / "reconstruct" / "training_snpp_operational.parquet", columns=["peuk"])["peuk"].std()
    rows = [{"name": "Arabian Sea and southern Bay, 1993–2005 (check C)", "satellite": control["satellite_spread_check_c"]["ratio"],
             "ship": control["ship_spread_check_c"]["ratio"], "rho": rank_agreement(m["sat_value"], m[N.CELLS["peuk"]]), "n": sum(x["n"] for x in old.values())}]
    q = record.dropna(subset=["index", N.CELLS["peuk"]])
    for cruise, z in q.groupby("cruise"):
        rows.append({"name": f"{cruise} (record)", "satellite": float(10 ** (sd * np.subtract(*np.percentile(z["index"], [90, 10])))),
                     "ship": spread(z[N.CELLS["peuk"]])["ratio"], "rho": rank_agreement(z["index"], z[N.CELLS["peuk"]]), "n": len(z)})
    if five:
        for cruise, e in five["groups"]["peuk"]["each"].items():
            if e["stats"]["n"]["value"]:
                rows.append({"name": f"SeaFlow {cruise} (PACE itself)", "satellite": e["satellite"]["ratio"], "ship": e["ship"]["ratio"],
                             "rho": e["stats"]["spearman"]["value"], "n": e["stats"]["n"]["value"]})
    if tara is not None:
        rows.append({"name": "Tara Pacific, 2016–2018 (colour rule)", "satellite": float(10 ** np.subtract(*np.percentile(tara["peuk"], [90, 10]))),
                     "ship": spread(tara[N.CELLS["peuk"]])["ratio"], "rho": rank_agreement(tara["peuk"], tara[N.CELLS["peuk"]]), "n": len(tara)})
    return sorted(rows, key=lambda r: -r["satellite"])


def rank_agreement(x, y) -> float:
    return float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])


# ---------------------------------------------------------------- the matrices (Part D)

def high(v: pd.Series, by: pd.Series) -> np.ndarray:
    """Above the middle value of its own cruise."""
    return (v > v.groupby(by).transform("median")).to_numpy()


def matrices(bay: dict[str, pd.DataFrame], record: pd.DataFrame, pacific: dict[str, pd.DataFrame] | None) -> list[dict]:
    out = []
    kw = {"yes": "above the middle station", "truth": "cells counted on ships"}
    for g in GROUPS:
        c, q = N.CELLS[g], bay[g]
        q = q[(q["sat_value"] > 0) & (q[c] > 0)]
        if len(q) >= 30:
            out.append(matrix(f"Bay of Bengal, May–June 2025, {NAMES[g]}", "ships", high(q[c], q["cruise"]),
                              high(q["sat_value"], q["cruise"]), q["date"], guess="PACE estimate of the same day, or one day off",
                              unit="station-days", blocks="dates", **kw,
                              note="Bay of Bengal 2025 is one cruise (TN444), counted by an underway instrument."))
        if pacific:
            q = pacific[g]
            q = q[(q["sat_value"] > 0) & (q[c] > 0)]
            out.append(matrix(f"Five SeaFlow cruises, 2025–2026, {NAMES[g]}", "ships", high(q[c], q["cruise"]),
                              high(q["sat_value"], q["cruise"]), q["cruise"], guess="PACE estimate of the same day, or one day off",
                              unit="station-days", blocks="cruises", **kw,
                              note="Five SeaFlow cruises: four in the Pacific and one in the Bay of Bengal, high or low against "
                                   "the middle station-day of the same cruise."))
        kind = "index" if g == "peuk" else g
        q = record[np.isfinite(record[kind]) & (record[c] > 0)]
        out.append(matrix(f"Record in 2015–2019, {NAMES[g]}", "ships", high(q[c], q["cruise"]), high(q[kind], q["cruise"]),
                          np.arange(len(q)), guess="our record, same weeks", unit="stations", blocks="stations inside cruises",
                          strata=q["cruise"].to_numpy(), **kw,
                          note="2015–2019: four cruises, high or low against the middle station of the same cruise."))
    return [vars(m) | {"base": m.base, "constant": m.constant} for m in out]


def run(cfg: Config) -> dict:
    from picopast import scs_check, tara_check

    main, found = bay_2025(cfg)
    other, _ = bay_2025(cfg, "atbd")
    record, stations = record_2015_2019(cfg)
    record["control"] = control(cfg, stations)
    three, sk = indian(cfg, stations)
    five = seaflow_all(cfg, found)
    OUT.mkdir(parents=True, exist_ok=True)
    for g, m in found.items():
        m.to_csv(OUT / f"matchups_tn444_{g}.csv", index=False)
        if five:
            five[1][g].to_csv(OUT / f"matchups_seaflow_{g}.csv", index=False)
    stations.to_csv(OUT / "matchups_2015_2019.csv", index=False)
    sk.to_csv(OUT / "matchups_indian_cruises.csv", index=False)
    taught = tara_check.colour_models(cfg) if tara_check.ready(cfg) else None                      # learned once, used for both
    tara, south = tara_check.run(cfg, taught), scs_check.run(cfg, taught)
    voyage = pd.read_csv(OUT / "matchups_tara_pacific.csv") if tara else None
    res = {"bay": main, "bay_atbd": other, "record": record, "indian": three, "five": five[0] if five else None, "tara": tara, "south": south,
           "contrast": contrast(cfg, stations, record["control"], five[0] if five else None, voyage)}
    (OUT / "ship_checks_new.json").write_text(json.dumps(res, indent=1, default=float))
    every = matrices(found, stations, five[1] if five else None) + [m for x in (tara, south) if x for m in x["matrices"]]
    (OUT / "ships_new.json").write_text(json.dumps({"matrices": every}, indent=1, default=float))
    return res
