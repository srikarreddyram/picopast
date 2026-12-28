"""The story is written from result files only, and is refused when a result stops supporting it."""

import json

import pytest

from picopast import headline, story


def _change(root, name, edit):
    p = root / story.FILES[name][0]
    d = json.loads(p.read_text())
    edit(d)
    p.write_text(json.dumps(d))


def test_story_takes_its_numbers_from_the_result_files(results_root):
    N = story.facts(results_root)
    text = "\n".join(story.storyline(N))
    assert "about 20% of the" in story.answer(N)                     # the made-up balance, not the real one
    assert "16 percentage points less" in text and "rises by 21 points" in text
    assert "11% [4–17%] lower" in text                               # exp(-0.12) = 0.887
    assert "89% of the sea right" in text and "87% for days 9 to 16" in text
    assert text.count("\n**") >= 7 and len(story.steps(N)) == 7
    assert "not causes" in text and "EXPLORATORY" in text and "first ever" not in text.lower()


@pytest.mark.parametrize(("name", "edit", "words"), [
    ("zone", lambda d: d["main"]["Q4"]["ratio"].update(hi=1.2), "books do not balance"),
    ("zone", lambda d: d["verdicts"]["Q1"].update(clear=False), "Heatwaves take"),
    ("zone", lambda d: d["main"]["interaction"].update(lo=0.02), "spoils the gift"),
    ("stress", lambda d: d["q3"]["confirmatory"]["H2a"].update(passes=False), "Cyclones give back"),
    ("zone", lambda d: d["halves"]["2020–2026"]["cells"].update(lo=-0.01), "Cyclones give back"),
    ("zone", lambda d: d["cell_by_cell"]["level"]["ratio"].update(hi=1.1), "books do not balance"),
    ("zone", lambda d: d["main"]["Q4"]["reach"]["times"].update(estimate=1.2), "books do not balance"),
    ("bloom", lambda d: d["t1"].update(verdict="weaker bloom over heatwaves"), "spoils the gift"),
    ("forecast", lambda d: d["h2"]["gates"].update(F2=True), "see it coming"),
    ("history", lambda d: d["sea"]["blocks"][-1]["times"].update(lo=0.9), "gap in reach"),
    ("gate", lambda d: d["groups"]["peuk"].update(moana_verdict="inconclusive"), "ruler"),
    ("live", lambda d: d["stand_in"]["h2"].update(passes=False), "see it coming"),
])
def test_a_result_that_no_longer_holds_stops_the_story(results_root, name, edit, words):
    _change(results_root, name, edit)
    with pytest.raises(story.StoryError, match=words):
        story.storyline(story.facts(results_root))


def test_the_five_questions_of_review_0_are_answered_from_the_result_files(results_root):
    N = story.facts(results_root)
    asked = {a.id: a for a in N["review0"]}
    assert list(asked) == ["RQ1", "RQ2", "RQ3", "RQ4", "RQ5"] and all(a.holds for a in asked.values())
    assert "0.51 [0.24, 0.64]" in asked["RQ1"].answer
    assert "57% below" in asked["RQ2"].answer and "74% with" in asked["RQ2"].answer
    assert all(x in asked["RQ3"].answer for x in ("41% below", "31%", "2%"))               # months never seen, not places
    assert "97% of the values" in asked["RQ4"].answer and "0.02 SD" in asked["RQ4"].answer  # the median gap over the index's SD
    assert "north-east monsoon" in asked["RQ5"].answer and "r −0.55" in asked["RQ5"].answer and "r −0.45" in asked["RQ5"].answer
    text = "\n".join(story.storyline(N))
    assert all(f"| **{a.id}.** {a.question} |" in text for a in asked.values())
    assert "165 of the 180 ship stations" in text and "29% [9–66%] back in the Bay" in text


@pytest.mark.parametrize(("name", "edit", "question"), [
    ("sensors", lambda t: t.replace(",99,", ",40,").replace(",95,", ",40,"), "RQ4"),
    ("routes", lambda t: t.replace("peuk,temporal,A,0.41", "peuk,temporal,A,0.2"), "RQ3"),
    ("bands", lambda t: t.replace("LightGBM,0.57", "LightGBM,0.2"), "RQ2"),
    ("seas", lambda t: t.replace('"lo": 0.19', '"lo": -0.19'), "RQ1"),
    ("indices", lambda t: t.replace("-0.55", "0.55"), "RQ5"),
])
def test_an_answer_that_no_longer_holds_stops_the_story(results_root, name, edit, question):
    f = results_root / story.REVIEW0[name][0]
    changed = edit(f.read_text())
    assert changed != f.read_text()
    f.write_text(changed)
    with pytest.raises(story.StoryError, match=f"questions of Review 0: {question}"):
        story.storyline(story.facts(results_root))


