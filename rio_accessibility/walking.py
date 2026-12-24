"""Compare paired walking scenarios on a normalized, reviewed network."""

import argparse
from collections import defaultdict
import heapq
import json
import math
from pathlib import Path


def unique_records(rows, key):
    records = {}
    for row in rows:
        identifier = row[key]
        if not isinstance(identifier, str) or not identifier or identifier in records:
            raise ValueError(f"expected a unique nonempty {key}, got {identifier!r}")
        records[identifier] = row
    return records


def nonnegative(value, field):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{field} must be a finite nonnegative number")
    return value


def nearest(reverse_edges, entrances, next_nodes=None):
    """Find the nearest eligible entrance from each node, including its connector."""
    best = {}
    queue = []
    for entrance in entrances:
        node = entrance["node"]
        candidate = (entrance["connector_minutes"], entrance["entrance_id"])
        if node not in best or candidate < best[node]:
            best[node] = candidate
            heapq.heappush(queue, (*candidate, node))
    while queue:
        cost, entrance, node = heapq.heappop(queue)
        if best[node] != (cost, entrance):
            continue
        for previous, travel in reverse_edges[node]:
            candidate = (cost + travel, entrance)
            if previous not in best or candidate < best[previous]:
                best[previous] = candidate
                if next_nodes is not None:
                    next_nodes[previous] = node
                heapq.heappush(queue, (*candidate, previous))
    return best


def compare(data):
    """Use the same weighted origins, entrances and graph in both scenarios."""
    unknown_bay_policy = data.get("unknown_bay_policy", "exclude")
    if unknown_bay_policy not in {"exclude", "restore", "eligible_in_both"}:
        raise ValueError("invalid policy for bay segments with unknown baseline suitability")
    horizon = nonnegative(data["horizon_minutes"], "horizon_minutes")
    thresholds = sorted(set(data["threshold_minutes"]))
    if not thresholds or any(nonnegative(t, "threshold") > horizon for t in thresholds):
        raise ValueError("thresholds must be specified and within the search horizon")
    nodes = unique_records(data["nodes"], "node_id")
    origins = unique_records(data["origins"], "origin_id")
    segments = unique_records(data["segments"], "segment_id")
    entrances = unique_records(data["entrances"], "entrance_id")
    reverse_edges = defaultdict(list)
    for edge in data["edges"]:
        if edge["from"] not in nodes or edge["to"] not in nodes:
            raise ValueError("edge references an unknown node")
        travel = nonnegative(edge["minutes"], "edge minutes")
        reverse_edges[edge["to"]].append((edge["from"], travel))

    for origin in origins.values():
        nonnegative(origin["residents"], "residents")
        if origin["node"] is not None:
            if origin["node"] not in nodes:
                raise ValueError("origin references an unknown node")
            nonnegative(origin["connector_minutes"], "origin connector")
        elif origin["connector_minutes"] is not None:
            raise ValueError("unsnapped origin must have a null connector")
    for segment in segments.values():
        if segment["baseline_status"] not in {"reliable", "unreliable", "unknown"}:
            raise ValueError("invalid segment baseline status")
        if type(segment["in_bay"]) is not bool:
            raise ValueError("in_bay must be a boolean")
    for entrance in entrances.values():
        if entrance["node"] not in nodes or entrance["segment_id"] not in segments:
            raise ValueError("entrance references an unknown node or segment")
        nonnegative(entrance["connector_minutes"], "entrance connector")
        if entrance["access"] not in {"verified", "closed", "unknown"}:
            raise ValueError("invalid entrance access status")

    eligible = {"baseline": [], "restoration": []}
    for entrance in entrances.values():
        if entrance["access"] != "verified":
            continue
        segment = segments[entrance["segment_id"]]
        status = segment["baseline_status"]
        unknown_bay = segment["in_bay"] and status == "unknown"
        qualifies_at_baseline = status == "reliable" or (
            unknown_bay and unknown_bay_policy == "eligible_in_both"
        )
        if qualifies_at_baseline:
            eligible["baseline"].append(entrance)
        if qualifies_at_baseline or (segment["in_bay"] and status == "unreliable") or (
            unknown_bay and unknown_bay_policy == "restore"
        ):
            eligible["restoration"].append(entrance)

    distances = {name: nearest(reverse_edges, subset) for name, subset in eligible.items()}
    routes = []
    for origin in origins.values():
        node = origin["node"]
        row = {"origin_id": origin["origin_id"], "residents": origin["residents"]}
        for name, distances_by_node in distances.items():
            minutes = entrance_id = None
            if node is None:
                status = "unsnapped"
            elif node not in distances_by_node:
                status = "unreachable"
            else:
                cost, entrance = distances_by_node[node]
                total = cost + origin["connector_minutes"]
                status = "beyond_horizon"
                if total <= horizon:
                    status, minutes, entrance_id = "reached", total, entrance
            row[name] = {"status": status, "minutes": minutes, "entrance_id": entrance_id}
        routes.append(row)

    total = math.fsum(row["residents"] for row in routes)
    unresolved = math.fsum(row["residents"] for row in routes if row["baseline"]["status"] == "unsnapped")
    resolved = total - unresolved
    coverage = []
    for threshold in thresholds:
        counts = {
            name: math.fsum(
                row["residents"] for row in routes
                if row[name]["minutes"] is not None and row[name]["minutes"] <= threshold
            )
            for name in distances
        }
        gain = counts["restoration"] - counts["baseline"]
        coverage.append({
            "threshold_minutes": threshold,
            "baseline_residents": counts["baseline"],
            "restoration_residents": counts["restoration"],
            "newly_served_residents": gain,
            "newly_served_range_with_unsnapped": [gain, gain + unresolved],
            "baseline_share_resolved": counts["baseline"] / resolved if resolved else None,
            "restoration_share_resolved": counts["restoration"] / resolved if resolved else None,
            "baseline_share_total": counts["baseline"] / total if total else None,
            "restoration_share_total": counts["restoration"] / total if total else None,
        })
    return {
        "input_label": data["input_label"],
        "network_id": data["network_id"],
        "mode": "walk",
        "unknown_bay_policy": unknown_bay_policy,
        "total_residents": total,
        "unresolved_residents": unresolved,
        "eligible_entrance_ids": {
            name: sorted(row["entrance_id"] for row in subset) for name, subset in eligible.items()
        },
        "routes": routes,
        "coverage": coverage,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        output = compare(json.loads(args.input.read_text()))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
