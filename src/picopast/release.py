"""The data behind the story as files that explain themselves, ready for an archive such as Zenodo.

``picopast release`` writes ``data/release/``: the 0.25 degree index with everything the balance needs (hospitable water, what is usual, heatwaves with
and without the warming trend, water behind cyclones), the same index at 4.6 km, a README, checksums, and a short program that recomputes one published
number from the file alone. The files are checked against the published results before the command ends. It publishes nothing: that is the team's decision.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from picopast import habitat as H
from picopast import habitat_compare as C
from picopast import storms, stress
from picopast.config import Config, load_config
from picopast.zone_hd import SCALE, threshold_row

FOLDER = "release"
COARSE, FINE = "picoeukaryote_index_north_indian_ocean_2012-2026.nc", "hospitable_water_4.6km_2012-2026.nc"
EXAMPLE = Path("scripts/release/example.py")
CODE = "https://github.com/srikarreddyram/picopast"
FLAGS = {  # name -> (long name, meanings of 0 and 1)
    "hospitable": ("index above the 2012-2019 median of its sea", "not_hospitable hospitable"),
    "storm_free": ("no storm of any strength within 500 km in this period and the two before", "storm_near storm_free"),
    "after_cyclone": ("a cyclone passed within 150 km in the eight periods before this one", "no yes"),
    "study_water": ("cell belongs to the study waters: north of 5N, within 300 km of a cyclone track, seen by the satellite", "no yes")}


# ---------------------------------------------------------------- the file

def _flag(x: np.ndarray, known: np.ndarray) -> np.ndarray:
    return np.where(known, x, -1).astype(np.int8)


def dataset(d: dict, flat: np.ndarray) -> xr.Dataset:
    """Everything on one calendar and grid. `d`: ``habitat_compare.inputs``. `flat`: share of heatwave days per period, without the warming trend."""
    starts, ends, lat, lon, cells = (d[k] for k in ("starts", "ends", "lat", "lon", "cells"))
    T, length = len(starts), ((ends - starts).days + 1).to_numpy()
    seen, study = np.isfinite(d["values"]), np.broadcast_to(cells, d["values"].shape)
    thr = H.thresholds(d["values"], cells, lon, d["base"])
    state = np.where(seen, d["values"] > threshold_row(lon, thr), np.nan).astype(np.float32)
    slot = stress.slots(starts)
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    far = H.nearest_fix_km(la[cells], lo[cells], d["fixes"], starts, ends) > H.FREE_KM
    free, known = np.zeros(study.shape, bool), study.copy()
    known[:2] = False                                                           # the two periods before the first two are not in the record
    for k in range(2, T):
        free[k, cells] = far[k - 2:k + 1].all(axis=0)
    pts = d["pts"]
    behind = C.lift_periods({"starts": starts, "cells": cells, "storm_idx": stress.disc_index(lat, lon, pts["lat"], pts["lon"], cells, H.R_KM),
                             "storm": {"post1": [storms.pre_post(starts, ends, t)[1] for t in pts["d0"]]}})

    def hot_days(share: np.ndarray) -> np.ndarray:
        """Whole days from the share of days; -1 on land."""
        n = share * length[:, None, None]
        ok = np.isfinite(n)
        assert np.abs(n[ok] - np.round(n[ok])).max(initial=0) < 1e-3, "the shares are not whole days"
        return np.where(ok, np.round(np.nan_to_num(n)), -1).astype(np.int8)
    cube, grid = ("time", "lat", "lon"), ("lat", "lon")
    ds = xr.Dataset(
        {"index": (cube, d["values"].astype(np.float32)), "hospitable": (cube, _flag(np.nan_to_num(state), seen)),
         "usual_share": (("period_of_year", *grid), stress.climatology(state, slot, d["base"], H.MIN_CLIM)),
         "heatwave_days": (cube, hot_days(d["hw"])), "heatwave_days_without_trend": (cube, hot_days(np.where(np.isfinite(d["hw"]), flat, np.nan))),
         "storm_free": (cube, _flag(free, known)), "after_cyclone": (cube, _flag(behind, study)),
         "study_water": (grid, cells.astype(np.int8)), "sea": (grid, np.broadcast_to(np.where(H.sea_of(lon) == H.SEAS[0], 1, 2), cells.shape).astype(np.int8)),
         "cell_area": (grid, H.cell_area_km2(lat, lon).astype(np.float32)), "period_days": ("time", length.astype(np.int8)), "slot": ("time", slot.astype(np.int8)),
         "time_bnds": (("time", "bnds"), np.stack([starts, ends + pd.Timedelta(days=1)], axis=1))},
        coords={"time": ("time", starts), "lat": ("lat", np.asarray(lat, np.float32)), "lon": ("lon", np.asarray(lon, np.float32))})
    describe(ds, thr)
    return ds


def describe(ds: xr.Dataset, thr: dict) -> None:
    ds.attrs = {
        "Conventions": "CF-1.8", "title": "Relative index of picoeukaryotes, hospitable water, marine heatwaves and cyclones, North Indian Ocean, 2012-2026",
        "summary": "8-day periods on a 0.25 degree grid. The index is learned from VIIRS on Suomi NPP with estimates from PACE as the teacher. It ranks water; it is not a cell count.",
        "threshold_arabian_sea_west_of_77.5E": thr[H.SEAS[0]], "threshold_bay_of_bengal_east_of_77.5E": thr[H.SEAS[1]],
        "source": "NASA OB.DAAC (PACE OCI, VIIRS on Suomi NPP), NOAA OISST v2.1, IBTrACS v4", "references": CODE, "history": f"{date.today():%Y-%m-%d} picopast release"}
    for v, axis, unit in (("lat", "Y", "degrees_north"), ("lon", "X", "degrees_east")):
        ds[v].attrs = {"units": unit, "axis": axis, "long_name": "centre of the cell"}
    ds["time"].attrs = {"long_name": "first day of the 8-day period", "bounds": "time_bnds", "axis": "T"}
    say = {"index": ("1", "relative index of picoeukaryotes: log10 of the estimate, in standard deviations of the PACE-era training pixels"),
           "usual_share": ("1", "share of 2012-2019 in which the cell was hospitable at this time of year (the period and its two neighbours)"),
           "heatwave_days": ("day", "days of the period in a marine heatwave (90th percentile, fixed 1991-2020 normal, five days or more)"),
           "heatwave_days_without_trend": ("day", "the same after the linear trend of 1982-2025 is taken out of each cell's temperature"),
           "cell_area": ("km2", "area of the cell"), "period_days": ("day", "length of the period; the last of a year has 5 or 6 days"),
           "slot": ("1", "number of the period in its year, 0 to 45: the place in usual_share")}
    for v, (unit, name) in say.items():
        ds[v].attrs = {"units": unit, "long_name": name}
    for v, (name, meanings) in FLAGS.items():
        ds[v].attrs = {"long_name": name, "flag_values": np.array([0, 1], np.int8), "flag_meanings": meanings}
    ds["sea"].attrs = {"long_name": "sea", "flag_values": np.array([1, 2], np.int8), "flag_meanings": "Arabian_Sea Bay_of_Bengal"}


def save(ds: xr.Dataset, path: Path) -> Path:
    small = {"zlib": True, "complevel": 5, "shuffle": True}
    how = {"index": {"dtype": "int16", "scale_factor": SCALE, "_FillValue": -32768, **small}, "usual_share": {"dtype": "float32", **small}}
    how |= {v: {"_FillValue": np.int8(-1), **small} for v in ds if ds[v].dtype == np.int8 and ds[v].ndim == 3}
    how |= {v: {"_FillValue": None} for v in ds if ds[v].dtype == np.int8 and ds[v].ndim < 3}
    unit = {"units": "days since 2012-01-01", "dtype": "int32", "_FillValue": None}
    path.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(path, encoding=how | {"time": unit, "time_bnds": unit})
    return path


# ---------------------------------------------------------------- the check and the words

def example():
    """The program that goes with the data, as a module."""
    spec = importlib.util.spec_from_file_location("release_example", EXAMPLE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def check(path: Path, published: dict, flat: dict) -> dict:
    """What the file gives by itself, beside the published numbers. `published`, `flat`: the four tests with and without the warming trend."""
    out = {}
    with xr.open_dataset(path) as ds:
        for name, days, t in (("fixed normal", "heatwave_days", published), ("without the trend", "heatwave_days_without_trend", flat)):
            reach, km2 = example().heatwaves(ds, days)
            q = t["Q4"]
            out[name] = {"reach": (reach, q["reach"]["heatwave"]["estimate"]), "missing_km2": (km2, -q["loss"]["estimate"] / 365.25)}
        water = ds["study_water"].values == 1
        out["study waters, km2"] = float(ds["cell_area"].values[water].sum())
        out["periods with data"] = int(np.isfinite(ds["index"].values).any(axis=(1, 2)).sum())
    for name in ("fixed normal", "without the trend"):
        for k, (ours, theirs) in out[name].items():
            if abs(ours / theirs - 1) > 1e-4:
                raise ValueError(f"the file does not give the published number ({name}, {k}): {ours} instead of {theirs}")
    return out


def readme(N: dict, c: dict, files: list[Path], today: date | None = None) -> str:
    """For somebody who finds the files and knows nothing about the project."""
    today = today or date.today()
    size = {p.name: f"{p.stat().st_size / 1e6:.0f} MB" for p in files}
    a, b = c["fixed normal"], c["without the trend"]
    fine = (f"| `{FINE}` | {size[FINE]} | The index and hospitable water at the satellite's own 4.6 km (1/24°), {c['periods with data']} periods. For maps; no published test uses it |\n"
            if FINE in size else "")
    return f"""# Relative index of picoeukaryotes and hospitable water, North Indian Ocean, 2012–2026