def test_the_ruler_is_judged_from_the_result_files(results_root):
    N = story.facts(results_root)
    said = {c.report: c.answer for c in reversed(N["ruler"])}                             # two answers share a report: the first one counts
    text = "\n".join(story.storyline(N))
    assert "## How good is the ruler?" in text and all(f"[{c.answer}]({c.report})" in text for c in N["ruler"])
    assert "87% [86–88%]" in said["reports/confusion_matrices.md"] and "79%" in said["reports/confusion_matrices.md"]
    assert "2015–2019, no (ρ −0.05 [−0.30, 0.20], 70 stations)" in said["reports/ship_checks_new.md"]
    assert said["reports/other_seas.md"].startswith("Yes, against PACE: 75%")
    assert "(MODIS-Aqua) lowers the error by 2.0%" in said["reports/new_inputs.md"]        # NOAA-20 is information, not a candidate
    assert "Of 2 alternatives the best is 1.0% better" in said["reports/model_settings.md"]
    assert "Newer counts do not support it" in text and "already calls not hospitable" in text
    assert "does rank counts from a voyage through the Pacific, 2016–2018 (75 stations; ρ 0.80 [0.60, 0.90]), no better than plain chlorophyll, and counts from " \
           "6 cruises in the South China Sea, 2006–2012 (300 stations; ρ 0.45 [0.35, 0.55] within a cruise), better than plain chlorophyll, except in water deeper than 200 m." in text
    assert "better than plain chlorophyll (ρ 0.36 [0.26, 0.46]), except in water deeper than 200 m." in text
    assert "colour rule does no better than plain chlorophyll in the Pacific (ρ 0.80 and 0.81) and better in the South China Sea (0.45 and 0.36), except " \
           "in water deeper than 200 m." in text
    assert "**The newer counts are mixed.**" in text and "Yes, against cells counted on a voyage through the Pacific" in text


def test_the_ruler_turns_with_its_results(results_root):
    def change(file, edit):
        p = results_root / file
        d = json.loads(p.read_text())
        edit(d)
        p.write_text(json.dumps(d))
    change(story.FILES["ships"][0], lambda d: d["record"]["rows"][0].update(verdict="consistent", rho=0.5, lo=0.3, hi=0.7))
    change(story.FILES["ships"][0], lambda d: d["tara"]["groups"]["peuk"]["all"]["difference"].update(diff=0.2, diff_lo=0.1, diff_hi=0.3))
    change(story.RULER["elsewhere"][0], lambda d: d["scores"]["as it is"]["South China Sea"].update(carries_over=False))
    change(story.RULER["inputs"][0], lambda d: (d.update(chosen="aqua"), d["candidates"]["aqua"].update(passes=True)))
    change(story.RULER["settings"][0], lambda d: d["ranking"].update({"255 leaves": 1.02}))
    N = story.facts(results_root)
    text = "\n".join(story.storyline(N))
    assert "It also ranks the newer counts" in text and "do not support it" not in text and "already calls not hospitable" not in text
    assert "Not by our rule:" in text and "Yes: with MODIS-Aqua" in text and "None of 2 alternatives is better" in text
    assert "**The newer counts agree.**" in text and "ρ 0.80 [0.60, 0.90]), better than plain chlorophyll, and" in text


def test_the_second_record_is_told_only_when_it_exists(results_root):
    from picopast.review1 import evidence

    assert story.facts(results_root)["second"] is None and len(evidence.facts(results_root)["counted"]) == 17
    change = {q: {"reading": "as expected"} for q in ("Q1", "Q2", "Q3", "Q4")}
    q4 = {"estimate": 0.17, "lo": 0.06, "hi": 0.3, "p": 0.001, "readable": True}
    f = results_root / story.SECOND
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"chosen": "aqua", "tests": {k: {"verdicts": change, "Q4": q4} for k in ("present", "second")}}))
    p = results_root / story.RULER["inputs"][0]
    d = json.loads(p.read_text())
    d.update(chosen="aqua")
    p.write_text(json.dumps(d))
    assert "say the same: 17% [6–30%] given back." in "\n".join(story.storyline(story.facts(results_root)))
    rows = {r["label"]: r["ratio"] for r in evidence.facts(results_root)["counted"]}
    assert len(rows) == 18 and rows["Record made with more satellites"]["estimate"] == 0.17
    from picopast.review1.article import _second
    said = _second(story.facts(results_root))
    assert "adds MODIS-Aqua" in said and "2% lower on new places" in said and "same answer on it, with 17% [6–30%] given back" in said
    assert _second({"second": None}) == ""
    f.write_text(json.dumps({"chosen": None}))                                             # no steady record: nothing to tell here
    assert story.second(results_root) is None


