"""Build boundaries and resident counts for the frozen essay cases.

Units are defined in config/case-units.csv as lists of IBGE 2022 census
neighbourhoods (bairros), districts or whole municipalities, read from the
pinned tract archive. Grid cells from `population-cells.parquet` are assigned
to the tract containing their centre (largest overlap for shoreline cells),
then to the unit containing that tract.

Outputs: `case-units.geojson`, `case-units.json` and `case-cells.parquet`
(cell_id to unit_id).
"""

import argparse
import csv
import json
from pathlib import Path
import tomllib

import geopandas as gpd

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.population import assign

TRACT_SOURCE = "ibge-tracts-rj"
LEVEL_FIELD = {"bairro": "NM_BAIRRO", "district": "NM_DIST", "municipality": "NM_MUN"}


def unit_of_tract(tracts, definitions):
    """Return a Series mapping tract index to unit_id, checking every name matches."""
    unit = gpd.pd.Series(None, index=tracts.index, dtype=object)
    for row in definitions:
        field = LEVEL_FIELD[row["level"]]
        mask = (tracts["CD_MUN"] == row["municipality_ibge"]) & (tracts[field] == row["ibge_name"])
        if not mask.any():
            raise ValueError(f"no tracts for {row['level']} {row['ibge_name']!r} in {row['municipality_ibge']}")
        if unit[mask].notna().any():
            raise ValueError(f"{row['ibge_name']!r} is assigned to two units")
        unit[mask] = row["unit_id"]
    return unit


def build(raw, derived):
    study = tomllib.loads(Path("config/study.toml").read_text())
    cases = study["cases"]
    metric_crs = study["study"]["local_metric_crs"]
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    source = sources[TRACT_SOURCE]
    checksum = inspect_snapshot(raw / source["filename"], source)["sha256"]
    with Path("config/case-units.csv").open(encoding="utf-8") as stream:
        definitions = list(csv.DictReader(stream))

    tracts = gpd.read_file(f"zip://{raw / source['filename']}",
                           columns=["CD_SETOR", "CD_MUN", "NM_MUN", "NM_DIST", "NM_BAIRRO"])
    tracts["unit_id"] = unit_of_tract(tracts, definitions)

    cells = gpd.read_parquet(derived / "population-cells.parquet")
    zones = tracts[["CD_SETOR", "geometry"]].rename(columns={"CD_SETOR": "municipality_ibge"})
    tract_of_cell, method = assign(cells, zones, metric_crs)
    cells["unit_id"] = tract_of_cell.map(tracts.set_index("CD_SETOR")["unit_id"])

    sections = {row["unit_id"]: row["section"] for row in definitions}
    shapes = tracts[tracts["unit_id"].notna()].dissolve("unit_id")[["geometry"]]
    rows = []
    for unit_id in dict.fromkeys(row["unit_id"] for row in definitions):
        members = cells[cells["unit_id"] == unit_id]
        residents = int(members["residents"].sum())
        rows.append({
            "unit_id": unit_id,
            "section": sections[unit_id],
            "residents": residents,
            "cells": len(members),
            "meets_minimum": residents >= cases["min_residents"],
            "names": [row["ibge_name"] for row in definitions if row["unit_id"] == unit_id],
        })
    report = {
        "tract_source_sha256": checksum,
        "assignment": "grid cell centre to tract, largest overlap for shoreline cells, then tract to unit",
        "min_residents": cases["min_residents"],
        "unassigned_cells": int((method == "unassigned").sum()),
        "units": rows,
    }
    out = shapes.join(gpd.pd.DataFrame(rows).set_index("unit_id")[["section", "residents"]]).reset_index()
    out.to_crs("EPSG:4674").to_file(derived / "case-units.geojson", driver="GeoJSON")
    (derived / "case-units.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    cells.loc[cells["unit_id"].notna(), ["cell_id", "unit_id"]].sort_values("cell_id").to_parquet(
        derived / "case-cells.parquet", index=False)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    result = build(args.raw, args.derived)
    for unit in result["units"]:
        print(f"{unit['unit_id']:<34} {unit['residents']:>9,}  minimum met: {unit['meets_minimum']}")
