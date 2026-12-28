"""The research article: the project's story in the IEEE two-column layout.

Every number comes from ``evidence.facts``, which refuses to return when a result is missing or no longer supports the
story. References are cited by key and numbered in the order they appear; an unknown or unused key is an error.
"""

from __future__ import annotations

import re
from pathlib import Path

from picopast import story
from picopast.habitat_report import num
from picopast.meta import PROJECT_TITLE, TITLE_STATUS
from picopast.review1 import docx_util as W
from picopast.review1.slides import runs
from picopast.story import _interval

FIG = Path("docs/reports/figures")
CODE = "github.com/srikarreddyram/picopast"

REFS = {
    "hobday": "A. J. Hobday et al., \"A hierarchical approach to defining marine heatwaves,\" *Prog. Oceanogr.*, vol. 141, "
              "pp. 227–238, 2016.",
    "oliver": "E. C. J. Oliver et al., \"Longer and more frequent marine heatwaves over the past century,\" *Nat. Commun.*, "
              "vol. 9, 1324, 2018.",
    "legrix21": "N. Le Grix et al., \"Compound high-temperature and low-chlorophyll extremes in the ocean over the satellite "
                "period,\" *Biogeosciences*, vol. 18, pp. 2119–2137, 2021.",
    "legrix22": "N. Le Grix et al., \"Hotspots and drivers of compound marine heatwaves and low net primary production "
                "extremes,\" *Biogeosciences*, vol. 19, pp. 5807–5835, 2022.",
    "krishnapriya": "M. S. Krishnapriya et al., \"Marine heatwaves during the pre-monsoon season and their impact on "
                    "chlorophyll-a in the north Indian Ocean in 1982–2021,\" *Mar. Pollut. Bull.*, vol. 197, 115783, 2023.",
    "kuttippurath": "J. Kuttippurath et al., \"Tropical storms trigger phytoplankton blooms in the deserts of north Indian "
                    "Ocean,\" *npj Clim. Atmos. Sci.*, vol. 4, 11, 2021.",
    "pun": "I.-F. Pun, I.-I. Lin and C.-R. Wu, \"Suppression of marine heatwave activity by tropical cyclone-induced upper "
           "ocean cooling,\" *Sci. Adv.*, vol. 11, eadw8070, 2025.",
    "rathore": "S. Rathore et al., \"Interactions between a marine heatwave and tropical cyclone Amphan in the Bay of Bengal "
               "in 2020,\" *Front. Clim.*, vol. 4, 861477, 2022.",
    "werdell": "P. J. Werdell et al., \"The Plankton, Aerosol, Cloud, Ocean Ecosystem mission: Status, science, advances,\" "
               "*Bull. Amer. Meteor. Soc.*, vol. 100, no. 9, pp. 1775–1794, 2019.",
    "lange": "P. K. Lange et al., \"Radiometric approach for the detection of picophytoplankton assemblages across oceanic "
             "fronts,\" *Opt. Express*, vol. 28, no. 18, pp. 25682–25705, 2020.",
    "obpg": "NASA Ocean Biology Processing Group, *VIIRS-SNPP, MODIS-Aqua and PACE OCI Level-3 mapped data*, NASA OB.DAAC, accessed "
            "2026.",
    "occci": "S. Sathyendranath et al., \"An ocean-colour time series for use in climate studies: The experience of the Ocean-Colour Climate "
             "Change Initiative (OC-CCI),\" *Sensors*, vol. 19, no. 19, 4285, 2019.",
    "oisst": "B. Huang et al., \"Improvements of the Daily Optimum Interpolation Sea Surface Temperature (DOISST) version "
             "2.1,\" *J. Climate*, vol. 34, pp. 2923–2939, 2021.",
    "ibtracs": "K. R. Knapp et al., \"The International Best Track Archive for Climate Stewardship (IBTrACS),\" *Bull. Amer. "
               "Meteor. Soc.*, vol. 91, pp. 363–376, 2010.",
    "armor": "S. Guinehut, A.-L. Dhomps, G. Larnicol and P.-Y. Le Traon, \"High resolution 3-D temperature and salinity fields "
             "derived from in situ and satellite observations,\" *Ocean Sci.*, vol. 8, pp. 845–857, 2012.",
    "lgbm": "G. Ke et al., \"LightGBM: A highly efficient gradient boosting decision tree,\" in *Proc. NeurIPS*, 2017.",
    "wei19": "Y. Wei et al., \"Dynamic responses of picophytoplankton to physicochemical variation in the eastern Indian Ocean,\" "
             "*Ecol. Evol.*, vol. 9, no. 8, pp. 5003–5017, 2019.",
    "wei22": "Y. Wei et al., \"Exploring the dynamics of marine picophytoplankton among the Yellow Sea, Indian Ocean and Pacific Ocean: The "
             "importance of temperature and nitrogen,\" *Environ. Res.*, vol. 214, 113870, 2022.",
    "tara": "D. Marie and S. Romac, \"Flow cytometry data of phytoplankton, bacteria and viruses obtained for samples collected during the Tara "
            "Pacific Expedition 2016-2018,\" dataset, *PANGAEA*, 2022, doi: 10.1594/PANGAEA.944490.",
    "chen20": "B. Chen, H. Liu, W. Xiao, L. Wang and B. Huang, \"A machine-learning approach to modeling picophytoplankton abundances in the "
              "South China Sea,\" *Prog. Oceanogr.*, vol. 189, 102456, 2020.",
    "lomas": "M. W. Lomas and B. Twining, *Phytoplankton diversity along with carbon and nitrogen uptake rates collected along the GO-SHIP IO9 "
             "repeat hydrography section of the Indian Ocean*, BCO-DMO, version 2, doi: 10.26008/1912/bco-dmo.723191.2.",
    "deutsch": "C. Deutsch et al., \"Climate change tightens a metabolic constraint on marine habitats,\" *Science*, vol. 348, "
               "pp. 1132–1135, 2015.",
}


