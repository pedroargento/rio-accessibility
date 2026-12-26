"""Metropolitan driving estimate under the frozen [driving] settings.

Drivable approaches are nodes not on motorway or trunk roads within
`approach_gap_m` of each beach's mapped sand (data/derived/beach-sand.parquet);
a beach with no such node uses the nearest one within `station_fallback_m` of
its sand, and a beach without an outline the nearest within
`station_fallback_m` of an INEA station; beaches marked closed in config/access-barriers.csv are excluded.
Each approach takes its station segment's water status, and the scenarios
reuse the walking run's eligibility rule (`metro_walk.eligible`).

The search runs backwards from every eligible approach over reversed
directed edges, so each node gets its driving time to the nearest approach.
Origins snap to the nearest drivable non-motorway node within
`origin_snap_cap_m` of the cell centre.

Outputs: data/derived/metro-drive.json and metro-drive-cells.parquet.
"""

import argparse
import csv
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from rio_accessibility.metro_walk import basin_items, component_labels, eligible, nearest_approach
from rio_accessibility.screen import segment_for

RIO_IBGE = "3304557"


def load_reverse(folder, factor=1.0):
    """Reversed directed graph in compressed arrays, minutes at speed × factor."""
    nodes = pd.read_parquet(folder / "nodes.parquet")
    edges = pd.read_parquet(folder / "edges.parquet")
    ways = pd.read_parquet(folder / "ways.parquet")
    index = pd.Series(np.arange(len(nodes)), index=nodes["node_id"].values)
    u = index.loc[edges["u"].values].values
    v = index.loc[edges["v"].values].values
    minutes = edges["length_m"].values / (edges["speed_kmh"].values * factor * 1000 / 60)
    order = np.lexsort((u, v))
    head, tail, minutes = v[order], u[order], minutes[order]
    indptr = np.zeros(len(nodes) + 1, dtype=np.int64)
    np.add.at(indptr, head + 1, 1)
    indptr = np.cumsum(indptr)
    return {"node_id": nodes["node_id"].values, "lon": nodes["lon"].values, "lat": nodes["lat"].values,
            "index": index, "indptr": indptr, "indices": tail, "minutes": minutes,
            "edges": edges, "ways": ways, "component": component_labels(len(nodes), u, v)}


def stoppable(network, no_stop):
    """Nodes touching at least one drivable way that is not a motorway or trunk road."""
    ways, edges = network["ways"], network["edges"]
    calm = set(ways.loc[~ways["highway"].isin(no_stop), "way_id"].tolist())
    ok = edges["way_id"].isin(calm).values
    mask = np.zeros(len(network["node_id"]), dtype=bool)
    mask[network["index"].loc[edges.loc[ok, "u"].values].values] = True
    mask[network["index"].loc[edges.loc[ok, "v"].values].values] = True
    return mask


