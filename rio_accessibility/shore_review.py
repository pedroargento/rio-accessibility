"""Make the numbered shoreline review sheets and Google Earth overlay locally."""

from collections import Counter
import csv
import json
import math
from pathlib import Path
import tomllib
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import geopandas as gpd
from shapely import LineString, box, get_parts
from shapely.affinity import affine_transform

from rio_accessibility.bay_inventory import export_stations
from rio_accessibility.corridor import coordinates, refs, tags
from rio_accessibility.destinations import OSM_SOURCES, build
from rio_accessibility.flamengo_figures import INK, MUTED, label, svg_document
from rio_accessibility.network import walk_edges
from rio_accessibility.acquire import inspect_snapshot


SHEETS = {
    "mage": ("Magé", "IN0000 MA0000 AL0001 PI0001"),
    "paqueta-north": ("Paquetá · Norte", "MR0000 CS0000 CT0000"),
    "paqueta-south": ("Paquetá · Sul", "RR0000 GS0000 IU0000 JB0000 TM0000"),
    "ilha": ("Ilha do Governador", "BC0001 BC0003 BN0000 BP0000 EN0000 GB0001 JG0000 PL0000 PT0000 RB0000"),
    "ramos": ("Ramos, Fundão e Galeão", "RM0000 SB0000 GL0001"),
    "sao-goncalo": ("São Gonçalo e entorno", "LZ0000"),
    "urca": ("Flamengo, Botafogo e Urca", "FL004 BT001 VR000"),
    "niteroi": ("Niterói · Centro e Icaraí", "GR000 BV001 FC000 FC001 IC000 IC001 IC002 IC003 SF000 SF001 SF002"),
    "jurujuba": ("Jurujuba e entorno", "AD000 EA000"),
    "charitas": ("Charitas e entorno", "CH000 CH001 CH002 JR000 JR001"),
    "ocean": ("Niterói · Orla oceânica", "PR000 PR001 PR002 PR003 SG000 CM000 CM001 II000 II001 IA000 IA001"),
}
COLORS = {"excluded": "#62717a", "conflict": "#7940a3", "linked": "#07825d", "named": "#cf6500", "unnamed": "#ce3247", "station": "#155dd4"}
COAST = "#4396a1"


def context(raw, study):
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    lines = {}
    walking = study["walking"]
    for key in (*OSM_SOURCES, "osm-bay-ferry-walk-links"):
        path = raw / sources[key]["filename"]
        inspect_snapshot(path, sources[key])
        root = ET.parse(path)
        nodes = {n.get("id"): n for n in root.findall("node")}
        ways = {w.get("id"): w for w in root.findall("way")}
        edges = walk_edges(ways, nodes, walking["speed_kmh"] * 1000 / 60, walking)
        for (start, end), (_, way_id) in edges.items():
            if start < end:
                lines[start, end] = ("walk", way_id, LineString([coordinates(nodes[start]), coordinates(nodes[end])]))
        for key, way in ways.items():
            if tags(way).get("natural") == "coastline":
                lines[key] = ("coast", key, LineString([coordinates(nodes[i]) for i in refs(way)]))
    return gpd.GeoDataFrame(list(lines.values()), columns=["kind", "way_id", "geometry"], crs=4326)


def priority(distance):
    if distance == 0:
        return "overlap"
    if distance < 50:
        return "under_50m"
    if distance <= 200:
        return "50_to_200m"
    return "over_200m"


def audit(features, stations, register, network):
    with Path("config/shore-review.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if (len({r["number"] for r in rows}) != len(rows) or len(rows) != len(features)
            or {r["osm_id"] for r in rows} != set(features.index)):
        raise ValueError("review numbers and OSM features must correspond one to one")
    names = Counter(features.name)
    walks = network[network.kind == "walk"]
    contacts = {f["id"]: f["properties"]["shared_walk_nodes"] for f in register}
    for row in rows:
        key = row["osm_id"]
        item = features.loc[key]
        if row["sheet"] not in SHEETS or (row["decision"] != "pending" and not (row["evidence"] and row["review_date"])):
            raise ValueError(f"check sheet and evidence for {key}")
        distances = stations.distance(item.geometry)
        code = distances.idxmin()
        name = item["name"] or ""
        status = "linked" if item.beach_id else "named" if name else "unnamed"
        if row["decision"] == "name_conflict":
            status = "conflict"
        elif row["decision"] in {"exclude_inland", "restricted"}:
            status = "excluded"
        indices, gaps = walks.sindex.nearest(item.geometry, return_distance=True)
        nearest_ways = sorted(set(walks.iloc[indices[1]].way_id))
        gap = gaps.min()
        peers = features[(features.name == name) & (features.index != key)]
        row.update(status=status, access_status=item.access_status, nearest_walk_m=round(gap, 1), nearest_walk_ways=" ".join(nearest_ways),
                   same_name_gap_m=round(peers.distance(item.geometry).min(), 1) if name and len(peers) else "", name=name, beach_id=item.beach_id or "",
                   same_name_count=names[name] if name else "", nearest_station=code,
                   distance_m=round(distances[code], 1), distance_band=priority(distances[code]),
                   shared_nodes=" ".join(contacts[key]), osm_url=f"https://www.openstreetmap.org/{key}")
    return rows


