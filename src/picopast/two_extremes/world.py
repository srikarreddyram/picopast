"""The stage: one 0.25 degree grid from 40S to 40N, the storm tracks of every basin, and the waters that storms reach.

    python -m picopast.two_extremes.world          # tracks and waters (about 150 MB to download, once)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from picopast.config import Config, load_config

LAT = np.arange(-39.875, 40, 0.25)              # south to north, the centres of OISST's cells
LON = np.arange(0.125, 360, 0.25)
SHAPE = (LAT.size, LON.size)
IBTRACS = ("https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/"
           "ibtracs.since1980.list.v04r01.csv")
#: ETOPO1, every fifth minute of arc: nine points in each cell of 0.25 degrees
DEPTHS = "https://upwell.pfeg.noaa.gov/erddap/griddap/etopo360.nc?altitude[(-39.958333):5:(39.958333)][(0.041667):5:(359.958333)]"
OUT = Path("data/interim/two_extremes")
MIN_WIND_KT = 34.0
NEAR_KM = 300.0                                 # the waters that storms reach: this close to a track
LAT_RANGE = (5.0, 40.0)                         # kept on disk; the analysis uses 5 to 35 degrees
EARTH_KM = 6371.0
#: basins by place, not by where a storm was born: name -> (south, north, west, east)
BASINS = {"North Indian": (5, 30, 40, 100), "Western Pacific": (5, 40, 100, 180), "Eastern Pacific": (5, 40, 180, 285),
          "North Atlantic": (5, 40, 255, 360), "South Indian": (-40, -5, 25, 135), "South Pacific": (-40, -5, 135, 250)}


def folder(cfg: Config) -> Path:
    return cfg.path("raw") / "world"


def depth_file(cfg: Config) -> Path:
    from picopast.ingest.open_data import _download_resumable

    f = folder(cfg) / "etopo1_3x3.nc"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        _download_resumable(DEPTHS, f.with_suffix(".part"))
        f.with_suffix(".part").rename(f)
    return f


# ---------------------------------------------------------------- storms

def tracks(cfg: Config) -> pd.DataFrame:
    """Hourly positions of every storm since 1980 with its wind (US agencies, one-minute mean, knots), on the way between
    six-hourly fixes. Stages that are no longer tropical are left out."""
    from picopast.ingest.open_data import _download_resumable

    f = folder(cfg) / "ibtracs.since1980.csv"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        _download_resumable(IBTRACS, f.with_suffix(".part"))
        f.with_suffix(".part").rename(f)
    cols = ["SID", "NAME", "BASIN", "ISO_TIME", "NATURE", "LAT", "LON", "USA_WIND", "DIST2LAND"]
    t = pd.read_csv(f, skiprows=[1], usecols=cols, low_memory=False, na_values=[" ", ""], keep_default_na=False)
    t["time"] = pd.to_datetime(t["ISO_TIME"], errors="coerce")
    for c in ("LAT", "LON", "USA_WIND", "DIST2LAND"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    t = t[t["time"].notna() & t["LAT"].notna() & t["LON"].notna() & (t["time"].dt.minute == 0) & (t["time"].dt.hour % 6 == 0)]
    t = t.sort_values(["SID", "time"]).drop_duplicates(["SID", "time"])
    return hourly(t.rename(columns={"SID": "sid", "NAME": "name", "NATURE": "nature", "LAT": "lat", "LON": "lon", "USA_WIND": "wind"}))


def hourly(t: pd.DataFrame) -> pd.DataFrame:
    """Straight lines between fixes at most 12 hours apart. A step counts as tropical if both its ends are; a fix stands for itself."""
    out = []
    for sid, g in t.groupby("sid", sort=False):
        h = ((g["time"] - g["time"].iloc[0]).dt.total_seconds() / 3600).to_numpy()
        lon = np.degrees(np.unwrap(np.radians(g["lon"].to_numpy(float))))
        fine = np.arange(0, h[-1] + 1)
        left = np.clip(np.searchsorted(h, fine, side="right") - 1, 0, max(len(h) - 2, 0))
        right = np.minimum(left + 1, len(h) - 1)
        tropical = ~g["nature"].isin(["ET", "DS"]).to_numpy()
        at_fix = h[left] == fine
        keep = ((h[right] - h[left] <= 12) & tropical[left] & tropical[right]) | (at_fix & tropical[left])
        w = g["wind"].to_numpy(float)
        out.append(pd.DataFrame({"sid": sid, "name": g["name"].iloc[0], "time": g["time"].iloc[0] + pd.to_timedelta(fine, unit="h"),
                                 "lat": np.interp(fine, h, g["lat"].to_numpy(float)), "lon": np.interp(fine, h, lon) % 360,
                                 "wind": np.interp(fine, h, w) if len(h) > 1 else np.full(fine.size, w[0])})[keep])
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------- distances on the grid

def around(lat0: float, lon0: float, r_km: float) -> tuple[np.ndarray, np.ndarray]:
    """Cells within r_km of a point: flat index into SHAPE and distance in km. Works across 0 and 180 degrees."""
    dlat = r_km / 111.0 + 0.25
    iy = np.flatnonzero(np.abs(LAT - lat0) <= dlat)
    if not iy.size:
        return np.empty(0, int), np.empty(0)
    half = min(dlat / max(np.cos(np.radians(min(abs(lat0) + dlat, 89.0))), 0.05), 180.0)
    k = np.arange(int(np.floor((lon0 - half) / 0.25)), int(np.ceil((lon0 + half) / 0.25)) + 1)
    ix = np.unique(k % LON.size)
    p = np.pi / 180
    a = (np.sin((LAT[iy, None] - lat0) * p / 2) ** 2
         + np.cos(LAT[iy, None] * p) * np.cos(lat0 * p) * np.sin((LON[None, ix] - lon0) * p / 2) ** 2)
    d = 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    r, c = np.nonzero(d <= r_km)
    return iy[r] * LON.size + ix[c], d[r, c]


def reached(t: pd.DataFrame, r_km: float = NEAR_KM, step_h: int = 6) -> np.ndarray:
    """Cells within r_km of a storm of at least 34 kt (a position every few hours is enough for so wide a circle)."""
    out = np.zeros(SHAPE[0] * SHAPE[1], bool)
    use = t[(t["wind"] >= MIN_WIND_KT) & (t["time"].dt.hour % step_h == 0) & (t["lat"].abs() < 44)]
    for la, lo in zip(use["lat"], use["lon"]):
        out[around(la, lo, r_km)[0]] = True
    return out.reshape(SHAPE)


def kept(cfg: Config) -> np.ndarray:
    """The cells stored on disk: 5 to 40 degrees from the equator, reached by a storm since 1980. Land is dropped later."""
    f = OUT / "kept_cells.npy"
    if not f.exists():
        m = reached(tracks(cfg))
        far = (np.abs(LAT) >= LAT_RANGE[0]) & (np.abs(LAT) <= LAT_RANGE[1])
        OUT.mkdir(parents=True, exist_ok=True)
        np.save(f, m & far[:, None])
    return np.load(f)


def basin_of(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Index into BASINS for every place, -1 outside all. Central America parts the Eastern Pacific from the Atlantic."""
    out = np.full(np.broadcast(lat, lon).shape, -1)
    lat, lon = np.broadcast_arrays(np.asarray(lat, float), np.asarray(lon, float))
    for i, (s, n, w, e) in enumerate(BASINS.values()):
        out[(lat >= s) & (lat <= n) & (lon >= w) & (lon < e)] = i
    names = list(BASINS)
    # the land bridge from Mexico to Panama: Pacific south-west of this line, Atlantic north-east of it
    x, y = np.array([255.0, 262.0, 268.5, 275.0, 277.5, 280.0, 285.0]), np.array([22.0, 17.8, 15.5, 11.5, 8.8, 8.5, 8.0])
    both = (lat >= 5) & (lat <= 40) & (lon >= 255) & (lon < 285)
    pacific = lat < np.interp(lon, x, y)
    out[both] = np.where(pacific[both], names.index("Eastern Pacific"), names.index("North Atlantic"))
    return out


if __name__ == "__main__":
    c = load_config(None)
    m = kept(c)
    t = tracks(c)
    strong = t[t["wind"] >= MIN_WIND_KT]
    print(f"{strong['sid'].nunique():,} storms of at least 34 kt since 1980, {m.sum():,} cells kept (land not yet dropped)")
    la, lo = np.meshgrid(LAT, LON, indexing="ij")
    b = basin_of(la, lo)
    for i, n in enumerate(BASINS):
        print(f"  {n}: {int((m & (b == i)).sum()):,} cells")
