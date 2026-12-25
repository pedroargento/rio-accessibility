"""Static, source-based figures for the Flamengo field demonstration."""

from html import escape
import math


INK = "#142d34"
MUTED = "#4a6470"
PALETTE = {"within": "#087f78", "outside": "#ced8db", "unresolved": "#b77f37"}
TIME_BANDS = (
    (15, "15 min or less", "#146861"),
    (30, ">15 to 30 min", "#42a89e"),
    (45, ">30 to 45 min", "#99cfc6"),
    (60, ">45 to 60 min", "#cce5e0"),
)
BEYOND_HORIZON = "#9caeb6"
SOURCE = "Sources  IBGE Census 2022 · INEA bathing histories 2023–2025 · © OpenStreetMap contributors"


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


def travel_time_color(route):
    if route["status"] == "beyond_horizon":
        return BEYOND_HORIZON
    minutes = route["minutes"]
    if minutes is None:
        return PALETTE["unresolved"]
    return next(color for ceiling, _, color in TIME_BANDS if minutes <= ceiling)


def map_panel(x, y, width, height, bounds, roads, features, scenario=None, color_for_route=None, clip_id=None):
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

    clip_id = clip_id or f"panel-{x}"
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
            route = props[scenario]
            if color_for_route is None:
                time = route["minutes"]
                status = "unresolved" if route["status"] == "unsnapped" else (
                    "within" if time is not None and time <= 30 else "outside"
                )
                color = PALETTE[status]
            else:
                color = color_for_route(route)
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


def render_travel_time(path, extent, roads, features, entrances, panels, caption):
    items = [
        f"<title>{escape(caption)}</title>",
        label(38, 52, "How long is the walk to a bathing beach?", 35, weight=700),
        label(38, 83, caption, 17, MUTED),
    ]
    for x, (scenario, title, subtitle, flamengo_eligible) in zip((38, 524), panels):
        items.extend([label(x, 135, title, 24, weight=700), label(x, 161, subtitle, 15, MUTED)])
        panel, project = map_panel(
            x, 181, 450, 530, extent, roads, features, scenario, travel_time_color
        )
        items.extend(panel)
        beach_x, beach_y = project(entrances["flamengo"])
        scale_x, scale_y = project((-43.1804, -22.9408))
        scale_end, _ = project((-43.1804 + 0.25 / (111.195 * math.cos(math.radians(22.9408))), -22.9408))
        fill = TIME_BANDS[0][2] if flamengo_eligible else "#ffffff"
        items.extend([
            f'<circle cx="{beach_x:.1f}" cy="{beach_y:.1f}" r="6" fill="{fill}" stroke="{INK}" stroke-width="2"/>',
            label(round(beach_x + 11), round(beach_y - 8), "Flamengo", 14, weight=700),
            label(x + 428, 208, "N", 13, weight=700, anchor="middle"),
            f'<path d="M {x+428},216 l -4,10 l 4,-3 l 4,3 Z" fill="{INK}"/>',
            f'<path d="M {scale_x:.1f},{scale_y:.1f} H {scale_end:.1f}" stroke="{INK}" stroke-width="2"/>',
            label(round(scale_x), round(scale_y - 6), "250 m", 12),
        ])
    items.append(label(38, 752, "Walking time", 16, weight=700))
    legend = [(name, color) for _, name, color in TIME_BANDS] + [
        ("Over 60 min", BEYOND_HORIZON), ("Route unresolved", PALETTE["unresolved"]),
    ]
    for i, (name, color) in enumerate(legend):
        x = 38 + i * 157
        items.extend([
            f'<rect x="{x}" y="766" width="18" height="14" fill="{color}"/>',
            label(x + 26, 779, name, 14),
        ])
    items.extend([
        label(38, 816, "Each colored area is one inhabited 2022 census cell. Praia Vermelha is south of this map.", 14, MUTED),
        label(38, 845, SOURCE, 13, MUTED),
    ])
    path.write_text(svg_document(1012, 869, items), encoding="utf-8")


def render(output, config, result, features, roads, entrances):
    bounds = config["origin_bounds"]
    panel_extent = [bounds[0] - 0.002, bounds[1] - 0.001, bounds[2] + 0.003, bounds[3] + 0.001]
    render_travel_time(
        output / "flamengo-travel-time-map.svg", panel_extent, roads, features, entrances,
        (
            ("baseline", "Before restoration", "2023–2025 baseline · Praia Vermelha qualifies", False),
            ("restoration", "After restoration", "Scenario · Flamengo and Praia Vermelha qualify", True),
        ),
        "Flamengo waterfront pilot · Time to the closest suitable stretch in the model",
    )
    historical = result["historical_comparison"]
    render_travel_time(
        output / "flamengo-historical-travel-time-map.svg", panel_extent, roads, features, entrances,
        (
            ("records_2023", "2023 bathing records", "Praia Vermelha qualifies",
             "flamengo" in historical["records_2023"]["eligible_entrance_ids"]),
            ("records_2024_2025", "2024–2025 bathing records", "Flamengo (FL004) and Praia Vermelha qualify",
             "flamengo" in historical["records_2024_2025"]["eligible_entrance_ids"]),
        ),
        "Flamengo waterfront pilot · Walks modeled with the same streets and 2022 population",
    )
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
        label(35, 460, "All three years were reconciled with the official INEA histories.", 13, MUTED),
    ])
    (output / "flamengo-baseline-chart.svg").write_text(svg_document(855, 480, items), encoding="utf-8")
