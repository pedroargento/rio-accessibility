"""Build walking edges from OSM XML with the frozen standard pedestrian profile.

The profile is the OSMnx "walk" network filter, stored in config/study.toml.
Each clause is applied to a way's tags with Overpass semantics:

- ``["k"]`` requires the key to be present;
- ``["k"~"re"]`` requires the key to be present with a value matching ``re``;
- ``["k"!~"re"]`` passes when the key is absent or its value does not match.

Matching is an unanchored, case-sensitive regular-expression search.

One general override follows common foot routing profiles: a way with an
explicit pedestrian permission (``foot`` in ``explicit_foot_values``) is
walkable unless it is an area or a way that does not exist on the ground. This
keeps shared waterfront paths tagged ``highway=cycleway`` + ``foot=designated``
and roads with ``foot=yes`` whose sidewalk is separate on one side only.

The access correction excludes access=no without explicit foot permission.
Walking edges run in both directions, as in OSMnx walk graphs. Barrier nodes
are not modeled. Documented exceptions come from the manual block lists.
"""

from pathlib import Path
import re
import tomllib
from xml.etree import ElementTree

from rio_accessibility.acquire import inspect_snapshot
from rio_accessibility.flamengo import distance_m

CLAUSE = re.compile(r'\["([^"]+)"(?:(!?~)"([^"]*)")?\]')


def parse_filter(text):
    """Return (key, operator, compiled pattern) clauses from an Overpass tag filter."""
    clauses, position = [], 0
    for match in CLAUSE.finditer(text):
        if match.start() != position:
            raise ValueError(f"unparsed network filter text at {position}: {text[position:match.start()]!r}")
        key, operator, pattern = match.groups()
        clauses.append((key, operator, re.compile(pattern) if operator else None))
        position = match.end()
    if position != len(text) or not clauses:
        raise ValueError("network filter must consist only of tag clauses")
    return clauses


def way_passes(tags, clauses):
    for key, operator, pattern in clauses:
        value = tags.get(key)
        if operator is None:
            if value is None:
                return False
        elif operator == "~":
            if value is None or not pattern.search(value):
                return False
        elif value is not None and pattern.search(value):
            return False
    return True


NOT_ON_GROUND = re.compile(r"abandoned|construction|planned|proposed|razed")


def admits(tags, clauses, explicit_foot_values=()):
    """Apply the standard filter, then the explicit pedestrian permission override."""
    if way_passes(tags, clauses):
        return True
    highway = tags.get("highway")
    return (
        highway is not None
        and tags.get("foot") in explicit_foot_values
        and tags.get("area") != "yes"
        and not NOT_ON_GROUND.search(highway)
    )


def load_walking_settings(path=Path("config/study.toml")):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))["walking"]


def _tags(element):
    return {tag.attrib["k"]: tag.attrib["v"] for tag in element.findall("tag")}


def _coordinates(node):
    return float(node.attrib["lon"]), float(node.attrib["lat"])


def _refs(way):
    return [node.attrib["ref"] for node in way.findall("nd")]


def load_walking_network(raw, manifest, source_ids):
    """Merge pinned OSM extracts, failing if they disagree on a shared element."""
    nodes, ways, checksums = {}, {}, {}
    for key in source_ids:
        source = next(row for row in manifest if row["id"] == key)
        snapshot = raw / source["filename"]
        checksums[key] = inspect_snapshot(snapshot, source)["sha256"]
        root = ElementTree.parse(snapshot).getroot()
        if root.find("remark") is not None:
            raise ValueError("OSM export contains a partial-query remark")
        for kind, lookup, comparable in (("node", nodes, _coordinates), ("way", ways, _refs)):
            for element in root.findall(kind):
                osm_id = element.attrib["id"]
                if osm_id in lookup and (
                    comparable(lookup[osm_id]) != comparable(element)
                    or _tags(lookup[osm_id]) != _tags(element)
                ):
                    raise ValueError(f"OSM snapshots disagree on shared {kind} {osm_id}")
                lookup[osm_id] = element
    return nodes, ways, checksums


def way_walkable(settings):
    """Return a predicate (way_id, tags) -> bool for the frozen walking profile.

    Shared by the pilot XML extracts and the regional PBF network so both apply
    the same filter, explicit-permission override, access correction and
    manual block list.
    """
    clauses = parse_filter(settings["network_filter"])
    explicit = set(settings.get("explicit_foot_values", ()))
    blocked_ways = {str(row["id"]) for row in settings.get("manual_blocked_ways", [])}
    respect_access_no = settings.get("respect_access_no")

    def walkable(way_id, tags):
        if respect_access_no and tags.get("access") == "no" and tags.get("foot") not in explicit:
            return False
        return str(way_id) not in blocked_ways and admits(tags, clauses, explicit)

    return walkable


def walk_edges(ways, nodes, speed_m_per_minute, settings=None):
    """Return {(from, to): (minutes, way_id)} for every walkable way segment.

    ``ways`` and ``nodes`` map OSM IDs to ElementTree elements. Parallel ways
    between the same nodes keep the shortest segment.
    """
    settings = load_walking_settings() if settings is None else settings
    walkable = way_walkable(settings)
    blocked_nodes = {str(row["id"]) for row in settings.get("manual_blocked_nodes", [])}
    edges = {}
    for way_id, way in ways.items():
        if not walkable(way_id, _tags(way)):
            continue
        line = [node.attrib["ref"] for node in way.findall("nd")]
        for start, end in zip(line, line[1:]):
            if start == end or start in blocked_nodes or end in blocked_nodes:
                continue
            if start not in nodes or end not in nodes:
                raise ValueError(f"way {way_id} references a node missing from the extract")
            minutes = distance_m(_coordinates(nodes[start]), _coordinates(nodes[end])) / speed_m_per_minute
            candidate = (minutes, way_id)
            for pair in ((start, end), (end, start)):
                if pair not in edges or candidate < edges[pair]:
                    edges[pair] = candidate
    return edges
