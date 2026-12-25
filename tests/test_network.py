import unittest
from xml.etree import ElementTree

from rio_accessibility.network import load_walking_settings, parse_filter, walk_edges, way_passes

EXTRACT = """
<osm>
  <node id="a" lon="0" lat="0"/>
  <node id="b" lon="0" lat="0.001"/>
  <node id="c" lon="0" lat="0.002"><tag k="barrier" v="lift_gate"/></node>
  <node id="d" lon="0" lat="0.003"/>
  <node id="e" lon="0" lat="0.004"/>
  <node id="f" lon="0" lat="0.005"/>
  <way id="1"><nd ref="a"/><nd ref="b"/>
    <tag k="highway" v="footway"/><tag k="oneway" v="yes"/></way>
  <way id="2"><nd ref="b"/><nd ref="c"/>
    <tag k="highway" v="secondary"/></way>
  <way id="3"><nd ref="c"/><nd ref="d"/>
    <tag k="highway" v="footway"/><tag k="foot" v="permissive"/></way>
  <way id="4"><nd ref="d"/><nd ref="e"/>
    <tag k="highway" v="primary"/><tag k="sidewalk" v="separate"/></way>
  <way id="5"><nd ref="e"/><nd ref="f"/>
    <tag k="highway" v="motorway"/></way>
  <way id="6"><nd ref="a"/><nd ref="f"/><tag k="natural" v="beach"/></way>
  <way id="7"><nd ref="a"/><nd ref="d"/>
    <tag k="highway" v="cycleway"/><tag k="foot" v="designated"/></way>
  <way id="8"><nd ref="b"/><nd ref="e"/>
    <tag k="highway" v="cycleway"/></way>
  <way id="9"><nd ref="c"/><nd ref="f"/>
    <tag k="highway" v="trunk"/><tag k="foot" v="yes"/><tag k="sidewalk:right" v="separate"/></way>
  <way id="10"><nd ref="a"/><nd ref="e"/>
    <tag k="highway" v="construction"/><tag k="foot" v="yes"/></way>
</osm>
"""


class NetworkProfileTest(unittest.TestCase):
    def setUp(self):
        root = ElementTree.fromstring(EXTRACT)
        self.ways = {way.attrib["id"]: way for way in root.findall("way")}
        self.nodes = {node.attrib["id"]: node for node in root.findall("node")}
        self.settings = load_walking_settings()

    def test_frozen_filter_matches_pinned_osmnx(self):
        import osmnx
        from osmnx import _overpass

        self.assertEqual(self.settings["network_profile"], f"osmnx-{osmnx.__version__}-walk")
        self.assertEqual(self.settings["network_filter"], _overpass._get_network_filter("walk"))

    def test_standard_walk_profile(self):
        edges = walk_edges(self.ways, self.nodes, 75, self.settings)
        # Footways ignore vehicle oneway, permissive paths and untagged
        # secondary roads are walkable, barrier nodes pass. Separately mapped
        # sidewalks, motorways, plain cycleways, unbuilt ways and non-highway
        # ways are excluded. Explicit foot permission admits ways 7 and 9.
        self.assertEqual(
            {way for _, way in edges.values()}, {"1", "2", "3", "7", "9"}
        )
        self.assertIn(("b", "a"), edges)
        self.assertAlmostEqual(edges["a", "b"][0], 111.195 / 75, places=3)

    def test_restricted_way_requires_explicit_foot_permission(self):
        way = self.ways["2"]
        ElementTree.SubElement(way, "tag", k="access", v="no")
        self.assertNotIn(("b", "c"), walk_edges(self.ways, self.nodes, 75))
        original = {**self.settings, "respect_access_no": False}
        self.assertIn(("b", "c"), walk_edges(self.ways, self.nodes, 75, original))
        ElementTree.SubElement(way, "tag", k="foot", v="yes")
        self.assertIn(("b", "c"), walk_edges(self.ways, self.nodes, 75))

    def test_manual_blocks(self):
        settings = {
            **self.settings,
            "manual_blocked_nodes": [{"id": "c"}],
            "manual_blocked_ways": [{"id": "1"}, {"id": "7"}],
        }
        self.assertEqual(walk_edges(self.ways, self.nodes, 75, settings), {})

    def test_overpass_semantics(self):
        clauses = parse_filter('["highway"]["foot"!~"no"]["access"~"yes|designated"]')
        self.assertTrue(way_passes({"highway": "path", "access": "yes"}, clauses))
        self.assertFalse(way_passes({"highway": "path"}, clauses))
        self.assertFalse(way_passes({"highway": "path", "access": "yes", "foot": "no"}, clauses))
        with self.assertRaises(ValueError):
            parse_filter('["highway"] junk')