class Paper:
    """One column for the title and the wide figures, two for the text; numbers headings, figures, tables and references."""

    def __init__(self):
        self.doc = W.base(margins=(1.5, 1.9))
        self.order: list[str] = []
        self.parts = self.sub = self.figures = self.tables = 0
        self.wide = True

    # -- text

    def cite(self, text: str) -> str:
        def number(m) -> str:
            keys = [k.strip().lstrip("@") for k in m.group(1).split(",")]
            for k in keys:
                if k not in REFS:
                    raise KeyError(f"no reference called {k}")
                if k not in self.order:
                    self.order.append(k)
            return ", ".join(f"[{self.order.index(k) + 1}]" for k in keys)
        return re.sub(r"\[(@[^\]]+)\]", number, text)

    def line(self, text: str, size: float = 10, align: str = "justify", indent: float = 0.0, before: float = 0, after: float = 0,
             hang: float = 0.0, bold: bool = False, italic: bool = False, keep: bool = False):
        from docx.enum.text import WD_ALIGN_PARAGRAPH as A
        from docx.shared import Cm, Pt

        p = self.doc.add_paragraph()
        for part, b, i in runs(self.cite(text)):
            W._font(p.add_run(part), size, bold=b or bold, italic=i or italic)
        f = p.paragraph_format
        f.alignment = {"justify": A.JUSTIFY, "center": A.CENTER, "left": A.LEFT}[align]
        f.space_before, f.space_after, f.line_spacing, f.keep_with_next = Pt(before), Pt(after), 1.0, keep
        f.first_line_indent = Cm(indent - hang)
        f.left_indent = Cm(hang)
        return p

    def body(self, *paragraphs: str):
        for t in paragraphs:
            self.line(t, indent=0.4)

    def points(self, items: list[str]):
        for k, t in enumerate(items, 1):
            self.line(f"{k}) {t}", hang=0.55, indent=0.0)

    def head(self, text: str, numbered: bool = True):
        h = self.doc.add_heading(level=1)
        self.parts, self.sub = self.parts + numbered, 0
        self._heading(h, (f"{_roman(self.parts)}. " if numbered else "") + text.upper(), "center", False, 8, 4)

    def subhead(self, text: str):
        self.sub += 1
        self._heading(self.doc.add_heading(level=2), f"{chr(64 + self.sub)}. {text}", "left", True, 5, 2)

    def _heading(self, h, text: str, align: str, italic: bool, before: float, after: float):
        from docx.enum.text import WD_ALIGN_PARAGRAPH as A
        from docx.shared import Pt

        W._font(h.add_run(text), 10, bold=False, italic=italic)
        h.paragraph_format.alignment = A.CENTER if align == "center" else A.LEFT
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)

    # -- figures and tables

    def columns(self, n: int):
        if self.wide != (n == 1):
            W.columns(self.doc, n)
            self.wide = n == 1

    def figure(self, path: Path, caption: str, width: float = 17.6):
        from docx.enum.text import WD_ALIGN_PARAGRAPH as A
        from docx.shared import Cm, Pt

        self.columns(1)
        self.figures += 1
        self.doc.add_picture(str(path), width=Cm(width))
        p = self.doc.paragraphs[-1]
        p.paragraph_format.alignment, p.paragraph_format.keep_with_next = A.CENTER, True
        p.paragraph_format.space_before = Pt(6)
        self.doc.inline_shapes[-1]._inline.docPr.set("descr", re.sub(r"[*]", "", caption))
        self.line(f"Fig. {self.figures}. {caption}", size=8, after=8)
        self.columns(2)

    def table(self, title: str, header: list[str], rows: list[list], widths: list[float], note: str = ""):
        self.tables += 1
        self.line(f"TABLE {_roman(self.tables)}", size=8, align="center", before=6, keep=True)
        self.line(title.upper(), size=8, align="center", after=3, keep=True)
        rows = [[self.cite(str(v)) for v in r] for r in rows]
        W.table(self.doc, header, rows, widths, size=8, pad_cm=0.1)
        last = self.doc.paragraphs[-1]                                          # the spacer that W.table leaves behind
        if note:
            for part, b, i in runs(self.cite(note)):
                W._font(last.add_run(part), 8, bold=b, italic=i)
        from docx.shared import Pt
        last.paragraph_format.space_after = Pt(6)

    def references(self):
        unused = [k for k in REFS if k not in self.order]
        if unused:
            raise KeyError(f"references never cited: {unused}")
        self.head("References", numbered=False)
        for k, key in enumerate(self.order, 1):
            self.line(f"[{k}] {REFS[key]}", size=8, hang=0.6)


