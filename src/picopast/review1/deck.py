"""The Review I deck: the story first, then the demo, then the project items the review asks for, then backup slides.

Every number comes from ``evidence.facts`` or from the test run. Titles are claims; each one is backed by the slide under it.
"""

from __future__ import annotations

from pathlib import Path

from picopast import story
from picopast.meta import BATCH, PROJECT_TITLE, REGISTERED_TITLE, TITLE_STATUS
from picopast.review1 import content as C
from picopast.review1 import panel
from picopast.review1.figures import RULER_STEPS, RULER_X
from picopast.review1.slides import BODY_W, BOTTOM, MARGIN, TOP, Deck, text_height

FIG = Path("docs/reports/figures")
PAPER = Path("docs/paper/figures")
COMPARE, FORECAST, STRESS = ("docs/reports/habitat_comparison.md", "docs/reports/habitat_forecast.md",
                             "docs/reports/stress_storms.md")
GAP = 0.6
THIRD = (BODY_W - 2 * GAP) / 3
NA = "not run yet"


def _off(text: str) -> str:
    """A signed number as a size: '−13' -> '13'."""
    return text.lstrip("+−")


def _words(n: int) -> str:
    """Small counts as words, as they are spoken."""
    names = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    return names[n] if n < len(names) else str(n)


def _newer(N: dict) -> str:
    """The newer ship counts, in one short sentence for a slide."""
    seas = (("the Pacific", N["pacific_holds"]), ("the South China Sea", N["south_holds"]), ("our east", N["ship_new_holds"]))
    yes = " and ".join(w for w, holds in seas if holds).replace(" and the ", " and ")
    no = " or ".join(w for w, holds in seas if not holds)
    return f"Newer counts agree in {yes}{', not in ' + no if no else ''}." if yes else "Newer counts do not agree."


def _three(s, y: float, h: float, cards: list[tuple[str, str]], size: float = 19):
    for k, (tint, text) in enumerate(cards):
        s.card(MARGIN + k * (THIRD + GAP), y, THIRD, h, [text], tint, size)


# ---------------------------------------------------------------- the story

def opening(D: Deck, N: dict, F: dict):
    s = D.slide(PROJECT_TITLE, (
        "Good morning. Two kinds of weather hit the North Indian Ocean again and again: marine heatwaves and cyclones. On this "
        "map, the darker the orange, the more often that water is in a heatwave. The blue lines are the cyclones since 2012. "
        "Keep this picture in mind: heatwaves cover the whole sea, cyclones leave stripes. That turns out to be the answer.\n\n"
        "Plan: the story 8 minutes, the live demo 4, the project items 6."), lines=2, number=False)
    y = s.text(MARGIN, 3.75, BODY_W, [f"{TITLE_STATUS[0].upper() + TITLE_STATUS[1:]}. Registered title: {REGISTERED_TITLE}"], 12)
    s.text(MARGIN, y + 0.25, BODY_W, [f"**Ramachandra TejSrikar Reddy, Aryan Sinha**   |   Guide: Dr. M. Suganiya   |   {BATCH}   |   "
                                      "Review I"], 17)
    s.picture(F["cover"], 0, 6.6, 33.867, 12.45, "Map of the North Indian Ocean: orange shows how often the water is in a marine "
              "heatwave, blue lines are cyclone tracks, 2012 to 2026")
    s.text(0.7, 7.1, 4.4, ["**Orange:** the darker, the more often the sea is in a marine heatwave", "**Blue:** cyclone tracks",
                           "2012–2026"], 13, over=True)                          # on the land, so no water is hidden


def question(D: Deck, N: dict, F: dict):
    s = D.slide("Can cyclones undo what marine heatwaves do?", (
        "First the idea. In a marine heatwave the surface is unusually warm for at least five days. Warm water floats on cold "
        "water like a lid, and nutrients stay below, out of reach of the phytoplankton in the light. A cyclone does the "
        "opposite: its wind stirs the sea and brings nutrients up. Phytoplankton are microscopic algae; almost everything in "
        "the sea eats them or eats something that did. The North Indian Ocean gets both events. So who wins?\n\n"
        "This is a drawing of the idea, not our data. Our data come next."))
    x, y, w, h = s.picture(F["sketch"], MARGIN, TOP, BODY_W, 11.2, "Sketch, not data. Left: a warm layer lies on the sea and "
                           "nutrients stay below. Right: a cyclone mixes the sea, nutrients rise and phytoplankton can grow")
    s.text(MARGIN, y + h + 0.7, BODY_W, ["The North Indian Ocean gets both. Which one wins for **phytoplankton**, the microscopic algae "
                                         "that feed the sea?"], 24)


def answer(D: Deck, N: dict, F: dict):
    s = D.slide("Where a cyclone strikes, yes. Across the sea, no", (
        f"This is the whole answer in one picture. Hospitable water means water where our phytoplankton index is above that "
        f"sea's normal. Left: where they happen, a heatwave takes {_off(N['strength_heat'])} percentage points of hospitable water "
        f"and a cyclone adds {_off(N['strength_cyclone'])}, averaged over two months. Middle: but heatwaves reach about "
        f"{N['times']} times as much water. Right: multiply the two and cyclones give back about {N['back']} of what heatwaves "
        f"take, with a 95% interval from {N['back_ci'].strip('[]').replace('–', ' to ')}.\n\nThese are associations. We do not say that "
        f"heatwaves cause all of the loss."), f"Numbers: {COMPARE}")
    _, y, _, h = s.picture(FIG / "habitat_balance.png", MARGIN, TOP, BODY_W, 8.4, "Three bar charts. Strength: heatwaves take, cyclones "
                           "give. Reach: heatwaves cover far more of the sea. Balance: the loss is several times the gain")
    _three(s, y + h + 0.5, 5.5, [
        ("plain", f"**Strength.** Where it happens, a heatwave takes {_off(N['strength_heat'])} points of hospitable water. A cyclone "
                  f"adds {_off(N['strength_cyclone'])}, averaged over two months."),
        ("plain", f"**Reach.** On an average day {N['reach_heat']} of these waters is in a heatwave. Only {N['reach_cyclone']} has had a "
                  "cyclone in the past two months."),
        ("storm", f"**Balance.** Cyclones give back about **{N['back']}** {N['back_ci']} of the hospitable water that heatwaves take.")], 20)


