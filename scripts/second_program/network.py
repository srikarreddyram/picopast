"""The scores of the deep network, worked out again by a second program.

Written on 29 December 2026. The network's chances come from the project's final test, which stored them before it scored them. The study
waters, what the satellite saw, the season and the scores are made here, as in forecast.py, without any code of the project. So this
checks the scoring, not the training.

    .venv/bin/python scripts/second_program/network.py FOLDER LEAD        FOLDER: the project; LEAD: 1 (days 1-8) or 2 (days 9-16)
"""

import json
import sys
from pathlib import Path

import numpy as np
from forecast import truth, usual


def main(root, lead):
    w = truth(root)
    late = np.flatnonzero(w["year"] >= 2020)
    with np.load(root / f"data/interim/accuracy/deep/final_h{lead}.npz") as z:
        p, name = z["chance"].astype("float64"), str(z["network"])
    if p.shape != (len(late), len(w["study"])):
        raise SystemExit(f"the network has {p.shape} chances; this program finds {len(late)} periods and {len(w['study'])} cells")
    y, f = w["zone"][late], usual(w["zone"], w["base"], w["slot"])[w["slot"][late]]
    use = np.isfinite(y) & np.isfinite(f)
    if not np.isfinite(p[use]).all():
        raise SystemExit("the network has no chance for some cells that were seen")
    block = np.arange(len(late)) // 8                                                                                # 64 days
    n_block = block[-1] + 1
    table = {m: np.stack([np.bincount(block, np.where(use, part, 0).sum(axis=1)) for part in ((q - y) ** 2, (q >= 0.5) == (y == 1), np.ones_like(y))]) for m, q in ((name, p), ("season", f))}
    draws = np.stack([np.bincount(d, minlength=n_block) for d in np.random.default_rng(1).integers(0, n_block, (2000, n_block))])
    out = {"lead": lead, "network": name, "cells scored": int(use.sum()), "periods": len(late)}
    for m, t in table.items():
        s = t.sum(axis=1)
        out["chances" if m == name else m] = {"brier": round(float(s[0] / s[2]), 6), "right": round(100 * float(s[1] / s[2]), 4)}
    skill = [1 - (a @ d)[0] / (b @ d)[0] for a, b in [(table[name], table["season"])] for d in (np.ones(n_block), *draws)]
    out["skill over season"] = [round(float(v), 3) for v in (skill[0], *np.quantile(skill[1:], [0.025, 0.975]))]
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]))
