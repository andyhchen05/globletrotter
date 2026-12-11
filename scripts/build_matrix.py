"""Build Globletrotter's distance matrix and country index from Globle's own data.

Replicates Globle's `polygonDistance` (src/util/distance.ts) exactly:
  * points = outer ring of every polygon (holes ignored)
  * distance = min haversine distance over all vertex pairs
  * Earth radius 6,378,137 m (spherical-geometry-js default)
  * hard-coded 0 for Lesotho/South Africa, Vatican/Italy, San Marino/Italy

Usage:
    python scripts/build_matrix.py [raw/country_data.json] [raw/alternate_names.json]

Outputs:
    data/distances_km.npy   197x197 float64 matrix, kilometres
    data/countries.json     names (index order) + accepted spellings
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EARTH_RADIUS_M = 6_378_137
ZERO_PAIRS = [("South Africa", "Lesotho"), ("Italy", "Vatican"), ("Italy", "San Marino")]
NAME_FIELDS = ["NAME", "NAME_LONG", "ADMIN", "ABBREV", "BRK_NAME", "NAME_SORT", "NAME_EN"]


def outer_ring_points(geometry):
    if geometry["type"] == "Polygon":
        polygons = [geometry["coordinates"]]
    elif geometry["type"] == "MultiPolygon":
        polygons = geometry["coordinates"]
    else:
        raise ValueError(f"Unexpected geometry type {geometry['type']}")
    pts = [p for poly in polygons for p in poly[0]]
    return np.asarray(pts, dtype=np.float64)  # columns: lng, lat


def to_unit_vectors(lnglat):
    lng = np.radians(lnglat[:, 0])
    lat = np.radians(lnglat[:, 1])
    return np.column_stack((np.cos(lat) * np.cos(lng), np.cos(lat) * np.sin(lng), np.sin(lat)))


def min_distance_m(u1, u2):
    # Max dot product <=> min central angle. Convert through the chord length,
    # which equals the haversine result and stays precise for tiny distances.
    best_dot = np.max(u1 @ u2.T)
    chord = np.sqrt(max(0.0, 2.0 - 2.0 * best_dot))
    return 2.0 * np.arcsin(min(1.0, chord / 2.0)) * EARTH_RADIUS_M


def normalise(name):
    return " ".join(name.strip().lower().replace("&", "and").split())


def main():
    data_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "raw" / "country_data.json"
    alt_path = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "raw" / "alternate_names.json"

    features = json.loads(data_path.read_text(encoding="utf-8"))["features"]
    features.sort(key=lambda f: f["properties"]["NAME"])
    names = [f["properties"]["NAME"] for f in features]
    n = len(names)
    vectors = [to_unit_vectors(outer_ring_points(f["geometry"])) for f in features]

    dist = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            dist[i, j] = dist[j, i] = min_distance_m(vectors[i], vectors[j]) / 1000.0
    index = {name: i for i, name in enumerate(names)}
    for a, b in ZERO_PAIRS:
        dist[index[a], index[b]] = dist[index[b], index[a]] = 0.0

    # Accepted spellings -> canonical NAME
    aliases = {}
    for f in features:
        p = f["properties"]
        for field in NAME_FIELDS:
            value = p.get(field)
            if value:
                aliases.setdefault(normalise(value), p["NAME"])
                aliases.setdefault(normalise(value.replace(".", "")), p["NAME"])
                aliases.setdefault(normalise(value.replace("-", " ")), p["NAME"])
    alt = json.loads(alt_path.read_text(encoding="utf-8")).get("en-CA", [])
    for pair in alt:
        target = aliases.get(normalise(pair["real"]))
        if target:
            aliases.setdefault(normalise(pair["alternative"]), target)

    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    np.save(out / "distances_km.npy", dist)
    (out / "countries.json").write_text(
        json.dumps({"names": names, "aliases": dict(sorted(aliases.items()))}, indent=1, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Built {n}x{n} matrix -> {out / 'distances_km.npy'}")


if __name__ == "__main__":
    main()
