"""The colour rule against cells counted in the South China Sea, 2006 to 2012.

Rules: ``docs/accuracy_preregistration.md``, Part A6 (committed 2026-12-28 before any of these counts was put beside a
satellite value).

Seven cruises counted picoeukaryotes there. All of them sailed before PACE, and all but the last before Suomi NPP. ESA's
merged record (OC-CCI) saw them and the PACE years too, on one scale. So a model that sees only its colours learns PACE's
estimate in the Arabian Sea and the Bay of Bengal, and then ranks the stations of the South China Sea. Its rival is
chlorophyll from the same pixels and dates.

    picopast ship-checks --fetch       # the maps of the cruises' weeks, with the other ship checks
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import new_inputs as I
from picopast import reconstruct as R
from picopast.check_e import beside, period_start
from picopast.config import Config, load_config
from picopast.confusion import OUT, matrix
from picopast.fallback import climatology_verdict, paired_spearman_difference, spearman_bootstrap
from picopast.ingest import occci
from picopast.insitu import new_counts as N
from picopast.other_seas import COLOUR, SCS_CONFIG, scs_offshore
from picopast.tara_check import GROUPS, RUN, at_stations

BANDS = [f"occci_{b}" for b in occci.BANDS]
INPUTS = I.columns("occci")                    # six bands and the five ratios of the present model
DEEP = 200.0                                   # m: deeper than the shelf
WIDE, FEW, BORNE_OUT = 3.0, 10, 0.50           # the prediction of the rules: a factor of 3, at least 10 stations, middle rho 0.50
NPP = "July–August 2012"                       # the only cruise in Suomi NPP's years
PRODUCTS = ("viirs_snpp_rrs", "viirs_snpp_par", "viirs_snpp_chl")


# ---------------------------------------------------------------- stations and maps

def stations(cfg: Config) -> pd.DataFrame:
    """One row per cruise, 8-day period and 4.6 km pixel, inside the sea of Part C and at least 25 km from land."""
    scs, d = load_config(SCS_CONFIG), N.south_china_sea(cfg)
    _, _, lat, lon = occci.box_index(scs)
    iy, ix = (np.abs(axis[:, None] - d[c].to_numpy()).argmin(0) for axis, c in ((lat, "lat"), (lon, "lon")))
    half = scs["grid"]["resolution_deg"] / 2 + 1e-9
    use = (np.abs(lat[iy] - d["lat"]) <= half) & (np.abs(lon[ix] - d["lon"]) <= half) & scs_offshore(scs, lat, lon)[iy, ix]
    d = d.assign(iy=iy, ix=ix, date=d["time_utc"].map(period_start))[use]
    how = {"time_utc": "min", "station": "first", **{c: "median" for c in ("lat", "lon", "bottom_m", "chl_ship", *N.CELLS.values())}}
    s = d.groupby(["cruise", "date", "iy", "ix"], as_index=False).agg(how)
    return s.assign(profiles=d.groupby(["cruise", "date", "iy", "ix"]).size().to_numpy()).sort_values(["time_utc", "lat", "lon"]).reset_index(drop=True)


def periods(s: pd.DataFrame) -> list[pd.Timestamp]:
    """The 8-day periods a station may be read from: its own, the one before and the one after."""
    return sorted({t for own in s["date"].unique() for t in beside(pd.Timestamp(own))})


def missing(cfg: Config, s: pd.DataFrame) -> list[Path]:
    scs = load_config(SCS_CONFIG)
    return [f for t in periods(s) for kind in occci.KINDS if not (f := occci.out_path(scs, t, kind)).exists()]


def fetch(cfg: Config, workers: int = 4) -> list[str]:
    """OC-CCI's colours and chlorophyll for the cruises' weeks, and Suomi NPP's files for the last cruise."""
    from picopast.ingest import earthdata

    scs, s = load_config(SCS_CONFIG), stations(cfg)
    if missing(cfg, s):
        for t in periods(s):
            for kind in occci.KINDS:
                occci.fetch(scs, f"{t:%Y-%m-%d}", f"{t:%Y-%m-%d}", workers, kind)
    last = periods(s[s["cruise"] == NPP])
    for product in PRODUCTS:
        if len(list((scs.path("raw") / product).glob(f"*{last[0]:%Y}*"))) < len(last):
            earthdata.fetch(scs, product, f"{last[0]:%Y-%m-%d}", f"{last[-1] + pd.Timedelta(days=7):%Y-%m-%d}", "8D")
    return [f"{f.name}: not on the server" for f in missing(cfg, s)]


