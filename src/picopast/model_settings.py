"""Are the model settings right?

Rules: ``docs/accuracy_preregistration.md``, Part E (committed 2026-12-28, details settled the same day, both before any
comparison). The record's model and the forecast's model were set once and never tuned. Here other settings and other
kinds of model are compared where it is allowed: the record's inside the first 18 months of the PACE years, the
forecast's by whole years inside 2012-2019. The best record settings are then tested once against the present ones.

    picopast model-settings
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from picopast import new_inputs as N
from picopast import reconstruct as R
from picopast.config import Config

OUT = Path("data/interim/accuracy/settings")
FIRST_18 = pd.Timestamp("2025-09-04")
BETTER = 0.01                    # at least 1% lower error in both final tests
MAX_ROWS, SEED = 1_000_000, 0
PRESENT = "present settings"
SMALL = {"num_leaves": 31, "n_estimators": 200, "min_child_samples": 1000}
#: what each alternative changes in the present settings (400 trees, rate 0.05, 63 leaves, 200 per leaf)
TREES = {PRESENT: {}, "15 leaves": {"num_leaves": 15}, "31 leaves": {"num_leaves": 31}, "127 leaves": {"num_leaves": 127},
         "255 leaves": {"num_leaves": 255}, "200 trees": {"n_estimators": 200}, "800 trees": {"n_estimators": 800},
         "1,600 trees": {"n_estimators": 1600}, "1,600 slow trees": {"n_estimators": 1600, "learning_rate": 0.0125},
         "20 pixels per leaf": {"min_child_samples": 20}, "50 pixels per leaf": {"min_child_samples": 50},
         "1,000 pixels per leaf": {"min_child_samples": 1000},
         "large": {"num_leaves": 255, "n_estimators": 800, "learning_rate": 0.03, "min_child_samples": 50}, "small": SMALL}
OTHERS = ("random forest", "neural network", "ridge regression")
FORECAST = {PRESENT: {}, "15 leaves": {"num_leaves": 15}, "31 leaves": {"num_leaves": 31}, "127 leaves": {"num_leaves": 127},
            "200 trees": {"n_estimators": 200}, "800 trees": {"n_estimators": 800}, "50 cells per leaf": {"min_child_samples": 50},
            "1,000 cells per leaf": {"min_child_samples": 1000}, "small": SMALL}


def make(name: str):
    """An unfitted model for the record."""
    if name in TREES:
        return R._lgbm().set_params(**TREES[name])
    # 0.7% of the pixels lack a ratio (a band at or below 0); only the tree models accept a gap
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if name == "random forest":
        from sklearn.ensemble import RandomForestRegressor

        return RandomForestRegressor(200, max_features=1 / 3, min_samples_leaf=20, max_samples=0.3, n_jobs=6, random_state=SEED)
    if name == "neural network":
        from sklearn.compose import TransformedTargetRegressor
        from sklearn.neural_network import MLPRegressor

        net = MLPRegressor(hidden_layer_sizes=(64, 64), early_stopping=True, validation_fraction=0.1, batch_size=1024, max_iter=100,
                           random_state=SEED)
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), TransformedTargetRegressor(net, transformer=StandardScaler()))
    from sklearn.linear_model import Ridge

    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=1.0))


# ---------------------------------------------------------------- the record's model

def inner_splits(d: pd.DataFrame, block_deg: float) -> dict[str, list]:
    from picopast.splits import spatial_block_folds

    return {"places": list(spatial_block_folds(d["lat"].values, d["lon"].values, 3, block_deg)), "times": list(N.time_parts(d["time"].values, 3))}


def pooled_error(make_model, d: pd.DataFrame, y: np.ndarray, folds: list) -> float:
    sse = sum(float(np.sum((make_model().fit(d.iloc[tr][N.PRESENT], y[tr]).predict(d.iloc[te][N.PRESENT]) - y[te]) ** 2)) for tr, te in folds)
    return float(np.sqrt(sse / sum(len(te) for _, te in folds)))


def compare_record(cfg: Config, group: str = "peuk", names=(*TREES, *OTHERS)) -> dict:
    """Error of each alternative inside the first 18 months; finished ones are kept."""
    path = OUT / f"record_{group}.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    t = N.load_table(cfg, group)
    d = t[t["time"] <= FIRST_18].reset_index(drop=True)
    y, splits = d[group].to_numpy(), inner_splits(d, cfg["grid"]["block_deg"])
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name in done:
            continue
        done[name] = {k: pooled_error(lambda n=name: make(n), d, y, f) for k, f in splits.items()}
        path.write_text(json.dumps(done, indent=1))
        print(f"record, {name}: {done[name]['places']:.4f} places, {done[name]['times']:.4f} times", flush=True)
    return done


def ranking(done: dict) -> pd.Series:
    """Average of the two errors, each divided by the present settings' error (below 1 is better)."""
    p = done[PRESENT]
    return pd.Series({k: (v["places"] / p["places"] + v["times"] / p["times"]) / 2 for k, v in done.items()}).sort_values()


