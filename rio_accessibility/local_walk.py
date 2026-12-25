"""Compare 2025, restored water and added links in six local walking windows."""

from collections import defaultdict
import csv
import json
from pathlib import Path
import tomllib

from rio_accessibility import destinations
from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.entrance_pilot import endpoints
from rio_accessibility.ferry_bathing import station_audit
from rio_accessibility.ferry_beaches import load_walking_network
from rio_accessibility.flamengo import south_zone_screens
from rio_accessibility.flamengo_essay import local_origins
from rio_accessibility.network import walk_edges
from rio_accessibility.walking import nearest

SCENARIOS = ("baseline", "restored", "added_links")


def config(name):
    return tomllib.loads(Path(f"config/{name}.toml").read_text())


def screens(raw, year):
    extra = defaultdict(dict)
    with Path("config/beaches.csv").open() as stream:
        for row in csv.DictReader(stream):
            for code in row["station_codes"].split():
                extra[row["source_id"]][code] = row["beach_name"]
    east, _ = station_audit(raw, extra)
    south = south_zone_screens(raw)["stations"]
    annual = {s["station"]: s["meets_annual_rule"] for s in east["station_years"] if s["year"] == year}
    annual.update({k: v["years"][str(year)]["qualifies"] for k, v in south.items()})
    return annual, east["source_sha256"] | south["FL004"]["source_sha256"], east["station_years"]


def scenarios(entries, annual):
    eligible = {name: [] for name in SCENARIOS}
    for entry in entries:
        passes = annual[entry["station"]]
        if passes is None:
            raise ValueError("pilot needs a classified station year")
        if entry["new"] and not entry["bay"]:
            raise ValueError("new connections restricted to bay sites")
        if passes and not entry["new"]:
            eligible["baseline"].append(entry)
        if passes or entry["bay"]:
            eligible["added_links"].append(entry)
            if not entry["new"]:
                eligible["restored"].append(entry)
    return eligible


def summarize(rows, thresholds):
    out = {"cells": len(rows), "residents": sum(r["residents"] for r in rows)}
    for name in SCENARIOS:
        counts = defaultdict(int)
        for r in rows:
            counts[r[name]["status"]] += r["residents"]
        out[name] = {
            "status": dict(counts),
            "within": {t: sum(r["residents"] for r in rows if r[name]["minutes"] is not None
                              and r[name]["minutes"] <= t) for t in thresholds},
        }
    for a, b in zip(SCENARIOS, SCENARIOS[1:]):
        weight = total = 0
        for r in rows:
            x, y = r[a]["minutes"], r[b]["minutes"]
            if x is not None and (y is None or y > x + 1e-8):
                raise ValueError("expanded access worsened a route")
            if x is not None and y is not None:
                weight += r["residents"]
                total += r["residents"] * (x - y)
        out[f"{a}_to_{b}"] = {"both_within_horizon": weight,
                              "mean_minutes_saved": round(total / weight, 3) if weight else None}
    return out


def route(node, paths, horizon):
    if node is None or node not in paths:
        return {"status": "unsnapped" if node is None else "no_path", "minutes": None}
    time, entry = paths[node]
    if time > horizon:
        return {"status": "beyond_horizon", "minutes": None}
    return {"status": "timed", "minutes": time, "entrance": entry}


def draw(path, windows, features, nodes, ways, eligible, results):
    from rio_accessibility.flamengo_figures import (
        BEYOND_HORIZON, INK, MUTED, PALETTE, TIME_BANDS, label, map_panel, svg_document,
        travel_time_color,
    )

    roads = {key: [coordinates(nodes[i]) for i in refs(way)]
             for key, way in ways.items() if tags(way).get("highway")}
    items = [
        label(34, 48, "Walking to a bathing beach", 34, weight=700),
        label(34, 78, "Five local windows  /  2022 residents  /  2025 water-quality screen  /  Pilot entrances include unverified approaches", 16, MUTED),
    ]
    legend = [(f"≤ {t} min" if t == 15 else f"{t-15}–{t} min", color) for t, _, color in TIME_BANDS]
    legend.extend([("Over 60 min", BEYOND_HORIZON), ("Unresolved", PALETTE["unresolved"])])
    for i, (title, color) in enumerate(legend):
        x = 35 + i * 173
        items.extend([f'<rect x="{x}" y="102" width="24" height="16" fill="{color}"/>',
                      label(x+33, 116, title, 15)])
    titles = ["2025 baseline", "Restored water", "Restored + Icaraí links"]
    names = {"flamengo": "Flamengo", "botafogo-urca": "Botafogo / Urca", "icarai": "Icaraí",
             "boa-viagem": "Boa Viagem", "piratininga": "Piratininga"}
    for j, (window, title) in enumerate(names.items()):
        y = 187 + 351*j
        cells = [f for f in features if f["properties"]["window"] == window]
        bounds = windows[window]
        extent = [n + d for n, d in zip(bounds, (-.0015, -.0015, .0015, .0015))]
        items.append(label(34, y, f"{title}   /   {results[window]['residents']:,} residents", 21, weight=700))
        for i, scenario in enumerate(SCENARIOS):
            x = 34 + i*360
            count = results[window][scenario]["within"][30]
            items.append(label(x, y+26, f"{titles[i]}    ·    {count:,} within 30 min", 14, MUTED))
            panel, project = map_panel(x, y+39, 344, 270, extent, roads, cells, scenario, travel_time_color,
                                       clip_id=f"panel-{window}-{scenario}")
            items.extend(panel)
            for row in eligible[scenario]:
                px, py = project(coordinates(nodes[row["node"]]))
                if x+5 < px < x+339 and y+44 < py < y+304:
                    fill = "#ffbd34" if row["new"] else INK
                    items.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{fill}" stroke="white"/>')
    items.extend([
        label(34, 1938, "Dots show eligible entrances in view. Gold marks hypothetical links. Blank areas fall outside sampled occupied cells.", 15),
        label(34, 1964, "Local networks and destination lists are incomplete. North is up. Scale varies by row. Paquetá is reported separately.", 15),
        label(34, 1990, "IBGE Census 2022   /   INEA 2025   /   © OpenStreetMap contributors, ODbL", 14, MUTED),
    ])
    path.write_text(svg_document(1132, 2012, items))