def ruler(D: Deck, N: dict, F: dict):
    s = D.slide("First, a ruler: one phytoplankton group, mapped since 2012", (
        f"To compare the two we needed one ruler. NASA's PACE satellite, launched in 2024, lets us estimate three groups of the "
        f"smallest phytoplankton. We checked the estimates against counts made on ships at {N['stations']} stations. One group "
        f"passed: the picoeukaryotes. We trained a model to read that group from an older satellite, VIIRS, which gives us "
        f"{N['periods']} maps back to 2012. Water is hospitable where the index is above that sea's 2012 to 2019 middle value. So "
        f"about half of the sea is hospitable in a normal year, with the same room to fall as to rise.\n\n"
        f"If asked how good the record is: on six months held back, its error is {N['record_months']['better']} below that of the "
        f"seasonal average. The truth in that test is the PACE estimate, not a cell count.\n\n"
        f"If asked where the ships went: {N['ship_arabian']} of the {N['ship_stations']} stations are in the Arabian Sea, and they pass on "
        f"their own. The other {N['ship_bay']} lie along the southern edge of the Bay of Bengal, too few to test it. So for the Bay we also "
        f"built the zone from chlorophyll, which does not need this check: {N['back_bay_chl']} is given back there, next to "
        f"{N['back_bay']}. {story.newer_ships(N)} {story.other_counts(N)}"
        f"{' All of them lie in water the index already calls poor, so they do not test the line between poor and hospitable water.' if N['ship_new_poor'] and not N['ship_new_holds'] else ''}\n\n"
        f"If asked for the explainable machine learning of the registered title: SHAP shows what the model leans on. In the version that "
        f"also uses sea temperature, {N['leans_colour']} comes from ratios of blue to green light and {N['leans_sst']} from temperature. "
        f"It explains the model, not the sea.\n\n"
        f"If asked about the other two groups: they did not pass, so everything on them is marked exploratory."),
        "Numbers: docs/reports/trust_gate_fallback.md, reconstruction.md. Map 4: the 8 days the app opens on")
    for k, (x, t) in enumerate(zip(RULER_X, RULER_STEPS), 1):
        s.text(MARGIN + x * BODY_W, TOP, 7.3, [f"**{k}.** {t}"], 17, h=2.2)
    _, y, _, h = s.picture(F["ruler_bare"], MARGIN, 5.4, BODY_W, 6.2, "Four panels: the PACE estimate, its agreement with ship counts for "
                           "three groups, the index from 2012 to 2026, and hospitable water in one 8-day period")
    _three(s, y + h + 0.6, 4.9, [
        ("plain", f"**Checked** on ships: {N['stations']} stations, {N['ship_arabian']} in the Arabian Sea. {_newer(N)} Other groups: "
                  "EXPLORATORY."),
        ("plain", f"**Tested on months it never saw:** it puts {N['record_months']['side']} of the sea on the right side of normal. The "
                  f"season alone gets {N['record_months']['side_season']}."),
        ("plain", "**A relative index.** It says high or low against normal. It is never a cell count.")])


def take_and_give(D: Deck, N: dict, F: dict):
    s = D.slide("Heatwaves take; cyclones give back, where they strike", (
        f"Now the two effects. Each dot is a change in hospitable water, with its 95% interval. In heatwave water, "
        f"{N['take']} points less of the sea is hospitable. After a cyclone it rises by {N['give_normal']} points compared with "
        f"similar water that had no cyclone. The grey dots are the placebo: the same places in years without a cyclone, and there "
        f"nothing happens. That is why we trust the effect.\n\nA second measure agrees. Energy stress compares what warm water "
        f"makes ocean life need with the food that is there. It is {N['stress_up'][0]} higher in heatwave water and falls by "
        f"{N['relief'][0]} after a cyclone. It is a hypothesis about ecosystems; we measured no animals.\n\nIf asked why {N['give_normal']} "
        f"here and {_off(N['strength_cyclone'])} on the slide before: {N['give_normal']} is the first 16 days, "
        f"{_off(N['strength_cyclone'])} is the average over 64 days. And why {N['take']} for heatwaves here and "
        f"{_off(N['strength_heat'])} there: {N['take']} compares the places and seasons in which cyclones occur, "
        f"{_off(N['strength_heat'])} counts all heatwave water in all seasons, which the balance needs."), f"Numbers: {COMPARE}, {STRESS}")
    _, y, _, h = s.picture(FIG / "habitat_conditions.png", MARGIN, TOP, BODY_W, 9.0, "Changes in hospitable water with 95% intervals for "
                           "heatwaves, cyclones over normal and heatwave water, and two placebos, in all waters and in each sea")
    _three(s, y + h + 0.5, 4.9, [
        ("heat", f"**Heatwaves take {N['take']} points.** Phytoplankton supply is {N['supply_down'][0]} lower and energy stress "
                 f"{N['stress_up'][0]} higher."),
        ("storm", f"**A cyclone gives {N['give_normal']} points,** clear for {N['lasts_normal']} days. Energy stress falls by "
                  f"{N['relief'][0]}."),
        ("storm", "**A heatwave does not spoil the gift,** as far as we can see: three tests looked for a difference and found none.")])


def reach(D: Deck, N: dict, F: dict):
    first, last = N["blocks"][0], N["blocks"][-1]
    s = D.slide("The gap is reach, and it is recent", (
        f"So why do the books not balance? Because of reach. We counted, for every day since 1982, how much of the sea was in a "
        f"heatwave and how much had had a cyclone in the last two months. In the eighties and nineties the two were about the "
        f"same, {first['heat_only']} and {first['cyclone_only']}. Now heatwaves reach {last['heat_only']} on an average day; cyclones are "
        f"still at {last['cyclone_only']}.\n\nBe open about this. {story.rise(N)} {story.without_warming(N)}{story.look_back(N)}"),
        f"Numbers: {COMPARE}, section \"Was it always like this?\"" + ("; docs/reports/moving_normal.md" if N["witnesses"]["moving"] else ""))
    _, y, w, h = s.picture(FIG / "habitat_reach_history.png", MARGIN, TOP + 0.1, 22.6, 9.6, "Share of the sea reached on an average day, "
                           "1982 to 2026. Heatwaves rise from about 2 to 17 percent; cyclones stay near 3 percent", "left")
    x = MARGIN + w + 0.7
    s.card(x, y, MARGIN + BODY_W - x, h / 2 - 0.3, [f"**{first['years']}**", f"About the same: heatwaves {first['heat_only']}, cyclones "
                                                    f"{first['cyclone_only']} of the sea on an average day."], "plain", 18)
    s.card(x, y + h / 2 + 0.3, MARGIN + BODY_W - x, h / 2 - 0.3, [f"**{last['years']}**", f"Heatwaves {last['heat_only']}. Cyclones still "
                                                                  f"{last['cyclone_only']}."], "heat", 18)
    s.text(MARGIN, y + h + 0.7, BODY_W, [
        "**So the difference is mostly how much water each one reaches,** not how strongly it acts where it strikes.",
        "**The rise is the warming itself.**" + story.rise(N, short=True) if story.the_warming(N) else
        "Part of the rise is the warming itself: a heatwave is counted against a fixed 1991–2020 normal."], 20)


def forecast(D: Deck, N: dict, F: dict):
    s = D.slide(f"We can see it coming: {N['right1']} of the sea called right", (
        f"Can we see poor water coming? Left is our forecast for one 8-day period, made the day before. Right is what the "
        f"satellite then saw. We trained on 2012 to 2019 and scored once on 2020 to 2026: {N['tested_cells']} cells. The forecast is "
        f"right for {N['right1']} of the sea; the season alone gets {N['season']}.\n\nTwo honest limits. It is weakest exactly where a "
        f"cyclone has passed. And we hoped that knowing today's ocean state would help. It did not, and we say so. This example is "
        f"not hand-picked: it is the well-covered period with the middle score."), f"Numbers: {FORECAST}")
    _, y, _, h = s.picture(FIG / "habitat_forecast_example.png", MARGIN, TOP, BODY_W, 9.1, "Two maps: the forecast chance of hospitable "
                           "water for one 8-day period, and what the satellite then saw")
    _three(s, y + h + 0.5, 4.9, [
        ("plain", f"**Next 8 days: {N['right1']} right.** Days 9 to 16: {N['right2']}. The season alone: {N['season']}."),
        ("plain", f"**Weakest after a cyclone:** {N['right_storm']} right, against {N['right_quiet']} in quiet water."),
        ("plain", "**It uses the recent state and the season.** Adding today's ocean state did not help, so we do not claim it does.")])


