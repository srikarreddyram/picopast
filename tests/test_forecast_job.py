"""The background job of the live series: it waits, it checks, it adds five files to GitHub and nothing else, and it knows when to stop."""

import importlib.util
import json
import subprocess
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

spec = importlib.util.spec_from_file_location("forecast_job", Path(__file__).parent.parent / "scripts" / "forecast_job.py")
J = importlib.util.module_from_spec(spec)
spec.loader.exec_module(J)

NEW_YEAR = date(2027, 1, 2)
SEEN = f"{J.FORECASTS}/seen.nc"


def run(at, *args):
    return subprocess.run(["git", "-C", str(at), *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A stand-in for GitHub, the job's copy, a colleague's copy, and a satellite whose newest file ends on ``made["until"]``."""
    hub, copy, desk = tmp_path / "hub.git", tmp_path / "job" / "project", tmp_path / "colleague"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(hub)], check=True)
    subprocess.run(["git", "clone", "-q", str(hub), str(desk)], check=True, capture_output=True)
    for f in (*(f for f in J.WITH_IT if f != SEEN), "docs/slides.txt"):
        (desk / f).parent.mkdir(parents=True, exist_ok=True)
        (desk / f).write_text(json.dumps({"issues": []}) if f == J.SCORES else "old")
    run(desk, "config", "user.name", "Tester")
    run(desk, "config", "user.email", "tester@example.org")
    run(desk, "checkout", "-q", "-B", "main")
    run(desk, "add", ".")
    run(desk, "commit", "-q", "-m", "start")
    run(desk, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", str(hub), str(copy)], check=True)
    run(copy, "config", "user.name", "Tester")
    run(copy, "config", "user.email", "tester@example.org")
    made = {"chance": 0.4, "until": date(2026, 12, 31), "days": None, "calls": 0}

    def compute(at, fetch=True):
        """What ``forecast-now`` does: a new forecast if there is new data, and the list of all of them with the scores there are."""
        made["calls"] += 1
        until, folder = made["until"], at / J.FORECASTS
        if until <= J.LAST_DATA and not (at / J.name_of(until)).exists():
            start, end = zip(*(made["days"] or J.after(until)))
            xr.Dataset({"chance": (("lead", "lat", "lon"), np.full((2, 100, 200), made["chance"], np.float32))},
                       coords={"start": ("lead", np.array(start, "datetime64[ns]")), "end": ("lead", np.array(end, "datetime64[ns]"))},
                       attrs={"data_until": str(until)}).to_netcdf(at / J.name_of(until))
        rows = [{"file": f.name, "end": b, "score": {} if b <= str(until) else None} for f in sorted(folder.glob("forecast_from_*.nc"))
                for _, b in J.after(date.fromisoformat(f.stem[-10:]))]
        (at / J.SCORES).write_text(json.dumps({"issues": rows, "until": str(until)}))
        for f in J.WITH_IT[1:]:
            if f != SEEN or any(r["score"] is not None for r in rows):                                       # no day seen, no map of it
                (at / f).write_text(f"new, data up to {until}")
        (at / "docs/slides.txt").write_text("must not be published")
    monkeypatch.setattr(J, "compute", compute)
    return hub, copy, desk, made


def test_it_waits_for_january_and_for_nasa(world):
    hub, copy, _, made = world
    before = run(hub, "rev-parse", "main")
    assert J.work(copy, date(2026, 12, 31)) == ("waiting: NASA's file is due on 1 January", False, False) and made["calls"] == 0
    made["until"] = date(2026, 12, 26)
    J.compute(copy)                                                                                         # the first forecast is there already
    said, news, over = J.work(copy, NEW_YEAR)
    assert (said, news, over) == ("NASA's file up to 2026-12-31 is not out yet", False, False) and run(hub, "rev-parse", "main") == before


def test_it_adds_its_files_on_top_of_what_others_pushed(world):
    hub, copy, desk, made = world
    (desk / "docs/slides.txt").write_text("typed by the team")
    run(desk, "commit", "-q", "-am", "slides")
    run(desk, "push", "-q", "origin", "main")
    said, news, over = J.work(copy, NEW_YEAR)
    assert said.startswith("published: the forecast for 9 to 16 January 2027, commit ") and news and not over
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == {J.name_of(date(2026, 12, 31)), *J.WITH_IT} - {SEEN}
    assert run(hub, "show", "main:docs/slides.txt") == "typed by the team" and run(hub, "show", "main:docs/reports/forecast_now.md").startswith("new")
    text = run(hub, "log", "-1", "--format=%B", "main")
    assert text.startswith("Live forecast for 9 to 16 January 2027, written down before") and "up to 31 December 2026" in text and "Co-Authored-By: Claude" in text
    assert "It also covers 1 to 8 January 2027, which had begun." in text
    calls = made["calls"]
    said, news, over = J.work(copy, date(2027, 1, 8))                                                       # never twice, and nothing is computed for it
    assert said == "nothing to do: the forecast from 2026-12-31 is on GitHub, the next one is due from 9 January on" and not news and made["calls"] == calls
    assert not (copy.parent / "publish").exists()
    made["until"] = date(2027, 1, 8)
    said, news, _ = J.work(copy, date(2027, 1, 10))
    assert said.startswith("published: the forecast for 17 to 24 January 2027") and len(J.on_github(copy)) == 2
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == {J.name_of(date(2027, 1, 8)), *J.WITH_IT}       # with the map of the first days


def test_a_forecast_that_looks_wrong_is_not_published(world):
    hub, copy, _, made = world
    before = run(hub, "rev-parse", "main")
    for change, word in (({"chance": 1.5}, "outside 0 to 1"), ({"chance": np.nan}, "only 0 cells"), ({"days": J.after(date(2026, 12, 26))}, "it is for")):
        made.update({"chance": 0.4, "days": None} | change)
        with pytest.raises(RuntimeError, match=word):
            J.work(copy, NEW_YEAR)
        assert not (copy / J.name_of(date(2026, 12, 31))).exists()                                          # the next run makes it again
    assert run(hub, "rev-parse", "main") == before


def test_a_period_that_was_missed_is_not_made_up(world):
    """The first forecast was made but never reached GitHub, and the Mac was off for a period: only the newest one is published, and the list
    of forecasts holds nothing that is not on GitHub."""
    hub, copy, desk, made = world
    J.compute(copy)
    assert (copy / J.name_of(date(2026, 12, 31))).exists()
    made["until"] = date(2027, 1, 16)
    assert J.work(copy, date(2027, 1, 17))[0].startswith("published: the forecast for 25 January to 1 February 2027")
    assert J.on_github(copy) == {J.name_of(date(2027, 1, 16))}
    assert [r["file"] for r in json.loads(run(hub, "show", f"main:{J.SCORES}"))["issues"]] == ["forecast_from_2027-01-16.nc"] * 2
    # one that somebody else put there counts as it is
    run(desk, "pull", "-q", "origin", "main")
    (desk / J.name_of(date(2027, 1, 24))).write_text("theirs")
    run(desk, "add", ".")
    run(desk, "commit", "-q", "-m", "by hand")
    run(desk, "push", "-q", "origin", "main")
    made["until"] = date(2027, 1, 24)
    assert J.work(copy, date(2027, 1, 26))[0].startswith("nothing to do")


def test_after_the_last_forecast_it_scores_and_then_stops(world):
    hub, copy, _, made = world
    made["until"] = J.LAST_DATA
    assert J.work(copy, J.LAST_DATA + timedelta(days=2))[0].startswith("published: the forecast for 2 to 9 June 2027")
    said, news, over = J.work(copy, date(2027, 6, 2))
    assert said == "NASA's file up to 2027-06-01 is not out yet; 0 of 1 parts are scored" and not news and not over
    made["until"] = date(2027, 6, 1)
    said, news, over = J.work(copy, date(2027, 6, 3))
    assert said.startswith("scores renewed, commit") and said.endswith("1 of 2 parts are scored, the next file is due from 10 June on") and news and not over
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == set(J.WITH_IT)          # no new forecast
    calls = made["calls"]
    assert J.work(copy, date(2027, 6, 5))[1:] == (False, False) and made["calls"] == calls                    # nothing is computed in between
    made["until"] = date(2027, 6, 9)
    said, news, over = J.work(copy, date(2027, 6, 11))
    assert said.endswith("the series is complete: all 2 parts are scored") and news and over
    assert J.work(copy, date(2027, 6, 12)) == ("the series is complete: all 2 parts are scored", True, True)
    assert J.work(copy, J.GIVE_UP + timedelta(days=1)) == ("the series is over", True, True)


def test_a_rehearsal_changes_nothing_on_github(world):
    hub, copy, desk, _ = world
    (desk / "docs/slides.txt").write_text("pushed since the job was installed")
    run(desk, "commit", "-q", "-am", "slides")
    run(desk, "push", "-q", "origin", "main")
    before = run(hub, "rev-parse", "main")
    assert J.rehearse(copy).startswith("rehearsed: 0 forecasts on GitHub") and run(hub, "rev-parse", "main") == before
    assert not (copy.parent / "publish").exists()


@pytest.fixture
def network(world, monkeypatch):
    """The rule of Part C8 is in force: the network's step writes a forecast beside the published one, unless it is told to fail."""
    hub, copy, desk, made = world
    (copy / J.IN_FORCE).parent.mkdir(parents=True)
    (copy / J.IN_FORCE).write_text("{}")
    way = {"chance": 0.6, "error": None, "calls": 0}

    def compute(at):
        way["calls"] += 1
        if way["error"]:
            raise way["error"]
        new = at / J.BESIDE / Path(J.name_of(made["until"])).name
        new.parent.mkdir(parents=True, exist_ok=True)
        if not new.exists():
            start, end = zip(*J.after(made["until"]))
            xr.Dataset({"chance": (("lead", "lat", "lon"), np.full((2, 100, 200), way["chance"], np.float32))},
                       coords={"start": ("lead", np.array(start, "datetime64[ns]")), "end": ("lead", np.array(end, "datetime64[ns]"))},
                       attrs={"data_until": str(made["until"])}).to_netcdf(new)
        for f in J.BESIDE_IT:
            (at / f).parent.mkdir(parents=True, exist_ok=True)
            (at / f).write_text(f"the network, {made['until']}, look {way['calls']}")
    monkeypatch.setattr(J, "compute_beside", compute)
    return way


FIRST, BY_IT = date(2026, 12, 31), f"{J.BESIDE}/forecast_from_2026-12-31.nc"


def test_the_network_follows_in_a_commit_of_its_own(world, network):
    hub, copy, _, made = world
    assert J.beside(copy, NEW_YEAR, False) is None and network["calls"] == 0                                 # the published forecast comes first
    published = J.work(copy, NEW_YEAR)
    said = J.beside(copy, NEW_YEAR, published[1])
    assert said.startswith("the network forecasts the same days, commit ")
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == {BY_IT, *J.BESIDE_IT}
    assert set(run(hub, "show", "--name-only", "--format=", "main~1").splitlines()) == {J.name_of(FIRST), *J.WITH_IT} - {SEEN}
    text = run(hub, "log", "-1", "--format=%B", "main")
    assert "up to 31 December 2026" in text and "Part C8" in text and "Co-Authored-By: Claude" in text
    assert J.beside(copy, date(2027, 1, 5), J.work(copy, date(2027, 1, 5))[1]) is None and network["calls"] == 1      # never twice
    assert J.on_github(copy) == {J.name_of(FIRST)} and J.on_github(copy, J.BESIDE) == {BY_IT}                          # the two are never mixed up
    made["until"] = date(2027, 1, 8)
    assert J.beside(copy, date(2027, 1, 10), J.work(copy, date(2027, 1, 10))[1]).startswith("the network forecasts") and len(J.on_github(copy, J.BESIDE)) == 2


def test_without_the_rule_in_force_the_network_does_nothing(world, network):
    hub, copy, _, _ = world
    (copy / J.IN_FORCE).unlink()
    J.work(copy, NEW_YEAR)
    assert J.beside(copy, NEW_YEAR, True) is None and J.beside(copy, NEW_YEAR, True, really=False) is None and network["calls"] == 0


@pytest.mark.parametrize(("way", "word"), [({"error": RuntimeError("no PyTorch")}, "no PyTorch"), ({"error": subprocess.TimeoutExpired("python", 900)}, "TimeoutExpired"),
                                           ({"chance": 1.5}, "outside 0 to 1"), ({"chance": np.nan}, "only 0 cells")])
def test_a_failing_network_never_touches_the_published_forecast_and_is_tried_again(world, network, way, word):
    hub, copy, _, _ = world
    network.update(way)
    news = J.work(copy, NEW_YEAR)[1]
    before = run(hub, "rev-parse", "main")
    said = J.beside(copy, NEW_YEAR, news)
    assert said.startswith("the network's step did not finish; the published forecast is not affected") and word in said
    assert run(hub, "rev-parse", "main") == before and J.on_github(copy) == {J.name_of(FIRST)} and not J.on_github(copy, J.BESIDE)
    network.update({"chance": 0.6, "error": None})                                                             # the next look, hours later
    said, news, _ = J.work(copy, date(2027, 1, 3))
    assert said.startswith("nothing to do") and J.beside(copy, date(2027, 1, 3), news).startswith("the network forecasts the same days")
    assert J.on_github(copy, J.BESIDE) == {BY_IT}


def test_a_network_forecast_that_never_got_out_is_put_aside(world, network):
    """Made while the line was down and never pushed: when the next period is over, it is too late for it."""
    _, copy, _, made = world
    J.work(copy, NEW_YEAR)
    J.compute_beside(copy)
    made["until"] = date(2027, 1, 8)
    assert J.beside(copy, date(2027, 1, 10), J.work(copy, date(2027, 1, 10))[1]).startswith("the network forecasts")
    assert J.on_github(copy, J.BESIDE) == {f"{J.BESIDE}/forecast_from_2027-01-08.nc"} and (copy / BY_IT).with_suffix(".late").exists()


def test_after_the_last_forecast_the_scores_of_the_network_are_renewed_too(world, network):
    hub, copy, _, made = world
    made["until"], day = J.LAST_DATA, J.LAST_DATA + timedelta(days=2)
    assert J.beside(copy, day, J.work(copy, day)[1]).startswith("the network forecasts")
    made["until"], day = date(2027, 6, 1), date(2027, 6, 3)
    assert J.beside(copy, day, J.work(copy, day)[1]).startswith("the scores of the network are renewed")
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == set(J.BESIDE_IT)


def test_the_rehearsal_of_the_network_changes_nothing_on_github(world, network):
    hub, copy, _, made = world
    made["until"] = J.periods()[J.newest(date.today())][1]
    before = run(hub, "rev-parse", "main")
    assert J.beside(copy, date.today(), True, really=False) == "the network's step runs, and its files could be pushed" and run(hub, "rev-parse", "main") == before


def test_the_log_keeps_what_happened_and_the_last_look_everything(world, monkeypatch, capsys):
    _, copy, _, _ = world
    class Day(date):
        @classmethod
        def today(cls):
            return cls(2027, 1, 2)
    said = []
    monkeypatch.setattr(J, "date", Day)
    monkeypatch.setattr(J, "tell", said.append)
    monkeypatch.setattr(J.sys, "argv", ["forecast_job.py", "--project", str(copy)])
    assert J.main() == 0 and "published" in capsys.readouterr().out and said == ["Published: the forecast for 9 to 16 January 2027"]
    assert J.main() == 0 and capsys.readouterr().out == "" and "nothing to do" in (copy.parent / "last_look.txt").read_text() and len(said) == 1


def test_the_log_tells_of_the_network_after_the_published_forecast(world, network, monkeypatch, capsys):
    hub, copy, _, _ = world
    class Day(date):
        @classmethod
        def today(cls):
            return cls(2027, 1, 2)
    monkeypatch.setattr(J, "date", Day)
    monkeypatch.setattr(J, "tell", lambda text: None)
    monkeypatch.setattr(J.sys, "argv", ["forecast_job.py", "--project", str(copy)])
    network["error"] = RuntimeError("out of memory")
    assert J.main() == 0
    first, second = capsys.readouterr().out.splitlines()
    assert "published: the forecast for 9 to 16 January 2027" in first and "did not finish; the published forecast is not affected: RuntimeError: out of memory" in second
    assert len((copy.parent / "last_look.txt").read_text().splitlines()) == 2
    monkeypatch.setattr(J, "work", lambda *a: 1 / 0)                                                            # if the look itself fails, the network waits as well
    calls = network["calls"]
    assert J.main() == 0 and network["calls"] == calls and "not done, will try again" in capsys.readouterr().out


def test_the_days_follow_the_calendar_and_the_rules_of_the_study():
    from picopast import forecast_now as N
    from picopast import habitat as H

    starts, ends = H.calendar(first="2026-01-01", last="2027-12-31")
    assert [(str(a.date()), str(b.date())) for a, b in zip(starts, ends)] == [(str(a), str(b)) for a, b in J.periods()]
    assert str(J.LAST_DATA) == N.LAST_ISSUE and J.after(date(2026, 12, 26))[1][0] == N.SERIES[0] and J.after(J.LAST_DATA)[1][1] == N.SERIES[1]
    made = [e for _, e in J.periods() if J.FIRST_DATA <= e <= J.LAST_DATA]
    assert len(made) + 1 == len(H.calendar(*N.SERIES)[0]) == 20
    for day in (date(2027, 1, 1), date(2027, 3, 7), date(2027, 5, 25)):                                        # the second period has never begun yet
        assert date.fromisoformat(J.after(J.periods()[J.newest(day)][1])[1][0]) > day
