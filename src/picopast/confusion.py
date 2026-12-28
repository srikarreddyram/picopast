"""Confusion matrices for everything in the project that says yes or no.

Rules: ``docs/accuracy_preregistration.md``, Part D (committed 2026-12-28 before any of them was computed). They are
descriptive: no pass or fail. Every matrix names what counts as "yes", what is taken as true and what that truth is.
Intervals resample the blocks of the result the matrix belongs to (periods, places, storms, cruises).

``picopast confusion`` writes ``docs/reports/confusion_matrices.md``, its figures and ``data/interim/accuracy/confusion.json``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config

OUT = Path("data/interim/accuracy")
N_BOOT, SEED = 2000, 0
SCORES = ("right", "balanced", "hit", "no_caught", "precision", "f1", "mcc")
#: the two ends of the scale: 0 (or 0.5) for guessing, 1 for a perfect answer
NAMES = {"right": "Share right", "balanced": "Balanced share right", "hit": "Yes found", "no_caught": "No found",
         "precision": "Yes that was true", "f1": "F1", "mcc": "Matthews' correlation"}


# ---------------------------------------------------------------- counts and scores

def tally(truth, guess, block=None) -> np.ndarray:
    """(block, 4) counts of true yes, false yes, missed yes and true no; missing values are left out."""
    y, p = np.asarray(truth, float).ravel(), np.asarray(guess, float).ravel()
    ok = np.isfinite(y) & np.isfinite(p)
    y, p = y[ok] > 0.5, p[ok] > 0.5
    b = np.zeros(y.size, int) if block is None else np.unique(np.asarray(block).ravel()[ok], return_inverse=True)[1]
    kind = np.where(p, np.where(y, 0, 1), np.where(y, 2, 3))
    n = int(b.max()) + 1 if b.size else 1
    return np.bincount(b * 4 + kind, minlength=4 * n).reshape(n, 4).astype(float)


def scores(c: np.ndarray) -> dict:
    """The seven scores of (..., 4) counts; NaN where one is not defined."""
    tp, fp, fn, tn = np.moveaxis(np.asarray(c, float), -1, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        hit, no = tp / (tp + fn), tn / (tn + fp)
        return {"right": (tp + tn) / (tp + fp + fn + tn), "balanced": (hit + no) / 2, "hit": hit, "no_caught": no,
                "precision": tp / (tp + fp), "f1": 2 * tp / (2 * tp + fp + fn),
                "mcc": (tp * tn - fp * fn) / np.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))}


def draws(n_blocks: int, n_boot: int = N_BOOT, seed: int = SEED, strata=None) -> np.ndarray:
    """(1 + n_boot, blocks) multiplicities: row 0 is the data, the rest redraw the blocks (inside `strata` if given)."""
    rng, out = np.random.default_rng(seed), np.zeros((n_boot, n_blocks))
    groups = [np.arange(n_blocks)] if strata is None else [np.flatnonzero(strata == s) for s in np.unique(strata)]
    for g in groups:
        for i in range(n_boot):
            out[i, g] = np.bincount(rng.integers(0, g.size, g.size), minlength=g.size)
    return np.vstack([np.ones(n_blocks), out])


@dataclass
class Matrix:
    """One yes-or-no result. ``counts`` holds true yes, false yes, missed yes, true no."""
    name: str
    part: str                        # the section of the report it belongs to
    yes: str
    truth: str
    guess: str
    unit: str
    counts: list
    score: dict
    blocks: str = ""
    n_blocks: int = 0
    note: str = ""
    rivals: dict = field(default_factory=dict)      # name -> share right of a simpler guess

    @property
    def n(self) -> float:
        return float(sum(self.counts))

    @property
    def base(self) -> float:
        """How often the true answer is yes."""
        return (self.counts[0] + self.counts[2]) / self.n

    @property
    def constant(self) -> float:
        """Share right when the commoner answer is always given."""
        return max(self.base, 1 - self.base)


def matrix(name: str, part: str, truth_values, guess_values, block, *, yes: str, truth: str, guess: str, unit: str,
           blocks: str, note: str = "", rivals: dict | None = None, n_boot: int = N_BOOT, strata=None) -> Matrix:
    """Build one matrix with 95% intervals. `rivals` are other guesses for the same truth. With `strata` (one label per
    value) blocks are redrawn inside their own stratum, as stations are inside cruises."""
    y, p, b = (np.asarray(x).ravel() for x in (truth_values, guess_values, block))
    t = tally(y, p, b)
    s = None
    if strata is not None:
        ok = np.isfinite(y.astype(float)) & np.isfinite(p.astype(float))
        s = pd.Series(np.asarray(strata).ravel()[ok]).groupby(b[ok]).first().to_numpy()
    got = scores(draws(len(t), n_boot, strata=s) @ t)
    score = {}
    for k, v in got.items():
        d = v[1:][np.isfinite(v[1:])]
        lo, hi = np.percentile(d, [2.5, 97.5]) if d.size > 100 and len(t) > 1 else (np.nan, np.nan)
        score[k] = {"estimate": float(v[0]), "lo": float(lo), "hi": float(hi)}
    ok = np.isfinite(p.astype(float))
    simple = {k: {q: float(scores(tally(y[ok], np.asarray(r).ravel()[ok])[0])[q]) for q in ("right", "balanced")}
              for k, r in (rivals or {}).items()}
    return Matrix(name, part, yes, truth, guess, unit, t.sum(axis=0).tolist(), score, blocks, len(t), note, simple)


def thirds(truth_values, guess_values, lo_hi_truth, lo_hi_guess) -> np.ndarray:
    """3 x 3 counts (rows: true low, middle, high; columns: the guess)."""
    y, p = np.asarray(truth_values, float).ravel(), np.asarray(guess_values, float).ravel()
    ok = np.isfinite(y) & np.isfinite(p)
    a, b = np.searchsorted(lo_hi_truth, y[ok], side="right"), np.searchsorted(lo_hi_guess, p[ok], side="right")
    return np.bincount(a * 3 + b, minlength=9).reshape(3, 3)


# ---------------------------------------------------------------- 1. the forecast

def forecast(cfg: Config, lead: int, d: dict | None = None) -> list[Matrix]:
    """The published model on its own test years, as saved by ``picopast habitat-forecast``."""
    import lightgbm as lgb

    from picopast import habitat as H
    from picopast import habitat_forecast as F

    d = d or F.load(cfg)
    te = F.testing(d, lead)
    p = lgb.Booster(model_file=str(H.OUT / f"zone_model_h{lead}.txt")).predict(te["X"], num_threads=6)
    y, t, c = te["y"], te["target"], te["cell"]
    block = (t - t.min()) // F.BLOCK
    month = d["starts"].month.to_numpy()[t]
    sea, four = H.sea_of(d["lon"])[c], H.four_seasons(month)
    kw = {"yes": "hospitable", "truth": "what the satellite showed", "unit": "cells of 0.25°, 2020–2026",
          "blocks": "64-day blocks", "guess": f"the forecast made {8 * lead} days ahead"}
    label = f"{8 * lead} days ahead"

    def make(name, m, part, **more):
        r = {"the season alone": te["climatology"][m] >= 0.5, "same as last seen": te["persistence"][m] >= 0.5}
        return matrix(name, part, y[m], p[m] >= 0.5, block[m], rivals=r, **{**kw, **more})

    every = np.ones(len(y), bool)
    out = [make(f"Forecast, {label}", every, "forecast")]
    detail = {**{s: sea == s for s in H.SEAS}, **{s: four == s for s in ("winter", "pre-monsoon", "SW monsoon", "post-monsoon")},
              "in heatwave water": d["hw"][t, c] >= H.storms.HOT,
              "within 32 days and 300 km of a cyclone": d["since"][t, c] <= 32}
    return out + [make(f"{label}: {k}", m, "forecast detail") for k, m in detail.items()]


# ---------------------------------------------------------------- 2. the record against PACE

def record_predictions(cfg: Config, group: str, refresh: bool = False) -> pd.DataFrame:
    """Out-of-sample estimates of the record's model (no sea temperature), on the folds of ``climate.score_sst_free``."""
    from picopast import reconstruct as R
    from picopast.grid import block_id
    from picopast.splits import spatial_block_folds, temporal_holdout

    out = OUT / f"record_{group}.parquet"
    if out.exists() and not refresh:
        return pd.read_parquet(out)
    table = pd.read_parquet(cfg.path("interim") / "reconstruct" / "training_snpp_operational.parquet")
    d = table[np.isfinite(table[group])].reset_index(drop=True)
    y, feats = d[group].to_numpy(), [f for f in R.FEATURES["A"] if f != "sst"]
    folds = {"places": list(spatial_block_folds(d["lat"].values, d["lon"].values, 5, cfg["grid"]["block_deg"])),
             "months": [temporal_holdout(d["time"].values, cfg["periods"]["temporal_holdout_months"])]}
    parts = []
    for kind, ff in folds.items():
        for tr, te in ff:
            low, middle, high = np.percentile(y[tr], [100 / 3, 50, 200 / 3])
            parts.append(pd.DataFrame({
                "kind": kind, "lat": d["lat"].values[te], "lon": d["lon"].values[te], "time": d["time"].values[te], "truth": y[te],
                "guess": R._lgbm().fit(d.loc[tr, feats], y[tr]).predict(d.loc[te, feats]),
                "season": R.SeasonalClimatology().fit(d.iloc[tr], y[tr]).predict(d.iloc[te]),
                "low": low, "middle": middle, "high": high}))
    r = pd.concat(parts, ignore_index=True)
    r["place"] = block_id(r["lat"], r["lon"], cfg["grid"]["block_deg"])
    r["run"] = pd.factorize(r["time"], sort=True)[0] // 4
    out.parent.mkdir(parents=True, exist_ok=True)
    r.to_parquet(out, index=False)
    return r