def _roman(n: int) -> str:
    return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n]


def _size(text: str) -> str:
    """'−13' -> '13'."""
    return text.lstrip("+−")


def _words(text: str) -> str:
    return text.strip("[]").replace("–", " to ")


# ---------------------------------------------------------------- the text

def _abroad(N: dict) -> str:
    """Where the colour rule holds outside our seas, for the abstract: never without chlorophyll."""
    seas = (("pacific", "the Pacific"), ("south", "the South China Sea"))
    deep = {"south": ", except in deep water"} if N["south_adds"] and not N["south_deep_adds"] else {}
    yes = " and ".join(f"{where} ({N[k + '_versus'].replace('plain ', '')}{deep.get(k, '')})" for k, where in seas if N[k + "_holds"])
    no = " or ".join(where for k, where in seas if not N[k + "_holds"])
    return ", but ".join(verb + places for verb, places in (("ranks counts from ", yes), ("does not rank counts from ", no)) if places)


def abstract(N: dict) -> str:
    return (f"A marine heatwave puts a warm layer on the sea and keeps nutrients below; a cyclone breaks that layer. The North "
            f"Indian Ocean gets both, but their effects on phytoplankton are mostly studied apart. We compare "
            f"them on one measure: the area of *hospitable water*, where a satellite index of picoeukaryotes, very small "
            f"phytoplankton, is above its 2012–2019 median. The index follows estimates from NASA's PACE mission that agree in "
            f"pattern with ship counts of 1993–2005, mostly from the Arabian Sea; {N['ship_new_n']} newer stations in the east "
            f"{'agree with it too' if N['ship_new_holds'] else 'do not support it'}, and its colour rule "
            f"{_abroad(N)}. An older satellite carries it back to 2012. In heatwave "
            f"water, {N['take']} percentage points less of the sea is hospitable. After a cyclone the share rises by "
            f"{N['give_normal']} points over normal water and {N['give_hot']} over heatwave water, compared with similar water "
            f"without a cyclone, and we found no difference between the two. Yet cyclones give back only {N['back']} "
            f"{N['back_ci']} of what heatwaves take, mostly because heatwaves reach about {N['times']} times as much water. In "
            f"{N['blocks'][0]['years']} the two reached about the same share of the sea. A forecast from the recent state and the "
            f"season is right for {N['right1']} of the sea 8 days ahead, against {N['season']} for the season alone, and is "
            f"weakest after cyclones. The main tests and their pass marks were fixed before the results were computed. These are "
            f"associations, not causes.")


def introduction(P: Paper):
    P.head("Introduction")
    P.body(
        "A marine heatwave is a spell of at least five days in which the sea surface is warmer than 90% of past values for that "
        "place and date [@hobday]. Heatwaves have become longer and more frequent [@oliver]. Warm surface water floats on the "
        "colder water below and weakens the mixing that lifts nutrients into the light. Hot extremes and low chlorophyll often "
        "occur together [@legrix21, @legrix22], also in the North Indian Ocean [@krishnapriya].",
        "A tropical cyclone does the opposite. Its wind stirs the upper ocean and lifts cold, nutrient-rich water. Phytoplankton "
        "blooms follow many storms in the nutrient-poor North Indian Ocean [@kuttippurath], and cyclones can suppress heatwaves "
        "by cooling the sea [@pun]. In May 2020 one storm, Amphan, crossed a heatwave in the Bay of Bengal [@rathore].",
        f"So the two events pull in opposite directions. {story.QUESTION} In the literature we reviewed we found limited evidence on "
        "this question. Le Grix et al. [@legrix21] already mapped hot and low-chlorophyll extremes together. We add cyclones, "
        "one measure for both events, and the balance between them. This paper presents:")
    P.points([
        "a satellite record of picoeukaryotes for 2012–2026, checked against four sets of counts made on ships;",
        "a comparison of heatwaves and cyclones on one measure, and the share of the loss that cyclones give back;",
        "the reach of both events since 1982;",
        "a forecast of hospitable water up to 16 days ahead, tested on years it never saw and then written down before its days."])


