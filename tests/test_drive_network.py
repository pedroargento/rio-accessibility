from rio_accessibility.drive_network import direction, speed_kmh, way_drivable

DEFAULTS = {"primary": 60, "residential": 30, "road": 30}


def test_drive_filter_follows_osmnx():
    assert way_drivable({"highway": "residential"})
    assert not way_drivable({"highway": "footway"})
    assert not way_drivable({"highway": "service"})
    assert not way_drivable({"highway": "residential", "access": "private"})
    assert not way_drivable({"highway": "primary", "motor_vehicle": "no"})
    assert not way_drivable({"highway": "residential", "area": "yes"})


def test_direction_rules():
    assert direction({"highway": "residential"}) == (True, True)
    assert direction({"highway": "residential", "oneway": "yes"}) == (True, False)
    assert direction({"highway": "residential", "oneway": "-1"}) == (False, True)
    assert direction({"highway": "primary", "junction": "roundabout"}) == (True, False)
    assert direction({"highway": "motorway"}) == (True, False)
    assert direction({"highway": "motorway", "oneway": "no"}) == (True, True)


def test_speed_uses_posted_limit_then_default():
    assert speed_kmh({"highway": "primary", "maxspeed": "80"}, DEFAULTS) == 80
    assert round(speed_kmh({"highway": "primary", "maxspeed": "30 mph"}, DEFAULTS), 1) == 48.3
    assert speed_kmh({"highway": "primary", "maxspeed": "BR:urban"}, DEFAULTS) == 60
    assert speed_kmh({"highway": "track_unknown"}, DEFAULTS) == 30
