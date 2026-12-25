"""Beach approaches for the metropolitan run, under the frozen approach rule.

For every beach in config/beaches.csv:

- outlines are the OSM natural=beach areas named in beaches.csv or
  config/beach-outlines-regional.csv, read from the regional snapshot;
- proximity approaches are walkable network nodes within `approach_gap_m` of
  the outline, excluding nodes that touch only arterial roads, with a
  connector of gap / speed;
- beaches with no outline fall back to the nearest such node within
  `station_fallback_m` of each located INEA station;
- hand-checked entrances from the inventory are always kept;
- beaches marked `entrances_only` in config/access-barriers.csv keep only
  their entrances (or the pilot proxy standing in for them).

Each approach is assigned to the station segment containing it. Outputs:
data/derived/approaches.parquet, approaches.json and beach-sand.parquet (the
mapped sand per beach, used by the driving run).
"""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
import shapely
import shapely.wkb

from rio_accessibility.screen import segment_for


def read_outlines(pbf, wanted):
    """Return {"way/ID" | "relation/ID": shapely geometry} for wanted natural=beach areas."""
    factory = osmium.geom.WKBFactory()
    found = {}
    processor = (osmium.FileProcessor(str(pbf))
                 .with_areas(osmium.filter.TagFilter(("natural", "beach")))
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA))
                 .with_filter(osmium.filter.TagFilter(("natural", "beach"))))
    for area in processor:
        key = f"{'way' if area.from_way() else 'relation'}/{area.orig_id()}"
        if key in wanted:
            found[key] = shapely.wkb.loads(factory.create_multipolygon(area), hex=True)
    return found


def outline_ids(beaches, links):
    ids = {}
    for beach in beaches:
        keys = [f"way/{w}" for w in beach["osm_way_ids"].split()]
        keys += [f"relation/{r}" for r in beach["osm_relation_ids"].split()]
        ids[beach["beach_id"]] = keys
    for row in links:
        ids.setdefault(row["beach_id"], []).append(row["osm"])
    return ids


def eligible_nodes(derived, arterials):
    """Nodes touching at least one walkable non-arterial way."""
    nodes = pd.read_parquet(derived / "walk-network" / "nodes.parquet")
    edges = pd.read_parquet(derived / "walk-network" / "edges.parquet")
    ways = pd.read_parquet(derived / "walk-network" / "ways.parquet")
    calm = set(ways.loc[~ways["highway"].isin(arterials), "way_id"].tolist())
    keep = set(edges.loc[edges["way_id"].isin(calm), "u"].tolist())
    return nodes[nodes["node_id"].isin(keep)].reset_index(drop=True), set(nodes["node_id"].tolist())