def drive_approaches(network, mask, derived, settings, metric):
    sand = gpd.read_parquet(derived / "beach-sand.parquet").to_crs(metric)
    screen = {b["beach_id"]: b for b in json.loads((derived / "destination-screen.json").read_text())["beaches"]}
    with Path("config/bay-stations.csv").open(encoding="utf-8") as stream:
        stations = {r["campaign_code"]: (float(r["longitude"]), float(r["latitude"])) for r in csv.DictReader(stream)}
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        beaches = list(csv.DictReader(stream))
    with Path("config/access-barriers.csv").open(encoding="utf-8") as stream:
        closed = {r["beach_id"] for r in csv.DictReader(stream) if r["status"] == "closed"}
    candidates = np.flatnonzero(mask)
    points = gpd.GeoSeries(gpd.points_from_xy(network["lon"][candidates], network["lat"][candidates]),
                           crs="EPSG:4326").to_crs(metric)
    tree = shapely.STRtree(points.values)
    outlines = dict(zip(sand["beach_id"], sand.geometry))
    rows = []

    def add(beach_id, i, kind):
        node = int(candidates[i])
        lon, lat = float(network["lon"][node]), float(network["lat"][node])
        segments = screen[beach_id]["segments"]
        rows.append({"beach_id": beach_id, "node_id": int(network["node_id"][node]), "index": node,
                     "connector_minutes": 0.0, "kind": kind,
                     "segment": segment_for(segments, lon, lat) if segments else None})

    for beach in beaches:
        key = beach["beach_id"]
        if key in closed:
            continue
        if key in outlines:
            near = tree.query(outlines[key], predicate="dwithin", distance=settings["approach_gap_m"])
            for i in near:
                add(key, i, "proximity")
            if not len(near):
                # Sand behind a park or expressway: nearest stoppable road
                # within the fallback distance of the sand.
                i = tree.nearest(outlines[key])
                if outlines[key].distance(points.values[i]) <= settings["station_fallback_m"]:
                    add(key, i, "sand_fallback")
            continue
        for code in beach["station_codes"].split():
            if code in stations:
                site = gpd.GeoSeries(gpd.points_from_xy([stations[code][0]], [stations[code][1]]),
                                     crs="EPSG:4326").to_crs(metric).iloc[0]
                i = tree.nearest(site)
                if site.distance(points.values[i]) <= settings["station_fallback_m"]:
                    add(key, i, "station_fallback")
    frame = pd.DataFrame(rows).drop_duplicates(["beach_id", "node_id"]).sort_values(["beach_id", "node_id"])
    return frame.reset_index(drop=True), screen


def snap(cells, network, mask, cap_m, metric):
    candidates = np.flatnonzero(mask)
    points = gpd.GeoSeries(gpd.points_from_xy(network["lon"][candidates], network["lat"][candidates]),
                           crs="EPSG:4326").to_crs(metric)
    centres = gpd.GeoSeries(gpd.points_from_xy(cells["centre_lon"], cells["centre_lat"]),
                            crs="EPSG:4326").to_crs(metric)
    tree = shapely.STRtree(points.values)
    nearest = tree.nearest(centres.values)
    gap = shapely.distance(centres.values, points.values[nearest])
    return np.where(gap <= cap_m, candidates[nearest], -1)