def seen_by_occci(scs: Config, start: pd.Timestamp, offshore: np.ndarray, lat, lon) -> dict | None:
    f = I.fields(scs, "occci", start)
    path = occci.out_path(scs, start, "chl")
    if f is None or not path.exists():
        return None
    ok = np.logical_and.reduce([np.isfinite(f[b]) for b in BANDS]) & offshore
    with xr.open_dataset(path) as ds:
        chl = ds["chlor_a"].values[ok]
    return {"ok": ok, "X": pd.DataFrame({c: f[c][ok] for c in INPUTS}), "chl": chl, "lat": lat, "lon": lon}


def seen_by_npp(scs: Config, start: pd.Timestamp, offshore: np.ndarray, lat, lon) -> dict | None:
    """The same from Suomi NPP: five bands, five ratios and sunlight, as in A5."""
    chl = next((scs.path("raw") / PRODUCTS[2]).glob(f"SNPP_VIIRS.{start:%Y%m%d}_*.chlor_a.4km.box.nc"), None)
    try:
        v = R.load_viirs(scs, "snpp", start)
    except (ValueError, FileNotFoundError):
        return None
    if chl is None:
        return None
    ok = R._inputs_valid(v, np.zeros_like(v["par"])) & offshore
    iy, ix = np.nonzero(ok)
    with xr.open_dataset(chl) as ds:
        c = ds["chlor_a"].values[ok]
    X = R.features({k: a[ok] for k, a in v.items()}, np.zeros(iy.size, np.float32), lat[iy], lon[ix], start)[COLOUR]
    return {"ok": ok, "X": X, "chl": c, "lat": lat, "lon": lon}


def matchups(cfg: Config, s: pd.DataFrame, models: dict, ranges: dict, seen=seen_by_occci) -> pd.DataFrame:
    """Beside each station: every model's estimate, log10 chlorophyll, the period used (0 own, 1 before, 2 after), the pixels
    with a view and how many of them lie inside the range the models saw in training."""
    scs = load_config(SCS_CONFIG)
    _, _, lat, lon = occci.box_index(scs)
    offshore = scs_offshore(scs, lat, lon)
    s = s.assign(period=np.nan, n_valid=0, n_inside=0, chl=np.nan, **{g: np.nan for g in models})
    for k in range(3):
        for own in pd.DatetimeIndex(s["date"].unique()):
            left = s.index[(s["date"] == own) & (s["n_valid"] == 0)]
            view = seen(scs, beside(own)[k], offshore, lat, lon) if len(left) else None
            if view is not None:
                at_stations(s, left, view, models, ranges, k, cfg["matchup"])
    return s


def colour_models(cfg: Config) -> tuple[dict, dict, dict]:
    """One model per group, learned from PACE at the record's own training pixels that OC-CCI saw too; the range of each input
    there; and how well the picoeukaryote model does at home, on the last fifth of the periods, which it did not see."""
    from scipy.stats import spearmanr

    t = I.load_table(cfg, "peuk")
    x = I.extra(cfg, "occci", t)[0]
    ok = x[BANDS].notna().all(axis=1).to_numpy()
    t, x = t[ok].reset_index(drop=True), x.loc[ok, INPUTS].reset_index(drop=True)
    models = {g: R._lgbm().fit(x, t[g]) for g in GROUPS}
    tr, te = list(I.time_parts(t["time"].to_numpy()))[-1]
    home = R._lgbm().fit(x.iloc[tr], t["peuk"].to_numpy()[tr]).predict(x.iloc[te])
    y = t["peuk"].to_numpy()[te]
    about = {"pixels": int(ok.sum()), "share": float(ok.mean()), "home_rho": float(spearmanr(home, y).statistic), "home_n": int(te.size),
             "home_first": f"{t['time'].iloc[te].min():%Y-%m-%d}", "home_last": f"{t['time'].iloc[te].max():%Y-%m-%d}"}
    return models, {c: tuple(np.nanpercentile(x[c], (0.5, 99.5))) for c in INPUTS}, about


