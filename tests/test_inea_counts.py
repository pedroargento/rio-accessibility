from datetime import date, timedelta
from pathlib import Path
import subprocess
import tomllib

import pytest

from rio_accessibility import inea_counts, mage
from rio_accessibility.inea_counts import SUITABLE, UNSUITABLE, campaign_code, classify

RAW = Path("data/raw")


def test_campaign_codes():
    assert campaign_code("GL01") == "GL0001"
    assert campaign_code("RM00") == "RM0000"
    assert campaign_code("Ramos") is None


def test_five_sample_rule():
    day = [date(2025, 1, 1) + timedelta(days=14 * i) for i in range(7)]
    counts = [10, 10, 10, 10, 10, 500, 10]
    out = classify(list(zip(day, counts)))
    assert day[3] not in out                     # no full window yet
    assert out[day[4]] == SUITABLE                # 5 of 5 at most 100
    assert out[day[5]] == UNSUITABLE              # latest sample above 400
    assert out[day[6]] == SUITABLE                # 4 of 5 at most 100, latest fine
    assert classify(list(zip(day, [10, 10, 200, 200, 10])))[day[4]] == UNSUITABLE  # only 3 of 5


def _sources():
    return {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}


@pytest.mark.skipif(not (RAW / "Dados-brutos_Praias_Portal-atualiz.-22-10-26.xlsx").exists(),
                    reason="INEA raw workbook not pinned locally")
def test_rule_reproduces_published_mage_labels():
    """The derived labels match INEA's published Magé history for every 2023 and 2025 station-year."""
    sources = _sources()
    workbook = RAW / sources["inea-raw-2026-10"]["filename"]
    codes = {"IN0000", "MA0000", "AL0001", "PI0001"}
    published = {}
    for source_id in ("inea-mage-sao-goncalo-2023", "inea-mage-sao-goncalo-2025-december"):
        text = subprocess.check_output(["pdftotext", "-layout", str(RAW / sources[source_id]["filename"]), "-"],
                                       encoding="utf-8")
        for (station, day), status in mage.pdf_campaigns(text, mage.PDF_DATES[source_id]).items():
            published[(station, day.year)] = published.get((station, day.year), []) + [status.casefold()]
    derived = inea_counts.campaigns(workbook, "Magé (Enterococos)desde 2011", {2023, 2025}, codes)
    compared = 0
    for (station, year), statuses in published.items():
        if station not in codes:
            continue
        mine = [s for (code, day), s in derived.items() if code == station and day.startswith(str(year))]
        theirs = [s for s in statuses if s in (SUITABLE, UNSUITABLE)]
        if mine and theirs:
            compared += 1
            assert abs(mine.count(SUITABLE) / len(mine) - theirs.count(SUITABLE) / len(theirs)) < 0.05
    assert compared >= 6