GROUPS = {"peuk": "picoeukaryotes", "syn": "Synechococcus (exploratory)", "pro": "Prochlorococcus (exploratory)"}


def record(cfg: Config, group: str) -> tuple[list[Matrix], dict]:
    from picopast import habitat as H

    r, out, three = record_predictions(cfg, group), [], {}
    for kind, block, blocks, words in (("months", "run", "32-day blocks", "six months it never saw"),
                                       ("places", "place", "2° blocks", "places it never saw")):
        q = r[r["kind"] == kind]
        kw = {"yes": "above the middle value", "truth": "PACE estimate (a model, not a count)",
              "guess": "the record's model, from VIIRS colour, without sea temperature", "unit": "pixels of 4.6 km", "blocks": blocks}

        def make(name, z, part, block=block, kw=kw):
            return matrix(name, part, z["truth"] > z["middle"], z["guess"] > z["middle"], z[block],
                          rivals={"the season alone": z["season"] > z["middle"]}, **kw)

        out.append(make(f"Record, {GROUPS[group]}: {words}", q, "record"))
        if group == "peuk":
            sea = H.sea_of(q["lon"])
            out += [make(f"{s}: {words}", q[sea == s], "record detail") for s in H.SEAS]
        n = np.zeros((3, 3), int)
        for (lo, hi), z in q.groupby(["low", "high"]):
            n += thirds(z["truth"], z["guess"], (lo, hi), (lo, hi))
        three[kind] = n.tolist()
    return out, three


