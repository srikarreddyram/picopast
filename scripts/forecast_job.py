"""Make a new live forecast every 8 days and put it on GitHub, until the end of May 2027.

Run by a small background job (``scripts/forecast_job.sh install``). Rules: ``docs/habitat_preregistration.md``, Part C7. One forecast is made
from every 8-day period of NOAA-20, for the period that is running and for the next one. The date on GitHub is the proof that the second was
written down before its days began, so nobody should have to remember it.

It works in its own copy of the project (``~/.local/share/picopast/forecast_job/project``) and never touches the folder that people edit. On
GitHub it adds one forecast at a time and renews what belongs to all of them, the scores, the maps of what the satellite then saw, the page and
the figure: five files, one commit, never forced. A forecast that is on GitHub is never made again, and a period that was missed is not made up.
After the last forecast the job only renews the scores; when every day has been seen it removes itself.

If the rule of Part C8 is in force, the deep network's forecast for the same days follows in a commit of its own, after the published one is safe
on GitHub. Whatever goes wrong in that step is written in the log and changes nothing else.

The slides and the article are not rebuilt here, because that would overwrite what the team typed into them by hand.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

LABEL = "com.picopast.forecast-series"
FIRST_DATA, LAST_DATA = date(2026, 12, 31), date(2027, 5, 24)       # last days of the first and the last period that a forecast is made from
GIVE_UP = date(2027, 7, 4)                                          # by then every day has long been seen
PROJECT = Path.home() / ".local" / "share" / "picopast" / "forecast_job" / "project"
FORECASTS, SCORES = "results/forecasts", "results/forecasts/scores.json"
WITH_IT = (SCORES, f"{FORECASTS}/seen.nc", "docs/reports/forecast_now.md", "docs/reports/figures/forecast_now.png")
BESIDE, IN_FORCE = f"{FORECASTS}/network", "data/interim/habitat/now/beside.json"    # Part C8: the network's forecasts, and the check that puts the rule in force
BESIDE_IT = (f"{BESIDE}/scores.json", "docs/reports/forecast_beside.md")
MESSAGE = """Live forecast for {ahead}, written down before these days began

Made from NOAA-20's files up to {until} by the background job in
scripts/forecast_job.py. It also covers {running}, which had begun.
Rules: docs/habitat_preregistration.md, Part C7. The scores of the older
forecasts are renewed with it.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
"""
NEW_SCORES = """Live forecasts: scores renewed after the last forecast

By the background job in scripts/forecast_job.py, from NOAA-20's files up to
{until}. Rules: docs/habitat_preregistration.md, Part C7.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
"""
BY_THE_NETWORK = """The deep network's forecast for the same days

Beside the published forecast, from the same data up to {until}. It changes
nothing there. Rules: docs/habitat_preregistration.md, Part C8. By the
background job in scripts/forecast_job.py.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
"""


# ---------------------------------------------------------------- the calendar

def periods() -> list[tuple[date, date]]:
    """First and last day of NASA's 8-day periods of 2026 and 2027: 46 a year, the last one ends on 31 December."""
    out = []
    for year in (2026, 2027):
        for k in range(46):
            a = date(year, 1, 1) + timedelta(days=8 * k)
            out.append((a, min(a + timedelta(days=7), date(year, 12, 31))))
    return out


def newest(today: date) -> int:
    """Number of the newest period that is over."""
    return max(k for k, (_, end) in enumerate(periods()) if end < today)


def after(until: date) -> tuple[tuple[str, str], ...]:
    """The two periods that a forecast from this day speaks about."""
    P = periods()
    k = next(k for k, (_, end) in enumerate(P) if end == until)
    return tuple((str(a), str(b)) for a, b in P[k + 1:k + 3])


def span(days: tuple[str, str]) -> str:
    a, b = (date.fromisoformat(d) for d in days)
    return f"{a.day}{'' if a.month == b.month else f' {a:%B}'} to {b.day} {b:%B %Y}"


def name_of(until: date) -> str:
    return f"{FORECASTS}/forecast_from_{until}.nc"


# ---------------------------------------------------------------- git

