"""Ship counts found on 28 December 2026, from the satellite years (``docs/accuracy_preregistration.md``, Part A).

* **SeaFlow v2.0** (Zenodo 25534888, CC BY 4.0): an underway flow cytometer at about 5 m. Five of its cruises fall in the
  PACE years; TN444 (May-June 2025) crossed the Bay of Bengal.
* **I09N, 2016** (BCO-DMO 723191): bottles along 95 E and through the Bay of Bengal. The station dates come from CCHDO.
* **Eastern Indian Ocean, spring 2015, 2016 and 2019**: tables the authors put in their public repositories. Those carry no
  licence, so the tables are read from there and are never copied into git. Their date column is a spreadsheet
  fill-down, so these stations have a place but no day.

Every file is checked against the SHA-256 it had when the rules were written. Counts are cells/mL throughout.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import requests

from picopast.config import Config
from picopast.insitu import schema

ECOLOGY = "https://raw.githubusercontent.com/Picophytoplankton/Ecology-and-Evolution/master"
SEAS = ("https://raw.githubusercontent.com/Picophytoplankton/"
        "picophytoplankton-among-the-Yellow-Sea-Indian-Ocean-and-Pacific-Ocean/main")
#: name -> (path under data/insitu/new_counts, address, SHA-256)
FILES = {
    "seaflow": ("seaflow/SeaFlow_dataset_v2.0.xlsx",
                "https://zenodo.org/api/records/25534888/files/SeaFlow_dataset_v2.0.xlsx/content",
                "ec807f2fa2d13d0b63b225805c05d643d3400e630aee7b6597283300d1dea31e"),
    "i09n": ("i09n/IO_Phytoplankton.csv", "https://datadocs.bco-dmo.org/file/m77kmqEF6D2r4V/IO_Phytoplankton.csv",
             "238b2eae54df5a0d4f6fd228b4d9cbfbfe014d2d9e3bec6c21b04bdd42ed2221"),
    "i09n_stations": ("i09n_stations/33RR20160321_hy1.csv", "https://cchdo.ucsd.edu/data/13735/33RR20160321_hy1.csv",
                      "ed9f5892c65e82bab6bba1a0f7dde328e81630b30d9c3ba172d80c3f65955efc"),
    "spring_2015": ("spring_2015/2015_pico_data.xlsx", f"{ECOLOGY}/2015%20pico%20data.xlsx",
                    "fd09051da35654b7a3df4b2d0ca5113907f5b05f2c796d798ab741ad8796f065"),
    "spring_2016": ("spring_2016/2016_pico_data.xls", f"{ECOLOGY}/2016%20pico%20data.xls",
                    "1529f03a5ff46285d6664ebee6b54808cf80d038c371806a6bc3d696bfc82785"),
    "spring_2019": ("spring_2019/All_Data.xls", f"{SEAS}/All%20Data.xls",
                    "b09877025e9f52f72e3d9666ff3de1042c58660814d1ff85fed91b1000b728bc"),
}
#: the SeaFlow cruises that sailed after PACE began to deliver data (5 March 2024)
PACE_CRUISES = ("TN440", "TN444", "TARA26", "TN448", "TN450")
#: spring cruises: sheet, columns of the three groups, multiplier, first and last day at sea
SPRING = {
    "Eastern Indian Ocean 2015": ("spring_2015", "ODV+200M", {"pro": "Pro", "syn": "Syn", "peuk": "Euk"},
                                  ("2015-03-15", "2015-05-18")),
    "Eastern Indian Ocean 2016": ("spring_2016", "ODV", {"pro": "Pro", "syn": "Syn", "peuk": "Euks"},
                                  ("2016-03-20", "2016-05-12")),
    "Eastern Indian Ocean 2019": ("spring_2019", "All data", {"pro": "Pro", "syn": "Syn", "peuk": "PEus"},
                                  ("2019-03-20", "2019-06-06")),
}
I09N = "I09N 2016"
#: two I09N stations 370 km apart carry identical counts: a copying slip in the archive, and no way to tell whose they are
I09N_TWINS = (153, 158)
CELLS = {g: f"{g}_cells_ml" for g in ("pro", "syn", "peuk")}


def folder(cfg: Config) -> Path:
    return cfg.path("insitu") / "new_counts"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(cfg: Config, names=None) -> dict[str, Path]:
    """Download what is missing, check every file, and return name -> path."""
    out = {}
    for name in names or FILES:
        rel, url, want = FILES[name]
        path = folder(cfg) / rel
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            part = path.with_name(path.name + ".part")
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                with part.open("wb") as f:
                    for block in r.iter_content(1 << 20):
                        f.write(block)
            part.rename(path)
        if _sha256(path) != want:
            raise ValueError(f"{path} is not the file the rules were written for (SHA-256 differs); look at it before using it")
        out[name] = path
    return out


def seaflow(cfg: Config) -> pd.DataFrame:
    """The five PACE-era cruises, one row per three-minute sample."""
    source = fetch(cfg, ["seaflow"])["seaflow"]
    cache = source.with_name("pace_cruises.parquet")
    if cache.exists():
        return pd.read_parquet(cache)
    d = pd.read_excel(source, sheet_name="data", engine="calamine")
    d = d[d["cruise"].isin(PACE_CRUISES)]
    out = schema.standardise(pd.DataFrame({
        "source": "seaflow", "dataset_id": "10.5281/zenodo.25534888", "cruise": d["cruise"], "station": None,
        "time_utc": pd.to_datetime(d["time"]), "lat": d["lat"], "lon": d["lon"], "depth_m": d["depth"],
        "pro_cells_ml": 1000 * d["abundance_prochloro"],                      # the file counts cells per microlitre
        "syn_cells_ml": 1000 * d["abundance_synecho"], "peuk_cells_ml": 1000 * d["abundance_picoeuk"],
        "method": "SeaFlow underway flow cytometer", "url": "https://zenodo.org/records/25534888"}))
    out.to_parquet(cache, index=False)
    return out


def i09n(cfg: Config) -> pd.DataFrame:
    """I09N 2016 with each station's date; the two stations with identical counts are left out."""
    p = fetch(cfg, ["i09n", "i09n_stations"])
    d = pd.read_csv(p["i09n"], na_values=["nd"])
    first = next(i for i, line in enumerate(p["i09n_stations"].open()) if line.startswith("EXPOCODE"))
    h = pd.read_csv(p["i09n_stations"], skiprows=first, low_memory=False).iloc[1:]          # row 0 holds the units
    h = h.assign(station=pd.to_numeric(h["STNNBR"], errors="coerce")).dropna(subset=["station"])
    where = h.assign(la=pd.to_numeric(h["LATITUDE"]), lo=pd.to_numeric(h["LONGITUDE"]),
                     day=h["DATE"].astype(float).astype(int).astype(str)).groupby("station").agg(
                         la=("la", "mean"), lo=("lo", "mean"), day=("day", "min"))
    d = d[~d["station"].isin(I09N_TWINS)].join(where, on="station")
    if not ((d["latitude"] - d["la"]).abs().max() < 0.05 and (d["longitude"] - d["lo"]).abs().max() < 0.05):
        raise ValueError("station numbers of the two I09N files do not point to the same places")
    return schema.standardise(pd.DataFrame({
        "source": "bcodmo", "dataset_id": "723191", "cruise": I09N, "station": d["station"].astype(str),
        "time_utc": pd.to_datetime(d["day"], format="%Y%m%d"), "lat": d["latitude"], "lon": d["longitude"], "depth_m": d["depth"],
        "pro_cells_ml": d["prochlorococcus"], "syn_cells_ml": d["synechococcus"], "peuk_cells_ml": d["picoeukaryotes"],
        "method": "flow cytometry", "url": "https://www.bco-dmo.org/dataset/723191"}))


