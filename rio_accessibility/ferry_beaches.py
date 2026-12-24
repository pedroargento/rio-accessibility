"""Compare walking and walk-plus-ferry access to a small restored beach set."""

import argparse
from collections import defaultdict
import heapq
import json
from math import inf, isclose
from pathlib import Path
from statistics import median
import tomllib
from xml.etree import ElementTree

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.ferry import clock_minutes, departures, next_departure
from rio_accessibility.ferry_bathing import station_audit
from rio_accessibility.network import walk_edges
from rio_accessibility.flamengo import distance_m
from rio_accessibility.walking import nearest


def earliest_arrivals(start, ready, walks, boats, boarding_buffer):
    """Route on walking links and forward-only scheduled ferry connections."""
    arrival = {start: ready}
    previous = {}
    queue = [(ready, start)]
    while queue:
        now, node = heapq.heappop(queue)
        if arrival[node] != now:
            continue
        options = [(target, now + cost, "walk", now) for target, cost in walks[node]]
        for target, times, crossing, route in boats.get(node, ()):
            departure = next_departure(times, now, boarding_buffer)
            if departure is not None:
                options.append((target, departure + crossing, route, departure))
        for target, clock, mode, departure in options:
            if clock < arrival.get(target, inf):
                arrival[target] = clock
                previous[target] = {
                    "from_node": node, "to_node": target, "mode": mode,
                    "depart_minute": departure, "arrive_minute": clock,
                }
                heapq.heappush(queue, (clock, target))
    return arrival, previous


def walking_links(edges, nodes, endpoints):
    reverse = defaultdict(list)
    for (start, end), (cost, _) in edges.items():
        reverse[end].append((start, cost))
    links = defaultdict(list)
    features = []
    for end in sorted(endpoints):
        next_nodes = {}
        times = nearest(reverse, [{"node": end, "connector_minutes": 0, "entrance_id": end}], next_nodes)
        for start in sorted(endpoints - {end}):
            if start not in times:
                continue
            cost = times[start][0]
            links[start].append((end, cost))
            path = [start]
            while path[-1] != end:
                path.append(next_nodes[path[-1]])
            pairs = list(zip(path, path[1:]))
            if not isclose(sum(edges[pair][0] for pair in pairs), cost):
                raise ValueError("walking path and route cost disagree")
            features.append({
                "type": "Feature",
                "properties": {
                    "from_node": start, "to_node": end, "minutes": round(cost, 3),
                    "way_ids": list(dict.fromkeys(edges[pair][1] for pair in pairs)),
                    "attribution": "© OpenStreetMap contributors",
                },
                "geometry": {"type": "LineString", "coordinates": [coordinates(nodes[n]) for n in path]},
            })
    return links, features


def load_walking_network(raw, manifest, source_ids):
    nodes, ways, checksums = {}, {}, {}
    for key in source_ids:
        source = next(row for row in manifest if row["id"] == key)
        snapshot = raw / source["filename"]
        checksums[key] = inspect_snapshot(snapshot, source)["sha256"]
        root = ElementTree.parse(snapshot).getroot()
        if root.find("remark") is not None:
            raise ValueError("OSM export contains a partial-query remark")
        for kind, lookup, comparable in (("node", nodes, coordinates), ("way", ways, refs)):
            for element in root.findall(kind):
                osm_id = element.attrib["id"]
                if osm_id in lookup and (
                    comparable(lookup[osm_id]) != comparable(element)
                    or tags(lookup[osm_id]) != tags(element)
                ):
                    raise ValueError(f"OSM snapshots disagree on shared {kind} {osm_id}")
                lookup[osm_id] = element
    return nodes, ways, checksums


def paired_thresholds(baseline_times, restored_times, thresholds):
    """Keep gains with an absent baseline path distinct from timed gains."""
    pairs = list(zip(baseline_times, restored_times, strict=True))
    if any(restored > baseline for baseline, restored in pairs):
        raise ValueError("expanded beach eligibility worsens a travel time")
    return {
        str(t): {
            "baseline_within": sum(b <= t for b, _ in pairs),
            "restored_within": sum(r <= t for _, r in pairs),
            "new_within_from_finite_baseline": sum(t < b < inf and r <= t for b, r in pairs),
            "new_within_without_modeled_baseline_path": sum(b == inf and r <= t for b, r in pairs),
            "already_within_with_shorter_trip": sum(r < b <= t for b, r in pairs),
        }
        for t in thresholds
    }


