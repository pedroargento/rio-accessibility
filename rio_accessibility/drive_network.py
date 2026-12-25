"""Build the metropolitan driving network from the pinned Geofabrik extract.

Keeps ways that pass the OSMnx 2.2.0 drive filter and touch the 22
municipalities plus the regional buffer. Edges are directed: oneway=yes,
true or 1, roundabouts and motorways run forward only, oneway=-1 runs
backward only, and oneway=no overrides the implied rules. Speeds come from a
numeric maxspeed (km/h, or mph converted), otherwise from the frozen default
for the road type.

Outputs in data/derived/drive-network/:
- nodes.parquet: node_id, lon, lat (EPSG:4326);
- edges.parquet: u, v (directed), length_m, speed_kmh, way_id;
- ways.parquet: way_id, highway;
- network.json: counts, source checksum, OSM timestamp and settings.
"""

import argparse
import json
from pathlib import Path
import re
import tomllib

import numpy as np
import osmium
import pandas as pd
from shapely import contains_xy, prepare

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.flamengo import distance_m
from rio_accessibility.regional_network import components, region_polygon

EXCLUDED_HIGHWAY = {"abandoned", "bridleway", "bus_guideway", "construction", "corridor", "cycleway",
                    "elevator", "escalator", "footway", "no", "path", "pedestrian", "planned", "platform",
                    "proposed", "raceway", "razed", "service", "steps", "track", "busway", "bus_stop"}


def way_drivable(tags):
    """OSMnx 2.2.0 `drive` filter plus its default `access!~private` rule."""
    highway = tags.get("highway")
    if not highway or highway in EXCLUDED_HIGHWAY or tags.get("area") == "yes":
        return False
    if tags.get("motor_vehicle") == "no" or tags.get("motorcar") == "no":
        return False
    if re.search(r"alley|driveway|emergency_access|parking|parking_aisle|private", tags.get("service", "")):
        return False
    return "private" not in tags.get("access", "")


def direction(tags):
    """Return (forward, backward) for a way."""
    oneway = tags.get("oneway", "")
    if oneway in {"yes", "true", "1"}:
        return True, False
    if oneway == "-1":
        return False, True
    if oneway in {"no", "false", "0"}:
        return True, True
    if tags.get("junction") in {"roundabout", "circular"} or tags.get("highway") in {"motorway", "motorway_link"}:
        return True, False
    return True, True


def speed_kmh(tags, defaults):
    value = tags.get("maxspeed", "").split(";")[0].strip()
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(mph)?", value)
    if match:
        speed = float(match.group(1)) * (1.609 if match.group(2) else 1)
        if 5 <= speed <= 130:
            return speed
    return float(defaults.get(tags.get("highway", ""), defaults["road"]))


def extract(path, region, defaults):
    prepare(region)
    west, south, east, north = region.bounds
    locations, edges, highway = {}, {}, {}
    stats = {"highway_ways_read": 0, "drivable_ways_kept": 0, "ways_outside_region": 0,
             "ways_with_missing_locations": 0, "ways_with_posted_speed": 0}
    processor = (osmium.FileProcessor(str(path), osmium.osm.NODE | osmium.osm.WAY)
                 .with_locations("flex_mem")
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
                 .with_filter(osmium.filter.KeyFilter("highway")))
    for way in processor:
        stats["highway_ways_read"] += 1
        tags = dict(way.tags)
        if not way_drivable(tags):
            continue
        try:
            refs = [(n.ref, n.lon, n.lat) for n in way.nodes]
        except osmium.InvalidLocationError:
            stats["ways_with_missing_locations"] += 1
            continue
        lons = np.fromiter((r[1] for r in refs), float, len(refs))
        lats = np.fromiter((r[2] for r in refs), float, len(refs))
        if (lons.max() < west or lons.min() > east or lats.max() < south or lats.min() > north
                or not contains_xy(region, lons, lats).any()):
            stats["ways_outside_region"] += 1
            continue
        stats["drivable_ways_kept"] += 1
        stats["ways_with_posted_speed"] += bool(re.match(r"\d", tags.get("maxspeed", "")))
        highway[way.id] = tags["highway"]
        forward, backward = direction(tags)
        speed = speed_kmh(tags, defaults)
        for (start, lon1, lat1), (end, lon2, lat2) in zip(refs, refs[1:]):
            if start == end:
                continue
            locations[start] = (lon1, lat1)
            locations[end] = (lon2, lat2)
            length = distance_m((lon1, lat1), (lon2, lat2))
            minutes = length / (speed * 1000 / 60)
            for pair, ok in (((start, end), forward), ((end, start), backward)):
                if ok and (pair not in edges or (minutes, way.id) < edges[pair][:2]):
                    edges[pair] = (minutes, way.id, length, speed)
    nodes = pd.DataFrame({"node_id": np.fromiter(locations, np.int64, len(locations))})
    coords = np.array(list(locations.values()))
    nodes["lon"], nodes["lat"] = coords[:, 0], coords[:, 1]
    nodes = nodes.sort_values("node_id", ignore_index=True)
    pairs = np.array(list(edges), dtype=np.int64)
    values = list(edges.values())
    edge_frame = pd.DataFrame({
        "u": pairs[:, 0], "v": pairs[:, 1],
        "length_m": np.round([v[2] for v in values], 3),
        "speed_kmh": np.round([v[3] for v in values], 2),
        "way_id": np.array([v[1] for v in values], dtype=np.int64),
    }).sort_values(["u", "v"], ignore_index=True)
    ways = pd.DataFrame({"way_id": np.fromiter(highway, np.int64, len(highway)),
                         "highway": list(highway.values())}).sort_values("way_id", ignore_index=True)
    return nodes, edge_frame, ways, stats


def build(raw, output):
    study = tomllib.loads(Path("config/study.toml").read_text())
    walking, driving = study["walking"], study["driving"]
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    source = sources[walking["regional_network_source"]]
    path = raw / source["filename"]
    checksum = inspect_snapshot(path, source)["sha256"]
    header = osmium.io.Reader(str(path), osmium.osm.osm_entity_bits.NOTHING).header()
    region = region_polygon(raw, sources, walking["regional_buffer_m"], study["study"]["local_metric_crs"])
    nodes, edges, ways, stats = extract(path, region, driving["default_speed_kmh"])
    sizes = components(nodes, edges)
    folder = output / "drive-network"
    folder.mkdir(parents=True, exist_ok=True)
    nodes.to_parquet(folder / "nodes.parquet", index=False)
    edges.to_parquet(folder / "edges.parquet", index=False)
    ways.to_parquet(folder / "ways.parquet", index=False)
    report = {
        "source": walking["regional_network_source"], "sha256": checksum,
        "osm_timestamp": header.get("osmosis_replication_timestamp"),
        "profile": "osmnx-2.2.0-drive", "buffer_m": walking["regional_buffer_m"],
        **stats, "nodes": len(nodes), "directed_edges": len(edges),
        "directed_length_km": round(edges["length_m"].sum() / 1000, 1),
        "weak_components": int(len(sizes)), "largest_weak_component_share": round(sizes[0] / len(nodes), 4),
    }
    (folder / "network.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    print(json.dumps(build(args.raw, args.output), indent=2))
