"""The headline table is assembled from score files only: check it on tiny made-up files."""

import json

import pandas as pd

from picopast import headline


class _Cfg:
    def __init__(self, root):
        self.root = root

    def path(self, key):
        return self.root / key


def test_headline_table_from_score_files(tmp_path, monkeypatch):
    root = tmp_path / "interim"
    for d in ("reconstruct", "harmonise", "rq2", "route_d"):
        (root / d).mkdir(parents=True)
    rows = []
    for g in ("pro", "syn", "peuk"):
        for split in ("spatial", "temporal"):
            for m, sk in (("clim", 0.0), ("ridge", 0.1), ("A", 0.3)):
                rows.append({"group": g, "split": split, "model": m, "n": 10, "rmse": 1.0, "skill": sk,
                             "spearman": 0.5, "coverage_90": 0.89 if m == "A" else None})
    for s in ("snpp", "noaa20"):
        pd.DataFrame(rows).to_csv(root / "reconstruct" / f"validation_{s}_operational.csv", index=False)
    sc = {k: {"skill": 0.2, "spearman": 0.4, "coverage_90": 0.7} for k in ("V1", "V2", "V3")}
    (root / "harmonise" / "results.json").write_text(json.dumps(
        {"groups": {g: {"scores": {"spatial": sc, "temporal": sc}} for g in ("pro", "syn", "peuk")}}))
    q = [{"group": g, "split": s, "inputs": i, "model": "LightGBM", "skill": 0.7, "spearman": 0.9}
         for g in ("pro", "syn", "peuk") for s in ("spatial", "temporal")
         for i in ("full PACE spectrum", "virtual VIIRS (5 bands)")]
    pd.DataFrame(q).to_csv(root / "rq2" / "scores.csv", index=False)
    st = {"rho": 0.5, "lo": 0.2, "hi": 0.6, "n": 100, "n_clusters": 9}
    (root / "route_d" / "results.json").write_text(json.dumps({"groups": {
        g: {"moana_stats": st, "moana_verdict": "pattern consistent", "D2": {"stats": st, "verdict": "x"}}
        for g in ("pro", "syn", "peuk")}}))
    monkeypatch.chdir(tmp_path)
    out = headline.write(_Cfg(tmp_path))
    text = out.read_text()
    assert "| Route A (LightGBM), real VIIRS SNPP | product | 0.30 | 0.30 |" in text
    assert "relative index" in text and "EXPLORATORY" in text and "0.50 [0.20, 0.60]" in text
