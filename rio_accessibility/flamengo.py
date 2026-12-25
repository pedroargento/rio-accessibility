"""Screen the Flamengo and Praia Vermelha station histories for the pilot baseline."""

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

from rio_accessibility.acquire import inspect_snapshot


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


def station_screens(raw):
    """Screen Flamengo (FL004) and Praia Vermelha (VR000) against the frozen annual rule."""
    settings = tomllib.loads(Path("config/flamengo.toml").read_text())
    study = tomllib.loads(Path("config/study.toml").read_text())["water_quality"]
    sources = {row["id"]: row for row in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    version = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True, text=True)
    if version.stderr.splitlines()[0] != f"pdftotext version {settings['pdftotext_version']}":
        raise ValueError(f"expected pdftotext {settings['pdftotext_version']}")
    checksums, texts = {}, {}
    for year in ("2023", "2024", "2025"):
        source = sources[f"inea-west-atlantic-{year}"]
        path = raw / source["filename"]
        checksums[source["id"]] = inspect_snapshot(path, source)["sha256"]
        texts[year] = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], encoding="utf-8")
    csv_source = sources["relevos-bathing-campaigns"]
    checksums[csv_source["id"]] = inspect_snapshot(raw / csv_source["filename"], csv_source)["sha256"]
    # Both pilot station rows show a suitable January 2 classification
    # omitted from the transcription. January 30 is blank in both rows.
    correction = {"date": "2024-01-02", "status": "Própria", "source": "INEA 2024 PDF"}
    screens = []
    for station in (settings["station_code"], settings["comparison"]["station_code"]):
        official = {
            int(year): station_counts(texts[year], station, settings["pdf_page_columns"][year])
            for year in texts
        }
        screen = baseline_screen(
            raw / csv_source["filename"], station, study["reliability_threshold"], official, correction,
        )
        screen["source_sha256"] = checksums
        screens.append(screen)
    flamengo, vermelha = screens
    candidate = settings["comparison"]
    vermelha.update({
        "beach_id": candidate["beach_id"],
        "name": candidate["name"],
        "station_coordinates_lon_lat": candidate["station_coordinates"],
        "public_approach": candidate["public_approach"],
        "in_bay": candidate["in_bay"],
    })
    return flamengo, vermelha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    try:
        flamengo, vermelha = station_screens(args.raw)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, result in (
        ("flamengo-baseline-screen.json", flamengo), ("praia-vermelha-baseline-screen.json", vermelha),
    ):
        (args.output / name).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