def data(P: Paper):
    P.head("Data")
    P.body("The study box is 0–25°N, 50–100°E. Table I lists the data. All of them are open.")
    P.table("Data sources", ["Data", "Source", "Used for"], [
        ["Very small phytoplankton, 2024–", "PACE satellite, MOANA algorithm [@werdell, @lange]", "Target of the record"],
        ["Ocean colour, 2012–", "VIIRS on SNPP, 8-day, 4 km [@obpg]", "The record; chlorophyll-a, particulate organic carbon"],
        ["Ocean colour, other satellites", "MODIS-Aqua [@obpg]; OC-CCI v6.0, merged [@occci]", "Second record; colours before 2012"],
        ["Sea surface temperature, 1982–", "NOAA OISST v2.1 [@oisst]", "Heatwaves; energy demand"],
        ["Cyclone tracks", "IBTrACS [@ibtracs]", "Cyclones"],
        ["Counts from ships, 1993–2005", "PANGAEA and BCO-DMO archives", "Check of the PACE estimates"],
        ["Counts from ships, 2015–2019", "Eastern Indian Ocean cruises [@wei19, @wei22]; I09N [@lomas]", "Check of the record in its own years"],
        ["Counts from ships, 2016–2018", "Tara Pacific voyage [@tara]", "Check of the colour rule in another ocean"],
        ["Counts from ships, 2006–2012", "South China Sea cruises [@chen20]", "Check of the colour rule in a sea it never saw"],
        ["Water column", "Copernicus ARMOR3D [@armor]", "Mixing, temperature at 100 m; forecast input"]], [2.6, 3.0, 3.0])


