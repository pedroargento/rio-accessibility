"""Build the bounded Flamengo essay demonstration from pinned local files."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import tomllib
from xml.etree import ElementTree

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.corridor import coordinates, grid_polygons, refs, ring_contains, tags
from rio_accessibility.network import load_walking_settings, walk_edges
from rio_accessibility.flamengo import distance_m, station_screens
from rio_accessibility.flamengo_figures import render
from rio_accessibility.walking import compare, nearest


def make_origins(grid, bounds, street_points, max_displacement):
    west, south, east, north = bounds
    origins, shapes = [], {}
    for cell in grid_polygons(grid, bounds):
        left, bottom, right, top = cell["bounds"]
        center = ((left + right) / 2, (bottom + top) / 2)
        if not (west <= center[0] <= east and south <= center[1] <= north) or cell["residents"] <= 0:
            continue
        candidates = []
        for key, (lon, lat) in street_points.items():
            if left <= lon <= right and bottom <= lat <= top and sum(
                ring_contains(lon, lat, ring) for ring in cell["rings"]
            ) % 2:
                candidates.append((distance_m(center, (lon, lat)), key))
        displacement, node = min(candidates, default=(None, None))
        if displacement is not None and displacement > max_displacement:
            node = None
        origins.append({
            "origin_id": cell["cell_id"], "residents": cell["residents"], "node": node,
            "connector_minutes": 0 if node is not None else None,
            "displacement_m": round(displacement, 1) if displacement is not None else None,
        })
        if cell["cell_id"] in shapes:
            raise ValueError("duplicate cell ID in the origin window")
        shapes[cell["cell_id"]] = cell["rings"]
    if not origins:
        raise ValueError("the configured window contains no occupied grid cells")
    return origins, shapes


def category(route, threshold):
    if route["baseline"]["status"] == "unsnapped":
        return "unresolved"
    baseline, restoration = (route[key]["minutes"] for key in ("baseline", "restoration"))
    if baseline is not None and baseline <= threshold:
        return "already_within"
    if restoration is not None and restoration <= threshold:
        return "newly_within"
    return "outside"


def local_origins(grid_path, config, edges, ways, nodes):
    # Use street or footpath nodes as within-cell origin proxies. Avoid choosing
    # a node that participates only in a major-road centerline.
    local_types = {"residential", "unclassified", "living_street", "footway", "pedestrian", "path"}
    candidate_ids = {
        node
        for pair, (_, way_id) in edges.items()
        if tags(ways[way_id]).get("highway") in local_types
        for node in pair
    }
    west, south, east, north = config["origin_bounds"]
    street_points = {}
    for key in sorted(candidate_ids):
        lon, lat = point = coordinates(nodes[key])
        if west - 0.003 <= lon <= east + 0.003 and south - 0.003 <= lat <= north + 0.003:
            street_points[key] = point
    return make_origins(
        grid_path, config["origin_bounds"], street_points, config["max_origin_displacement_m"]
    )


def build(raw, output):
    config = tomllib.loads(Path("config/flamengo-essay.toml").read_text())
    corridor = tomllib.loads(Path("config/flamengo-vermelha.toml").read_text())
    walking = load_walking_settings()
    config["walking_speed_kmh"] = walking["speed_kmh"]
    manifest = tomllib.loads(Path("config/sources.toml").read_text())["source"]
    sources = {source["id"]: source for source in manifest}
    grid, osm = [sources[key] for key in ("ibge-grid-26", "osm-flamengo-vermelha-corridor")]
    for source in (grid, osm):
        inspect_snapshot(raw / source["filename"], source)
    fl, vr = station_screens(raw)
    root = ElementTree.parse(raw / osm["filename"]).getroot()
    nodes = {node.attrib["id"]: node for node in root.findall("node")}
    ways = {way.attrib["id"]: way for way in root.findall("way")}
    speed = config["walking_speed_kmh"] * 1000 / 60
    edges = walk_edges(ways, nodes, speed, walking)
    active = {node for pair in edges for node in pair}
    origins, shapes = local_origins(raw / grid["filename"], config, edges, ways, nodes)
    entrance_points = {
        "flamengo": corridor["flamengo_node"],
        "vermelha": corridor["vermelha_node"],
    }
    if not set(entrance_points.values()) <= active:
        raise ValueError("a comparison endpoint lacks a routable connection")
    reversed_edges = defaultdict(list)
    for (start, end), (cost, _) in edges.items():
        reversed_edges[end].append((start, cost))
    reachable = nearest(reversed_edges, [
        {"node": node, "connector_minutes": 0, "entrance_id": key}
        for key, node in entrance_points.items()
    ])
    for origin in origins:
        origin["network_status"] = "mapped"
        if origin["node"] is None:
            origin["network_status"] = "no_local_node"
        elif origin["node"] not in reachable:
            origin["network_status"] = "no_path_to_either_endpoint"
            origin["node"] = origin["connector_minutes"] = None
    screens = (fl, vr)
    segments = [
        {"segment_id": screen["station_code"], "in_bay": key == "flamengo",
         "baseline_status": screen["provisional_station_baseline"]}
        for key, screen in zip(entrance_points, screens)
    ]
    dataset = {
        **config,
        "input_label": "occupied IBGE grid cells centered in a Flamengo waterfront window",
        "network_id": osm["sha256"],
        "nodes": [{"node_id": key} for key in sorted(active)],
        "edges": [{"from": a, "to": b, "minutes": value[0]} for (a, b), value in edges.items()],
        "origins": origins,
        "segments": segments,
        "entrances": [
            {"entrance_id": key, "segment_id": segment["segment_id"], "access": "verified",
             "node": node, "connector_minutes": 0}
            for (key, node), segment in zip(entrance_points.items(), segments)
        ],
    }
    result = compare(dataset)
    periods = {"records_2023": ("2023",), "records_2024_2025": ("2024", "2025")}
    historical = {}
    for period, years in periods.items():
        screened_segments = []
        for segment, screen in zip(segments, screens):
            rules = {screen["years"][year]["qualifies"] for year in years}
            status = "unreliable" if False in rules else "unknown" if None in rules else "reliable"
            screened_segments.append({**segment, "baseline_status": status})
        historical[period] = compare({**dataset, "segments": screened_segments})
    historical_routes = {
        period: {route["origin_id"]: route["baseline"] for route in comparison["routes"]}
        for period, comparison in historical.items()
    }
    speed_checks = []
    for alternate_speed in walking["sensitivity_speeds_kmh"]:
        multiplier = config["walking_speed_kmh"] / alternate_speed
        scaled_edges = [{**edge, "minutes": edge["minutes"] * multiplier} for edge in dataset["edges"]]
        speed_checks.append({
            "walking_speed_kmh": alternate_speed,
            "coverage": compare({**dataset, "edges": scaled_edges})["coverage"],
        })
    result.update({
        "origin_bounds": config["origin_bounds"], "walking_speed_kmh": config["walking_speed_kmh"],
        "cells": len(origins), "unresolved_cells": sum(origin["node"] is None for origin in origins),
        "baseline_years": [2023, 2024, 2025],
        "shorter_baseline": {"years": [2024, 2025], "coverage": historical["records_2024_2025"]["coverage"]},
        "historical_comparison": {
            period: {
                "years": list(periods[period]),
                "eligible_entrance_ids": comparison["eligible_entrance_ids"]["baseline"],
                "coverage": [
                    {"threshold_minutes": row["threshold_minutes"], "residents": row["baseline_residents"]}
                    for row in comparison["coverage"]
                ],
            }
            for period, comparison in historical.items()
        },
        "walking_speed_sensitivity": speed_checks,
        "station_years": {screen["station_code"]: screen["years"] for screen in screens},
        "source_sha256": {source["id"]: source["sha256"] for source in (grid, osm)} | fl["source_sha256"],
    })
    features = []
    for route, origin in zip(result["routes"], origins):
        route["category_30min"] = category(route, 30)
        route["displacement_m"] = origin["displacement_m"]
        route["network_status"] = origin["network_status"]
        for period, routes_by_origin in historical_routes.items():
            route[period] = routes_by_origin[route["origin_id"]]
        features.append({
            "type": "Feature", "properties": route,
            "geometry": {"type": "Polygon", "coordinates": shapes[route["origin_id"]]},
        })
    result["walking_settings"] = walking
    output.mkdir(parents=True, exist_ok=True)
    for filename, content in (
        ("flamengo-area-results.json", result),
        ("flamengo-area-cells.geojson", {"type": "FeatureCollection", "features": features}),
    ):
        (output / filename).write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n")
    context = {
        key: [coordinates(nodes[node]) for node in refs(way)]
        for key, way in ways.items() if tags(way).get("highway")
    }
    render(output, config, result, features, context, {
        key: coordinates(nodes[node]) for key, node in entrance_points.items()
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    try:
        build(args.raw, args.output)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
