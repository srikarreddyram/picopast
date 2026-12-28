"""Another team's plankton groups at the ship stations: small windows of Copernicus' daily maps.

Product OCEANCOLOUR_GLO_BGC_L3_MY_009_103 (4 km, daily, from 1997): GREEN (chlorophyll in green algae) and PICO (chlorophyll in
cells below 2 micrometres). Runs in ``.venv-copernicus`` like ``copernicus.py``, so it imports nothing from picopast. The login is
the user's own (``copernicusmarine login``); the tool reads it, and this code never opens or prints it.

    .venv-copernicus/bin/python src/picopast/ingest/copernicus_groups.py windows.json folder
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATASET = "cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D"
GROUPS = ("GREEN", "PICO")


def one(w: dict, folder: Path, tries: int = 4) -> str:
    """One window (name, start, end and four edges) as one file. Returns "" or what went wrong."""
    import copernicusmarine as cm

    out, error = folder / f"{w['name']}.nc", ""
    if out.exists():
        return ""
    for k in range(tries):
        try:
            d = cm.open_dataset(dataset_id=DATASET, variables=list(GROUPS), minimum_longitude=w["lon_min"], maximum_longitude=w["lon_max"],
                                minimum_latitude=w["lat_min"], maximum_latitude=w["lat_max"], start_datetime=w["start"], end_datetime=w["end"]).load()
            part = folder / f"{w['name']}.part"
            d = d[list(GROUPS)]
            d.attrs = {"source": DATASET}
            for v in d.variables.values():
                v.attrs, v.encoding = {}, {}
            d.to_netcdf(part)
            os.replace(part, out)
            return ""
        except Exception as e:                    # network errors of many kinds; retried, then reported
            error = f"{w['name']}: {type(e).__name__}: {str(e)[:150]}"
            time.sleep(10 * (k + 1))
    return error


def main(argv: list[str]) -> int:
    windows, folder = json.loads(Path(argv[0]).read_text()), Path(argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    logging.getLogger("copernicusmarine").setLevel("ERROR")
    with ThreadPoolExecutor(4) as pool:
        failed = [e for e in pool.map(lambda w: one(w, folder), windows) if e]
    print(f"{len(windows) - len(failed)} of {len(windows)} windows on disk", *failed, sep="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