# ---------------------------------------------------------------- 3 and 4. two satellites, two measures

def two_zones(cfg: Config) -> list[Matrix]:
    """The zone from SNPP against NOAA-20's, and from chlorophyll against the index, on the study cells."""
    from picopast import habitat as H

    starts, _ = H.calendar()
    main, lat, lon = H.load_record(cfg, "peuk_nosst", starts)
    cells = H.study_cells(lat, lon, np.isfinite(main).any(axis=0), H.primary_points(cfg))
    late, base = np.asarray(starts >= pd.Timestamp("2018-01-01")), H.baseline_mask(starts)

    def zone(name, mask, only=None):
        x, _, _ = H.load_record(cfg, name, starts)
        if only is not None:
            x = np.where(only[:, None, None], x, np.nan)
        return H.zone(x, cells, lon, starts, mask)["I"][:, cells]

    period = np.broadcast_to(np.arange(len(starts))[:, None], (len(starts), int(cells.sum())))
    sea = np.broadcast_to(H.sea_of(np.broadcast_to(lon, cells.shape)[cells]), period.shape)
    a, b = zone("peuk_main", late, late), zone("peuk_noaa20", late, late)
    index, chl = H.zone(main, cells, lon, starts, base)["I"][:, cells], zone("chl", base)
    unit = "cells of 0.25°, 8-day periods"
    out = [matrix("Two satellites, 2018–2026", "two measures", b, a, period // 8, yes="hospitable",
                  truth="NOAA-20's record (another satellite)", guess="Suomi NPP's record", unit=unit, blocks="64-day blocks",
                  note="Both records use sea temperature here, because NOAA-20's was built that way.")]
    years = np.broadcast_to(starts.year.to_numpy()[:, None], period.shape)
    for name, m in (("Index and chlorophyll, both seas", np.ones(period.shape, bool)),
                    *((f"Index and chlorophyll, {s}", sea == s) for s in H.SEAS)):
        out.append(matrix(name, "two measures", np.where(m, index, np.nan), np.where(m, chl, np.nan), years, yes="hospitable",
                          truth="zone from the picoeukaryote index", guess="zone from chlorophyll", unit=unit, blocks="calendar years",
                          note="Neither is the truth. A low share means the index says something chlorophyll does not."))
    return out


