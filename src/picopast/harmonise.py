"""WP1: sensor harmonisation, the first stage of a two-stage back-extension.

Rules: ``docs/harmonisation_preregistration.md`` (22 December 2026, committed before any harmoniser was fitted).

Stage 1 maps real VIIRS bands onto "virtual" bands (the PACE spectrum seen through VIIRS responses); stage 2 runs a
model trained on virtual bands. Candidates H1 (per-band linear), H2 (per-band quantile mapping) and H3 (H1 plus a
gradient-boosted residual) are compared on the same rows with a model trained directly on real VIIRS (R). Every
harmoniser, climatology and model is fitted inside the training part of each split.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config, load_config
from picopast.reconstruct import GROUPS, SeasonalClimatology, _lgbm, _ridge

BANDS = (410, 443, 486, 551, 671)
N20_BANDS = (411, 445, 489, 556, 667)
AUX = ["sst", "lat", "lon", "doy_sin", "doy_cos"]
RESID_AUX = ["doy_sin", "doy_cos", "lat", "lon"]
QUANTILES = (0.05, 0.95)
N_QUANT = 1001
N_BOOT = 2000
SEED = 0
LEVEL = 1 - 0.05 / 3                 # Bonferroni over the three harmonisers
GATE = 0.05
HARMONISERS = ("H1", "H2", "H3")
NAMES = {"pro": "Prochlorococcus", "syn": "Synechococcus", "peuk": "picoeukaryotes"}


# ---------------------------------------------------------------- features

def _log_ratio(a, b):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where((a > 0) & (b > 0), np.log10(a / b), np.nan).astype(np.float32)


def features(bands: np.ndarray, aux: pd.DataFrame) -> pd.DataFrame:
    """Route A's band features from an (n, 5) band array (M1..M5 order), plus the ancillaries."""
    b = np.asarray(bands, dtype=np.float32)
    f = {f"b{i + 1}": b[:, i] for i in range(5)}
    f |= {"r443_551": _log_ratio(b[:, 1], b[:, 3]), "r486_551": _log_ratio(b[:, 2], b[:, 3]),
          "r410_443": _log_ratio(b[:, 0], b[:, 1]), "r671_551": _log_ratio(b[:, 4], b[:, 3]),
          "mbr": _log_ratio(np.maximum(b[:, 1], b[:, 2]), b[:, 3])}
    out = pd.DataFrame(f, index=aux.index)
    for c in AUX:
        out[c] = aux[c].to_numpy(np.float32)
    return out


# ---------------------------------------------------------------- harmonisers (real -> virtual, per band)

class Linear:
    """H1: OLS of each virtual band on the same real band."""

    def fit(self, real: np.ndarray, virt: np.ndarray, aux: pd.DataFrame | None = None):
        self.coef = []
        for j in range(real.shape[1]):
            x, y = real[:, j], virt[:, j]
            ok = np.isfinite(x) & np.isfinite(y)
            slope, icpt = np.polyfit(x[ok], y[ok], 1)
            self.coef.append((float(slope), float(icpt)))
        return self

    def transform(self, real: np.ndarray, aux: pd.DataFrame | None = None) -> np.ndarray:
        return np.column_stack([s * real[:, j] + c for j, (s, c) in enumerate(self.coef)]).astype(np.float32)


class Quantile:
    """H2: empirical quantile mapping per band (1,001 quantiles, linear in between, flat beyond the ends)."""

    def fit(self, real: np.ndarray, virt: np.ndarray, aux: pd.DataFrame | None = None):
        q = np.linspace(0, 1, N_QUANT)
        self.maps = []
        for j in range(real.shape[1]):
            qr = np.maximum.accumulate(np.nanquantile(real[:, j], q))
            qv = np.maximum.accumulate(np.nanquantile(virt[:, j], q))
            self.maps.append((qr, qv))
        return self

    def transform(self, real: np.ndarray, aux: pd.DataFrame | None = None) -> np.ndarray:
        return np.column_stack([np.interp(real[:, j], qr, qv) for j, (qr, qv) in enumerate(self.maps)]
                               ).astype(np.float32)


