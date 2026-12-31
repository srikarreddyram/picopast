"""Panel questions and our answers, for the team's preparation. The answers use the same checked facts as the deck."""

from __future__ import annotations

from pathlib import Path

from picopast import story
from picopast.meta import REGISTERED_TITLE, TITLE_CHOICE, TITLE_STATUS
from picopast.review1 import docx_util as W


def _size(text: str) -> str:
    return text.lstrip("+−")


def _small(text: str) -> str:
    """An answer that goes on after a colon: 'Yes, ...' -> 'yes, ...'."""
    return text[:1].lower() + text[1:]


def _title() -> str:
    if TITLE_CHOICE == "registered":
        return "It did not. We use the registered title."
    return (f"The new one says what the project now asks. It is the {TITLE_STATUS}. The registered title stays valid until the guide "
            f"decides: {REGISTERED_TITLE}. The record of phytoplankton that the registered title promises is the ruler this work stands on.")


def _no_mistake(t: dict | None) -> str:
    """How the code was checked. ``t``: what the second program found, or None where it has not been run."""
    second = "" if t is None else (
        " And eight short programs, written from the rules and without any of our code, compute the headline numbers again (docs/reports/second_program.md). On our record "
        f"they find the same: cyclones give back {t['same']}. When they also make the record again from the raw satellite files, it is {t['own']}. They were written with the same AI "
        "tool as the first code. A slip in the code would show, a wrong idea in the rules would not.")
    return ("Nobody can be certain. This is what we did. Every script was read once more line by line, with the AI tool (docs/code_check.md). The tests check each step on made-up data where the answer is known."
            f"{second}")


def _ahead(N: dict) -> list[tuple[str, str]]:
    """Two questions about the forecast that is written down before its days."""
    x = N["live"]
    gone = ("Your satellite, Suomi NPP, was switched off. Is the work over?", "No. Our record ends on 29 September 2026, and it stays valid. Suomi NPP was "
            f"switched off on 2 November. Its sister NOAA-20 carries the same instrument. We checked it before using it: with NOAA-20 the forecast calls "
            f"{x['right1']} and {x['right2']} right on 2020–2026, the same as with Suomi NPP.")
    if not x["days"]:
        return [gone]
    a, b = x["expected"]
    return [("How do we know that you did not fit the forecast afterwards?", f"{story.ahead(N)} It expects {x['expected'][a]} of the {a} and "
             f"{x['expected'][b]} of the {b} to be hospitable; normal is {x['normal'][a]} and {x['normal'][b]}. The file is in our public repository, "
             f"with its date. Also, in the {x['after_n']} periods after our record ended ({x['after_days']}), which no model had seen, the forecast called "
             f"{x['after1']} right for the next 8 days and {x['after2']} for days 9 to 16; the season alone got {x['after_season']}."), gone]


def _networks(n: dict | None) -> str:
    return "We also fixed the settings before the first run, so there was nothing to tune." if n is None else f"And we tested it. {tested_networks(n)}"


def tested_networks(n: dict) -> str:
    """What the test of the deep networks said, for whatever came out."""
    said = {"better": "clearly better than the trees", "worse": "clearly worse than the trees", "no clear difference": "neither clearly better nor clearly worse than the trees"}
    one, two = n["verdicts"]
    result = (f"at both leads it is {said[one]}" if one == two else f"for the next 8 days it is {said[one]}, for days 9 to 16 {said[two]}")
    after = ("The published forecast stays, because its rules were fixed before, but the next version should use the network." if (one, two) == ("better", "better")
             else "We had asked for a gain at both leads, so the trees stay." if "better" in (one, two) else "So the simpler model stays.")
    after += " It also forecasts the same days live now, beside the published one; the two are compared once, in June 2027." if n.get("live") else ""
    return (f"We trained {n['tried']} networks that see the whole map, chose the best inside 2012–2019 and scored it once on 2020–2026: {result} "
            f"(Brier skill over them {n['over'][0]} and {n['over'][1]}). {n['why'] + ' ' if n.get('why') else ''}{after}")


def _paler(N: dict) -> list[tuple[str, str]]:
    """Fewer algae, or less pigment in each? Only where the floats have measured both."""
    f = N["witnesses"]["floats"]
    if not f or not f["scatter"]:
        return []
    return [("Are there fewer algae in a heatwave, or is there less pigment in each cell?", f"Perhaps both. Cells in warm, bright, poor water hold less chlorophyll. Floats measure two things: in heatwaves "
             f"chlorophyll near the surface falls by {f['heat']}, light scatter by particles by only {f['scatter'][0]}. After cyclones they rise by {f['storm']} and {f['scatter'][1]}. So part of "
             "both changes can be pigment and not the number of cells. That is one more reason why we speak of hospitable water and of an index, not of a count of algae.")]


