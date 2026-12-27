"""Copernicus Marine downloads for the habitat study: box subsets in NetCDF, one file per server block of time.

Runs in its own environment (``.venv-copernicus``) because copernicusmarine needs newer boto3/botocore versions than
the NASA stack; so this file imports nothing from picopast and ``picopast fetch-copernicus`` calls it as a script.
The login is the user's own (``copernicusmarine login``); the tool reads it, and this code never opens or prints it.

Products (checked against Argo on 27 December 2026; see docs/reports/copernicus_data.md):
- ``armor3d_mld``, ``armor3d_t100``, ``armor3d_sss`` (mixed layer, 100 m temperature, surface salinity): ARMOR3D, observation-based (satellites + floats), daily, 1/8 degree. The
  multi-year version ends on 30 June 2025; the near-real-time version continues it, and the two overlap from
  September 2024 so the splice can be checked.
- ``anfc_no3``: nitrate near 92 m from the biogeochemical analysis (from November 2021). The multi-year hindcast's
  nitrate is not used: in this box it does not match the World Ocean Atlas.

Reads go through the time-series store. The default store holds whole-globe maps, which costs about ten times more.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

BOX = {"minimum_longitude": 50.0, "maximum_longitude": 100.0, "minimum_latitude": 0.0, "maximum_latitude": 25.0}
FREEZE = date(2026, 12, 20)  # last day used by the study; later days belong to the forecast archive
START = date(2011, 12, 1)    # one month before the study, for the first periods' lags

ARMOR_MY = ("cmems_obs-mob_glo_phy_my_0.125deg_P1D-m", date(1993, 1, 1), 1056, START, date(2025, 6, 30))
ARMOR_NRT = ("cmems_obs-mob_glo_phy_nrt_0.125deg_P1D-m", date(2024, 9, 8), 141, date(2024, 9, 8), FREEZE)
ANFC_NUT = ("cmems_mod_glo_bgc-nut_anfc_0.25deg_P1D-m", date(2021, 11, 1), 730, date(2021, 11, 1), FREEZE)

# item: [(tag, source, variable, depth range or None), ...]
ITEMS = {
    "armor3d_mld": [("my", ARMOR_MY, "mlotst", None), ("nrt", ARMOR_NRT, "mlotst", None)],
    "armor3d_t100": [("nrt", ARMOR_NRT, "to", (100.0, 100.0)), ("my", ARMOR_MY, "to", (100.0, 100.0))],
    "armor3d_sss": [("nrt", ARMOR_NRT, "so", (0.0, 0.0)), ("my", ARMOR_MY, "so", (0.0, 0.0))],
    "anfc_no3": [("anfc", ANFC_NUT, "no3", (90.0, 95.0))],
}


def segments(origin: date, block_days: int, start: date, end: date) -> list[tuple[date, date]]:
    """Split [start, end] at the server's block edges (origin + n x block_days), so no block is fetched twice."""
    if end < start:
        return []
    out, a = [], start
    while a <= end:
        n = (a - origin).days // block_days
        b = min(origin + timedelta(days=(n + 1) * block_days - 1), end)
        out.append((a, b))
        a = b + timedelta(days=1)
    return out


def plan(items: list[str], root: Path) -> list[dict]:
    jobs = []
    for item in items:
        for tag, (dataset, origin, block, start, end), var, depth in ITEMS[item]:
            for a, b in segments(origin, block, start, end):
                jobs.append({"item": item, "dataset": dataset, "variable": var, "depth": depth, "start": a, "end": b,
                             "path": root / item / f"{item}_{tag}_{a:%Y%m%d}_{b:%Y%m%d}.nc"})
    return jobs


def fetch(jobs: list[dict], tries: int = 4) -> int:
    """Download every missing file; a file appears under its final name only when complete. Returns failures."""
    import copernicusmarine as cm

    logging.getLogger("copernicusmarine").setLevel("ERROR")
    failed = 0
    for i, j in enumerate(jobs, 1):
        path: Path = j["path"]
        if path.exists():
            print(f"[{i}/{len(jobs)}] have {path.name}", flush=True)
            continue
        part = path.parent / "part"
        part.mkdir(parents=True, exist_ok=True)
        depth = {} if j["depth"] is None else {"minimum_depth": j["depth"][0], "maximum_depth": j["depth"][1]}
        for k in range(tries):
            t0 = time.time()
            try:
                cm.subset(dataset_id=j["dataset"], variables=[j["variable"]], start_datetime=j["start"].isoformat(),
                          end_datetime=j["end"].isoformat(), service="arco-time-series", output_directory=part,
                          output_filename=path.name, overwrite=True, disable_progress_bar=True,
                          netcdf_compression_level=1, **BOX, **depth)
                os.replace(part / path.name, path)
                print(f"[{i}/{len(jobs)}] {path.name} {path.stat().st_size / 1e6:.0f} MB in {time.time() - t0:.0f} s",
                      flush=True)
                break
            except Exception as e:  # network errors of many kinds; retried, then reported
                print(f"[{i}/{len(jobs)}] {path.name} try {k + 1}: {type(e).__name__}: {str(e)[:200]}", flush=True)
                time.sleep(15 * (k + 1))
        else:
            failed += 1
    return failed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("items", nargs="+", choices=sorted(ITEMS))
    ap.add_argument("--root", type=Path, required=True, help="data/raw/copernicus")
    ap.add_argument("--dry-run", action="store_true", help="list the files only")
    a = ap.parse_args(argv)
    jobs = plan(a.items, a.root)
    if a.dry_run:
        for j in jobs:
            print(j["path"].name, "have" if j["path"].exists() else "missing")
        return 0
    n = fetch(jobs)
    print(f"done: {len(jobs) - n} of {len(jobs)} files present", flush=True)
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
