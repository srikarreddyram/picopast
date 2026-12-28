"""Cut Natural Earth's 1:10m land and minor islands (public domain) to the project's seas and pack them as one small file.

    python scripts/make_coastline.py ne_10m_land.geojson ne_10m_minor_islands.geojson

Source: https://github.com/nvkelso/natural-earth-vector (geojson folder). No country borders are used.
Writes src/picopast/resources/coast/coast_10m.npz, read by picopast.coast.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

BOX = (46.0, 128.0, -4.0, 29.0)          # lon, lon, lat, lat: wider than any map we draw
OUT = Path(__file__).resolve().parents[1] / "src" / "picopast" / "resources" / "coast" / "coast_10m.npz"


def clip(ring: np.ndarray, axis: int, at: float, keep_above: bool) -> np.ndarray:
    """One step of the Sutherland-Hodgman clip: the part of a closed ring on one side of a line."""
    if len(ring) == 0:
        return ring
    side = ring[:, axis] >= at if keep_above else ring[:, axis] <= at
    out = []
    for i in range(len(ring)):
        a, b, ia, ib = ring[i - 1], ring[i], side[i - 1], side[i]
        if ia != ib:
            out.append(a + (b - a) * (at - a[axis]) / (b[axis] - a[axis]))
        if ib:
            out.append(b)
    return np.array(out).reshape(-1, 2)


def rings(path: str):
    for f in json.loads(Path(path).read_text())["features"]:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            for k, ring in enumerate(poly):
                yield np.array(ring, float)[:, :2], k > 0      # the first ring is the outline, the others are lakes


def main(paths: list[str]) -> None:
    parts, holes = [], []
    for path in paths:
        for ring, hole in rings(path):
            if (ring[:, 0].max() < BOX[0] or ring[:, 0].min() > BOX[1] or ring[:, 1].max() < BOX[2]
                    or ring[:, 1].min() > BOX[3]):
                continue
            for axis, at, above in ((0, BOX[0], True), (0, BOX[1], False), (1, BOX[2], True), (1, BOX[3], False)):
                ring = clip(ring, axis, at, above)
            if len(ring) >= 3:
                parts.append(ring.astype(np.float32))
                holes.append(hole)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, xy=np.concatenate(parts), size=np.array([len(p) for p in parts]), hole=np.array(holes))
    print(f"{len(parts)} outlines, {sum(map(len, parts)):,} points, {OUT.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main(sys.argv[1:])
