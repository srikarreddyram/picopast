"""One logged carbon-measurement test run (``picopast carbon-test``).

PROVISIONAL: CodeCarbon is used until the team confirms which tool was chosen at Review 0. The workload is the
offline test suite; the full-pipeline baseline is due at Review II. Offline mode (no network), India grid intensity.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

LOG = Path("data/interim/review1/carbon_log.json")


def summarise(raw: dict, seconds: float, version: str, workload: str) -> dict:
    return {"tool": f"CodeCarbon {version} (open source; provisional until the team confirms the Review 0 tool)",
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "workload": workload,
            "machine": f"{platform.system()} {platform.machine()}", "duration_s": round(seconds, 1),
            "energy_kWh": raw.get("energy_kWh"), "emissions_kgCO2eq": raw.get("emissions_kg"),
            "grid": "India (country_iso_code IND, offline mode)",
            "method note": "CPU power estimated by CodeCarbon (no hardware power counters read without sudo)"}


def main() -> dict:
    import codecarbon
    from codecarbon import OfflineEmissionsTracker

    LOG.parent.mkdir(parents=True, exist_ok=True)
    workload = "python -m pytest -q (offline test suite)"
    tr = OfflineEmissionsTracker(country_iso_code="IND", project_name="picopast-review1-test", log_level="error",
                                 output_dir=str(LOG.parent), save_to_file=True)
    t0, m0 = time.time(), time.monotonic()
    tr.start()
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:warnings"], check=False,
                   stdout=subprocess.DEVNULL)
    kg = tr.stop()
    data = tr.final_emissions_data
    raw = {"energy_kWh": round(float(data.energy_consumed), 8) if data else None,
           "emissions_kg": round(float(kg), 8) if kg is not None else None}
    wall, awake = time.time() - t0, time.monotonic() - m0
    if slept(wall, awake):
        raise RuntimeError(f"the machine slept during the run (wall {wall:.0f} s, awake {awake:.0f} s); keep it awake "
                           "(plugged in, lid open) and rerun `picopast carbon-test`; nothing was logged")
    out = summarise(raw, wall, codecarbon.__version__, workload)
    LOG.write_text(json.dumps(out, indent=2))
    return out


def slept(wall: float, awake: float, tolerance: float = 5.0) -> bool:
    """On macOS the monotonic clock stops while the machine sleeps; a gap means the run was interrupted."""
    return wall - awake > tolerance