def methods(P: Paper, N: dict):
    P.head("Methods")
    P.subhead("A record of very small phytoplankton")
    P.body(
        "The MOANA algorithm [@lange] estimates three groups from PACE data: *Prochlorococcus*, *Synechococcus* and picoeukaryotes. "
        "It was built on Atlantic data, so we first tested it in our region. We compared the PACE-era mean of each month with "
        "surface counts made on ships in the same place and month of 1993–2005. We accepted a group only if the 95% interval of its "
        "rank correlation, from resampling whole cruises, lay above zero, with at least 30 stations. This tests where and when values are high or low. It "
        "cannot test today's values, because the counts are twenty years older. A second check, added later with its own rule fixed in advance, "
        f"uses counts from the record's own years: {N['ship_new_n']} stations of {N['ship_new_cruises']} cruises, 2015–2019, ranked inside each cruise. "
        "A third leaves our region. A model that sees only the five colours and sunlight learns from PACE in our two seas and then ranks the open-ocean stations of "
        f"a voyage through the Pacific, beside satellite chlorophyll at the same stations. A model of the same kind, on the merged colours of OC-CCI, "
        f"ranks the stations of {N['south_cruises']} cruises in the South China Sea, inside each cruise.",
        "For the accepted group we trained gradient-boosted trees [@lgbm] on the 8-day periods since March 2024 that both "
        "satellites saw. The inputs are VIIRS reflectances and their ratios, light, position and season; the target is the PACE "
        f"estimate. Applied to all VIIRS data, the model gives {N['periods']} maps from January 2012 to September 2026. Sea "
        "temperature is not an input, so a heatwave cannot lower the index by construction. The result is a relative index, not a "
        "cell count.")
    P.subhead("Hospitable water")
    P.body(
        "On a 0.25° grid, water is *hospitable* where the index is above the 2012–2019 median of its sea (Arabian Sea or Bay of "
        "Bengal). The median leaves as much room for a loss as for a gain. From each cell's state (1 or 0) we subtract how "
        "often that cell was hospitable at that time of year in 2012–2019. Averages of this difference are changes in percentage "
        f"points of area. The study waters are the {N['waters']} of sea north of 5°N and within 300 km of a cyclone track.")
    P.subhead("Heatwaves and cyclones")
    P.body(
        "Heatwaves follow [@hobday] against a fixed 1991–2020 normal. Cyclones are storms with winds of at least 34 kt, at least "
        "50 km from land. Water counts as reached by a cyclone within 150 km of its track, for 64 days.")
    P.subhead("The comparison")
    P.body(
        "We compare circles of 150 km radius. Test Q1 is the level in heatwave water minus the level in normal water, both without a "
        "cyclone. Tests Q2 (normal water) and Q3 (heatwave water) are the change from the last 8-day period before a cyclone to "
        "the first two after it, minus the change in water of the same kind, sea and season with no cyclone within 500 km. "
        "Intervals (95%) come from resampling whole calendar years, so that everything in a year moves together. The p-values are "
        "corrected for four tests (Holm). As a placebo, we moved every cyclone to the same dates in other years.")
    P.subhead("The balance")
    P.body(
        "Test Q4 is the share given back: the hospitable area-days gained in the 64 days after cyclones, divided by the hospitable "
        "area-days lost in heatwaves. Both are a strength times a reach: how much the water changes where the event happens, and how "
        "much water the event covers.")
    P.subhead("Energy stress")
    P.body(
        "A second measure asks whether food keeps up with need. Energy demand grows with temperature: ln D = (T′/10) ln Q10, with "
        "Q10 = 2 and 3 [@deutsch]. Supply, ln S, is the mean log anomaly of chlorophyll-a and particulate organic carbon. Stress is "
        "ln D − ln S. Anomalies are taken against 2012–2019. Demand is high in heatwaves by definition, so we test supply and the "
        f"change after a storm, never demand alone. The tests use {N['stress_points']} points of {N['stress_storms']} storms, "
        "each compared with the same place in years without a storm. The index is a hypothesis about ecosystems. We measured no animals.")
    P.subhead("The forecast")
    P.body(
        "At the end of an 8-day period we predict which cells will be hospitable in the next period and in the one after. "
        "Gradient-boosted trees with fixed settings are trained on 2012–2019 and scored once on 2020–2026. The inputs are the "
        "recent index, the normal state, place and season, the ocean state (temperature at the surface and at 100 m, heatwaves, "
        "mixed layer, salinity) and recent cyclones. Gate F1 asks whether the forecast beats both the season and the rule that "
        "nothing changes. Gate F2 asks whether the ocean state and cyclones add skill.",
        "Suomi NPP, the satellite of the record, was switched off on 2 November 2026. To go on, we make the index from its sister NOAA-20 on the "
        "same scale and keep the models. A rule fixed in advance asks whether the forecast from NOAA-20 still beats the season and persistence on "
        "2020–2026. We then score every 8-day period after the end of the record, and we store forecasts before their days begin.")
    P.subhead("Rules fixed in advance")
    P.body(
        "For each analysis, the questions, thresholds, tests and gates were committed to the project's version history before the "
        "results were computed. The signs of Q1 to Q3 were expected, because earlier work on the same record had pointed that way; "
        "their size on one scale, the balance and the forecast were new. Checks that we added later are marked *post-hoc* below.")


def _elsewhere(N: dict) -> str:
    """The colour rule in other waters, and what chlorophyll does there."""
    return f"{story.other_counts(N)} Chlorophyll reaches ρ {N['pacific_chl']} and {N['south_chl']}. "


def _newer(N: dict) -> str:
    """The checks against newer counts, with what they can and cannot say."""
    if N["ship_new_holds"]:
        return f"{story.newer_ships(N)} {_elsewhere(N)}"
    c = N["raw"]["ships"]["record"]["control"]
    poor = ("All of these stations lie in clear water that the index already calls not hospitable, so the check does not test the line between "
            "poor and hospitable water. " if N["ship_new_poor"] else "")
    same = c["satellite_vs_ship_chl"]
    control = (f"Satellite chlorophyll does not rank the ships' own chlorophyll there either ({num(_interval(same, 'rho'), 2, sign=False)}, {same['n']} "
               "stations). " if same["lo"] <= 0 else "")
    return f"{story.newer_ships(N)} {poor}{control}{_elsewhere(N)}"


def _second(N: dict) -> str:
    """The story on a full record made with more satellites, where there is one."""
    s = N["second"]
    if not s:
        return ""
    adds = {"occci": "OC-CCI", "aqua": "MODIS-Aqua", "neighbours": "the neighbouring pixels", "all": "OC-CCI, MODIS-Aqua and the neighbouring pixels"}[s["name"]]
    return (f" We also made a second record that adds {adds}, under a rule fixed in advance. It is steady over the years, and its error against PACE is "
            f"{s['closer']['places']} lower on new places and {s['closer']['times']} lower on new months. "
            + (f"All four tests give the same answer on it, with {s['back']} given back." if s["same"] else
               f"Not all four tests give the same answer on it; there {s['back']} is given back."))