class Residual:
    """H3: H1 plus one LightGBM per band predicting virtual - H1(real) from the real bands, season and position."""

    def fit(self, real: np.ndarray, virt: np.ndarray, aux: pd.DataFrame):
        self.lin = Linear().fit(real, virt)
        base = self.lin.transform(real)
        X = self._X(real, aux)
        self.models = [_lgbm(n_estimators=200).fit(X, virt[:, j] - base[:, j]) for j in range(real.shape[1])]
        return self

    @staticmethod
    def _X(real, aux):
        X = pd.DataFrame(real, columns=[f"b{i + 1}" for i in range(real.shape[1])], index=aux.index)
        for c in RESID_AUX:
            X[c] = aux[c].to_numpy(np.float32)
        return X

    def transform(self, real: np.ndarray, aux: pd.DataFrame) -> np.ndarray:
        base = self.lin.transform(real)
        X = self._X(real, aux)
        return np.column_stack([base[:, j] + m.predict(X) for j, m in enumerate(self.models)]).astype(np.float32)


def harmoniser(name: str):
    return {"H1": Linear, "H2": Quantile, "H3": Residual}[name]()


# ---------------------------------------------------------------- data

def load_table(cfg: Config, refresh: bool = False) -> pd.DataFrame:
    """The RQ2 matched pairs with real SNPP present, plus real NOAA-20 bands on the same pixels and periods."""
    out = cfg.path("interim") / "harmonise" / "table.parquet"
    if out.exists() and not refresh:
        return pd.read_parquet(out)
    from picopast.reconstruct import _grid_and_offshore, load_viirs, viirs_periods

    t = pd.read_parquet(cfg.path("interim") / "rq2" / "table.parquet",
                        columns=[f"v{b}" for b in BANDS] + [f"r{b}" for b in BANDS] + AUX + list(GROUPS)
                        + ["time", "month"])
    t = t[np.isfinite(t[[f"r{b}" for b in BANDS]]).all(axis=1)].reset_index(drop=True)
    lat, lon, _ = _grid_and_offshore(cfg)
    ii = np.abs(t["lat"].to_numpy()[:, None] - lat[None, :]).argmin(1)
    jj = np.abs(t["lon"].to_numpy()[:, None] - lon[None, :]).argmin(1)
    n20 = np.full((len(t), 5), np.nan, np.float32)
    have = set(viirs_periods(cfg, "noaa20")["start"])
    for start, rows in t.groupby("time").indices.items():
        if pd.Timestamp(start) not in have:
            continue
        v = load_viirs(cfg, "noaa20", pd.Timestamp(start))
        for k, b in enumerate(BANDS):
            n20[rows, k] = v[f"rrs{b}"][ii[rows], jj[rows]]
    for k, b in enumerate(N20_BANDS):
        t[f"n{b}"] = n20[:, k]
    out.parent.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out, index=False)
    return t


def arrays(t: pd.DataFrame) -> dict[str, np.ndarray]:
    return {"virt": t[[f"v{b}" for b in BANDS]].to_numpy(np.float32),
            "real": t[[f"r{b}" for b in BANDS]].to_numpy(np.float32),
            "n20": t[[f"n{b}" for b in N20_BANDS]].to_numpy(np.float32)}


# ---------------------------------------------------------------- one split