def build(raw, output, paired=False):
    settings = tomllib.loads(Path("config/ferry-beach-pilot.toml").read_text(encoding="utf-8"))
    timetable = tomllib.loads(Path("config/ferry-saturday.toml").read_text(encoding="utf-8"))
    manifest = tomllib.loads(Path("config/sources.toml").read_text(encoding="utf-8"))["source"]
    sources = ["osm-bay-ferry-walk-links"]
    outcomes = None
    if paired:
        design = tomllib.loads(Path("config/ferry-water-quality-2025.toml").read_text(encoding="utf-8"))
        sources.append(design["extension_source"])
        bathing, _ = station_audit(raw)
        outcomes = {
            row["station"]: row["meets_annual_rule"] for row in bathing["station_years"]
            if row["year"] == design["baseline_year"]
        }
    nodes, ways, checksums = load_walking_network(raw, manifest, sources)
    edges = walk_edges(ways, nodes, settings["walking_speed_kmh"] * 1000 / 60)
    terminals = settings["terminal"]
    origins, beaches = settings["origin"], settings["beach"]
    if paired:
        origins = [*origins, design["origin"]]
        beaches = [*beaches, design["alternative"]]
        baseline = [
            beach for beach in beaches if outcomes[beach["station"]] is True
        ]
        if not baseline:
            raise ValueError("expected a baseline alternative in the paired beach inventory")
        if outcomes[design["alternative"]["station"]] is not True or any(
            outcomes[beach["station"]] is None for beach in beaches
        ):
            raise ValueError("the paired pilot requires an annual determination for every beach")
    for name, terminal in terminals.items():
        building = ways[terminal["building_way"]]
        if tags(building).get("amenity") != "ferry_terminal" or not {
            terminal["board"], terminal["alight"]
        } <= set(refs(building)):
            raise ValueError(f"expected mapped terminal access points for {name}")
    endpoints = {row["node"] for row in origins + beaches} | {
        node for terminal in terminals.values() for node in (terminal["board"], terminal["alight"])
    }
    active = {node for pair in edges for node in pair}
    if not endpoints <= active:
        raise ValueError(f"comparison points missing from the walking graph: {sorted(endpoints - active)}")
    walks, features = walking_links(edges, nodes, endpoints)

    boats = defaultdict(list)
    fares = {}
    for service in timetable["service"]:
        start = terminals[service["origin"]]["board"]
        end = terminals[service["destination"]]["alight"]
        boats[start].append((
            end, departures(service), service["published_upper_crossing_minutes"], service["id"],
        ))
        fares[service["id"]] = service["full_fare_centavos"]

    ready_times = range(clock_minutes(settings["ready_from"]), clock_minutes(settings["ready_until"]))
    cases = []
    for origin in origins:
        for label, ferry_connections in (("walking_only", {}), ("walking_and_ferries", boats)):
            by_beach = {row["id"]: [] for row in beaches}
            any_beach = []
            baseline_times, restoration_times = [], []
            example = {}
            for ready in ready_times:
                arrival, previous = earliest_arrivals(
                    origin["node"], ready, walks, ferry_connections, settings["boarding_buffer_minutes"],
                )
                first_beach = min(arrival.get(beach["node"], inf) for beach in beaches)
                if paired:
                    baseline_times.append(min(arrival.get(beach["node"], inf) for beach in baseline) - ready)
                    restoration_times.append(first_beach - ready)
                if first_beach < inf:
                    any_beach.append(first_beach - ready)
                for beach in beaches:
                    end = beach["node"]
                    if end not in arrival:
                        continue
                    by_beach[beach["id"]].append(arrival[end] - ready)
                    if ready == clock_minutes("09:00"):
                        legs = []
                        while end != origin["node"]:
                            leg = previous[end]
                            legs.append(leg)
                            end = leg["from_node"]
                        example[beach["id"]] = {
                            "legs": list(reversed(legs)),
                            "ferry_full_fare_centavos_one_way": sum(fares.get(leg["mode"], 0) for leg in legs),
                        }
            cases.append({
                "origin": origin, "mode": label,
                "any_candidate_fraction_within_minutes": {
                    str(t): sum(time <= t for time in any_beach) / len(ready_times)
                    for t in settings["threshold_minutes"]
                },
                "destinations": {
                    key: {
                        "median_minutes": round(median(times), 2) if times else None,
                        "reachable_sample_count": len(times),
                        "sample_fraction_within_minutes": {
                            str(t): sum(time <= t for time in times) / len(ready_times)
                            for t in settings["threshold_minutes"]
                        },
                    }
                    for key, times in by_beach.items()
                },
                "example_itineraries_at_09": example,
            })
            if paired:
                comparison = paired_thresholds(
                    baseline_times, restoration_times, settings["threshold_minutes"],
                )
                # Ignore all time before the final walk. Even this optimistic
                # bound applies to the stated beach endpoints and ferry stops.
                last_walk_starts = {origin["node"]}
                if ferry_connections:
                    last_walk_starts.update(terminal["alight"] for terminal in terminals.values())
                walk_m_per_minute = settings["walking_speed_kmh"] * 1000 / 60
                lower_bound = min(
                    distance_m(coordinates(nodes[start]), coordinates(nodes[beach["node"]]))
                    / walk_m_per_minute
                    for start in last_walk_starts for beach in baseline
                )
                for threshold, row in comparison.items():
                    row["new_within_no_baseline_path_but_beyond_straight_line_bound"] = (
                        row["new_within_without_modeled_baseline_path"] if lower_bound > int(threshold) else 0
                    )
                cases[-1].update({
                    "paired_start_counts": comparison,
                    "baseline_optimistic_final_walk_minutes": round(lower_bound, 2),
                })
    result = {
        "scope": "three candidate beaches assumed suitable; representative route probes",
        "readiness_window": [settings["ready_from"], settings["ready_until"]],
        "readiness_sample_count": len(ready_times),
        "boarding_buffer_minutes": settings["boarding_buffer_minutes"],
        "schedule_review_date": timetable["review_date"].isoformat(),
        "beaches": beaches, "terminals": terminals, "cases": cases,
        "osm_sha256": checksums[sources[0]],
    }
    basename = "ferry-beach"
    if paired:
        basename = "ferry-beach-2025"
        result.update({
            "scope": "2025 water quality; four destinations and selected origin points",
            "baseline_year": design["baseline_year"],
            "baseline_beach_ids": [beach["id"] for beach in baseline],
            "restoration_beach_ids": [beach["id"] for beach in beaches],
            "osm_snapshots_sha256": checksums,
            "bathing_sources_sha256": bathing["source_sha256"],
        })
    output.mkdir(parents=True, exist_ok=True)
    for filename, content in (
        (f"{basename}-comparison.json", result),
        (f"{basename}-walking-links.geojson", {"type": "FeatureCollection", "features": features}),
    ):
        (output / filename).write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    parser.add_argument("--water-quality-2025", action="store_true")
    args = parser.parse_args()
    try:
        build(args.raw, args.output, paired=args.water_quality_2025)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
