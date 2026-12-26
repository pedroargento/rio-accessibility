"""Screen every candidate beach under the frozen water-quality rule.

Each station defines a segment of its beach: the part nearer that station than
any other station of the same beach. The annual rule (minimum classified
campaigns, all four quarters, reliability threshold) is applied to each
station, and a segment's baseline status is:

- pass: passes every baseline year;
- fail: fails at least one year, either on full coverage or because it could
  not reach the threshold even if every missing campaign had been suitable;
- unknown: neither, because a year is missing or under-covered;
- no_record: no INEA station.

A beach passes when every segment passes, is partial when some do, and is a
destination at baseline wherever a segment passes. The frozen 2026-12-24 rule,
which combines all stations by date into one record, is kept as a sensitivity
(`baseline_all_stations`).

Bay beaches that are unknown or have no record are unavailable at baseline
under the frozen restore policy and are labelled "assumed".
"""

import argparse
from collections import Counter, defaultdict
from math import cos, radians
import csv
from datetime import date
import json
from pathlib import Path
import subprocess
import tomllib

from rio_accessibility import mage
from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility import inea_counts
from rio_accessibility.inea import campaigns

SUITABLE, UNSUITABLE = "própria", "imprópria"


def read_histories(raw, sources, settings, codes):
    """Return {(station, iso_date): status} with statuses casefolded, plus evidence."""
    records, evidence = {}, {}
    for item in settings["history"]:
        source = sources[item["source"]]
        path = raw / source["filename"]
        evidence[item["source"]] = {"year": item["year"], "sha256": inspect_snapshot(path, source)["sha256"],
                                    "kind": "official"}
        text = subprocess.check_output(["pdftotext", "-layout", str(path), "-"], encoding="utf-8")
        if item["layout"] == "halves":
            present = sorted(code for code in codes if code in text)
            rows = campaigns(text, item["year"], present, tuple(item["widths"]), item["header_offset"])
            found = {(station, day): status for station, day, status in rows}
        elif item["layout"] == "mage":
            found = {(station, day.isoformat()): status.casefold()
                     for (station, day), status in mage.pdf_campaigns(text, mage.PDF_DATES[item["source"]]).items()}
        else:
            raise ValueError(f"unknown layout {item['layout']}")
        for key, status in found.items():
            if key in records:
                raise ValueError(f"duplicate campaign {key}")
            records[key] = status
        evidence[item["source"]]["stations"] = sorted({station for station, _ in found})
    for item in settings.get("counts", []):
        # Classifications derived from raw counts (inea_counts); used only for
        # stations without a published history, never to override one.
        source = sources[item["source"]]
        path = raw / source["filename"]
        evidence[item["source"]] = {"years": item["years"], "sha256": inspect_snapshot(path, source)["sha256"],
                                    "kind": "derived_from_counts", "sheet": item["sheet"]}
        found = inea_counts.campaigns(path, item["sheet"], set(item["years"]), codes)
        for key, status in found.items():
            if any(station == key[0] for station, _ in records):
                raise ValueError(f"counts would override a published history for {key[0]}")
        records.update(found)
        evidence[item["source"]]["stations"] = sorted({station for station, _ in found})
    for item in settings.get("transcription", []):
        source = sources[item["source"]]
        path = raw / source["filename"]
        evidence[item["source"]] = {"year": item["year"], "sha256": inspect_snapshot(path, source)["sha256"],
                                    "kind": "transcription"}
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = mage.csv_campaigns(stream)
        stations = set()
        for (station, day), status in rows.items():
            if day.year == item["year"]:
                key = (station, day.isoformat())
                if key in records:
                    raise ValueError(f"transcription overlaps an official campaign {key}")
                records[key] = status.casefold()
                stations.add(station)
        evidence[item["source"]]["stations"] = sorted(stations)
    return records, evidence


