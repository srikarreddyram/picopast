"""Recomputes one number of the study from the data file alone: the hospitable water that is missing because of heatwaves on an average day.

    python example.py picoeukaryote_index_north_indian_ocean_2012-2026.nc

Needs numpy and xarray (with netCDF4)."""

import sys

import numpy as np
import xarray as xr

SEASON = np.array([0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 3])          # January-February, March-June, July-August, September-December


def heatwaves(ds: xr.Dataset, days: str = "heatwave_days") -> tuple[float, float]:
    """(share of the study waters in a heatwave, km2 of hospitable water missing because of it), both on an average day."""
    water = ds["study_water"].values == 1
    area, length = ds["cell_area"].values[water], ds["period_days"].values.astype(float)
    # the departure from normal: 1 or 0 now, minus how often the cell is hospitable at this time of year
    departure = ds["hospitable"].values[:, water] - ds["usual_share"].values[ds["slot"].values.astype(int)][:, water]
    in_heatwave = ds[days].values[:, water] / length[:, None]     # share of the days of the period
    hot, normal = in_heatwave >= 0.5, in_heatwave < 0.1
    usable = np.isfinite(departure) & (ds["storm_free"].values[:, water] == 1)
    sea, season = ds["sea"].values[water], SEASON[ds["time"].dt.month.values - 1]
    weight = np.broadcast_to(area, departure.shape)
    missing = 0.0
    for s in (1, 2):                                              # like is compared with like: the same sea and the same season
        for q in range(4):
            here = (sea == s)[None, :] & (season == q)[:, None]
            a, b = (usable & here & m for m in (hot, normal))
            if a.any() and b.any():
                effect = np.average(departure[a], weights=weight[a]) - np.average(departure[b], weights=weight[b])
                missing += effect * (weight * length[:, None])[here & hot].sum()
    return float((weight * length[:, None])[hot].sum() / (area.sum() * length.sum())), float(-missing / length.sum())


if __name__ == "__main__":
    with xr.open_dataset(sys.argv[1]) as data:
        for name, what in (("heatwave_days", "Heatwaves against a fixed normal"), ("heatwave_days_without_trend", "The same without the warming trend")):
            reach, km2 = heatwaves(data, name)
            print(f"{what}: {100 * reach:.1f}% of the study waters on an average day, {km2:,.0f} km2 of hospitable water missing")
