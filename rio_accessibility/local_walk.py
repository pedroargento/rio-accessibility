"""Compare walking access to bathing beaches under 2025 records and restored bay water.

Five mainland windows and a separate Paquetá reach test. Destinations are
beaches, not stations: a beach qualifies when its stations are suitable
together on enough campaigns (the frozen multi-station rule applied to one
pilot year). Approaches come from the inventory's verified entrances and
provisional promenade tier, plus two reviewed proxies where neither exists.
"""

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import tomllib

from rio_accessibility import destinations
from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.ferry_bathing import station_audit
from rio_accessibility.ferry_beaches import load_walking_network
from rio_accessibility.flamengo import south_zone_screens
from rio_accessibility.flamengo_essay import local_origins
from rio_accessibility.network import walk_edges
from rio_accessibility.walking import nearest

SCENARIOS = ("baseline", "restored")
CHANGE = (
    ("newly_within_30", "Newly within 30 min", "#b8461b"),
    ("saved_10_plus", "10+ min shorter", "#e48a52"),
    ("saved_1_to_10", "1–10 min shorter", "#f5c8a0"),
    ("no_change", "No change", "#e2e8ea"),
)


def config(name):
    return tomllib.loads(Path(f"config/{name}.toml").read_text())


def joint_rule(days, settings):
    """Apply the annual rule to campaigns combined across a beach's stations."""
    classified = {day: status for day, status in days.items() if status is not None}
    quarters = sorted({(int(day[5:7]) - 1) // 3 + 1 for day in classified})
    suitable = sum(classified.values())
    if len(classified) < settings["min_classified_campaigns_per_year"] or quarters != [1, 2, 3, 4]:
        return None, len(classified), suitable
    return suitable / len(classified) >= settings["reliability_threshold"], len(classified), suitable


def beach_status(raw, year, beaches):
    """Return {beach_id: True, False or None} for one year under the joint station rule."""
    settings = config("study")["water_quality"]
    extra = defaultdict(dict)
    for beach in beaches.values():
        for code in beach["station_codes"].split():
            extra[beach["source_id"]][code] = beach["beach_name"]
    east, records = station_audit(raw, extra)
    by_station = defaultdict(dict)
    for station, day, status, _ in records:
        if day.startswith(str(year)):
            by_station[station][day] = {"própria": True, "imprópria": False}.get(status)
    south = south_zone_screens(raw)
    status, detail = {}, {}
    for key, beach in beaches.items():
        codes = beach["station_codes"].split()
        if key in south["undivided_beach_sensitivity"]:
            entry = south["undivided_beach_sensitivity"][key]["years"][str(year)]
            status[key] = entry["qualifies"]
            detail[key] = {"classified": entry["classified"], "suitable": entry["suitable"],
                           "stations": codes, "evidence": "south_zone_combined_by_date"}
            continue
        if len(codes) == 1 and codes[0] in south["stations"]:
            entry = south["stations"][codes[0]]["years"][str(year)]
            status[key] = entry["qualifies"]
            detail[key] = {"classified": entry["classified"], "suitable": entry["suitable"],
                           "stations": codes, "evidence": entry["evidence"]}
            continue
        if not codes or any(code not in by_station for code in codes):
            status[key] = None
            detail[key] = {"stations": codes, "evidence": "no_history_for_year"}
            continue
        shared = set.intersection(*(set(by_station[code]) for code in codes))
        days = {}
        for day in shared:
            values = [by_station[code][day] for code in codes]
            days[day] = None if None in values else all(values)
        status[key], classified, suitable = joint_rule(days, settings)
        detail[key] = {"classified": classified, "suitable": suitable, "stations": codes,
                       "evidence": "combined_by_date"}
    hashes = east["source_sha256"] | south["stations"]["FL004"]["source_sha256"]
    return status, detail, hashes


def scenarios(entries, status, areas):
    """Baseline keeps qualifying beaches. Restoration adds every bay beach (restore policy)."""
    eligible = {name: [] for name in SCENARIOS}
    for entry in entries:
        passes, area = status[entry["beach_id"]], areas[entry["beach_id"]]
        if area not in {"bay", "alternative"}:
            raise ValueError(f"unclassified destination {entry['beach_id']}")
        if passes:
            eligible["baseline"].append(entry)
        if passes or area == "bay":
            eligible["restored"].append(entry)
    return eligible


def route(node, paths, horizon, beach_of):
    if node is None or node not in paths:
        return {"status": "unsnapped" if node is None else "no_path", "minutes": None}
    time, entry = paths[node]
    if time > horizon:
        return {"status": "beyond_horizon", "minutes": None}
    return {"status": "timed", "minutes": round(time, 3), "beach_id": beach_of[entry]}


def change(base, restored, threshold):
    if restored["status"] in {"unsnapped", "no_path"}:
        return {"status": restored["status"], "minutes": None}
    after = restored["minutes"]
    before = base["minutes"]
    if after is not None and after <= threshold and (before is None or before > threshold):
        return {"status": "newly_within_30", "minutes": None}
    if after is not None and before is not None and before - after >= 10:
        return {"status": "saved_10_plus", "minutes": round(before - after, 3)}
    if after is not None and before is not None and before - after >= 1:
        return {"status": "saved_1_to_10", "minutes": round(before - after, 3)}
    return {"status": "no_change", "minutes": None}


def summarize(rows, thresholds, primary):
    out = {"cells": len(rows), "residents": sum(r["residents"] for r in rows)}
    for name in SCENARIOS:
        counts = Counter()
        for r in rows:
            counts[r[name]["status"]] += r["residents"]
        out[name] = {
            "status": dict(counts),
            "within": {t: sum(r["residents"] for r in rows if r[name]["minutes"] is not None
                              and r[name]["minutes"] <= t) for t in thresholds},
        }
    gained = Counter()
    weight = total = 0
    for r in rows:
        before, after = r["baseline"]["minutes"], r["restored"]["minutes"]
        if before is not None and (after is None or after > before + 1e-8):
            raise ValueError("restoration lengthened a route")
        if after is not None and after <= primary and (before is None or before > primary):
            gained[r["restored"]["beach_id"]] += r["residents"]
        if before is not None and after is not None:
            weight += r["residents"]
            total += r["residents"] * (before - after)
    out["newly_within_primary_by_beach"] = dict(gained.most_common())
    changes = Counter()
    for r in rows:
        changes[r["change"]["status"]] += r["residents"]
    out["change_residents"] = dict(changes)
    # Mean saving among residents timed in both scenarios. Residents beyond the
    # horizon at baseline are excluded, so this understates gains where the
    # baseline had no beach within an hour.
    out["mean_minutes_saved_timed_in_both"] = {"residents": weight,
                                               "minutes": round(total / weight, 3) if weight else None}
    return out


def change_color(route):
    from rio_accessibility.flamengo_figures import PALETTE

    colors = {key: color for key, _, color in CHANGE}
    return colors.get(route["status"], PALETTE["unresolved"])


def draw(path, windows, features, nodes, ways, eligible, results, primary):
    from rio_accessibility.flamengo_figures import (
        BEYOND_HORIZON, INK, MUTED, PALETTE, TIME_BANDS, label, map_panel, svg_document,
        travel_time_color,
    )

    roads = {key: [coordinates(nodes[i]) for i in refs(way)]
             for key, way in ways.items() if tags(way).get("highway")}
    items = [
        label(34, 48, "Walking to a bathing beach", 34, weight=700),
        label(34, 78, "Five local windows  /  2022 residents  /  2025 records against restored bay water  /  Promenade approaches provisional", 16, MUTED),
    ]
    legend = [(f"≤ {t} min" if t == 15 else f"{t-15}–{t} min", color) for t, _, color in TIME_BANDS]
    legend.extend([("Over 60 min", BEYOND_HORIZON), ("Unresolved", PALETTE["unresolved"])])
    for i, (title, color) in enumerate(legend):
        x = 35 + i * 173
        items.extend([f'<rect x="{x}" y="102" width="24" height="16" fill="{color}"/>',
                      label(x + 33, 116, title, 15)])
    for i, (_, title, color) in enumerate(CHANGE):
        x = 35 + i * 230
        items.extend([f'<rect x="{x}" y="128" width="24" height="16" fill="{color}"/>',
                      label(x + 33, 142, title, 15)])
    titles = ["2025 records", "Restored bay water", "What changes"]
    names = {"flamengo": "Flamengo", "botafogo-urca": "Botafogo / Urca", "icarai": "Icaraí",
             "boa-viagem": "Boa Viagem", "piratininga": "Piratininga"}
    for j, (window, title) in enumerate(names.items()):
        y = 207 + 351 * j
        cells = [f for f in features if f["properties"]["window"] == window]
        bounds = windows[window]
        extent = [n + d for n, d in zip(bounds, (-.0015, -.0015, .0015, .0015))]
        result = results[window]
        items.append(label(34, y, f"{title}   /   {result['residents']:,} residents", 21, weight=700))
        panels = [("baseline", travel_time_color), ("restored", travel_time_color), ("change", change_color)]
        for i, (scenario, color) in enumerate(panels):
            x = 34 + i * 360
            if scenario == "change":
                gained = sum(result["newly_within_primary_by_beach"].values())
                caption = f"{titles[i]}    ·    +{gained:,} within {primary} min"
            else:
                caption = f"{titles[i]}    ·    {result[scenario]['within'][primary]:,} within {primary} min"
            items.append(label(x, y + 26, caption, 14, MUTED))
            panel, project = map_panel(x, y + 39, 344, 270, extent, roads, cells, scenario, color,
                                       clip_id=f"panel-{window}-{scenario}")
            items.extend(panel)
            for row in eligible.get(scenario, eligible["restored"]):
                px, py = project(coordinates(nodes[row["node"]]))
                if x + 5 < px < x + 339 and y + 44 < py < y + 304:
                    items.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="{INK}"/>')
    items.extend([
        label(34, 1958, "Dots show beach approaches in view: verified entrances and provisional promenade points. Blank areas fall outside sampled occupied cells.", 15),
        label(34, 1984, "Local networks and destination lists are incomplete. North is up. Scale varies by row. Paquetá is reported separately.", 15),
        label(34, 2010, "IBGE Census 2022   /   INEA 2025   /   © OpenStreetMap contributors, ODbL", 14, MUTED),
    ])
    path.write_text(svg_document(1132, 2032, items))


def run(entries, status, areas, reverse, features, walking, thresholds, beach_of):
    eligible = scenarios(entries, status, areas)
    paths = {k: nearest(reverse, v) for k, v in eligible.items()}
    rows = []
    for feature in features:
        r = feature["properties"]
        result = {k: route(r["node"], p, walking["horizon_minutes"], beach_of) for k, p in paths.items()}
        result["change"] = change(result["baseline"], result["restored"], walking["primary_threshold_minutes"])
        rows.append({**{k: r[k] for k in ("origin_id", "residents", "node", "window")}, **result})
    return eligible, rows


def report_for(rows, windows, thresholds, primary):
    out = {w: summarize([r for r in rows if r["window"] == w], thresholds, primary) for w in windows}
    out["mainland"] = summarize([r for r in rows if r["window"] != "paqueta"], thresholds, primary)
    return out


def build(raw=Path("data/raw"), output=Path("data/derived")):
    study, pilot = config("study"), config("local-walk")
    walking = study["walking"]
    primary = walking["primary_threshold_minutes"]
    speed = walking["speed_kmh"] * 1000 / 60
    thresholds = sorted([primary, *walking["check_threshold_minutes"]])
    manifest = config("sources")["source"]
    grid = next(s for s in manifest if s["id"] == pilot["grid"])
    grid_path = raw / grid["filename"]
    nodes, ways, hashes = load_walking_network(raw, manifest, pilot["walk_sources"])
    hashes[grid["id"]] = inspect_snapshot(grid_path, grid)["sha256"]

    def graph(settings):
        edges = walk_edges(ways, nodes, speed, settings)
        reverse = defaultdict(list)
        for (a, b), (cost, _) in edges.items():
            reverse[b].append((a, cost))
        return edges, reverse

    edges, reverse = graph(walking)
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        beaches = {row["beach_id"]: row for row in csv.DictReader(stream)}
    areas = {key: row["area"] for key, row in beaches.items()}
    status, detail, water_hashes = beach_status(raw, pilot["year"], beaches)

    destinations.build(raw, output)
    inventory = json.loads((output / "beach-inventory.json").read_text())
    entries = []

    def add(beach_id, node, kind, connector):
        if node not in reverse:
            raise ValueError(f"approach {node} for {beach_id} is outside the walking graph")
        entries.append({"beach_id": beach_id, "node": node, "kind": kind,
                        "entrance_id": f"{kind}-{beach_id}-{node}", "connector_minutes": connector})

    for row in inventory["entrances"]:
        add(row["beach_id"], row["node"], "verified", row["connector_minutes"])
    for row in inventory["promenade_approaches"]:
        if row["node"] in nodes:
            add(row["beach_id"], row["node"], "promenade", row["connector_minutes"])
    for row in pilot["proxy"]:
        add(row["beach_id"], row["node"], "proxy", 0)
    beach_of = {e["entrance_id"]: e["beach_id"] for e in entries}
    missing = {e["beach_id"] for e in entries if status[e["beach_id"]] is None}

    features, seen = [], set()
    for window, bounds in pilot["windows"].items():
        origins, shapes = local_origins(grid_path, {
            "origin_bounds": bounds, "max_origin_displacement_m": walking["origin_snap_cap_m"]
        }, edges, ways, nodes)
        for r in origins:
            if r["origin_id"] in seen:
                raise ValueError(f"overlapping origins {r['origin_id']}")
            seen.add(r["origin_id"])
            features.append({"type": "Feature", "properties": {**r, "window": window},
                             "geometry": {"type": "Polygon", "coordinates": shapes[r["origin_id"]]}})

    report = {
        "year": pilot["year"], "sha256": hashes | water_hashes,
        "beach_status": {k: {"qualifies": status[k], "area": areas[k], **detail[k]}
                         for k in sorted({e["beach_id"] for e in entries})},
        "unknown_bay_beaches_restored": sorted(missing),
        "approaches": dict(Counter(f"{e['beach_id']}:{e['kind']}" for e in entries)),
        "known_missing_alternatives": pilot["known_missing_alternatives"],
    }
    variants = {
        "pilot": (entries, reverse),
        "verified_only": ([e for e in entries if e["kind"] == "verified"], reverse),
        "pre_correction_profile": (entries, graph({**walking, "respect_access_no": False})[1]),
    }
    for name, (subset, graph_reverse) in variants.items():
        eligible, rows = run(subset, status, areas, graph_reverse, features, walking, thresholds, beach_of)
        report[name] = report_for(rows, pilot["windows"], thresholds, primary)
        if name == "pilot":
            map_entries = eligible
            for feature, row in zip(features, rows):
                feature["properties"].update({k: row[k] for k in (*SCENARIOS, "change")})
    for name, obj in [("local-walk.json", report), ("local-walk.geojson", {
        "type": "FeatureCollection", "features": features,
        "attribution": "IBGE 2022, INEA 2025, © OpenStreetMap contributors, ODbL",
    })]:
        (output / name).write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False) + "\n")
    draw(output / "local-walk.svg", pilot["windows"], features, nodes, ways, map_entries,
         report["pilot"], primary)
    return report


if __name__ == "__main__":
    result = build()
    for key in ("pilot", "verified_only", "pre_correction_profile"):
        mainland = result[key]["mainland"]
        print(key, {s: mainland[s]["within"] for s in SCENARIOS})
