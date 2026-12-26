"""Campaign classifications derived from INEA's raw enterococci counts.

INEA publishes per-campaign "própria/imprópria" histories for most regions,
but not for Ilha do Governador and Ramos in 2023-2025. Its raw-data workbook
(inea-raw-2026-10) does hold the counts for those stations, so this module
applies the CONAMA 274/2000 rule INEA uses for enterococci:

- a campaign is "própria" when at least 4 of the 5 most recent samples at
  the station (this one included) are at most 100 NMP/100 mL, and this
  sample is at most 400 NMP/100 mL;
- otherwise "imprópria"; the first four samples of a series, which lack a
  five-sample window, stay unclassified.

The rule reproduces INEA's published Magé labels for all 12 station-years of
2023-2025 (Magé is sampled at the same low frequency as Ilha do Governador);
tests/test_inea_counts.py keeps that check.
"""

from datetime import date, timedelta
import re
import zipfile
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
LIMIT, CAP, WINDOW, NEED = 100, 400, 5, 4
EXCEL_EPOCH = date(1899, 12, 30)
SUITABLE, UNSUITABLE = "própria", "imprópria"


def campaign_code(raw_code):
    """Workbook codes (GL01, RM00) to the campaign codes used in config (GL0001, RM0000)."""
    match = re.fullmatch(r"([A-Z]{2})(\d+)", raw_code.strip())
    if not match:
        return None
    return match.group(1) + match.group(2).zfill(4)


def _column(ref):
    return "".join(ch for ch in ref if ch.isalpha())


def read_sheet(path, sheet_name):
    """{campaign_code: [(date, count)]} from a sheet with stations in rows and dates across."""
    book = zipfile.ZipFile(path)
    strings = [''.join(t.text or '' for t in item.iter(f"{{{NS['m']}}}t"))
               for item in ET.fromstring(book.read("xl/sharedStrings.xml")).findall("m:si", NS)]
    workbook = ET.fromstring(book.read("xl/workbook.xml"))
    targets = {r.attrib["Id"]: r.attrib["Target"]
               for r in ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
    sheet = next(s for s in workbook.find("m:sheets", NS) if s.attrib["name"].strip() == sheet_name.strip())
    target = targets[sheet.attrib[REL]].lstrip("/")
    target = target if target.startswith("xl/") else "xl/" + target
    rows = ET.fromstring(book.read(target)).find("m:sheetData", NS).findall("m:row", NS)

    def value(cell):
        v = cell.find("m:v", NS)
        if v is None:
            return ""
        return strings[int(v.text)] if cell.attrib.get("t") == "s" else v.text

    dates = {}
    for row in rows[:8]:
        for cell in row.findall("m:c", NS):
            try:
                day = EXCEL_EPOCH + timedelta(days=float(value(cell)))
            except ValueError:
                continue
            if 2005 <= day.year <= 2030:
                dates[_column(cell.attrib["r"])] = day
        if len(dates) > 20:
            break
    series = {}
    for row in rows:
        cells = {_column(c.attrib["r"]): value(c) for c in row.findall("m:c", NS)}
        code = next((campaign_code(v) for k, v in cells.items()
                     if k in "ABCDE" and v and len(v.strip()) <= 6 and campaign_code(v)), None)
        if not code:
            continue
        points = []
        for column, day in sorted(dates.items(), key=lambda item: item[1]):
            text = cells.get(column, "").strip().lstrip("<>")
            try:
                points.append((day, float(text)))
            except ValueError:
                continue
        series[code] = points
    return series


def classify(points):
    """{date: 'própria' | 'imprópria'} under the five-sample rule; earlier samples unclassified."""
    out = {}
    for i in range(WINDOW - 1, len(points)):
        window = [count for _, count in points[i - WINDOW + 1:i + 1]]
        day, count = points[i]
        good = sum(c <= LIMIT for c in window) >= NEED and count <= CAP
        out[day] = SUITABLE if good else UNSUITABLE
    return out


def campaigns(path, sheet_name, years, codes):
    """{(campaign_code, iso_date): status} for the requested stations and years."""
    found = {}
    for code, points in read_sheet(path, sheet_name).items():
        if code not in codes:
            continue
        for day, status in classify(points).items():
            if day.year in years:
                found[(code, day.isoformat())] = status
    return found