def test_the_checks_in_other_waters_are_told_as_they_came_out(results_root):
    ships = json.loads((results_root / story.FILES["ships"][0]).read_text())
    N = {"ship_new_holds": False, **story.other_waters(ships)}
    assert story.newer_in_short(N) == ("Counts from the Pacific and the South China Sea support its colour rule, but plain chlorophyll does about as well in the "
                                       "Pacific and the deep South China Sea. Newer counts in the eastern Indian Ocean do not support the index.")
    ahead = N | {"pacific_adds": True, "south_deep_adds": True}
    assert "support its colour rule, and it does better than plain chlorophyll. Newer" in story.newer_in_short(ahead)
    assert "200 m" not in story.other_counts(ahead) + story.against_chlorophyll(ahead)
    ships["tara"]["groups"]["peuk"]["verdict"] = "not consistent"
    N |= story.other_waters(ships)
    assert "It does not rank counts from a voyage through the Pacific" in story.other_counts(N) and "Counts from the South China Sea support" in story.newer_in_short(N)
    ships["south"]["groups"]["peuk"]["verdict"] = "inconclusive"
    N |= story.other_waters(ships)
    assert story.other_counts(N).startswith("The colour rule behind it does not rank") and story.newer_in_short(N) == "Newer counts do not support it."
    for key, place in (("tara", "the Pacific"), ("south", "the South China Sea")):
        with pytest.raises(story.StoryError, match=f"{place} is missing .*ship-checks --fetch"):
            story.other_waters(ships | {key: None})


def test_the_story_looks_ahead_and_reports_the_scores(results_root):
    text = "\n".join(story.storyline(story.facts(results_root)))
    assert "the forecast for 1 to 8 January 2027 was written down on 28 December 2026, before those days began" in text and "been scored" not in text
    assert "89% [88, 90]; 87% [86, 88]" in text and "85%, 84%; 81%" in text and "switched off on 2 November 2026" in text

    def seen(d):
        for r, right in zip(d["issues"], (0.1, 0.9)):                               # the first one had begun: it does not count
            r["score"] = {"cells": 100, "p": {"right": right}, "season": {"right": 0.8}}
    _change(results_root, "live", seen)
    assert "So far one such forecast has been scored: 90% right, the season alone 80%." in story.ahead(story.facts(results_root))
    _change(results_root, "live", lambda d: d.update(issues=d["issues"][:1]))
    N = story.facts(results_root)
    assert story.ahead(N) == "" and "None" not in "\n".join(story.storyline(N))


def test_missing_results_name_the_command_to_run(results_root):
    assert story.available(results_root)
    (results_root / story.FILES["forecast"][0]).unlink()
    assert not story.available(results_root)
    with pytest.raises(story.StoryError, match="picopast habitat-forecast"):
        story.facts(results_root)


def test_a_missing_answer_to_review_0_names_its_command(results_root):
    (results_root / story.REVIEW0["spectrum"][0]).unlink()
    with pytest.raises(story.StoryError, match="picopast route-b"):
        story.facts(results_root)


def test_only_the_marked_block_of_the_readme_changes(results_root, tmp_path, monkeypatch):
    monkeypatch.setattr(story, "README", tmp_path / "README.md")
    monkeypatch.setattr(story, "STORYLINE", tmp_path / "storyline.md")
    story.README.write_text(f"# Top\n\n{story.MARK[0]}\nold words\n{story.MARK[1]}\n\nBottom\n")
    story.main(results_root)
    first = story.README.read_text()
    assert first.startswith("# Top\n\n<!-- story:start") and first.endswith("<!-- story:end -->\n\nBottom\n")
    assert "old words" not in first and "7. **We can see it coming" in first
    story.main(results_root)
    assert story.README.read_text() == first                         # writing twice changes nothing
    story.README.write_text("no markers here")
    with pytest.raises(story.StoryError, match="markers"):
        story.main(results_root)


def test_percent_change_from_logs():
    up = {"estimate": 0.0, "lo": -0.6931472, "hi": 0.6931472}
    assert story._percent(up) == ("0%", "[−50%, +100%]")
    assert story._percent({"estimate": -0.6931472, "lo": -1.3862944, "hi": 0.0}, down=True) == ("50%", "[0–75%]")


def test_headline_rows_for_hospitable_water(results_root, tmp_path):
    text = "\n".join(headline.habitat_lines(results_root / "habitat", results_root / "heatwave_end"))
    assert "| Q4 |" in text and "0.20 [0.10, 0.40]" in text and "+21.0 [+12.0, +27.0]" in text
    assert "| 1982–1996 |" in text and "| passes | fails |" in text and "| North Indian Ocean | 4.0 [3.3, 4.8] |" in text
    assert headline.habitat_lines(tmp_path / "none", tmp_path / "none") == []
