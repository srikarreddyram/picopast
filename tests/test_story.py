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
])
def test_a_result_that_no_longer_holds_stops_the_story(results_root, name, edit, words):
    _change(results_root, name, edit)
    with pytest.raises(story.StoryError, match=words):
        story.storyline(story.facts(results_root))


def test_missing_results_name_the_command_to_run(results_root):
    assert story.available(results_root)
    (results_root / story.FILES["forecast"][0]).unlink()
    assert not story.available(results_root)
    with pytest.raises(story.StoryError, match="picopast habitat-forecast"):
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
