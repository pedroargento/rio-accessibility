"""Build the resident denominator from the 2022 IBGE statistical grid.

Every populated grid cell in the 22 metropolitan municipalities is assigned to
one municipality: the one containing its centre, or, for shoreline cells whose
centre falls in the water, the one it overlaps most. Municipal sums are checked
against the census totals published by IBGE.

Outputs: `population-cells.parquet` (one row per populated cell, geometry in
EPSG:4674, centre coordinates as longitude and latitude) and
`population-check.json` (reconciliation by municipality).
"""

import argparse
import csv
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import pandas as pd

from rio_accessibility.acquire import inspect_snapshot

GRID_SOURCES = ("ibge-grid-26",)
MUNICIPALITY_SOURCE = "ibge-municipalities-rj"
CENSUS_SOURCE = "ibge-census-2022-rmrj-population"
# Largest tolerated gap between grid and census totals, per municipality.
TOLERANCE_PCT = 1.0


def assign(cells, municipalities, metric_crs):
    """Return a Series mapping each cell index to a municipality code."""
    projected = cells.to_crs(metric_crs)
    areas = municipalities.to_crs(metric_crs)
    centres = gpd.GeoDataFrame(geometry=projected.geometry.centroid, index=projected.index)
    inside = gpd.sjoin(centres, areas[["municipality_ibge", "geometry"]], predicate="within", how="left")
    inside = inside[~inside.index.duplicated()]["municipality_ibge"]
    missing = inside[inside.isna()].index
    method = pd.Series("centre", index=cells.index)
    if len(missing):
        pieces = gpd.overlay(projected.loc[missing, ["geometry"]].reset_index(names="cell"),
                             areas[["municipality_ibge", "geometry"]], how="intersection", keep_geom_type=True)
        pieces["share"] = pieces.area
        best = pieces.sort_values("share").groupby("cell").tail(1).set_index("cell")["municipality_ibge"]
        inside.loc[best.index] = best
        method.loc[best.index] = "largest_overlap"
        method.loc[inside[inside.isna()].index] = "unassigned"
    return inside, method


def build(raw, output):
    study = tomllib.loads(Path("config/study.toml").read_text())
    metric_crs = study["study"]["local_metric_crs"]
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    evidence = {}
    for key in (*GRID_SOURCES, MUNICIPALITY_SOURCE, CENSUS_SOURCE):
        evidence[key] = inspect_snapshot(raw / sources[key]["filename"], sources[key])["sha256"]

    with Path("config/municipalities.csv").open(encoding="utf-8") as stream:
        listed = {row["municipality_ibge"]: row for row in csv.DictReader(stream)}
    municipalities = gpd.read_file(f"zip://{raw / sources[MUNICIPALITY_SOURCE]['filename']}")
    municipalities = municipalities.rename(columns={"CD_MUN": "municipality_ibge"})
    municipalities["municipality_ibge"] = municipalities["municipality_ibge"].astype(str)
    if set(listed) - set(municipalities["municipality_ibge"]):
        raise ValueError("listed municipalities missing from the IBGE archive")
    region = municipalities[municipalities["municipality_ibge"].isin(listed)]
    west, south, east, north = region.total_bounds
    margin = 0.05
    frames = []
    for key in GRID_SOURCES:
        grid = gpd.read_file(f"zip://{raw / sources[key]['filename']}",
                             bbox=(west - margin, south - margin, east + margin, north + margin))
        frames.append(grid[grid["TOTAL"] > 0])
    cells = pd.concat(frames, ignore_index=True)
    cells = gpd.GeoDataFrame(cells, geometry="geometry", crs=frames[0].crs).to_crs("EPSG:4674")
    if cells["ID_UNICO"].duplicated().any():
        raise ValueError("duplicate grid cells across tiles")

    # Assign against every municipality in the state so that border cells
    # whose centre lies in a neighbouring municipality are not pulled in.
    code, method = assign(cells, municipalities, metric_crs)
    cells["municipality_ibge"] = code
    cells["assignment"] = method
    cells = cells[cells["municipality_ibge"].isin(listed)].copy()
    centres = cells.to_crs(metric_crs).geometry.centroid.to_crs("EPSG:4674")
    out = gpd.GeoDataFrame({
        "cell_id": cells["ID_UNICO"].astype(str),
        "municipality_ibge": cells["municipality_ibge"].astype(str),
        "residents": cells["TOTAL"].astype(int),
        "households": cells["TOTAL_DOM"].astype(int),
        "assignment": cells["assignment"],
        "centre_lon": centres.x.round(7),
        "centre_lat": centres.y.round(7),
    }, geometry=cells.geometry.values, crs="EPSG:4674").sort_values("cell_id", ignore_index=True)

    census_rows = json.loads((raw / sources[CENSUS_SOURCE]["filename"]).read_text(encoding="utf-8"))[1:]
    census = {row["D1C"]: int(row["V"]) for row in census_rows}
    if set(census) != set(listed):
        raise ValueError("census totals do not cover exactly the listed municipalities")
    sums = out.groupby("municipality_ibge")["residents"].sum()
    rows = []
    for key in sorted(listed, key=lambda k: listed[k]["name"]):
        grid_total = int(sums.get(key, 0))
        gap = round((grid_total - census[key]) / census[key] * 100, 3)
        rows.append({"municipality_ibge": key, "name": listed[key]["name"], "census": census[key],
                     "grid": grid_total, "difference": grid_total - census[key], "difference_pct": gap})
    worst = max(rows, key=lambda r: abs(r["difference_pct"]))
    if abs(worst["difference_pct"]) > TOLERANCE_PCT:
        raise ValueError(f"grid and census differ by {worst['difference_pct']}% in {worst['name']}")
    by_method = out.groupby("assignment")["residents"].agg(["count", "sum"])
    report = {
        "sources": evidence,
        "assignment_rule": "cell centre; shoreline cells whose centre lies outside every municipality "
                           "go to the municipality they overlap most",
        "cells": len(out),
        "residents": int(out["residents"].sum()),
        "census": sum(census.values()),
        "difference_pct": round((out["residents"].sum() / sum(census.values()) - 1) * 100, 3),
        "tolerance_pct_per_municipality": TOLERANCE_PCT,
        "by_assignment": {k: {"cells": int(v["count"]), "residents": int(v["sum"])} for k, v in by_method.iterrows()},
        "municipalities": rows,
    }
    output.mkdir(parents=True, exist_ok=True)
    out.to_parquet(output / "population-cells.parquet", index=False)
    (output / "population-check.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    result = build(args.raw, args.output)
    print(json.dumps({k: result[k] for k in ("cells", "residents", "census", "difference_pct", "by_assignment")},
                     indent=2))