def sheet(title, rows, features, stations, lines):
    selected = features.loc[[row["osm_id"] for row in rows]]
    bounds = selected.geometry.union_all().union(stations.geometry.union_all()).bounds
    left, bottom, right, top = bounds
    scale = min(790 / (right - left), 570 / (top - bottom))
    tx, ty = 480 - (left + right) * scale / 2, 460 + (top + bottom) * scale / 2
    frame = box((40-tx)/scale, (ty-780)/scale, (920-tx)/scale, (ty-140)/scale)

    def project(geom):
        return affine_transform(geom, [scale, 0, 0, -scale, tx, ty])

    items = [label(40, 53, title, 34, weight=700),
             label(40, 87, "Revisão de praias  /  Baía de Guanabara e entorno", 17, MUTED),
             '<rect x="40" y="140" width="880" height="640" fill="#eef4f3"/>',
             '<clipPath id="map"><rect x="40" y="140" width="880" height="640"/></clipPath>',
             '<g clip-path="url(#map)">']
    subset = lines.iloc[sorted(lines.sindex.query(frame, predicate="intersects"))]
    for kind, color, width in [("walk", "#15191a", 0.8), ("coast", COAST, 2)]:
        paths = []
        for line in subset[subset.kind == kind].geometry:
            coords = " ".join(f"{x*scale+tx:.1f},{ty-y*scale:.1f}" for x, y in line.coords)
            paths.append("M" + coords)
        if paths:
            items.append(f'<path d="{" ".join(paths)}" fill="none" stroke="{color}" stroke-width="{width}" opacity=".68"/>')
    sidebar = []
    markers = []
    spacing = min(58, (615 - len(stations) * 30) // len(rows))
    for i, row in enumerate(rows):
        color = COLORS[row["status"]]
        geom = project(selected.loc[row["osm_id"]].geometry)
        if geom.geom_type == "Point":
            items.append(f'<circle cx="{geom.x}" cy="{geom.y}" r="5" fill="{color}"/>')
        else:
            items.append(geom.svg(fill_color=color, opacity=0.8).replace('stroke="#555555"', f'stroke="{color}"'))
        anchor = geom.representative_point()
        markers.append((anchor.x, anchor.y, row["number"], color, 16))
        y = 185 + i * spacing
        sidebar.extend([label(948, y, row["number"], 18, color, 700),
                      label(987, y, row["name"] or row["candidate_name"] or "Sem nome", 16, INK, 700),
                      label(987, y+21, row["osm_id"] + ("  ·  acesso auditado" if row["access_status"] == "verified" else ""), 13, MUTED)])
    items.append("</g>")
    items.extend(sidebar)
    for i, (code, station) in enumerate(stations.iterrows()):
        y = 190 + spacing * len(rows) + 30 * i
        items.extend([label(948, y, code, 15, COLORS["station"], 700),
                      label(1032, y, station.beach_name, 15)])
        point = project(station.geometry)
        markers.append((point.x, point.y, code, COLORS["station"], 39))
    occupied = []
    for x, y, text, color, radius in markers:
        candidates = [(x + d*math.cos(a), y + d*math.sin(a)) for d in range(radius+13, 320, 13)
                      for a in (-1.57, 1.57, 0, 3.14, -0.78, 0.78, -2.36, 2.36)]
        cx, cy = next((u, v) for u, v in candidates if 45+radius < u < 915-radius and 160 < v < 757
                      and all(abs(u-a) > radius+r+4 or abs(v-b) > 34 for a,b,r in occupied)
                      and all(abs(u-a) > radius+4 or abs(v-b) > 19 for a,b,*_ in markers))
        occupied.append((cx, cy, radius))
        items.extend([f'<path d="M{x},{y} L{cx},{cy}" stroke="{color}" stroke-width="1.8"/>',
                      f'<circle cx="{x}" cy="{y}" r="5" fill="{color}" stroke="white"/>',
                      f'<rect x="{cx-radius}" y="{cy-14}" width="{radius*2}" height="28" rx="9" fill="{color}"/>',
                      label(cx, cy+5, text, 14, "white", 700, "middle")])
    metres = max(m for m in (10, 20, 50, 100, 200, 500, 1000, 2000) if m*scale <= 155)
    items.extend([label(40, 811, "N ↑", 15, weight=700),
                  f'<path d="M105,805 h{metres*scale}" stroke="{INK}" stroke-width="3"/>',
                  label(117+metres*scale, 811, f"{metres} m", 14),
                  label(948, 144, "FEIÇÕES DO OPENSTREETMAP", 14, MUTED, 700)])
    for x, color, text in [(40,COLORS["linked"],"Vinculada"), (185,COLORS["named"],"Nome a conferir"),
                           (380,COLORS["unnamed"],"Sem nome"), (535,COLORS["station"],"Estação INEA"),
                           (725,INK,"Rede a pé"), (876,COAST,"Costa mapeada"), (1050,COLORS["conflict"],"Nome em disputa"),
                           (1230,COLORS["excluded"],"Fora")]:
        items.extend([f'<rect x="{x}" y="109" width="14" height="14" fill="{color}"/>', label(x+21,121,text,15)])
    items.extend([label(40, 849, "Os números identificam feições. A conexão com a rede a pé ainda exige verificação de acesso público.", 15),
                  label(40, 875, "© OpenStreetMap contributors · ODbL · dez. 2026     /     INEA · estações de jan. 2019     /     SIRGAS 2000 · UTM 23S", 14, MUTED)])
    return svg_document(1320, 900, items)


def earth_overlay(rows, features, stations, lines):
    root = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = ET.SubElement(root, "Document")
    ET.SubElement(doc, "name").text = "Guanabara · © OpenStreetMap contributors (ODbL) · INEA"
    for key, color in {**COLORS, "walk": "#111111"}.items():
        style = ET.SubElement(doc, "Style", id=key)
        bgr = color[5:7] + color[3:5] + color[1:3]
        for kind, alpha in (("PolyStyle", "88"), ("LineStyle", "ff"), ("IconStyle", "ff")):
            ET.SubElement(ET.SubElement(style, kind), "color").text = alpha + bgr

    def placemark(folder, name, status):
        mark = ET.SubElement(folder, "Placemark")
        ET.SubElement(mark, "name").text = name
        ET.SubElement(mark, "styleUrl").text = "#" + status
        return mark

    def add_coords(element, geom):
        ET.SubElement(element, "coordinates").text = " ".join(f"{x:.7f},{y:.7f}" for x,y in geom.coords)

    for row in rows:
        geom = features.loc[row["osm_id"]].geometry
        mark = placemark(doc, row["number"] + " · " + (row["name"] or row["candidate_name"] or "Sem nome"), row["status"])
        ET.SubElement(mark, "description").text = row["osm_url"]
        group = ET.SubElement(mark, "MultiGeometry")
        add_coords(ET.SubElement(group, "Point"), geom.representative_point())
        for part in get_parts(geom):
            if part.geom_type == "Polygon":
                polygon = ET.SubElement(group, "Polygon")
                for ring in [part.exterior, *part.interiors]:
                    role = "outerBoundaryIs" if ring.equals(part.exterior) else "innerBoundaryIs"
                    add_coords(ET.SubElement(ET.SubElement(polygon, role), "LinearRing"), ring)
    for code, station in stations.iterrows():
        mark = placemark(doc, code + " · " + station.beach_name, "station")
        add_coords(ET.SubElement(mark, "Point"), station.geometry)
    paths = ET.SubElement(placemark(doc, "Rede a pé", "walk"), "MultiGeometry")
    for line in lines[lines.kind == "walk"].geometry:
        add_coords(ET.SubElement(paths, "LineString"), line)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():

    raw = Path("data/raw")
    output = Path("data/derived")
    build(raw, output)
    study = tomllib.loads(Path("config/study.toml").read_text())
    crs = study["study"]["local_metric_crs"]
    layer = json.loads((output / "beach-shoreline-review.geojson").read_text())["features"]
    features = gpd.GeoDataFrame.from_features(layer, crs=4326).fillna({"name": "", "beach_id": ""})
    features.index = [item["id"] for item in layer]
    with Path("config/bay-stations.csv").open(encoding="utf-8") as stream:
        points = export_stations(csv.DictReader(stream))["features"]
    stations = gpd.GeoDataFrame.from_features(points, crs=4326).set_index("campaign_code")
    # The numbered review is a fixed record of the stations on its sheets.
    # Stations added later, such as those located for beach segments, are not
    # part of it.
    listed = {code for _, codes in SHEETS.values() for code in codes.split()}
    if listed - set(stations.index):
        raise ValueError("a review sheet names a station missing from the station table")
    stations = stations[stations.index.isin(listed)]
    lines = context(raw, study)
    projected = features.to_crs(crs)
    sites = stations.to_crs(crs)
    network = lines.to_crs(crs)
    rows = audit(projected, sites, layer, network)
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        names = {row["beach_id"]: row["beach_name"] for row in csv.DictReader(stream)}
    for row in rows:
        row["candidate_name"] = names.get(row["beach_id"], "")
    folder = output / "shore-review"
    folder.mkdir(exist_ok=True)
    with (folder / "review.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    assigned = Counter(code for _, codes in SHEETS.values() for code in codes.split())
    if assigned != Counter(sites.index):
        raise ValueError("assign every mapped station to exactly one sheet")
    for key, (title, codes) in SHEETS.items():
        subset = [row for row in rows if row["sheet"] == key]
        svg = sheet(title, subset, projected, sites.loc[codes.split()], network)
        (folder / f"{key}.svg").write_text(svg, encoding="utf-8")
    with ZipFile(folder / "guanabara.kmz", "w", ZIP_DEFLATED) as archive:
        archive.writestr(ZipInfo("doc.kml"), earth_overlay(rows, features, stations, lines), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    main()
