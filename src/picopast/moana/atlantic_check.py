"""Check our MOANA code against NASA's own Atlantic L4 files (PRD section 6 step 2).

For one date: read PACE L3M Rrs and CMC SST over a patch of the Atlantic, run
our MOANA, and compare pixel by pixel with NASA's L4 MOANA file for the same
day and grid. The first run downloads the three files and needs the Earthdata
login; later runs read them from disk. The result is kept in
``data/interim/moana/atlantic_check.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

import xarray as xr

from picopast.config import Box, Config
from picopast.grid import subset_box
from picopast.ingest import earthdata
from picopast.moana.grid_run import compare_with_nasa_l4, moana_on_grid

#: A subtropical North Atlantic patch well inside NASA's MOANA domain (70S-70N, 85W-25E).
ATLANTIC_PATCH = Box(lat_min=20.0, lat_max=30.0, lon_min=-60.0, lon_max=-40.0)


def saved(raw: Path, day: str) -> dict[str, Path] | None:
    """The day's three files when an earlier run has downloaded them."""
    stamp = day.replace("-", "")
    found = {p: sorted((Path(raw) / p).glob(f"*{stamp}*.atl.nc")) for p in ("pace_rrs", "pace_moana_l4", "cmc_sst")}
    return {p: f[0] for p, f in found.items()} if all(found.values()) else None


def download(cfg: Config, day: str, patch: Box) -> dict[str, Path]:
    kw = {"region": patch, "tag": "atl"}
    paths = {p: earthdata.fetch(cfg, p, day, day, "DAY", **kw)[0] for p in ("pace_rrs", "pace_moana_l4")}
    # CMC files overlapping the day include the previous day's analysis; the
    # same-day file (named YYYYMMDD120000-...) agrees better with NASA's L4
    # Prochlorococcus (2025-01-15: share within 1% 0.71 vs 0.58).
    sst = earthdata.fetch(cfg, "cmc_sst", day, day, **kw)
    stamp = day.replace("-", "")
    return paths | {"cmc_sst": next((p for p in sst if p.name.startswith(stamp)), sst[0])}


def run(cfg: Config, day: str, patch: Box = ATLANTIC_PATCH, pc_mapping: str = "operational") -> dict:
    """Agreement report (see ``compare_with_nasa_l4``) for one date, e.g. "2025-01-15"."""
    path = saved(cfg.path("raw"), day) or download(cfg, day, patch)
    with xr.open_dataset(path["pace_rrs"]) as rrs, xr.open_dataset(path["pace_moana_l4"]) as nasa, xr.open_dataset(
        path["cmc_sst"]
    ) as sst:
        # AOP has Rrs(lat, lon, wavelength); CMC has analysed_sst(time, lat, lon) in kelvin.
        ours = moana_on_grid(rrs["Rrs"], sst["analysed_sst"].isel(time=0) - 273.15, pc_mapping=pc_mapping)
        report = compare_with_nasa_l4(ours, subset_box(nasa, patch))
    report["_inputs"] = {"day": day, "rrs": path["pace_rrs"].name, "l4": path["pace_moana_l4"].name, "sst": path["cmc_sst"].name,
                         "pc_mapping": pc_mapping}
    if pc_mapping == "operational":                            # the mapping the project uses
        out = cfg.path("interim") / "moana" / "atlantic_check.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=1))
    return report
