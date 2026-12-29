"""Hospitable water in six oceans and the timeline of both extremes (addenda F and G of the paper's plan), on made-up oceans."""

import json

import numpy as np
import pytest

from picopast.two_extremes import balance as B
from picopast.two_extremes import run, stage, timeline, zones
from tests.test_two_extremes_run import InOrder, made_up  # noqa: F401


def test_hospitable_water_is_counted_in_km2(made_up, monkeypatch):  # noqa: F811
    """The step in the chance of hospitable water is the one that the same record shows when the heatwaves are taken out of it."""
    d = stage.load("South Indian")
    n, x, h, w = int(d["inner"]), np.array(d["chl"]) - 1.0, made_up["h"], d["area"]
    monkeypatch.setattr(run, "saved", lambda: {"South Indian": {"chl": {"widen": {"scale": 1.1}}}})
    got = zones.run(InOrder())
    r, a = got["South Indian"], got["all"]
    seen = np.isfinite(x[:, :n])
    level = np.median(x[:, :n][seen])
    assert np.log10(r["level"]) == pytest.approx(level, abs=2e-3) and 10 ** stage.load("South Indian")["levels"][1] == pytest.approx(r["richest quarter"]["level"])
    without = x + 0.05 * h + 0.02 * made_up["strong"]
    hit = seen & (h[:, :n] > 0)
    step = ((x > level)[:, :n][hit].astype(float) - (without > level)[:, :n][hit]).mean()
    assert step < -0.1 and r["beta"]["estimate"] == pytest.approx(step, abs=0.02)
    H, S, waters = run.exposures("South Indian")
    assert r["loss"]["estimate"] == pytest.approx(-r["beta"]["estimate"] * H.sum() / 28 / 365.25) and r["loss"]["estimate"] < 0.2 * waters
    assert r["usual"] == pytest.approx(0.5, abs=0.05) and r["waters_km2"] == pytest.approx(n * w[0])
    for k in ("share", "loss", "gain", "change", "1998-2011", "2012-2025"):                                     # one ocean "together" is that ocean itself
        mine, all_six = r[k], a[k]
        assert (mine["share"] if "share" in mine else mine)["estimate"] == pytest.approx((all_six["share"] if "share" in all_six else all_six)["estimate"])
    assert r["gain"]["lo"] > 0 and r["readable"] and r["richest quarter"]["loss"]["estimate"] > 0
    assert r["widen"]["cyclone"] >= 1.1 and max(map(abs, r["moved"]["heatwave"])) < 0.05 and len(r["moved"]["heatwave"]) == len(run.MOVES)
    assert json.loads((run.RESULTS / "zones.json").read_text())["all"]["share"] == a["share"]
    z = np.load(run.RESULTS / "zones_south_indian.npz")
    assert z["usual"].size == n and z["theta"].shape == (B.N_BOOT + 1, 3, B.LAGS) and z["cell"].size == n


def _days(rng, days: int, n: int, often: float = 0.012) -> np.ndarray:
    """Heatwaves of 5 to 70 days with at least three days between them."""
    hot = np.zeros((days, n), bool)
    for c in range(n):
        d = int(rng.integers(0, 60))
        while d < days:
            length = int(rng.choice([rng.integers(5, 16), rng.integers(16, 41), rng.integers(41, 71)], p=[0.6, 0.25, 0.15]))
            hot[d:d + length, c] = True
            d += length + 3 + int(rng.exponential(1 / often))
    return hot


def _place(day: int, start: int, last: int, course: timeline.Course) -> str | None:
    """The step of one day in the life of one heatwave, said in plain words."""
    if day < start:
        k = (start - day - 1) // 8 + 1
        return f"before {k}" if k <= 4 else None
    if day > last:
        k = (day - last - 1) // 8 + 1
        return f"after {k}" if k <= 9 else None
    if course.last and last - day < 8:
        return "last"
    k = (day - start) // 8 + 1
    return f"first {k}" if k <= course.first else "during"


