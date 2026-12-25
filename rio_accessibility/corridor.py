"""Run the Flamengo–Praia Vermelha comparison for four documented sample origins."""

import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import struct
import tomllib
from xml.etree import ElementTree
from zipfile import ZipFile

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.flamengo import distance_m, station_screens
from rio_accessibility.network import load_walking_settings, walk_edges
from rio_accessibility.walking import compare, nearest


def tags(element):
    return {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("tag")}


def refs(way):
    return [node.attrib["ref"] for node in way.findall("nd")]


def coordinates(node):
    return float(node.attrib["lon"]), float(node.attrib["lat"])


def ring_contains(x, y, ring):
    return sum(
        (y1 > y) != (y2 > y) and x < x1 + (x2 - x1) * (y - y1) / (y2 - y1)
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])
    ) % 2


def grid_polygons(path, window):
    """Read polygons touching a small window in one pinned IBGE grid tile."""
    with ZipFile(path) as archive:
        stems = sorted({name[:-4] for name in archive.namelist() if name.lower().endswith(".shp")})
        if len(stems) != 1:
            raise ValueError(f"expected one shapefile in the grid archive, found {stems}")
        stem = stems[0]
        shp = archive.read(stem + ".shp")
        index = archive.read(stem + ".shx")
        dbf = archive.read(stem + ".dbf")
    length, header, width = struct.unpack_from("<IHH", dbf, 4)
    fields, position = {}, 1
    for offset in range(32, header - 1, 32):
        field = dbf[offset:offset + 11].rstrip(b"\x00").decode("ascii")
        size = dbf[offset + 16]
        fields[field] = slice(position, position + size)
        position += size
    if len(index) != 100 + length * 8:
        raise ValueError("grid index and population table have different record counts")
    west, south, east, north = window
    for i, (start, _) in enumerate(struct.iter_unpack(">II", memoryview(index)[100:])):
        offset = 2 * start + 8
        shape, left, bottom, right, top = struct.unpack_from("<i4d", shp, offset)
        if right < west or left > east or top < south or bottom > north:
            continue
        if shape != 5:
            raise ValueError("expected a polygon record in this grid window")
        parts, count = struct.unpack_from("<II", shp, offset + 36)
        data_start = offset + 44 + 4 * parts
        breaks = (*struct.unpack_from(f"<{parts}I", shp, offset + 44), count)
        vertices = list(struct.iter_unpack("<2d", shp[data_start:data_start + count * 16]))
        rings = [vertices[a:b] for a, b in zip(breaks, breaks[1:])]
        row = dbf[header + i * width:header + (i + 1) * width]
        if row[:1] != b" ":
            raise ValueError("deleted population row in the grid window")
        yield {
            "cell_id": row[fields["ID_UNICO"]].strip().decode("ascii"),
            "residents": int(row[fields["TOTAL"]]),
            "bounds": (left, bottom, right, top),
            "rings": rings,
        }


def origin_cells(path, points):
    """Locate selected street points inside distinct census cells."""
    lons, lats = zip(*points.values())
    found = {}
    for cell in grid_polygons(path, (min(lons), min(lats), max(lons), max(lats))):
        for key, (x, y) in points.items():
            if sum(ring_contains(x, y, ring) for ring in cell["rings"]) % 2:
                if key in found:
                    raise ValueError(f"ambiguous grid record at {key}")
                found[key] = (cell["cell_id"], cell["residents"])
    if set(found) != set(points) or len({cell for cell, _ in found.values()}) != len(points):
        raise ValueError(f"sample origins must locate distinct grid cells: {found}")
    return found