def year_result(records, codes, year, rule):
    """Apply the annual rule to campaigns combined across a beach's stations."""
    by_station = {code: {day: status for (station, day), status in records.items()
                         if station == code and day.startswith(str(year))} for code in codes}
    if any(not days for days in by_station.values()):
        return {"status": "missing", "stations_missing": sorted(c for c, d in by_station.items() if not d)}
    dates = sorted(set().union(*by_station.values()))
    suitable = unsuitable = unclassified = 0
    quarters = set()
    for day in dates:
        values = [by_station[code].get(day) for code in codes]
        if all(v in {SUITABLE, UNSUITABLE} for v in values):
            if all(v == SUITABLE for v in values):
                suitable += 1
            else:
                unsuitable += 1
            quarters.add((int(day[5:7]) - 1) // 3 + 1)
        elif any(v == UNSUITABLE for v in values):
            # Any station unsuitable makes the campaign unsuitable.
            unsuitable += 1
            quarters.add((int(day[5:7]) - 1) // 3 + 1)
        else:
            unclassified += 1
    classified = suitable + unsuitable
    covered = classified >= rule["min_classified_campaigns_per_year"] and sorted(quarters) == [1, 2, 3, 4]
    threshold = rule["reliability_threshold"]
    result = {"suitable": suitable, "classified": classified, "unclassified": unclassified,
              "quarters": sorted(quarters)}
    if covered:
        result["status"] = "pass" if suitable / classified >= threshold else "fail"
    elif classified + unclassified and (suitable + unclassified) / (classified + unclassified) < threshold:
        # Fails even if every unclassified campaign had been suitable.
        result["status"] = "fail_by_bound"
    else:
        result["status"] = "insufficient"
    sparse = classified >= rule["sparse_min_campaigns_per_year"] and unsuitable * 2 > classified
    result["sparse_adverse"] = sparse
    return result


def period_status(years):
    statuses = [row["status"] for row in years.values()]
    if any(s in {"fail", "fail_by_bound"} for s in statuses):
        return "fail"
    if all(s == "pass" for s in statuses):
        return "pass"
    return "unknown"


def combine_segments(statuses):
    """Beach status from its segments: pass, partial, fail or unknown."""
    if all(s == "pass" for s in statuses):
        return "pass"
    if any(s == "pass" for s in statuses):
        return "partial"
    if all(s == "fail" for s in statuses):
        return "fail"
    return "unknown"


def segment_for(segments, lon, lat):
    """Return the station whose segment contains a point on the beach.

    A segment is the part of the beach nearer its station than any other
    station of the same beach. Stations without coordinates cannot be placed;
    a single-station beach always returns its station.
    """
    if len(segments) == 1:
        return segments[0]["station"]
    placed = [s for s in segments if s.get("lon") is not None]
    if not placed:
        raise ValueError("no located station to assign the point to")
    scale = cos(radians(lat))
    return min(placed, key=lambda s: ((s["lon"] - lon) * scale) ** 2 + (s["lat"] - lat) ** 2)["station"]


def screen(beaches, records, rule, coordinates=None):
    coordinates = coordinates or {}
    out = []
    baseline, recent = rule["baseline_years"], rule["recent_reference_years"]
    for beach in beaches:
        codes = beach["station_codes"].split()
        row = {"beach_id": beach["beach_id"], "beach_name": beach["beach_name"],
               "municipality_ibge": beach["municipality_ibge"], "area": beach["area"], "stations": codes}
        if not codes:
            row.update(years={}, segments=[], baseline="no_record", recent="no_record",
                       baseline_all_stations="no_record", recent_all_stations="no_record")
        else:
            # Frozen 2026-12-24 rule, kept as a sensitivity: one combined record.
            row["years"] = {str(y): year_result(records, codes, y, rule) for y in baseline}
            row["baseline_all_stations"] = period_status(row["years"])
            row["recent_all_stations"] = period_status({y: row["years"][str(y)] for y in map(str, recent)})
            segments = []
            for code in codes:
                years = {str(y): year_result(records, [code], y, rule) for y in baseline}
                lon, lat = coordinates.get(code, (None, None))
                segments.append({
                    "station": code, "lon": lon, "lat": lat, "years": years,
                    "baseline": period_status(years),
                    "recent": period_status({y: years[str(y)] for y in map(str, recent)}),
                })
            row["segments"] = segments
            row["baseline"] = combine_segments([s["baseline"] for s in segments])
            row["recent"] = combine_segments([s["recent"] for s in segments])
            row["unplaced_stations"] = [s["station"] for s in segments if s["lon"] is None and len(segments) > 1]
            sparse_years = sum(r.get("sparse_adverse", False) for r in row["years"].values())
            row["sparse_adverse"] = sparse_years >= rule["sparse_min_years"]
        row["evidence"] = "measured" if row["baseline"] in {"pass", "partial", "fail"} else "assumed"
        # A beach is a destination at baseline where at least one segment
        # passes; routing then uses only approaches in passing segments.
        row["available_at_baseline"] = row["baseline"] in {"pass", "partial"}
        if row["area"] != "bay":
            row["alternative_needs_review"] = not row["available_at_baseline"]
        out.append(row)
    return out


def summarize(rows):
    table = defaultdict(Counter)
    for row in rows:
        table[row["area"]][f"{row['baseline']} ({row['evidence']})"] += 1
    return {area: dict(counts) for area, counts in table.items()}


def build(raw, output):
    study = tomllib.loads(Path("config/study.toml").read_text())
    rule = study["water_quality"]
    settings = tomllib.loads(Path("config/inea-histories.toml").read_text())
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        beaches = list(csv.DictReader(stream))
    codes = {code for beach in beaches for code in beach["station_codes"].split()}
    records, evidence = read_histories(raw, sources, settings, codes)
    with Path("config/bay-stations.csv").open(encoding="utf-8") as stream:
        located = {row["campaign_code"]: (float(row["longitude"]), float(row["latitude"]))
                   for row in csv.DictReader(stream)}
    rows = screen(beaches, records, rule, located)
    report = {"baseline_years": rule["baseline_years"], "recent_reference_years": rule["recent_reference_years"],
              "summary": summarize(rows), "sources": evidence, "beaches": rows}
    output.mkdir(parents=True, exist_ok=True)
    (output / "destination-screen.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    with (output / "destination-screen.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        years = [str(y) for y in rule["baseline_years"]]
        writer.writerow(["beach_id", "beach_name", "area", "stations", *[f"{y}" for y in years],
                         "baseline", "recent", "segments", "baseline_all_stations", "evidence",
                         "available_at_baseline"])
        for row in rows:
            cells = []
            for y in years:
                r = row["years"].get(y)
                cells.append("" if r is None else r["status"] if "suitable" not in r
                             else f"{r['status']} {r['suitable']}/{r['classified']}")
            writer.writerow([row["beach_id"], row["beach_name"], row["area"], " ".join(row["stations"]),
                             *cells, row["baseline"], row["recent"],
                             "; ".join(f"{g['station']} {g['baseline']}" for g in row["segments"]),
                             row["baseline_all_stations"], row["evidence"], row["available_at_baseline"]])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    result = build(args.raw, args.output)
    print(json.dumps(result["summary"], indent=2, ensure_ascii=False))