def final_test(cfg: Config, best: str, group: str = "peuk") -> dict:
    """The best alternative against the present settings, once: five folds of places and the last six months."""
    from picopast.confusion import draws
    from picopast.splits import temporal_holdout

    t = N.load_table(cfg, group)
    y, months = t[group].to_numpy(), cfg["periods"]["temporal_holdout_months"]
    tests = {"places": N.splits(t, cfg["grid"]["block_deg"])["places"], "months": [temporal_holdout(t["time"].values, months)]}
    block, out = N.blocks_of(t, cfg["grid"]["block_deg"]), {"best": best}
    for test, folds in tests.items():
        rows = np.concatenate([te for _, te in folds])
        p = {n: np.concatenate([make(n).fit(t.iloc[tr][N.PRESENT], y[tr]).predict(t.iloc[te][N.PRESENT]) for tr, te in folds]) for n in (PRESENT, best)}
        middle = np.concatenate([np.full(len(te), np.median(y[tr])) for tr, te in folds])
        season = np.concatenate([R.SeasonalClimatology().fit(t.iloc[tr], y[tr]).predict(t.iloc[te]) for tr, te in folds])
        b = np.unique(block["places" if test == "places" else "times"][rows], return_inverse=True)[1]
        out[test] = N.compare(y[rows], p[PRESENT], p[best], season, middle, b, draws(int(b.max()) + 1))
    out["replaces"] = all(out[t]["error_cut"]["estimate"] >= BETTER and out[t]["error_cut"]["lo"] > 0 for t in tests)
    return out


# ---------------------------------------------------------------- the forecast's model

def compare_forecast(cfg: Config, names=tuple(FORECAST)) -> dict:
    """Brier score of each alternative at both leads, predicting two whole years from the other six (2012-2019)."""
    from picopast import habitat_forecast as F

    path = OUT / "forecast.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    d = F.load(cfg)
    year, t = d["starts"].year.to_numpy(), np.arange(len(d["starts"]))
    years = np.unique(year[d["base"]])
    OUT.mkdir(parents=True, exist_ok=True)
    for lead in F.LEADS:
        rows = {int(y): F.rows(d, lead, t[(year == y) & (t >= lead)], int(y)) for y in years}
        for part in np.array_split(years, 4):
            rest = [y for y in years if y not in part]
            X, y = (np.concatenate([rows[int(k)][c] for k in rest]) for c in ("X", "y"))
            if len(y) > MAX_ROWS:
                i = np.sort(np.random.default_rng(SEED).choice(len(y), MAX_ROWS, replace=False))
                X, y = X[i], y[i]
            Xt, yt, season = (np.concatenate([rows[int(k)][c] for k in part]) for c in ("X", "y", "climatology"))
            for name in names:
                key = f"{lead}|{part[0]}-{part[-1]}|{name}"
                if key in done:
                    continue
                p = F.classifier().set_params(**FORECAST[name]).fit(X, y).predict_proba(Xt)[:, 1]
                done[key] = {"sse": float(np.sum((p - yt) ** 2)), "right": float(np.sum((p >= 0.5) == (yt == 1))), "n": len(yt),
                             "season_sse": float(np.sum((season - yt) ** 2)), "season_right": float(np.sum((season >= 0.5) == (yt == 1)))}
                path.write_text(json.dumps(done, indent=1))
                print(f"forecast, {key}: Brier {done[key]['sse'] / done[key]['n']:.4f}", flush=True)
    return done


def forecast_table(done: dict) -> pd.DataFrame:
    """One row per lead and setting: Brier score, share right, and in how many of the four parts it beat the present one."""
    q = pd.DataFrame([{"lead": int(k.split("|")[0]), "part": k.split("|")[1], "name": k.split("|")[2], **v} for k, v in done.items()])
    out = []
    for lead, g in q.groupby("lead"):
        base = g[g["name"] == PRESENT].set_index("part")["sse"]
        for name, z in g.groupby("name", sort=False):
            z = z.set_index("part")
            out.append({"lead": lead, "name": name, "brier": z["sse"].sum() / z["n"].sum(), "right": z["right"].sum() / z["n"].sum(),
                        "cut": 1 - z["sse"].sum() / base.sum(), "parts_better": int((z["sse"] < base).sum()),
                        "season_brier": z["season_sse"].sum() / z["n"].sum(), "season_right": z["season_right"].sum() / z["n"].sum()})
    return pd.DataFrame(out)


# ---------------------------------------------------------------- Route D's nitrate (post hoc)

