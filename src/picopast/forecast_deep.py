"""Would a deep network that sees the whole map forecast the hospitable zone better than the published model?

Rules: ``docs/accuracy_preregistration.md``, Part L (committed 2026-12-29, before any network was trained for this
forecast). Five networks are compared by whole years inside 2012-2019; the best one is scored once on 2020-2026 beside the
published model, on the same cells. The published forecast does not change.

    picopast forecast-deep
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from picopast import habitat as H
from picopast import habitat_forecast as F
from picopast import stress
from picopast.config import Config

OUT = Path("data/interim/accuracy/deep")
SETTINGS = Path("data/interim/accuracy/settings/forecast.json")          # Part E: the published settings on the same parts
#: candidate -> kind, filters, inputs
CANDIDATES = {"small U-Net": ("unet", 16, "history"), "U-Net": ("unet", 32, "history"), "U-Net, all inputs": ("unet", 32, "all"),
              "ConvLSTM": ("lstm", 32, "history"), "plain network": ("plain", 32, "history")}
CONTROL = {"own cell only": ("cell", 96, "history")}                     # L7: no candidate; it has what the trees have and sees no map
TWIN = "plain network"                                                   # as many weights per layer as the control
KINDS = CANDIDATES | CONTROL
LAGS = ("anom_k2", "anom_k3")                                            # for the ConvLSTM only
NEIGHBOURS = ("anom_3x3", "anom_7x7")                                    # a network that sees the map does not need them
SEEN = ("anom_k", "anom_k1", *LAGS, *NEIGHBOURS, "last_anom", "last_age")     # what a cloud hides
PASSES, PATIENCE, BATCH, RATE, DECAY = 60, 15, 8, 1e-3, 1e-2
MEMBERS, FINAL_MEMBERS = 3, 5
CLIMATE = ("index", "state", "sst", "mld", "t100", "sss")


# ---------------------------------------------------------------- the maps

def inputs_of(kind: str, use: str) -> list[str]:
    """Names of a candidate's inputs. The ConvLSTM reads the last four periods instead of "last seen"; the control keeps the neighbourhood means."""
    names = [n for n in F.columns(F.HISTORY if use == "history" else F.FULL) if kind == "cell" or n not in NEIGHBOURS]
    return [*[n for n in names if n not in ("last_anom", "last_age")], *LAGS] if kind == "lstm" else names


def maps(d: dict, lead: int, targets: np.ndarray, leave_out: int | None, clim: dict | None = None) -> dict:
    """The published model's rows of these target periods as (period, input, study cell), NaN where there is no row. `clim` hands in ready
    climatologies (``forecast_beside``)."""
    slot = stress.slots(d["starts"])
    base = d["base"] & (d["starts"].year != leave_out) if leave_out else d["base"]
    clim = clim or {n: stress.climatology(d[n], slot, base, H.MIN_CLIM) for n in CLIMATE}
    r = F.rows(d, lead, targets, leave_out, need_truth=False, clim=clim)
    names = [*r["names"], *LAGS]
    i, c, shape = np.searchsorted(targets, r["target"]), r["cell"], (len(targets), d["index"].shape[1])
    x = np.full((shape[0], len(names), shape[1]), np.nan, np.float32)
    for j, _ in enumerate(r["names"]):
        x[i, j, c] = r["X"][:, j]
    k = np.asarray(targets) - lead
    for j, back in enumerate((2, 3), start=len(r["names"])):
        p = k - back
        ok = p >= 0
        x[ok, j] = d["index"][p[ok]] - clim["index"][slot[p[ok]]]
    x[:, len(r["names"]):][np.isnan(x[:, [r["names"].index("F_target")]]).repeat(len(LAGS), axis=1)] = np.nan
    out = {"x": x, "names": names, "target": np.asarray(targets)}
    for key, v in (("truth", r["y"]), ("climatology", r["climatology"]), ("persistence", r["persistence"])):
        out[key] = np.full(shape, np.nan, np.float32)
        out[key][i, c] = v
    return out