def git(*args: str, at: Path = PROJECT, ok: tuple[int, ...] = (0,)) -> str:
    r = subprocess.run(["git", "-C", str(at), *args], capture_output=True, text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode not in ok:
        raise RuntimeError(f"git {args[0]}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def on_github(at: Path, folder: str = FORECASTS) -> set[str]:
    """Every forecast that is on GitHub now."""
    git("fetch", "-q", "origin", "main", at=at)
    return {f for f in git("ls-tree", "--name-only", "origin/main", "--", f"{folder}/", at=at).splitlines() if "/forecast_from_" in f}


def take_over(at: Path, there: set[str], until: date, folder: str = FORECASTS) -> None:
    """The forecasts on GitHub are the ones that count: they replace what the copy holds. One that never got there in time is put aside, so
    that it does not turn up among the scores."""
    if there or folder == FORECASTS:
        git("checkout", "-q", "origin/main", "--", folder, at=at)
    for f in (at / folder).glob("forecast_from_*.nc"):
        if f"{folder}/{f.name}" not in there and f.name != Path(name_of(until)).name:
            f.rename(f.with_suffix(".late"))


def publish(at: Path, files: list[str], text: str, really: bool = True) -> str:
    """One commit with these files on top of whatever is on GitHub now. Never forced; tried again if somebody else pushed."""
    desk = at.parent / "publish"
    for k in range(3):
        git("fetch", "-q", "origin", "main", at=at)
        if desk.exists():
            git("worktree", "remove", "--force", str(desk), at=at)
        git("worktree", "add", "-q", "--detach", str(desk), "origin/main", at=at)
        for f in files:
            (desk / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(at / f, desk / f)
        git("add", "--", *files, at=desk)
        git("commit", "-q", *([] if really else ["--allow-empty"]), "-m", text, at=desk)
        made = git("rev-parse", "HEAD", at=desk)
        try:
            git("push", "-q", *([] if really else ["--dry-run"]), "origin", "HEAD:main", at=desk)
        except RuntimeError:
            if k == 2:
                raise
            continue
        break
    if really:
        git("fetch", "-q", "origin", "main", at=at)
        git("merge-base", "--is-ancestor", made, "origin/main", at=at)          # fails if the commit is not on GitHub
    git("worktree", "remove", "--force", str(desk), at=at)
    return made


# ---------------------------------------------------------------- the forecast

def renewed(at: Path) -> list[str]:
    """What goes with a forecast. Before the first day has been seen there are no maps of it yet."""
    return [f for f in WITH_IT if (at / f).exists()]


def compute(at: Path, fetch: bool = True, tries: int = 3, pause: float = 60) -> None:
    """Run the published command in the job's own copy. NASA's server or the line may fail for a moment, so it is tried again."""
    call = ["/usr/bin/caffeinate", "-i", sys.executable, "-m", "picopast.cli", "forecast-now", "--new", *(["--fetch"] if fetch else [])]
    for k in range(tries):
        r = subprocess.run(call, cwd=at, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(at / "src"), "MPLBACKEND": "Agg"})
        if r.returncode == 0:
            return
        if k < tries - 1:
            time.sleep(pause)
    raise RuntimeError("the forecast did not run: " + (r.stderr.strip().splitlines() or ["no message"])[-1][:300])


def problems(path: Path, until: date) -> list[str]:
    """What is wrong with a new forecast: wrong days, impossible chances, or far fewer cells than the study has."""
    import numpy as np
    import xarray as xr

    with xr.open_dataset(path) as ds:
        days = tuple((str(a)[:10], str(b)[:10]) for a, b in zip(ds["start"].values, ds["end"].values))
        p = ds["chance"].values
        bad = [] if ds.attrs["data_until"] == str(until) else [f"made from data up to {ds.attrs['data_until']}"]
        bad += [] if days == after(until) else [f"it is for {days}"]
        n = np.isfinite(p).sum(axis=(1, 2)) if p.ndim == 3 else np.zeros(1)
        bad += [] if n.min() >= 8000 else [f"only {int(n.min())} cells have a forecast"]
        bad += [] if np.nanmin(p) >= 0 and np.nanmax(p) <= 1 else ["a chance lies outside 0 to 1"]
    return bad


def scored(at: Path, until: date = date.max) -> tuple[int, int]:
    """How many of the forecasts for days up to ``until`` have a score, and how many there are, by the copy's list."""
    rows = [r for r in json.loads((at / SCORES).read_text())["issues"] if r["end"] <= str(until)]
    return sum(r["score"] is not None for r in rows), len(rows)


# ---------------------------------------------------------------- one look

def work(at: Path, today: date, fetch: bool = True) -> tuple[str, bool, bool]:
    """What happened, in one sentence; whether anything changed; and whether the series is over."""
    if today <= FIRST_DATA:
        return "waiting: NASA's file is due on 1 January", False, False
    if today > GIVE_UP:
        return "the series is over", True, True
    k = newest(today)
    until, due = periods()[k][1], periods()[k + 1][1] + timedelta(days=1)
    there = on_github(at)
    if until <= LAST_DATA:
        name = name_of(until)
        if name in there:
            return f"nothing to do: the forecast from {until} is on GitHub, the next one is due from {due:%-d %B} on", False, False
        take_over(at, there, until)
        compute(at, fetch)
        if not (at / name).exists():
            return f"NASA's file up to {until} is not out yet", False, False
        if bad := problems(at / name, until):
            (at / name).rename((at / name).with_suffix(".rejected"))
            raise RuntimeError("the forecast looks wrong and was not published: " + "; ".join(bad))
        running, ahead = map(span, after(until))
        made = publish(at, [name, *renewed(at)], MESSAGE.format(ahead=ahead, running=running, until=f"{until:%-d %B %Y}"))
        return f"published: the forecast for {ahead}, commit {made[:7]}", True, False
    take_over(at, there, until)                                                 # no more forecasts: only the scores of the last ones are open
    said, (have, ripe) = "", scored(at, until)
    if have < ripe:
        compute(at, fetch)
        if scored(at, until)[0] == have:
            return f"NASA's file up to {until} is not out yet; {have} of {ripe} parts are scored", False, False
        said = f"scores renewed, commit {publish(at, renewed(at), NEW_SCORES.format(until=f'{until:%-d %B %Y}'))[:7]}; "
    have, everything = scored(at)
    if have < everything:
        return f"{said}{have} of {everything} parts are scored, the next file is due from {due:%-d %B} on", bool(said), False
    return f"{said}the series is complete: all {have} parts are scored", True, True


def compute_beside(at: Path, limit: float = 900) -> None:
    """The network's next forecast and the scores of its older ones, in the job's own copy: a process of its own with a time limit."""
    r = subprocess.run([sys.executable, "-m", "picopast.cli", "forecast-beside", "--new"], cwd=at, capture_output=True, text=True, timeout=limit,
                       env={**os.environ, "PYTHONPATH": str(at / "src"), "MPLBACKEND": "Agg"})
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["no message"])[-1][:300])


