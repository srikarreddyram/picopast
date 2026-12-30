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


# ---------------------------------------------------------------- attempts to break it (post hoc)

def held(x: np.ndarray, use: np.ndarray) -> np.ndarray:
    """0, 1, 2: the third of ``x`` among the cell-periods in ``use`` (0 elsewhere; they do not enter)."""
    cuts = np.percentile(x[use & np.isfinite(x)], [100 / 3, 200 / 3])
    return np.where(use & np.isfinite(x), np.searchsorted(cuts, np.nan_to_num(x), side="left"), 0)


def checks(cfg: Config | None = None, n_boot: int = C.N_BOOT) -> dict:
    """Looked at after the result: is it the salt, or something else that differs between the fresh and the salty side of the Bay?"""
    from picopast import habitat_ocean as O

    cfg = cfg or load_config()
    d = C.inputs(cfg)
    sc, cells = C.scene_for(d), d["cells"]
    Y, W = len(sc["years"]), C.year_weights(len(sc["years"]), n_boot)
    z = H.zone(d["values"], cells, d["lon"], d["starts"], d["base"])
    chl, _, _ = H.load_record(cfg, "chl", d["starts"])
    fields = {"zone": z["A"], "chlorophyll zone": H.zone(chl, cells, d["lon"], d["starts"], d["base"])["A"]}
    sss, bay = O.build(cfg)["sss"].values[:, cells], sc["cell_sea"] == 1
    season = pd.Series(H.four_seasons(d["starts"].month)).map({s: i for i, s in enumerate(C.FOUR)}).to_numpy(int)
    area, hw = sc["area"][cells], sc["hw_cells"]
    hot, normal = hw >= storms.HOT, hw < storms.NORMAL
    t, _ = thirds_by_season(sss, season, bay)
    base = np.broadcast_to(season[:, None], hw.shape)
    la, lo = np.meshgrid(d["lat"], d["lon"], indexing="ij")
    land = ~d["is_ocean"]
    coast = np.min([storms.haversine_km(a, b, la[cells], lo[cells]) for a, b in zip(la[land], lo[land])], axis=0)
    wide = {"normal share of hospitable water": z["F"][z["slot"]][:, cells], "latitude": np.broadcast_to(la[cells], hw.shape),
            "distance from land": np.broadcast_to(coast, hw.shape)}
    use = np.broadcast_to(bay, hw.shape) & (hot | normal)
    out = {}

    def sums_of(field, g, stratum=base, n=4):
        return E.heat_sums(field[:, cells], g, sc["cell_free"], area, sc["year_of_period"], stratum, Y, n, 6)

    g = np.where((t >= 0) & (hot | normal), 2 * t + hot, -1)
    out["as planned"] = C.summary(fresh_minus_salty(*sums_of(fields["zone"], g), W))
    out["zone built from chlorophyll-a"] = C.summary(fresh_minus_salty(*sums_of(fields["chlorophyll zone"], g), W))
    for name, x in wide.items():
        out[f"{name} held within its third"] = C.summary(fresh_minus_salty(*sums_of(fields["zone"], g, base + 4 * held(x, use), 12), W))
    # strong heatwaves only against normal water, weak ones only against normal water: each third of strength by itself
    power = E.thirds(E.heat_measures(cfg, d)["strength"], hot & bay)[0]
    parts = []
    for i in range(3):
        parts.append(fresh_minus_salty(*sums_of(fields["zone"], np.where(hot & (power != i), -1, g)), W))
        out[f"{('weakest', 'middle', 'strongest')[i]} third of heatwaves only"] = C.summary(parts[-1])
    s, w = sums_of(fields["zone"], g)                                                     # inside one year at a time
    m = C.mean_of(s, w)
    gap, k = (m[:, 1] - m[:, 0]) - (m[:, 5] - m[:, 4]), w[:, [0, 1, 4, 5]].min(axis=1)
    k = np.where(np.isfinite(gap), k, 0.0)
    out["only within the same year"] = C.summary(C.mean_of((W @ (np.nan_to_num(gap) * k)).sum(axis=1), (W @ k).sum(axis=1)))
    # the heatwaves moved to a wrong year, the salinity left where it is
    moved = []
    for n in range(1, 15):
        h, c = np.roll(hot, 46 * n, axis=0), np.roll(normal, 46 * n, axis=0)
        moved.append(float(fresh_minus_salty(*sums_of(fields["zone"], np.where((t >= 0) & (h | c), 2 * t + h, -1)), W[:1])[0]))
    describe = {n: [float(np.nanmedian(x[(t == i) & hot])) for i in range(3)] for n, x in wide.items()}
    path = OUT / "fresh_lid.json"
    res = json.loads(path.read_text())
    if abs(res["O1"]["test"]["estimate"] - out["as planned"]["estimate"]) > 1e-9:
        raise ValueError("the checks do not start from the published result")
    res["post_hoc"] = {"checks": out, "moved": moved, "water": describe}
    path.write_text(json.dumps(res, indent=1, default=float))
    return res["post_hoc"]