def run(derived):
    study = tomllib.loads(Path("config/study.toml").read_text())
    settings, metric = study["driving"], study["study"]["local_metric_crs"]
    horizon, primary = settings["horizon_minutes"], settings["primary_threshold_minutes"]
    thresholds = sorted({primary, *settings["check_threshold_minutes"]})
    folder = derived / "drive-network"
    free = load_reverse(folder)
    mask = stoppable(free, settings["no_stop_roads"])
    approaches, screen = drive_approaches(free, mask, derived, settings, metric)
    rows = approaches.to_dict("records")
    cells = gpd.read_parquet(derived / "population-cells.parquet")
    nodes = snap(cells, free, mask, settings["origin_snap_cap_m"], metric)
    residents = cells["residents"].values
    units = pd.read_parquet(derived / "case-cells.parquet")
    unit = cells[["cell_id"]].merge(units, on="cell_id", how="left")["unit_id"].values

    def times(network, items):
        cost, label, labels, reachable = nearest_approach(network, items, horizon)
        t = np.where(nodes >= 0, cost[np.maximum(nodes, 0)], np.nan)
        t[(nodes < 0) | (t > horizon)] = np.nan
        beach = np.array([labels[label[n]].split("|")[0] if n >= 0 and np.isfinite(t[i]) else ""
                          for i, n in enumerate(nodes)], dtype=object)
        return t, beach

    def within(t, limit):
        return int(residents[np.nan_to_num(t, nan=np.inf) <= limit].sum())

    def saved(tb, tr, weights=None):
        weights = residents if weights is None else weights
        both = np.isfinite(tb) & np.isfinite(tr)
        delta, w = (tb - tr)[both], weights[both]
        if not w.sum():
            return {"residents_timed_in_both": 0}
        order = np.argsort(delta)
        cum = np.cumsum(w[order])
        return {
            "residents_timed_in_both": int(w.sum()),
            "mean_minutes_saved": round(float(np.average(delta, weights=w)), 2),
            "median_minutes_saved": round(float(delta[order][np.searchsorted(cum, cum[-1] / 2)]), 2),
            "residents_saving_5_or_more": int(w[delta >= 5].sum()),
            "residents_saving_10_or_more": int(w[delta >= 10].sum()),
            "share_saving_10_or_more": round(float(w[delta >= 10].sum() / w.sum()), 3),
        }

    def scenario(network, policy="restore", extra=()):
        base, restored = eligible(rows, screen, "baseline", policy)
        base, restored = base + list(extra), restored + list(extra)
        tb, bb = times(network, base)
        tr, br = times(network, restored)
        newly = (np.nan_to_num(tb, nan=np.inf) > primary) & (np.nan_to_num(tr, nan=np.inf) <= primary)
        return {
            "within": {str(t): {"baseline": within(tb, t), "restored": within(tr, t)} for t in thresholds},
            "newly_within_primary": int(residents[newly].sum()),
            "minutes_saved": saved(tb, tr),
        }, tb, tr, (bb, br), newly

    headline, tb, tr, (bb, br), newly = scenario(free)
    recent, _ = eligible(rows, screen, "recent", "restore")
    t_recent, _ = times(free, recent)
    decomposition = {"within_primary_2023_2025": within(tb, primary),
                     "within_primary_2024_2025": within(t_recent, primary),
                     "within_primary_restored": within(tr, primary)}
    decomposition["realized"] = decomposition["within_primary_2024_2025"] - decomposition["within_primary_2023_2025"]
    decomposition["remaining"] = decomposition["within_primary_restored"] - decomposition["within_primary_2024_2025"]
    policies = {p: scenario(free, p)[0] for p in ("exclude", "eligible_in_both")}
    congested = scenario(load_reverse(folder, settings["congestion_factor"]))[0]
    with_basins = scenario(free, extra=basin_items(rows))[0]

    frame = pd.DataFrame({"municipality_ibge": cells["municipality_ibge"].values, "unit_id": unit,
                          "residents": residents, "newly": newly, "tb": tb, "tr": tr})

    def group(f):
        out = {"residents": int(f["residents"].sum()),
               "newly_within_primary": int(f.loc[f["newly"], "residents"].sum())}
        out.update(saved(f["tb"].values, f["tr"].values, weights=f["residents"].values))
        return out

    by_municipality = {k: group(f) for k, f in frame.groupby("municipality_ibge")}
    by_unit = {k: group(f) for k, f in frame.dropna(subset=["unit_id"]).groupby("unit_id")}
    # Rio holds half the residents and mostly lives near ocean beaches, so the
    # metro-wide figure is reported alongside Rio and the rest separately.
    capital = frame["municipality_ibge"] == RIO_IBGE
    by_region = {"rio_de_janeiro": group(frame[capital]), "metro_excluding_rio": group(frame[~capital])}
    report = {
        "residents": int(residents.sum()),
        "unsnapped_residents": int(residents[nodes < 0].sum()),
        "approaches": {"beaches": int(approaches["beach_id"].nunique()), "points": len(approaches),
                       "by_kind": approaches["kind"].value_counts().to_dict()},
        "headline_free_flow": headline,
        "realized_and_remaining": decomposition,
        "unknown_policy_sensitivity": policies,
        "congestion_sensitivity": {"factor": settings["congestion_factor"], **congested},
        "artificial_basins_available_today": with_basins,
        "by_region": by_region,
        "by_municipality": by_municipality,
        "by_case_unit": by_unit,
    }
    pd.DataFrame({"cell_id": cells["cell_id"], "residents": residents,
                  "minutes_baseline": np.round(tb, 3), "minutes_recent": np.round(t_recent, 3),
                  "minutes_restored": np.round(tr, 3), "beach_baseline": bb, "beach_restored": br,
                  "status": np.where(nodes < 0, "unsnapped", np.where(np.isfinite(tr), "timed", "beyond_horizon"))}).to_parquet(
        derived / "metro-drive-cells.parquet", index=False)
    (derived / "metro-drive.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    print(json.dumps(run(args.derived), indent=2, ensure_ascii=False))
