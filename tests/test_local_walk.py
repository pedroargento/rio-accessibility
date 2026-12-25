import pytest

from rio_accessibility.local_walk import change, joint_rule, route, scenarios, summarize


def test_restoration_keeps_alternatives_and_restores_unknown_bay_beaches():
    entries = [{"beach_id": key} for key in ("ocean", "bay", "unknown", "failing_ocean")]
    status = {"ocean": True, "bay": False, "unknown": None, "failing_ocean": False}
    areas = {"ocean": "alternative", "bay": "bay", "unknown": "bay", "failing_ocean": "alternative"}
    result = scenarios(entries, status, areas)
    assert [e["beach_id"] for e in result["baseline"]] == ["ocean"]
    assert [e["beach_id"] for e in result["restored"]] == ["ocean", "bay", "unknown"]
    with pytest.raises(ValueError):
        scenarios([{"beach_id": "x"}], {"x": True}, {"x": "review"})


def test_joint_rule_needs_every_station_and_every_quarter():
    settings = {"min_classified_campaigns_per_year": 10, "reliability_threshold": 0.8}
    days = {f"2025-{m:02d}-01": True for m in range(1, 13)}
    assert joint_rule(days, settings) == (True, 12, 12)
    days["2025-02-01"] = days["2025-03-01"] = False
    days["2025-04-01"] = None
    assert joint_rule(days, settings) == (True, 11, 9)
    days["2025-05-01"] = False
    assert joint_rule(days, settings)[0] is False
    spring = {day: value for day, value in days.items() if day[5:7] not in {"10", "11", "12"}}
    assert joint_rule(spring, settings)[0] is None


def test_missing_censored_and_timed_walks_stay_separate():
    beach_of = {"entry": "bay"}

    def walk(minutes):
        return route("n", {"n": (minutes, "entry")}, 60, beach_of)

    assert route(None, {}, 60, beach_of)["status"] == "unsnapped"
    assert route("n", {}, 60, beach_of)["status"] == "no_path"
    assert walk(61)["status"] == "beyond_horizon"
    rows = [{"residents": 3, "baseline": walk(61), "restored": walk(30)},
            {"residents": 2, "baseline": walk(45), "restored": walk(20)},
            {"residents": 4, "baseline": walk(25), "restored": walk(20)}]
    for row in rows:
        row["change"] = change(row["baseline"], row["restored"], 30)
    assert [r["change"]["status"] for r in rows] == ["newly_within_30", "newly_within_30", "saved_1_to_10"]
    result = summarize(rows, [15, 30, 60], 30)
    assert result["residents"] == 9
    assert result["restored"]["within"] == {15: 0, 30: 9, 60: 9}
    assert result["newly_within_primary_by_beach"] == {"bay": 5}
    assert result["mean_minutes_saved_timed_in_both"] == {"residents": 6, "minutes": round(70 / 6, 3)}
    with pytest.raises(ValueError):
        summarize([{**rows[2], "restored": walk(26)}], [30], 30)
