from rio_accessibility.entrance_pilot import summarize


def test_paired_minutes_and_resident_thresholds():
    rows = [
        {"residents": 3, "minutes": {"single": 18, "multiple": 15}},
        {"residents": 1, "minutes": {"single": 14, "multiple": 14}},
        {"residents": 5, "minutes": {"single": None, "multiple": 20}},
        {"residents": 2, "minutes": {"single": None, "multiple": None}},
    ]
    out = summarize(rows, ["single", "multiple"], [15, 30])
    assert out["residents"] == 11
    assert out["variants"]["multiple"] == {"reachable": 9, "within": {15: 4, 30: 9}}
    assert out["comparisons"]["single_to_multiple"] == {
        "paired_residents": 4, "mean_minutes_saved": 2.25, "mean_absolute_change": 2.25
    }
    assert "registered" not in out["variants"]


def test_missing_pair_is_distinct_from_zero_savings():
    rows = [{"residents": 3, "minutes": {"multiple": None, "with_new_links": 5}}]
    out = summarize(rows, ["multiple", "with_new_links"], [15])
    assert out["comparisons"]["multiple_to_with_new_links"]["mean_minutes_saved"] is None
