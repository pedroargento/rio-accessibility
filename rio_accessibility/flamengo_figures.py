"""Static, source-based figures for the Flamengo field demonstration."""

from html import escape
import math


INK = "#142d34"
MUTED = "#4a6470"
PALETTE = {"within": "#087f78", "outside": "#ced8db", "unresolved": "#b77f37"}
SOURCE = "Sources  IBGE Census 2022 · INEA bathing histories / Relevos · © OpenStreetMap contributors"


def label(x, y, value, size=16, fill=INK, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{escape(str(value))}</text>'
    )


def svg_document(width, height, contents):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="DejaVu Sans, sans-serif">'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
        + "".join(contents) + "</svg>\n"
    )


def map_panel(x, y, width, height, bounds, roads, features, scenario=None):
    west, south, east, north = bounds
    cos_lat = math.cos(math.radians((south + north) / 2))
    scale = min(width / ((east - west) * cos_lat), height / (north - south))
    pad_x = (width - (east - west) * cos_lat * scale) / 2
    pad_y = (height - (north - south) * scale) / 2

    def project(point):
        lon, lat = point
        return (x + pad_x + (lon - west) * cos_lat * scale, y + pad_y + (north - lat) * scale)

    def line(coords):
        return " ".join(f"{px:.1f},{py:.1f}" for px, py in map(project, coords))

    clip_id = f"panel-{x}"
    panel = [
        f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{width}" height="{height}"/></clipPath>',
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="#f5f8f7"/>',
        f'<g clip-path="url(#{clip_id})">',
    ]
    for feature in features:
        props = feature["properties"]
        color = "#beced2"
        opacity = 0.55
        if scenario:
            time = props[scenario]["minutes"]
            status = "unresolved" if props[scenario]["status"] == "unsnapped" else (
                "within" if time is not None and time <= 30 else "outside"
            )
            color = PALETTE[status]
            opacity = 0.9
        rings = feature["geometry"]["coordinates"]
        path = " ".join("M " + line(ring) + " Z" for ring in rings)
        panel.append(
            f'<path d="{path}" fill="{color}" fill-opacity="{opacity}" fill-rule="evenodd" '
            'stroke="#ffffff" stroke-width="0.8"/>'
        )
    for coords in roads.values():
        if any(west - 0.004 <= lon <= east + 0.004 and south - 0.004 <= lat <= north + 0.004
               for lon, lat in coords):
            panel.append(
                f'<polyline points="{line(coords)}" fill="none" stroke="#5f777e" '
                'stroke-width="0.75" stroke-opacity="0.42"/>'
            )
    panel.append("</g>")
    panel.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="none" stroke="#ccd9d7"/>')
    return panel, project