def run(raw, output):
    settings = tomllib.loads(Path("config/flamengo-vermelha.toml").read_text())
    walking = load_walking_settings()
    manifest = tomllib.loads(Path("config/sources.toml").read_text())["source"]
    sources = {row["id"]: row for row in manifest}
    grid, osm = [sources[key] for key in ("ibge-grid-26", "osm-flamengo-vermelha-corridor")]
    for source in (grid, osm):
        inspect_snapshot(raw / source["filename"], source)
    # Rebuild checked station summaries from their own pinned inputs for this run.
    fl, vr = station_screens(raw)
    if vr["in_bay"] or vr["station_code"] != "VR000" or fl["station_code"] != "FL004":
        raise ValueError("unexpected station eligibility inputs")

    root = ElementTree.parse(raw / osm["filename"]).getroot()
    nodes = {node.attrib["id"]: node for node in root.findall("node")}
    ways = {way.attrib["id"]: way for way in root.findall("way")}
    beach = ways[settings["vermelha_beach_way"]]
    access = ways[settings["vermelha_access_way"]]
    endpoint = settings["vermelha_node"]
    if tags(beach).get("natural") != "beach" or endpoint not in set(refs(beach)) & set(refs(access)):
        raise ValueError("Praia Vermelha endpoint must join the beach outline and access path")

    speed = walking["speed_kmh"] * 1000 / 60
    edges = walk_edges(ways, nodes, speed, walking)
    used_nodes = {node for pair in edges for node in pair}
    sample = settings["origin"]
    cells = origin_cells(raw / grid["filename"], {row["node"]: coordinates(nodes[row["node"]]) for row in sample})
    origins = [{
        "origin_id": cells[row["node"]][0], "residents": cells[row["node"]][1],
        "node": row["node"], "connector_minutes": 0,
    } for row in sample]
    entrances = [
        {"entrance_id": "flamengo-promenade", "segment_id": "FL004", "access": "verified",
         "node": settings["flamengo_node"], "connector_minutes": 0},
        {"entrance_id": "vermelha-beach-path", "segment_id": "VR000", "access": "verified",
         "node": endpoint, "connector_minutes": 0},
    ]
    if any(row["node"] not in used_nodes for row in origins + entrances):
        raise ValueError("a selected origin or destination is missing from the walking graph")
    paired_input = {
        **settings,
        "input_label": "four selected Flamengo–Botafogo–Urca grid cells",
        "network_id": osm["sha256"],
        "nodes": [{"node_id": node} for node in sorted(used_nodes)],
        "edges": [{"from": a, "to": b, "minutes": cost} for (a, b), (cost, _) in edges.items()],
        "segments": [
            {"segment_id": "FL004", "in_bay": True, "baseline_status": fl["provisional_station_baseline"]},
            {"segment_id": "VR000", "in_bay": False, "baseline_status": vr["provisional_station_baseline"]},
        ],
        "entrances": entrances,
        "origins": origins,
    }
    result = compare(paired_input)
    recent_segments = []
    for segment, screen in zip(paired_input["segments"], (fl, vr)):
        rules = {screen["years"][year]["qualifies"] for year in ("2024", "2025")}
        status = "unreliable" if False in rules else "unknown" if None in rules else "reliable"
        recent_segments.append({**segment, "baseline_status": status})
    recent = compare({**paired_input, "segments": recent_segments})
    result["baseline_period_sensitivity"] = {
        "years": [2024, 2025],
        "segments": recent_segments,
        "coverage": recent["coverage"],
    }

    reverse = defaultdict(list)
    for (a, b), (cost, _) in edges.items():
        reverse[b].append((a, cost))
    features = []
    proxy = {"entrance_id": "botafogo-path-probe", "node": settings["botafogo_proxy_node"],
             "connector_minutes": 0}
    path_way = ways[settings["botafogo_proxy_way"]]
    if proxy["node"] not in used_nodes or proxy["node"] not in refs(path_way) or tags(path_way).get("foot") != "yes":
        raise ValueError("Botafogo probe must lie on the reviewed pedestrian path")
    result["provisional_probe"] = {
        **proxy, "station": "BT001", "access": "sand_access_unverified",
        "included_in_coverage": False,
    }
    for entrance in [*entrances, proxy]:
        next_nodes = {}
        times = nearest(reverse, [entrance], next_nodes)
        for row, origin in zip(sample, result["routes"]):
            current = row["node"]
            origin["name"] = row["name"]
            origin.setdefault("travel_minutes_by_entrance", {})[entrance["entrance_id"]] = (
                round(times[current][0], 3) if current in times else None
            )
            if current not in times:
                continue
            start = current
            path = [start]
            while current != entrance["node"]:
                current = next_nodes[current]
                path.append(current)
            legs = [edges[pair] for pair in zip(path, path[1:])]
            path_minutes = math.fsum(duration for duration, _ in legs)
            lower_bound = distance_m(coordinates(nodes[start]), coordinates(nodes[current])) / speed
            if not math.isclose(path_minutes, times[start][0]) or path_minutes + 1e-8 < lower_bound:
                raise ValueError("routed path length disagrees with the shortest-path cost")
            features.append({
                "type": "Feature",
                "properties": {
                    "origin_id": origin["origin_id"], "entrance_id": entrance["entrance_id"],
                    "way_ids": list(dict.fromkeys(way_id for _, way_id in legs)),
                    "walk_minutes": round(path_minutes, 3),
                    "straight_line_minutes": round(lower_bound, 3),
                },
                "geometry": {"type": "LineString", "coordinates": [coordinates(nodes[key]) for key in path]},
            })
    result.update({
        "source_sha256": {source["id"]: source["sha256"] for source in (grid, osm)} | fl["source_sha256"],
        "osm_attribution": "© OpenStreetMap contributors",
        "sample_only": True,
    })
    result["walking_settings"] = walking
    output.mkdir(parents=True, exist_ok=True)
    for filename, content in (
        ("flamengo-vermelha-comparison.json", result),
        ("flamengo-vermelha-routes.geojson", {"type": "FeatureCollection", "features": features}),
    ):
        (output / filename).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    try:
        run(args.raw, args.output)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