def training_maps(d: dict, lead: int) -> dict:
    """2012-2019, one year at a time, each with climatologies that leave its own year out (as the published model learned)."""
    year, t = d["starts"].year.to_numpy(), np.arange(len(d["starts"]))
    parts = [maps(d, lead, t[(year == y) & (t >= lead)], int(y)) for y in np.unique(year[d["base"]])]
    out = {k: (parts[0][k] if k == "names" else np.concatenate([p[k] for p in parts])) for k in parts[0]}
    out["year"] = year[out["target"]]
    return out


def test_maps(d: dict, lead: int) -> dict:
    return maps(d, lead, np.flatnonzero(d["starts"] >= F.TEST_FROM), None)


class Scale:
    """Mean and spread of every input in the training years; what is missing becomes 0 and gets a map of its own."""

    def __init__(self, x: np.ndarray, names: list[str], use: list[str]):
        self.at = [names.index(n) for n in use]
        x = x[:, self.at]
        self.mean, spread = np.nanmean(x, axis=(0, 2), dtype=np.float64), np.nanstd(x, axis=(0, 2), dtype=np.float64)
        self.spread = np.where(spread > 0, spread, 1.0)
        there = ~np.isnan(x[:, use.index("F_target")])                    # cells with a normal state: the network's sea
        self.gaps = [j for j in range(len(use)) if np.isnan(x[:, j][there]).any()]
        self.names = [*use, *[f"{use[j]} there" for j in self.gaps], "sea there"]
        self.normal = use.index("F_target")

    @classmethod
    def again(cls, names: list[str], use: list[str], mean, spread, gaps) -> Scale:
        """The same scale from its stored numbers, for maps whose inputs are called `names`."""
        s = cls.__new__(cls)
        s.at, s.mean, s.spread, s.gaps, s.normal = [names.index(n) for n in use], np.asarray(mean, float), np.asarray(spread, float), list(gaps), use.index("F_target")
        s.names = [*use, *[f"{use[j]} there" for j in s.gaps], "sea there"]
        return s

    def __call__(self, x: np.ndarray) -> np.ndarray:
        x = x[:, self.at]
        z = np.nan_to_num((x - self.mean[None, :, None]) / self.spread[None, :, None]).astype(np.float32)
        there = np.isfinite(x)
        return np.concatenate([z, there[:, self.gaps].astype(np.float32), there[:, [self.normal]].astype(np.float32)], axis=1)


def steps_of(names: list[str]) -> list[list[int]]:
    """For the ConvLSTM: the places of the anomaly and of its map of gaps, oldest period first."""
    return [[names.index(n)] + ([names.index(f"{n} there")] if f"{n} there" in names else []) for n in ("anom_k3", "anom_k2", "anom_k1", "anom_k")]


# ---------------------------------------------------------------- learning

def device():
    import torch

    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def make(kind: str, filters: int, names: list[str]):
    from picopast import networks as N

    if kind == "lstm":
        return N.ConvLSTM(len(names), steps_of(names), filters)
    return {"unet": N.UNet, "plain": N.PlainNet, "cell": N.OwnCell}[kind](len(names), filters)


def on_grid(x, cells: np.ndarray):
    """(batch, inputs, study cell) -> (batch, inputs, lat, lon), 0 outside the study cells."""
    import torch

    iy, ix = (torch.as_tensor(v, device=x.device) for v in np.nonzero(cells))
    out = x.new_zeros(*x.shape[:-1], *cells.shape)
    out[..., iy, ix] = x
    return out


