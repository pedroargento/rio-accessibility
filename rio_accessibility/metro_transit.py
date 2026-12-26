"""Transit estimate for Rio residents under the frozen [transit] settings.

Builds an R5 network (r5py) from the 1 January 2026 snapshot clipped to Rio
and Niterói plus 3 km, the pinned SMTR bus and BRT feed and the assumed rail
and ferry feed of each scenario (rail_gtfs). Origins are the populated grid
cells of the municipality of Rio (cell centres). Destinations are the walking
approaches (approaches.parquet) thinned to one per 300 m grid square per beach
segment, keeping the smallest connector; the connector is added to the R5
time. Travel time is the median over departures between 08:00 and 10:00 on
the feed's service date, walking at the frozen speed. Water scenarios reuse
the walking run's eligibility rule (`metro_walk.eligible`).

Each scenario's origin × destination table is saved in
data/derived/transit/matrix-<scenario>.npz with a fingerprint of its inputs
(network, feeds, origins, destinations, settings) and reused while they are
unchanged, so changes to water status or policies rerun in seconds.

Outputs in data/derived/: metro-transit.json and metro-transit-cells.parquet.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
from shapely import contains_xy, prepare

from rio_accessibility.metro_walk import basin_items, eligible

RIO, NITEROI = "3304557", "3303302"


def clip(raw, folder, sources, settings, metric):
    """Write the street network of Rio and Niterói plus 3 km as an OSM PBF for R5."""
    out = folder / "rio-niteroi.osm.pbf"
    if out.exists():
        return out
    towns = gpd.read_file(f"zip://{raw / sources['ibge-municipalities-rj']['filename']}")
    towns = towns[towns["CD_MUN"].astype(str).isin([RIO, NITEROI])]
    region = gpd.GeoSeries([towns.to_crs(metric).union_all().buffer(3000)], crs=metric).to_crs("EPSG:4326").iloc[0]
    prepare(region)
    pbf = raw / sources[settings["regional_network_source"]]["filename"]
    processor = (osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
                 .with_locations("flex_mem")
                 .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
                 .with_filter(osmium.filter.KeyFilter("highway")))
    tmp = out.with_suffix(".tmp.pbf")
    with osmium.BackReferenceWriter(str(tmp), ref_src=str(pbf), overwrite=True) as writer:
        for way in processor:
            try:
                lons = np.array([n.lon for n in way.nodes])
                lats = np.array([n.lat for n in way.nodes])
            except osmium.InvalidLocationError:
                continue
            if contains_xy(region, lons, lats).any():
                writer.add_way(way)
    tmp.rename(out)
    return out


def thin(approaches, metric, size=300):
    points = gpd.GeoSeries(gpd.points_from_xy(approaches["lon"], approaches["lat"]), crs="EPSG:4326").to_crs(metric)
    frame = approaches.assign(gx=(points.x // size).astype(int), gy=(points.y // size).astype(int),
                              segment=approaches["segment"].fillna(""))
    frame = frame.sort_values(["beach_id", "segment", "gx", "gy", "connector_minutes", "node_id"])
    frame = frame.drop_duplicates(["beach_id", "segment", "gx", "gy"]).reset_index(drop=True)
    frame["segment"] = frame["segment"].replace("", None)
    frame["index"] = np.arange(len(frame))
    return frame


def parallel_matrix_class():
    """r5py 1.1.7 routes origins one at a time; route them in threads instead.

    Each origin copies the request and builds its own TravelTimeComputer, and
    JPype releases the GIL during the Java call, so threads run in parallel.
    """
    import r5py

    class ParallelTravelTimeMatrix(r5py.TravelTimeMatrix):
        workers = max(1, (os.cpu_count() or 2) - 2)

        def _compute(self):
            self._prepare_origins_destinations()
            self.request.destinations = self.destinations
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                parts = list(pool.map(self._travel_times_per_origin, self.origins.id))
            return pd.concat(parts, ignore_index=True)

    return ParallelTravelTimeMatrix


def fingerprint(paths, extra):
    digest = hashlib.sha256(json.dumps(extra, sort_keys=True, default=str).encode())
    for path in paths:
        digest.update(hashlib.sha256(Path(path).read_bytes()).digest())
    return digest.hexdigest()


def matrix(network, origins, destinations, settings, walking, workers=None):
    import r5py
    start = dt.datetime.combine(settings["service_date"], dt.time.fromisoformat(settings["departure_window"][0]))
    end = dt.datetime.combine(settings["service_date"], dt.time.fromisoformat(settings["departure_window"][1]))
    cls = parallel_matrix_class()
    if workers:
        cls.workers = workers
    result = cls(
        network, origins=origins, destinations=destinations,
        departure=start, departure_time_window=end - start, percentiles=[50],
        transport_modes=[r5py.TransportMode.TRANSIT, r5py.TransportMode.WALK],
        max_time=dt.timedelta(minutes=settings["horizon_minutes"]),
        speed_walking=walking["speed_kmh"])
    table = pd.DataFrame(result)
    grid = np.full((len(origins), len(destinations)), np.nan, dtype=np.float32)
    row = pd.Series(np.arange(len(origins)), index=origins["id"].values)
    col = pd.Series(np.arange(len(destinations)), index=destinations["id"].values)
    grid[row.loc[table["from_id"].values].values, col.loc[table["to_id"].values].values] = table["travel_time"].values
    return grid


def cached_matrix(folder, scenario, inputs, network_args, origins, destinations, settings, walking, recompute):
    """Load the scenario's travel-time table if its inputs are unchanged, else compute and save it."""
    import r5py
    key = fingerprint(inputs, {"origins": origins["id"].tolist(), "destinations": destinations["id"].tolist(),
                               "settings": settings, "speed": walking["speed_kmh"]})
    path = folder / f"matrix-{scenario}.npz"
    if path.exists() and not recompute:
        saved = np.load(path, allow_pickle=False)
        if str(saved["fingerprint"]) == key:
            return saved["minutes"], True
    network = r5py.TransportNetwork(*network_args)
    grid = matrix(network, origins, destinations, settings, walking)
    np.savez_compressed(path, minutes=grid, fingerprint=key,
                        origins=origins["id"].values.astype(str), destinations=destinations["id"].values.astype(str))
    return grid, False