def coming(D: Deck, N: dict, F: dict):
    x = N["live"]
    if not x["days"]:
        return
    a, b = x["expected"]
    s = D.slide(f"Written down in advance: the forecast for {x['days']}", (
        f"The test years are past, so a sceptic can always say we knew them. This one we did not know. We made this forecast on {x['made']}, "
        f"from satellite data up to {x['until']}, and put the file in our public repository. It is never changed. When the satellite has seen "
        f"the days, it is scored, and the score goes on the page whatever it is.\n\nWhat it says: {x['expected'][a]} of the {a} and "
        f"{x['expected'][b]} of the {b} are expected to be hospitable. Normal for these days is {x['normal'][a]} and {x['normal'][b]}.\n\n"
        f"If asked how good it will be: in the {x['after_n']} periods after our record ended, {x['after_days']}, the same forecast called "
        f"{x['after1']} right for the next 8 days and {x['after2']} for days 9 to 16. The season alone got {x['after_season']}.\n\n"
        "If asked about the satellite: Suomi NPP, which made our record, was switched off on 2 November 2026. We first checked that its sister "
        "NOAA-20 can stand in.\n\nTeam: before the review run git pull, picopast forecast-now --fetch and picopast review-docs, so that this slide "
        "shows the newest forecast."),
        f"Numbers: docs/reports/forecast_now.md. File: results/forecasts/{x['file']}")
    _, y, _, h = s.picture(F["coming"], MARGIN, TOP, BODY_W, 9.1, f"Two maps: the forecast chance of hospitable water for {x['days']}, and what is "
                           "normal for these days")
    first = (f"**Scored so far:** {x['score_p']} right in {x['scored']} forecast{'s' if x['scored'] > 1 else ''} made ahead. The season alone: "
             f"{x['score_season']}." if x["scored"] else
             f"**Nobody could check it.** Made on {x['made']} from data up to {x['until']}. The file is public and never changed.")
    _three(s, y + h + 0.5, 4.9, [
        ("plain", first),
        ("plain", f"**It held after our record ended:** {x['after1']} and {x['after2']} right in the {x['after_n']} periods since. The season "
                  f"alone: {x['after_season']}."),
        ("plain", f"**It runs on a new satellite.** Suomi NPP was switched off in November. With NOAA-20 the forecast is as good: {x['right1']} "
                  f"and {x['right2']}.")])


def failures(D: Deck, N: dict, F: dict):
    rows = [
        ["Use all three groups", "One passed the check against ship counts", "The other two are shown, marked EXPLORATORY"],
        ["Match the older satellite to PACE band by band", "Failed its gate for every group", "Train on the older satellite's own data"],
        ["Forecast the index 1–3 months ahead", "Failed its gate", "Forecast hospitable water 1–16 days ahead: passes"],
        ["Predict energy stress after a storm", f"Failed its gate: skill {N['model_skill']}", "Shown in the app with the word \"failed\""],
        ["Improve the forecast with the ocean state", "No gain at either lead", "Save real ocean forecasts, to test again"]]
    if not N["ship_new_holds"]:
        rows.insert(1, ["Check the index on newer ship counts, 2015–2019", f"No agreement at {N['ship_new_n']} stations in the east",
                        "Say where a check holds: Arabian Sea" + "".join(f", {w}" for w, k in (("Pacific", "pacific"), ("South China Sea", "south")) if N[f"{k}_holds"])])
    s = D.slide("What did not work, and what we do instead", (
        "At Review 0 our question was: can we estimate three phytoplankton groups from space and carry them back? One group "
        f"worked. That gave us the ruler, and the question became: what do heatwaves and cyclones do to it?\n\n{_words(len(rows)).capitalize()} things "
        "failed on the way. For each one we had written the pass mark down before we looked, so we could not talk ourselves past it. Failing "
        "in public is part of the method. If the panel wants proof: the rules are dated files in the repository, committed before the "
        "results."), "Rules and results: docs/*_preregistration.md, docs/reports/")
    y = s.text(MARGIN, TOP, BODY_W, ["Review 0 asked whether three phytoplankton groups can be estimated and carried back. One can. The "
                                     "question is now what heatwaves and cyclones do to it."], 19)
    s.table(MARGIN, y + 0.6, [9.8, 9.2, 12.2], ["We tried", "What happened", "What we do now"], rows, 17, pad=0.2)


def demo(D: Deck, N: dict, F: dict, shots: dict, examples: list[dict]):
    e = examples[0] if examples else None
    s = D.slide("Live demo: pick a cyclone, watch the water change", (
        "Start the app before the review with: picopast serve. It needs no network. If anything fails: picopast serve --demo, which "
        "says DEMO MODE.\n\n1. Hospitable water: choose Amphan in \"Jump to the days after a cyclone\". Read the two maps, then the bar "
        "\"After a cyclone\": the open circle is the same water before it.\n2. Click \"8 days on\" two or three times.\n3. The coming days: "
        "point at the date on which the forecast was written down. If asked about deep learning: choose \"what a deep network says\" as the "
        "second map.\n4. Storm Explorer: choose Amphan again. The water cools as the storm passes; then the energy-stress plot.\n5. Picophytoplankton records: change the group and point at the EXPLORATORY label.\n\nThen invite the "
        "panel to name a cyclone or a date."))
    if shots.get("zone_maps"):
        _, y, w, _ = s.picture(shots["zone_maps"], MARGIN, TOP, 20.6, 14.2, "The Hospitable water view after cyclone Amphan: forecast map, "
                               "satellite map and five numbers", "left")
    else:
        y, w = TOP, 20.6
        s.card(MARGIN, TOP, w, 13.8, ["Screenshot missing: run picopast review-docs with the app data in place."], dashed=True)
    x = MARGIN + w + 0.7
    width = MARGIN + BODY_W - x
    story_ = (f"**1. {e['name']}, {e['span']}.** Water it crossed went from {e['before']} to {e['after']} points against normal." if e
              else "**1. Pick a cyclone.** Forecast beside satellite.")
    for size, tint, text in ((17, "storm", story_), (16, "plain", "**2. The coming days.** A forecast with its date, and its score."),
                             (16, "plain", "**3. Storm Explorer.** The same cyclone close up: the water cools, stress falls."),
                             (16, "plain", "**4. Records.** Three groups since 2012, with labels."),
                             (14, "plain", "Runs offline. Fallback: a made-up demo set.")):
        h = {17: 3.9, 16: 2.45 if "Explorer" not in text else 3.0, 14: 1.6}[size]
        s.card(x, y, width, h, [text], tint, size)
        y += h + 0.25


# ---------------------------------------------------------------- the project