def hide(g, names: list[str], rng: np.random.Generator):
    """In half of the maps a random rectangle of up to half the height and width loses what the satellite saw there."""
    at = [i for i, n in enumerate(names) if n.removesuffix(" there") in SEEN]
    h, w = g.shape[-2:]
    for b in range(g.shape[0]):
        if rng.random() < 0.5:
            dy, dx = int(rng.integers(1, h // 2 + 1)), int(rng.integers(1, w // 2 + 1))
            y, x = int(rng.integers(0, h - dy + 1)), int(rng.integers(0, w - dx + 1))
            g[b, at, y:y + dy, x:x + dx] = 0
    return g


def predict(net, x, cells: np.ndarray, batch: int = 32) -> np.ndarray:
    """(period, study cell) chance of being hospitable."""
    import torch

    net.eval()
    iy, ix = np.nonzero(cells)
    with torch.no_grad():
        return np.concatenate([torch.sigmoid(net(on_grid(x[i:i + batch], cells)))[:, iy, ix].float().cpu().numpy() for i in range(0, len(x), batch)])


def cross_entropy(p: np.ndarray, truth: np.ndarray) -> float:
    seen = np.isfinite(truth)
    q, y = np.clip(p[seen].astype(float), 1e-6, 1 - 1e-6), truth[seen]
    return float(-np.mean(np.where(y == 1, np.log(q), np.log(1 - q))))


def fit(kind: str, filters: int, names: list[str], x, truth: np.ndarray, learn: np.ndarray, stop: np.ndarray, cells: np.ndarray, seed: int):
    """One network: learns from the periods `learn`, keeps the pass that is best on the periods `stop`. (network, that pass)"""
    import torch
    from torch.nn import functional as T

    assert not set(learn) & set(stop)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = make(kind, filters, names).to(x.device)
    opt = torch.optim.AdamW(net.parameters(), lr=RATE, weight_decay=DECAY)
    n_steps = PASSES * int(np.ceil(len(learn) / BATCH))
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(opt, n_steps)
    y = torch.as_tensor(np.nan_to_num(truth), device=x.device)
    seen = torch.as_tensor(np.isfinite(truth), device=x.device).float()
    iy, ix = np.nonzero(cells)
    best, state, at = np.inf, None, 0
    for epoch in range(1, PASSES + 1):
        net.train()
        order = rng.permutation(learn)
        for i in range(0, len(order), BATCH):
            b = torch.as_tensor(np.sort(order[i:i + BATCH]), device=x.device)
            logit = net(hide(on_grid(x[b], cells), names, rng))[:, iy, ix]
            loss = (T.binary_cross_entropy_with_logits(logit, y[b], reduction="none") * seen[b]).sum() / seen[b].sum().clamp(min=1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            plan.step()
        score = cross_entropy(predict(net, x[torch.as_tensor(stop, device=x.device)], cells), truth[stop])
        if score < best:
            best, at, state = score, epoch, {k: v.detach().clone() for k, v in net.state_dict().items()}
        elif epoch - at >= PATIENCE:
            break
    net.load_state_dict(state)
    return net, at


def aside(years: np.ndarray, members: int) -> list[int]:
    """The years left aside to decide when to stop, spread over the training years, a different one for every network."""
    years = np.sort(np.unique(years))
    return [int(years[i]) for i in np.unique(np.linspace(0, len(years) - 1, members).round().astype(int))]


def average(name: str, m: dict, learn_years, x_new: np.ndarray, cells: np.ndarray, members: int, keep: Path | None = None) -> tuple[np.ndarray, list[int]]:
    """Mean probability of several networks of one candidate on the maps `x_new`, and the pass each one kept. With `keep` the networks are stored."""
    import torch

    kind, filters, use = KINDS[name]
    inside = np.isin(m["year"], learn_years)
    scale = Scale(m["x"][inside], m["names"], inputs_of(kind, use))
    dev = device()
    x, new = torch.as_tensor(scale(m["x"]), device=dev), torch.as_tensor(scale(x_new), device=dev)
    total, passes, nets = 0.0, [], []
    for seed, year in enumerate(aside(learn_years, members)):
        net, at = fit(kind, filters, scale.names, x, m["truth"], np.flatnonzero(inside & (m["year"] != year)), np.flatnonzero(m["year"] == year), cells, seed)
        total, passes = total + predict(net, new, cells), [*passes, at]
        nets.append({k: v.cpu() for k, v in net.state_dict().items()})
    if keep:
        torch.save({"network": name, "mean": scale.mean.tolist(), "spread": scale.spread.tolist(), "gaps": scale.gaps, "passes": passes, "weights": nets}, keep)
    return total / len(passes), passes


def stored(path: Path, x: np.ndarray, names: list[str], cells: np.ndarray, on: str | None = None) -> np.ndarray:
    """Mean probability of the networks that ``average`` stored, on other maps (their inputs are called `names`). `on` names the device."""
    import torch

    s = torch.load(path, weights_only=True, map_location="cpu")
    kind, filters, use = KINDS[s["network"]]
    scale, dev, total = Scale.again(names, inputs_of(kind, use), s["mean"], s["spread"], s["gaps"]), torch.device(on) if on else device(), 0.0
    new = torch.as_tensor(scale(x), device=dev)
    for w in s["weights"]:
        net = make(kind, filters, scale.names)
        net.load_state_dict(w)
        total = total + predict(net.to(dev), new, cells)
    return total / len(s["weights"])


# ---------------------------------------------------------------- the choice inside 2012-2019

def scores(p: np.ndarray, truth: np.ndarray) -> dict:
    seen = np.isfinite(truth)
    p, y = p[seen].astype(float), truth[seen].astype(float)
    return {"sse": float(np.sum((p - y) ** 2)), "right": float(np.sum((p >= 0.5) == (y == 1))), "n": int(len(y))}


def compare(d: dict, names=tuple(CANDIDATES), file: str = "choice.json") -> dict:
    """Every candidate on four parts of two whole years; finished ones are kept. The same cells as in Part E, or it stops."""
    path = OUT / file
    done = json.loads(path.read_text()) if path.exists() else {}
    present = json.loads(SETTINGS.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for lead in F.LEADS:
        m = None
        for name in names:
            years = np.unique(d["starts"].year.to_numpy()[d["base"]])
            for part in np.array_split(years, 4):
                key = f"{lead}|{part[0]}-{part[-1]}|{name}"
                if key in done:
                    continue
                m = m or training_maps(d, lead)
                held = np.isin(m["year"], part)
                p, passes = average(name, m, [y for y in years if y not in part], m["x"][held], d["cells"], MEMBERS)
                s = scores(p, m["truth"][held])
                ref = present[f"{lead}|{part[0]}-{part[-1]}|present settings"]
                if s["n"] != ref["n"]:
                    raise SystemExit(f"{key}: {s['n']} cells, but Part E had {ref['n']}")
                done[key] = {**s, "passes": passes}
                path.write_text(json.dumps(done, indent=1))
                print(f"{key}: Brier {s['sse'] / s['n']:.4f}, published settings {ref['sse'] / ref['n']:.4f}, passes {passes}", flush=True)
    return done


def table(done: dict, present: dict) -> list[dict]:
    """One row per candidate: at each lead its Brier score, that score divided by the published settings', share right, parts won."""
    out = []
    for name in dict.fromkeys(k.split("|")[2] for k in done):
        row = {"name": name}
        for lead in F.LEADS:
            mine = {k: v for k, v in done.items() if k.startswith(f"{lead}|") and k.endswith(f"|{name}")}
            ref = {k: present["|".join([*k.split("|")[:2], "present settings"])] for k in mine}
            n = sum(v["n"] for v in mine.values())
            row[f"h{lead}"] = {"brier": sum(v["sse"] for v in mine.values()) / n, "right": sum(v["right"] for v in mine.values()) / n,
                               "ratio": sum(v["sse"] for v in mine.values()) / sum(v["sse"] for v in ref.values()),
                               "parts_better": sum(mine[k]["sse"] < ref[k]["sse"] for k in mine), "parts": len(mine),
                               "present_brier": sum(v["sse"] for v in ref.values()) / n, "present_right": sum(v["right"] for v in ref.values()) / n}
        row["score"] = float(np.mean([row[f"h{h}"]["ratio"] for h in F.LEADS]))
        out.append(row)
    return sorted(out, key=lambda r: r["score"])


def control(done: dict, own: dict, present: dict, best: str) -> dict:
    """L7: how much of the best network's gain does a network reach that sees only its own cell? Read as the rule says, for each lead."""
    name, out = next(iter(CONTROL)), {}
    for lead in F.LEADS:
        parts = [k.rsplit("|", 1)[0] for k in own if k.startswith(f"{lead}|")]
        error = {who: [s[f"{p}|{n}"]["sse"] for p in parts] for who, s, n in (("trees", present, "present settings"), ("best", done, best), ("twin", done, TWIN), ("control", own, name))}
        n, total = sum(own[f"{p}|{name}"]["n"] for p in parts), {k: sum(v) for k, v in error.items()}
        gain = total["trees"] - total["best"]
        reached = (total["trees"] - total["control"]) / gain if gain > 0 else None
        behind = sum(c > b for c, b in zip(error["control"], error["best"]))
        reading = ("no gain to explain" if reached is None else "the map" if reached < 0.5 and behind == len(parts) else "not the map" if reached >= 0.5 else "not settled")
        out[f"h{lead}"] = {"brier": {k: v / n for k, v in total.items()}, "ratio": {k: v / total["trees"] for k, v in total.items()}, "reached": reached, "behind_in": behind,
                           "parts": len(parts), "reading": reading}
    return out


def near_half(reached: float | None) -> bool:
    """Is the control so close to the half at which rule L7 draws its line that the reading alone would say too much?"""
    return reached is not None and 0.4 <= reached < 0.6


def weights(d: dict) -> dict:
    """How many numbers each candidate learns."""
    from picopast import networks as N

    m = training_maps(d, F.LEADS[0])
    return {name: N.size(make(kind, filters, Scale(m["x"], m["names"], inputs_of(kind, use)).names)) for name, (kind, filters, use) in KINDS.items()}


# ---------------------------------------------------------------- the final test, once

def verdict(skill: dict) -> str:
    return "better" if skill["lo"] > 0 else "worse" if skill["hi"] < 0 else "no clear difference"


def trees(model: Path, x: np.ndarray) -> np.ndarray:
    """The chances that a saved LightGBM model gives, from a process of its own: LightGBM and PyTorch each bring an OpenMP library, and on a Mac
    the two crash or hang when they share a process."""
    code = "import sys, numpy as np, lightgbm as lgb; np.save(sys.argv[3], lgb.Booster(model_file=sys.argv[1]).predict(np.load(sys.argv[2])))"
    with tempfile.TemporaryDirectory() as t:
        given, answer = Path(t) / "x.npy", Path(t) / "p.npy"
        np.save(given, x)
        subprocess.run([sys.executable, "-c", code, str(model), str(given), str(answer)], check=True)
        return np.load(answer)


def on_the_test(d: dict, lead: int, best: str) -> tuple[dict, np.ndarray, np.ndarray, list[int]]:
    """The rows of 2020-2026, the stored chances of the network and those of the published model on them, and the passes the networks kept."""
    kept = OUT / f"final_h{lead}.npz"
    with np.load(kept) as z:
        if str(z["network"]) != best:
            raise SystemExit(f"{kept} holds {z['network']}, not {best}")
        p, passes = z["chance"], [int(v) for v in z["passes"]]
    te = F.testing(d, lead)
    return te, p[te["target"] - int(np.flatnonzero(d["starts"] >= F.TEST_FROM)[0]), te["cell"]], trees(H.OUT / f"zone_model_h{lead}.txt", te["X"]), passes


def final_lead(d: dict, lead: int, best: str) -> dict:
    """The best network against the published model on 2020-2026, on the cells the published model was scored on."""
    new, kept = test_maps(d, lead), OUT / f"final_h{lead}.npz"
    if not kept.exists():                                                       # the chances are stored before they are scored, so that nothing after the training can lose them
        m = training_maps(d, lead)
        p, passes = average(best, m, np.unique(m["year"]), new["x"], d["cells"], FINAL_MEMBERS, keep=OUT / f"networks_h{lead}.pt")
        np.savez_compressed(kept, chance=p.astype("float32"), passes=passes, network=best)
        del m
    te, mine, published, passes = on_the_test(d, lead, best)
    first, n = int(new["target"][0]), len(new["target"])
    y, t, c = te["y"], te["target"], te["cell"]
    assert np.isfinite(new["truth"]).sum() == len(y)
    known = json.loads((H.OUT / f"forecast_h{lead}.json").read_text())["levels"]["full model"]["brier"]["estimate"]
    assert abs(float(np.mean((published - y) ** 2)) - known) < 1e-6, "the published model does not give its published score"
    probs = {"network": mine, "published": published, "both": (mine + published) / 2, "climatology": te["climatology"], "persistence": te["persistence"]}
    W = F.block_weights(n)
    where = {"everywhere": np.ones(len(y), bool), "in heatwaves": d["hw"][t, c] >= H.storms.HOT, "after cyclones": d["since"][t, c] <= 32}
    out = {"lead": lead, "best": best, "passes": passes, "cells": int(len(y))}
    for name, keep in where.items():
        s = {k: F.period_scores(q[keep], y[keep], t[keep], first, n) for k, q in probs.items()}
        out[name] = {"cells": int(keep.sum()), "level": {k: F.level(v, W) for k, v in s.items()},
                     "network_over": {k: F.compare(s["network"], s[k], W) for k in ("published", "climatology", "persistence")},
                     "both_over_published": F.compare(s["both"], s["published"], W)}
    out["verdict"] = verdict(out["everywhere"]["network_over"]["published"]["brier_skill"])
    return out


def each_year(year: np.ndarray, y: np.ndarray, network: np.ndarray, published: np.ndarray, seed: int = 0) -> dict:
    """Both models in every year of the test, and the Brier skill with whole years redrawn. ``year``: of every scored cell."""
    years, k = np.unique(year, return_inverse=True)
    n = np.bincount(k)
    sse = {who: np.bincount(k, (p.astype(float) - y) ** 2) for who, p in (("network", network), ("published", published))}
    w = np.random.default_rng(seed).multinomial(len(years), np.full(len(years), 1 / len(years)), 2000)
    drawn = 1 - (w @ sse["network"]) / (w @ sse["published"])
    lo, hi = np.quantile(drawn, [0.025, 0.975])
    return {"years": [{"year": int(a), "cells": int(m), "network": float(p / m), "published": float(q / m)} for a, m, p, q in zip(years, n, sse["network"], sse["published"])],
            "better_in": int((sse["network"] < sse["published"]).sum()),
            "whole_years": {"estimate": float(1 - sse["network"].sum() / sse["published"].sum()), "lo": float(lo), "hi": float(hi)}}


def by_year(d: dict, final: dict) -> dict:
    """Looked at after the result, from the stored chances: does one year carry the gain? No part of the rules, no verdict."""
    out = {}
    for lead in F.LEADS:
        te, mine, published, _ = on_the_test(d, lead, final["best"])
        out[f"h{lead}"] = r = each_year(d["starts"].year.to_numpy()[te["target"]], te["y"], mine, published)
        said = final[f"h{lead}"]["everywhere"]["network_over"]["published"]["brier_skill"]["estimate"]
        assert abs(r["whole_years"]["estimate"] - said) < 1e-6, "the years do not add up to the test"
    return out


def run(cfg: Config) -> dict:
    d, present = F.load(cfg), json.loads(SETTINGS.read_text())
    done = compare(d)
    rows = table(done, present)
    best = rows[0]["name"]
    path = OUT / "final.json"
    final = json.loads(path.read_text()) if path.exists() else {}
    if final and final["best"] != best:
        raise SystemExit(f"the final test was already run with {final['best']}; it is run once")
    final = final or {"best": best}
    for lead in F.LEADS:
        if f"h{lead}" not in final:
            final[f"h{lead}"] = final_lead(d, lead, best)
            path.write_text(json.dumps(final, indent=1, default=float))
            print(f"final test, lead {lead}: {best} is {final[f'h{lead}']['verdict']}", flush=True)
    own = compare(d, tuple(CONTROL), "control.json")                          # after the test: it changes nothing there
    res = {"choice": rows, "final": final, "control": control(done, own, present, best), "weights": weights(d), "years": by_year(d, final)}
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, default=float))
    return res
