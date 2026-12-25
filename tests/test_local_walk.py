import pytest

from rio_accessibility.local_walk import route, scenarios, summarize


def test_restoration_retains_alternatives_and_isolates_new_links():
    def entry(name, bay, new=False):
        return {"station": name, "bay": bay, "new": new}

    ocean = entry("ocean", False)
    bay = entry("bay", True)
    new = entry("bay", True, True)
    annual = {"ocean": True, "bay": False, "excluded": False}
    result = scenarios([ocean, bay, new, entry("excluded", False)], annual)
    assert result == {"baseline": [ocean], "restored": [ocean, bay],
                      "added_links": [ocean, bay, new]}
    with pytest.raises(ValueError):
        scenarios([ocean], {"ocean": None})


def test_missing_censored_and_timed_walks_stay_separate():
    def walk(minutes):
        return route("n", {"n": (minutes, "entry")}, 60)

    assert route(None, {}, 60)["status"] == "unsnapped"
    assert route("n", {}, 60)["status"] == "no_path"
    assert walk(61)["status"] == "beyond_horizon"
    rows = [{"residents": 3, "baseline": walk(61), "restored": walk(30), "added_links": walk(15)},
            {"residents": 2, "baseline": walk(60), "restored": walk(60), "added_links": walk(60)}]
    result = summarize(rows, [15, 30, 60])
    assert result["residents"] == 5
    assert result["restored"]["within"] == {15: 0, 30: 3, 60: 5}
    assert result["baseline_to_restored"] == {"both_within_horizon": 2, "mean_minutes_saved": 0}
    assert result["restored_to_added_links"]["mean_minutes_saved"] == 9
    with pytest.raises(ValueError):
        summarize([{**rows[0], "added_links": walk(31)}], [30])