def render(output, config, result, features, roads, entrances):
    bounds = config["origin_bounds"]
    panel_extent = [bounds[0] - 0.002, bounds[1] - 0.001, bounds[2] + 0.003, bounds[3] + 0.001]
    coverage = next(row for row in result["coverage"] if row["threshold_minutes"] == 30)
    items = [
        label(35, 51, "A shorter walk to a bathing beach?", 36, weight=700),
        label(35, 83, "Flamengo waterfront demonstration  ·  Two destinations  ·  30-minute walk", 17, MUTED),
    ]
    for x, name, key in ((35, "2023–2025 baseline", "baseline"), (434, "Bay restoration scenario", "restoration")):
        items.append(label(x, 131, name, 21, weight=700))
        items.append(label(x, 157, f'{coverage[key + "_residents"]:,.0f} of {result["total_residents"]:,.0f} residents mapped within reach', 15, MUTED))
        panel, project = map_panel(x, 174, 369, 492, panel_extent, roads, features, key)
        items.extend(panel)
        px, py = project(entrances["flamengo"])
        fill = PALETTE["within"] if key == "restoration" else "#ffffff"
        items.extend([
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6.5" fill="{fill}" stroke="{INK}" stroke-width="2"/>',
            label(round(px + 10), round(py - 9), "Flamengo", 13, weight=700),
        ])
    items.extend([label(833, 131, "Where the two beaches are", 20, weight=700),
                  label(833, 157, "Praia Vermelha remains eligible in both scenarios", 13, MUTED)])
    context, project = map_panel(833, 174, 362, 492, config["context_bounds"], roads, features)
    items.extend(context)
    west, south, east, north = bounds
    x1, y1 = project((west, north))
    x2, y2 = project((east, south))
    items.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2-x1:.1f}" height="{y2-y1:.1f}" fill="none" stroke="{INK}" stroke-dasharray="5 3"/>')
    for key, name in (("flamengo", "Flamengo"), ("vermelha", "Praia Vermelha")):
        px, py = project(entrances[key])
        items.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="{INK}" stroke="white" stroke-width="1.5"/>')
        items.append(label(round(px - 9), round(py - 10), name, 13, weight=700, anchor="end"))
    px, py = project((-43.169, -22.938))
    items.append(label(round(px), round(py), "Bay", 14, MUTED))
    items.extend([label(1167, 201, "N", 14, weight=700),
                  '<path d="M 1172,208 L 1167,221 L 1172,217 L 1177,221 Z" fill="#142d34"/>'])
    sx, sy = project((-43.182, -22.957))
    ex, _ = project((-43.182 + 0.5 / (111.195 * math.cos(math.radians(22.94))), -22.957))
    items.extend([f'<path d="M {sx:.1f},{sy:.1f} H {ex:.1f}" stroke="{INK}" stroke-width="2"/>',
                  label(round(sx), round(sy - 6), "500 m", 12)])
    for x, key, description in ((35, "within", "Within 30 minutes"), (258, "outside", "Outside 30 minutes"),
                                (490, "unresolved", "Route unresolved")):
        items.extend([f'<rect x="{x}" y="696" width="18" height="14" fill="{PALETTE[key]}"/>',
                      label(x + 27, 708, description, 15)])
    items.extend([label(35, 753, "Shading represents inhabited census cells. Streets follow the pinned OSM extract.", 14, MUTED),
                  label(35, 782, SOURCE, 13, MUTED)])
    (output / "flamengo-access-map.svg").write_text(svg_document(1230, 806, items), encoding="utf-8")

    items = [label(35, 51, "The baseline period changes the answer", 33, weight=700),
             label(35, 83, "Share of classified campaigns rated suitable for bathing", 17, MUTED)]
    chart_x, chart_top, chart_width, chart_height = 112, 117, 625, 242
    for pct in (0, 20, 40, 60, 80, 100):
        y = chart_top + chart_height * (1 - pct / 100)
        items.extend([
            f'<path d="M {chart_x},{y} H {chart_x + chart_width}" stroke="#d4e0df"/>',
            label(chart_x - 13, round(y + 5), f"{pct}%", 13, MUTED, anchor="end"),
        ])
    for year_index, year in enumerate(("2023", "2024", "2025")):
        center = 210 + 202 * year_index
        for offset, station, color in ((-49, "FL004", "#bd643a"), (5, "VR000", "#087f78")):
            share = result["station_years"][station][year]["suitable_fraction"]
            height = chart_height * share
            x, y = center + offset, chart_top + chart_height - height
            items.extend([
                f'<rect x="{x}" y="{y:.1f}" width="44" height="{height:.1f}" fill="{color}"/>',
                label(x + 22, round(y - 7), f"{share:.1%}", 13, weight=700, anchor="middle"),
            ])
        items.append(label(center, 383, year, 16, weight=700, anchor="middle"))
    y = chart_top + chart_height * 0.2
    items.extend([
        f'<path d="M {chart_x},{y} H {chart_x + chart_width}" stroke="{INK}" stroke-dasharray="5 5"/>',
        label(745, round(y + 5), "80% rule", 14, weight=700),
        '<rect x="112" y="407" width="15" height="13" fill="#bd643a"/>',
        label(135, 419, "Flamengo · FL004", 15),
        '<rect x="332" y="407" width="15" height="13" fill="#087f78"/>',
        label(355, 419, "Praia Vermelha · VR000", 15),
        label(35, 460, "2023 uses a secondary transcription. The 2024 and 2025 totals were reconciled with INEA PDFs.", 13, MUTED),
    ])
    (output / "flamengo-baseline-chart.svg").write_text(svg_document(855, 480, items), encoding="utf-8")
