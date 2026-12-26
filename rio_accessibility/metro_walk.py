"""Walking routes on the metropolitan network.

Engine pieces used by the metropolitan run and the pilot check:

- `load_network` reads data/derived/walk-network into compressed adjacency
  arrays (edges are stored in both directions, so the reverse graph is the
  graph itself).
- `snap_origins` applies the pilot origin rule to every populated grid cell:
  the node inside the cell, on a local street or footpath, nearest the cell
  centre and within `origin_snap_cap_m`; otherwise the cell is unsnapped.
- `nearest_approach` runs one multi-source shortest-path search from every
  eligible beach approach, stopping at the horizon, and returns each node's
  time to its nearest approach and that approach's label. Ties are broken by
  label, as in the pilot engine (`walking.nearest`).

`uv run python -m rio_accessibility.metro_walk --pilot-check` reruns the
six local windows on the regional network with the pilot's approaches and
water status, and compares every cell with the pilot output.
"""

import argparse
from collections import Counter
import heapq
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import pandas as pd

LOCAL_TYPES = ("residential", "unclassified", "living_street", "footway", "pedestrian", "path")


def load_network(folder, speed_m_per_minute):
    nodes = pd.read_parquet(folder / "nodes.parquet")
    edges = pd.read_parquet(folder / "edges.parquet")
    ways = pd.read_parquet(folder / "ways.parquet")
    index = pd.Series(np.arange(len(nodes)), index=nodes["node_id"].values)
    u = index.loc[edges["u"].values].values
    v = index.loc[edges["v"].values].values
    order = np.lexsort((v, u))
    u, v = u[order], v[order]
    minutes = (edges["length_m"].values / speed_m_per_minute)[order]
    indptr = np.zeros(len(nodes) + 1, dtype=np.int64)
    np.add.at(indptr, u + 1, 1)
    indptr = np.cumsum(indptr)
    local_ways = set(ways.loc[ways["highway"].isin(LOCAL_TYPES), "way_id"].tolist())
    local = np.zeros(len(nodes), dtype=bool)
    on_local = edges["way_id"].isin(local_ways).values
    local[index.loc[edges.loc[on_local, "u"].values].values] = True
    arterials = set(tomllib.loads(Path("config/study.toml").read_text())["walking"]["approach_arterials"])
    calm_ways = set(ways.loc[~ways["highway"].isin(arterials), "way_id"].tolist())
    calm = np.zeros(len(nodes), dtype=bool)
    calm[index.loc[edges.loc[edges["way_id"].isin(calm_ways).values, "u"].values].values] = True
    return {"node_id": nodes["node_id"].values, "lon": nodes["lon"].values, "lat": nodes["lat"].values,
            "index": index, "indptr": indptr, "indices": v, "minutes": minutes, "local": local, "calm": calm,
            "component": component_labels(len(nodes), u, v)}


