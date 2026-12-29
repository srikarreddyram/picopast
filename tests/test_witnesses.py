"""What other data say about the story: told where it exists, for and against, and silent where it does not."""

import copy
import json

import pytest

from picopast import habitat_report, story, witnesses

UP, DOWN = 0.30103, -0.30103                                                     # a doubling and a halving, in log10


def ci(e, lo, hi):
    return {"estimate": e, "lo": lo, "hi": hi, "p": 0.001}


def floats(agree=True, deep=0.02):
    said = "the floats agree" if agree else "cannot tell"
    return {"heatwaves": {"chl20": {**ci(-0.15, -0.2, -0.1), "floats": 77}, "chl100": ci(-0.04, -0.05, -0.02)},
            "cyclones": {"chl20": {**ci(0.28, 0.2, 0.4), "storms": 24}, "chl100": ci(0.08, deep, 0.13)},
            "reading": {k: {"reading": said, "holm_p": 0.001} for k in ("heatwaves", "cyclones")},
            "chance": {"heatwaves": {"interval": ci(DOWN, -0.4, -0.1)}, "cyclones": {"interval": ci(UP, 0.1, 0.5)}}}


def test_floats_say_when_part_of_it_can_be_pigment():
    """Light scatter by particles changes clearly less than chlorophyll, both times: said. In only one of the two, or not measured: silent."""
    r = floats()
    assert witnesses.floats(r)["scatter"] is None and "pigment" not in witnesses.tell({**dict.fromkeys(witnesses.FILES), "floats": witnesses.floats(r)})[0].answer
    r["heatwaves"]["bbp20"], r["cyclones"]["bbp20"] = ci(-0.04, -0.06, -0.01), ci(0.1, 0.05, 0.15)
    f = witnesses.floats(r)
    assert f["scatter"] == ["9% [2–13%]", "26% [12–41%]"]
    assert "falls by only 9% [2–13%], so part of it can be less pigment in each cell" in witnesses.tell({**dict.fromkeys(witnesses.FILES), "floats": f})[0].answer
    r["same_profiles"] = {"heatwaves": {"chl20": ci(-0.05, -0.1, 0.0), "bbp20": ci(-0.04, -0.06, -0.01)}, "cyclones": {"chl20": r["cyclones"]["chl20"], "bbp20": r["cyclones"]["bbp20"]}}
    assert witnesses.floats(r)["scatter"] is None                                 # on the same profiles the two change alike: other floats made the difference
    r["same_profiles"]["heatwaves"]["chl20"] = ci(-0.2, -0.3, -0.1)
    assert witnesses.floats(r)["scatter"] == f["scatter"]
    r["cyclones"]["bbp20"] = ci(0.25, 0.1, 0.4)
    assert witnesses.floats(r)["scatter"] is None


def others(holds=True):
    def check(reading, ours, *theirs):
        return {"n": 50, "ours": ci(ours, 0, 1), "GREEN": ci(theirs[0], 0, 1), "PICO": ci(theirs[1], 0, 1), "reading": reading}
    return {"groups": {"checks": {"Our two seas, 2015–2019 (four cruises)": check("worse", -0.06, 0.27, 0.36), "Arabian Sea, 2021 (SK374)": {"n": 4},
                                  "Our two seas, 2000–2005 (own week)": check("no clear difference", 0.47, 0.29, 0.44),
                                  "South China Sea, 2006–2012": check("better", 0.44, 0.3, 0.24), "Tara Pacific, 2016–2018": check("no clear difference", 0.8, 0.76, 0.48)}},
            "heatwaves": {"matrices": [{"score": {"right": ci(0.87, 0.85, 0.89)}}], "holds": holds,
                          "tests": {"Q1": ci(-0.153, -0.172, -0.124), "Q2": ci(0.183, 0.118, 0.24), "Q4": {"ratio": ci(0.11, 0.04, 0.23)}}}}


def wrong(stands=True):
    def one(e, lowest, highest):
        return {"mean": 0.008, "sd": 0.018, "lowest": lowest, "highest": highest, "years": 14, "stands": stands, "wider": True,
                "interval": ci(e, e - 0.036, e + 0.036), "own": ci(e, e - 0.02, e + 0.03)}
    return {"reading": {"Q1": one(-0.151, -0.032, 0.027), "same_year_Q1": one(-0.144, -0.012, 0.024)}}


def early(fit=True, q1="holds", q2="holds", readable=True, borne=True):
    reach = {"heatwave": ci(0.05, 0.03, 0.08), "cyclone": ci(0.03, 0.02, 0.04)}
    return {"fit": fit, "control": {"Q4": {**ci(0.14, 0.06, 0.28), "readable": True}}, "reading": {"Q1": {"reading": q1}, "Q2": {"reading": q2}, "Q3": {"reading": "not enough data"}, "Q4": {"reading": "read"}},
            "early": {"Q1": ci(-0.12, -0.16, -0.08), "Q2": ci(0.14, 0.05, 0.22), "counts": {"C": {"storms": 41}, "B": {"storms": 6}},
                      "Q4": {**ci(0.42, 0.2, 0.9), "readable": readable, "reach": reach}},
            "prediction": {"expected": 0.4, "borne_out": borne if readable else None}}


