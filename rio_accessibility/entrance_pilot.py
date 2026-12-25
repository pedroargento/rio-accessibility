"""Isolate the effects of beach entrance choices in two fixed census windows."""

from collections import defaultdict
import csv
import json
from pathlib import Path
import tomllib

from pyproj import Transformer
from shapely.geometry import Point, Polygon

from rio_accessibility.access import checked_path
from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.ferry_beaches import load_walking_network
from rio_accessibility.flamengo_essay import local_origins
from rio_accessibility.network import walk_edges
from rio_accessibility.walking import nearest


def summarize(rows, variants, thresholds):
    result = {}
    for name in variants:
        reached = [r for r in rows if r["minutes"][name] is not None]
        result[name] = {
            "reachable": sum(r["residents"] for r in reached),
            "within": {t: sum(r["residents"] for r in reached if r["minutes"][name] <= t)
                       for t in thresholds},
        }
    comparisons = {}
    for left, right in [("registered", "single"), ("registered", "multiple"),
                        ("single", "multiple"), ("multiple", "with_new_links"),
                        ("central", "multiple"),
                        ("mapped_paths", "multiple")]:
        if left not in variants or right not in variants:
            continue
        paired = absolute = signed = 0
        for row in rows:
            a, b = (row["minutes"][key] for key in (left, right))
            if a is None or b is None:
                continue
            weight = row["residents"]
            paired += weight
            absolute += weight * abs(a - b)
            signed += weight * (a - b)
        comparisons[f"{left}_to_{right}"] = {
            "paired_residents": paired,
            "mean_minutes_saved": round(signed / paired, 3) if paired else None,
            "mean_absolute_change": round(absolute / paired, 3) if paired else None,
        }
    return {"residents": sum(r["residents"] for r in rows), "variants": result,
            "comparisons": comparisons}


def endpoints(site, nodes, ways, edges, registered, study, speed, cap):
    ring = [coordinates(nodes[i]) for i in refs(ways[site["outline"]])]
    project = Transformer.from_crs(4326, study["study"]["local_metric_crs"], always_xy=True)
    outline = Polygon([project.transform(*p) for p in ring])
    promenade = site["promenade"]
    active = {i for pair, (_, way) in edges.items() if way == promenade for i in pair}
    variants = {}
    paths = []
    for row in registered:
        if row["beach_id"] != site["id"]:
            continue
        if row["outline_id"] != "way/" + site["outline"]:
            raise ValueError("registered outline mismatch")
        checked_path(row, nodes, ways, edges, Polygon(ring))
        paths.append({"node": row["node"], "entrance_id": row["entrance_id"], "connector_minutes": 0})
    if paths:
        variants["registered"] = paths
    if site.get("steps"):
        variants["mapped_paths"] = paths.copy()
        for way in site["steps"]:
            a, b = refs(ways[way])
            start, end = (a, b) if a in active else (b, a)
            checked_path({"way_id": way, "start_node": start, "node": end,
                          "outline_id": "way/" + site["outline"]}, nodes, ways, edges, Polygon(ring))
            variants["mapped_paths"].append({"node": end, "entrance_id": "steps-" + way,
                                             "connector_minutes": 0})
    proxies = []
    ids = site["proxies"] + site.get("new_links", [])
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate transition")
    for i in ids:
        gap = outline.distance(Point(project.transform(*coordinates(nodes[i]))))
        for obj in (nodes[i], ways[promenade], ways[site["outline"]]):
            info = tags(obj)
            if ({"barrier", "opening_hours", "access:conditional", "foot:conditional"} & info.keys()
                    or any(info.get(k, "yes") not in {"yes", "public", "designated", "permissive"}
                           for k in ("foot", "access"))):
                raise ValueError(f"restricted proxy {i}")
        if i not in active or gap > min(cap, study["destinations"]["entrance_snap_cap_m"]):
            raise ValueError(f"invalid promenade proxy {i}")
        proxies.append({"node": i, "entrance_id": "proxy-" + i,
                        "connector_minutes": gap / speed, "gap_m": gap})
    variants["single"] = proxies[:1]
    variants["multiple"] = proxies[:len(site["proxies"])]
    if "central_check" in site:
        variants["central"] = [proxies[site["proxies"].index(site["central_check"])]]
    if site.get("new_links"):
        variants["with_new_links"] = proxies
    return variants


def build(raw=Path("data/raw")):
    study = tomllib.loads(Path("config/study.toml").read_text())
    config = tomllib.loads(Path("config/entrance-pilot.toml").read_text())
    manifest = tomllib.loads(Path("config/sources.toml").read_text())["source"]
    with Path("config/beach-entrances.csv").open() as stream:
        registered = list(csv.DictReader(stream))
    grid = next(s for s in manifest if s["id"] == config["grid"])
    grid_path = raw / grid["filename"]
    checksum = inspect_snapshot(grid_path, grid)["sha256"]
    walking = study["walking"]
    speed = walking["speed_kmh"] * 1000 / 60
    thresholds = sorted([walking["primary_threshold_minutes"], *walking["check_threshold_minutes"]])
    report = {}
    for site in config["site"]:
        nodes, ways, hashes = load_walking_network(raw, manifest, site["sources"])
        edges = walk_edges(ways, nodes, speed, walking)
        origins, _ = local_origins(grid_path, {
            "origin_bounds": site["bounds"], "max_origin_displacement_m": walking["origin_snap_cap_m"]
        }, edges, ways, nodes)
        variants = endpoints(site, nodes, ways, edges, registered, study, speed, config["max_gap_m"])
        reverse = defaultdict(list)
        for (a, b), (minutes, _) in edges.items():
            reverse[b].append((a, minutes))
        for origin in origins:
            origin["minutes"] = {}
        for name, entries in variants.items():
            times = nearest(reverse, entries)
            for origin in origins:
                origin["minutes"][name] = times.get(origin["node"], (None,))[0]
        report[site["id"]] = {**summarize(origins, variants, thresholds),
                              "sha256": {grid["id"]: checksum, **hashes},
                              "endpoints": variants, "origins": origins}
    return report


if __name__ == "__main__":
    results = build()
    path = Path("data/derived/entrance-pilot.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    for name, result in results.items():
        print(name, {k: v for k, v in result.items() if k not in {"origins", "endpoints", "sha256"}})
