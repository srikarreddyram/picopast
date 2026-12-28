"""Shared fixture: a complete set of made-up result files that supports the story. No real result is used in tests."""

import json

import pytest


def ci(estimate, lo, hi, p=0.0005):
    return {"estimate": estimate, "lo": lo, "hi": hi, "p": p}


def effect(e, lo, hi, p=0.01):
    return {"effect": e, "lo": lo, "hi": hi, "p": p}


def value(v, lo, hi):
    return {"value": v, "lo": lo, "hi": hi}


def _zone():
    q4 = {"loss": ci(-6e7, -8e7, -4e7), "gain": ci(1.2e7, 4e6, 1.6e7), "ratio": ci(0.2, 0.1, 0.4), "readable": True,
          "strength": {"heatwave": ci(-0.13, -0.15, -0.11), "cyclone": ci(0.10, 0.03, 0.17)},
          "reach": {"heatwave": ci(0.18, 0.12, 0.25), "cyclone": ci(0.04, 0.03, 0.05), "times": ci(4.5, 3.1, 8.1)},
          "estimate": 0.2, "lo": 0.1, "hi": 0.4, "p": 0.0005}
    main = {"Q1": ci(-0.16, -0.18, -0.12), "Q2": ci(0.21, 0.12, 0.27), "Q3": ci(0.19, 0.09, 0.28), "Q4": q4,
            "reset": ci(0.14, 0.04, 0.22), "before_storm": ci(-0.12, -0.20, -0.03), "interaction": ci(0.01, -0.11, 0.11),
            "counts": {"C": {"storms": 45}, "B": {"storms": 23}}}
    read = {"Q1": "as expected", "Q2": "as expected", "Q3": "as expected",
            "Q4": "cyclones give back only part of what heatwaves take"}
    lags = [ci(0.2 - 0.02 * i, 0.15 - 0.04 * i, 0.3) for i in range(8)]        # clear for four periods

    def back(share, lo, hi, readable=True):
        """The balance under another choice, as the two shapes the comparison writes it in."""
        return {"loss": ci(-6e7, -8e7, -4e7), "gain": ci(1.2e7, 4e6, 1.6e7), "readable": readable, **ci(share, lo, hi)}
    return {"main": main, "verdicts": {q: {"p": 0.0005, "holm_p": 0.002, "clear": True, "reading": t}
                                       for q, t in read.items()},
            "class_lags": {"C": lags, "B": [ci(0.2, 0.1, 0.3), ci(0.1, 0.02, 0.2)] + [ci(0.0, -0.1, 0.1)] * 6},
            "placebo": {"Q2": ci(0.0, -0.02, 0.02), "Q3": ci(0.0, -0.05, 0.05)},
            "sensitivity": {"discs of 300 km": {"Q4": back(0.3, 0.1, 0.6)}, "discs of 75 km": {"Q4": back(0.08, 0.01, 0.15, False)},
                            "threshold at the 60th percentile": {"Q4": back(0.17, 0.05, 0.36)},
                            "threshold at the 75th percentile": {"Q4": back(0.16, 0.02, 0.4, False)}},
            "by_sea": {"Bay of Bengal": {"Q4": {**back(0.33, 0.1, 0.7), "ratio": ci(0.33, 0.1, 0.7)}},
                       "Arabian Sea": {"Q4": {**back(0.07, -0.02, 0.2, False), "ratio": ci(0.07, -0.02, 0.2)}}},
            "lags_32_days": {"ratio": ci(0.11, 0.06, 0.2), "readable": True},
            "post_hoc": {k: {"loss": ci(-5e7, -7e7, -3e7), "ratio": ci(r, 0.06, hi)}
                         for k, r, hi in (("same_year_loss", 0.18, 0.37), ("cyclone_seasons_only", 0.29, 0.64))},
            "index_sd": {"Q4": back(0.17, 0.06, 0.33)},
            "records": {k: {"Q4": back(0.2, 0.05, 0.4)} for k in
                        ("main record (with sea temperature), SNPP", "main record, SNPP, 2018-2026 only", "main record, NOAA-20, 2018-2026")},
            "cell_by_cell": {"change": {"first_two": ci(0.18, 0.12, 0.24), "strength": ci(0.09, 0.03, 0.15),
                                        "ratio": ci(0.18, 0.05, 0.35)},
                             "level": {"first_two": ci(0.12, 0.08, 0.16), "strength": ci(0.05, 0.01, 0.09),
                                       "ratio": ci(0.1, 0.02, 0.2)}},
            "halves": {k: {"Q1": ci(-0.15, -0.18, -0.1), "Q2": ci(0.2, 0.1, 0.3), "Q3": ci(0.2, 0.1, 0.3),
                           "cells": ci(0.17, 0.1, 0.24)} for k in ("2012–2019", "2020–2026")},
            "chlorophyll": {"agreement": {"share": 0.9}, "Q4": back(0.19, 0.08, 0.35),
                            "by_sea": {s: {"Q1": ci(-0.16, -0.2, -0.12), "Q2": ci(0.21, 0.12, 0.3), "Q4": back(r, lo, hi, ok),
                                           "agreement": {"share": 0.87}} for s, r, lo, hi, ok in
                                       (("Bay of Bengal", 0.29, 0.09, 0.66, True), ("Arabian Sea", 0.08, -0.01, 0.16, False))}},
            "facts": {"study_area_km2": 7.1e6, "periods": 678, "missing_periods": 4, "storms_in_record": 90},
            "mechanism": {"mld": {"Q1": ci(-2.1, -2.7, -1.5)}, "t100": {"Q2": ci(-0.7, -0.9, -0.5)}}}