def component_labels(n, u, v):
    """Connected component label per node (union-find over the edge arrays)."""
    parent = np.arange(n)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in zip(u.tolist(), v.tolist()):
        ra, rb = root(a), root(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return np.array([root(i) for i in range(n)])


def snap_origins(cells, network, cap_m, metric_crs, calm=None):
    """Return cell_id -> node index (-1 if unsnapped), displacement in metres and snap tier.

    Tier 1 is the pilot rule: the local street or footpath node inside the
    cell nearest its centre. Cells without one fall back to tier 2, the
    nearest walkable non-arterial node inside the cell, then tier 3, the
    nearest such node within the cap of the centre even outside the cell.
    Every tier respects `cap_m`. `calm` marks non-arterial nodes; without it
    only tier 1 runs.
    """
    polygons = cells[["cell_id", "geometry"]].to_crs(metric_crs)
    centres = gpd.GeoSeries(gpd.points_from_xy(cells["centre_lon"], cells["centre_lat"]),
                            crs="EPSG:4326").to_crs(metric_crs)
    centre_of = pd.Series(list(zip(centres.x, centres.y)), index=cells["cell_id"].values)

    def points(mask):
        return gpd.GeoDataFrame({"node": np.flatnonzero(mask)},
                                geometry=gpd.points_from_xy(network["lon"][mask], network["lat"][mask]),
                                crs="EPSG:4326").to_crs(metric_crs)

    def inside_best(mask, todo):
        inside = gpd.sjoin(points(mask), polygons[polygons["cell_id"].isin(todo)], predicate="within", how="inner")
        if inside.empty:
            return pd.DataFrame(columns=["node", "distance_m"])
        xy = np.array(centre_of.loc[inside["cell_id"]].tolist())
        inside["distance_m"] = np.hypot(inside.geometry.x.values - xy[:, 0], inside.geometry.y.values - xy[:, 1])
        return inside.sort_values(["distance_m", "node"]).drop_duplicates("cell_id").set_index("cell_id")

    out = pd.DataFrame({"cell_id": cells["cell_id"].values, "node": -1, "displacement_m": np.nan, "tier": 0})
    out = out.set_index("cell_id")

    def take(best, tier):
        ok = best[best["distance_m"] <= cap_m]
        ok = ok[out.loc[ok.index, "node"] < 0]
        out.loc[ok.index, "node"] = ok["node"].astype(np.int64)
        out.loc[ok.index, "displacement_m"] = ok["distance_m"].round(1)
        out.loc[ok.index, "tier"] = tier

    take(inside_best(network["local"], out.index), 1)
    if calm is not None:
        todo = out.index[out["node"] < 0]
        take(inside_best(calm, todo), 2)
        todo = out.index[out["node"] < 0]
        if len(todo):
            tree_points = points(calm)
            tree = __import__("shapely").STRtree(tree_points.geometry.values)
            sites = gpd.GeoSeries(gpd.points_from_xy([centre_of[c][0] for c in todo], [centre_of[c][1] for c in todo]),
                                  crs=metric_crs)
            idx = tree.nearest(sites.values)
            best = pd.DataFrame({"node": tree_points["node"].values[idx],
                                 "distance_m": sites.distance(gpd.GeoSeries(tree_points.geometry.values[idx],
                                                                            crs=metric_crs), align=False).values},
                                index=todo)
            take(best, 3)
    out["node"] = out["node"].astype(np.int64)
    return out.reset_index()


def nearest_approach(network, approaches, horizon):
    """Multi-source search. `approaches` are (node index, connector minutes, label)."""
    n = len(network["node_id"])
    cost = np.full(n, np.inf)
    label = np.full(n, -1, dtype=np.int64)
    labels = sorted({a[2] for a in approaches})
    code = {name: i for i, name in enumerate(labels)}
    queue = []
    for node, connector, name in approaches:
        candidate = (connector, code[name])
        if candidate < (cost[node], label[node] if label[node] >= 0 else np.iinfo(np.int64).max):
            cost[node], label[node] = candidate
            heapq.heappush(queue, (connector, code[name], node))
    indptr, indices, minutes = network["indptr"], network["indices"], network["minutes"]
    done = np.zeros(n, dtype=bool)
    while queue:
        c, lab, node = heapq.heappop(queue)
        if done[node] or (c, lab) != (cost[node], label[node]):
            continue
        done[node] = True
        if c > horizon:
            continue
        for k in range(indptr[node], indptr[node + 1]):
            nxt = indices[k]
            candidate = c + minutes[k]
            if candidate < cost[nxt] or (candidate == cost[nxt] and lab < label[nxt]):
                cost[nxt], label[nxt] = candidate, lab
                heapq.heappush(queue, (candidate, lab, nxt))
    reachable = set(network["component"][[a[0] for a in approaches]].tolist())
    return cost, label, labels, reachable


def route(node, cost, label, labels, horizon, component=None, reachable=None):
    """Classify one origin. The search stops at the horizon, so an unreached
    node is beyond the horizon when its component holds an approach."""
    if node < 0:
        return {"status": "unsnapped", "minutes": None}
    if not np.isfinite(cost[node]):
        beyond = component is not None and component[node] in reachable
        return {"status": "beyond_horizon" if beyond else "no_path", "minutes": None}
    if cost[node] > horizon:
        return {"status": "beyond_horizon", "minutes": None}
    return {"status": "timed", "minutes": round(float(cost[node]), 3), "approach": labels[label[node]]}


def pilot_check(derived):
    """Rerun the local windows on the regional network and compare with local-walk."""
    study = tomllib.loads(Path("config/study.toml").read_text())
    walking = study["walking"]
    horizon = walking["horizon_minutes"]
    network = load_network(derived / "walk-network", walking["speed_kmh"] * 1000 / 60)
    pilot = json.loads((derived / "local-walk.json").read_text())
    features = json.loads((derived / "local-walk.geojson").read_text())["features"]
    inventory = json.loads((derived / "beach-inventory.json").read_text())
    pilot_config = tomllib.loads(Path("config/local-walk.toml").read_text())
    status = {k: v["qualifies"] for k, v in pilot["beach_status"].items()}
    area = {k: v["area"] for k, v in pilot["beach_status"].items()}

    raw = ([("verified", r["beach_id"], r["node"], r["connector_minutes"]) for r in inventory["entrances"]]
           + [("promenade", r["beach_id"], r["node"], r["connector_minutes"])
              for r in inventory["promenade_approaches"]]
           + [("proxy", r["beach_id"], r["node"], 0) for r in pilot_config["proxy"]])
    present, missing = [], Counter()
    for kind, beach, node, connector in raw:
        if int(node) in network["index"].index:
            present.append((int(network["index"][int(node)]), connector, f"{beach}|{kind}-{beach}-{node}"))
        else:
            missing[f"{beach}:{kind}"] += 1
    scenarios = {
        "baseline": [a for a in present if status[a[2].split("|")[0]]],
        "restored": [a for a in present if status[a[2].split("|")[0]] or area[a[2].split("|")[0]] == "bay"],
    }
    results = {k: nearest_approach(network, v, horizon) for k, v in scenarios.items()}

    cells = gpd.read_parquet(derived / "population-cells.parquet")
    ids = {f["properties"]["origin_id"] for f in features}
    cells = cells[cells["cell_id"].isin(ids)].reset_index(drop=True)
    snapped = snap_origins(cells, network, walking["origin_snap_cap_m"],
                           study["study"]["local_metric_crs"]).set_index("cell_id")

    primary = walking["primary_threshold_minutes"]
    rows, differences = [], Counter()
    for feature in features:
        p = feature["properties"]
        node = int(snapped.loc[p["origin_id"], "node"]) if p["origin_id"] in snapped.index else -1
        row = {"origin_id": p["origin_id"], "window": p["window"], "residents": p["residents"]}
        for name, (cost, label, labels, reachable) in results.items():
            new = route(node, cost, label, labels, horizon, network["component"], reachable)
            old = p[name]
            row[name] = {"pilot": old.get("minutes"), "regional": new["minutes"],
                         "pilot_status": old["status"], "regional_status": new["status"]}
            if old["status"] != new["status"]:
                differences[f"{name}:{old['status']}->{new['status']}"] += p["residents"]
            elif old.get("minutes") is not None and abs(old["minutes"] - new["minutes"]) > 2:
                differences[f"{name}:timed, differs by more than 2 minutes"] += p["residents"]
        rows.append(row)

    def within(name, key, frame):
        return sum(r["residents"] for r in frame if r[name][key] is not None and r[name][key] <= primary)

    summary = {}
    for window in [*pilot_config["windows"], "mainland"]:
        frame = [r for r in rows if (r["window"] == window) or (window == "mainland" and r["window"] != "paqueta")]
        summary[window] = {
            "residents": sum(r["residents"] for r in frame),
            **{f"{name}_within_{primary}": {"pilot": within(name, "pilot", frame),
                                            "regional": within(name, "regional", frame)}
               for name in results},
        }
    timed = [r["baseline"]["pilot"] - r["baseline"]["regional"] for r in rows
             if r["baseline"]["pilot"] is not None and r["baseline"]["regional"] is not None]
    shifted = [(r["window"], r["restored"]["pilot"], r["restored"]["regional"], r["residents"]) for r in rows
               if r["restored"]["pilot"] is not None and r["restored"]["regional"] is not None
               and abs(r["restored"]["pilot"] - r["restored"]["regional"]) > 2]
    report = {
        "restored_shifts_over_2_minutes": [
            {"window": w, "pilot": a, "regional": b, "residents": n} for w, a, b, n in sorted(shifted)],
        "approaches_missing_from_regional_network": dict(missing),
        "approaches_used": len(present),
        "unsnapped_regional": int((snapped["node"] < 0).sum()),
        "unsnapped_pilot": sum(1 for f in features if f["properties"]["baseline"]["status"] == "unsnapped"),
        "windows": summary,
        "residents_by_difference": dict(differences),
        "baseline_minutes_pilot_minus_regional": {
            "cells": len(timed), "median": round(float(np.median(timed)), 2) if timed else None,
            "p05": round(float(np.percentile(timed, 5)), 2) if timed else None,
            "p95": round(float(np.percentile(timed, 95)), 2) if timed else None},
    }
    (derived / "metro-walk-pilot-check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


def basin_items(approaches):
    """Approach items for open artificial bathing basins (config/artificial-basins.csv).

    A basin is reached through its proxy beach's approaches and counts as
    available in both scenarios. Used only for the paired sensitivity: the
    frozen headline leaves basins out.
    """
    import csv
    with Path("config/artificial-basins.csv").open(encoding="utf-8") as stream:
        proxies = {r["proxy_beach"]: r["basin_id"] for r in csv.DictReader(stream) if r["status"] == "open"}
    return [(row["index"], row["connector_minutes"], f"{proxies[row['beach_id']]}|basin|{row['node_id']}")
            for row in approaches if row["beach_id"] in proxies]


def eligible(approaches, screen, period, policy, excluded=()):
    """Return (baseline, restored) approach lists for one water period and unknown policy.

    Bay segments are eligible at baseline when their station passes the
    period; restoration adds every bay approach. Unknown or unmonitored bay
    beaches follow `policy` (restore, exclude, eligible_in_both). Outside-bay
    alternatives are held fixed at their 2023-2025 segment status in every
    scenario, so paired comparisons vary only bay water.
    """
    base, restored = [], []
    for row in approaches:
        beach = screen[row["beach_id"]]
        if row["beach_id"] in excluded:
            continue
        segments = {g["station"]: g for g in beach["segments"]}
        def passes(key):
            if row["segment"] in segments:
                return segments[row["segment"]][key] == "pass"
            return beach[key] == "pass"
        item = (row["index"], row["connector_minutes"], f"{row['beach_id']}|{row['segment']}|{row['node_id']}")
        if beach["area"] != "bay":
            if passes("baseline"):
                base.append(item)
                restored.append(item)
            continue
        status = beach[period]
        known = status in {"pass", "partial", "fail"}
        if known:
            if passes(period):
                base.append(item)
            restored.append(item)
        elif policy == "restore":
            restored.append(item)
        elif policy == "eligible_in_both":
            base.append(item)
            restored.append(item)
    return base, restored


def run(derived):
    """Metropolitan walking estimate with the frozen scenarios and sensitivities."""
    study = tomllib.loads(Path("config/study.toml").read_text())
    walking, rule = study["walking"], study["water_quality"]
    horizon, primary = walking["horizon_minutes"], walking["primary_threshold_minutes"]
    thresholds = sorted({primary, *walking["check_threshold_minutes"]})
    network = load_network(derived / "walk-network", walking["speed_kmh"] * 1000 / 60)
    screen = {b["beach_id"]: b for b in json.loads((derived / "destination-screen.json").read_text())["beaches"]}
    approaches = pd.read_parquet(derived / "approaches.parquet")
    approaches["index"] = network["index"].loc[approaches["node_id"].values].values
    rows = approaches.to_dict("records")
    with Path("config/access-barriers.csv").open(encoding="utf-8") as stream:
        closed = {r["beach_id"] for r in __import__("csv").DictReader(stream) if r["status"] == "closed"}

    cells = gpd.read_parquet(derived / "population-cells.parquet")
    snapped = snap_origins(cells, network, walking["origin_snap_cap_m"], study["study"]["local_metric_crs"],
                           network["calm"])
    cells = cells.drop(columns="geometry").merge(snapped, on="cell_id")
    units = pd.read_parquet(derived / "case-cells.parquet")
    cells = cells.merge(units, on="cell_id", how="left")
    nodes = cells["node"].values
    residents = cells["residents"].values

    searches = {}

    def minutes(items):
        key = tuple(sorted(i[2] for i in items))
        if key not in searches:
            cost, label, labels, reachable = nearest_approach(network, items, horizon)
            times = np.where(nodes >= 0, cost[np.maximum(nodes, 0)], np.nan)
            times[nodes < 0] = np.nan
            beach = np.array([labels[label[n]].split("|")[0] if n >= 0 and label[n] >= 0 and cost[n] <= horizon
                              else "" for n in nodes], dtype=object)
            comp = network["component"][np.maximum(nodes, 0)]
            status = np.where(nodes < 0, "unsnapped",
                     np.where(np.isfinite(times) & (times <= horizon), "timed",
                     np.where(np.isin(comp, list(reachable)), "beyond_horizon", "no_path")))
            searches[key] = (np.where(status == "timed", times, np.nan), beach, status)
        return searches[key]

    def within(times, t):
        return int(residents[np.nan_to_num(times, nan=np.inf) <= t].sum())

    def compare(base_items, restored_items):
        tb, bb, sb = minutes(base_items)
        tr, br, sr = minutes(restored_items)
        newly = (np.nan_to_num(tb, nan=np.inf) > primary) & (np.nan_to_num(tr, nan=np.inf) <= primary)
        return {
            "within": {str(t): {"baseline": within(tb, t), "restored": within(tr, t)} for t in thresholds},
            "newly_within_primary": int(residents[newly].sum()),
            "status_restored": {k: int(residents[sr == k].sum()) for k in np.unique(sr)},
        }, newly, tr, br, tb, bb

    scenarios = {}
    for policy in ("restore", "exclude", "eligible_in_both"):
        base, restored = eligible(rows, screen, "baseline", policy)
        scenarios[f"2023_2025_{policy}"] = compare(base, restored)[0]
    headline, newly, t_rest, b_rest, t_base, b_base = compare(*eligible(rows, screen, "baseline", "restore"))
    recent_base, _ = eligible(rows, screen, "recent", "restore")
    t_recent, b_recent, _ = minutes(recent_base)
    decomposition = {
        "within_primary_2023_2025": within(t_base, primary),
        "within_primary_2024_2025": within(t_recent, primary),
        "within_primary_restored": within(t_rest, primary),
    }
    decomposition["realized"] = decomposition["within_primary_2024_2025"] - decomposition["within_primary_2023_2025"]
    decomposition["remaining"] = decomposition["within_primary_restored"] - decomposition["within_primary_2024_2025"]
    barrier = compare(*eligible(rows, screen, "baseline", "restore", excluded=closed))[0]
    basins = basin_items(rows)
    base_h, restored_h = eligible(rows, screen, "baseline", "restore")
    with_basins = compare(base_h + basins, restored_h + basins)[0]

    frame = pd.DataFrame({"cell_id": cells["cell_id"], "municipality_ibge": cells["municipality_ibge"],
                          "unit_id": cells["unit_id"], "residents": residents, "newly": newly,
                          "beach_restored": b_rest})
    by_municipality = frame.groupby("municipality_ibge").apply(
        lambda f: {"residents": int(f["residents"].sum()), "newly_within_primary": int(f.loc[f["newly"], "residents"].sum())},
        include_groups=False).to_dict()
    by_unit = frame.dropna(subset=["unit_id"]).groupby("unit_id").apply(
        lambda f: {"residents": int(f["residents"].sum()), "newly_within_primary": int(f.loc[f["newly"], "residents"].sum())},
        include_groups=False).to_dict()
    by_beach = frame[frame["newly"]].groupby("beach_restored")["residents"].sum().sort_values(ascending=False)
    report = {
        "residents": int(residents.sum()),
        "unsnapped_residents": int(residents[nodes < 0].sum()),
        "residents_by_snap_tier": {str(k): int(v) for k, v in cells.groupby("tier")["residents"].sum().items()},
        "headline": headline,
        "realized_and_remaining": decomposition,
        "unknown_policy_sensitivity": scenarios,
        "excluding_documented_barriers": barrier,
        "artificial_basins_available_today": with_basins,
        "newly_within_primary_by_municipality": by_municipality,
        "newly_within_primary_by_case_unit": by_unit,
        "newly_within_primary_by_restored_beach": {k: int(v) for k, v in by_beach.items()},
        "approaches": {"beaches": int(approaches["beach_id"].nunique()), "points": len(approaches)},
    }
    out = pd.DataFrame({"cell_id": cells["cell_id"], "residents": residents,
                        "minutes_baseline": np.round(t_base, 3), "minutes_recent": np.round(t_recent, 3),
                        "minutes_restored": np.round(t_rest, 3), "beach_baseline": b_base,
                        "beach_recent": b_recent, "beach_restored": b_rest,
                        # unsnapped or no path to any approach: the route is unresolved, not
                        # beyond the horizon (figures hatch these cells).
                        "status": minutes(restored_h)[2]})
    out.to_parquet(derived / "metro-walk-cells.parquet", index=False)
    (derived / "metro-walk.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument("--pilot-check", action="store_true")
    args = parser.parse_args()
    result = pilot_check(args.derived) if args.pilot_check else run(args.derived)
    print(json.dumps(result, indent=2, ensure_ascii=False))