# ---------------------------------------------------------------- scores

def runs_of(cruise: np.ndarray) -> np.ndarray:
    """A number for each run of RUN consecutive stations inside a cruise; the rows are in order of time."""
    place = pd.Series(cruise).groupby(cruise).cumcount().to_numpy() // RUN
    return pd.factorize(pd.Series(cruise).astype(str) + "/" + pd.Series(place).astype(str))[0]


def inside_cruises(xs, y, cruise, n_boot: int = 2000, seed: int = 0) -> dict:
    """Spearman's rho inside cruises for every estimate in ``xs``, and the first minus the second. Ranks are taken inside each
    cruise and pooled. Whole runs of stations are redrawn inside their own cruise, the same ones for every estimate."""
    from picopast.ship_checks import _centred

    y, cruise, run = np.asarray(y, float), np.asarray(cruise), runs_of(np.asarray(cruise))
    xs = [np.asarray(x, float) for x in xs]
    members = {c: [np.flatnonzero(run == r) for r in np.unique(run[cruise == c])] for c in pd.unique(cruise)}

    def rhos(rows: list[np.ndarray]) -> list[float]:
        b = np.concatenate([_centred(y[r]) for r in rows])
        out = []
        for x in xs:
            a = np.concatenate([_centred(x[r]) for r in rows])
            out.append(float(a @ b / np.sqrt((a @ a) * (b @ b))) if a @ a > 0 and b @ b > 0 else np.nan)
        return out

    rng = np.random.default_rng(seed)
    d = np.array([rhos([np.concatenate([m[i] for i in rng.integers(0, len(m), len(m))]) for m in members.values()]) for _ in range(n_boot)])
    main = rhos([np.concatenate(m) for m in members.values()])

    alone = {str(c): rhos([np.concatenate(m)]) for c, m in members.items()}

    def interval(v: np.ndarray) -> tuple[float, float]:
        return tuple(float(x) for x in np.nanpercentile(v, [2.5, 97.5]))

    def one(k: int) -> dict:
        lo, hi = interval(d[:, k])
        return {"rho": main[k], "lo": lo, "hi": hi, "n": int(y.size), "n_clusters": len(members), "runs": int(run.max()) + 1,
                "each": {str(c): {"rho": alone[str(c)][k], "n": int(sum(map(len, m)))} for c, m in members.items()}}

    if len(xs) == 1:
        return {"index": one(0)}
    lo, hi = interval(d[:, 0] - d[:, 1])
    return {"index": one(0), "chl": one(1), "difference": {"diff": main[0] - main[1], "diff_lo": lo, "diff_hi": hi}}


def score(m: pd.DataFrame, group: str) -> dict:
    c = N.CELLS[group]
    q = m[np.isfinite(m[group]) & np.isfinite(m["chl"]) & m[c].notna()]
    return inside_cruises((q[group], q["chl"]), q[c], q["cruise"])


def together(m: pd.DataFrame, group: str) -> dict:
    """All stations ranked as one list, so the seasons count as well."""
    c = N.CELLS[group]
    q = m[np.isfinite(m[group]) & np.isfinite(m["chl"]) & m[c].notna()]
    run = runs_of(q["cruise"].to_numpy())
    return {"index": spearman_bootstrap(q[group], q[c], run), "chl": spearman_bootstrap(q["chl"], q[c], run),
            "difference": paired_spearman_difference(q[group], q["chl"], q[c], run)}


def prediction(m: pd.DataFrame) -> dict:
    """Written down before the comparison: where the satellite sees clearly different water, the ships confirm the order."""
    from picopast.ship_checks import rank_agreement, spread

    c, rows = N.CELLS["peuk"], []
    for cruise, z in m.dropna(subset=["peuk", c]).groupby("cruise", sort=False):
        rows.append({"cruise": cruise, "satellite": float(10 ** np.subtract(*np.percentile(z["peuk"], [90, 10]))), "ship": spread(z[c])["ratio"],
                     "rho": rank_agreement(z["peuk"], z[c]), "n": len(z)})
    use = [r for r in rows if r["n"] >= FEW]
    wide, narrow = ([r["rho"] for r in use if (r["satellite"] >= WIDE) == w] for w in (True, False))
    a, b = (float(np.median(v)) if v else None for v in (wide, narrow))
    return {"cruises": rows, "wide": a, "narrow": b, "n_wide": len(wide), "n_narrow": len(narrow),
            "borne_out": None if not wide else bool(a >= BORNE_OUT and (b is None or a > b))}