def _warming(N: dict, first: dict, last: dict) -> str:
    """How much of the reach of heatwaves is the warming, and what is left of the balance without it."""
    said = (f"In {first['years']} heatwaves reached {first['heat_only']} of the sea on an average day, in {last['years']} {last['heat_only']}. "
            f"Cyclones stayed at about {last['cyclone_only']}.")
    m = N["witnesses"]["moving"]
    if not m:
        return f"Partly, yes. A heatwave is counted against a fixed 1991–2020 normal, so a warmer sea has more of them. {said}"
    return (f"{'Yes' if m['is_the_warming'] else 'Partly, yes'}. {said} {story.rise(N)} {story.without_warming(N)}We keep the fixed normal as our main version: it is the usual "
            "definition, and phytoplankton live in the water as it is, warming included.")


def questions(N: dict, extra: dict | None = None) -> list[tuple[str, list[tuple[str, str]]]]:
    """[(group, [(question, answer), ...]), ...]; `extra` holds the test run and the carbon log."""
    extra = extra or {}
    c, last, first = {r["label"]: r["ratio"] for r in N["counted"]}, N["blocks"][-1], N["blocks"][0]

    def back(label: str) -> str:
        return f"{100 * c[label]['estimate']:.0f}%" if c[label] else "not readable"
    rows, (n_pass, n_all), log = extra.get("rows") or [], extra.get("tests") or (0, 0), extra.get("carbon") or {}
    good = sum(r["status"] == "Pass" for r in rows)
    carbon = (f"CodeCarbon. One run of the whole test suite used {1000 * float(log['energy_kWh']):.2f} Wh and "
              f"{1000 * float(log['emissions_kgCO2eq']):.2f} g of CO₂ equivalent. " if log else "CodeCarbon; no run is logged yet. ")
    return [
        ("The story", [
            ("What did you ask, and what did you find?", f"{story.QUESTION} {story.answer(N)}"),
            ("What is \"hospitable water\"?", "Water where our index of the picoeukaryotes, a group of very small phytoplankton, is above "
             "the 2012–2019 middle value of that sea. In a normal year about half of the sea is hospitable. It is a satellite index of one "
             "group, not a statement about all marine life."),
            ("Is that not circular? You call water hospitable because the phytoplankton are there.", f"It is a description, not an "
             f"explanation: it marks where the group does better than its normal. Why it does better is a separate question. The water column "
             f"gives a hint: heatwave water has a mixed layer {N['thinner']} thinner, and after a cyclone the water at 100 m is "
             f"{N['colder']} colder. A model of the mixing is our next step."),
            ("What is new here?", "We found limited evidence in the literature we reviewed for a comparison of heatwaves and cyclones on one "
             "measure, with a balance over a whole sea. Le Grix et al. (2021) already mapped hot and low-chlorophyll extremes together. "
             "Kuttippurath et al. (2021) already showed blooms after storms here. We do not claim either of those ideas."),
            ("So would more cyclones be good?", f"No. They kill people and destroy homes. And even today's cyclones give back only about "
             f"{N['back']}. What they leave is a pocket of better water that lasts a few weeks."),
            ("Why did your question change after Review 0?", "It grew out of it. Review 0 asked five questions about satellite estimates of "
             "three groups. The answers to the first four are our ruler. The fifth asked what goes with the monsoon, El Niño and heatwaves; "
             "it became the main question, and we added cyclones."),
            ("What did you promise at Review 0 for this review, and what do you have?", f"Two things. A pipeline that can be run again, with "
             f"our code for PACE matching NASA's: on {N['nasa_pixels']} pixels of NASA's own Atlantic file the typical difference is "
             f"{N['nasa_gap']} for the picoeukaryotes. And a verdict on the estimates for the Bay of Bengal: we have one for the whole box, "
             f"but it is weak for the Bay, with only {N['ship_bay']} ship stations on its side. The questions planned for Reviews II and III "
             f"have first answers too. We have also found ship counts from the record's own years, {N['ship_new_n']} stations of 2015 to 2019; the "
             f"index {'ranks them too' if N['ship_new_holds'] else 'does not rank them'}. {story.other_counts(N)} Still open: the finished paper and the "
             "release of the data."),
            ("Why is the title different from the registered one?", _title())]),
        ("The ruler", [
            ("Is this real phytoplankton or a model?", "It is a satellite estimate. PACE estimates the group from the colour of the sea. A model "
             "then learns to read the same estimate from an older satellite, VIIRS. We checked the PACE estimate against counts made on ships."),
            ("The ship counts are from 1993–2005 and PACE is from 2024. How can you compare them?", "We compare patterns, not today's values: in "
             "the same places and months, are high counts where the satellite says high? The gap of twenty years is a limit, and we state it."),
            (f"A rank correlation of {N['gate'].split(' ')[0]} is not high. Why trust it?", f"The pass rule was fixed before we looked: the 95% "
             f"interval must be above zero. It is {N['gate'].split(' ', 1)[1]}, from {N['stations']} stations. And on months it never saw, "
             f"the record puts {N['record_months']['side']} of the water on the right side of the middle value; the season alone gets "
             f"{N['record_months']['side_season']}."),
            ("Where do the ship counts come from?", f"Mostly from the Arabian Sea: {N['ship_arabian']} of {N['ship_stations']} stations, and "
             f"they pass on their own (ρ {N['gate_arabian']}). The other {N['ship_bay']} lie along the southern edge of the Bay of Bengal, "
             f"too few to test it. That matters, because the balance can be read best in the Bay. So we also built the zone there from "
             f"chlorophyll, which does not need this check: {N['back_bay_chl']} is given back, next to {N['back_bay']}."),
            ("Did you check the index against newer counts?", f"Yes, in our sea and in two other waters. {story.newer_ships(N)} " + ("" if N["ship_new_holds"] else (
                "All of these stations lie in clear spring water that the index already calls poor. So the test asks whether the index sorts "
                "stations inside poor water, and there it does not. It does not test the line between poor and hospitable water. " if N["ship_new_poor"] else "")
                + "We say this wherever we say that the index was checked. ") + f"{story.other_counts(N)} A cruise of 2025 in the Bay of Bengal "
             + ("gave enough clear days to judge PACE's estimates." if N["ship_2025_clear"] else f"was too cloudy: {N['ship_2025']} of {N['ship_2025_days']} station-days had a clear "
                "view.")),
            ("Would more satellites make the index better?", next(c.answer for c in N["ruler"] if c.question.startswith("Would more satellites"))),
            ("Does the method work in another sea?", next(c.answer for c in N["ruler"] if c.question.startswith("Does it work in a sea"))
             + " Against cells counted there on ships: " + _small(next(c.answer for c in N["ruler"] if c.question.startswith("And against cells counted")))),
            ("Did you tune the model?", "No. The settings were fixed before the first run. Later we checked them. "
             + next(c.answer for c in N["ruler"] if c.question.startswith("Are the model's settings"))),
            ("Is your index not just chlorophyll?", f"Nearly. The two zones agree on {N['same_as_chlorophyll']} of cells, and we say so. Built "
             f"from chlorophyll, the share given back is {back('Hospitable zone built from chlorophyll')} instead of {N['back']}. Against ship "
             f"counts our colour rule does {story.against_chlorophyll(N)}. So the result is as much about greener water as about one group. What our record "
             "adds is a statement about one group, checked against counts of that group. "
             + ("There is some evidence that the index knows more than chlorophyll, and no proof." if N["pacific_adds"] or N["south_adds"] else
                "It is not a proof that the index knows more than chlorophyll.")),
            *_paler(N),
            ("Why is the middle value the limit for \"hospitable\"?", "It leaves the same room for a loss as for a gain. A higher limit would "
             f"favour gains. With the top 40% of the index the share given back is {back('Hospitable means the top 40% of the index')}, with "
             f"the top 25% it is {back('Hospitable means the top 25%')}."),
            ("Heatwaves are defined by temperature. Does temperature go into the index?", "No. We use a version of the record trained without sea "
             "temperature, so a heatwave cannot lower the index by construction."),
            ("Where is the explainable machine learning of the registered title?", f"In the record and in the app. SHAP shows what a model "
             f"leans on. In the version that also uses sea temperature, {N['leans_colour']} comes from ratios of blue to green light and "
             f"{N['leans_sst']} from temperature. The Storm Explorer shows the inputs behind each prediction. SHAP explains the model, not "
             "the sea."),
            ("What about the other two groups?", "*Synechococcus* and *Prochlorococcus* did not pass the check against ship counts. The app shows "
             "them, marked EXPLORATORY. No result of the story uses them.")]),
        ("The comparison", [
            ("How do you know it was the cyclone and not the season?", f"Each cyclone is compared with water of the same sea, season and kind that "
             f"had no cyclone. As a placebo we moved every cyclone to other years: the change is then {N['placebo_normal']} points in normal "
             f"water and {N['placebo_hot']} in heatwave water. Nothing happens where nothing happened. It is still an association."),
            (f"Is {N['back']} just the result of choosing 150 km and 64 days?", f"No. The interval of that result is {N['back_ci']}. Then we changed "
             f"the distance, the time, the limit, the heatwaves, the satellite record and the way of counting: the share runs from {N['lowest']} to "
             f"{N['highest']}. No interval reaches 100%; the highest ends at {N['highest_end']}."),
            (f"You say a cyclone gives {N['give_normal']} points, and elsewhere {_size(N['strength_cyclone'])}. Which one is right?",
             f"Both. {N['give_normal']} is the first 16 days, over normal water. {_size(N['strength_cyclone'])} is the average over 64 days, "
             "which is what the balance needs."),
            (f"And a heatwave takes {N['take']} points, or {_size(N['strength_heat'])}?", f"Both again. {N['take']} compares heatwave and "
             f"normal water in the places and seasons in which cyclones occur, so that the two events can be compared. "
             f"{_size(N['strength_heat'])} counts all heatwave water in all seasons, which the balance needs."),
            ("Does the water really recover, or does it only get less bad?", f"Heatwave water that a cyclone hits goes from {N['before']} points "
             f"below normal to {N['after']} points above it. Over heatwave water that gain is clear for {N['lasts_hot']} days, over normal "
             f"water for {N['lasts_normal']}."),
            ("You say a heatwave does not spoil the gift. Is that proven?", f"No. We looked three times and found no difference. Only one of the "
             f"three tests, on the chlorophyll bloom of {N['bloom_storms']} storms, is precise enough to rule out a meaningful effect. One "
             f"secondary test did find the bloom {N['t4_pct'][0]} weaker over heatwaves, below the size we had fixed as meaningful."),
            ("Clouds hide the sea after a storm. Does that bias you?", f"We tested it for the bloom. Chlorophyll is missing {N['cloud']} points more "
             f"often after storms over heatwaves, and {N['cloud_adjusted']} after allowing for season and sea. The verdict stays the same. "
             f"Clouds do cost us storms: only {N['storms_hot']} over heatwave water have usable maps."),
            ("Heatwaves reach more water now. Is that not simply warming?", _warming(N, first, last)),
            ("Why do you resample whole years?", "Everything in one year is connected: its storms, its heatwaves, El Niño. Resampling single points "
             "would pretend that we have far more independent evidence than we do, and the intervals would be too narrow."),
            ("Is energy stress not high in heatwaves by definition?", f"The demand half is, because heatwaves are warm. So we test the supply half, "
             f"which is {N['supply_down'][0]} lower, and the change after a storm, which is {N['relief'][0]} less stress."),
            ("Did you measure stress in any animal?", "No. It is a hypothesis about ecosystems, built from temperature and phytoplankton. We say so "
             "wherever it appears."),
            ("Is it the same in both seas?", f"Heatwaves take about the same in both. The balance can be read only in the Bay of Bengal: {N['back_bay']} "
             "given back. The Arabian Sea has too few cyclones to say.")]),
        ("The forecast", [
            (f"{N['right1']} right sounds high. How good is it really?", f"Compare it with simple rules. The season alone gets {N['season']}; "
             f"\"nothing changes\" gets {N['stays1']}. So the gain is real but modest. It is weakest after a cyclone: {N['right_storm']}."),
            ("What does it use, if the ocean state did not help?", "The recent index, the season and the place. We gave it sea temperature, "
             "heatwaves, the mixed layer and cyclones too. They added nothing, and we report that as a failed gate."),
            ("Could someone use it today?", f"It runs today, but as research. NASA's quick files come out a day or two after each 8-day period, so "
             f"days 9 to 16 are the realistic range: {N['right2']} right. Nobody should plan fishing with it."),
            *_ahead(N),
            ("Can we see a confusion matrix?", f"Yes, on a backup slide, and there is one for every yes-or-no result in docs/reports/confusion_matrices.md. Eight "
             f"days ahead the forecast is right for {N['matrices']['forecast']} of the sea. It finds {N['matrices']['found']} of the hospitable water and "
             f"{N['matrices']['found_not']} of the rest, so it does not win by favouring one answer. One matrix is a warning: the energy-stress model is "
             f"{N['matrices']['stress']} right and finds {N['matrices']['stress_found']} of the bad cases. So we never show a share right alone."),
            ("Does nobody else forecast phytoplankton?", "Others do. A network published in November 2026 (Jiang et al., a preprint) forecasts chlorophyll for most of the ocean up "
             "to 10 days ahead, and another (Martinez Balbontin et al., 2026) up to six months. For the northern Indian Ocean, Kalhoro et al. (2025) compared five methods; "
             "boosted trees came out best there too. Ours gives something else: the chance that water is hospitable for one group, up to 16 days ahead, with the forecasts "
             "for days 9 to 16 stored in public before those days begin."),
            ("How do you make sure it never saw the test years?", "It is trained on 2012–2019 and scored once on 2020–2026. Every normal is "
             "computed from training years only. Automated tests check that no input comes from the forecast days or later."),
            ("Why boosted trees and not deep learning?", "They are strong on tables of this kind, quick to train on a laptop, and we can see which "
             f"inputs they use. {_networks(N['networks'])}"),
            ("What failed?", ("Five" if N["ship_new_holds"] else "Six") + " things: two of three groups, "
             + ("" if N["ship_new_holds"] else "the check against newer ship counts in the east, ") + "matching the two satellites band by band, forecasting the "
             "index one to three months ahead, predicting energy stress after a storm, and improving the forecast with the ocean state. For each we "
             "had written down the pass mark first.")]),
        ("The product and the project", [
            ("What is your MVP?", "An app that runs on this laptop without a network. Pick any 8 days since 2020 or any cyclone: it shows the "
             "forecast, what the satellite saw, the heatwaves and the cyclones. Three more views show the forecast for the coming days, each storm, and "
             "the phytoplankton records."),
            ("I picked a cyclone and the water did not get better. Why?", f"The result is an average over {N['storms_normal']} storms on normal water "
             f"and {N['storms_hot']} on heatwave water. Single storms differ, and clouds hide part of the water. The app shows them as they are."),
            ("How do you test it?", (f"Every acceptance criterion has an automated test: {good} of {len(rows)} Sprint 1 test cases pass, and "
                                     f"{n_pass} of {n_all} tests in all. " if rows else "Every acceptance criterion has an automated test. ") +
             "The tests use made-up oceans in which we planted a known effect, so we know what the method must find."),
            ("How do you know that the code has no mistake?", _no_mistake(N["twice"])),
            ("Why TRL 3?", "The main features work on our own laptop with real data, and the Sprint 1 test cases show it. TRL 4 needs integration tests "
             "and people outside the team. That is for Review II."),
            ("Can we trust that you did not pick the nice results?", "The rules are dated files in the repository, committed before the results. "
             "Everything added later is marked post-hoc. And the failures are on a slide."),
            ("What is your carbon tool, and what did you measure?", carbon + "Team: confirm that this is the tool chosen at Review 0."),
            ("What comes next?", "Three things: a mixing model started from Argo float profiles, to test whether mixing explains the gain; the same "
             "tests on the South Indian Ocean; and the forecast again with real ocean forecasts, which a scheduled job has been saving since "
             "27 December. Team: look up how many there are with `scripts/archive_job.sh status`."),
            ("Which Sustainable Development Goals does it serve?", "The ones named at Review 0. Mainly 14.a, knowledge of the ocean, and 13.3, "
             "awareness of climate change; also 9.5, research, and 14.2, managing marine ecosystems. The limit is the same for all: we add "
             "knowledge. We do not protect the sea, and we show associations, not causes."),
            ("Who did what?", "Team: each member answers for their own tasks, from the Planner board."),
            ("Did you use AI tools?", "Team: answer this yourselves, and truthfully. The commit history names an AI coding assistant as co-author. "
             "Be ready to explain any rule, number or function in your own words.")]),
    ]


def build(N: dict, extra: dict | None, path: Path) -> Path:
    from docx.shared import Pt

    doc = W.new("Panel Questions and Our Answers", subtitle="Internal preparation, not a submission item. Every number comes from the "
                                                           "result files. Answer in one or two sentences first; add detail if asked.")
    k = 0
    for group, items in questions(N, extra):
        W.heading(doc, group)
        for q, a in items:
            k += 1
            p = W.para(doc, f"**{k}. {q}**")
            p.paragraph_format.keep_with_next, p.paragraph_format.space_after = True, Pt(1)
            W.para(doc, a).paragraph_format.space_after = Pt(8)
    return W.save(doc, path)