def run_split(t: pd.DataFrame, folds: list, groups=GROUPS, log=None) -> dict:
    """Pooled out-of-sample predictions of every model and harmoniser on one split."""
    A = arrays(t)
    aux = t[AUX + ["month"]]
    n = len(t)
    n20_ok = np.isfinite(A["n20"]).all(1)
    keys = (["clim", "ridge", "R", "R_lo", "R_hi", "Vstar", "Vstar_lo", "Vstar_hi", "V0", "V0_lo", "V0_hi",
             "D3", "R_n20", "clim_n20", "V0_n20"]
            + [f"V{k[1]}{s}" for k in HARMONISERS for s in ("", "_lo", "_hi")]
            + [f"V{k[1]}_n20" for k in HARMONISERS] + [f"V{k[1]}_n20map" for k in HARMONISERS])
    pred = {g: {k: np.full(n, np.nan) for k in keys} for g in groups}
    for fi, (tr, te) in enumerate(folds):
        if log:
            log(f"fold {fi + 1}/{len(folds)}: {tr.size:,} train, {te.size:,} test")
        atr, ate = aux.iloc[tr], aux.iloc[te]
        H = {k: harmoniser(k).fit(A["real"][tr], A["virt"][tr], atr) for k in HARMONISERS}
        trn, ten = tr[n20_ok[tr]], te[n20_ok[te]]
        Hn = {k: harmoniser(k).fit(A["n20"][trn], A["virt"][trn], aux.iloc[trn]) for k in HARMONISERS}
        resid = H["H1"].transform(A["real"][tr]) - A["virt"][tr]
        noise_sd = np.nanstd(resid, axis=0)
        rng = np.random.default_rng(SEED + fi)
        noisy = A["virt"][te] + rng.normal(size=A["virt"][te].shape).astype(np.float32) * noise_sd
        X = {"real_tr": features(A["real"][tr], atr), "real_te": features(A["real"][te], ate),
             "virt_tr": features(A["virt"][tr], atr), "virt_te": features(A["virt"][te], ate),
             "V0": features(A["real"][te], ate), "D3": features(noisy, ate),
             "n20_tr": features(A["n20"][trn], aux.iloc[trn]), "n20_te": features(A["n20"][ten], aux.iloc[ten])}
        X["V0_n20"] = X["n20_te"]
        for k in HARMONISERS:
            X[f"V{k[1]}"] = features(H[k].transform(A["real"][te], ate), ate)
            X[f"V{k[1]}_n20"] = features(Hn[k].transform(A["n20"][ten], aux.iloc[ten]), aux.iloc[ten])
            X[f"V{k[1]}_n20map"] = features(H[k].transform(A["n20"][ten], aux.iloc[ten]), aux.iloc[ten])
        for g in groups:
            y = t[g].to_numpy(float)
            P = pred[g]
            P["clim"][te] = SeasonalClimatology().fit(atr, y[tr]).predict(ate)
            P["clim_n20"][ten] = SeasonalClimatology().fit(aux.iloc[trn], y[trn]).predict(aux.iloc[ten])
            P["ridge"][te] = _ridge().fit(X["real_tr"], y[tr]).predict(X["real_te"])
            R = _lgbm().fit(X["real_tr"], y[tr])
            P["R"][te] = R.predict(X["real_te"])
            for q, s in zip(QUANTILES, ("_lo", "_hi")):
                P["R" + s][te] = _lgbm(q, 200).fit(X["real_tr"], y[tr]).predict(X["real_te"])
            V = _lgbm().fit(X["virt_tr"], y[tr])
            Vq = {s: _lgbm(q, 200).fit(X["virt_tr"], y[tr]) for q, s in zip(QUANTILES, ("_lo", "_hi"))}
            for name, Xin in (("Vstar", X["virt_te"]), ("V0", X["V0"])) + tuple(
                    (f"V{k[1]}", X[f"V{k[1]}"]) for k in HARMONISERS):
                P[name][te] = V.predict(Xin)
                for s, m in Vq.items():
                    P[name + s][te] = m.predict(Xin)
            P["D3"][te] = V.predict(X["D3"])
            P["R_n20"][ten] = _lgbm().fit(X["n20_tr"], y[trn]).predict(X["n20_te"])
            P["V0_n20"][ten] = V.predict(X["V0_n20"])
            for k in HARMONISERS:
                P[f"V{k[1]}_n20"][ten] = V.predict(X[f"V{k[1]}_n20"])
                P[f"V{k[1]}_n20map"][ten] = V.predict(X[f"V{k[1]}_n20map"])
    return pred