def results(P: Paper, N: dict, F: dict):
    g, months, places = N["raw"]["gate"]["groups"], N["record_months"], N["record_places"]
    first, last = N["blocks"][0], N["blocks"][-1]
    P.head("Results")
    P.subhead("One group of three passes the check")
    P.body(
        f"The picoeukaryote estimates agree with the ship counts (rank correlation {N['gate']}, {N['stations']} stations, "
        f"{N['cruises']} cruises). Most stations ({N['ship_arabian']}) are in the Arabian Sea, and they pass on their own "
        f"({N['gate_arabian']}). The other {N['ship_bay']} lie along the southern edge of the Bay of Bengal and are too few to test it. "
        f"{_newer(N)}"
        f"*Synechococcus* ({g['syn']['moana_stats']['rho']:.2f}) and *Prochlorococcus* "
        f"({g['pro']['moana_stats']['rho']:.2f}) do not pass, so we do not use them here. On six months that the record's model never "
        f"saw, its error is {months['better']} below that of the seasonal average, and it puts {months['side']} of the pixels on the "
        f"right side of the median; the season alone gets {months['side_season']} (post-hoc). On places it never saw, the error is "
        f"{places['better']} lower. The truth in this test is the PACE estimate (Fig. 1).")
    P.figure(F["ruler"], "How the record was made. Left to right: mean PACE estimate; rank agreement with ship counts for three groups, "
             "with 95% intervals; the index averaged over the study box; hospitable water in one 8-day period.")
    P.subhead("Heatwaves take, cyclones give back")
    tests = {r[0]: r for r in N["zone_tests"]}
    P.body(
        f"In heatwave water, {N['take']} points less of the sea is hospitable (Table II, Fig. 2). After a cyclone the share rises by "
        f"{N['give_normal']} points over normal water and by {N['give_hot']} over heatwave water. The gain is clear for "
        f"{N['lasts_normal']} days over normal water and {N['lasts_hot']} days over heatwave water. The placebo shows "
        f"{N['placebo_normal']} and {N['placebo_hot']} points: where no cyclone passed, nothing changed. The water column fits this "
        f"picture. The mixed layer is {N['thinner']} thinner in heatwaves, and after a cyclone the water at 100 m is "
        f"{N['colder']} colder.")
    P.table("Hospitable water: the four tests", ["Test", "What is compared", "Estimate [95%]", "p"], [
        ["Q1", "Level: heatwave minus normal water (points)", tests["Q1"][2], tests["Q1"][3]],
        ["Q2", "Change after a cyclone, normal water (points)", tests["Q2"][2], tests["Q2"][3]],
        ["Q3", "Change after a cyclone, heatwave water (points)", tests["Q3"][2], tests["Q3"][3]],
        ["Q4", "Share given back (gain ÷ loss)", tests["Q4"][2], tests["Q4"][3]]], [0.8, 4.0, 2.95, 0.85],
        note=f"Q2 rests on {N['storms_normal']} storms, Q3 on {N['storms_hot']}. p: Holm-corrected; for Q4, against a share of 1.")
    P.figure(FIG / "habitat_conditions.png", "Change in hospitable water, with 95% intervals, in all study waters and in each sea. "
             "Heatwave: level against normal water. Cyclone: change against similar water without a cyclone.")
    P.body(
        f"Energy stress agrees (Table III). Before a storm, supply is {N['supply_down'][0]} {N['supply_down'][1]} lower in heatwave "
        f"water and stress is {N['stress_up'][0]} {N['stress_up'][1]} higher. A storm lowers stress by {N['relief'][0]} "
        f"{N['relief'][1]} compared with storm-free years, mostly because supply rises by {N['supply_up'][0]}. Of the places relieved "
        f"in the first 8 days, {N['h3']} are still relieved 8 days later.")
    P.table("Energy stress: the four tests", ["Test", "What it asks", "Estimate [95%]", "p", "Passes"], [
        [r["id"], r["text"], r["estimate"], r["p"], "yes" if r["passes"] else "no"] for r in N["stress_tests"]],
        [0.85, 2.85, 3.15, 0.85, 0.9], note="Natural logs, Q10 = 2 (H3: a share). *Passes* means that it passes for Q10 = 2 and for Q10 = 3.")
    P.subhead("No sign that a heatwave changes what a cyclone gives")
    P.body(
        f"Three tests looked for a difference, and none found one: {N['interaction']} points in hospitable water, {N['h2b']} in the "
        f"relief of stress, and {N['bloom']} log10 (99% interval) in the chlorophyll bloom after {N['bloom_storms']} storms of the "
        f"whole Indian Ocean. Only the bloom test is precise enough to rule out a meaningful effect: {N['bloom_pct'][0]} "
        f"{N['bloom_pct'][1]}. Heatwave water that a cyclone hits goes from {N['before']} points below normal to {N['after']} points "
        "above it.")
    P.subhead("Yet only a small part comes back")
    P.body(
        f"Cyclones give back {N['back']} {N['back_ci']} of the hospitable water that heatwaves take (Fig. 3). On an average day "
        f"heatwaves remove {N['lost_km2']} km² of it and cyclones add {N['gained_km2']} km². Strength differs less than reach: a heatwave "
        f"takes {_size(N['strength_heat'])} points where it happens and a cyclone, averaged over 64 days, adds "
        f"{_size(N['strength_cyclone'])}. But on an average day {N['reach_heat']} of the study waters is in a "
        f"heatwave and {N['reach_cyclone']} has had a cyclone in the past 64 days, a ratio of {N['times_ci']}.")
    P.figure(FIG / "habitat_balance.png", "Strength, reach and balance of heatwaves and cyclones, with 95% intervals. The balance is "
             "the area of hospitable water taken or given on an average day.")
    P.body(
        f"The answer does not depend on one choice (Fig. 4). We changed the distance, the time window, the threshold, the satellite "
        f"record and the way of counting. The share given back runs from {N['lowest']} to {N['highest']}, and no interval reaches "
        f"100%; the highest ends at {N['highest_end']}. Another {len(N['counted']) - N['readable']} cases cannot be read, because there "
        f"the gain alone is not clearly above zero. One of them is the Arabian Sea alone, which has few cyclones.{_second(N)}",
        f"The heat itself tells the same story. Heatwave water under a cyclone is {N['ends_times_ci']} times as likely to leave the "
        f"heatwave that day. But cyclones account for only {N['ends_share']} of all heatwave endings in the North Indian Ocean since 1982.")
    P.figure(F["choices"], "Share of the lost hospitable water that cyclones give back, with 95% intervals, under every choice we tried. "
             "The cell-by-cell counts, the cyclone-season run and the same-year run are post-hoc.", 16.0)
    P.subhead("The gap in reach is recent")
    P.body(
        f"In {first['years']}, heatwaves and cyclones reached about the same share of the sea on an average day: "
        f"{first['heat']} and {first['cyclone']} (Fig. 5; descriptive, post-hoc). This counts all sea in the box north of 5°N, because "
        f"the study waters were chosen by recent storm tracks. In {last['years']} heatwaves reach {last['heat']} "
        f"and cyclones {last['cyclone']}. Part of this rise is the warming itself, because heatwaves are counted against a fixed "
        "1991–2020 normal. We have no phytoplankton record before 2012, so we know the reach in those years, not the balance.")
    P.figure(FIG / "habitat_reach_history.png", "Share of the sea in a heatwave, and share within 64 days of a cyclone, on an average "
             "day of each year. Thick lines are means of 15 years.", 13.5)
    P.subhead("Hospitable water can be forecast")
    f = N["raw"]["forecast"]
    right = [f"{100 * f[h]['levels'][m]['right']['estimate']:.0f}%" for m in ("full model", "persistence", "climatology")
             for h in ("h1", "h2")]
    P.body(
        f"On {N['tested_cells']} cell-periods of 2020–2026 the forecast passes gate F1 at both leads (Table IV, Fig. 6). Its Brier skill "
        f"against the season is {N['better1']} for the next 8 days and {N['better2']} for days 9 to 16. It fails gate F2: the ocean "
        f"state and cyclones add {N['ocean1']} and {N['ocean2']}. So the forecast rests on the recent state and the season. It is "
        f"weakest where a cyclone has just passed: {N['right_storm']} right, against {N['right_quiet']} in quiet water. When the model "
        f"was given the true ocean state of the target days, the error fell by {N['perfect1']} and {N['perfect2']}. A real ocean "
        "forecast could therefore help a little.")
    P.table("Share of cells called right, 2020–2026", ["", "Next 8 days", "Days 9 to 16"], [
        ["Forecast", right[0], right[1]], ["Rule: it stays as it was", right[2], right[3]],
        ["Rule: normal for the season", right[4], right[5]]], [4.3, 2.1, 2.1])
    P.figure(FIG / "habitat_forecast_example.png", "One forecast and what the satellite then saw. It is not hand-picked: among the "
             "well-covered periods it is the one with the middle score.", 16.5)
    x = N["live"]
    P.body(
        f"The forecast also holds on NOAA-20: {x['right1_ci']} and {x['right2_ci']} of the cells right on 2020–2026, as with Suomi NPP. In the "
        f"{x['after_n']} periods after the record ended ({x['after_days']}), it called {x['after1']} and {x['after2']} right, against "
        f"{x['after_season']} for the season alone (descriptive; here NOAA-20 is both input and truth). {story.ahead(N)}".rstrip())
    P.subhead("What did not work")
    P.body(
        f"Four other attempts failed gates fixed in advance. A model that predicts energy stress after a storm did not clearly beat the "
        f"season (skill {N['model_skill']}). A forecast of the index one to three months ahead failed. Matching VIIRS to PACE band by "
        "band failed for all three groups; the record above is trained on VIIRS data directly instead. And two of the three groups did "
        "not pass the ship check.")


