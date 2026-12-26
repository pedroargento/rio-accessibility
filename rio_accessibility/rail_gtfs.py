"""Build assumed rail and ferry GTFS feeds from OSM routes and config/transit-rail.toml.

For every line, stops come from the OSM route relations named in the config
(stop-role nodes, joined in order, near-duplicates within 80 m dropped).
Run times are along-track distance (shortest path over the route's ways
between the stops) divided by the scenario's commercial speed; a stop pair
without a track path uses straight-line distance × 1.15, and is counted.
Trips are frequency-based over the service window with the scenario's
headway; the reverse direction runs the stops backwards. Ferries take their
departures and crossing times from config/ferry-saturday.toml.

Outputs in data/derived/transit/: rail-<scenario>.zip (GTFS) and
rail-feeds.json (stops, run times and fallbacks per line and scenario).
"""

import argparse
import csv
import heapq
import io
import json
from pathlib import Path
import tomllib
import zipfile

import osmium

from rio_accessibility.flamengo import distance_m

ROUTE_TYPE = {"tram": 0, "subway": 1, "train": 2, "ferry": 4}


def read_relations(pbf, ids):
    relations = {}
    for rel in osmium.FileProcessor(str(pbf), osmium.osm.RELATION).with_filter(osmium.filter.IdFilter(ids)):
        relations[rel.id] = {"tags": dict(rel.tags),
                             "members": [(m.type, m.ref, m.role) for m in rel.members]}
    missing = set(ids) - set(relations)
    if missing:
        raise ValueError(f"route relations missing from snapshot: {sorted(missing)}")
    return relations


def read_geometry(pbf, relations):
    stop_ids = {m[1] for r in relations.values() for m in r["members"] if m[0] == "n"}
    way_ids = {m[1] for r in relations.values() for m in r["members"] if m[0] == "w"}
    stops = {}
    for node in osmium.FileProcessor(str(pbf), osmium.osm.NODE).with_filter(osmium.filter.IdFilter(stop_ids)):
        stops[node.id] = (node.location.lon, node.location.lat, dict(node.tags).get("name", ""))
    ways = {}
    processor = (osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
                 .with_locations("flex_mem")
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
                 .with_filter(osmium.filter.IdFilter(way_ids)))
    for way in processor:
        ways[way.id] = [(n.lon, n.lat) for n in way.nodes]
    return stops, ways


def line_stops(spec, relations, stops):
    """Ordered (node_id, lon, lat, name) for a line, sliced and deduplicated."""
    out = []
    for part in spec["relations"]:
        members = [m[1] for m in relations[part["id"]]["members"]
                   if m[0] == "n" and m[2].startswith("stop") and m[1] in stops]
        seq = [(n, *stops[n]) for n in members]
        if "from" in part:
            names = [s[3] for s in seq]
            seq = seq[next(i for i, name in enumerate(names) if name.startswith(part["from"])):]
        out.extend(seq)
    kept = []
    for stop in out:
        if kept and (stop[3] and stop[3] == kept[-1][3] or distance_m(stop[1:3], kept[-1][1:3]) < 80):
            continue
        kept.append(stop)
    return kept


def run_distances(spec_relations, relations, ways, seq):
    """Along-track metres between consecutive stops, and whether the fallback was used.

    The route ways form a graph (vertices at way nodes); each stop snaps to
    the nearest vertex and the distance is the shortest path between them.
    A pair with no path, or a path shorter than the straight line, falls
    back to straight-line distance × 1.15.
    """
    graph = {}
    for rid in spec_relations:
        for m in relations[rid]["members"]:
            if m[0] != "w" or m[1] not in ways:
                continue
            coords = [(round(x, 7), round(y, 7)) for x, y in ways[m[1]]]
            for a, b in zip(coords, coords[1:]):
                d = distance_m(a, b)
                graph.setdefault(a, []).append((b, d))
                graph.setdefault(b, []).append((a, d))
    vertices = list(graph)

    def snap(lon, lat):
        return min(vertices, key=lambda v: (v[0] - lon) ** 2 + (v[1] - lat) ** 2) if vertices else None

    def shortest(a, b):
        best, queue = {a: 0.0}, [(0.0, a)]
        while queue:
            d, v = heapq.heappop(queue)
            if v == b:
                return d
            if d > best.get(v, float("inf")):
                continue
            for w, step in graph[v]:
                if d + step < best.get(w, float("inf")):
                    best[w] = d + step
                    heapq.heappush(queue, (d + step, w))
        return None

    snapped = [snap(s[1], s[2]) for s in seq]
    out, fallback = [], 0
    for (a, b), (sa, sb) in zip(zip(seq, seq[1:]), zip(snapped, snapped[1:])):
        straight = distance_m(a[1:3], b[1:3])
        along = shortest(sa, sb) if sa is not None else None
        if along is None or along < 0.95 * straight or along > 2.0 * straight:
            out.append(1.15 * straight)
            fallback += 1
        else:
            out.append(along)
    return out, fallback


def clock(seconds):
    seconds = int(round(seconds))
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def minutes_of(value):
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