def between(values: np.ndarray, glat: np.ndarray, glon: np.ndarray, lat, lon) -> np.ndarray:
    """The value between the four nearest cells of a global 1-degree map; missing cells are left out, their weight is shared."""
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    fy, fx = (lat - glat[0]) / (glat[1] - glat[0]), (lon - glon[0]) / (glon[1] - glon[0])
    y0, x0 = np.floor(fy).astype(int), np.floor(fx).astype(int)
    total, weight = np.zeros(lat.shape), np.zeros(lat.shape)
    for dy in (0, 1):
        for dx in (0, 1):
            w = np.abs(1 - dy - (fy - y0)) * np.abs(1 - dx - (fx - x0))
            v = values[np.clip(y0 + dy, 0, len(glat) - 1), (x0 + dx) % len(glon)]
            total, weight = total + np.where(np.isfinite(v), w * np.nan_to_num(v), 0), weight + np.where(np.isfinite(v), w, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(weight > 1e-6, total / weight, np.nan)


def edge_jump(field: np.ndarray, lon: np.ndarray) -> float:
    """How much larger the step between neighbouring pixels is across a 1-degree cell edge than inside a cell (1: no tiles)."""
    step, cell = np.abs(np.diff(field, axis=-1)), np.floor(lon)
    edge = cell[1:] != cell[:-1]
    return float(np.nanmean(step[..., edge]) / np.nanmean(step[..., ~edge]))


def nitrate_test(cfg: Config) -> dict:
    """Route D with nitrate read between the 1-degree cells instead of from the nearest one, against the same ship counts.

    Added while reading the scripts (post hoc): the nearest value draws square tiles into Route D's maps.
    """
    import xarray as xr

    from picopast import route_d as D
    from picopast.fallback_run import check_c_fields

    t, fields = D.training_table(cfg), D.box_fields(cfg)
    train = t[(t["basin"] != "indian") & t[D.FEATURES].notna().all(axis=1)].reset_index(drop=True)
    ds = fields["ds"]
    la, lo = np.meshgrid(ds["lat"].values, ds["lon"].values, indexing="ij")
    at_station, at_pixel = train["no3"].to_numpy(float).copy(), ds["no3"].values.astype(float).copy()
    for m in range(1, 13):
        with xr.open_dataset(cfg.path("raw") / "woa23_nitrate" / f"woa23_all_n{m:02d}_01.nc", decode_times=False) as w:
            a, glat, glon = w["n_an"].isel(time=0, depth=0).values.astype(float), w["lat"].values, w["lon"].values
        rows = np.flatnonzero(train["month"].to_numpy() == m)
        v = between(a, glat, glon, train["lat"].to_numpy()[rows], train["lon"].to_numpy()[rows])
        at_station[rows] = np.where(np.isfinite(v), v, at_station[rows])
        for k in np.flatnonzero(ds["month"].values == m):
            v = between(a, glat, glon, la, lo)
            at_pixel[k] = np.where(np.isfinite(v), v, at_pixel[k])
    smooth = {"ds": ds.assign(no3=(ds["no3"].dims, at_pixel.astype(np.float32))), "offshore": fields["offshore"]}
    out: dict = {}
    for name, (tr, fl) in {"nearest": (train, fields), "between": (train.assign(no3=at_station.astype(np.float32)), smooth)}.items():
        box, _ = D._box_rows(fl)
        sample = box.iloc[np.random.default_rng(0).choice(len(box), min(50_000, len(box)), replace=False)].to_numpy()
        for g in D.GROUPS:
            d = tr[tr[g].notna()].reset_index(drop=True)
            model = D._fit(d[D.FEATURES], np.log10(d[g].to_numpy()), D.importance_weights(d[D.FEATURES].to_numpy(), sample))
            field = D.predict_field(model, fl)
            c = check_c_fields(cfg, {g: field}, fl["offshore"])["groups"][g]
            out.setdefault(g, {})[name] = {**{k: float(c["stats"][k]) for k in ("rho", "lo", "hi")}, "n": int(c["stats"]["n"]),
                                           "verdict": c["verdict"], "edge": edge_jump(field.values, ds["lon"].values)}
            out[g][f"field {name}"] = field.values
    for g in D.GROUPS:
        a, b = (out[g].pop(f"field {k}") for k in ("nearest", "between"))
        ok = np.isfinite(a) & np.isfinite(b)
        out[g]["r"], out[g]["typical_gap"] = float(np.corrcoef(a[ok], b[ok])[0, 1]), float(np.median(np.abs(a[ok] - b[ok])))
        out[g]["sd"] = float(a[ok].std())
    return out


def run(cfg: Config) -> dict:
    record = compare_record(cfg)
    order = ranking(record)
    best = str(order.index[0])
    path = OUT / "final_test.json"
    if best == PRESENT:
        final = {"best": best, "replaces": False}
    elif path.exists() and json.loads(path.read_text())["best"] == best:
        final = json.loads(path.read_text())                       # tested once
    else:
        final = final_test(cfg, best)
        path.write_text(json.dumps(final, indent=1))
    forecast = compare_forecast(cfg)
    path = OUT / "nitrate.json"
    nitrate = json.loads(path.read_text()) if path.exists() else nitrate_test(cfg)
    path.write_text(json.dumps(nitrate, indent=1))
    res = {"record": record, "ranking": order.to_dict(), "final": final, "forecast": forecast_table(forecast).to_dict("records"),
           "nitrate": nitrate}
    (OUT / "summary.json").write_text(json.dumps(res, indent=1))
    return res
