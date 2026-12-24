"""Replay the audited Flamengo scout route and check its 2025 bulletin row."""

import argparse
from collections import Counter
import csv
from datetime import date
import json
import math
from pathlib import Path
import re
import subprocess
import tomllib
from xml.etree import ElementTree

from rio_accessibility.acquire import inspect_snapshot


def replay_route(root, settings):
    nodes = {
        node.attrib["id"]: (float(node.attrib["lon"]), float(node.attrib["lat"]))
        for node in root.findall("node")
    }
    ways = {way.attrib["id"]: way for way in root.findall("way")}
    ordered_ways = [ways[key] for key in settings["way_ids"]]
    segments = [[node.attrib["ref"] for node in way.findall("nd")] for way in ordered_ways]
    start, end = settings["origin_node"], settings["promenade_node"]
    joins = [start]
    for first, second in zip(segments, segments[1:]):
        shared = set(first) & set(second)
        if len(shared) != 1:
            raise ValueError("each pair of adjacent scout ways must share exactly one node")
        joins.append(shared.pop())
    joins.append(end)
    path = [start]
    for way, refs, node_a, node_b in zip(ordered_ways, segments, joins, joins[1:]):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
        if tags.get("highway") not in {"residential", "footway"} or tags.get(
            "foot", tags.get("access")
        ) in {"no", "private", "customers", "destination", "permissive"}:
            raise ValueError(f"scout way {way.attrib['id']} lacks permitted walking access")
        a, b = refs.index(node_a), refs.index(node_b)
        if (a > b and tags.get("oneway:foot") in {"yes", "1", "true"}) or (
            a < b and tags.get("oneway:foot") == "-1"
        ):
            raise ValueError(f"scout way {way.attrib['id']} prohibits this walking direction")
        path.extend(refs[a + 1:b + 1] if a < b else reversed(refs[b:a]))
    return [nodes[key] for key in path]


