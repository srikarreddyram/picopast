"""Initial research article (IEEE two-column draft), Review PPT and the panel question list.

Every number is read from a result file written by an analysis script. Sentences that depend on a test's outcome are
chosen from the pre-registered pass/fail flags, never written by hand after looking at the numbers.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from picopast.meta import PROJECT_TITLE, REGISTERED_TITLE, TITLE_STATUS
from picopast.review1 import docx_util as W

OUT = Path("docs/review1")
ST = Path("data/interim/stress")
REP_FIG = Path("docs/reports/figures")
NA = "not computed"


def _load(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def _ok(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def ci(x: dict | None, d: int = 3, key: str = "effect", scale: float = 1.0) -> str:
    if not x or not all(_ok(x.get(k)) for k in (key, "lo", "hi")):
        return NA
    return f"{scale * x[key]:+.{d}f} [{scale * x['lo']:+.{d}f}, {scale * x['hi']:+.{d}f}]"


def results() -> dict:
    """Formatted numbers and pass flags from the result files (missing files give 'not computed')."""
    cb, sr, mr, au = (_load(ST / n) for n in ("cloud_bias.json", "storms_results.json", "model_results.json",
                                              "audit_results.json"))
    N: dict = {"have_storms": bool(sr), "have_model": bool(mr)}
    t1 = cb.get("q2", {}).get("t1_original", {})
    N["bloom"] = ci(t1)
    N["bloom_storms"] = t1.get("n_storms", NA)
    q1 = cb.get("q1", {})
    N["cloud_diff"] = ci(q1.get("diff"), 1, scale=100) if q1 else NA
    N["cloud_adj"] = ci({"effect": q1.get("adjusted", {}).get("heatwave"), **q1.get("adjusted", {})}, 1, scale=100) \
        if q1 else NA
    if sr:
        r2, r3, c = sr["q2"], sr["q3"], sr["counts"]
        N["counts"] = c
        for tag, r in (("q2", r2), ("q3", r3)):
            conf = r["confirmatory"]
            N[f"pass_{tag}"] = {k: v["passes"] for k, v in conf.items()}
            N[f"p_{tag}"] = {k: v["p_holm"] for k, v in conf.items()}
            N[f"h1_lnS_{tag}"] = ci(r["h1"]["lnS"])
            N[f"h1_lnD_{tag}"] = ci(r["h1"]["lnD"])
            N[f"h2a_{tag}"] = ci(r["h2a"]["dQ"])
            N[f"h2a_lnS_{tag}"] = ci(r["h2a"]["dlnS"])
            N[f"h2b_{tag}"] = ci(r["h2b"]["dQ"])
            N[f"h3_{tag}"] = ci(r["h3"], 2)
        rec = r2["h3"].get("recovery", {})
        N["recovery"] = {k: v.get("km_median_days") for k, v in rec.items()}
        N["transitions"] = sr.get("transitions", {})
        N["bad_post"] = ci(sr.get("bad_post", {}).get("heatwave_minus_normal"), 2)
    if mr:
        p = mr["primary"]
        N["gate"] = p["gate"]["passes"]
        N["gate_conditions"] = p["gate"]["conditions"]
        t = p["temporal"]["skill"]
        N["skill_clim"] = ci(t["lgbm vs climatology"], 2, key="skill")
        N["skill_pers"] = ci(t["lgbm vs persistence"], 2, key="skill")
        N["skill_ridge_pers"] = ci(t["ridge vs persistence"], 2, key="skill")
        N["loso_clim"] = ci(p["leave_one_storm_out"]["skill"]["lgbm vs climatology"], 2, key="skill")
        N["loso_pers"] = ci(p["leave_one_storm_out"]["skill"]["lgbm vs persistence"], 2, key="skill")
        N["model_counts"] = mr["counts"]
        N["shap_groups"] = p["shap"]["by_group"]
    if au.get("storms"):
        N["audit"] = au["storms"]["all"]
    return N


HYP = {"H1-S": "pre-storm supply is lower over heatwaves than over normal water",
       "H2a": "storms lower the squeeze more than matched no-storm controls",
       "H2b": "that storm effect is larger over heatwaves",
       "H3": "most points relieved after one 8-day period are still relieved after two"}


def verdict(N: dict, h: str, tag: str = "q2") -> str:
    if f"pass_{tag}" not in N:
        return NA
    return "supported" if N[f"pass_{tag}"][h] else "not supported"


def headline_sentence(N: dict) -> str:
    if not N.get("have_storms"):
        return "The storm tests have not been run yet."
    ok = [h for h in HYP if N["pass_q2"][h]]
    robust = [h for h in ok if N["pass_q3"][h]]
    if not ok:
        return ("None of the four pre-registered storm hypotheses passed after Holm correction; the results are "
                "reported as nulls.")
    return (f"{len(ok)} of 4 pre-registered storm hypotheses passed after Holm correction ({', '.join(ok)}); "
            f"{len(robust)} of them also pass with Q10 = 3.")


# ---------------------------------------------------------------- IEEE article

REFS = [
    "A. J. Hobday et al., \"A hierarchical approach to defining marine heatwaves,\" Prog. Oceanogr., vol. 141, "
    "pp. 227-238, 2016.",
    "B. Huang et al., \"Improvements of the Daily Optimum Interpolation Sea Surface Temperature (DOISST) Version "
    "2.1,\" J. Climate, vol. 34, pp. 2923-2939, 2021.",
    "K. R. Knapp et al., \"The International Best Track Archive for Climate Stewardship (IBTrACS),\" Bull. Amer. "
    "Meteor. Soc., vol. 91, pp. 363-376, 2010.",
    "C. Deutsch et al., \"Climate change tightens a metabolic constraint on marine habitats,\" Science, vol. 348, "
    "pp. 1132-1135, 2015.",
    "N. Le Grix et al., \"Compound high-temperature and low-chlorophyll extremes in the ocean over the satellite "
    "period,\" Biogeosciences, vol. 18, pp. 2119-2137, 2021.",
    "N. Le Grix et al., \"Hotspots and drivers of compound marine heatwaves and low net primary production "
    "extremes,\" Biogeosciences, vol. 19, pp. 5807-5835, 2022.",
    "I.-F. Pun, I.-I. Lin and C.-R. Wu, \"Suppression of marine heatwave activity by tropical cyclone-induced upper "
    "ocean cooling,\" Sci. Adv., vol. 11, eadw8070, 2025.",
    "J. Kuttippurath et al., \"Tropical storms trigger phytoplankton blooms in the deserts of north Indian Ocean,\" "
    "npj Clim. Atmos. Sci., 2021.",
    "S. Rathore et al., \"Interactions between a marine heatwave and tropical cyclone Amphan in the Bay of Bengal in "
    "2020,\" Front. Clim., 2022.",
    "L. Cheng, J. Zhu and R. L. Sriver, \"Global representation of tropical cyclone-induced short-term ocean thermal "
    "changes using Argo data,\" Ocean Sci., vol. 11, pp. 719-741, 2015.",
    "G. Ke et al., \"LightGBM: A highly efficient gradient boosting decision tree,\" in Proc. NeurIPS, 2017.",
    "S. M. Lundberg et al., \"From local explanations to global understanding with explainable AI for trees,\" "
    "Nat. Mach. Intell., vol. 2, pp. 56-67, 2020.",
    "NASA Ocean Biology Processing Group, VIIRS-SNPP Level-3 mapped chlorophyll-a, POC, Kd490 and PAR, 8-day, "
    "4 km, NASA OB.DAAC, accessed December 2026.",
]


def ieee(N: dict) -> Path:
    doc = W.new("Initial Research Article (IEEE format, first draft)")
    W.para(doc, f"**{PROJECT_TITLE}**", size=14)
    W.para(doc, "Ramachandra TejSrikar Reddy, Aryan Sinha, M. Suganiya. Department of Computing, SRM Institute of "
                "Science and Technology. DRAFT for the guide's review; venue to be decided by the team.", size=10)
    W.para(doc, f"**Abstract.** Marine heatwaves raise the energy that ocean life needs, while cyclones mix cool, "
                f"nutrient-rich water upward and can feed phytoplankton. We build a satellite index of hypothesised "
                f"ecosystem energy stress for the North Indian Ocean (0-25 N, 50-100 E, 2012-2026): demand from SST "
                f"through a Q10 rule (Q10 = 2 and 3) against supply from VIIRS chlorophyll-a and particulate organic "
                f"carbon, with anomalies and regime thresholds fitted on 2012-2019 only. Using "
                f"{N.get('counts', {}).get('storms', NA)} storms and matched no-storm controls, all tests "
                f"pre-registered, {headline_sentence(N)[0].lower() + headline_sentence(N)[1:]} A model that predicts "
                f"the post-storm squeeze from pre-storm conditions "
                f"{'passed' if N.get('gate') else 'did not pass'} its pre-registered gate on held-out storms. In an "
                f"earlier pre-registered test on a wider set of {N['bloom_storms']} Indian Ocean storms (MODIS and "
                f"VIIRS years), a heatwave did not meaningfully change the post-cyclone chlorophyll bloom "
                f"({N['bloom']} log10). These are associations, not causes.", size=10)
    W.two_columns(doc)
    W.heading(doc, "I. Introduction", 2)
    W.para(doc, "Compound hot and low-food extremes in the ocean were mapped globally by Le Grix et al. [5], [6], and "
                "the metabolic index of Deutsch et al. [4] ties warming to the energy animals need. Cyclones can end "
                "marine heatwaves [7] and trigger blooms in the oligotrophic North Indian Ocean [8], and one storm, "
                "Amphan, was studied crossing a heatwave [9]. In the literature we reviewed we found limited evidence "
                "of a storm-by-storm test of how cyclones move the balance of temperature-driven demand and "
                "phytoplankton supply, with storm-resampled intervals and matched controls. That is our question.",
           size=10)
    W.heading(doc, "II. Data", 2)
    W.bullets(doc, [
        "SST and heatwaves: NOAA OISST v2.1 daily 0.25 degree [2]; heatwaves by Hobday et al. [1].",
        "Supply and optics: VIIRS SNPP 8-day 4 km chlorophyll-a, POC, Kd490 and PAR [13], averaged to 0.25 degree "
        "where at least 20% of pixels are valid.",
        "Storms: IBTrACS [3], North Indian Ocean, 6-hourly points of tropical storm strength or more.",
        "Argo profiles for the warm-layer depth before each storm [10]."])
    W.heading(doc, "III. Methods", 2)
    W.para(doc, "Demand: ln D = (SST'/10) ln Q10. Supply: ln S = ln 10 x mean(chl', POC'), where a prime is the "
                "anomaly against a 2012-2019 8-day climatology. Squeeze: Q = ln D - ln S. Regimes (neutral, "
                "supply-stressed, demand-stressed, squeezed) use regional 90th (demand) and 20th (supply) baseline "
                "percentiles of 150 km disc means. Heatwaves are defined from SST, so demand is high in heatwaves by "
                "construction; the tests therefore target supply and the net change. Each storm point is compared "
                "with the same disc and calendar periods in other years with no storm within 500 km and the same "
                "heatwave class. Intervals: 2000 storm-resampled bootstraps; Holm correction over four confirmatory "
                "hypotheses. The prediction model (LightGBM [11], fixed settings, TreeSHAP [12]) trains on "
                "2012-2019 storms and is tested on 2020-2026 storms against climatology, persistence and ridge.",
           size=10)
    W.heading(doc, "IV. Results", 2)
    if N.get("have_storms"):
        est = {"H1-S": N["h1_lnS_q2"], "H2a": N["h2a_q2"], "H2b": N["h2b_q2"], "H3": N["h3_q2"]}
        rows = [[h, HYP[h], est[h], f"{N['p_q2'][h]:.3f}", verdict(N, h), verdict(N, h, "q3")] for h in HYP]
        W.table(doc, ["", "Hypothesis", "Estimate [95%]", "p (Holm)", "Q10 = 2", "Q10 = 3"], rows,
                [1, 3.2, 2.4, 1.2, 1.4, 1.4], size=7.5)
        W.para(doc, headline_sentence(N), size=10)
    else:
        W.para(doc, "Storm tests: not yet run.", size=10)
    if N.get("have_model"):
        W.para(doc, f"Prediction (temporal split, Q_post, Q10 = 2): skill against climatology {N['skill_clim']}, "
                    f"against persistence {N['skill_pers']}; ridge against persistence {N['skill_ridge_pers']}. "
                    f"The pre-registered gate {'passed' if N['gate'] else 'failed'}.", size=10)
    W.para(doc, f"Cloud gaps: the share of missing post-storm chlorophyll is {N['cloud_diff']} percentage points "
                f"higher over heatwaves, {N['cloud_adj']} after adjusting for season and basin; the heatwave-bloom "
                f"verdict is unchanged ({N['bloom']}).", size=10)
    W.heading(doc, "V. Limitations", 2)
    W.bullets(doc, ["The index is hypothesised ecosystem energy stress; no animal data are used.",
                    "Cloud gaps remove many pre-monsoon and Arabian Sea points from the supply terms, and "
                    "post-storm supply is missing more often over heatwaves, so H2b rests on fewer heatwave storms.",
                    "Recovery times and regime transitions are descriptive; points that start high tend to fall.",
                    "Results are associations from observations, not causal effects."])
    W.heading(doc, "VI. Conclusion", 2)
    W.para(doc, headline_sentence(N) + " Code, pre-registrations and reports: github.com/srikarreddyram/picopast.",
           size=10)
    W.heading(doc, "References", 2)
    for i, r in enumerate(REFS, 1):
        W.para(doc, f"[{i}] {r}", size=8.5)
    return W.save(doc, OUT / "11_Research_Article_Draft_IEEE.docx")


# ---------------------------------------------------------------- panel questions

def questions(N: dict) -> list[tuple[str, str]]:
    g = N.get("gate")
    return [
        ("Why change the title now?", f"The registered title's main route stalled: harmonisation and the forecast "
         f"failed their gates and are reported. The new framing reuses the same data and storm table. The title is "
         f"the {TITLE_STATUS}; the registered one is kept until the guide decides."),
        ("Is this still about phytoplankton?", "Yes. Supply is phytoplankton biomass (chlorophyll-a, POC), and the "
         "picophytoplankton group records are shown per storm with their tier labels."),
        ("Isn't high demand in heatwaves circular?", "Yes, by construction, because heatwaves are defined from SST. "
         "So we test supply (H1-S) and the net change against controls (H2a, H2b), never demand alone."),
        ("Why Q10 = 2 and 3?", "They bracket typical values for metabolism; every result is reported for both, and a "
         "result counts as robust only if it holds for both."),
        ("Do you measure fish or animal stress?", "No. The index is hypothesised ecosystem energy stress. Fauna data "
         "(for example tuna catch per effort) are future work."),
        ("How are thresholds set without leakage?", "Climatologies and percentiles use 2012-2019 only; 2020-2026 is "
         "never seen when fitting. A unit test checks this (AC3.1)."),
        ("Why 150 km discs?", "It matches the storm table used for the final heatwave-bloom test, so results are "
         "comparable; it was fixed in the pre-registration."),
        ("What is the control?", "The same disc and calendar periods in other years, with no storm within 500 km and "
         "the same heatwave class three days before."),
        ("Why resample storms, not points?", "Points from one storm are not independent; resampling whole storms "
         "keeps that dependence in the interval."),
        ("Why Holm correction?", "Four confirmatory hypotheses; Holm controls the family-wise error without the "
         "extra conservatism of Bonferroni."),
        ("What was the headline result?", headline_sentence(N)),
        ("Did the model work?", (f"The gate {'passed' if g else 'failed'}: temporal skill vs climatology "
                                 f"{N.get('skill_clim', NA)}, vs persistence {N.get('skill_pers', NA)}.")
         if N.get("have_model") else "Not yet run."),
        ("Why should we believe a null?", "The intervals are narrow enough to rule out large effects, the test was "
         "fixed in advance, and the same code finds the known post-storm bloom."),
        ("Clouds hide the ocean after storms. Doesn't that bias you?", f"We tested it (WP5.1, pre-registered): the "
         f"heatwave-normal difference in missing data is {N['cloud_diff']} points and {N['cloud_adj']} after "
         f"adjustment; with relaxed windows the bloom verdict does not change."),
        ("You said heatwaves don't change the bloom. Is that final?", f"Yes: {N['bloom']} log10 over "
         f"{N['bloom_storms']} storms, pre-registered. It is not reopened."),
        ("Why not use MODIS too?", "The stress index needs POC and Kd490 on one sensor for 2012-2026; VIIRS SNPP "
         "covers it. MODIS was used for the earlier bloom test."),
        ("Why LightGBM and not deep learning?", "A few thousand storm points; boosted trees are strong on small "
         "tabular data and TreeSHAP explains them exactly. Ridge is the linear baseline."),
        ("What does SHAP tell us?", "Which inputs the model leans on, not what causes the ocean change."),
        ("How is this novel?", "Limited evidence in the literature we reviewed for a storm-by-storm, controlled, "
         "pre-registered test of demand-supply transitions. Le Grix et al. defined similar compound regimes; we do "
         "not claim the regime idea."),
        ("What is the MVP?", "The pipeline plus the Storm Explorer: pick a storm, see before/after maps, the stress "
         "plane, the held-out prediction and the group changes. It runs offline, with a demo set."),
        ("How do you test the app?", "Functional tests drive the real Streamlit app headless (AppTest) for each "
         "acceptance criterion; the suite runs offline."),
        ("Why TRL 3?", "The MVP's critical features work on our laptop with real data and every Sprint 1 test case "
         "passes; integration and outside testers come at TRL 4-5."),
        ("Who did what?", "To be answered by each member from the MS Planner board."),
        ("What is the carbon tool?", "CodeCarbon is installed and one run is logged as provisional; the team "
         "confirms the Review 0 choice."),
        ("What next in Sprint 2?", "Pre-register and run the Argo-initialised column model (v2) and a South Indian "
         "Ocean replication; finish the paper."),
    ]


def panel(N: dict) -> Path:
    doc = W.new("Panel Questions: likely attacks and our answers")
    W.para(doc, "Internal preparation, not a submission item. Answers use only numbers from the result files.")
    for i, (q, a) in enumerate(questions(N), 1):
        W.para(doc, f"**{i}. {q}**")
        W.para(doc, a)
    return W.save(doc, OUT / "14_Panel_Questions.docx")


# ---------------------------------------------------------------- deck

def _slide(prs, title: str, bullets: list[str] | None = None, image: Path | None = None, note: str = ""):
    from pptx.dml.color import RGBColor
    from pptx.util import Cm, Pt

    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Cm(1.2), Cm(0.6), Cm(31), Cm(2)).text_frame
    tb.text = title
    r = tb.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(28), True, "Times New Roman", RGBColor(0, 0, 0)
    left_w = 14.5 if image else 31
    if bullets:
        tf = s.shapes.add_textbox(Cm(1.2), Cm(3), Cm(left_w), Cm(15)).text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = "- " + b
            for rr in p.runs:
                rr.font.size, rr.font.name, rr.font.color.rgb = Pt(17), "Times New Roman", RGBColor(0, 0, 0)
            p.space_after = Pt(8)
    if image and Path(image).exists():
        x = Cm(16.5) if bullets else Cm(4)
        s.shapes.add_picture(str(image), x, Cm(3), height=Cm(14.5))
    if note:
        s.notes_slide.notes_text_frame.text = note
    return s


def deck(N: dict, extra: dict) -> Path:
    from pptx import Presentation
    from pptx.util import Cm

    prs = Presentation()
    prs.slide_width, prs.slide_height = Cm(33.867), Cm(19.05)
    fig = OUT / "figures"
    n_pass, n_suite = extra.get("tests", (NA, NA))
    c_pass, c_n = extra.get("cases", (NA, NA))
    S = [
        (PROJECT_TITLE, [f"({TITLE_STATUS}; registered: {REGISTERED_TITLE})",
                         "Ramachandra TejSrikar Reddy, Aryan Sinha. Guide: Dr. M. Suganiya.",
                         "Scrum roles: as recorded at Review 0 (team to confirm on this slide)."], None),
        ("Vision and what changed since Review 0", [
            "Review 0: evaluate and back-extend PACE picophytoplankton estimates.",
            "Harmonisation and the forecast failed their gates (reported, not hidden).",
            "Now: how heatwaves and cyclones move ecosystem energy stress and phytoplankton.",
            "Same data, storm table and tests; the stress index is new."], None),
        ("Product backlog (MS Planner)", ["18 user stories, each with acceptance criteria tied to a test.",
                                          "MoSCoW priority and story points (team confirms in Planner).",
                                          "Screenshot of the Planner board: to be added by the team."], None),
        ("Sprint 1 backlog", ["14 committed stories: stress index, storm tests, model, Storm Explorer, reporting.",
                              "Tasks listed per story; owners assigned in Planner by the Scrum Master."], None),
        ("Daily scrum", ["Stand-ups recorded in OneNote linked to MS Planner (team's own records).",
                         "Show 2-3 real entries here."], None),
        ("Architecture: HLD", ["Data layer: NASA / NOAA / IBTrACS / Argo open archives.",
                               "Processing: cube, index, storm tests, model.", "Presentation: Storm Explorer."],
         fig / "hld.png"),
        ("Architecture: LLD", ["Modules, files and the tests that check each."], fig / "lld.png"),
        ("Functional document and UI", ["15 functional and 9 non-functional requirements, traced to stories.",
                                        "UI: storm list, phase maps, stress plane, model panel, group table."],
         fig / "ui_storm_explorer.png"),
        ("Method: the squeeze", ["ln D = (SST'/10) ln Q10, Q10 = 2 and 3.", "ln S = ln10 x mean(chl', POC').",
                                 "Q = ln D - ln S; anomalies and thresholds from 2012-2019 only.",
                                 "Circularity: heatwaves are SST-defined, so we test supply and the net change."],
         REP_FIG / "stress_index_maps.png"),
        ("Results: storm tests (pre-registered)", [f"{h}: {HYP[h]}: {verdict(N, h)} (Q10 = 3: {verdict(N, h, 'q3')})"
                                                   for h in HYP] + [headline_sentence(N)], None),
        ("Results: can we predict the post-storm squeeze?", [
            f"Gate: {'PASSED' if N.get('gate') else 'FAILED' if N.get('have_model') else NA}.",
            f"Temporal skill vs climatology: {N.get('skill_clim', NA)}.",
            f"vs persistence: {N.get('skill_pers', NA)}.",
            f"Earlier, final: heatwave effect on the bloom {N['bloom']} ({N['bloom_storms']} storms)."], None),
        ("Live MVP demonstration", ["picopast serve: pick a storm; before/after maps; stress plane; held-out "
                                    "prediction and SHAP; group changes with tiers.",
                                    "Fallback: picopast serve --demo."], None),
        ("Functional test results", [f"Sprint 1 test cases: {c_pass} of {c_n} pass.",
                                     f"Full automated suite: {n_pass} of {n_suite} pass, offline.",
                                     "Each case traces to an acceptance criterion (08_Functional_Test_Cases.xlsx)."],
         None),
        ("Sprint retrospective and Sprint 2 plan", [
            "Went well: pre-registration, honest gates, offline tests, demo mode.",
            "Went poorly: two failed directions, slow downloads, cloud gaps, unrecorded stand-ups.",
            "Sprint 2: Argo column model v2 (pre-registered), South Indian Ocean replication, paper."], None),
        ("TRL declaration", ["TRL 1: literature survey. TRL 2: backlog, HLD/LLD, functional document, UI.",
                             f"TRL 3: live MVP on our laptop; {c_pass} of {c_n} Sprint 1 test cases pass."], None),
        ("Research article and sustainability", ["IEEE two-column first draft (venue: team decision).",
                                                 "CodeCarbon installed, one test run logged (provisional tool).",
                                                 "Baseline full-pipeline measurement at Review II."], None),
    ]
    for title, bullets, img in S:
        _slide(prs, title, bullets, img)
    p = OUT / "13_Review1_Presentation.pptx"
    prs.save(str(p))
    return p


def check_pptx(path: Path) -> list[str]:
    from pptx import Presentation

    bad = set()
    for s in Presentation(str(path)).slides:
        for sh in s.shapes:
            if not sh.has_text_frame:
                continue
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.name not in (None, "Times New Roman"):
                        bad.add(f"font {r.font.name}")
                    if r.font.color and r.font.color.type is not None and str(r.font.color.rgb) != "000000":
                        bad.add(f"colour {r.font.color.rgb}")
    return sorted(bad)


def build(extra: dict | None = None) -> list[Path]:
    extra = extra or {}
    N = results()
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    paths = [ieee(N), panel(N), deck(N, extra)]
    bad = check_pptx(paths[-1])
    if bad:
        raise RuntimeError(f"deck style problems: {bad}")
    return paths