def run(cfg: Config, taught: tuple[dict, dict] | None = None) -> dict | None:
    """A6. None until ``fetch`` has finished. ``taught``: Suomi NPP's colour models of A5, if they are at hand."""
    from picopast.ship_checks import spread
    from picopast.tara_check import colour_models as npp_models

    s = stations(cfg)
    if missing(cfg, s):
        return None
    models, ranges, about = colour_models(cfg)
    m = matchups(cfg, s, models, ranges)
    seen = m[m["n_valid"] > 0].reset_index(drop=True)
    least = cfg["matchup"]["min_valid_px"]
    res = {"profiles": int(s["profiles"].sum()), "stations": len(s), "matched": len(seen), "model": about, "outside": int((seen["n_inside"] < least).sum()),
           "deep": int((seen["bottom_m"] > DEEP).sum()), "periods_used": {int(k): int(v) for k, v in seen["period"].value_counts().items()},
           "first": f"{s['time_utc'].min():%Y-%m-%d}", "last": f"{s['time_utc'].max():%Y-%m-%d}", "groups": {}}
    for g in GROUPS:
        r = {"all": score(seen, g), "together": together(seen, g), "deep": score(seen[seen["bottom_m"] > DEEP], g),
             "inside": score(seen[seen["n_inside"] >= least], g), "ship": spread(seen[N.CELLS[g]].dropna())}
        if g == "peuk":
            r["verdict"] = climatology_verdict(r["all"]["index"], cfg["trust_gate"]["climatology_pattern"])[0].replace("pattern ", "")
        res["groups"][g] = r
    q = seen.dropna(subset=["chl", "chl_ship"])
    res["control"] = inside_cruises((q["chl"],), q["chl_ship"], q["cruise"])["index"]
    res["prediction"] = prediction(seen)
    npp, npp_range = taught or npp_models(cfg)
    last = matchups(cfg, s[s["cruise"] == NPP].reset_index(drop=True), {"peuk": npp["peuk"]}, npp_range, seen_by_npp)
    last = last[last["n_valid"] > 0].reset_index(drop=True)
    res["npp"] = score(last, "peuk") if len(last) >= FEW else {"n": len(last)}
    OUT.mkdir(parents=True, exist_ok=True)
    seen.to_csv(OUT / "matchups_south_china_sea.csv", index=False)
    return res | {"matrices": matrices(seen)}


def matrices(m: pd.DataFrame) -> list[dict]:
    """High or low against the middle station of the same cruise, chlorophyll as the rival."""
    from picopast.ship_checks import high

    out = []
    for g, name in (("peuk", "picoeukaryotes"), ("syn", "Synechococcus (exploratory)"), ("pro", "Prochlorococcus (exploratory)")):
        q = m[np.isfinite(m[g]) & np.isfinite(m["chl"]) & (m[N.CELLS[g]] > 0)].reset_index(drop=True)
        up = {k: high(q[k], q["cruise"]) for k in (N.CELLS[g], g, "chl")}
        x = matrix(f"South China Sea, 2006–2012, {name}", "ships", up[N.CELLS[g]], up[g], runs_of(q["cruise"].to_numpy()), yes="above the middle station",
                   truth="cells counted on ships", guess="colour rule learned in the two Indian seas, seen by OC-CCI", unit="stations",
                   blocks="runs of ten stations", strata=q["cruise"].to_numpy(), rivals={"chlorophyll alone": up["chl"]},
                   note="South China Sea: seven cruises before PACE, high or low against the middle station of the same cruise. It tests the colour rule, "
                        "not our maps.")
        out.append(vars(x) | {"base": x.base, "constant": x.constant})
    return out