# ---------------------------------------------------------------- scores and the paired bootstrap

def skill(y, p, clim) -> float:
    m = np.isfinite(p) & np.isfinite(clim) & np.isfinite(y)
    return float(1 - np.sqrt(np.mean((p[m] - y[m]) ** 2)) / np.sqrt(np.mean((clim[m] - y[m]) ** 2)))


def scores(y, P: dict, model: str, clim_key: str = "clim") -> dict:
    from scipy.stats import spearmanr

    p, c = P[model], P[clim_key]
    m = np.isfinite(p) & np.isfinite(c)
    out = {"n": int(m.sum()), "skill": skill(y[m], p[m], c[m]),
           "rmse": float(np.sqrt(np.mean((p[m] - y[m]) ** 2))), "spearman": float(spearmanr(p[m], y[m])[0])}
    if model + "_lo" in P:
        lo, hi = P[model + "_lo"][m], P[model + "_hi"][m]
        out["coverage_90"] = float(np.mean((y[m] >= lo) & (y[m] <= hi)))
    return out


def paired_skill_diff(y, a, b, clim, units, n_boot: int = N_BOOT, seed: int = SEED, level: float = LEVEL) -> dict:
    """skill(a) - skill(b) on the same rows, with a bootstrap over units (2-degree blocks or 8-day periods)."""
    m = np.isfinite(a) & np.isfinite(b) & np.isfinite(clim) & np.isfinite(y)
    y, a, b, clim, units = y[m], a[m], b[m], clim[m], np.asarray(units)[m]
    labels, inv = np.unique(units, return_inverse=True)
    sse = {k: np.bincount(inv, (p - y) ** 2, labels.size) for k, p in (("a", a), ("b", b), ("c", clim))}
    rng = np.random.default_rng(seed)
    w = rng.multinomial(labels.size, np.full(labels.size, 1 / labels.size), size=n_boot).astype(float)
    sc = w @ sse["c"]
    d = (1 - np.sqrt((w @ sse["a"]) / sc)) - (1 - np.sqrt((w @ sse["b"]) / sc))
    est = (1 - np.sqrt(sse["a"].sum() / sse["c"].sum())) - (1 - np.sqrt(sse["b"].sum() / sse["c"].sum()))
    tail = (1 - level) / 2 * 100
    lo, hi = np.percentile(d, [tail, 100 - tail])
    return {"diff": float(est), "lo": float(lo), "hi": float(hi), "units": int(labels.size), "n": int(m.sum())}


def gate(diffs: dict) -> dict:
    """Per harmoniser: passes when, on both splits, the gain is >= GATE and the interval excludes 0."""
    out = {}
    for k in HARMONISERS:
        ok = all(diffs[s][k]["diff"] >= GATE and diffs[s][k]["lo"] > 0 for s in ("spatial", "temporal"))
        out[k] = {"passes": bool(ok), "mean_diff": float(np.mean([diffs[s][k]["diff"] for s in diffs]))}
    winners = [k for k in HARMONISERS if out[k]["passes"]]
    best = max(winners, key=lambda k: out[k]["mean_diff"]) if winners else None
    out["verdict"] = f"harmonisation succeeds ({best})" if best else "harmonisation does not beat direct training"
    out["winner"] = best
    return out


# ---------------------------------------------------------------- D2: same-day vs 8-day band mismatch

