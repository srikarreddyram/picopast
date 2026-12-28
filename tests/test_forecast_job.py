"""The background job of 1 to 8 January 2027: it waits, it checks, and it adds four files to GitHub and nothing else."""

import importlib.util
import subprocess
from datetime import date
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

spec = importlib.util.spec_from_file_location("forecast_job", Path(__file__).parent.parent / "scripts" / "forecast_job.py")
J = importlib.util.module_from_spec(spec)
spec.loader.exec_module(J)

NAME = "results/forecasts/forecast_from_2026-12-31.nc"
NEW_YEAR = date(2027, 1, 2)


def run(at, *args):
    return subprocess.run(["git", "-C", str(at), *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A stand-in for GitHub, the job's copy, a colleague's copy, and a forecast that is ready to be made."""
    hub, copy, desk = tmp_path / "hub.git", tmp_path / "job" / "project", tmp_path / "colleague"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(hub)], check=True)
    subprocess.run(["git", "clone", "-q", str(hub), str(desk)], check=True, capture_output=True)
    for f in (*J.WITH_IT, "docs/slides.txt"):
        (desk / f).parent.mkdir(parents=True, exist_ok=True)
        (desk / f).write_text("old")
    for at in (desk,):
        run(at, "config", "user.name", "Tester")
        run(at, "config", "user.email", "tester@example.org")
    run(desk, "checkout", "-q", "-B", "main")
    run(desk, "add", ".")
    run(desk, "commit", "-q", "-m", "start")
    run(desk, "push", "-q", "origin", "main")
    subprocess.run(["git", "clone", "-q", str(hub), str(copy)], check=True)
    run(copy, "config", "user.name", "Tester")
    run(copy, "config", "user.email", "tester@example.org")
    made = {"chance": 0.4, "days": J.DAYS["2026-12-31"], "out": True}

    def compute(at, fetch=True):
        if not made["out"]:
            return
        (at / NAME).parent.mkdir(parents=True, exist_ok=True)
        start, end = zip(*made["days"])
        xr.Dataset({"chance": (("lead", "lat", "lon"), np.full((2, 100, 200), made["chance"], np.float32))},
                   coords={"start": ("lead", np.array(start, "datetime64[ns]")), "end": ("lead", np.array(end, "datetime64[ns]"))},
                   attrs={"data_until": "2026-12-31"}).to_netcdf(at / NAME)
        for f in J.WITH_IT:
            (at / f).write_text("new")
        (at / "docs/slides.txt").write_text("must not be published")
    monkeypatch.setattr(J, "compute", compute)
    return hub, copy, desk, made


def test_it_waits_for_january_and_for_nasa_and_stops_before_the_ninth(world):
    hub, copy, _, made = world
    before = run(hub, "rev-parse", "main")
    assert J.work(copy, "2026-12-31", date(2026, 12, 28)) == ("waiting: NASA's file is due on 1 January", False)
    made["out"] = False
    assert J.work(copy, "2026-12-31", NEW_YEAR) == ("NASA's file up to 2026-12-31 is not out yet", False)
    said, done = J.work(copy, "2026-12-31", date(2027, 1, 9))
    assert done and said.startswith("too late") and run(hub, "rev-parse", "main") == before


def test_it_adds_four_files_on_top_of_what_others_pushed(world):
    hub, copy, desk, _ = world
    (desk / "docs/slides.txt").write_text("typed by the team")
    run(desk, "commit", "-q", "-am", "slides")
    run(desk, "push", "-q", "origin", "main")
    said, done = J.work(copy, "2026-12-31", NEW_YEAR)
    assert done and said.startswith(f"published: {NAME}, commit ")
    assert set(run(hub, "show", "--name-only", "--format=", "main").splitlines()) == {NAME, *J.WITH_IT}
    assert run(hub, "show", "main:docs/slides.txt") == "typed by the team" and run(hub, "show", "main:docs/reports/forecast_now.md") == "new"
    text = run(hub, "log", "-1", "--format=%B", "main")
    assert text.startswith("The second live forecast") and "up to 31 December 2026" in text and "Co-Authored-By: Claude" in text
    assert J.work(copy, "2026-12-31", NEW_YEAR) == ("the forecast is on GitHub already", True)              # never twice
    assert not (copy.parent / "publish").exists()


def test_a_forecast_that_looks_wrong_is_not_published(world):
    hub, copy, _, made = world
    before = run(hub, "rev-parse", "main")
    for change, word in (({"chance": 1.5}, "outside 0 to 1"), ({"chance": np.nan}, "only 0 cells"), ({"days": J.DAYS["2026-12-26"]}, "it is for")):
        made.update({"chance": 0.4, "days": J.DAYS["2026-12-31"]} | change)
        with pytest.raises(RuntimeError, match=word):
            J.work(copy, "2026-12-31", NEW_YEAR)
        assert not (copy / NAME).exists()                                                                   # the next run makes it again
    assert run(hub, "rev-parse", "main") == before


def test_the_days_follow_the_calendar_of_the_study():
    from picopast import habitat as H

    starts, ends = H.calendar(last="2027-01-16")
    for until, days in J.DAYS.items():
        k = int(np.flatnonzero(ends == np.datetime64(until))[0])
        assert tuple((str(starts[k + h].date()), str(ends[k + h].date())) for h in (1, 2)) == days
