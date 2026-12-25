"""Reconcile the Magé station histories and screen coverage for restoration."""

import argparse
from collections import Counter
import csv
from datetime import date
import json
from pathlib import Path
import re
import subprocess
import tomllib

from rio_accessibility.acquire import inspect_snapshot

STATIONS = {
    "AL0001": ("Magé", "Anil"),
    "IN0000": ("Magé", "Ipiranga"),
    "MA0000": ("Magé", "Mauá"),
    "PI0001": ("Magé", "Piedade"),
    "LZ0000": ("São Gonçalo", "Luz"),
}
YEARS = (2023, 2024, 2025)
VALID = {"Própria", "Imprópria"}
STATUS = re.compile(r"(?<!\w)(Amostragem não realizada|Imprópria|Própria)(?!\w)")
# Printed columns without a campaign day are None.
PDF_DATES = {
    # 2023: the first two columns have no day. December is empty.
    "inea-mage-sao-goncalo-2023": (None, None, *(date(2023, month, day) for month, day in (
        (3, 7), (4, 26), (5, 24), (6, 28), (7, 10), (8, 14), (9, 25), (10, 16), (11, 9),
    ))),
    # 2025: April and May were not sampled and carry no day.
    "inea-mage-sao-goncalo-2025-december": tuple(
        None if month is None else date(2025, month, day) for month, day in (
            (1, 8), (2, 25), (3, 11), (3, 31), (None, None), (None, None), (6, 9), (7, 14),
            (8, 12), (9, 8), (10, 9), (11, 3), (12, 8),
        )),
}


def pdf_campaigns(text, dates):
    header = next((line for line in text.splitlines() if "COLETA" in line), "")
    if [int(day) for day in re.findall(r"\d+", header)] != [d.day for d in dates if d]:
        raise ValueError("PDF campaign header differs from the reviewed layout")
    rows = {}
    for station in STATIONS:
        lines = [line for line in text.splitlines() if re.search(rf"\b{station}\b", line)]
        if len(lines) != 1:
            raise ValueError(f"expected one INEA PDF row for {station}")
        cells = STATUS.findall(lines[0])
        if len(cells) != len(dates):
            raise ValueError(f"unexpected INEA PDF classification count for {station}")
        for day, status in zip(dates, cells):
            if day is not None:
                rows[station, day] = status
            elif status in VALID:
                raise ValueError(f"classification without a date in the PDF for {station}")
    return rows


def csv_campaigns(stream):
    rows = {}
    for row in csv.DictReader(stream):
        if row["municipio"] != "Magé":
            continue
        day = date.fromisoformat(row["data_coleta"])
        if day.year not in YEARS:
            continue
        key = (row["ponto"], day)
        if key in rows or STATIONS.get(key[0]) != ("Magé", row["praia"]):
            raise ValueError(f"duplicate or unmatched Magé CSV record {key}")
        status = row["resultado_inea"]
        if status not in VALID | {"Amostragem não realizada", "N° de amostragem insuficiente"}:
            raise ValueError(f"unrecognized CSV classification {status!r}")
        rows[key] = status
    return rows


def audit(official, transcription):
    common = official.keys() & transcription.keys()
    if any(official[key] != transcription[key] for key in common):
        raise ValueError("official PDF and CSV disagree on a shared station and campaign")
    combined = transcription | official
    reports = []
    for station, (municipality, beach) in STATIONS.items():
        annual = {}
        for year in YEARS:
            records = {day: status for (code, day), status in combined.items()
                       if code == station and day.year == year}
            counts = Counter(records.values())
            suitable, unsuitable = counts["Própria"], counts["Imprópria"]
            valid = suitable + unsuitable
            quarters = sorted({(d.month - 1) // 3 + 1 for d, s in records.items() if s in VALID})
            strict_coverage = valid >= 10 and quarters == [1, 2, 3, 4]
            annual[str(year)] = {
                "suitable": suitable, "unsuitable": unsuitable,
                "other_status_records": len(records) - valid, "classified_quarters": quarters,
                "strict_annual_coverage": strict_coverage,
                "strict_annual_threshold_met": suitable / valid >= 0.8 if strict_coverage else None,
                "sparse_adverse_year": valid >= 3 and unsuitable * 2 > valid,
            }
        reports.append({
            "station": station, "municipality": municipality, "beach": beach, "years": annual,
            "full_strict_coverage": all(row["strict_annual_coverage"] for row in annual.values()),
            "sparse_adverse_screen_met": sum(row["sparse_adverse_year"] for row in annual.values()) >= 2,
            "public_access": "pending_review",
        })
    added = sorted({day.isoformat() for (station, day), status in official.items()
                    if (station, day) not in transcription and status in VALID})
    return {"shared_records_checked": len(common), "additional_classified_pdf_dates": added, "stations": reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived/mage-station-audit.json"))
    args = parser.parse_args()
    try:
        manifest = tomllib.loads(Path("config/sources.toml").read_text())["source"]
        sources = {source["id"]: source for source in manifest}
        paths, checksums = {}, {}
        for key in (*PDF_DATES, "praiashoje-mage-campaigns"):
            source = sources[key]
            path = args.raw / source["filename"]
            checksums[key] = inspect_snapshot(path, source)["sha256"]
            paths[key] = path
        version = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True, text=True)
        if version.stderr.splitlines()[0] != "pdftotext version 24.02.0":
            raise ValueError("expected pdftotext 24.02.0 for the reviewed PDF layout")
        official = {}
        for key, dates in PDF_DATES.items():
            text = subprocess.check_output(["pdftotext", "-layout", str(paths[key]), "-"], encoding="utf-8")
            official.update(pdf_campaigns(text, dates))
        with paths["praiashoje-mage-campaigns"].open(encoding="utf-8-sig", newline="") as stream:
            result = audit(official, csv_campaigns(stream))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    result["source_sha256"] = checksums
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