def since_review0(D: Deck, N: dict, F: dict):
    s = D.slide("Review 0 asked five questions; the fifth became this story", (
        "Where do we stand against Review 0? We asked five questions then, and each one now has an answer. The first four are about the "
        "ruler: can the estimates be trusted, does the older satellite see enough, which way back is best, do two satellites agree. The "
        "fifth asked what goes with the monsoon, El Niño, the Dipole and heatwaves. That became our main question, and we added the "
        "cyclones.\n\n"
        f"If asked what Review 0 promised for today: a pipeline that can be run again, with our MOANA code matching NASA's, and a verdict "
        f"on the estimates for the Bay of Bengal. On {N['nasa_pixels']} pixels of NASA's own Atlantic file the typical difference is "
        f"{N['nasa_gap']} for the picoeukaryotes. The verdict covers the whole box, but only {N['ship_bay']} ship stations are on the Bay's "
        "side, so for the Bay it is weak, and we say so. Questions 2 to 5 were planned for Reviews II and III.\n\n"
        f"Also open at Review 0: ship counts from 2012 on. We have since found {N['ship_new_n']} stations of {N['ship_new_cruises']} cruises, 2015 to 2019, all in the east. "
        f"{'The index ranks them too.' if N['ship_new_holds'] else 'The index does not rank them, and we show that.'} {story.other_counts(N)}"),
        "Reports: docs/storyline.md, section \"Where the five questions of Review 0 went\"")
    s.table(MARGIN, TOP + 0.1, [9.4, 14.8, 7.0], ["Review 0 asked", "Answer today", "What the story takes"],
            [[a.question, a.answer.replace("(r ", "(r\u00a0"), a.use] for a in N["review0"]], 18, pad=0.24)       # "r −0.5" stays whole


def architecture(D: Deck, N: dict, F: dict, shots: dict):
    opens = f" in {shots['load_seconds']:.1f} seconds" if shots.get("load_seconds") else " quickly"
    s = D.slide("Architecture: a file pipeline feeding one local app", (
        "High-level design. Open archives on the left. We download only our box of ocean. Each step reads files and writes files, "
        "so any step can be run again and checked alone. The rules come from one configuration file and from dated pre-registrations. "
        f"The app only reads small prepared files; that is why its first maps appear{opens} and it needs no network."),
        "Architecture Document: docs/review1/04_Architecture_Document.docx")
    s.picture(F["hld"], MARGIN, TOP - 0.2, BODY_W, 14.8, "High-level design: data archives, ingest, analysis modules, results store, story "
              "facts, reports, documents and the app")
    s = D.slide("Inside the pipeline: modules, files and checks", (
        "Low-level design. Light boxes are Python modules with their main functions; dark boxes are the files between them. Read it "
        "row by row: the record, the comparison, the forecast, energy stress, then the story and the app. No model or climatology is "
        "fitted on the years it is tested on, and tests check that."), "Architecture Document: docs/review1/04_Architecture_Document.docx")
    s.picture(F["lld"], MARGIN, TOP - 0.2, BODY_W, 14.8, "Low-level design: modules and functions, and the files between them, in five rows")


def backlog(D: Deck, N: dict, F: dict):
    epics = sorted({s[1] for s in C.STORIES})
    points = {(e, sp): sum(s[7] for s in C.STORIES if s[1] == e and s[8] == sp) for e in epics for sp in
              ("Sprint 0", "Sprint 1", "Sprint 2")}
    total = sum(s[7] for s in C.STORIES)
    s = D.slide(f"Product backlog: {len(C.STORIES)} user stories in {len(epics)} epics", (
        f"The backlog has {len(C.STORIES)} user stories, {total} story points. Each finished story has acceptance criteria, and each "
        f"criterion names the automated test that checks it. {C.ADDED_NOTE}\n\nTeam: show the real Planner board here."),
        "Product Backlog: docs/review1/01_Product_Backlog.docx; import file for Planner beside it")
    s.text(MARGIN, TOP, 17.5, ["**Story points by epic**"], 18)
    s.bars(MARGIN, TOP + 1.0, 17.5, 11.2, [e.split(" ", 1)[1] for e in epics], [
        ("Sprint 0, done", [points[e, "Sprint 0"] for e in epics], "CFCDC4"),
        ("Sprint 1, done", [points[e, "Sprint 1"] for e in epics], "9CC1F0"),
        ("Sprint 2, candidates", [points[e, "Sprint 2"] for e in epics], "F6C3AC")],
        "Stacked bars: story points of each epic by sprint", 15)
    late = sorted((int(x[2:]) for x in C.ADDED))
    s.text(MARGIN, 15.6, 17.5, [f"{total} points in all. Priorities and points are proposals; the team confirms them in Planner. US{late[0]} to US{late[-1]} "
                                "were added from 27 to 29 December, to match what was built."], 15)
    s.card(19.6, TOP, MARGIN + BODY_W - 19.6, 14.2, ["Team: paste the MS Planner board here"], size=18, dashed=True, align="center")


def sprint(D: Deck, N: dict, F: dict):
    done = [s for s in C.STORIES if s[8] == "Sprint 1"]
    all_done = all(s[9] == "Done" for s in done)
    s = D.slide(f"Sprint 1: {len(done)} stories{', all done' if all_done else ''}", (
        "Sprint 1 in one table. In short: the energy-stress index and its tests, the hospitable-water comparison and forecast, the "
        "app with four views, and the reporting that writes every document from the result files. Tasks for each story are in the "
        "sprint backlog document. Owners are the team's to fill in on Planner."),
        "Sprint 1 Backlog with tasks: docs/review1/02_Sprint1_Backlog.docx")
    half = (len(done) + 1) // 2
    w = (BODY_W - 1.0) / 2
    for k, part in enumerate((done[:half], done[half:])):
        s.table(MARGIN + k * (w + 1.0), TOP - 0.1, [1.9, w - 6.2, 2.1, 2.2], ["ID", "Story", "Points", "Status"],
                [[x[0], C.SHORT[x[0]], x[7], x[9]] for x in part], 14, pad=0.08)
    s.text(MARGIN, 16.5, BODY_W, [f"{sum(x[7] for x in done)} story points. {sum(len(C.TASKS[x[0]]) for x in done)} tasks, listed per story in "
                                  "the Sprint 1 Backlog. Owners are assigned in MS Planner."], 17)


def scrum(D: Deck, N: dict, F: dict):
    s = D.slide("Daily scrum: our records in Planner and OneNote", (
        "Team: replace the empty rows with two or three real entries from your own records, and write the roles as they were set at "
        "Review 0. Do not present this slide with empty rows."), "Blank template: docs/review1/03_Daily_Scrum_Template.docx")
    y = s.text(MARGIN, TOP, BODY_W, ["Scrum roles: as recorded at Review 0 (team to write the names here)."], 18)
    y = s.table(MARGIN, y + 0.6, [3.4, 5.4, 8.8, 7.8, 5.8], ["Date", "Member", "Done since the last stand-up", "Next", "Blockers"],
                [["", "", "", "", ""]] * 4, 17, tall=2.1)
    s.text(MARGIN, y + 0.6, BODY_W, ["Team: copy two or three real entries here before the review."], 17)