def _forecast():
    def lead(right):
        levels = {n: {"brier": ci(0.1, 0.09, 0.11), "right": ci(r, r - 0.01, r + 0.01)} for n, r in
                  (("full model", right), ("climatology", 0.82), ("persistence", 0.80))}
        skill = {"brier_skill": ci(0.3, 0.2, 0.4), "right_gain": ci(0.05, 0.04, 0.06)}
        none = {"brier_skill": ci(0.0, -0.01, 0.01), "right_gain": ci(0.0, -0.01, 0.01)}

        def cond(r, versus):
            return {"cells": 10, "level": {"right": ci(r, r - 0.01, r + 0.01)}, "versus": {"climatology": versus}}
        return {"levels": levels, "versus": {"climatology": skill, "persistence": skill, "history model": none},
                "gates": {"F1": True, "F2": False}, "perfect_over_full": {"brier_skill": ci(0.06, 0.05, 0.07)},
                "conditions": {"after cyclones": cond(0.80, none), "elsewhere": cond(right, skill)}, "test_rows": 1234567}
    return {"h1": lead(0.89), "h2": lead(0.87)}


def _history():
    spans = ((1982, 1996, 0.02, 0.03, (0.7, 0.4, 1.2)), (1997, 2011, 0.05, 0.03, (1.8, 1.3, 2.5)),
             (2012, 2026, 0.17, 0.03, (5.2, 3.2, 8.3)))
    b = [{"from": a, "to": z, "years": 15, "heatwave": ci(h, h / 2, h * 1.5), "cyclone": ci(c, c / 2, c * 1.5),
          "times": ci(*t)} for a, z, h, c, t in spans]
    return {"sea": {"blocks": b, "yearly": []}, "study_waters": {"blocks": b, "yearly": []}, "storms": 200,
            "area_km2": 8.1e6, "record": ["1982-01-01", "2026-11-14"]}


def _stress(h2b=False):
    def one():
        return {"h1": {"Q": effect(0.18, 0.10, 0.25), "lnD": effect(0.06, 0.05, 0.07), "lnS": effect(-0.12, -0.19, -0.04)},
                "h2a": {"dQ": effect(-0.40, -0.51, -0.29), "dlnD": effect(-0.04, -0.06, -0.03),
                        "dlnS": effect(0.36, 0.25, 0.46)},
                "h2b": {k: effect(0.03, -0.15, 0.21) for k in ("dQ", "dlnD", "dlnS")},
                "h3": {**effect(0.87, 0.81, 0.93), "recovery": {"all": {"km_median_days": 16}}},
                "confirmatory": {h: {"p": 0.01, "p_holm": 0.02, "passes": h != "H2b" or h2b}
                                 for h in ("H1-S", "H2a", "H2b", "H3")}}
    return {"counts": {"storms": 83, "points": 896}, "q2": one(), "q3": one(), "transitions": {},
            "bad_post": {"heatwave_minus_normal": effect(0.1, 0.0, 0.2)}}