# ---------------------------------------------------------------- 5. ship counts

def ships(cfg: Config) -> list[Matrix]:
    """Check C: is a station on the high side in the counts also on the high side in the satellite estimate?"""
    out = []
    for g, name in GROUPS.items():
        m = pd.read_csv(cfg.path("interim") / f"matchups_check_c_{g}_operational.csv").dropna(subset=["sat_value", f"{g}_cells_ml"])
        y, x = m[f"{g}_cells_ml"], m["sat_value"]
        out.append(matrix(f"Ship counts of 1993–2005, {name}", "ships", y > y.median(), x > x.median(), m["cruise"],
                          yes="above the middle station", truth="cells counted on ships", unit="stations", blocks="cruises",
                          guess="PACE estimate for the same calendar month, 2024–2026",
                          note="Two decades apart: this tests places and seasons, not days."))
    return out


# ---------------------------------------------------------------- 6 and 7. the stress model and the monthly forecast

def stress_model() -> list[Matrix]:
    """Bad conditions after a storm (demand-stressed or squeezed), each storm predicted by a model that never saw it."""
    from picopast import stress_model as S

    depth = Path("data/interim/heatwave_depth/points_depth.parquet")
    h = pd.read_parquet(depth) if depth.exists() else None
    if h is not None:
        h = h[h["basin"] != "South Indian Ocean"]
    d = S.table(pd.read_parquet(S.OUT / "points.parquet"), h, "q2").dropna(subset=["bad_post"]).reset_index(drop=True)
    p, rate = np.full(len(d), np.nan), np.full(len(d), np.nan)
    for sid in d["sid"].unique():
        te = (d["sid"] == sid).to_numpy()
        p[te] = S.fit_predict_class(d[~te], d[te], "bad_post", S.features())["lgbm"]
        rate[te] = d.loc[~te, "bad_post"].mean()
    late = (d["year"] >= 2020).to_numpy()
    q = S.fit_predict_class(d[~late], d[late], "bad_post", S.features())["lgbm"]
    kw = {"yes": "bad conditions after the storm", "truth": "energy-stress regime from satellite data", "unit": "storm points",
          "guess": "the stress model at 50%", "blocks": "storms",
          "note": "This model failed its own test and is not used for any claim. The regime is a hypothesis about food "
                  "supply and demand, not a measured effect on animals."}
    before = d["bad_pre"].fillna(pd.Series(rate, index=d.index)).to_numpy(float) >= 0.5
    return [matrix("Energy-stress model, each storm left out", "stress", d["bad_post"], p >= 0.5, d["sid"],
                   rivals={"same as before the storm": before}, **kw),
            matrix("Energy-stress model, storms of 2020–2026", "stress", d.loc[late, "bad_post"], q >= 0.5, d.loc[late, "sid"],
                   rivals={"same as before the storm": before[late]}, **kw)]


def monthly(cfg: Config) -> list[Matrix]:
    f = pd.read_csv(cfg.path("interim") / "forecast" / "study_box_forecasts.csv", parse_dates=["target"])
    out = []
    for lead, g in f.groupby("lead"):
        g = g.sort_values("target")
        block = ((g["target"].dt.year - g["target"].dt.year.min()) * 12 + g["target"].dt.month - 1) // 3
        out.append(matrix(f"Whole box, {lead} month{'s' if lead > 1 else ''} ahead", "monthly", g["obs"] > 0, g["ridge"] > 0, block,
                          yes="index above normal", truth="the record", guess="the monthly forecast", unit="months, 2018–2026",
                          blocks="quarters", rivals={"same as this month": g["pers"] > 0},
                          note="This forecast failed its own test on the last twelve months and is not used."))
    return out


# ---------------------------------------------------------------- everything

def run(cfg: Config) -> dict:
    from picopast import habitat_forecast as F

    d = F.load(cfg)
    out: list[Matrix] = []
    for lead in F.LEADS:
        out += forecast(cfg, lead, d)
    three = {}
    for g in GROUPS:
        m, three[g] = record(cfg, g)
        out += m
    out += two_zones(cfg) + ships(cfg) + stress_model() + monthly(cfg)
    res = {"matrices": [vars(m) | {"base": m.base, "constant": m.constant} for m in out], "thirds": three}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "confusion.json").write_text(json.dumps(res, indent=1, default=float))
    return res