def run(raw, derived, scenarios=None, recompute=False, sample=None):
    import r5py
    study = tomllib.loads(Path("config/study.toml").read_text())
    rail = tomllib.loads(Path("config/transit-rail.toml").read_text())
    settings, walking, metric = dict(study["transit"]), study["walking"], study["study"]["local_metric_crs"]
    settings["service_date"] = rail["service_date"]
    primary = settings["primary_threshold_minutes"]
    thresholds = sorted({primary, *settings["check_threshold_minutes"]})
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    folder = derived / "transit"
    pbf = clip(raw, folder, sources, walking, metric)

    cells = gpd.read_parquet(derived / "population-cells.parquet")
    cells = cells[cells["municipality_ibge"].isin(settings["origin_municipalities"])].reset_index(drop=True)
    if sample:
        # Timing check only: a fixed random subset, nothing written.
        cells = cells.sample(n=sample, random_state=0).reset_index(drop=True)
    origins = gpd.GeoDataFrame({"id": cells["cell_id"].values},
                               geometry=gpd.points_from_xy(cells["centre_lon"], cells["centre_lat"]), crs="EPSG:4326")
    residents = cells["residents"].values
    targets = thin(pd.read_parquet(derived / "approaches.parquet"), metric)
    destinations = gpd.GeoDataFrame({"id": targets["index"].astype(str).values},
                                    geometry=gpd.points_from_xy(targets["lon"], targets["lat"]), crs="EPSG:4326")
    screen = {b["beach_id"]: b for b in json.loads((derived / "destination-screen.json").read_text())["beaches"]}
    rows = targets.to_dict("records")
    connector = targets["connector_minutes"].values.astype(np.float32)
    horizon = settings["horizon_minutes"]

    def best(grid, items):
        cols = np.array(sorted({i[0] for i in items}), dtype=int)
        if not len(cols):
            return np.full(len(cells), np.nan), np.full(len(cells), "", dtype=object)
        total = grid[:, cols] + connector[cols]
        with np.errstate(all="ignore"):
            k = np.nanargmin(np.where(np.isnan(total), np.inf, total), axis=1)
        t = total[np.arange(len(cells)), k].astype(float)
        t[~np.isfinite(t) | (t > horizon)] = np.nan
        beach = np.where(np.isfinite(t), targets["beach_id"].values[cols[k]], "")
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
        return {"residents_timed_in_both": int(w.sum()),
                "mean_minutes_saved": round(float(np.average(delta, weights=w)), 2),
                "median_minutes_saved": round(float(delta[order][np.searchsorted(cum, cum[-1] / 2)]), 2),
                "residents_saving_10_or_more": int(w[delta >= 10].sum())}

    report = {"residents": int(residents.sum()), "origins": len(cells), "destinations": len(targets),
              "service_date": str(settings["service_date"]), "departure_window": settings["departure_window"],
              "r5py": r5py.__version__, "scenarios": {}}
    cell_out = pd.DataFrame({"cell_id": cells["cell_id"], "residents": residents})
    for scenario in scenarios or rail["scenarios"]:
        feeds = [str(raw / sources["smtr-schedule"]["filename"]), str(folder / f"rail-{scenario}.zip")]
        grid, reused = cached_matrix(folder / "sample" if sample else folder, scenario, [pbf, *feeds], (str(pbf), feeds), origins, destinations,
                                     settings, walking, recompute)
        report.setdefault("matrix_reused", {})[scenario] = reused
        base, restored = eligible(rows, screen, "baseline", "restore")
        tb, _ = best(grid, base)
        tr, br = best(grid, restored)
        recent, _ = eligible(rows, screen, "recent", "restore")
        t_recent, _ = best(grid, recent)
        newly = (np.nan_to_num(tb, nan=np.inf) > primary) & (np.nan_to_num(tr, nan=np.inf) <= primary)
        basins = basin_items(rows)
        sb, sr = best(grid, base + basins)[0], best(grid, restored + basins)[0]
        result = {
            "within": {str(t): {"baseline": within(tb, t), "restored": within(tr, t)} for t in thresholds},
            "newly_within_primary": int(residents[newly].sum()),
            "minutes_saved": saved(tb, tr),
            "realized_and_remaining": {
                "realized": within(t_recent, primary) - within(tb, primary),
                "remaining": within(tr, primary) - within(t_recent, primary)},
            "no_beach_within_horizon_restored": int(residents[~np.isfinite(tr)].sum()),
            "artificial_basins_available_today": {
                "within": {str(t): {"baseline": within(sb, t), "restored": within(sr, t)} for t in thresholds},
                "newly_within_primary": int(residents[(np.nan_to_num(sb, nan=np.inf) > primary)
                                                      & (np.nan_to_num(sr, nan=np.inf) <= primary)].sum()),
                "minutes_saved": saved(sb, sr)},
        }
        if scenario == "central":
            policies = {}
            for policy in ("exclude", "eligible_in_both"):
                b, r = eligible(rows, screen, "baseline", policy)
                pb, pr = best(grid, b)[0], best(grid, r)[0]
                policies[policy] = {"newly_within_primary": int(residents[(np.nan_to_num(pb, nan=np.inf) > primary)
                                                                        & (np.nan_to_num(pr, nan=np.inf) <= primary)].sum())}
            result["unknown_policy_sensitivity"] = policies
            units = cells[["cell_id"]].merge(pd.read_parquet(derived / "case-cells.parquet"), on="cell_id", how="left")
            result["by_case_unit"] = {}
            for unit, f in units.groupby("unit_id"):
                idx = f.index.values
                result["by_case_unit"][unit] = {"residents": int(residents[idx].sum()),
                                                "newly_within_primary": int(residents[idx][newly[idx]].sum()),
                                                **saved(tb[idx], tr[idx], residents[idx])}
            by_beach = pd.Series(residents[newly]).groupby(br[newly]).sum().sort_values(ascending=False)
            result["newly_within_primary_by_restored_beach"] = {k: int(v) for k, v in by_beach.head(15).items()}
        report["scenarios"][scenario] = result
        cell_out[f"minutes_baseline_{scenario}"] = np.round(tb, 2)
        cell_out[f"minutes_restored_{scenario}"] = np.round(tr, 2)
    if sample:
        return report
    cell_out.to_parquet(derived / "metro-transit-cells.parquet", index=False)
    (derived / "metro-transit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    parser.add_argument("--scenario", action="append", help="run only these rail scenarios")
    parser.add_argument("--recompute", action="store_true", help="ignore saved travel-time tables")
    parser.add_argument("--sample", type=int, help="time a random subset of origins; writes no outputs")
    args = parser.parse_args()
    print(json.dumps(run(args.raw, args.derived, args.scenario, args.recompute, args.sample),
                     indent=2, ensure_ascii=False))
