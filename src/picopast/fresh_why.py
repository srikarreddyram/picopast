"""Why is the fresh part of the Bay of Bengal sheltered: a lid that is there anyway, or water below that stays cool?

Rules: ``docs/accuracy_preregistration.md``, Part R, written before layering or the temperature at 100 m was split by salinity in
heatwaves. Part of ``picopast fresh-lid``.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import floats as F
from picopast import fresh_early as Q
from picopast import fresh_floats as P
from picopast import habitat_compare as C
from picopast.config import Config, load_config
from picopast.final_test import holm
from picopast.fresh_lid import OUT

DEEP, LEAST = 60.0, 0.01                         # m; kg m-3


def layers(p: np.ndarray, t: np.ndarray, s: np.ndarray) -> dict:
    """Layering (log10 of the density at 60 m minus that at 10 m) and the barrier layer in metres; NaN where the profile has a hole."""
    from picopast.heatwave_depth import REF_DEPTH, ild, rho0, value_at

    none = {"layering": np.nan, "barrier": np.nan}
    ok = np.isfinite(p) & np.isfinite(t) & np.isfinite(s)
    p, t, s = p[ok], t[ok], s[ok]
    order = np.argsort(p, kind="stable")
    p, t, s = p[order], t[order], s[order]
    if p.size < 5 or p[-1] < DEEP or np.diff(p[p <= DEEP + F.MAX_GAP]).max(initial=0) > F.MAX_GAP:
        return none
    rho = rho0(s, t)
    a, b = value_at(p, rho, REF_DEPTH), value_at(p, rho, DEEP)
    thick = ild(p, t) - F.mixed_layer(p, t, s)
    return {"layering": float(np.log10(max(b - a, LEAST))) if np.isfinite(a) and np.isfinite(b) else np.nan, "barrier": float(thick) if np.isfinite(thick) else np.nan}


def of_float(job) -> pd.DataFrame:
    """The layers of the wanted cycles of one float, with the values and quality marks Part I uses."""
    import xarray as xr

    path, want = job
    rows = []
    with xr.open_dataset(path, decode_times=False) as ds:
        ds = ds[[v for v in ds.data_vars if v.split("_")[0] in ("PRES", "TEMP", "PSAL", "JULD") and not v.endswith("_ERROR")]].load()
        when = (pd.Timestamp("1950-01-01") + pd.to_timedelta(ds["JULD"].values, unit="D"))

        def field(name, i):
            for v in (f"{name}_ADJUSTED", name):
                if v in ds and np.isfinite(ds[v].values[i]).any():
                    return np.where(np.isin(ds[f"{v}_QC"].values[i].astype(str), F.GOOD), ds[v].values[i], np.nan).astype(float)
            return np.full(ds["PRES"].shape[1], np.nan)

        for i in np.flatnonzero(when.isin(want)):
            rows.append({"wmo": Path(path).name.split("_")[0], "time": when[i], **layers(ds["PRES"].values[i].astype(float), field("TEMP", i), field("PSAL", i))})
    return pd.DataFrame(rows, columns=["wmo", "time", "layering", "barrier"])


def with_layers(cfg: Config, q: pd.DataFrame, workers: int = 5) -> pd.DataFrame:
    folder = cfg.path("raw") / F.FOLDER
    jobs = [(folder / f"{w}_Sprof.nc", list(z["time"])) for w, z in q.groupby("wmo")]
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        got = pd.concat(pool.map(of_float, jobs)).drop_duplicates(["wmo", "time"])
    out = q.merge(got, on=["wmo", "time"], how="left")
    if len(out) != len(q):
        raise ValueError("a profile was found twice")
    return out


def reading(r1: dict, r2: dict) -> str:
    lid, deep = (bool(r["clear"] and r["estimate"] < 0) for r in (r1, r2))
    return {(True, False): "the lid fits, the rival does not", (False, True): "the rival fits, the lid does not", (True, True): "both fit",
            (False, False): "no explanation is shown"}[lid, deep]


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    from picopast import habitat_ocean as O

    cfg = cfg or load_config()
    q = with_layers(cfg, P.with_thirds(cfg, pd.read_parquet(F.OUT / "profiles_beside.parquet")))
    other, water = P.states(cfg, q), {}
    p = {}
    for m in ("layering", "barrier"):
        real = P.steps(q, m, n_boot)
        chance = np.array([P.steps(q.assign(heat=h)[np.isfinite(h)].reset_index(drop=True), m, 1)[0] for h in other.values()])
        water[m] = {"steps": [P.quoted(real[:, i], chance[:, i]) for i in range(3)], "difference": P.quoted(real[:, 0] - real[:, 2], chance[:, 0] - chance[:, 2]),
                    "normal": [float(q.loc[(q["third"] == i) & (q["heat"] == 0), m].median()) for i in range(3)],
                    "profiles": [int(np.isfinite(q.loc[(q["third"] == i) & (q["heat"] == 1), m]).sum()) for i in range(3)]}
        p[m] = F.summary(real[:, 0] - real[:, 2])["p"]
    own, ocean = C.inputs(cfg), O.build(cfg)
    salt = Q.usual_salinity(ocean["sss"].values, own["starts"])
    odd = {k: O.anomaly(ocean[k].values, own["starts"], own["base"]) for k in ("t100", "mld")}
    maps = {k: Q.split(own, salt, field=x) for k, x in odd.items()}
    zone = {"as in Part O": Q.split(own, salt), "temperature at 100 m held": Q.split(own, salt, held=odd["t100"]), "mixed-layer depth held": Q.split(own, salt, held=odd["mld"])}
    r1, r2 = water["layering"]["difference"], maps["t100"]["difference"]
    adjusted = holm({"R1": p["layering"], "R2": maps["t100"]["p"]})
    for k, r in (("R1", r1), ("R2", r2)):
        r.update(holm_p=adjusted[k], clear=bool(adjusted[k] < 0.05 and (r["lo"] > 0 or r["hi"] < 0)))
    first = zone["as in Part O"]["difference"]["estimate"]
    res = {"reading": reading(r1, r2), "floats": water, "maps": maps, "zone": zone,
           "left": {k: v["difference"]["estimate"] / first for k, v in zone.items() if k != "as in Part O"}}
    (OUT / "fresh_why.json").write_text(json.dumps(res, indent=1, default=float))
    return res
