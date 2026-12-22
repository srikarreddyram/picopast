"""WP2: what the models use. Exact tree SHAP values from LightGBM (``pred_contrib=True``), no extra dependency.

SHAP explains the model, not the ocean: the models learn MOANA (Route A) or ship counts elsewhere (Route D), and
correlated inputs share credit (the five bands and their ratios carry overlapping information), so a feature with
little SHAP weight may still carry signal that a correlated feature took.

- Route A (SNPP, final settings, refitted exactly as ``reconstruct.fit_final`` does, random_state 0).
- Route D, D2 (global ship counts with importance weights), refitted as ``route_d.evaluate`` does.
- The harmonised Route A only if WP1 passes its gate (``docs/harmonisation_preregistration.md``).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config, load_config

N_SAMPLE = 20_000
SEED = 0
NAMES = {"pro": "Prochlorococcus", "syn": "Synechococcus", "peuk": "picoeukaryotes"}
FAMILY = {"rrs410": "bands", "rrs443": "bands", "rrs486": "bands", "rrs551": "bands", "rrs671": "bands",
          "r443_551": "blue/green ratios", "r486_551": "blue/green ratios", "mbr": "blue/green ratios",
          "r410_443": "violet/blue ratio", "r671_551": "red/green ratio", "par": "light (PAR)", "sst": "SST",
          "lat": "position", "lon": "position", "doy_sin": "season", "doy_cos": "season",
          "logchl": "chlorophyll", "no3": "nitrate", "season_sin": "season", "season_cos": "season"}
GREEN_BLUE = ("r443_551", "r486_551", "mbr", "rrs551")


def contributions(model, X: pd.DataFrame) -> pd.DataFrame:
    """Per-row SHAP values (one column per feature, plus 'base')."""
    c = model.booster_.predict(X, pred_contrib=True)
    return pd.DataFrame(c, columns=list(X.columns) + ["base"], index=X.index)


def importance(shap: pd.DataFrame) -> pd.DataFrame:
    """Mean |SHAP| per feature, its share, and the family share (families pool correlated inputs)."""
    m = shap.drop(columns="base").abs().mean()
    out = pd.DataFrame({"mean_abs": m, "share": m / m.sum()})
    out["family"] = [FAMILY.get(f, f) for f in out.index]
    return out.sort_values("mean_abs", ascending=False)


def sanity(imp: pd.DataFrame, group: str) -> dict:
    """Synechococcus: do the green/blue features (phycoerythrin absorbs green) carry weight? Rank of the best one."""
    ranks = {f: int(i + 1) for i, f in enumerate(imp.index)}
    best = min((f for f in GREEN_BLUE if f in ranks), key=lambda f: ranks[f], default=None)
    share = float(imp.loc[[f for f in GREEN_BLUE if f in imp.index], "share"].sum())
    return {"best_green_blue_feature": best, "its_rank": ranks.get(best), "green_blue_share": share,
            "n_features": int(len(imp))}


def route_a(cfg: Config) -> dict:
    from picopast.reconstruct import FEATURES, GROUPS, _lgbm, training_table

    t = training_table(cfg, "snpp", cfg["reconstruction"]["mapping"])
    out = {}
    rng = np.random.default_rng(SEED)
    for g in GROUPS:
        d = t[np.isfinite(t[g])]
        X, y = d[FEATURES["A"]], d[g].to_numpy()
        model = _lgbm().fit(X, y)
        idx = np.sort(rng.choice(len(d), min(N_SAMPLE, len(d)), replace=False))
        Xs = X.iloc[idx]
        sh = contributions(model, Xs)
        out[g] = {"shap": sh, "X": Xs, "importance": importance(sh)}
    return out


def route_d(cfg: Config) -> dict:
    from picopast import route_d as rd

    t = rd.training_table(cfg)
    train = t[(t["basin"] != "indian") & t[rd.FEATURES].notna().all(axis=1)].reset_index(drop=True)
    fields = rd.box_fields(cfg)
    Xb, _ = rd._box_rows(fields)
    rng = np.random.default_rng(0)
    box_sample = Xb.iloc[rng.choice(len(Xb), min(50_000, len(Xb)), replace=False)]
    out = {}
    for g in rd.GROUPS:
        d = train[train[g].notna()].reset_index(drop=True)
        y = np.log10(d[g].to_numpy())
        w = rd.importance_weights(d[rd.FEATURES].to_numpy(), box_sample.to_numpy())
        model = rd._fit(d[rd.FEATURES], y, w)
        Xs = box_sample.iloc[: min(N_SAMPLE, len(box_sample))]
        sh = contributions(model, Xs)            # explained over the box's PACE-era inputs, where it is applied
        out[g] = {"shap": sh, "X": Xs, "importance": importance(sh)}
    return out


# ---------------------------------------------------------------- figures

INK, MUTED, GRID = "#2b2b29", "#6b6a63", "#e6e5e0"
BAR = "#2a78d6"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=7)
    ax.set_axisbelow(True)


def plot_importance(res: dict, title: str, out: Path, top: int = 10) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    groups = list(res)
    fig, axes = plt.subplots(1, len(groups), figsize=(3.2 * len(groups), 3.4), dpi=150)
    for ax, g in zip(np.atleast_1d(axes), groups):
        imp = res[g]["importance"].head(top)[::-1]
        ax.barh(imp.index, 100 * imp["share"], color=BAR, height=0.6)
        ax.set_title(NAMES[g], color=INK, fontsize=9, loc="left")
        ax.set_xlabel("share of mean |SHAP| (%)", color=INK, fontsize=8)
        ax.grid(axis="x", color=GRID, lw=0.6)
        _style(ax)
    fig.suptitle(title, color=INK, fontsize=10, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_dependence(res: dict, pairs: list[tuple[str, str]], out: Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(pairs), figsize=(3.2 * len(pairs), 3.0), dpi=150)
    for ax, (g, f) in zip(np.atleast_1d(axes), pairs):
        x, s = res[g]["X"][f].to_numpy(), res[g]["shap"][f].to_numpy()
        ok = np.isfinite(x) & np.isfinite(s)
        ax.scatter(x[ok], s[ok], s=2, color=BAR, alpha=0.15, linewidths=0)
        ax.axhline(0, color=MUTED, lw=0.6)
        ax.set_title(f"{NAMES[g]}: {f}", color=INK, fontsize=9, loc="left")
        ax.set_xlabel(f, color=INK, fontsize=8)
        ax.set_ylabel("SHAP value (model units)", color=INK, fontsize=8)
        ax.grid(color=GRID, lw=0.5)
        _style(ax)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


# ---------------------------------------------------------------- report

def _table(res: dict, top: int = 8) -> list[str]:
    L = ["| group | top inputs (share of mean abs SHAP) | by family |", "| --- | --- | --- |"]
    for g, r in res.items():
        imp = r["importance"]
        tops = ", ".join(f"{f} {100 * s:.0f}%" for f, s in imp["share"].head(top).items())
        fam = imp.groupby("family")["share"].sum().sort_values(ascending=False)
        fams = ", ".join(f"{k} {100 * v:.0f}%" for k, v in fam.items())
        L.append(f"| {NAMES[g]} | {tops} | {fams} |")
    return L


def report(cfg: Config, a: dict, d: dict, harmonised_note: str) -> Path:
    figs = Path("docs/reports/figures")
    figs.mkdir(parents=True, exist_ok=True)
    fa = plot_importance(a, "Route A (real VIIRS SNPP → MOANA): what the model uses", figs / "shap_route_a.png")
    fd = plot_importance(d, "Route D, D2 (global ship counts, Indian-Ocean-weighted): what the model uses",
                         figs / "shap_route_d.png", top=6)
    fdep = plot_dependence(a, [("syn", "r443_551"), ("peuk", "r486_551"), ("pro", "sst")],
                           figs / "shap_route_a_dependence.png")
    sa = {g: sanity(r["importance"], g) for g, r in a.items()}
    s = sa["syn"]
    verdict = ("yes" if s["its_rank"] is not None and s["its_rank"] <= 3 else "no")
    L = ["# Explainability (WP2): what the models use", "",
         f"Generated {date.today()} by `picopast shap`. Exact tree SHAP values from LightGBM "
         f"(`pred_contrib=True`) on {N_SAMPLE:,} sampled rows per group.", "",
         "**Read this first.** SHAP explains the *model*, not the ocean. Route A learns MOANA, so its SHAP values "
         "say which VIIRS inputs it uses to imitate MOANA. Correlated inputs share credit: the five bands and the "
         "ratios built from them overlap, so the family totals are more reliable than any single feature's rank.", "",
         "## Route A (the back-extension model, real VIIRS SNPP)", "", *_table(a), "",
         f"![Route A importance](figures/{fa.name})", "",
         "**Sanity check, Synechococcus.** Synechococcus carries phycoerythrin, which absorbs green light, so "
         "green/blue information (r443/551, r486/551, the maximum band ratio, Rrs551) should matter. "
         f"Best of these: **{s['best_green_blue_feature']}, rank {s['its_rank']} of {s['n_features']}**; together "
         f"{100 * s['green_blue_share']:.0f}% of the mean |SHAP|. Among the top three: **{verdict}**. The same "
         "ratios also track chlorophyll, so this does not show the model has learned phycoerythrin itself.", "",
         "Green/blue share for the other groups: " + "; ".join(
             f"{NAMES[g]} {100 * v['green_blue_share']:.0f}% (best {v['best_green_blue_feature']}, rank "
             f"{v['its_rank']})" for g, v in sa.items() if g != "syn") + ".", "",
         "**Where and when.** Share of mean |SHAP| from position and season (inputs that let a model copy "
         "MOANA's geography and calendar rather than read the water): " + "; ".join(
             f"{NAMES[g]} {100 * r['importance'].loc[r['importance']['family'].isin(['position', 'season']), 'share'].sum():.0f}%"
             for g, r in a.items()) + ". A large share means the record leans on MOANA's typical map and season.", "",
         f"![Route A dependence](figures/{fdep.name})", "",
         "Dependence plots: each dot is one pixel; the vertical spread at one input value is the effect of the "
         "other inputs.", "",
         "## Route D, D2 (global ship counts, weighted to the box)", "",
         "Explained over the box's PACE-era inputs, where it is applied.", "", *_table(d, top=6), "",
         f"![Route D importance](figures/{fd.name})", "",
         "## Harmonised Route A", "", harmonised_note, "",
         "## Limits", "",
         "- SHAP describes the fitted model; it is not evidence of a biological mechanism.",
         "- Correlated inputs share credit; family totals are reported for that reason.",
         "- One sample of rows (seed 0); shares move by a point or two between samples.", ""]
    out = Path("docs/reports/shap.md")
    out.write_text("\n".join(L))
    res_json = {"route_a": {g: {"importance": r["importance"]["share"].round(4).to_dict(), "sanity": sa[g]}
                            for g, r in a.items()},
                "route_d": {g: {"importance": r["importance"]["share"].round(4).to_dict()} for g, r in d.items()}}
    p = cfg.path("interim") / "shap"
    p.mkdir(parents=True, exist_ok=True)
    (p / "results.json").write_text(json.dumps(res_json, indent=1))
    return out


def main() -> Path:
    cfg = load_config("config/picopast.yaml")
    a = route_a(cfg)
    d = route_d(cfg)
    hres = cfg.path("interim") / "harmonise" / "results.json"
    note = "WP1 has not been run."
    if hres.exists():
        h = json.loads(hres.read_text())
        passed = [g for g, r in h["groups"].items() if r["gate"]["winner"]]
        note = ("No group passed the WP1 harmonisation gate, so there is no harmonised model to explain."
                if not passed else f"Passed WP1: {', '.join(NAMES[g] for g in passed)} (explained in a later run).")
    return report(cfg, a, d, note)
