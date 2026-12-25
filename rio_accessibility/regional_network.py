"""Build the metropolitan walking network from the pinned Geofabrik extract.

Keeps every way that passes the frozen walking profile (the same predicate
used for the pilot extracts) and has at least one node inside the 22
metropolitan municipalities plus `regional_buffer_m`. Whole ways are kept, so
edges that cross the buffer edge stay intact. Segment lengths use the same
great-circle distance as the pilots.

Outputs in data/derived/walk-network/:
- nodes.parquet: node_id (int64), lon, lat (EPSG:4326, longitude first);
- edges.parquet: u, v (node IDs, one row per direction), length_m, way_id;
- ways.parquet: way_id, highway (for choosing origin nodes on local streets);
- network.json: counts, source checksum, OSM timestamp and settings.
"""

import argparse
import csv
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
from shapely import contains_xy, prepare

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.flamengo import distance_m
from rio_accessibility.network import way_walkable


def region_polygon(raw, sources, buffer_m, metric_crs):
    with Path("config/municipalities.csv").open(encoding="utf-8") as stream:
        codes = {row["municipality_ibge"] for row in csv.DictReader(stream)}
    source = sources["ibge-municipalities-rj"]
    towns = gpd.read_file(f"zip://{raw / source['filename']}")
    towns = towns[towns["CD_MUN"].astype(str).isin(codes)]
    if len(towns) != len(codes):
        raise ValueError("municipality list and IBGE archive disagree")
    region = towns.to_crs(metric_crs).union_all().buffer(buffer_m)
    return gpd.GeoSeries([region], crs=metric_crs).to_crs("EPSG:4326").iloc[0]


def extract(path, region, settings):
    """Return (nodes DataFrame, edges DataFrame, stats) for walkable ways in the region."""
    walkable = way_walkable(settings)
    blocked_nodes = {int(row["id"]) for row in settings.get("manual_blocked_nodes", [])}
    prepare(region)
    west, south, east, north = region.bounds
    locations, edges, highway = {}, {}, {}
    stats = {"highway_ways_read": 0, "walkable_ways_kept": 0, "ways_outside_region": 0,
             "ways_with_missing_locations": 0}
    # Node locations are cached before the filter runs, so nodes must be read
    # even though only ways are used.
    processor = (osmium.FileProcessor(str(path), osmium.osm.NODE | osmium.osm.WAY)
                 .with_locations("flex_mem")
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
                 .with_filter(osmium.filter.KeyFilter("highway")))
    for way in processor:
        stats["highway_ways_read"] += 1
        tags = dict(way.tags)
        if not walkable(way.id, tags):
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
        stats["walkable_ways_kept"] += 1
        highway[way.id] = tags.get("highway", "")
        for (start, lon1, lat1), (end, lon2, lat2) in zip(refs, refs[1:]):
            if start == end or start in blocked_nodes or end in blocked_nodes:
                continue
            locations[start] = (lon1, lat1)
            locations[end] = (lon2, lat2)
            length = distance_m((lon1, lat1), (lon2, lat2))
            for pair in ((start, end), (end, start)):
                # Parallel ways between the same nodes keep the shortest segment,
                # ties broken by way ID as in the pilot builder.
                if pair not in edges or (length, way.id) < edges[pair]:
                    edges[pair] = (length, way.id)
    nodes = pd.DataFrame({"node_id": np.fromiter(locations, np.int64, len(locations))})
    coords = np.array(list(locations.values()))
    nodes["lon"], nodes["lat"] = coords[:, 0], coords[:, 1]
    nodes = nodes.sort_values("node_id", ignore_index=True)
    pairs = np.array(list(edges), dtype=np.int64)
    values = list(edges.values())
    edge_frame = pd.DataFrame({
        "u": pairs[:, 0], "v": pairs[:, 1],
        "length_m": np.round(np.fromiter((v[0] for v in values), float, len(values)), 3),
        "way_id": np.fromiter((v[1] for v in values), np.int64, len(values)),
    }).sort_values(["u", "v"], ignore_index=True)
    ways = pd.DataFrame({"way_id": np.fromiter(highway, np.int64, len(highway)),
                         "highway": list(highway.values())}).sort_values("way_id", ignore_index=True)
    return nodes, edge_frame, ways, stats


def components(nodes, edges):
    """Return the size of each connected component, largest first (union-find)."""
    index = {node: i for i, node in enumerate(nodes["node_id"].tolist())}
    parent = list(range(len(index)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for u, v in zip(edges["u"].tolist(), edges["v"].tolist()):
        a, b = root(index[u]), root(index[v])
        if a != b:
            parent[max(a, b)] = min(a, b)
    counts = np.bincount([root(i) for i in range(len(parent))])
    return np.sort(counts[counts > 0])[::-1]


def build(raw, output):
    study = tomllib.loads(Path("config/study.toml").read_text())
    settings = study["walking"]
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    source = sources[settings["regional_network_source"]]
    path = raw / source["filename"]
    checksum = inspect_snapshot(path, source)["sha256"]
    header = osmium.io.Reader(str(path), osmium.osm.osm_entity_bits.NOTHING).header()
    timestamp = header.get("osmosis_replication_timestamp")

    region = region_polygon(raw, sources, settings["regional_buffer_m"], study["study"]["local_metric_crs"])
    nodes, edges, ways, stats = extract(path, region, settings)
    sizes = components(nodes, edges)
    folder = output / "walk-network"
    folder.mkdir(parents=True, exist_ok=True)
    nodes.to_parquet(folder / "nodes.parquet", index=False)
    edges.to_parquet(folder / "edges.parquet", index=False)
    ways.to_parquet(folder / "ways.parquet", index=False)
    report = {
        "source": settings["regional_network_source"], "sha256": checksum, "osm_timestamp": timestamp,
        "profile": settings["network_profile"], "respect_access_no": settings["respect_access_no"],
        "buffer_m": settings["regional_buffer_m"], "region_bounds": [round(v, 5) for v in region.bounds],
        **stats, "nodes": len(nodes), "directed_edges": len(edges),
        "undirected_length_km": round(edges["length_m"].sum() / 2000, 1),
        "components": int(len(sizes)), "largest_component_nodes": int(sizes[0]),
        "largest_component_share": round(sizes[0] / len(nodes), 4),
    }
    (folder / "network.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    print(json.dumps(build(args.raw, args.output), indent=2))