def build(raw, derived):
    study = tomllib.loads(Path("config/study.toml").read_text())
    walking = study["walking"]
    metric = study["study"]["local_metric_crs"]
    speed = walking["speed_kmh"] * 1000 / 60
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    pbf = raw / sources[walking["regional_network_source"]]["filename"]

    def table(path):
        with Path(path).open(encoding="utf-8") as stream:
            return list(csv.DictReader(stream))

    beaches = table("config/beaches.csv")
    links = table("config/beach-outlines-regional.csv")
    barriers = {row["beach_id"]: row for row in table("config/access-barriers.csv")}
    stations = {row["campaign_code"]: (float(row["longitude"]), float(row["latitude"]))
                for row in table("config/bay-stations.csv")}
    screen = {row["beach_id"]: row for row in json.loads((derived / "destination-screen.json").read_text())["beaches"]}
    inventory = json.loads((derived / "beach-inventory.json").read_text())
    proxies = {row["beach_id"]: row for row in tomllib.loads(Path("config/local-walk.toml").read_text())["proxy"]}

    ids = outline_ids(beaches, links)
    outlines = read_outlines(pbf, {key for keys in ids.values() for key in keys})
    candidates, all_nodes = eligible_nodes(derived, set(walking["approach_arterials"]))
    points = gpd.GeoSeries(gpd.points_from_xy(candidates["lon"], candidates["lat"]), crs="EPSG:4326").to_crs(metric)
    tree = shapely.STRtree(points.values)

    rows, report = [], {"missing_outlines": {}, "beaches": {}}
    sands = []

    def add(beach_id, node_id, lon, lat, kind, gap):
        segment = screen[beach_id]["segments"]
        station = segment_for(segment, lon, lat) if segment else None
        rows.append({"beach_id": beach_id, "node_id": int(node_id), "lon": lon, "lat": lat, "kind": kind,
                     "gap_m": round(gap, 1), "connector_minutes": round(gap / speed, 3), "segment": station})

    for beach in beaches:
        key = beach["beach_id"]
        missing = [k for k in ids[key] if k not in outlines]
        if missing:
            report["missing_outlines"][key] = missing
        barrier = barriers.get(key, {}).get("status")
        if barrier == "entrances_only":
            entrances = [e for e in inventory["entrances"] if e["beach_id"] == key]
            for e in entrances:
                node = int(e["node"])
                lon, lat = candidates.set_index("node_id").loc[node, ["lon", "lat"]] if node in set(candidates["node_id"]) else (None, None)
                add(key, node, lon, lat, "verified", 0.0)
            if not entrances and key in proxies:
                node = int(proxies[key]["node"])
                match = candidates[candidates["node_id"] == node]
                if len(match):
                    add(key, node, float(match["lon"].iloc[0]), float(match["lat"].iloc[0]), "proxy", 0.0)
            continue
        shapes = [outlines[k] for k in ids[key] if k in outlines]
        if shapes:
            sand = gpd.GeoSeries([shapely.union_all(shapes)], crs="EPSG:4326").to_crs(metric).iloc[0]
            sands.append((key, sand))
            near = tree.query(sand, predicate="dwithin", distance=walking["approach_gap_m"])
            for i in near:
                gap = float(sand.distance(points.values[i]))
                add(key, candidates["node_id"].iloc[i], float(candidates["lon"].iloc[i]),
                    float(candidates["lat"].iloc[i]), "proximity", gap)
        else:
            for code in beach["station_codes"].split():
                if code not in stations:
                    continue
                site = gpd.GeoSeries(gpd.points_from_xy([stations[code][0]], [stations[code][1]]),
                                     crs="EPSG:4326").to_crs(metric).iloc[0]
                i = tree.nearest(site)
                gap = float(site.distance(points.values[i]))
                if gap <= walking["station_fallback_m"]:
                    # The station lies offshore; the connector counts only the
                    # gap from the node to the sand, so none is added here.
                    add(key, candidates["node_id"].iloc[i], float(candidates["lon"].iloc[i]),
                        float(candidates["lat"].iloc[i]), "station_fallback", 0.0)
        for e in inventory["entrances"]:
            if e["beach_id"] == key and int(e["node"]) in all_nodes:
                match = candidates[candidates["node_id"] == int(e["node"])]
                lon, lat = (float(match["lon"].iloc[0]), float(match["lat"].iloc[0])) if len(match) else (None, None)
                if lon is not None:
                    add(key, int(e["node"]), lon, lat, "verified", float(e["connector_minutes"]) * speed)

    frame = pd.DataFrame(rows)
    # A node reached by several rules keeps the shortest connector, and among
    # equal connectors the strongest evidence: checked entrances first.
    frame["priority"] = frame["kind"].map({"verified": 0, "proxy": 1, "proximity": 2, "station_fallback": 3})
    frame = (frame.sort_values(["beach_id", "node_id", "connector_minutes", "priority"])
             .drop_duplicates(["beach_id", "node_id"]).drop(columns="priority")
             .sort_values(["beach_id", "node_id"]).reset_index(drop=True))
    for beach in beaches:
        key = beach["beach_id"]
        subset = frame[frame["beach_id"] == key]
        report["beaches"][key] = {
            "area": beach["area"], "approaches": len(subset),
            "kinds": dict(Counter(subset["kind"])), "barrier": barriers.get(key, {}).get("status"),
            "segments_used": sorted({s for s in subset["segment"].dropna()}),
        }
    report["summary"] = {
        "beaches_with_approaches": sum(1 for v in report["beaches"].values() if v["approaches"]),
        "beaches_without_approaches": sorted(k for k, v in report["beaches"].items() if not v["approaches"]),
        "approaches": len(frame), "by_kind": dict(Counter(frame["kind"])),
    }
    frame.to_parquet(derived / "approaches.parquet", index=False)
    gpd.GeoDataFrame({"beach_id": [k for k, _ in sands]}, geometry=[g for _, g in sands], crs=metric).to_parquet(
        derived / "beach-sand.parquet", index=False)
    (derived / "approaches.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    result = build(args.raw, args.derived)
    print(json.dumps({"summary": result["summary"], "missing_outlines": result["missing_outlines"]},
                     indent=2, ensure_ascii=False))