def _model():
    sk = {"skill": 0.21, "lo": -0.04, "hi": 0.35}
    both = {k: sk for k in ("lgbm vs climatology", "lgbm vs persistence", "ridge vs persistence")}
    t = {"n_points": 5, "n_storms": 2, "rmse": {"climatology": 0.4, "persistence": 0.5, "ridge": 0.3, "lgbm": 0.32},
         "skill": both}
    return {"counts": {}, "primary": {"gate": {"passes": False, "conditions": {"a": False}}, "temporal": t,
                                      "leave_one_storm_out": t, "shap": {"by_group": {"storm": 1.0}}}}


def _bloom():
    t1 = {**effect(-0.008, -0.030, 0.014), "n_storms": 448, "verdict": "no meaningful effect"}
    return {"t1": t1, "secondary": {"T4 storm minus no-storm control": effect(-0.035, -0.057, -0.011)}}


def _ends():
    one = {"all": {"hr": value(4.0, 3.3, 4.8), "share": value(0.005, 0.004, 0.006),
                   "exposed_share_of_days": value(0.0016, 0.001, 0.002)}, "verdict": "storms make heatwaves end more often"}
    return {"W1": {"primary": {"north": one, "pooled": one}}}


def _gate():
    n = {"n": 180, "n_clusters": 12}
    ok, no = {"rho": 0.51, "lo": 0.24, "hi": 0.64, **n}, {"rho": 0.1, "lo": -0.1, "hi": 0.3, **n}
    return {"groups": {"peuk": {"moana_stats": ok, "moana_verdict": "pattern consistent"},
                       **{g: {"moana_stats": no, "moana_verdict": "inconclusive"} for g in ("syn", "pro")}}}


def _ships():
    row = {"group": "peuk", "estimate": "index", "rho": -0.05, "lo": -0.3, "hi": 0.2, "n": 70, "n_clusters": 4, "verdict": "not consistent"}
    ocean = {"index": {"rho": 0.8, "lo": 0.6, "hi": 0.9, "n": 75}, "chl": {"rho": 0.81, "lo": 0.61, "hi": 0.9, "n": 75},
             "difference": {"diff": -0.01, "diff_lo": -0.05, "diff_hi": 0.06}}
    south = {"index": {"rho": 0.45, "lo": 0.35, "hi": 0.55, "n": 300, "n_clusters": 6}, "chl": {"rho": 0.36, "lo": 0.26, "hi": 0.46, "n": 300},
             "difference": {"diff": 0.09, "diff_lo": 0.02, "diff_hi": 0.15}}
    deep = {k: {"rho": 0.3, "lo": 0.1, "hi": 0.4, "n": 150} for k in ("index", "chl")} | {"difference": {"diff": 0.0, "diff_lo": -0.1, "diff_hi": 0.1}}
    return {"tara": {"groups": {"peuk": {"all": ocean, "verdict": "consistent"}}},
            "south": {"groups": {"peuk": {"all": south, "deep": deep, "verdict": "consistent"}}},
            "record": {"rows": [row], "control": {"index_range": [-1.4, -0.3], "thresholds": {"Arabian Sea": 0.6, "Bay of Bengal": -0.1},
                                                  "satellite_vs_ship_chl": {"rho": 0.05, "lo": -0.2, "hi": 0.3, "n": 60}}},
            "bay": {"station_days": 500, "groups": {"peuk": {"stats": {"n": {"value": 9}}, "verdict": "insufficient_matchups"}}}}


