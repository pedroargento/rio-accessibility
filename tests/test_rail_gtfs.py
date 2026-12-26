from rio_accessibility.rail_gtfs import clock, line_stops, run_distances


def test_line_stops_joins_slices_and_dedupes():
    stops = {1: (-43.20, -22.90, "A"), 2: (-43.19, -22.90, "B"), 3: (-43.18, -22.90, "C"),
             4: (-43.1799, -22.90, "C bis"), 5: (-43.17, -22.90, "D")}
    relations = {10: {"members": [("n", 1, "stop"), ("n", 2, "stop"), ("w", 99, "")]},
                 11: {"members": [("n", 9, "platform"), ("n", 2, "stop"), ("n", 3, "stop"),
                                  ("n", 4, "stop_entry_only"), ("n", 5, "stop")]}}
    seq = line_stops({"relations": [{"id": 10}, {"id": 11, "from": "B"}]}, relations, stops)
    # B repeats at the join, and C bis lies within 80 m of C.
    assert [s[3] for s in seq] == ["A", "B", "C", "D"]


def test_run_distances_follow_track_and_fall_back():
    seq = [(1, -43.20, -22.90, "A"), (2, -43.19, -22.90, "B"), (3, -43.18, -22.89, "C")]
    ways = {7: [(-43.20, -22.90), (-43.195, -22.905), (-43.19, -22.90)]}
    relations = {1: {"members": [("w", 7, "")]}}
    metres, fallback = run_distances([1], relations, ways, seq)
    assert metres[0] > 1030           # the bent track is longer than the 1,026 m chord
    assert fallback == 1              # no track to C, so straight line × 1.15


def test_clock_formats_after_midnight():
    assert clock(0) == "00:00:00" and clock(24 * 3600 + 61) == "24:01:01"