def functional(D: Deck, N: dict, F: dict, shots: dict):
    s = D.slide(f"{len(C.FRS)} functional requirements, each traced to a story", (
        f"The functional document lists the users, {len(C.FRS)} functional and {len(C.NFRS)} non-functional requirements, and who may do "
        "what. Every requirement names its user stories. On the right are two of the app's four views; the demo showed the first."), "Functional Document: docs/review1/05_Functional_Document.docx; UI Design: 06_UI_Design.docx")
    w = 11.0
    s.card(MARGIN, TOP, w, 4.4, ["**Users.** The review panel and guide, ocean scientists, and the project team."], "plain", 18)
    s.card(MARGIN, TOP + 4.8, w, 4.6, [f"**{len(C.FRS)} functional.** From box-only downloads to the forecast, the app and the documents."],
           "plain", 18)
    s.card(MARGIN, TOP + 9.8, w, 4.9, [f"**{len(C.NFRS)} non-functional.** Reproducible, no leakage, honest about failures, offline, no "
                                       "passwords in the repository."], "plain", 18)
    x, room = MARGIN + w + 0.8, BODY_W - w - 0.8
    if shots.get("storm") and shots.get("records"):
        half = room / 2 - 0.3
        for x0, key, name in ((x, "storm", "Storm Explorer"), (x + half + 0.6, "records", "Picophytoplankton records")):
            s.text(x0, TOP, half, [f"**{name}**"], 16)
            s.picture(shots[key], x0, TOP + 0.95, half, 13.6, f"The app's view called {name}", "left")
    else:
        s.card(x, TOP, room, 14.2, ["Screenshots missing: run picopast review-docs with the app data in place."], dashed=True)


def tests(D: Deck, N: dict, F: dict, extra: dict):
    rows, (n_pass, n_all) = extra.get("rows") or [], extra.get("tests", (0, 0))
    ok = sum(r["status"] == "Pass" for r in rows)
    epic = {s[0]: s[1] for s in C.STORIES}
    s = D.slide(f"Functional tests: {ok} of {len(rows)} Sprint 1 cases pass" if rows else f"Functional tests: {NA}", (
        "Every acceptance criterion of Sprint 1 is one test case, and each names the automated test behind it. The sheet is written "
        "from the test run, so nobody can type a pass. Tests use made-up oceans with a known answer: for example, we plant a loss and "
        "a gain and check that the method finds both, and that it finds nothing when nothing was planted."
        + ("\n\nTests can miss a slip. So the headline numbers were computed again by a second program, written from the text of the rules, that "
           "shares no code with the first. The same AI system wrote both, so a wrong idea in the rules would not show." if N["twice"] else "")),
        "Functional Test Cases: docs/review1/08_Functional_Test_Cases.xlsx" + ("; docs/reports/second_program.md" if N["twice"] else ""))
    table = []
    for e in sorted({epic[r["story"]] for r in rows}):
        mine = [r for r in rows if epic[r["story"]] == e]
        table.append([e.split(" ", 1)[1], len({r["story"] for r in mine}), len(mine), sum(r["status"] == "Pass" for r in mine)])
    y = TOP + 9.8
    if table:
        y = max(y, s.table(MARGIN, TOP + 0.1, [9.6, 3.0, 3.4, 2.8], ["Epic", "Stories", "Test cases", "Pass"], table, 18, pad=0.3))
    x = MARGIN + 19.8
    w = MARGIN + BODY_W - x
    s.card(x, TOP + 0.1, w, 4.6, [f"**{ok} of {len(rows)}**" if rows else NA, "Sprint 1 test cases pass"], "storm", 24, align="center")
    s.card(x, TOP + 5.2, w, 4.6, [f"**{n_pass} of {n_all}**" if n_all else NA, "automated tests pass, without a network"], "storm", 24,
           align="center")
    twice = N["twice"]
    s.text(MARGIN, y + 0.5, BODY_W, ["One acceptance criterion, one test case, one automated test. The sheet is written from the test run, not by "
                                     "hand.", "The tests use made-up oceans with a known answer: plant an effect, and check that it is found.",
                                     *([f"**Computed twice:** a second program, which shares no code with the first, also finds that "
                                        f"{twice['same'].split(' [')[0]} is given back."] if twice else [])], 18)


