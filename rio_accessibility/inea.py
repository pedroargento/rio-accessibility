"""Read the pinned INEA bathing histories: the PDF reader and the station audit.

The reader is shared by the destination screen and the walking pilots.
"""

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


# Page widths and header offsets were checked against the three pinned PDFs.
# Both half-year panels are printed on one page in the Paquetá histories.
HISTORIES = {
    "inea-niteroi-2023-december": (2023, ("BV001", "IC001", "PR003"), (47, 47), 1),
    "inea-niteroi-2024-december": (2024, ("BV001", "IC001", "PR003"), (43, 49), 1),
    "inea-niteroi-2025-december": (2025, ("BV001", "IC001", "PR003"), (40, 42), 1),
    "inea-paqueta-2024-december": (2024, ("MR0000",), (23, 26), 0),
    "inea-paqueta-2025-december": (2025, ("MR0000",), (23, 27), 0),
}
# The beach register names one release per series. Other years of the same
# series read the same additional stations.
SERIES = {
    "inea-niteroi-2023-december": "inea-niteroi-2025-december",
    "inea-niteroi-2024-december": "inea-niteroi-2025-december",
    "inea-paqueta-2024-december": "inea-paqueta-2025-december",
}
NAMES = {"BV001": "Boa Viagem", "IC001": "Icaraí", "PR003": "Piratininga", "MR0000": "Moreninha"}
# pdftotext sometimes splits "não" in a not-sampled cell ("n ão realizada"),
# as in the second half of the 2023 Niterói history.
STATUS = re.compile(r"(?<!\w)(Própria|Imprópria|(?:Amostragem\s+)?N\s?ão\s+Realizada)(?!\w)", re.I)


# pdftotext splits "Própria" as "P rópria" throughout the 2023 and 2024
# South Zone histories.
SPLIT_SUITABLE = re.compile(r"(?<!\w)P rópria(?!\w)")


def campaigns(text, year, stations, widths, header_offset):
    lines = SPLIT_SUITABLE.sub("Própria ", text).splitlines()  # keep column widths
    headers = [i for i, line in enumerate(lines) if "COLETA" in line]
    if len(headers) != 2:
        raise ValueError("expected one campaign header per half-year")
    for half, (start, stop, width) in enumerate(zip(headers, headers[1:] + [len(lines)], widths)):
        header = lines[start + header_offset].split("COLETA")[-1]
        days = [int(day) for day in re.findall(r"\b\d+\b", header)]
        month, previous = 1 + 6 * half, 0
        dates = []
        for day in days:
            if day < previous:
                month += 1
            dates.append(date(year, month, day))
            previous = day
        if len(dates) != width or month != 6 + 6 * half or len(set(dates)) != width:
            raise ValueError(f"unexpected date header for {year} half {half + 1}")

        # Column centres from a complete row in this half, used to place the
        # classifications of rows with blank cells (a station added mid-year).
        reference = None
        for i in range(start, stop):
            code = re.search(r"\b[A-Z]{2}\d{3,4}\b", lines[i])
            if code:
                found = list(STATUS.finditer(lines[i], code.end()))
                if len(found) == width:
                    reference = [(m.start() + m.end()) / 2 for m in found]
                    break

        for station in stations:
            identifier = re.compile(rf"\b{re.escape(station)}\b")
            matches = [i for i in range(start, stop) if identifier.search(lines[i])]
            if len(matches) != 1:
                raise ValueError(f"expected exactly one row for {station} in each half-year")
            i = matches[0]
            statuses = STATUS.findall(identifier.split(lines[i], maxsplit=1)[1])
            # Some first-half Niterói rows begin on the station line and
            # continue to its right on the following extracted text line.
            # Only a following line that completes the row counts as a
            # continuation. Otherwise it is a wrapped label or the next row.
            if len(statuses) < width and i + 1 < stop and re.match(r"^\s{90,}\S", lines[i + 1]):
                extra = STATUS.findall(lines[i + 1])
                if len(statuses) + len(extra) == width:
                    statuses.extend(extra)
            if len(statuses) < width and reference:
                found = list(STATUS.finditer(lines[i], identifier.search(lines[i]).end()))
                columns = [min(range(width), key=lambda k: abs(reference[k] - (m.start() + m.end()) / 2))
                           for m in found]
                if (len(set(columns)) != len(columns) or any(
                        abs(reference[k] - (m.start() + m.end()) / 2) > 3 for k, m in zip(columns, found))):
                    raise ValueError(f"cannot place partial row for {station}")
                placed = dict(zip(columns, (m.group(0) for m in found)))
                statuses = [placed.get(k, "blank") for k in range(width)]
            if len(statuses) != width:
                raise ValueError(f"campaign and classification counts differ for {station}")
            yield from ((station, day.isoformat(), status.casefold()) for day, status in zip(dates, statuses))


def station_audit(raw, additional=None):
    manifest = tomllib.loads(Path("config/sources.toml").read_text(encoding="utf-8"))["source"]
    sources = {row["id"]: row for row in manifest}
    version = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True, text=True)
    if version.stderr.splitlines()[0] != "pdftotext version 24.02.0":
        raise ValueError("expected Poppler pdftotext 24.02.0 for the reviewed layouts")
    summaries, records, checksums = [], [], {}
    for key, (year, stations, widths, offset) in HISTORIES.items():
        extra = (additional or {}).get(SERIES.get(key, key), {})
        names = NAMES | extra
        stations = tuple(dict.fromkeys((*stations, *extra)))
        source = sources[key]
        path = raw / source["filename"]
        checksums[key] = inspect_snapshot(path, source)["sha256"]
        text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], encoding="utf-8")
        rows = list(campaigns(text, year, stations, widths, offset))
        records.extend((station, day, status, key) for station, day, status in rows)
        for station in stations:
            station_rows = [(day, status) for point, day, status in rows if point == station]
            counts = Counter(status for _, status in station_rows)
            classified = counts["própria"] + counts["imprópria"]
            quarters = sorted({(int(day[5:7]) - 1) // 3 + 1
                               for day, status in station_rows if status in {"própria", "imprópria"}})
            fraction = counts["própria"] / classified if classified else None
            summaries.append({
                "station": station, "beach": names[station], "year": year,
                "suitable": counts["própria"], "unsuitable": counts["imprópria"],
                "unclassified": len(station_rows) - classified, "classified_quarters": quarters,
                "last_campaign": station_rows[-1][0],
                "meets_annual_rule": fraction >= 0.8 if classified >= 10 and quarters == [1, 2, 3, 4] else None,
                "source": key,
            })

    secondary = sources["relevos-bathing-campaigns"]
    path = raw / secondary["filename"]
    checksums[secondary["id"]] = inspect_snapshot(path, secondary)["sha256"]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        transcribed = [
            (row["data_coleta"], row["resultado"].casefold())
            for row in csv.DictReader(stream)
            if row["ponto_inea"] == "MR0000" and row["data_coleta"][:4] in {"2024", "2025"}
        ]
    official = [(day, status) for station, day, status, _ in records if station == "MR0000"]
    if sorted(official) != sorted(transcribed):
        raise ValueError("Moreninha PDF dates or classifications disagree with the secondary transcription")

    return {
        "station_years": summaries, "moreninha_transcription_records_matched": len(official),
        "source_sha256": checksums,
    }, records


def audit(raw, output):
    result, records = station_audit(raw)
    output.mkdir(parents=True, exist_ok=True)
    (output / "inea-station-audit.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (output / "inea-station-campaigns.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("station_code", "date", "classification", "source_id"))
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    try:
        audit(args.raw, args.output)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