def beside(at: Path, today: date, news: bool, really: bool = True) -> str | None:
    """Part C8, once the look at the published forecast is over: the network's forecast for the same days, if it is not on GitHub yet, and its scores
    whenever the published ones were renewed. One sentence, or None if there was nothing to do. It never raises."""
    if not (at / IN_FORCE).exists() or (really and not FIRST_DATA < today <= GIVE_UP):
        return None
    try:
        until = periods()[newest(today)][1]
        name, there = f"{BESIDE}/{Path(name_of(until)).name}", on_github(at, BESIDE)
        due = until <= LAST_DATA and name not in there and name_of(until) in on_github(at)
        if really and not due and not news:
            return None
        take_over(at, there, until, BESIDE)
        compute_beside(at)
        new = due and (at / name).exists()
        if new and (bad := problems(at / name, until)):
            (at / name).rename((at / name).with_suffix(".rejected"))
            raise RuntimeError("it looks wrong and was not published: " + "; ".join(bad))
        made = publish(at, [*([name] if new else []), *(f for f in BESIDE_IT if (at / f).exists())], BY_THE_NETWORK.format(until=f"{until:%-d %B %Y}"), really)
        return f"{'the network forecasts the same days' if new else 'the scores of the network are renewed'}, commit {made[:7]}" if really else "the network's step runs, and its files could be pushed"
    except Exception as e:
        return f"the network's step did not finish; the published forecast is not affected: {type(e).__name__}: {str(e)[:300]}"


def rehearse(at: Path, fetch: bool = True) -> str:
    """Everything but the last step: is the login there, does the command run, would GitHub take the files? Nothing changes on GitHub."""
    there = on_github(at)                                                       # first, so that the push below starts from what is there now
    git("push", "-q", "--dry-run", "origin", "origin/main:main", at=at)
    take_over(at, there, periods()[newest(date.today())][1])
    compute(at, fetch)
    publish(at, renewed(at), "rehearsal", really=False)
    done, rows = scored(at)
    return f"rehearsed: {len(there)} forecasts on GitHub, {done} of {rows} parts scored; the files could be pushed"


# ---------------------------------------------------------------- telling and stopping

def tell(text: str) -> None:
    """A note on the screen. It is only a courtesy: the log says the same."""
    subprocess.run(["/usr/bin/osascript", "-e", f'display notification "{text}" with title "PicoPast"'], capture_output=True)


def stop() -> None:
    """Take the job out of the schedule. The last thing it does: this also ends the running job."""
    (Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist").unlink(missing_ok=True)
    subprocess.run(["/bin/launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project", type=Path, default=PROJECT)
    ap.add_argument("--rehearse", action="store_true", help="try everything out without changing GitHub")
    ap.add_argument("--no-fetch", action="store_true", help="use the files that are there")
    a = ap.parse_args()
    today, over, done = date.today(), False, True
    try:
        said, news, over = (rehearse(a.project, not a.no_fetch), True, False) if a.rehearse else work(a.project, today, not a.no_fetch)
    except Exception as e:                      # offline, server down: the next run tries again
        said, news, done = f"not done, will try again: {type(e).__name__}: {str(e)[:400]}", True, False
        if FIRST_DATA < today <= LAST_DATA + timedelta(days=8) and today == periods()[newest(today)][1] + timedelta(days=8):
            tell("The new forecast is not on GitHub yet, and today is the last day for it. Please keep the Mac online or ask Claude.")
    line = f"{datetime.now():%Y-%m-%d %H:%M} {said}"
    (a.project.parent / "last_look.txt").write_text(line + "\n")
    if news:                                    # the log keeps what happened, not every look
        print(line, flush=True)
    if done and (also := beside(a.project, today, news, not a.rehearse)):
        line = f"{datetime.now():%Y-%m-%d %H:%M} {also}"
        with (a.project.parent / "last_look.txt").open("a") as f:
            f.write(line + "\n")
        print(line, flush=True)
    if said.startswith("published") or over:
        tell(said[0].upper() + said[1:].split(", commit")[0])
    if over and not a.rehearse:
        stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