def discussion(P: Paper, N: dict):
    P.head("Discussion")
    P.body(
        f"{story.meaning(N)} This agrees with earlier work and adds the scale. Blooms after storms [@kuttippurath] and heatwaves "
        "ended by cyclones [@pun] are strong local effects. Seen over the whole sea they are small, because few places are touched at "
        f"any time, while heatwaves now cover {N['blocks'][-1]['heat_only']} of it on an average day. Cyclones are deadly on land. Nothing here is an argument for more of them.",
        "The results have limits. They are associations: weak winds or El Niño can bring both a heatwave and poorer water. One group is "
        f"measured, by satellite, at the surface. Its hospitable zone agrees with a zone built from chlorophyll in "
        f"{N['same_as_chlorophyll']} of cases, so the result is as much about greener water as about one group. The support from ship counts "
        f"comes from the Arabian Sea; {'the newer check adds the east' if N['ship_new_holds'] else 'the newer check in the east does not add to it'}. "
        + f"In other waters the colour rule does {story.against_chlorophyll(N)}. "
        + ("That is weak evidence that the index knows more than chlorophyll. " if N["pacific_adds"] or N["south_adds"] else
           "So the counts do not show that the index knows more than chlorophyll. ") + "For the Bay of Bengal, a zone built from chlorophyll, which does not need that check, gives a share of "
        f"{N['back_bay_chl']}, next to {N['back_bay']} for the index. Clouds hide many "
        f"storms: only {N['storms_hot']} cyclones over heatwave water have usable maps. After allowing for season and sea, though, "
        f"chlorophyll was missing about equally often after storms over heatwave and over normal water ({N['cloud_adjusted']} points).",
        f"Two results need care. Against storm-free years, the bloom after a storm was {N['t4_pct'][0]} {N['t4_pct'][1]} weaker over "
        "heatwaves; this is below the size we had fixed as meaningful. And counting every crossed cell once, instead of averaging along "
        f"the track, gives a share of {N['cells_back']}, or {N['level_back']} if only the level after the storm counts. Every way "
        "of counting says that a small part comes back.")


