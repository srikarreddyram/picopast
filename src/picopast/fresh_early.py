"""Did heatwaves take less in the fresh part of the Bay of Bengal in 1997 to 2011 as well, years the finding never touched?

Rules: ``docs/accuracy_preregistration.md``, Part Q, written before the early record was split by salinity. Part of ``picopast fresh-lid``.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from picopast import early_years as Y
from picopast import event_size as E
from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms
from picopast.config import Config, load_config
from picopast.fresh_floats import quoted
from picopast.fresh_lid import OUT, fresh_minus_salty, steps, thirds_by_season
from picopast.fresh_lid import held as within


def seasons(starts) -> np.ndarray:
    return pd.Series(H.four_seasons(pd.DatetimeIndex(starts).month)).map({s: i for i, s in enumerate(C.FOUR)}).to_numpy(int)


def usual_salinity(sss: np.ndarray, starts) -> np.ndarray:
    """(season, lat, lon): the mean over all years."""
    s = seasons(starts)
    return np.stack([np.nanmean(sss[s == i], axis=0) for i in range(4)])


def split(d: dict, salt: np.ndarray, sea: int = 1, sd: bool = False, n_boot: int = C.N_BOOT, field: np.ndarray | None = None, held: np.ndarray | None = None) -> dict:
    """The heatwave step in each third of usual salinity, and the freshest minus the saltiest, for the years in ``d``. ``field``: another
    anomaly in place of the zone's (period x lat x lon). ``held``: a measure of the same shape that is kept within its own third."""
    sc, cells = C.scene_for(d) if "E_r75" in d["pts"] else C.scene(*(d[k] for k in ("starts", "ends", "lat", "lon", "cells", "pts", "fixes", "hot", "hot_days", "is_ocean", "hw"))), d["cells"]
    A = field[:, cells] if field is not None else (H.index_anomaly(d["values"], cells, d["starts"], d["base"]) if sd else H.zone(d["values"], cells, d["lon"], d["starts"], d["base"])["A"])[:, cells]
    season = seasons(d["starts"])
    t, cuts = thirds_by_season(salt[season][:, cells], season, sc["cell_sea"] == sea)
    hot, normal = sc["hw_cells"] >= storms.HOT, sc["hw_cells"] < storms.NORMAL
    stratum, area, n, strata = np.broadcast_to(season[:, None], hot.shape), sc["area"][cells], len(sc["years"]), 4
    if held is not None:
        seen = np.isfinite(held[:, cells])                               # water without the measure is left out
        hot, normal = hot & seen, normal & seen
        stratum, strata = stratum + 4 * within(held[:, cells], (t >= 0) & (hot | normal)), 12

    def sums(h, c):
        g = np.where((t >= 0) & (h | c), 2 * t + h, -1)
        return E.heat_sums(A, g, sc["cell_free"], area, sc["year_of_period"], stratum, n, strata, 6), g

    (s, w), g = sums(hot, normal)
    W = C.year_weights(n, n_boot)
    moved = [float(fresh_minus_salty(*sums(np.roll(hot, 46 * k, axis=0), np.roll(normal, 46 * k, axis=0))[0], W[:1])[0]) for k in range(1, len(d["starts"]) // 46)]
    gap = fresh_minus_salty(s, w, W)
    return {"difference": quoted(gap, moved), "p": C.summary(gap)["p"], "steps": [C.summary(x) for x in steps(s, w, W)], "cuts": cuts, "moved": moved,
            "hot_cell_periods": [int((np.isfinite(A) & sc["cell_free"] & (g == 2 * i + 1)).sum()) for i in range(3)]}


def reading(early: dict, control: dict) -> str:
    if control["difference"]["lo"] <= 0:
        return "no reading: the early record does not show the shelter in the story's own years"
    e = early["difference"]
    return "holds" if e["lo"] > 0 else "contradicts" if e["hi"] < 0 else "cannot tell"


def run(cfg: Config | None = None) -> dict:
    from picopast import habitat_ocean as O

    cfg = cfg or load_config()
    own, ds = C.inputs(cfg), Y.build(cfg)
    salt = usual_salinity(O.build(cfg)["sss"].values, own["starts"])
    late = {**own, "values": H.on_calendar(ds["peuk"].values, ds["time"].values, own["starts"])}
    early = Y.years_of(cfg, ds)
    res = {"story": split(own, salt), "control": split(late, salt), "early": split(early, salt),
           "beside": {"index (SD)": split(early, salt, sd=True), "July 2002 to 2011": split(Y.years_of(cfg, ds, Y.MANY), salt), "Arabian Sea": split(early, salt, 0)}}
    e = res["early"]["difference"]
    res["reading"] = reading(res["early"], res["control"])
    res["later_inside"] = bool(e["lo"] <= res["control"]["difference"]["estimate"] <= e["hi"])
    (OUT / "fresh_early.json").write_text(json.dumps(res, indent=1, default=float))
    return res
