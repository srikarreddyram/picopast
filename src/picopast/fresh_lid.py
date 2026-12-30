"""Does the fresh surface layer of the Bay of Bengal change what heatwaves take and cyclones give?

Rules: ``docs/accuracy_preregistration.md``, Part O, written before the index was split by salinity.

    picopast fresh-lid [--report-only]
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import event_size as E
from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms, stress
from picopast.config import Config, load_config
from picopast.final_test import holm

OUT = Path("data/interim/accuracy/fresh_lid")


def thirds_by_season(x: np.ndarray, season: np.ndarray, cells: np.ndarray) -> tuple[np.ndarray, list[list[float]]]:
    """0 (freshest), 1, 2 within each season for the given cells; -1 where there is no salinity. ``x`` is period x cell."""
    out, cuts = np.full(x.shape, -1), []
    for s in range(4):
        rows = season == s
        g, c = E.thirds(x[rows], np.broadcast_to(cells, x[rows].shape))
        out[rows] = g
        cuts.append(c)
    return out, cuts


def steps(s: np.ndarray, w: np.ndarray, W: np.ndarray) -> list[np.ndarray]:
    """Heatwave minus normal water in each third, per draw. Groups are 2 x third + heatwave."""
    return [E.between(s, w, W, 2 * i + 1, 2 * i) for i in range(3)]


def fresh_minus_salty(s: np.ndarray, w: np.ndarray, W: np.ndarray) -> np.ndarray:
    """The step of the freshest third minus that of the saltiest, within each season, weighted by the smallest of the four areas."""
    S, A = ([W @ v[:, g] for g in range(6)] for v in (s, w))
    m = [C.mean_of(a, b) for a, b in zip(S, A)]
    return C.weighted((m[1] - m[0]) - (m[5] - m[4]), np.min([A[0], A[1], A[4], A[5]], axis=0))


def run(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    from picopast import habitat_ocean as O

    cfg = cfg or load_config()
    d = C.inputs(cfg)
    sc, cells = C.scene_for(d), d["cells"]
    W = C.year_weights(len(sc["years"]), n_boot)
    z = H.zone(d["values"], cells, d["lon"], d["starts"], d["base"])
    zone, sd = z["A"], H.index_anomaly(d["values"], cells, d["starts"], d["base"])
    sss = O.build(cfg)["sss"].values
    odd = O.anomaly(sss, d["starts"], d["base"])
    season = pd.Series(H.four_seasons(d["starts"].month)).map({s: i for i, s in enumerate(C.FOUR)}).to_numpy(int)
    area, hw = sc["area"][cells], sc["hw_cells"]
    hot, normal = hw >= storms.HOT, hw < storms.NORMAL
    stratum = np.broadcast_to(season[:, None], hw.shape)

    def split(x, field, sea):
        t, cuts = thirds_by_season(x[:, cells], season, sc["cell_sea"] == sea)
        g = np.where((t >= 0) & (hot | normal), 2 * t + hot, -1)
        s, w = E.heat_sums(field[:, cells], g, sc["cell_free"], area, sc["year_of_period"], stratum, len(sc["years"]), 4, 6)
        return {"test": C.summary(fresh_minus_salty(s, w, W)), "steps": [C.summary(k) for k in steps(s, w, W)], "cuts": cuts,
                "hot_cell_periods": [int((np.isfinite(field[:, cells]) & sc["cell_free"] & (g == 2 * i + 1)).sum()) for i in range(3)]}

    res = {"O1": split(sss, zone, 1), "beside": {"salinity against its own normal": split(odd, zone, 1), "Arabian Sea": split(sss, zone, 0), "index (SD)": split(sss, sd, 1)}}
    v = C.disc_values(zone, sc)
    st = sc["storm"]
    usable = np.isfinite(v["storm"]["change"]) & (v["storm"]["group"] >= 0) & (st["sea"] == 1)
    before = C._at(stress.disc_means(np.where(cells, sss, np.nan).astype(np.float32), sc["storm_idx"]), st["pre"])
    n = len(st["sids"])
    salt = pd.Series(before[usable]).groupby(st["sid"][usable]).mean().reindex(range(n)).to_numpy(float)
    ref = v["storm"]["change"].copy()
    v["storm"]["change"] = np.where(usable, ref, np.nan)                                 # what the storm adds, over its discs in the Bay
    gain = C.storm_changes(v, sc)
    res["O2"] = {"test": C.spearman(salt, gain, n_boot), "per_storm": [{"sid": str(i), "salinity": float(a), "gain": float(b)}
                                                                      for i, a, b in zip(st["sids"], salt, gain) if np.isfinite(a) and np.isfinite(b)]}
    p = holm({k: res[k]["test"]["p"] for k in ("O1", "O2")})
    for k in ("O1", "O2"):
        t = res[k]["test"]
        t.update(holm_p=p[k], clear=bool(p[k] < 0.05 and (t["lo"] > 0 or t["hi"] < 0)), as_expected=bool(t["estimate"] > 0))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fresh_lid.json").write_text(json.dumps(res, indent=1, default=float))
    return res