def conclusion(P: Paper, N: dict):
    P.head("Conclusion")
    P.body(
        f"Can cyclones undo what marine heatwaves do to phytoplankton in the North Indian Ocean? {story.answer(N)} Next we will test whether a mixing model started from Argo float profiles explains the gain, "
        "whether the result holds in the South Indian Ocean, and whether real ocean forecasts improve the forecast after cyclones.")
    P.head("Data and code", numbered=False)
    P.body(f"Code, rules fixed in advance and all reports: {CODE}. The data are open at the sources in Table I.")
    P.head("Acknowledgment", numbered=False)
    P.body("We thank NASA, NOAA, the IBTrACS team, the Copernicus Marine Service, the Argo programme, and the cruise teams whose counts are "
           "open in PANGAEA, BCO-DMO and the authors' own archives, among them the Tara Pacific expedition. *[Team, before submission: IEEE asks authors to disclose here any text, figures or code made "
           "with AI tools. Add funding, if any.]*")


def build(N: dict, F: dict, path: Path) -> Path:
    """`N`: ``evidence.facts``. `F`: ``figures.all_figures``."""
    P = Paper()
    P.line(PROJECT_TITLE, size=20, align="center", after=6)
    P.line("Ramachandra TejSrikar Reddy, Aryan Sinha and M. Suganiya", size=11, align="center")
    P.line("SRM Institute of Science and Technology", size=10, align="center", italic=True)
    P.line(f"First draft for the guide's review ({TITLE_STATUS}). The team and the guide confirm the authors and choose the venue.", size=9, align="center",
           after=8)
    P.columns(2)
    P.line(f"*Abstract*—{abstract(N)}", size=9, after=4, bold=True)
    P.line("*Index Terms*—marine heatwaves, tropical cyclones, phytoplankton, ocean colour, PACE, VIIRS, North Indian Ocean, "
           "forecasting.", size=9, after=2, bold=True)
    introduction(P)
    data(P)
    methods(P, N)
    results(P, N, F)
    discussion(P, N)
    conclusion(P, N)
    P.references()
    return W.save(P.doc, path)