def retrospective(D: Deck, N: dict, F: dict):
    s = D.slide("Retrospective, and the plan for Sprint 2", (
        "This is a draft from the commit history. Team: hold the retrospective, change what you disagree with, then present your own "
        "words. The honest points are that stand-ups and task owners were not written down as we went, and that three directions failed "
        "before the story became clear."), "Draft sheet: docs/review1/09_Sprint_Retrospective_DRAFT.xlsx")
    w, h = (BODY_W - GAP) / 2, 7.0
    cells = [("storm", ["**Went well**", "- Pass marks written down before every test", "- Failures reported as failures",
                        "- Every acceptance criterion has a test"]),
             ("heat", ["**Went poorly**", "- Three directions failed their gates", "- Slow downloads, and clouds over the storms",
                       "- Stand-ups and task owners not recorded"]),
             ("plain", ["**Actions**", "- Record every stand-up from day one of Sprint 2", "- Give every task an owner at planning",
                        "- Settle the title with the guide, 6 to 13 January"]),
             ("plain", ["**Sprint 2 candidates**", "- Argo column model: does the mixing explain the gain?",
                        "- The same tests on the South Indian Ocean", "- The forecast again, with real ocean forecasts"])]
    for k, (tint, lines) in enumerate(cells):
        s.card(MARGIN + (k % 2) * (w + GAP), TOP + (k // 2) * (h + GAP), w, h, lines, tint, 19)


def readiness(D: Deck, N: dict, F: dict, extra: dict):
    rows = extra.get("rows") or []
    ok = bool(rows) and all(r["status"] == "Pass" for r in rows)
    s = D.slide("We declare TRL 3: proof of concept" if ok else "We declare TRL 2: concept formulated", (
        "We claim a level only when we can show the evidence for it and for every level below. TRL 3 means the main features work on "
        "our own machine: you have just seen the app, and every Sprint 1 test case passes. Review 0 named three proofs for this level: "
        "MOANA labels, pairs of PACE and VIIRS data, and a verdict of the trust gate for one region. All three exist, for the whole "
        "study box. TRL 4 needs integration tests and people outside the team trying it. That is for Review II."), "Declaration with evidence: docs/review1/10_TRL_Declaration.docx")
    steps = [("TRL 1", "Basic research", "Literature survey"), ("TRL 2", "Concept", "Backlog, design, functional document"),
             ("TRL 3", "Proof of concept", f"Live app; {sum(r['status'] == 'Pass' for r in rows)} of {len(rows)} test cases pass"),
             ("TRL 4", "Tested in the lab", "Review II: integration tests, outside testers")]
    w = (BODY_W - 3 * 0.5) / 4
    for k, (level, name, evidence) in enumerate(steps):
        top = 11.2 - 2.7 * k
        reached = k < 2 or (k == 2 and ok)
        s.card(MARGIN + k * (w + 0.5), top, w, 17.4 - top, [f"**{level}**", name, evidence], "storm" if reached else "plain", 20, anchor="top",
               dashed=not reached)


def paper(D: Deck, N: dict, F: dict, extra: dict):
    log = extra.get("carbon") or {}
    s = D.slide("Article drafted; first carbon run logged" if log else "Article drafted; carbon tool installed", (
        "The article tells the same story with the same numbers, in the two-column IEEE format. The team and the guide choose the "
        "venue.\n\nFor sustainability we logged one run of the full test suite with CodeCarbon. Please confirm that this is the tool chosen "
        "at Review 0. The baseline for the whole pipeline is due at Review II."),
        "docs/review1/11_Research_Article_Draft_IEEE.docx, 12_Sustainability_Setup.docx")
    w = (BODY_W - GAP) / 2
    s.card(MARGIN, TOP, w, 13.8, [
        "**Research article, first draft**", "- IEEE two-column format, with the figures of this deck",
        "- Same question, same numbers: both are written from one set of checked facts",
        "- Novelty in careful words: limited evidence in the literature we reviewed for a comparison of both events on one measure",
        "- Earlier work mapped hot and low-chlorophyll extremes together (Le Grix et al., 2021); we add cyclones and the balance",
        "- Venue: the team and the guide decide"], "plain", 19, gap=10)
    lines = ["**Sustainability**"]
    if log:
        lines += [f"- One run of all automated tests: {float(log['duration_s']):.0f} seconds",
                  f"- Energy: {1000 * float(log['energy_kWh']):.2f} Wh",
                  f"- Emissions: {1000 * float(log['emissions_kgCO2eq']):.2f} g CO₂ equivalent, with India's grid mix"]
    lines += ["- Tool: CodeCarbon, until the team confirms the choice made at Review 0",
              "- Full pipeline baseline: Review II"]
    s.card(MARGIN + w + GAP, TOP, w, 13.8, lines, "plain", 19, gap=10)


def closing(D: Deck, N: dict, F: dict):
    s = D.slide("At today's reach, cyclones cannot make up for heatwaves", (
        f"To close. Of every hundred parts of hospitable water that heatwaves take, cyclones give back about "
        f"{N['back'].rstrip('%')}. A cyclone leaves a pocket of better water that lasts a few weeks. It does not repair the sea. And because "
        "cyclones are deadly on land, nobody should read this as good news about cyclones.\n\nThank you. We are happy to take "
        "questions."), f"Numbers: {COMPARE}")
    _, y, w, h = s.picture(F["hundred"], MARGIN, TOP + 0.2, 13.4, 13.4, "One hundred squares, orange for what heatwaves take, with the share "
                           "that cyclones give back in blue", "left")
    x = MARGIN + w + 1.4
    width = MARGIN + BODY_W - x
    y = s.text(x, TOP + 0.6, width, [f"Of every 100 parts of hospitable water that heatwaves take, cyclones give back about "
                                     f"**{N['back'].rstrip('%')}** {N['back_ci'].replace('%', '')}."], 28)
    y = s.text(x, y + 1.0, width, [story.meaning(N).split(". ", 1)[1]], 22)
    s.text(x, y + 1.0, width, ["- These are associations, not causes.", "- One phytoplankton group, seen from space since 2012.",
                               "- Next: the same question in six oceans and 28 years, for a journal paper."], 19, gap=8)


# ---------------------------------------------------------------- backup

def backup(D: Deck, N: dict, F: dict):
    s = D.slide("Backup: no way of counting brings all of it back", (
        f"Use this if someone asks whether {N['back']} depends on our choices. We changed the distance, the time window, the threshold, the "
        f"heatwaves, the satellite record and the way of counting. The share given back runs from {N['lowest']} to {N['highest']}, and no interval "
        f"reaches 100%. {_words(len(N['counted']) - N['readable']).capitalize()} cases cannot be read, because there the gain alone is not clearly above zero.{_two_at_once(N)}"),
        f"Numbers: {COMPARE}. Cell-by-cell counts, cyclone seasons and the other two normals for heatwaves: added after the main result (post-hoc)")
    _, y, _, h = s.picture(F["choices"], MARGIN, TOP - 0.1, BODY_W, 13.2, f"Share given back under {len(N['counted'])} choices, with 95% intervals; none "
                           "reaches 100 percent")
    s.text(MARGIN, y + h + 0.3, BODY_W, [f"From {N['lowest']} to {N['highest']} across {N['readable']} readable versions; the highest interval ends at "
                                         f"{N['highest_end']}."], 18)

    s = D.slide("Backup: energy stress, the idea and its four tests", (
        "Demand rises with temperature through the Q10 rule: life needs about two to three times as much energy per 10 degrees. "
        "Supply is chlorophyll and particulate carbon from space. Stress is demand minus supply, in logs, against 2012 to 2019.\n\n"
        f"Demand is high in heatwaves by definition, so we never test it alone. We test supply and the change after a storm. {_words(N['passed']).capitalize()} "
        f"of the {_words(len(N['stress_tests']))} tests pass. The one that fails, H2b, expected the relief to be larger over "
        "heatwaves. We did not find that."), f"Numbers: {STRESS}")
    s.text(MARGIN, TOP, BODY_W, ["**Stress** = ln demand − ln supply, each against its 2012–2019 normal.",
                                 "**Demand** follows sea temperature: × 2 or × 3 for every 10 °C (Q10). **Supply** is chlorophyll-a and "
                                 "particulate organic carbon."], 19)
    y = s.table(MARGIN, TOP + 3.4, [2.2, 12.8, 7.4, 3.0, 2.9, 2.9], ["Test", "What it asks", "Estimate [95%], Q10 = 2", "p (Holm)", "Q10 = 2",
                                                                "Q10 = 3"],
                [[r["id"], r["text"], r["estimate"], r["p"], r["q2"], r["q3"]] for r in N["stress_tests"]], 17, pad=0.25)
    s.text(MARGIN, y + 0.6, BODY_W, [f"{N['stress_points']} points of {N['stress_storms']} storms. Each is compared with the same place in years "
                                     "without a storm. A hypothesis about ecosystems: no animals were measured."], 17)

    s = D.slide("Backup: the forecast's record and its two gates", (
        f"Gate F1 asked: does it beat the season and the rule that nothing changes? Yes, at both leads. Gate F2 asked: does today's "
        f"ocean state add skill? No. When we gave the model the true ocean state of the target days, the error fell by "
        f"{N['perfect1']} to {N['perfect2']}. So a real ocean forecast might help a little. Copernicus does not keep its old forecasts, so "
        f"a scheduled job has been saving them since 27 December.{_if_asked_about_networks(N['networks'])}"),
        f"Numbers: {FORECAST}" + (", docs/reports/forecast_deep.md" if N["networks"] else ""))
    tall = 4.9 if N["networks"] else 4.0                                          # three narrower cards need more height than two
    _, y, _, h = s.picture(FIG / "habitat_forecast_skill.png", MARGIN, TOP, BODY_W, 13.8 - tall, "Left: share of cells called right by the forecast and "
                           "by simple rules. Right: forecast chance against how often it happened")
    half = (BODY_W - GAP) / 2
    cards = [(f"**F1, usable: passes.** Its error (Brier score) is {N['lower1']} lower than the season's for the next 8 days and {N['lower2']} for days 9 to 16.", "storm"),
             (f"**F2, today's ocean state helps: fails.** Gain {N['ocean1']} and {N['ocean2']}. With the true future ocean state the error falls by {N['perfect1']} to {N['perfect2']}.", "plain"),
             *([(_networks_card(N["networks"]), "plain")] if N["networks"] else [])]
    wide = (BODY_W - GAP * (len(cards) - 1)) / len(cards)
    for k, (text, tint) in enumerate(cards):
        s.card(MARGIN + k * (wide + GAP), y + h + 0.5, wide, tall, [text], tint, 17)

    s = D.slide("Backup: limits we state ourselves", (
        "Read these before the panel does. If a question starts with \"but\", the answer is probably on this slide."),
        "docs/storyline.md, section \"Limits we state ourselves\"")
    left = ["**Associations, not causes.** Weak winds or El Niño can bring both a heatwave and poorer water.",
            f"**One group, seen from space.** Its zone matches a chlorophyll zone on {N['same_as_chlorophyll']} of cells"
            f". Against ship counts its colour rule does {story.against_chlorophyll(N)}. So this is as much about greener water as about one group.",
            f"**Checked mostly in the Arabian Sea.** {N['ship_arabian']} of {N['ship_stations']} ship stations are there. {_newer(N)} In the Bay of "
            f"Bengal a chlorophyll zone gives {N['back_bay_chl']} back, ours {N['back_bay']}.",
            f"**Few heated storms.** {N['storms_hot']} cyclones over heatwave water have usable maps; clouds hide the rest."]
    right = ["**Energy stress is a hypothesis.** No animals were measured.",
             f"**Reach is a choice.** Within 300 km instead of 150, the share is {N['back_300']}{_unwarmed(N)}.",
             f"**One secondary test disagrees a little.** Against storm-free years, the bloom after a storm was {N['t4_pct'][0]} weaker over "
             "heatwaves, below the size fixed as meaningful.",
             f"**Counting is a choice.** Every crossed cell once gives {N['cells_back']} given back; the level afterwards, not the change, "
             f"gives {N['level_back']}.",
             story.look_back_in_short(N)]
    for k, part in enumerate((left, right)):
        s.card(MARGIN + k * (half + GAP), TOP, half, 14.4, part, "plain", 18, gap=13)

    s = D.slide("Backup: every data source is open", (
        "Nothing was requested from authors and nothing was bought. The NASA and Copernicus logins are free and personal; they stay on "
        "the member's own machine and never enter the repository."), "Details: docs/reports/data_access.md, copernicus_data.md")
    s.table(MARGIN, TOP + 0.1, [9.6, 10.6, 11.0], ["Data", "Source", "What we use it for"], [
        ["Ocean colour from PACE, 2024–", "NASA OB.DAAC", "Estimates of three phytoplankton groups"],
        ["Ocean colour from VIIRS, 2012–", "NASA OB.DAAC", "The record back to 2012; chlorophyll, carbon, light"],
        ["Ocean colour, other satellites", "MODIS-Aqua (NASA), OC-CCI (ESA)", "A second record, to check the first"],
        ["Sea surface temperature, 1982–", "NOAA OISST v2.1", "Marine heatwaves"],
        ["Cyclone tracks", "IBTrACS", "Where and when each cyclone passed"],
        ["Counts made on ships, 1993–2005", "PANGAEA and BCO-DMO", "The check of the satellite estimates"],
        ["Counts made on ships, 2006–2026", "PANGAEA, BCO-DMO, SeaFlow, authors' tables", "The newer checks: here, in the Pacific, in the South China Sea"],
        ["Water column, daily", "Copernicus Marine ARMOR3D", "Mixing and heat below the surface; the forecast"],
        ["Argo floats", "Argo data centres", "Warm-layer depth; a check of the Copernicus fields"]], 17, pad=0.22)


def _unwarmed(N: dict) -> str:
    """The share with heatwaves counted without the warming, for the slide of limits; nothing where that has not been worked out."""
    m = N["witnesses"]["moving"]
    return f"; with heatwaves counted without the warming trend, {m['back']}" if m and m["back"] else ""


def _networks_card(n: dict) -> str:
    """The deep networks beside the two gates, for whatever came out."""
    said = {("better", "better"): "a gain", ("worse", "worse"): "worse", ("no clear difference",) * 2: "no clear gain"}.get(tuple(n["verdicts"]), "a mixed result")
    return f"**Deep networks: {said}.** Skill of the best of {n['tried']} over our trees: {n['over'][0]} and {n['over'][1]}."


def _if_asked_about_networks(n: dict | None) -> str:
    return f"\n\nIf asked about deep learning: {panel.tested_networks(n)}" if n else ""


def _two_at_once(N: dict) -> str:
    """The one combination of choices in which all of it could come back, for the notes."""
    m = N["witnesses"]["moving"]
    if not m or not m["bay"] or not m["bay_open"]:
        return ""
    return (f"\n\nEach row changes one thing. Two at once can leave the question open: without the warming trend and in the Bay of Bengal alone the share is {m['bay']}, "
            "so there the data do not rule out that all of it comes back. Say this if someone asks about the Bay.")


def _beside(s, path: Path, alt: str, cards: list[tuple[str, str]], size: float = 17):
    """A tall picture on the left and a column of cards on the right; the cards share the height by what their text needs."""
    _, y, w, h = s.picture(path, MARGIN, TOP, BODY_W - 7.6, BOTTOM - TOP - 0.1, alt, "left")
    x = MARGIN + w + GAP
    need = [text_height([text], MARGIN + BODY_W - x - 0.9, size) + 0.9 for _, text in cards]
    spare = max(h - GAP * (len(cards) - 1) - sum(need), 0) / len(cards)
    for (tint, text), n in zip(cards, need):
        y = s.card(x, y, MARGIN + BODY_W - x, n + spare, [text], tint, size) + GAP


def checks(D: Deck, N: dict, F: dict):
    """What a panel asks to see: maps in detail, confusion matrices, and the model in another sea."""
    m, c, o = N["storm_map"], N["matrices"], N["seas"]
    s = D.slide(f"Backup: hospitable water at 4.6 km, before and after {m['name']}", (
        f"One point on this map is one satellite pixel, 4.6 km. The black line is the track, the thin line is 150 km on either side. Within that "
        f"distance the hospitable share went from {m['before']} to {m['after']}. In normal years the same weeks go from {m['usual_before']} to "
        f"{m['usual_after']}.\n\nBe careful with it: this is one storm. A rule written before the maps were drawn picked it, the strongest with a clear "
        f"view, and {m['compared']} of the water was seen both times. The average over all cyclones is {N['give_normal']} points."),
        "Maps for each season, month, heatwave and cyclone: docs/reports/zone_maps.md")
    _beside(s, FIG / "hd" / m["file"], f"Two maps of hospitable water at 4.6 km, before and after cyclone {m['name']}, with the track", [
        ("storm", f"**From {m['before']} to {m['after']}** hospitable within 150 km of the track. Normal years: from {m['usual_before']} to {m['usual_after']}."),
        ("plain", f"**One storm, picked by a rule:** the strongest with a clear view. The average cyclone gives {N['give_normal']} points."),
        ("plain", "**One point is one satellite pixel,** 4.6 km.")])

    s = D.slide("Backup: a confusion matrix for every yes-or-no result", (
        "Read each square by rows: of the water that truly was hospitable, how much did we call so? Dark on the diagonal is good.\n\n"
        f"The forecast is right for {c['forecast']} of the sea 8 days ahead, the record for {c['record']} of the pixels in months it never saw. Both are "
        f"satellite against satellite. Against cells counted on ships it is {c['ships']}, the hardest test here.\n\n"
        f"The last square is a warning. The energy-stress model is {c['stress']} right and finds {c['stress_found']} of the bad cases, because it "
        "nearly always says \"not bad\". That is why we never show a share right alone. This model failed its gate."),
        "All matrices, with every score and interval: docs/reports/confusion_matrices.md")
    _beside(s, FIG / "confusion_main.png", "Eight confusion matrices: forecast at two leads, record against PACE, ships, two satellites, chlorophyll, energy stress", [
        ("plain", "**Read it by rows.** Of the truly hospitable water, how much was called so?"),
        ("plain", f"**Hardest test:** cells counted on ships, {c['ships']} right."),
        ("heat", f"**A high score can mislead.** The energy-stress model: {c['stress']} right, {c['stress_found']} of the bad cases found. It failed its gate.")])

    verdict = "carries over to a sea it never saw" if o["holds"] else "does not carry over to a sea it never saw"
    s = D.slide(f"Backup: the index {verdict}", (
        f"Our model learned in the Arabian Sea and the Bay of Bengal. We tried it in the {o['away']}, which it never saw. It puts {o['right']} of the "
        f"pixels on the right side of the middle, against PACE. That sea's own season gets {o['season']}, and a model trained there {o['taught_there']}. At home, in "
        f"months it never saw: {' and '.join(f'{v} in the {k}' for k, v in o['home'].items())}.\n\nRows are teachers, columns are tests. The lower rows see "
        f"colour and light only. {_words(o['pairs_hold']).capitalize()} of the {_words(o['pairs'])} pairs of different seas carry over.\n\nPACE's estimate is a "
        f"model. The test against cells counted on ships there: rank agreement {N['south']} within {N['south_cruises']} cruises of 2006 to 2012, plain "
        f"chlorophyll {N['south_chl']}. Where the sea is deeper than 200 m: {N['south_deep']} and {N['south_deep_chl']}."),
        "Numbers: docs/reports/other_seas.md, ship_checks_new.md")
    _, y, _, h = s.picture(FIG / "other_seas.png", MARGIN, TOP, BODY_W, 9.4, "Rank agreement and share right for each sea that teaches and each sea that is tested")
    _three(s, y + h + 0.5, 4.6, [
        ("storm", f"**Never seen, {'still' if o['holds'] else 'not'} right:** against PACE, {o['right']} of the pixels. That sea's own season gets {o['season']}."),
        ("plain", f"**One sea teaches another:** {o['pairs_hold']} of {o['pairs']} pairs carry over, with colour and light alone."),
        ("plain", f"**Cells counted there {'agree' if N['south_holds'] else 'do not agree'}:** ρ {N['south'].split(' [')[0]} within {N['south_cruises']} cruises, "
                  f"plain chlorophyll {N['south_chl'].split(' [')[0]}. In deep water: {N['south_deep'].split(' [')[0]} and {N['south_deep_chl'].split(' [')[0]}.")])

    s = D.slide(f"Backup: the {o['away']}, {o['map_days']}", (
        f"One example, picked by a rule: the 8 days with the most pixels seen by both satellites. Our model is right for {o['map_right']} of them. Each map is "
        "judged against its own middle value, as the hospitable zones are. Black marks the pixels where the two disagree. PACE's estimate is itself a "
        "model, so this shows that our older satellite can stand in for PACE, not that either is right about the cells."),
        "Numbers: docs/reports/other_seas.md")
    _beside(s, FIG / "hd" / "south_china_sea.png", f"Three maps of the {o['away']}: PACE's estimate, our model, and where they disagree", [
        ("storm", f"**Right for {o['map_right']}** of the pixels that both satellites saw."),
        ("plain", "**Picked by a rule:** the 8 days with the most pixels in view."),
        ("plain", "**PACE's estimate is a model too.** Ship counts are the test against real cells.")])


def six_oceans(D: Deck, N: dict):
    """The question of the journal paper: the same two extremes in six oceans, over 28 years."""
    o = N["six"]
    (early, was), (late, now), (low, least), (high, most) = *o["halves"], o["least"], o["most"]
    below = o["column"] and not o["column"]["gain"]                                 # the sentence is written for no clear gain
    told = (f"\n\nSatellites see only the surface. Diving robots, called floats, see the loss down to 200 metres: {o['column']['hot']} in a heatwave. In the first 24 days "
            f"after a cyclone they find no gain there, {o['column']['storm']}. So part of what looks like a gain from space may only have moved up.") if below else ""
    s = D.slide("Backup: the same question in six oceans, for the journal paper", (
        f"This is not part of the sprint. It is the paper we are working on. We asked the same question of six oceans and 28 years, with chlorophyll from "
        f"satellites instead of our index. In every one of them chlorophyll is lower in heatwaves, by {o['down']}. All six together, cyclones give back "
        f"{o['back']}.\n\nBefore we opened the other five oceans, we wrote down a rule: our claim that only part comes back falls if the data cannot tell the "
        f"share from 100% in more than one of the five. It was so in {_words(o['undecided'])}, so by our own rule the claim "
        f"{'stands' if o['stands'] else 'falls'}. The six together are clear, single oceans are not.{told}\n\nWe also found a mistake in our own plan. What we "
        f"called normal already held the blooms of the storms, and that hid part of what cyclones give. The first result, {o['planned']}, was public before we "
        "corrected it, and the paper shows both.\n\nThe paper is a draft. No journal has seen it."),
        "All numbers: docs/paper/results.md. The rules, with their dates: docs/paper/analysis_plan.md")
    _beside(s, PAPER / "fig3_balance.png", "Three charts for six oceans: what heatwaves take and cyclones give, the share given back, and strength against reach", [
        ("storm", f"**All six together:** cyclones give back {o['back']} of the chlorophyll that heatwaves take."),
        ("plain", f"**It differs:** {least} in the {low}, {most} in the {high}. In {_words(len(o['open']))} of the six, 100% cannot be ruled out."),
        ("heat", f"**It shifted:** {was} in {early}, but only {now} in {late}."),
        *([("plain", "**Below the surface:** floats see the loss down to 200 m, but no gain after cyclones.")] if below else []),
        ("plain", f"**Our own rule:** the claim \"only part comes back\" {'stands' if o['stands'] else 'falls'}, because {_words(o['undecided'])} of five oceans cannot decide it.")], 16)


def build(N: dict, F: dict, extra: dict, examples: list[dict], path: Path) -> Path:
    shots = extra.get("shots") or {}
    D = Deck()
    D.section("The story")
    for part in (opening, question, answer, ruler, take_and_give, reach, forecast, coming, failures):
        part(D, N, F)
    D.section("Live demo")
    demo(D, N, F, shots, examples)
    D.section("The project")
    since_review0(D, N, F)
    architecture(D, N, F, shots)
    backlog(D, N, F)
    sprint(D, N, F)
    scrum(D, N, F)
    functional(D, N, F, shots)
    tests(D, N, F, extra)
    retrospective(D, N, F)
    readiness(D, N, F, extra)
    paper(D, N, F, extra)
    closing(D, N, F)
    D.section("Backup")
    backup(D, N, F)
    checks(D, N, F)
    if N["six"]:
        six_oceans(D, N)
    return D.save(path)