def build(raw=Path("data/raw"), output=Path("data/derived")):
    study, pilot, entrance = map(config, ("study", "local-walk", "entrance-pilot"))
    walking = study["walking"]
    speed = walking["speed_kmh"] * 1000 / 60
    thresholds = sorted([walking["primary_threshold_minutes"], *walking["check_threshold_minutes"]])
    manifest = config("sources")["source"]
    grid = next(s for s in manifest if s["id"] == entrance["grid"])
    grid_path = raw / grid["filename"]
    sources = list(dict.fromkeys(s for site in entrance["site"] for s in site["sources"]))
    nodes, ways, hashes = load_walking_network(raw, manifest, sources)
    hashes[grid["id"]] = inspect_snapshot(grid_path, grid)["sha256"]
    edges = walk_edges(ways, nodes, speed, walking)
    reverse = defaultdict(list)
    for (a, b), (cost, _) in edges.items():
        reverse[b].append((a, cost))
    annual, water_hashes, audit = screens(raw, pilot["year"])
    destinations.build(raw, output)
    registered = json.loads((output / "beach-inventory.json").read_text())["entrances"]
    with Path("config/bay-stations.csv").open() as stream:
        areas = {r["campaign_code"]: r["treatment_area"] for r in csv.DictReader(stream)}
    entries = []

    def add(station, node, kind, connector=0):
        if node not in reverse or areas[station] not in {"bay", "alternative"}:
            raise ValueError(f"check {station} node and treatment")
        entries.append({"station": station, "node": node, "entrance_id": f"{station}-{node}",
                        "connector_minutes": connector, "bay": areas[station] == "bay",
                        "kind": kind, "new": kind == "hypothetical"})

    for r in registered:
        add(r["segment_id"], r["node"], "registered", r["connector_minutes"])
    corridor = config("flamengo-vermelha")
    add("FL004", corridor["flamengo_node"], "proxy")
    add("BT001", corridor["botafogo_proxy_node"], "proxy")
    for beach in config("ferry-beach-pilot")["beach"]:
        if beach["id"] != "icarai":
            add(beach["station"], beach["node"], "proxy")
    site = next(s for s in entrance["site"] if s["id"] == "icarai")
    approaches = endpoints(site, nodes, ways, edges, registered, study, speed, entrance["max_gap_m"])
    for r in approaches["with_new_links"]:
        add("IC001", r["node"], "proxy" if r in approaches["multiple"] else "hypothetical",
            r["connector_minutes"])

    features, seen = [], set()
    for window, bounds in pilot["windows"].items():
        origins, shapes = local_origins(grid_path, {
            "origin_bounds": bounds, "max_origin_displacement_m": walking["origin_snap_cap_m"]
        }, edges, ways, nodes)
        for r in origins:
            key = r["origin_id"]
            if key in seen:
                raise ValueError(f"overlapping origins {key}")
            seen.add(key)
            features.append({"type": "Feature", "properties": {**r, "window": window},
                             "geometry": {"type": "Polygon", "coordinates": shapes[key]}})
    report = {"year": pilot["year"], "sha256": hashes | water_hashes, "annual": annual,
              "eastern_station_years": audit, "entries": entries}
    for variant, subset in {
        "registered": [e for e in entries if e["kind"] == "registered"],
        "without_icarai": [e for e in entries if e["station"] != "IC001"],
        "without_boa_viagem": [e for e in entries if e["station"] != "BV001"],
        "without_botafogo": [e for e in entries if e["station"] != "BT001"],
        "pilot": entries,
    }.items():
        eligible = scenarios(subset, annual)
        paths = {k: nearest(reverse, v) for k, v in eligible.items()}
        if variant == "pilot":
            map_entries = eligible
        rows = []
        for feature in features:
            r = feature["properties"]
            results = {k: route(r["node"], p, walking["horizon_minutes"]) for k, p in paths.items()}
            rows.append({**r, **results})
            if variant == "pilot":
                r.update(results)
        report[variant] = {w: summarize([r for r in rows if r["window"] == w], thresholds)
                           for w in pilot["windows"]}
        report[variant]["mainland"] = summarize([r for r in rows if r["window"] != "paqueta"], thresholds)
        report[variant]["combined"] = summarize(rows, thresholds)
    for name, obj in [("local-walk.json", report), ("local-walk.geojson", {
        "type": "FeatureCollection", "features": features,
        "attribution": "IBGE 2022, INEA 2025, © OpenStreetMap contributors, ODbL",
    })]:
        (output / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    draw(output / "local-walk.svg", pilot["windows"], features, nodes, ways, map_entries, report["pilot"])
    return report


if __name__ == "__main__":
    build()
