"""Reference layers for the essay maps, from the pinned 1 January 2026 OSM snapshot.

- roads: motorway and trunk ways, taken from the driving network so the maps
  show the roads the model routes on;
- rail: rail, subway and light-rail lines in use (no yards, sidings, spurs,
  disused or abandoned track);
- green: mapped forest and woodland areas of at least 1 km², which explain
  the large uninhabited gaps (Tijuca, Pedra Branca, Gericinó).

Clipped to the metropolitan frame and written to data/derived/reference/ in
EPSG:31983. `uv run python -m rio_accessibility.reference_layers` builds them.
"""

import argparse
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import osmium
import pandas as pd
import shapely
import shapely.wkb
from shapely.geometry import LineString, box

METRIC = "EPSG:31983"
FRAME = (-44.0, -23.15, -42.5, -22.30)
ROADS = ("motorway", "trunk")
RAIL = ("rail", "subway", "light_rail")
RAIL_SERVICE_EXCLUDED = ("yard", "siding", "spur", "crossover")
# Forest and wood only: protected-area boundaries (APAs in particular) take in
# whole urban districts and would shade inhabited land.
GREEN = [("landuse", "forest"), ("natural", "wood")]
GREEN_MIN_KM2 = 1.0


def roads(derived):
    ways = pd.read_parquet(derived / "drive-network" / "ways.parquet")
    edges = pd.read_parquet(derived / "drive-network" / "edges.parquet")
    nodes = pd.read_parquet(derived / "drive-network" / "nodes.parquet").set_index("node_id")
    keep = set(ways.loc[ways["highway"].isin(ROADS), "way_id"])
    edges = edges[edges["way_id"].isin(keep)]
    # Each carriageway pair becomes one stroke at map scale; drop reverse duplicates.
    pairs = edges[["u", "v"]].min(axis=1).astype(str) + "-" + edges[["u", "v"]].max(axis=1).astype(str)
    edges = edges.loc[~pairs.duplicated()]
    a, b = nodes.loc[edges["u"]], nodes.loc[edges["v"]]
    lines = [LineString([(x1, y1), (x2, y2)]) for x1, y1, x2, y2 in
             zip(a["lon"].values, a["lat"].values, b["lon"].values, b["lat"].values)]
    merged = shapely.line_merge(shapely.union_all(lines))
    return gpd.GeoDataFrame({"layer": ["roads"]}, geometry=[merged], crs="EPSG:4326").to_crs(METRIC)


def rail(pbf):
    frame = box(*FRAME)
    lines = []
    processor = (osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
                 .with_locations("flex_mem")
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
                 .with_filter(osmium.filter.KeyFilter("railway")))
    for way in processor:
        tags = dict(way.tags)
        if tags.get("railway") not in RAIL or tags.get("service") in RAIL_SERVICE_EXCLUDED:
            continue
        try:
            coords = [(n.lon, n.lat) for n in way.nodes]
        except osmium.InvalidLocationError:
            continue
        line = LineString(coords)
        if line.intersects(frame):
            lines.append(line)
    merged = shapely.line_merge(shapely.union_all(lines))
    return gpd.GeoDataFrame({"layer": ["rail"]}, geometry=[merged], crs="EPSG:4326").to_crs(METRIC)


def green(pbf):
    frame = box(*FRAME)
    factory = osmium.geom.WKBFactory()
    shapes = []
    processor = (osmium.FileProcessor(str(pbf))
                 .with_areas(osmium.filter.TagFilter(*GREEN))
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA))
                 .with_filter(osmium.filter.TagFilter(*GREEN)))
    for area in processor:
        try:
            shape = shapely.wkb.loads(factory.create_multipolygon(area), hex=True)
        except (RuntimeError, shapely.errors.GEOSException):
            continue
        if shape.intersects(frame):
            shapes.append(shape)
    frame_gdf = gpd.GeoDataFrame(geometry=shapes, crs="EPSG:4326").to_crs(METRIC)
    frame_gdf = frame_gdf[frame_gdf.area >= GREEN_MIN_KM2 * 1e6]
    merged = shapely.union_all(frame_gdf.geometry.make_valid().values)
    return gpd.GeoDataFrame({"layer": ["green"]}, geometry=[merged], crs=METRIC)


def run(raw, derived):
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    pbf = raw / sources["geofabrik-sudeste-2026-01-01"]["filename"]
    out = derived / "reference"
    out.mkdir(parents=True, exist_ok=True)
    report = {"source": "geofabrik-sudeste-2026-01-01", "crs": METRIC, "frame_lonlat": FRAME}
    for name, layer in (("roads", roads(derived)), ("rail", rail(pbf)), ("green", green(pbf))):
        layer.to_parquet(out / f"{name}.parquet")
        geometry = layer.geometry.iloc[0]
        report[name] = ({"km": round(geometry.length / 1000)} if name != "green"
                        else {"km2": round(geometry.area / 1e6)})
    (out / "reference.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    print(json.dumps(run(args.raw, args.derived), indent=2))
