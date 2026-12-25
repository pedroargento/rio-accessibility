"""Build the candidate beach register and OSM shoreline review layer."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import subprocess
import tomllib
from xml.etree import ElementTree

import geopandas as gpd
from shapely import polygonize_full, union_all
from shapely.geometry import LineString, Point, Polygon, mapping

from rio_accessibility.access import apply_access
from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.bay_inventory import export_stations
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.network import walk_edges


WEB_LEADS = {
    "uff-itaoca": "https://pgta.uff.br/wp-content/uploads/sites/249/2020/06/pgta-024.francisco-tavares-filho.pdf#page=49",
    "cbg-paqueta": "https://comitebaiadeguanabara.org.br/wp-content/uploads/2023/01/PF05-v02-Final-Lagoa-Rodrigo-de-Freitas.pdf#page=126",
    "inea-ilha-ramos-2024-06-05": "https://www.inea.rj.gov.br/wp-content/uploads/2024/06/Ilha-do-Governador-e-Ramos-05-06-24.pdf#page=1",
    "sg-pedrinhas": "https://www.saogoncalo.rj.gov.br/obras-na-orla-da-praia-das-pedrinhas-entram-em-reta-final/",
}
OSM_SOURCES = (
    "osm-flamengo-vermelha-corridor", "osm-niteroi-piratininga-walk",
    "osm-shore-ilha-ramos", "osm-shore-mage-paqueta", "osm-shore-sao-goncalo",
)


def register(rows, stations):
    beaches, codes, ways = {}, {}, {}
    for row in rows:
        key = row["beach_id"]
        if not key or key in beaches or row["area"] not in {"bay", "alternative", "review"}:
            raise ValueError(f"invalid or duplicate beach {key}")
        if not re.fullmatch(r"\d{7}", row["municipality_ibge"]):
            raise ValueError(f"invalid municipality for {key}")
        beach = {**row, "station_codes": row["station_codes"].split(),
                 "osm_way_ids": row["osm_way_ids"].split(), "located_station_ids": []}
        beach["osm_relation_ids"] = row.get("osm_relation_ids", "").split()
        for field, index in (("station_codes", codes), ("osm_way_ids", ways), ("osm_relation_ids", ways)):
            for identifier in beach[field]:
                if field == "osm_relation_ids":
                    identifier = f"relation/{identifier}"
                if identifier in index:
                    raise ValueError(f"duplicate {field} assignment for {identifier}")
                index[identifier] = key
        beaches[key] = beach
    for point in stations:
        props = point["properties"]
        key = props["beach_id"]
        beach = beaches[key]
        if (codes.get(props["campaign_code"]) != key or beach["area"] != props["treatment_area"]
                or beach["municipality_ibge"] != props["municipality_ibge"]):
            raise ValueError(f"station crosswalk mismatch for {point['id']}")
        beach["located_station_ids"].append(point["id"])
    return beaches, ways


def transect_side(points, settings):
    """Screen all vertices against the oriented line through the two forts."""
    west, east = settings["bay_mouth_west"], settings["bay_mouth_east"]
    dx, dy = east["lon"] - west["lon"], east["lat"] - west["lat"]
    offsets = [dx * (lat - west["lat"]) - dy * (lon - west["lon"]) for lon, lat in points]
    if min(offsets) > 0:
        return "north"
    if max(offsets) < 0:
        return "south"
    return "crosses_or_touches"


def relation_outline(item, ways, nodes):
    """Join outer way fragments and subtract closed inner rings."""
    lines = {"outer": [], "inner": []}
    boundary = set()
    if tags(item).get("type") != "multipolygon":
        raise ValueError("expected a beach multipolygon")
    for member in item.findall("member"):
        role = member.get("role")
        if member.get("type") != "way" or role not in lines:
            raise ValueError("unsupported beach relation member")
        ids = refs(ways[member.get("ref")])
        lines[role].append(LineString([coordinates(nodes[node]) for node in ids]))
        if role == "outer":
            boundary.update(ids)
    parts = {}
    for role, segments in lines.items():
        polygons, cuts, dangles, invalid = polygonize_full(segments)
        if any(not extra.is_empty for extra in (cuts, dangles, invalid)):
            raise ValueError(f"incomplete {role} ring in relation {item.get('id')}")
        parts[role] = union_all(list(polygons.geoms))
    outer, inner = parts["outer"], parts["inner"]
    if not inner.is_empty and not outer.contains(inner):
        raise ValueError("beach hole outside outer boundary")
    return outer.difference(inner), boundary


def merge_feature(index, feature):
    key = feature["id"]
    props = feature["properties"]
    if key not in index:
        props["source_ids"] = [props["source_id"]]
        index[key] = feature
        return
    previous = index[key]
    stored = previous["properties"]
    if previous["geometry"] != feature["geometry"] or stored["name"] != props["name"]:
        raise ValueError(f"conflicting shoreline snapshots for {key}")
    stored["source_ids"].append(props["source_id"])
    stored["shared_walk_nodes"] = sorted(set(stored["shared_walk_nodes"]).union(props["shared_walk_nodes"]))


def shoreline(path, source_id, study, links):
    root = ElementTree.parse(path).getroot()
    if root.find("remark") is not None:
        raise ValueError(f"Overpass returned a remark for {source_id}")
    nodes = {node.get("id"): node for node in root.findall("node")}
    ways = {way.get("id"): way for way in root.findall("way")}
    walking = study["walking"]
    edges = walk_edges(ways, nodes, walking["speed_kmh"] * 1000 / 60, walking)
    active = {node for pair in edges for node in pair}
    for item in root:
        if tags(item).get("natural") != "beach":
            continue
        key = item.get("id")
        if item.tag == "way":
            ring = refs(item)
            if ring[0] != ring[-1]:
                raise ValueError(f"open beach geometry {key}")
            points = [coordinates(nodes[node]) for node in ring]
            geometry = Polygon(points)
            if not geometry.is_valid or geometry.is_empty:
                raise ValueError(f"invalid polygon {key}")
            shared = sorted(active.intersection(ring))
            beach = links.get(key)
        elif item.tag == "relation":
            geometry, boundary = relation_outline(item, ways, nodes)
            if not geometry.is_valid or geometry.is_empty:
                raise ValueError(f"invalid beach relation {key}")
            points = [coordinates(nodes[node]) for node in boundary]
            shared = sorted(active.intersection(boundary))
            beach = links.get(f"relation/{key}")
        elif item.tag == "node":
            points = [coordinates(item)]
            geometry = Point(points[0])
            shared, beach = [], None
        else:
            raise ValueError(f"review unsupported beach element {item.tag}/{key}")
        yield {
            "type": "Feature", "id": f"{item.tag}/{key}", "geometry": mapping(geometry),
            "properties": {
                "source_id": source_id, "beach_id": beach, "name": tags(item).get("name"),
                "transect_side": transect_side(points, study["destinations"]),
                "shared_walk_nodes": shared, "access_status": "unverified",
            },
        }


def station_checks(stations, features, metric_crs):
    """Report nearest available outlines for review without assigning identities."""
    outlines = [item for item in features if item["geometry"]["type"] in {"Polygon", "MultiPolygon"}]
    if not outlines or not stations:
        return []
    polygons = gpd.GeoDataFrame.from_features(
        outlines, crs="EPSG:4326"
    ).to_crs(metric_crs).geometry
    points = gpd.GeoDataFrame.from_features(stations, crs="EPSG:4326").to_crs(metric_crs).geometry
    checks = []
    for station, point in zip(stations, points, strict=True):
        distances = polygons.distance(point)
        for index in distances[distances == distances.min()].index:
            match = outlines[index]
            checks.append({
                "station_id": station["id"], "beach_id": station["properties"]["beach_id"],
                "nearest_outline": match["id"], "osm_name": match["properties"]["name"],
                "distance_m": round(float(distances[index]), 1),
                "same_beach_link": match["properties"]["beach_id"] == station["properties"]["beach_id"],
            })
    return checks


def build(raw, output):
    study = tomllib.loads(Path("config/study.toml").read_text())
    manifest = tomllib.loads(Path("config/sources.toml").read_text())
    sources = {row["id"]: row for row in manifest["source"]}
    with Path("config/bay-stations.csv").open(encoding="utf-8") as stream:
        stations = export_stations(csv.DictReader(stream))["features"]
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        beaches, links = register(csv.DictReader(stream), stations)
    expected = defaultdict(set)
    for beach in beaches.values():
        expected[beach["source_id"]].update(beach["station_codes"])
    evidence = {}
    by_id = {}
    for key in sorted(set(expected) | set(OSM_SOURCES)):
        if key in WEB_LEADS:
            evidence[key] = {"url": WEB_LEADS[key], "verification": "manual_web_review"}
            continue
        source = sources[key]
        path = raw / source["filename"]
        checked = inspect_snapshot(path, source)
        evidence[key] = {"url": source["url"], "sha256": checked["sha256"]}
        if key in OSM_SOURCES:
            for feature in shoreline(path, key, study, links):
                merge_feature(by_id, feature)
        else:
            text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], encoding="utf-8")
            codes = set(re.findall(r"\b[A-Z]{2}\d{3,4}\b", text))
            if codes != expected[key]:
                raise ValueError(f"review station codes for {key}: {codes ^ expected[key]}")
    with Path("config/shore-review.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            props = by_id[row["osm_id"]]["properties"]
            props["review_number"] = row["number"]
            props["review_decision"] = row["decision"]
            if row["decision"] == "name_conflict" and props["beach_id"]:
                beaches[props["beach_id"]]["station_assignment_hold"] = row["evidence"]
    features = list(by_id.values())
    missing = set(links) - {key.removeprefix("way/") for key in by_id}
    if missing:
        raise ValueError(f"missing OSM beach ways {missing}")
    for feature in features:
        props = feature["properties"]
        if props["beach_id"]:
            beach = beaches[props["beach_id"]]
            beach.setdefault("transect_sides", []).append(props["transect_side"])
    for beach in beaches.values():
        sides = set(beach.get("transect_sides", []))
        expected_side = {"bay": "north", "alternative": "south"}.get(beach["area"])
        beach["shoreline_check"] = "missing_outline"
        if sides:
            beach["shoreline_check"] = "consistent" if sides == {expected_side} else "review"
    entrances = apply_access(beaches, by_id, raw, sources, study["walking"])
    report = {
        "entrances": entrances,
        "review_date": "2026-12-25", "scope": "candidate inventory only",
        "station_outline_checks": station_checks(stations, features, study["study"]["local_metric_crs"]),
        "sources": evidence, "beaches": list(beaches.values()),
        "unlinked_osm_features": [item["id"] for item in features if not item["properties"]["beach_id"]],
    }
    layer = {"type": "FeatureCollection", "attribution": "© OpenStreetMap contributors, ODbL",
             "features": features}
    output.mkdir(parents=True, exist_ok=True)
    for name, data in (("beach-inventory.json", report), ("beach-shoreline-review.geojson", layer)):
        (output / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    build(args.raw, args.output)