def _live():
    """The forecast for days that have not happened yet: two issues' worth of days, none seen so far."""
    def level(r):
        return {"right": ci(r, r - 0.01, r + 0.01), "brier": ci(0.1, 0.09, 0.11)}

    def lead(right, after):
        skill = {"brier_skill": ci(0.3, 0.2, 0.4), "right_gain": ci(0.05, 0.04, 0.06)}
        one = {"cells": 500, **{k: {"right": r, "brier": 0.1} for k, r in (("p", after), ("season", 0.81), ("stays", 0.8))}}
        return ({"cells": 1000, "periods": 310, "passes": True, "versus": dict.fromkeys(("season", "persistence", "Suomi NPP"), skill),
                 "level": {"NOAA-20": level(right), "Suomi NPP": level(right), "season": level(0.82), "persistence": level(0.8)}},
                {"periods": 11, "all": one, "by_period": [{"start": "2026-09-30", "end": "2026-10-07", **one}, {"start": "2026-12-19", "end": "2026-12-26", **one}]})
    (s1, a1), (s2, a2) = lead(0.89, 0.85), lead(0.87, 0.84)
    seas = {"Arabian Sea": 0.75, "Bay of Bengal": 0.7}
    issue = {"file": "forecast_from_2026-12-26.nc", "made_at_utc": "2026-12-28 04:52", "data_until": "2026-12-26", "expected": seas, "called": seas,
             "normal": {"Arabian Sea": 0.8, "Bay of Bengal": 0.72}, "score": None}
    return {"newest": "2026-12-26", "stand_in": {"h1": s1, "h2": s2}, "after": {"h1": a1, "h2": a2}, "missing_periods": [],
            "quick_files": {"periods": 7, "cells": 1000, "same_call": 0.96, "enough": True, "difference": 0.01, "from": "2026-09-30", "to": "2026-11-24"},
            "issues": [issue | {"lead": 1, "start": "2026-12-27", "end": "2026-12-31", "before_it_began": False},
                       issue | {"lead": 2, "start": "2027-01-01", "end": "2027-01-08", "before_it_began": True}]}


def _ruler(root):
    """How good the ruler is: more satellites, another sea, other settings."""
    from picopast import story

    def model(cut):
        one = {"rmse": 0.13, "error_cut": ci(cut, cut - 0.01, cut + 0.01), "right": ci(0.87, 0.86, 0.88), "right_season": 0.79}
        return {"places": one, "times": one, "passes": cut >= 0.03, "seen": {}}

    def sea(right, season):
        return {"rho": ci(0.7, 0.6, 0.8), "right": ci(right, right - 0.02, right + 0.02), "season_right": season, "carries_over": True}
    away = "South China Sea"
    data = {"inputs": {"chosen": None, "candidates": {"present": model(0.0), "neighbours": model(0.01), "aqua": model(0.02), "noaa20": model(0.05)}},
            "elsewhere": {"scores": {"as it is": {"Arabian Sea": sea(0.88, 0.8), "Bay of Bengal": sea(0.86, 0.8), away: sea(0.75, 0.7)},
                                     f"as it is, taught in the {away}": {away: sea(0.85, 0.7)},
                                     **{f"colour, {a}": {b: sea(0.8, 0.7) for b in ("Arabian Sea", "Bay of Bengal", away)}
                                        for a in ("Arabian Sea", "Bay of Bengal", away)}},
                          "example": {"start": "2026-05-17", "end": "2026-05-24", "right": 0.87}},
            "settings": {"ranking": {"255 leaves": 0.99, "present settings": 1.0, "15 leaves": 1.01}, "final": {"best": "255 leaves", "replaces": False}}}
    for name, (file, _) in story.RULER.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(json.dumps(data[name]))


