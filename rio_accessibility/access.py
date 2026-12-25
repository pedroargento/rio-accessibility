"""Validate reviewed public beach approaches against the pinned walking graph."""

from collections import defaultdict
import csv
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

from shapely.geometry import Point, shape

from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.network import walk_edges
from rio_accessibility.walking import nearest, unique_records


def checked_path(row, nodes, ways, edges, outline):
    """Require a continuous mapped approach from another way to the shore."""
    way = ways[row["way_id"]]
    start, end = row["start_node"], row["node"]
    ids = refs(way)
    if ids.index(start) > ids.index(end):
        ids.reverse()
    path = ids[ids.index(start):ids.index(end) + 1]
    if len(path) < 2 or not outline.covers(Point(coordinates(nodes[end]))):
        raise ValueError("approach must end on the reviewed outline")
    if outline.covers(Point(coordinates(nodes[start]))):
        raise ValueError("approach must start outside the beach interior")
    if not any(a == start and b not in path and link != row["way_id"]
               for (a, b), (_, link) in edges.items()):
        raise ValueError("approach lacks a connection to another walkable way")
    if outline.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ValueError("an entrance needs a beach outline")
    outline_type, osm_id = row["outline_id"].split("/")
    if outline_type != "way":
        raise ValueError("review multipolygon entrances separately")
    for element in [ways[osm_id], way, *(nodes[key] for key in path)]:
        info = tags(element)
        if info.get("barrier") or {info.get("foot"), info.get("access")} & {
            "no", "private", "customers", "permit", "destination", "military"
        }:
            raise ValueError("review restricted approach or barrier")
        if any(key in info for key in ("opening_hours", "access:conditional", "foot:conditional")):
            raise ValueError("review operating restrictions")
    for a, b in zip(path, path[1:]):
        if (a, b) not in edges or edges[a, b][1] != row["way_id"]:
            raise ValueError("approach does not follow the reviewed walking way")
    return coordinates(nodes[end])


def apply_access(beaches, features, raw, sources, walking):
    """Default every beach to unknown and require evidence for positive access."""
    for beach in beaches.values():
        beach.update(access="unknown", entrance_ids=[])
    for feature in features.values():
        props = feature["properties"]
        props["access_status"] = "unknown"
        if props["review_decision"] == "restricted":
            props["access_status"] = "closed"
            if props["beach_id"]:
                beaches[props["beach_id"]]["access"] = "closed"

    with Path("config/beach-entrances.csv").open(encoding="utf-8") as stream:
        entries = unique_records(csv.DictReader(stream), "entrance_id")
    for source_id in sorted({row["source_id"] for row in entries.values()}):
        root = ElementTree.parse(raw / sources[source_id]["filename"])
        nodes = {node.get("id"): node for node in root.findall("node")}
        ways = {way.get("id"): way for way in root.findall("way")}
        edges = walk_edges(ways, nodes, walking["speed_kmh"] * 1000 / 60, walking)
        reverse = defaultdict(list)
        for (a, b), (cost, _) in edges.items():
            reverse[b].append((a, cost))
        for row in entries.values():
            if row["source_id"] != source_id:
                continue
            beach = beaches[row["beach_id"]]
            feature = features[row["outline_id"]]
            props = feature["properties"]
            date.fromisoformat(row["review_date"])
            if (source_id not in props["source_ids"] or props["beach_id"] != row["beach_id"]
                    or row["segment_id"] not in beach["station_codes"]
                    or not row["public_evidence"].startswith("https://")
                    or beach["access"] == "closed" or beach["shoreline_check"] != "consistent"
                    or "station_assignment_hold" in beach):
                raise ValueError(f"review entrance evidence for {row['entrance_id']}")
            outline = shape(feature["geometry"])
            lon, lat = checked_path(row, nodes, ways, edges, outline)
            row.update(access="verified", longitude=lon, latitude=lat, connector_minutes=0)
            reachable = nearest(reverse, [row])
            row["reachable_network_nodes"] = len(reachable)
            row["approach_walk_minutes"] = round(reachable[row["start_node"]][0], 3)
            props["access_status"] = "verified"
            beach["access"] = "verified"
            beach["entrance_ids"].append(row["entrance_id"])
    return list(entries.values())