def build(raw, derived):
    config = tomllib.loads(Path("config/transit-rail.toml").read_text())
    ferries = {s["id"]: s for s in tomllib.loads(Path("config/ferry-saturday.toml").read_text())["service"]}
    study = tomllib.loads(Path("config/study.toml").read_text())
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    pbf = raw / sources[study["walking"]["regional_network_source"]]["filename"]
    ids = {p["id"] for line in config["line"] for p in line["relations"]} | {f["relation"] for f in config["ferry"]}
    relations = read_relations(pbf, ids)
    stops, ways = read_geometry(pbf, relations)
    date = config["service_date"].strftime("%Y%m%d")
    start, end = minutes_of(config["service_start"]) * 60, minutes_of(config["service_end"]) * 60

    lines = []
    for spec in config["line"]:
        seq = line_stops(spec, relations, stops)
        metres, fallback = run_distances([p["id"] for p in spec["relations"]], relations, ways, seq)
        lines.append((spec, seq, metres, fallback))

    folder = derived / "transit"
    folder.mkdir(parents=True, exist_ok=True)
    report = {"service_date": date, "lines": {}, "ferries": {}}
    for scenario in config["scenarios"]:
        tables = {name: [] for name in ("stops", "routes", "trips", "stop_times", "frequencies")}
        seen = set()

        def add_stop(node, lon, lat, name):
            if node not in seen:
                seen.add(node)
                tables["stops"].append([f"osm-{node}", name or f"OSM node {node}", f"{lat:.7f}", f"{lon:.7f}"])

        def add_trip(route_id, trip_id, seq, offsets):
            tables["trips"].append([route_id, "SAT", trip_id])
            for k, ((node, lon, lat, name), offset) in enumerate(zip(seq, offsets)):
                add_stop(node, lon, lat, name)
                t = clock(offset)
                tables["stop_times"].append([trip_id, t, t, f"osm-{node}", str(k + 1)])

        for spec, seq, metres, fallback in lines:
            if scenario == "pessimistic" and spec.get("pessimistic_drop"):
                continue
            use_seq, use_metres = seq, metres
            if scenario == "pessimistic" and "pessimistic_until" in spec:
                cut = next(i for i, s in enumerate(seq) if s[3].startswith(spec["pessimistic_until"]))
                use_seq, use_metres = seq[:cut + 1], metres[:cut]
            speed = config["speed_kmh"][spec["mode"]][scenario] * 1000 / 3600
            offsets = [0.0]
            for d in use_metres:
                offsets.append(offsets[-1] + d / speed)
            headway = spec["headway"][scenario] * 60
            tables["routes"].append([spec["id"], spec["mode"], spec["name"], str(ROUTE_TYPE[spec["mode"]])])
            for direction, (s, o) in enumerate([(use_seq, offsets),
                                                (use_seq[::-1], [offsets[-1] - x for x in offsets[::-1]])]):
                trip = f"{spec['id']}-{direction}"
                add_trip(spec["id"], trip, s, o)
                tables["frequencies"].append([trip, clock(start), clock(end), str(headway), "0"])
            report["lines"].setdefault(spec["id"], {})[scenario] = {
                "stops": len(use_seq), "km": round(sum(use_metres) / 1000, 2),
                "end_to_end_minutes": round(offsets[-1] / 60, 1), "headway_minutes": headway // 60,
                "straight_line_fallback_pairs": fallback}

        for ferry in config["ferry"]:
            members = [m[1] for m in relations[ferry["relation"]]["members"] if m[0] == "n" and m[1] in stops]
            terminals = []
            for n in members:
                if not terminals or stops[n][2] != terminals[-1][3]:
                    terminals.append((n, *stops[n]))
            terminals = [terminals[0], terminals[-1]]
            tables["routes"].append([ferry["id"], "ferry", f"Barcas {terminals[0][3]} – {terminals[1][3]}", "4"])
            for direction, key in enumerate(ferry["timetable"]):
                service = ferries[key]
                seq = terminals if direction == 0 else terminals[::-1]
                crossing = service["published_upper_crossing_minutes"] * 60
                if "departures" in service:
                    for k, dep in enumerate(service["departures"]):
                        t0 = minutes_of(dep) * 60
                        add_trip(ferry["id"], f"{ferry['id']}-{direction}-{k}", seq, [t0, t0 + crossing])
                else:
                    trip = f"{ferry['id']}-{direction}"
                    add_trip(ferry["id"], trip, seq, [0, crossing])
                    tables["frequencies"].append([trip, clock(minutes_of(service["first_departure"]) * 60),
                                                  clock(minutes_of(service["last_departure"]) * 60 + 60),
                                                  str(service["headway_minutes"] * 60), "1"])
            report["ferries"][ferry["id"]] = {"terminals": [t[3] for t in terminals]}

        header = {
            "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone"],
            "stops": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
            "routes": ["route_id", "agency_id", "route_long_name", "route_type"],
            "trips": ["route_id", "service_id", "trip_id"],
            "stop_times": ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"],
            "frequencies": ["trip_id", "start_time", "end_time", "headway_secs", "exact_times"],
            "calendar": ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
                         "sunday", "start_date", "end_date"],
        }
        tables["agency"] = [[mode, f"{mode} (assumed schedule, rio-accessibility)", "https://www.openstreetmap.org",
                             "America/Sao_Paulo"] for mode in ROUTE_TYPE]
        tables["calendar"] = [["SAT", "0", "0", "0", "0", "0", "1", "0", date, date]]
        with zipfile.ZipFile(folder / f"rail-{scenario}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            for name, columns in header.items():
                buffer = io.StringIO()
                writer = csv.writer(buffer, lineterminator="\n")
                writer.writerow(columns)
                writer.writerows(tables[name])
                info = zipfile.ZipInfo(f"{name}.txt", date_time=(2026, 1, 1, 0, 0, 0))
                archive.writestr(info, buffer.getvalue())
    (folder / "rail-feeds.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    result = build(args.raw, args.derived)
    for key, value in result["lines"].items():
        c = value["central"]
        print(f"{key:<22} stops {c['stops']:>3}  {c['km']:>6} km  {c['end_to_end_minutes']:>6} min  "
              f"every {c['headway_minutes']} min  fallback pairs {c['straight_line_fallback_pairs']}")
    print(result["ferries"])