[Authors: names in the agreed order] · [Authors: licence; CC BY 4.0 is usual for data] · made {today.day} {today:%B %Y}

Every 8 days from January 2012 to September 2026, for the Arabian Sea and the Bay of Bengal (0–25°N, 50–100°E): where a satellite index of picoeukaryotes, a group of
very small phytoplankton, is high or low, and where marine heatwaves and cyclones were at that time.

**The index is not a number of cells.** It ranks: more here than there, more now than then. How far that is checked stands below.

## Files

| File | Size | What is in it |
| --- | --- | --- |
| `{COARSE}` | {size[COARSE]} | The index on 0.25°, hospitable water, what is usual, heatwave days, water behind cyclones |
{fine}| `example.py` | | Recomputes one published number from the first file (Python, numpy, xarray) |
| `SHA256SUMS.txt` | | Checksums: `shasum -a 256 -c SHA256SUMS.txt` |

## Variables of the first file

| Name | Meaning |
| --- | --- |
| `index` | The index, in standard deviations of the pixels it was trained on. Empty where clouds, land or the coast hide the sea |
| `hospitable` | 1 where the index is above the 2012–2019 median of its sea, 0 where it is not |
| `usual_share` | How often the cell was hospitable at this time of year in 2012–2019. `slot` gives the row for each period |
| `heatwave_days` | Days of the period in a marine heatwave: five days or more above the 90th percentile, against a fixed 1991–2020 normal |
| `heatwave_days_without_trend` | The same after the linear warming trend of 1982–2025 is taken out of each cell |
| `after_cyclone` | 1 in the eight periods (64 days) after a cyclone of 34 kt or more passed within 150 km |
| `storm_free` | 1 where no storm of any strength came within 500 km in this period and the two before |
| `study_water`, `sea`, `cell_area` | The cells that the study counts, the sea they belong to (1 Arabian Sea, 2 Bay of Bengal), their area |
| `period_days`, `time_bnds` | Length and limits of the period. The last period of a year has 5 or 6 days |