def spring(cfg: Config, cruise: str) -> pd.DataFrame:
    """One of the three spring cruises; no usable date, so ``time_utc`` is empty."""
    name, sheet, cols, _ = SPRING[cruise]
    d = pd.read_excel(fetch(cfg, [name])[name], sheet_name=sheet, engine="calamine")
    if name == "spring_2019":
        d = d[d["Cruise"].astype(str).str.strip() == "2019EIO"]            # the sheet also holds the Pacific and the Yellow Sea

    def column(start: str) -> pd.Series:
        return pd.to_numeric(d[next(c for c in d.columns if c.startswith(start))], errors="coerce")

    return schema.standardise(pd.DataFrame({
        "source": "authors' repository", "dataset_id": name, "cruise": cruise, "station": d["station"].astype(str).str.strip(),
        "time_utc": pd.NaT, "lat": column("Latitude"), "lon": column("Longitude"), "depth_m": column("Depth"),
        **{CELLS[g]: pd.to_numeric(d[c], errors="coerce") for g, c in cols.items()},
        "method": "flow cytometry", "url": "https://github.com/Picophytoplankton"}))


def record_years(cfg: Config) -> pd.DataFrame:
    """The four cruises of 2015-2019, one row per station: its shallowest bottle with counts."""
    out = []
    for d, deepest in ((i09n(cfg), 25.0), *((spring(cfg, c), 10.0) for c in SPRING)):
        d = d[d["depth_m"] <= deepest].sort_values("depth_m")
        out.append(d.groupby("station", as_index=False).first())
    return pd.concat(out, ignore_index=True)[schema.COLUMNS]


def ship_chlorophyll(cfg: Config) -> pd.DataFrame:
    """Chlorophyll from the same tables and bottles as ``record_years`` (cruise, station, chl_ship)."""
    d = pd.read_csv(fetch(cfg, ["i09n"])["i09n"], na_values=["nd"])
    out = [pd.DataFrame({"cruise": I09N, "station": d["station"].astype(str), "depth_m": d["depth"], "chl_ship": d["chlorophyll_a"]})
           [lambda z: z["depth_m"] <= 25]]
    for cruise, (name, sheet, _, _) in SPRING.items():
        d = pd.read_excel(fetch(cfg, [name])[name], sheet_name=sheet, engine="calamine")
        depth, chl = (next(c for c in d.columns if c.lower().startswith(k)) for k in ("depth", ("chl", "total chl")))
        z = pd.DataFrame({"cruise": cruise, "station": d["station"].astype(str).str.strip(),
                          "depth_m": pd.to_numeric(d[depth], errors="coerce"), "chl_ship": pd.to_numeric(d[chl], errors="coerce")})
        out.append(z[z["depth_m"] <= 10])
    z = pd.concat(out).dropna().sort_values("depth_m")
    return z.groupby(["cruise", "station"], as_index=False).first()[["cruise", "station", "chl_ship"]]
