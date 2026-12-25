import pytest

from shapely.geometry import Point

from rio_accessibility.destinations import bay_polygon, bay_side, register


def test_beach_crosswalk_preserves_unlocated_and_unmonitored_sites():
    row = {"beach_id": "a", "area": "bay", "municipality_ibge": "3304557",
           "station_codes": "A B", "osm_way_ids": "11"}
    other = {**row, "beach_id": "b", "station_codes": "", "osm_way_ids": ""}
    point = {"id": "01", "properties": {
        "beach_id": "a", "campaign_code": "A", "municipality_ibge": "3304557", "treatment_area": "bay",
    }}
    beaches, links = register([row, other], [point])
    assert links == {"11": "a"}
    assert beaches["a"]["located_station_ids"] == ["01"]
    assert beaches["a"]["station_codes"] == ["A", "B"]
    assert beaches["b"]["station_codes"] == []
    with pytest.raises(ValueError, match="duplicate station_codes"):
        register([row, {**other, "station_codes": "A"}], [])
    with pytest.raises(ValueError, match="crosswalk mismatch"):
        register([{**row, "area": "alternative"}], [point])


def test_only_the_mouth_segment_separates_bay_from_ocean(tmp_path):
    # A bay whose slanted mouth runs from a west fort at (4, 1) to an east
    # fort at (6, 0). Extended west, the line through the forts passes north
    # of the bay shore at (1.5, 1.2), as it does at Praia da Urca.
    coast = [(4, 1), (1, 1), (1, 9), (9, 9), (9, 0), (6, 0)]
    nodes = "".join(f'<node id="{i}" lon="{x}" lat="{y}"/>' for i, (x, y) in enumerate(coast))
    refs = "".join(f'<nd ref="{i}"/>' for i in range(len(coast)))
    path = tmp_path / "coast.osm"
    path.write_text(f'<osm>{nodes}<way id="1">{refs}<tag k="natural" v="coastline"/></way></osm>')
    settings = {"bay_mouth_west": {"lon": 4, "lat": 1}, "bay_mouth_east": {"lon": 6, "lat": 0},
                "bay_frame": [0, -5, 10, 10], "bay_probe": {"lon": 5, "lat": 5}}
    bay = bay_polygon(path, settings)
    assert bay.contains(Point(5, 0.6)) and not bay.contains(Point(5, -0.5))
    assert bay_side(Point(1.5, 1.2), bay, 0.1) == "bay"
    assert bay_side(Point(2, 0.5), bay, 0.1) == "outside"
    assert bay_side(Point(8, -1), bay, 0.1) == "outside"


def test_overlap_unions_walk_contacts_and_rejects_geometry_changes():
    from rio_accessibility.destinations import merge_feature

    index = {}
    for source, contacts in (("first", ["1", "2"]), ("second", ["2", "3"])):
        feature = {"id": "way/10", "geometry": {"type": "Point", "coordinates": [0, 0]},
                   "properties": {"name": None, "source_id": source, "shared_walk_nodes": contacts}}
        merge_feature(index, feature)
    assert index["way/10"]["properties"]["shared_walk_nodes"] == ["1", "2", "3"]
    assert index["way/10"]["properties"]["source_ids"] == ["first", "second"]
    with pytest.raises(ValueError, match="conflicting"):
        merge_feature(index, {**feature, "geometry": {}})


def test_relation_keeps_hole_and_excludes_its_nodes_from_access():
    from xml.etree import ElementTree
    from rio_accessibility.destinations import relation_outline

    root = ElementTree.fromstring("""
    <osm>
      <node id="a" lon="0" lat="0"/><node id="b" lon="5" lat="0"/>
      <node id="c" lon="0" lat="5"/><node id="d" lon="1" lat="1"/>
      <node id="e" lon="2" lat="1"/><node id="f" lon="1" lat="2"/>
      <way id="1"><nd ref="a"/><nd ref="b"/><nd ref="c"/></way>
      <way id="2"><nd ref="a"/><nd ref="c"/></way>
      <way id="3"><nd ref="d"/><nd ref="e"/><nd ref="f"/><nd ref="d"/></way>
      <relation id="4"><tag k="type" v="multipolygon"/>
        <member type="way" role="outer" ref="1"/><member type="way" role="outer" ref="2"/>
        <member type="way" role="inner" ref="3"/>
      </relation>
    </osm>""")
    ways = {way.get("id"): way for way in root.findall("way")}
    nodes = {node.get("id"): node for node in root.findall("node")}
    polygon, boundary = relation_outline(root.find("relation"), ways, nodes)
    assert polygon.area == 12
    assert boundary == {"a", "b", "c"}


def test_public_approach_needs_connected_unrestricted_path_to_sand():
    from xml.etree import ElementTree
    from shapely.geometry import box
    from rio_accessibility.access import checked_path

    root = ElementTree.fromstring("""
    <osm>
      <node id="a" lon="0" lat="0"/>
      <node id="b" lon="1" lat="0"/>
      <way id="road"><nd ref="a"/><nd ref="b"/><tag k="highway" v="footway"/></way>
      <way id="sand"><tag k="natural" v="beach"/></way>
    </osm>""")
    nodes = {node.get("id"): node for node in root.findall("node")}
    ways = {way.get("id"): way for way in root.findall("way")}
    row = {"start_node": "a", "node": "b", "way_id": "road", "outline_id": "way/sand"}
    edges = {("a", "b"): (1, "road"), ("a", "c"): (1, "street")}
    beach = box(1, -1, 2, 1)
    assert checked_path(row, nodes, ways, edges, beach) == (1, 0)
    with pytest.raises(ValueError, match="end on"):
        checked_path(row, nodes, ways, edges, box(1.01, -1, 2, 1))
    with pytest.raises(ValueError, match="connection"):
        checked_path(row, nodes, ways, {("a", "b"): (1, "road")}, beach)
    ElementTree.SubElement(nodes["b"], "tag", k="barrier", v="gate")
    with pytest.raises(ValueError, match="barrier"):
        checked_path(row, nodes, ways, edges, beach)
    nodes["b"].remove(nodes["b"].find("tag"))
    ElementTree.SubElement(ways["sand"], "tag", k="access", v="private")
    with pytest.raises(ValueError, match="restricted"):
        checked_path(row, nodes, ways, edges, beach)