## How it was made

1. NASA's PACE satellite has measured the colour of the sea since 2024. The published MOANA equations (doi:10.1364/OE.398127) turn it into an estimate of picoeukaryotes.
2. Boosted trees (LightGBM) learned the logarithm of that estimate from what VIIRS on Suomi NPP saw at the same place in the same 8 days: five bands, five ratios of
   bands, sunlight, position and season. **Sea temperature is not an input**, so a heatwave cannot change the index through the model.
3. The trees then read every VIIRS map since January 2012. Pixels within 25 km of land, and pixels unlike those of the training, are left out. A cell of 0.25° needs at
   least 9 of its 36 pixels.
4. Heatwaves come from NOAA's daily sea temperature (OISST v2.1), cyclones from IBTrACS v4.

The rules of each test were written down before it was run. They are in the repository, with the code: {CODE}

## How far to trust it

- **Against PACE**, on six months that the model never saw: the error is {N['record_months']['better']} below that of the seasonal mean, and {N['record_months']['side']} of the pixels are on the right side of the median ({N['record_months']['side_season']} by the season alone).
- **Against cells counted on ships**: in the Arabian Sea the teacher's estimates rank {N['ship_arabian']} stations of 1993–2005 as the counts do (ρ {N['gate_arabian']}). In the eastern Indian Ocean the index
  **does not** rank {N['ship_new_n']} stations of 2015–2019 (ρ {N['ship_new']}). Do not use it there as evidence about this one group.