def distance_m(first, second):
    lon_a, lat_a = map(math.radians, first)
    lon_b, lat_b = map(math.radians, second)
    haversine = math.sin((lat_b - lat_a) / 2) ** 2 + (
        math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * 6_371_008.8 * math.asin(math.sqrt(haversine))


def station_counts(text, station_code, page_columns):
    pages = text.strip().split("\f")
    if len(pages) != len(page_columns):
        raise ValueError("unexpected number of bulletin pages")
    station = re.compile(rf"(?<!\w){re.escape(station_code)}(?!\w)")
    status = re.compile(r"(?<!\w)(?:P\s*rópria|Imprópria|Não Realizada)(?!\w)")
    counts = Counter()
    for page, width in zip(pages, page_columns):
        rows = [line for line in page.splitlines() if station.search(line)]
        if width == 0:
            # A page declared empty, such as a trailing title-only page.
            if rows:
                raise ValueError(f"unexpected {station_code} row on a page declared empty")
            continue
        if len(rows) != 1:
            raise ValueError(f"expected one {station_code} row per page")
        cells = status.findall(station.split(rows[0], maxsplit=1)[1])
        if len(cells) != width:
            raise ValueError(f"expected {width} campaign cells for {station_code}")
        counts.update(cell.replace("P rópria", "Própria") for cell in cells)
    return {"suitable": counts["Própria"], "unsuitable": counts["Imprópria"],
            "not_sampled": counts["Não Realizada"]}


def baseline_screen(csv_path, station, threshold, official_counts, correction):
    """Compare the secondary CSV against the checked official station rows."""
    years = {"2023", "2024", "2025"}
    dates = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["ponto_inea"] != station:
                continue
            if row["data_coleta"][:4] not in years:
                continue
            day = date.fromisoformat(row["data_coleta"])
            status = row["resultado"]
            if status not in {"Própria", "Imprópria"} or day in dates:
                raise ValueError(f"invalid or duplicate CSV classification for {station} on {day}")
            dates[day] = status
    omitted = date.fromisoformat(correction["date"])
    if omitted in dates:
        raise ValueError(f"expected the audited {omitted} classification to be absent from this CSV")
    dates[omitted] = correction["status"]

    summaries = {}
    for year in sorted(map(int, years)):
        rows = {day: status for day, status in dates.items() if day.year == year}
        counts = Counter(rows.values())
        suitable, unsuitable = counts["Própria"], counts["Imprópria"]
        if year in official_counts:
            expected = official_counts[year]
            if (suitable, unsuitable) != (expected["suitable"], expected["unsuitable"]):
                raise ValueError(f"CSV reconciliation does not match the official {year} counts")
        quarters = sorted({(day.month - 1) // 3 + 1 for day in rows})
        valid = len(rows)
        fraction = suitable / valid if valid else None
        covered = valid >= 10 and quarters == [1, 2, 3, 4]
        summaries[str(year)] = {
            "classified": valid, "suitable": suitable, "unsuitable": unsuitable,
            "quarters": quarters, "suitable_fraction": fraction,
            "qualifies": fraction >= threshold if covered else None,
            "evidence": "official_counts_reconciled" if year in official_counts else "secondary_csv",
        }
    rules = {row["qualifies"] for row in summaries.values()}
    status = "unreliable" if False in rules else "unknown" if None in rules else "reliable"
    return {
        "station_code": station,
        "provisional_station_baseline": status,
        "fraction_threshold": threshold,
        "csv_correction": correction,
        "years": summaries,
    }


def build_outputs(raw, include_baseline=False):
    settings = tomllib.loads(Path("config/flamengo.toml").read_text())
    manifest = tomllib.loads(Path("config/sources.toml").read_text())
    sources = {row["id"]: row for row in manifest["source"]}
    checked = {}
    for key in ("ibge-grid-26", "osm-flamengo-scout", "inea-west-atlantic-2025"):
        source = sources[key]
        path = raw / source["filename"]
        checked[key] = inspect_snapshot(path, source)
    osm = raw / sources["osm-flamengo-scout"]["filename"]
    coordinates = replay_route(ElementTree.parse(osm).getroot(), settings)
    length = math.fsum(distance_m(a, b) for a, b in zip(coordinates, coordinates[1:]))
    version = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True, text=True)
    if version.stderr.splitlines()[0] != f"pdftotext version {settings['pdftotext_version']}":
        raise ValueError(f"expected pdftotext {settings['pdftotext_version']}")
    pdf = raw / sources["inea-west-atlantic-2025"]["filename"]
    text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], encoding="utf-8")
    counts = station_counts(text, settings["station_code"], settings["pdf_page_columns"])
    baseline = None
    comparison = None
    if include_baseline:
        older = sources["inea-west-atlantic-2024"]
        oldest = sources["inea-west-atlantic-2023"]
        csv_source = sources["relevos-bathing-campaigns"]
        for source in (older, oldest, csv_source):
            checked[source["id"]] = inspect_snapshot(raw / source["filename"], source)
        text_2024 = subprocess.check_output(
            ["pdftotext", "-layout", str(raw / older["filename"]), "-"], encoding="utf-8"
        )
        text_2023 = subprocess.check_output(
            ["pdftotext", "-layout", str(raw / oldest["filename"]), "-"], encoding="utf-8"
        )
        official_2024 = station_counts(text_2024, settings["station_code"], [47, 49])
        official_2023 = station_counts(text_2023, settings["station_code"], settings["pdf_2023_page_columns"])
        # Both pilot station rows show a suitable January 2 classification
        # omitted from the transcription. January 30 is blank in both rows.
        correction = {"date": "2024-01-02", "status": "Própria", "source": "INEA 2024 PDF"}
        baseline = baseline_screen(
            raw / csv_source["filename"], settings["station_code"],
            settings["screening_fraction"], {2023: official_2023, 2024: official_2024, 2025: counts}, correction,
        )
        baseline["source_sha256"] = {
            key: row["sha256"] for key, row in checked.items() if "inea" in key or "relevos" in key
        }
        candidate = settings["comparison"]
        station = candidate["station_code"]
        comparison = baseline_screen(
            raw / csv_source["filename"], station, settings["screening_fraction"], {
                2023: station_counts(text_2023, station, settings["pdf_2023_page_columns"]),
                2024: station_counts(text_2024, station, candidate["pdf_2024_page_columns"]),
                2025: station_counts(text, station, settings["pdf_page_columns"]),
            }, correction,
        )
        comparison.update({
            "beach_id": candidate["beach_id"],
            "name": candidate["name"],
            "station_coordinates_lon_lat": candidate["station_coordinates"],
            "public_approach": candidate["public_approach"],
            "in_bay": candidate["in_bay"],
            "routing_status": "candidate_endpoint_checked_in_corridor_run",
            "source_sha256": baseline["source_sha256"],
        })

    properties = {
        "origin_grid_cell": settings["origin_grid_cell"],
        "origin_cell_population": settings["origin_cell_population"],
        "origin_node": settings["origin_node"],
        "end_node": settings["promenade_node"],
        "destination_status": "provisional_promenade_endpoint",
        "length_m": round(length, 1),
        "walk_minutes": round(length / (settings["walking_speed_kmh"] * 1000 / 60), 2),
        "walking_speed_kmh": settings["walking_speed_kmh"],
        "ways": settings["way_ids"],
        "attribution": "© OpenStreetMap contributors",
    }
    route = {"type": "Feature", "properties": properties,
             "geometry": {"type": "LineString", "coordinates": coordinates}}
    fraction = counts["suitable"] / (counts["suitable"] + counts["unsuitable"])
    report = {
        "station_code": settings["station_code"],
        "year": settings["screening_year"],
        "campaign_counts": counts,
        "suitable_fraction": fraction,
        "single_year_fraction_screen": fraction >= settings["screening_fraction"],
        "study_baseline_status": "unknown",
        "source_sha256": {
            key: checked[key]["sha256"] for key in ("ibge-grid-26", "osm-flamengo-scout", "inea-west-atlantic-2025")
        },
    }
    return route, report, baseline, comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    parser.add_argument("--baseline", action="store_true", help="check 2023–2025 station history")
    args = parser.parse_args()
    try:
        route, report, baseline, comparison = build_outputs(args.raw, args.baseline)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))

    args.output.mkdir(parents=True, exist_ok=True)
    for name, result in (("flamengo-scout-route.geojson", route), ("flamengo-2025-screen.json", report)):
        (args.output / name).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    if baseline is not None:
        (args.output / "flamengo-baseline-screen.json").write_text(
            json.dumps(baseline, indent=2, ensure_ascii=False) + "\n"
        )
        (args.output / "praia-vermelha-baseline-screen.json").write_text(
            json.dumps(comparison, indent=2, ensure_ascii=False) + "\n"
        )


if __name__ == "__main__":
    main()