def put(root, **files):
    for k, x in files.items():
        p = root / witnesses.FILES[k][0]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(x))


def test_the_story_is_told_without_them(results_root):
    N = story.facts(results_root)
    assert all(v is None for v in N["witnesses"].values()) and witnesses.tell(N["witnesses"]) == []
    text = "\n".join(story.storyline(N)) + "\n".join(story.readme_block(N))
    assert "Floats" not in text and "What do other data say" not in text and "Other data agree" not in text and "**No phytoplankton before 2012.**" in text


def test_each_of_them_is_told_where_it_belongs(results_root):
    put(results_root, floats=floats(), others=others(), wrong=wrong(), early=early())
    N = story.facts(results_root)
    text = "\n".join(story.storyline(N))
    assert "Floats in the water see it too: 50% [21–60%] less chlorophyll" in text
    assert "Floats in the water see it too: 100% [26–216%] more chlorophyll near the surface, and 20% [5–35%] more over the upper 100 m, so it is not only stirred up." in text
    assert text.count("reports/floats.md") == 4 and "What do other data say?" in text
    assert "the loss is −15.3 [−17.2, −12.4] points, and cyclones give back 11% [4–23%]" in text
    assert "With the dates of 14 wrong years the change is between −3.2 and +2.7 points" in text
    assert "| −15.1 [−18.7, −11.5] | post-hoc check |" in text
    assert "Yes. In 1997–2011 heatwave water has −12.0 [−16.0, −8.0] points and a cyclone adds +14.0 [+5.0, +22.0]" in text
    assert "Cyclones gave back 42% [20–90%] then. We had expected about 40%, because heatwaves were rarer: that prediction came true." in text
    assert "No phytoplankton before 2012" not in text and "is uncertain (42% [20–90%]), and only 6 storms met heatwave water then." in text
    assert story.look_back(N) == ("A longer satellite record goes back to 1997. On it, cyclones gave back 42% [20–90%] in 1997–2011 and 14% [6–28%] in 2012–2026. "
                                  "Before 1997 we know the reach, not the balance.")
    assert "The balance moved with it." in text and "| 42% [20–90%] | pre-registered; predicted about 40%: borne out |" in text
    assert "Ours ranks the counts better in the South China Sea (ρ +0.44 against +0.30 and +0.24); theirs rank them better in the east of our own seas in 2015–2019" in text
    assert "no clear difference in our own seas in 2000–2005 (ρ +0.47 against +0.29 and +0.44) and the Pacific" in text
    short = "\n".join(story.readme_block(N))
    assert "**Other data agree:** floats in the water" in short and "and the years 1997–2011." in short and "Not clearly in" not in short


def test_a_witness_against_the_story_is_told_as_such(results_root):
    put(results_root, floats=floats(agree=False, deep=-0.01), others=others(holds=False), wrong=wrong(stands=False), early=early(q2="cannot tell", readable=False))
    N = story.facts(results_root)
    text = "\n".join(story.storyline(N))
    assert text.count("Floats that measure chlorophyll in the water do not show this clearly.") == 2 and "see it too" not in text
    assert "it may only be stirred up" in text and "does not agree; interval post-hoc" in text
    assert "[Yes. With NOAA's own heatwave maps" in text and "[Yes, so the step is not safe. With the dates" in text
    assert "In part. In 1997–2011 the longer satellite record shows the same for heatwaves" in text and "nothing clear for cyclones" in text
    assert "The balance of those years cannot be read." in text and "| cannot be read | pre-registered |" in text and "The balance moved with it" not in text
    assert "Its balance for 1997–2011 cannot be read, and only 6 storms" in text and story.look_back(N).startswith("We have no phytoplankton record before 2012 that can be read")
    short = witnesses.in_short(N["witnesses"])
    assert short == "**Not clearly in:** floats in heatwave water, floats after a cyclone, NOAA's own heatwave maps and the years 1997–2011."


def test_an_early_record_that_fails_its_control_says_nothing_about_the_years_before(results_root):
    put(results_root, early=early(fit=False))
    N = story.facts(results_root)
    text = "\n".join(story.storyline(N))
    assert "We cannot say. The longer satellite record does not show both steps even in the years we know" in text
    assert "**The years before 2012 cannot be tested.**" in text and "Q1 in 1997–2011" not in text and "1997" not in witnesses.in_short(N["witnesses"])


def test_the_page_shows_the_wrong_years(tmp_path):
    assert habitat_report.wrong_dates(tmp_path / "none.json") == []
    f = tmp_path / "wrong_years.json"
    f.write_text(json.dumps(wrong()))
    said = habitat_report.wrong_dates(f)[0]
    assert "+0.8 [−3.2, +2.7] points" in said and "**it stands**" in said and "The wider one is −15.1 [−18.7, −11.5]" in said
    other = copy.deepcopy(wrong(stands=False))
    other["reading"]["Q1"]["wider"] = False
    f.write_text(json.dumps(other))
    said = habitat_report.wrong_dates(f)[0]
    assert "read Q1 with care" in said and "The wider one" not in said


@pytest.mark.parametrize(("x", "said"), [(["a"], "a"), (["a", "b"], "a and b"), (["a", "b", "c"], "a, b and c")])
def test_lists_read_as_a_sentence(x, said):
    assert witnesses._and(x) == said