def test_every_day_has_its_place():
    rng, n = np.random.default_rng(3), 5
    time = np.datetime64("1996-01-01") + np.arange(10958)
    hot, period = _days(rng, time.size, n), stage.period_of(time)
    near = np.where(rng.random((1288, n)) < 0.1, 120.0, np.inf)
    got = timeline.shares(hot, near, period)
    cell, start, last = timeline.events(hot)
    assert all(hot[a:b + 1, c].all() and not hot[b + 1:b + 2, c].any() for c, a, b in zip(cell, start, last)) and len(cell) > 100
    want, first_day = {w: np.zeros((1288, n, timeline.TERMS[w])) for w in timeline.WAYS}, np.flatnonzero(period == 0)[0]
    for c, a, b in zip(cell, start, last):
        p = [(b - first_day) // 8 if b < first_day else period[b]]
        storm = any(0 <= p[0] + k < 1288 and near[p[0] + k, c] < 300 for k in (-1, 0, 1))
        kind = {"length": "short" if b - a < 15 else "medium" if b - a < 40 else "long", "all": "all", "end": "with a storm" if storm else "without a storm"}
        for way, curves in timeline.WAYS.items():
            course, at = curves[kind[way]], sum(len(curves[k].steps) for k in list(curves)[:list(curves).index(kind[way])])
            for day in range(max(a - 40, first_day), min(b + 80, time.size)):
                if step := _place(day, a, b, course):
                    want[way][period[day], c, at + course.steps.index(step)] += 1
    for way in timeline.WAYS:
        assert np.array_equal(got[way], want[way]), way
    assert got["length"].sum(axis=(0, 1)).min() > 0


SLOPES = {"before 1": -0.01, "during": -0.06, "last": -0.06, "first 1": -0.035, "first 2": -0.04, "first 3": -0.05, "first 4": -0.06, "after 1": -0.04, "after 2": -0.025, "after 3": -0.01}


@pytest.fixture()
def seasons(tmp_path, monkeypatch):
    """An ocean of 260 cells in which every heatwave follows the same course, whatever its length and end, and every storm lifts for three
    periods; 0.004 of noise and whole-ocean weeks."""
    monkeypatch.setattr(stage.world, "OUT", tmp_path)
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(run, "MOVES", (5, 16))
    monkeypatch.setattr(timeline, "MEASURES", ("chl", "bbp"))
    monkeypatch.setattr(B, "N_BOOT", 200)
    run._ocean.cache_clear()
    rng, T, n = np.random.default_rng(12), 1288, 260
    time = np.datetime64("1996-01-01") + np.arange(10958)
    hot, period, ring = _days(rng, time.size, n), stage.period_of(time), np.full((T, n), np.inf, np.float32)
    for t in np.flatnonzero(rng.random(T) < 0.25):
        ring[t, rng.integers(0, n, 60)] = rng.uniform(10, 290)
    size, x = stage.lengths(), np.zeros((T, n))
    for name, course in timeline.WAYS["length"].items():
        cell, a, b = timeline.events(hot)
        of = {"short": b - a < 15, "medium": (b - a >= 15) & (b - a < 40), "long": b - a >= 40}[name]
        first = np.r_[True, np.diff(period[period >= 0]) != 0].nonzero()[0]
        for step, day in zip(course.steps, timeline.places(cell[of], a[of], b[of], course, int(np.flatnonzero(period == 0)[0]), int((period >= 0).sum()), n)):
            x += SLOPES.get(step, 0.0) * np.add.reduceat(day, first, axis=0) / size[:, None]
    for lag, up in enumerate((0.05, 0.03, 0.01)):
        x[lag:] += up * (ring[:T - lag] <= 300)
    x = (x + rng.normal(0, 0.1, T)[:, None] + rng.normal(0, 0.004, (T, n))).astype(np.float32)
    x[rng.random((T, n)) < 0.2] = np.nan
    d = stage.folder("South Indian")
    (d / "normal").mkdir(parents=True)
    (tmp_path / "results").mkdir()
    share = np.stack([hot[period == t].mean(axis=0) for t in range(T)]).astype(np.float32)
    for name, v in {"chl": x, "bbp": 0.5 * x, "hot": share, "near": ring}.items():
        np.save(d / f"{name}.npy", v)
    for y in ("chl", "bbp"):
        np.savez(run._own_file("South Indian", y, run.FREE), own=np.zeros((46, n), np.float32))
    np.savez(d / "cells.npz", index=np.arange(n)[::-1], inner=n, cell=np.arange(n), lat=np.full(n, -15.0), lon=np.full(n, 60.0), area=np.full(n, 700.0))
    np.save(tmp_path / "hot_days.npy", np.packbits(hot[:, ::-1], axis=0))
    (tmp_path / "heat.json").write_text(json.dumps({"first_year": 1996, "days": time.size}))
    yield {"hot": hot, "near": ring}
    run._ocean.cache_clear()


def test_the_course_that_was_put_in_comes_back(seasons, monkeypatch):
    monkeypatch.setattr(timeline, "CELLS", 100)                                                      # three pieces, one of them smaller
    got = timeline.of_ocean("South Indian", InOrder(), run.years_drawn(), run.MOVES)
    r = {k: timeline.told(got[k], c, 0) for kinds in timeline.WAYS.values() for k, c in kinds.items()}
    for name, course in timeline.WAYS["length"].items():
        assert np.allclose([r[name]["steps"][k]["estimate"] for k in course.steps], [SLOPES.get(k, 0.0) for k in course.steps], atol=0.002), name
        assert np.allclose(got[name]["draws"][0, :, 1], 0.5 * got[name]["draws"][0, :, 0], atol=1e-6)
    long, short = r["long"], r["short"]
    assert long["half there"]["estimate"] == 1 and long["first 8 days"]["estimate"] == pytest.approx(0.58, abs=0.03) and long["full"]["estimate"] == pytest.approx(-0.06, abs=0.002)
    assert long["growth"]["estimate"] == pytest.approx(0.025, abs=0.002) and long["half gone"]["estimate"] == short["half gone"]["estimate"] == 2
    assert short["clearly below for"] >= 3 and abs(short["before"]["estimate"]) < 0.05
    d = got["short"]["days"]
    course = timeline.WAYS["length"]["short"].steps
    assert short["tail"]["estimate"] == pytest.approx(8 * (0.04 + 0.025 + 0.01) / (0.06 * d[course.index("during")] / (d[course.index("after 1")] / 8)), rel=0.05)
    # the lift of the storms is put back where a storm came at the end, and the rest of the course is the same with and without
    quiet, storm = (np.array([r[k]["steps"][s]["estimate"] for s in timeline.WAYS["end"][k].steps]) for k in ("without a storm", "with a storm"))
    late = timeline.WAYS["end"]["with a storm"].steps.index("after 1")
    assert (storm - quiet)[late] > 0.015 and abs((storm - quiet)[-3:]).max() < 0.012
    alone = got["with a storm"]["alone"][0, :, 0]
    assert np.allclose(alone[late:], quiet[late:], atol=0.004)
    diff = timeline.told(got["difference"], timeline.WAYS["end"]["with a storm"], 0, reading=False)["steps"]
    assert diff["after 1"]["estimate"] == pytest.approx((storm - quiet)[late]) and "half gone" not in diff
    # one ocean "together" is that ocean itself
    both = timeline.together({"South Indian": got})
    assert all(np.allclose(both[k]["draws"], got[k]["draws"]) for k in got) and min(x["widen"] for x in r.values()) >= 1.0
    hours = {k: timeline.in_heatwaves(got[k], c) for kinds in timeline.WAYS.values() for k, c in kinds.items()}
    assert hours["short"] + hours["medium"] + hours["long"] == pytest.approx(hours["all"]) == pytest.approx(hours["with a storm"] + hours["without a storm"])


def test_days_that_are_not_those_of_the_main_analysis_are_refused(seasons):
    f = stage.folder("South Indian") / "hot.npy"
    np.save(f, np.roll(np.load(f), 1, axis=0))
    with pytest.raises(ValueError, match="not those behind"):
        timeline.piece(("South Indian", slice(0, 50), [20, 21], (0, 5)))


def test_the_whole_run_writes_every_curve(made_up, monkeypatch, tmp_path):  # noqa: F811
    """A step of -0.056 as long as a heatwave lasts and nothing afterwards; a lift of 0.2, 0.1, 0.05 in the first three periods."""
    monkeypatch.setattr(run, "saved", lambda: {"South Indian": {"chl": {"widen": {"cyclone": 1.0, "scale": 1.0}}}})
    hot = np.repeat(made_up["h"] > 0, stage.lengths(), axis=0)
    np.save(tmp_path / "hot_days.npy", np.packbits(hot, axis=0))
    (tmp_path / "heat.json").write_text(json.dumps({"first_year": stage.FIRST, "days": len(hot)}))
    run.clean("South Indian", InOrder(), ("chl",))
    W, S = run.years_drawn(), run.exposures("South Indian")[1]
    got = [run.sums(run.Job("South Indian", "lift", lag=k)) for k in range(B.LAGS)]
    np.savez(run.RESULTS / "south_indian_chl.npz", theta=run.lifts(got, W, 3), S=S)
    zones.run(InOrder())
    out = timeline.run(InOrder(), moves=(4, 9))
    assert json.loads((run.RESULTS / "timeline.json").read_text()) == out and set(out) == {"South Indian", "all", "cyclone", "steps"}
    r = out["all"]["chl"]["all"]
    assert r["steps"]["during"]["estimate"] == pytest.approx(-0.056, abs=0.004) and r["half gone"]["estimate"] == 1 and abs(r["tail"]["estimate"]) < 0.25
    assert all(abs(r["steps"][k]["estimate"]) < 0.01 for k in out["steps"]["all"] if k != "during")
    assert all(v["lo"] == pytest.approx(out["South Indian"]["chl"]["all"]["steps"][k]["lo"]) for k, v in r["steps"].items()) and out["all"]["zone"]["all"]["steps"]["during"]["hi"] < -0.1
    lift = out["cyclone"]["all"]["chl"]
    assert np.allclose([x["estimate"] for x in lift["after"]], [0.2, 0.1, 0.05, *[0] * 6], atol=0.02) and all(abs(x["estimate"]) < 0.02 for x in lift["before"])
    assert out["cyclone"]["all"]["zone"]["after"][0]["lo"] > 0.1 and len(lift["before"]) == 4