def band_mismatch(cfg: Config, t: pd.DataFrame) -> dict:
    out = {}
    daily_path = cfg.path("interim") / "virtual_viirs" / "pairs_snpp.parquet"
    daily = pd.read_parquet(daily_path) if daily_path.exists() else None
    for b in BANDS:
        row = {}
        for label, d in (("8-day", t), ("daily", daily)):
            if d is None:
                continue
            v, r = d[f"v{b}"].to_numpy(float), d[f"r{b}"].to_numpy(float)
            m = np.isfinite(v) & np.isfinite(r)
            med = float(np.median(r[m]))
            row[label] = {"n": int(m.sum()), "rmsd": float(np.sqrt(np.mean((v[m] - r[m]) ** 2))),
                          "rel_rmsd": float(np.sqrt(np.mean((v[m] - r[m]) ** 2)) / med),
                          "bias": float(np.mean(v[m] - r[m])), "r": float(np.corrcoef(v[m], r[m])[0, 1])}
        out[str(b)] = row
    return out


# ---------------------------------------------------------------- main

def analyse(cfg: Config, t: pd.DataFrame, log=print) -> dict:
    from picopast.grid import block_id
    from picopast.splits import spatial_block_folds, temporal_holdout

    blocks = block_id(t["lat"].to_numpy(), t["lon"].to_numpy(), cfg["grid"]["block_deg"])
    splits = {"spatial": list(spatial_block_folds(t["lat"].to_numpy(), t["lon"].to_numpy(), 5,
                                                  cfg["grid"]["block_deg"])),
              "temporal": [temporal_holdout(t["time"].to_numpy(), cfg["periods"]["temporal_holdout_months"])]}
    units = {"spatial": blocks, "temporal": pd.to_datetime(t["time"]).to_numpy().astype("int64")}
    res: dict = {"rows": int(len(t)), "periods": int(t["time"].nunique()),
                 "rows_with_noaa20": int(np.isfinite(arrays(t)["n20"]).all(1).sum()), "groups": {}}
    preds = {}
    for kind, folds in splits.items():
        log(f"split {kind}")
        preds[kind] = run_split(t, folds, log=log)
    for g in GROUPS:
        y = t[g].to_numpy(float)
        G: dict = {"scores": {}, "diffs": {}, "n20": {}}
        for kind in splits:
            P = preds[kind][g]
            G["scores"][kind] = {m: scores(y, P, m) for m in
                                 ["ridge", "R", "Vstar", "V0", "D3"] + [f"V{k[1]}" for k in HARMONISERS]}
            G["diffs"][kind] = {k: paired_skill_diff(y, P[f"V{k[1]}"], P["R"], P["clim"], units[kind])
                                for k in HARMONISERS}
            G["diffs"][kind]["V0"] = paired_skill_diff(y, P["V0"], P["R"], P["clim"], units[kind])
            n20 = {m: scores(y, P, m, "clim_n20") for m in
                   ["R_n20", "V0_n20"] + [f"V{k[1]}_n20" for k in HARMONISERS]
                   + [f"V{k[1]}_n20map" for k in HARMONISERS]}
            n20["diffs"] = {m: paired_skill_diff(y, P[m], P["R_n20"], P["clim_n20"], units[kind])
                            for m in [f"V{k[1]}_n20" for k in HARMONISERS] + [f"V{k[1]}_n20map" for k in HARMONISERS]}
            G["n20"][kind] = n20
        G["gate"] = gate(G["diffs"])
        res["groups"][g] = G
    res["band_mismatch"] = band_mismatch(cfg, t)
    return res


def main(refresh: bool = False) -> Path:
    cfg = load_config("config/picopast.yaml")
    out_dir = cfg.path("interim") / "harmonise"
    out_dir.mkdir(parents=True, exist_ok=True)
    logf = out_dir / "run.log"

    def log(msg):
        with open(logf, "a") as f:
            f.write(f"{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} {msg}\n")

    t = load_table(cfg, refresh=refresh)
    log(f"table: {len(t):,} rows")
    res = analyse(cfg, t, log=log)
    res["generated"] = str(date.today())
    path = out_dir / "results.json"
    path.write_text(json.dumps(res, indent=1))
    log("done")
    from picopast import harmonise_report

    return harmonise_report.report(cfg, json.loads(path.read_text()))
