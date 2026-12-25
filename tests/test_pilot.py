from datetime import date
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree

from rio_accessibility.acquire import acquire, inspect_file
from rio_accessibility.corridor import ring_contains
from rio_accessibility.ferry import departures, next_departure
from rio_accessibility.ferry_beaches import baseline_beaches, earliest_arrivals, paired_thresholds
from rio_accessibility.flamengo import combine_campaigns, station_counts
from rio_accessibility.flamengo_essay import category
from rio_accessibility.flamengo_figures import BEYOND_HORIZON, PALETTE, TIME_BANDS, travel_time_color
from rio_accessibility.mage import audit
from rio_accessibility.walking import compare


class AcquisitionTest(unittest.TestCase):
    def test_local_import_and_cached_provenance(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            inbox = root / "inbox"
            raw = root / "raw"
            inbox.mkdir()
            raw.mkdir()
            path = inbox / "sample.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("source.csv", "id;value\n001;2\n")
            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
            source = {"filename": path.name, "format": "csv_zip", "sha256": checksum}
            result = acquire(source, raw, inbox)
            self.assertEqual(result["status"], "structure_verified")
            self.assertEqual(result["sha256"], checksum)
            self.assertEqual(result["members"], ["source.csv"])
            cached = acquire(source, raw, None)
            self.assertEqual(cached["acquisition"], "cache")
            self.assertEqual(cached["imported_at"], result["imported_at"])
            self.assertEqual(acquire({**source, "sha256": "bad"}, raw, None)["status"], "failed")

    def test_wrong_members_and_partial_cleanup(self):
        with TemporaryDirectory() as folder:
            inbox = Path(folder)
            raw = inbox / "raw"
            raw.mkdir()
            path = inbox / "incomplete.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("a.shp", "")
                archive.writestr("b.dbf", "")
            with self.assertRaisesRegex(ValueError, "shapefile members"):
                inspect_file(path, "shapefile")
            result = acquire({"filename": path.name, "format": "shapefile"}, raw, inbox)
            self.assertEqual(result["status"], "failed")
            self.assertEqual(list(raw.iterdir()), [])


class WalkingTest(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).parent / "fixtures" / "walking.json"
        self.data = json.loads(fixture.read_text())

    def test_paired_gain_and_route_states(self):
        output = compare(self.data)
        near, island, ocean, unsnapped, far = output["routes"]
        self.assertEqual(near["baseline"]["minutes"], 37)
        self.assertEqual(near["restoration"]["minutes"], 11)
        self.assertEqual(near["restoration"]["entrance_id"], "bay-access-b")
        self.assertEqual(island["restoration"]["status"], "unreachable")
        self.assertEqual(ocean["baseline"], ocean["restoration"])
        self.assertEqual(unsnapped["baseline"]["status"], "unsnapped")
        self.assertEqual(far["baseline"]["status"], "beyond_horizon")
        self.assertEqual(output["total_residents"], 27)
        self.assertEqual(output["unresolved_residents"], 3)
        coverage = output["coverage"][1]
        self.assertEqual(coverage["baseline_residents"], 5)
        self.assertEqual(coverage["restoration_residents"], 15)
        self.assertEqual(coverage["newly_served_range_with_unsnapped"], [10, 13])

    def test_unknown_bay_policy_preserves_access_and_bay_membership(self):
        self.data["entrances"].append({
            **self.data["entrances"][0],
            "entrance_id": "unknown-atlantic", "segment_id": "atlantic-unknown",
        })
        self.data["segments"].append({
            "segment_id": "atlantic-unknown", "in_bay": False, "baseline_status": "unknown",
        })
        for policy, in_baseline, in_restoration in (
            ("exclude", False, False), ("restore", False, True), ("eligible_in_both", True, True),
        ):
            result = compare({**self.data, "unknown_bay_policy": policy})
            eligible = result["eligible_entrance_ids"]
            self.assertEqual("island-access" in eligible["baseline"], in_baseline)
            self.assertEqual("island-access" in eligible["restoration"], in_restoration)
            self.assertNotIn("unknown-atlantic", eligible["restoration"])
            self.assertNotIn("closed-access", eligible["restoration"])
            self.assertIn("ocean-access", eligible["baseline"])
            self.assertIn("ocean-access", eligible["restoration"])

    def test_identical_eligibility_produces_zero_gain(self):
        for segment in self.data["segments"]:
            segment["in_bay"] = False
        self.assertTrue(all(row["newly_served_residents"] == 0 for row in compare(self.data)["coverage"]))

    def test_invalid_edge_is_rejected(self):
        self.data["edges"][0]["minutes"] = -1
        with self.assertRaisesRegex(ValueError, "edge minutes"):
            compare(self.data)


class BulletinTest(unittest.TestCase):
    def test_combined_campaigns_keep_gaps_and_negative_evidence(self):
        first = {1: "Própria", 2: "Própria", 3: "Imprópria", 4: "Própria"}
        second = {1: "Própria", 2: "Imprópria", 5: "Própria"}
        self.assertEqual(combine_campaigns(first, second), {
            1: "Própria", 2: "Imprópria", 3: "Imprópria", 4: None, 5: None,
        })

    def test_counts_preserve_missing_samples(self):
        pages = "FL004 Localização Própria Não Realizada\fFL004 Localização Imprópria"
        self.assertEqual(station_counts(pages, "FL004", [2, 1]), {
            "suitable": 1, "unsuitable": 1, "not_sampled": 1
        })
        with self.assertRaisesRegex(ValueError, "expected 3 campaign cells"):
            station_counts(pages, "FL004", [3, 1])

class CorridorTest(unittest.TestCase):
    def test_grid_polygon_contains_point(self):
        ring = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertEqual(ring_contains(2, 2, ring), 1)
        self.assertEqual(ring_contains(5, 2, ring), 0)

class EssayTest(unittest.TestCase):
    def test_route_map_carries_unresolved_cells(self):
        row = {"baseline": {"status": "unsnapped"}, "restoration": {"minutes": None}}
        self.assertEqual(category(row, 30), "unresolved")
        row = {
            "baseline": {"status": "reached", "minutes": 30},
            "restoration": {"status": "reached", "minutes": 9},
        }
        self.assertEqual(category(row, 30), "already_within")
        row["baseline"]["minutes"] = 31
        self.assertEqual(category(row, 30), "newly_within")

class MageTest(unittest.TestCase):
    def test_sparse_unsuitable_measurements_and_no_sample_are_distinct(self):
        campaigns = {
            ("MA0000", date(year, month, 1)): "Imprópria"
            for year in (2023, 2024) for month in (3, 6, 9)
        }
        campaigns["LZ0000", date(2023, 3, 1)] = "Amostragem não realizada"
        rows = {row["station"]: row for row in audit(campaigns, {})["stations"]}
        self.assertTrue(rows["MA0000"]["sparse_adverse_screen_met"])
        self.assertFalse(rows["MA0000"]["full_strict_coverage"])
        self.assertFalse(rows["LZ0000"]["sparse_adverse_screen_met"])
        self.assertEqual(rows["LZ0000"]["years"]["2023"]["unsuitable"], 0)


class FerryTest(unittest.TestCase):
    def test_boarding_buffer_can_move_passenger_to_next_boat(self):
        times = departures({
            "first_departure": "08:00", "last_departure": "09:00", "headway_minutes": 30,
        })
        self.assertEqual(next_departure(times, 8 * 60 + 26), 8 * 60 + 30)
        self.assertEqual(next_departure(times, 8 * 60 + 26, 5), 9 * 60)
        self.assertIsNone(next_departure(times, 9 * 60 + 1))

    def test_explicit_departures_must_be_ordered_and_unique(self):
        with self.assertRaisesRegex(ValueError, "unique and in time order"):
            departures({"departures": ["08:30", "08:30"]})

class FerryBeachTest(unittest.TestCase):
    def test_restoration_cannot_add_an_atlantic_beach(self):
        beaches = [{"station": "A", "in_bay": False}, {"station": "B", "in_bay": True}]
        with self.assertRaisesRegex(ValueError, "Atlantic"):
            baseline_beaches(beaches, {"A": False, "B": True})

    def test_first_access_distinguishes_missing_and_timed_baselines(self):
        counts = paired_thresholds([float("inf"), 45, 25, 20], [20, 29, 15, 20], [30])["30"]
        self.assertEqual(counts["restored_within"], 4)
        self.assertEqual(counts["new_within_from_finite_baseline"], 1)
        self.assertEqual(counts["new_within_without_modeled_baseline_path"], 1)
        self.assertEqual(counts["already_within_with_shorter_trip"], 1)

    def test_walk_and_ferry_use_boarding_buffer(self):
        from collections import defaultdict

        walks = defaultdict(list, {
            "origin": [("dock", 7)], "other-dock": [("beach", 10)],
        })
        boats = {"dock": [("other-dock", [10, 40], 20, "ferry")]}
        with_ferry, route = earliest_arrivals("origin", 0, walks, boats, 5)
        without_ferry, _ = earliest_arrivals("origin", 0, walks, {}, 5)
        self.assertEqual(with_ferry["beach"], 70)
        self.assertEqual(route["other-dock"]["depart_minute"], 40)
        self.assertNotIn("beach", without_ferry)

class TravelTimeFigureTest(unittest.TestCase):
    def test_horizon_and_unresolved_are_distinct_from_finite_times(self):
        self.assertEqual(travel_time_color({"status": "reached", "minutes": 15}), TIME_BANDS[0][2])
        self.assertEqual(travel_time_color({"status": "reached", "minutes": 15.01}), TIME_BANDS[1][2])
        self.assertEqual(travel_time_color({"status": "beyond_horizon", "minutes": None}), BEYOND_HORIZON)
        self.assertEqual(travel_time_color({"status": "unsnapped", "minutes": None}), PALETTE["unresolved"])