- **It is close to chlorophyll**: a zone built from chlorophyll gives the same answer in {N['same_as_chlorophyll']} of cases.
- **Clouds** hide the sea often, most of all in the summer monsoon and under storms.

## Check one number yourself

```
python example.py {COARSE}
```

It gives heatwaves on {100 * a['reach'][0]:.1f}% of the study waters and {a['missing_km2'][0]:,.0f} km² of hospitable water missing because of them, both on an average day. Without the warming trend it is
{100 * b['reach'][0]:.1f}% and {b['missing_km2'][0]:,.0f} km². These are the published numbers. They are associations, not proof of a cause.

## Sources

| Data | Reference |
| --- | --- |
| Colour of the sea, VIIRS on Suomi NPP | NASA Ocean Biology Processing Group, doi:10.5067/SUOMI-NPP/VIIRS/L3M/RRS/2022 |
| Colour of the sea, PACE | NASA Ocean Biology Processing Group, doi:10.5067/PACE/OCI/L3M/OC_AOP/3.2 |
| Sea temperature | NOAA OISST v2.1, doi:10.25921/RE9P-PT57 |
| Cyclone tracks | IBTrACS v4, doi:10.25921/82ty-9e16 |

## How to cite

[Authors: the DOI that the archive gives, and the paper once it is out]
"""


# ---------------------------------------------------------------- the command

def flat_share(d: dict) -> np.ndarray:
    """Share of heatwave days per period without the warming trend, from the flags that ``picopast moving-normal`` keeps."""
    from picopast import moving_normal as M
    from picopast.heatwave_end import cube_dir

    g = np.load(cube_dir(load_config()) / "grid.npz")
    days = pd.DatetimeIndex(g["time"].astype("datetime64[ns]"))
    hot = np.unpackbits(np.load(M.OUT / "flags.npz")["flat"], axis=0, count=len(days)).reshape(len(days), len(g["lat"]), len(g["lon"]))
    return M.with_flags({**d, "pts": d["pts"].iloc[:0]}, hot, days)["hw"]


def build(cfg: Config | None = None, fine: bool = True) -> dict:
    from picopast import moving_normal as M
    from picopast import zone_hd
    from picopast.review1.evidence import facts

    cfg = cfg or load_config()
    out = cfg.path("products").parent / FOLDER
    d = C.inputs(cfg)
    first = save(dataset(d, flat_share(d)), out / COARSE)
    c = check(first, json.loads((H.OUT / "comparison.json").read_text())["main"], json.loads((M.OUT / "moving_normal.json").read_text())["tests"]["flat"])
    files = [first]
    if fine:
        files.append(Path(shutil.copyfile(zone_hd.path(cfg), out / FINE)))
    shutil.copyfile(EXAMPLE, out / EXAMPLE.name)
    (out / "README.md").write_text(readme(facts(), c, files))
    names = [*(p.name for p in files), EXAMPLE.name, "README.md"]
    (out / "SHA256SUMS.txt").write_text("".join(f"{digest(out / n)}  {n}\n" for n in names))
    return {"folder": str(out), "files": names, **c}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while part := f.read(1 << 20):
            h.update(part)
    return h.hexdigest()
