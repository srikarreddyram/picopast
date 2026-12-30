"""Does the index rank real cells in the Bay of Bengal? Ship counts of June 2018 and August-September 2015.

Rules: ``docs/accuracy_preregistration.md``, Part A7, written before any of these counts was read. Counts: Grone et al. (2024), CC BY-NC; the file
is fetched by hand from the publisher's page and stays out of the repository.

    picopast bay-counts [--report-only]
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import ship_checks as S
from picopast.config import Config, load_config
from picopast.insitu import new_counts as N

FILE = "bob_2015_2018/emi16605-sup-0002-datas2.xlsx"
SHA256 = "a0ee5341ee215cf7b06dc209e9df3589ee7153786a44e29024f8de7d969e075c"
DOI = "https://doi.org/10.1111/1462-2920.16605"
OUT = Path("data/interim/accuracy/bay_counts")
RUN = 5


# ---------------------------------------------------------------- the counts

def _column(d: pd.DataFrame, start: str) -> pd.Series:
    """The one column whose heading starts with ``start``."""
    hit = [c for c in d.columns if str(c).lstrip("˚ ").startswith(start)]
    if len(hit) != 1:
        raise ValueError(f"{len(hit)} columns start with {start!r}")
    return d[hit[0]]


def tidy(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """One row per station: the shallowest bottle at 10 m or less. ``a``: Datasheet A (2018); ``b``: Datasheet B (2015 and 2018)."""
    cast = pd.to_numeric(_column(a, "CTD cast"), errors="coerce")
    new = pd.DataFrame({"cruise": N.BOB2018, "station": cast, "time_utc": pd.to_datetime(_column(a, "Date"), errors="coerce"),
                        "lat": _column(a, "Latitude"), "lon": _column(a, "Longitude"), "depth_m": _column(a, "Depth"),
                        "pro": _column(a, "Prochlorococcus"), "syn": _column(a, "Synechococcus"), "peuk": _column(a, "Picoeukaryotic")})
    new = new[cast.notna()]
    b = b[b["Layer"] == "SUR"]
    fluor = pd.to_numeric(_column(b, "Fluorescence"), errors="coerce")
    old = pd.DataFrame({"cruise": N.BOB2015, "station": b["Sample"], "time_utc": pd.NaT, "lat": b["Latitude"], "lon": b["Longitude"], "depth_m": _column(b, "Depth"),
                        "pro": _column(b, "Prochlorococcus"), "syn": _column(b, "Synechococcus"), "peuk": np.nan, "fluorescence": fluor})[b["Year"] == 2015]
    mine = b[b["Year"] == 2018]                                                          # the fluorescence of the 2018 casts is in Datasheet B only
    of = dict(zip(mine["Sample"].str.extract(r"_c(\d+)")[0].astype(int), fluor[b["Year"] == 2018]))
    new["fluorescence"] = new["station"].map(of)
    out = []
    for d in (new, old):
        for c in ("lat", "lon", "depth_m", "pro", "syn", "peuk"):
            d[c] = pd.to_numeric(d[c], errors="coerce")
        d = d[d["depth_m"] <= 10].assign(order=range((d["depth_m"] <= 10).sum())).sort_values("depth_m", kind="stable")
        out.append(d.groupby("station", as_index=False).first().sort_values("order"))
    s = pd.concat(out, ignore_index=True).rename(columns=N.CELLS)
    s["station"] = s["station"].astype(str)
    return s


def load(cfg: Config) -> pd.DataFrame:
    path = N.folder(cfg) / FILE
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Download 'Data S2' of {DOI} in a browser and put it there")
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"{path} is not the file the rule was written for")
    return tidy(pd.read_excel(path, "Datasheet A", header=3), pd.read_excel(path, "Datasheet B", header=2))


# ---------------------------------------------------------------- the statistic

def by_runs(x, y, cruise, run: int = RUN, n_boot: int = S.N_BOOT, seed: int = S.SEED) -> dict:
    """The interval of ``ship_checks.within_cruises`` with runs of stations in a row redrawn in place of single ones."""
    x, y, cruise = np.asarray(x, float), np.asarray(y, float), np.asarray(cruise)
    ok = np.isfinite(x) & np.isfinite(y)
    parts = [(x[ok & (cruise == c)], y[ok & (cruise == c)]) for c in np.unique(cruise[ok])]
    rng, d = np.random.default_rng(seed), []
    for _ in range(n_boot):
        a, b = [], []
        for p, q in parts:
            n = p.size
            i = np.concatenate([(np.arange(run) + k) % n for k in rng.integers(0, n, -(-n // run))])[:n]
            a.append(S._centred(p[i]))
            b.append(S._centred(q[i]))
        a, b = np.concatenate(a), np.concatenate(b)
        if (a @ a) > 0 and (b @ b) > 0:
            d.append((a @ b) / np.sqrt((a @ a) * (b @ b)))
    lo, hi = np.percentile(d, [2.5, 97.5]) if len(d) > 100 else (np.nan, np.nan)
    return {"lo": float(lo), "hi": float(hi)}


def agreement(x, y, cruise) -> dict:
    """rho with both intervals; the wider one is quoted where the two disagree about 0."""
    r = S.within_cruises(x, y, cruise)
    runs = by_runs(x, y, cruise)

    def off(i):
        return bool(i["lo"] > 0 or i["hi"] < 0)
    r["runs"] = runs
    r["quoted"] = max(({"lo": r["lo"], "hi": r["hi"]}, runs), key=lambda i: i["hi"] - i["lo"]) if off(r) != off(runs) else {"lo": r["lo"], "hi": r["hi"]}
    return r


# ---------------------------------------------------------------- the run

def run(cfg: Config | None = None) -> dict:
    cfg = cfg or load_config()
    every = load(cfg)
    s, about = S.record_matchups(cfg, stations=every)
    rows = []
    for g, kind, _ in S.RECORD_ROWS:
        for cruise, z in s.groupby("cruise"):
            if z[N.CELLS[g]].notna().any():
                rows.append({"group": g, "estimate": kind, "cruise": cruise, **agreement(z[kind], z[N.CELLS[g]], z["cruise"])})
    for g in ("syn", "pro"):                                                             # exploratory: chlorophyll for the other two groups
        rows += [{"group": g, "estimate": "chl", "cruise": c, **agreement(z["chl"], z[N.CELLS[g]], z["cruise"])} for c, z in s.groupby("cruise")]
    A3, sk = (pd.read_csv(S.OUT / f"matchups_{n}.csv") for n in ("2015_2019", "indian_cruises"))
    new, c = s[s["cruise"] == N.BOB2018], N.CELLS["peuk"]
    both = pd.concat([A3, sk[sk["cruise"] == N.SK374], new], ignore_index=True)
    res = {"about": about, "stations": every.groupby("cruise").size().to_dict(), "rows": rows,
           "pooled": {k: agreement(both[k], both[c], both["cruise"]) for k in ("index", "chl")},
           "before": S.within_cruises(A3["index"], A3[c], A3["cruise"]),
           "control": {str(k): agreement(z["chl"], z["fluorescence"], z["cruise"]) for k, z in s.groupby("cruise")},
           "spread": {str(k): {g: S.spread(z[N.CELLS[g]]) for g in S.GROUPS if z[N.CELLS[g]].notna().any()} for k, z in s.groupby("cruise")},
           "index_range": {str(k): [float(z["index"].min()), float(z["index"].max())] for k, z in s.groupby("cruise") if z["index"].notna().any()},
           "chl_range": {str(k): [float(10 ** z["chl"].min()), float(10 ** z["chl"].max())] for k, z in s.groupby("cruise") if z["chl"].notna().any()}}
    OUT.mkdir(parents=True, exist_ok=True)
    s.to_csv(OUT / "matchups.csv", index=False)
    (OUT / "bay_counts.json").write_text(json.dumps(res, indent=1, default=float))
    return res
