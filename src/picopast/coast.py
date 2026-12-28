"""Coastline for the maps: Natural Earth 1:10m land and islands (public domain), cut to our seas by
``scripts/make_coastline.py``. No country borders are drawn."""

from __future__ import annotations

from functools import lru_cache
from importlib import resources

import numpy as np

LAND, SHORE = "#dcdad3", "#5f5e58"


@lru_cache(maxsize=1)
def rings() -> list[tuple[np.ndarray, bool]]:
    """[(points as (lon, lat), is it a lake)]."""
    with (resources.files("picopast.resources") / "coast" / "coast_10m.npz").open("rb") as f, np.load(f) as z:
        xy, size, hole = z["xy"], z["size"], z["hole"]
    return [(p, bool(h)) for p, h in zip(np.split(xy, np.cumsum(size)[:-1]), hole)]


def draw(ax, land: str = LAND, shore: str = SHORE, width: float = 0.5, zorder: float = 5) -> None:
    """Fill the land and draw its shore on a longitude-latitude axis."""
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    points, codes = [], []
    for p, _ in rings():
        points.append(np.vstack([p, p[:1]]))
        codes.append(np.r_[Path.MOVETO, np.full(len(p) - 1, Path.LINETO), Path.CLOSEPOLY])
    ax.add_patch(PathPatch(Path(np.concatenate(points), np.concatenate(codes)), fc=land, ec=shore, lw=width,
                           joinstyle="round", zorder=zorder))
