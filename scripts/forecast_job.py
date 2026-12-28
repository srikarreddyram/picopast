"""Make the second live forecast and put it on GitHub, as soon as NASA's file for 27 to 31 December 2026 is out.

Run by a small background job on 1 to 8 January 2027 (``scripts/forecast_job.sh install``). The date on GitHub is the proof that the
forecast for 9 to 16 January was written down before those days began, so nobody should have to remember it.

It works in its own copy of the project (``~/.local/share/picopast/forecast_job/project``) and never touches the folder that
people edit. On GitHub it adds one forecast and renews its scores, its page and its figure: four files, one commit, never forced. An
issue that is already on GitHub is left alone. When the forecast is out, the job removes itself.

The slides and the article are not rebuilt here, because that would overwrite what the team typed into them by hand.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

LABEL = "com.picopast.second-forecast"
FIRST, LAST = date(2027, 1, 1), date(2027, 1, 8)            # after the data end, and before 9 January
UNTIL = "2026-12-31"                                        # the last day of data the second issue is made from
DAYS = {"2026-12-31": (("2027-01-01", "2027-01-08"), ("2027-01-09", "2027-01-16")),
        "2026-12-26": (("2026-12-27", "2026-12-31"), ("2027-01-01", "2027-01-08"))}
PROJECT = Path.home() / ".local" / "share" / "picopast" / "forecast_job" / "project"
WITH_IT = ("results/forecasts/scores.json", "docs/reports/forecast_now.md", "docs/reports/figures/forecast_now.png")
MESSAGE = """The second live forecast, for 1 to 8 and 9 to 16 January 2027

Made from NOAA-20's files up to {until} by the background job in
scripts/forecast_job.py. The rules are in docs/habitat_preregistration.md,
Part C. The date of this commit shows that the forecast for 9 to 16 January
was written down before those days began.

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
"""


def git(*args: str, at: Path = PROJECT, ok: tuple[int, ...] = (0,)) -> str:
    r = subprocess.run(["git", "-C", str(at), *args], capture_output=True, text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    if r.returncode not in ok:
        raise RuntimeError(f"git {args[0]}: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout.strip()


def on_github(name: str, at: Path) -> bool:
    git("fetch", "-q", "origin", "main", at=at)
    return bool(git("ls-tree", "origin/main", "--", name, at=at))


def compute(at: Path, fetch: bool = True, tries: int = 3, pause: float = 60) -> None:
    """Run the published command in the job's own copy. NASA's server or the line may fail for a moment, so it is tried again."""
    call = ["/usr/bin/caffeinate", "-i", sys.executable, "-m", "picopast.cli", "forecast-now", *(["--fetch"] if fetch else [])]
    for k in range(tries):
        r = subprocess.run(call, cwd=at, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(at / "src"), "MPLBACKEND": "Agg"})
        if r.returncode == 0:
            return
        if k < tries - 1:
            time.sleep(pause)
    raise RuntimeError("the forecast did not run: " + (r.stderr.strip().splitlines() or ["no message"])[-1][:300])


def problems(path: Path, until: str) -> list[str]:
    """What is wrong with a new issue: wrong days, impossible chances, or far fewer cells than the study has."""
    import numpy as np
    import xarray as xr

    with xr.open_dataset(path) as ds:
        days = tuple((str(a)[:10], str(b)[:10]) for a, b in zip(ds["start"].values, ds["end"].values))
        p = ds["chance"].values
        bad = [] if ds.attrs["data_until"] == until else [f"made from data up to {ds.attrs['data_until']}"]
        bad += [] if days == DAYS[until] else [f"it is for {days}"]
        n = np.isfinite(p).sum(axis=(1, 2)) if p.ndim == 3 else np.zeros(1)
        bad += [] if n.min() >= 8000 else [f"only {int(n.min())} cells have a forecast"]
        bad += [] if np.nanmin(p) >= 0 and np.nanmax(p) <= 1 else ["a chance lies outside 0 to 1"]
    return bad


def publish(at: Path, files: list[str], until: str, really: bool = True) -> str:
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
        git("commit", "-q", "-m", MESSAGE.format(until=f"{date.fromisoformat(until):%-d %B %Y}"), "--", *files, at=desk)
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


def tell(text: str) -> None:
    """A note on the screen. It is only a courtesy: the log says the same."""
    subprocess.run(["/usr/bin/osascript", "-e", f'display notification "{text}" with title "PicoPast"'], capture_output=True)


def stop() -> None:
    """Take the job out of the schedule. The last thing it does: this also ends the running job."""
    (Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist").unlink(missing_ok=True)
    subprocess.run(["/bin/launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)


def work(at: Path, until: str, today: date, rehearse: bool = False, fetch: bool = True) -> tuple[str, bool]:
    """What happened, in one sentence, and whether the job is finished."""
    name = f"results/forecasts/forecast_from_{until}.nc"
    if not rehearse and today < FIRST:
        return f"waiting: NASA's file is due on {FIRST:%-d %B}", False
    if on_github(name, at):
        return "the forecast is on GitHub already", True
    if not rehearse and today > LAST:
        return "too late: 9 January has begun, so no forecast was made", True
    if rehearse:
        git("push", "-q", "--dry-run", "origin", "origin/main:main", at=at)      # changes nothing: is the login there?
    compute(at, fetch)
    if not (at / name).exists():
        return f"NASA's file up to {until} is not out yet", False
    if bad := problems(at / name, until):
        (at / name).rename((at / name).with_suffix(".rejected"))
        raise RuntimeError("the forecast looks wrong and was not published: " + "; ".join(bad))
    made = publish(at, [name, *WITH_IT], until)
    return f"published: {name}, commit {made[:7]}", True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--project", type=Path, default=PROJECT)
    ap.add_argument("--until", default=UNTIL, choices=sorted(DAYS), help="last day of data (the older one is for a rehearsal)")
    ap.add_argument("--rehearse", action="store_true", help="ignore the dates and stay in the schedule")
    ap.add_argument("--no-fetch", action="store_true", help="use the files that are there")
    a = ap.parse_args()
    today = date.today()
    try:
        said, done = work(a.project, a.until, today, a.rehearse, not a.no_fetch)
    except Exception as e:                      # offline, server down: the next run tries again
        said, done = f"not done, will try again: {type(e).__name__}: {str(e)[:400]}", False
        if today >= LAST and not a.rehearse:
            tell("The January forecast is not on GitHub yet. Please ask Claude to run it today.")
    print(f"{datetime.now():%Y-%m-%d %H:%M} {said}", flush=True)
    if done and not a.rehearse:
        tell(said[0].upper() + said[1:].split(", commit")[0])
        stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
