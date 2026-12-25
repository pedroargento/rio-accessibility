"""Export the candidate INEA station inventory as points for shoreline review."""

import argparse
import csv
import json
from pathlib import Path


INEA_COORDINATES = (
    "https://www.inea.rj.gov.br/wp-content/uploads/2019/01/"
    "Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf"
)


def export_stations(rows):
    seen = set()
    features = []
    for row in rows:
        station = row["station_id"]
        if station in seen:
            raise ValueError(f"duplicate station {station}")
        seen.add(station)
        lon, lat = float(row["longitude"]), float(row["latitude"])
        # Bounds of the 22 metropolitan municipalities, rounded outward.
        if not (-44.0 < lon < -42.4 and -23.2 < lat < -22.2):
            raise ValueError(f"coordinates outside the inventory region for {station}")
        if row["treatment_area"] not in {"bay", "alternative"}:
            raise ValueError(f"unknown treatment assignment for {station}")
        properties = {k: v for k, v in row.items() if k not in {"longitude", "latitude"}}
        properties.update({
            "coordinate_source": f"{INEA_COORDINATES}#page={int(row['coordinate_source_page'])}",
            "review_date": "2026-12-25",
            "geometry_role": "historical_water_sampling_point",
        })
        features.append({
            "type": "Feature", "id": station, "properties": properties,
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
        })
    return {"type": "FeatureCollection", "features": features}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/derived/bay-candidate-stations.geojson"))
    args = parser.parse_args()
    with Path("config/bay-stations.csv").open(encoding="utf-8", newline="") as stream:
        result = export_stations(csv.DictReader(stream))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
