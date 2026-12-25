from rio_accessibility.screen import combine_segments, period_status, screen, segment_for, year_result

RULE = {"min_classified_campaigns_per_year": 10, "reliability_threshold": 0.8,
        "sparse_min_campaigns_per_year": 3, "sparse_min_years": 2,
        "baseline_years": [2023, 2024], "recent_reference_years": [2024]}
MONTHS = [f"{m:02d}" for m in range(1, 13)]


def campaigns(station, year, statuses):
    return {(station, f"{year}-{month}-10"): status for month, status in zip(MONTHS, statuses)}


def test_campaign_is_suitable_only_when_every_station_is():
    records = {**campaigns("A", 2024, ["própria"] * 12),
               **campaigns("B", 2024, ["própria"] * 9 + ["imprópria"] * 3)}
    assert year_result(records, ["A"], 2024, RULE)["status"] == "pass"
    joint = year_result(records, ["A", "B"], 2024, RULE)
    assert (joint["status"], joint["suitable"], joint["classified"]) == ("fail", 9, 12)


def test_year_that_cannot_reach_the_threshold_fails_without_full_coverage():
    # Nine campaigns are below the minimum, but even three extra suitable
    # campaigns could not reach 80%.
    records = campaigns("A", 2023, ["imprópria"] * 9 + ["não realizada"] * 3)
    assert year_result(records, ["A"], 2023, RULE)["status"] == "fail_by_bound"
    clean = campaigns("A", 2023, ["própria"] * 9 + ["não realizada"] * 3)
    assert year_result(clean, ["A"], 2023, RULE)["status"] == "insufficient"


def test_one_failing_year_settles_a_beach_and_missing_years_stay_unknown():
    assert period_status({"2023": {"status": "missing"}, "2024": {"status": "fail"}}) == "fail"
    assert period_status({"2023": {"status": "missing"}, "2024": {"status": "pass"}}) == "unknown"
    beaches = [{"beach_id": "x", "beach_name": "X", "municipality_ibge": "1", "area": "bay", "station_codes": ""}]
    row = screen(beaches, {}, RULE)[0]
    assert (row["baseline"], row["evidence"], row["available_at_baseline"]) == ("no_record", "assumed", False)


def test_one_failing_station_leaves_the_other_segments_available():
    records = {**campaigns("A", 2023, ["própria"] * 12), **campaigns("A", 2024, ["própria"] * 12),
               **campaigns("B", 2023, ["imprópria"] * 12), **campaigns("B", 2024, ["imprópria"] * 12)}
    beaches = [{"beach_id": "x", "beach_name": "X", "municipality_ibge": "1", "area": "alternative",
                "station_codes": "A B"}]
    row = screen(beaches, records, RULE, {"A": (0.0, 0.0), "B": (0.01, 0.0)})[0]
    assert (row["baseline"], row["baseline_all_stations"], row["available_at_baseline"]) == ("partial", "fail", True)
    assert [s["baseline"] for s in row["segments"]] == ["pass", "fail"]


def test_segment_status_and_assignment():
    assert combine_segments(["pass", "pass"]) == "pass"
    assert combine_segments(["pass", "unknown"]) == "partial"
    assert combine_segments(["fail", "unknown"]) == "unknown"
    segments = [{"station": "A", "lon": 0.0, "lat": 0.0}, {"station": "B", "lon": 0.01, "lat": 0.0},
                {"station": "C", "lon": None, "lat": None}]
    assert segment_for(segments, 0.002, 0.0) == "A"
    assert segment_for(segments, 0.008, 0.0) == "B"
    assert segment_for(segments[2:], 5.0, 5.0) == "C"
