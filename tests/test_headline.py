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


def test_stress_rows_from_result_files(tmp_path):
    import json

    ci = {"effect": -0.1, "lo": -0.2, "hi": -0.05, "p": 0.01}
    conf = {h: {"p_holm": 0.02, "passes": h != "H2b"} for h in ("H1-S", "H2a", "H2b", "H3")}
    r = {"h1": {"lnS": ci}, "h2a": {"dQ": ci}, "h2b": {"dQ": ci}, "h3": {"effect": 0.8, "lo": 0.7, "hi": 0.9},
         "confirmatory": conf}
    (tmp_path / "storms_results.json").write_text(json.dumps({"counts": {"points": 9, "storms": 3}, "q2": r, "q3": r}))
    t = {"n_points": 5, "n_storms": 2, "rmse": {"climatology": 0.4, "persistence": 0.5, "ridge": 0.3, "lgbm": 0.32},
         "skill": {"lgbm vs climatology": {"skill": 0.2, "lo": -0.04, "hi": 0.35},
                   "lgbm vs persistence": {"skill": 0.4, "lo": 0.2, "hi": 0.5}}}
    (tmp_path / "model_results.json").write_text(json.dumps({"primary": {
        "gate": {"passes": False}, "temporal": t, "leave_one_storm_out": t}}))
    text = "\n".join(headline.stress_lines(tmp_path))
    assert "gate FAILED" in text and "| H2b |" in text and "no / no" in text and "yes / yes" in text
    assert "| 0.400 | 0.500 | 0.300 | 0.320 |" in text          # every baseline column present
    assert headline.stress_lines(tmp_path / "missing") == []


def test_accuracy_rows_follow_the_result_files(results_root):
    root = results_root / "accuracy"
    f = root / "ship_checks_new.json"
    d = json.loads(f.read_text())
    d["record"]["rows"][0]["words"] = "the record"
    f.write_text(json.dumps(d))
    text = "\n".join(headline.accuracy_lines(root))
    assert "| picoeukaryotes | the record | −0.05 [−0.30, 0.20] | 70 (4) | not consistent |" in text
    assert "| MODIS-Aqua | 2.0% [1.0, 3.0] | 2.0% [1.0, 3.0] | fails |" in text and "information only" in text
    assert "does not pass the rule" in text
    (root / "settings" / "summary.json").unlink()
    assert "Are the settings right?" not in "\n".join(headline.accuracy_lines(root))