def _review0(root):
    """The files that answer the five questions of Review 0, and two that the panel answers use."""
    ship = {"rho": 0.44, "lo": 0.19, "hi": 0.56, "n": 165, "n_clusters": 11, "northernmost": 24.0}
    edge = {"rho": 0.3, "lo": -0.5, "hi": 0.7, "n": 15, "n_clusters": 1, "northernmost": 7.5}
    importance = {"r486_551": 0.4, "r443_551": 0.1, "mbr": 0.14, "sst": 0.16, "lat": 0.2}
    nasa = {"n_compared": 1234, "median_abs_dlog10": 0.00173, "p95_abs_dlog10": 0.01}
    lags = [f"study_box,{index},{lag},peuk,{r},170,50,0.001,{p}" for index, best in (("DMI", -0.45), ("ONI", -0.55))
            for lag, r, p in ((0, best, 0.01), (1, best / 2, 0.2))]
    phases = [f"study_box,{p},peuk,2012–2025,14,{d},{d - 0.05},{d + 0.05}" for p, d in
              (("ne_monsoon", 0.4), ("spring_intermonsoon", -0.4), ("sw_monsoon", -0.1), ("fall_intermonsoon", 0.1))]
    files = {
        "reconstruct/validation_snpp_operational.csv": ["group,split,model,skill", "peuk,temporal,clim,0.0", "peuk,temporal,C,0.02",
                                                        "peuk,temporal,A,0.41", "peuk,spatial,A,0.9", "syn,temporal,A,0.1"],
        "reconstruct/final_snpp_operational.json": {"peuk": {"index_sd": 0.4}},
        "rq2/scores.csv": ["group,split,inputs,model,skill", "peuk,temporal,full PACE spectrum,LightGBM,0.74",
                           "peuk,temporal,full PACE spectrum,ridge,0.6", "peuk,temporal,virtual VIIRS (5 bands),LightGBM,0.57"],
        "route_b/scores.csv": ["group,split,inputs,skill", "peuk,temporal,virtual,0.5", "peuk,temporal,real-trained,0.31"],
        "../products/reconstruction/snpp_vs_noaa20_8D.csv": ["time,peuk_n,peuk_in_snpp_interval,peuk_diff", "2018-01-01,100,99,0.008",
                                                             "2018-01-09,100,95,-0.004", "2018-01-17,100,97,0.012"],
        "climate/lag_correlations_no_sst_snpp.csv": ["region,index,lag_months,group,r,n,n_eff,p,p_fdr", *lags],
        "climate/monsoon_no_sst_snpp.csv": ["region,phase,group,years,n_years,difference,lo,hi", *phases],
        "check_c_by_sea_operational.json": {"peuk": {"Arabian Sea": ship, "Bay of Bengal": edge}},
        "shap/results.json": {"route_a": {"peuk": {"importance": importance}}},
        "moana/atlantic_check.json": {"peuk": nasa}}
    for name, x in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(x) if isinstance(x, dict) else "\n".join(x) + "\n")


def _checks(root):
    """The maps and the matrices that the backup slides show."""
    def score(right, hit):
        return {"right": ci(right, right - 0.02, right + 0.02), "hit": ci(hit, hit, hit), "no_caught": ci(0.89, 0.88, 0.9)}
    names = {"Forecast, 8 days ahead": (0.88, 0.87), "Record, picoeukaryotes: six months it never saw": (0.86, 0.8),
             "Ship counts of 1993–2005, picoeukaryotes": (0.7, 0.7), "Energy-stress model, each storm left out": (0.94, 0.0)}
    storm = {"name": "Amphan", "sea": "Bay of Bengal", "file": "zones_cyclone_bay_of_bengal.png", "share": [0.01, 0.43], "usual": [0.05, 0.03], "compared": 0.6}
    (root / "accuracy" / "confusion.json").write_text(json.dumps({"matrices": [{"name": k, "score": score(*v)} for k, v in names.items()]}))
    (root / "accuracy" / "zone_maps.json").write_text(json.dumps({"cyclones": [storm]}))


def write_results(root):
    """Every file the story reads, under `root` (the stand-in for data/interim). Returns the contents by name."""
    from picopast import story

    data = {"zone": _zone(), "forecast": _forecast(), "history": _history(), "stress": _stress(), "model": _model(),
            "bloom": _bloom(), "ends": _ends(), "gate": _gate(), "ships": _ships(), "live": _live()}
    for name, (file, _) in story.FILES.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(json.dumps(data[name]))
    t1 = data["bloom"]["t1"]
    clouds = {"diff": effect(-0.21, -0.28, -0.13), "adjusted": {"heatwave": -0.15, "lo": -0.22, "hi": -0.09, "p": 0.001}}
    (root / "stress" / "cloud_bias.json").write_text(json.dumps({"q1": clouds, "q2": {"t1_original": t1}}))
    (root / "climate").mkdir()
    (root / "climate" / "peuk_no_sst_snpp_validation.csv").write_text(
        "group,split,model,n,rmse,skill,spearman,right_side,right_side_season\n"
        "peuk,spatial,A without sst,1000,0.13,0.41,0.90,0.87,0.81\n"
        "peuk,temporal,A without sst,1000,0.14,0.37,0.84,0.86,0.79\n")
    _review0(root)
    _ruler(root)
    _checks(root)
    return data


@pytest.fixture
def results_root(tmp_path):
    root = tmp_path / "interim"
    write_results(root)
    return root
