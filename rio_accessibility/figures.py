"""Essay figures for the metropolitan results, drawn with the shared style (style.py).

Maps colour inhabited 2022 grid cells (200 m in cities, 1 km elsewhere) by
modelled travel time to the nearest qualifying beach, with cells of the same
band merged so the files stay small. Land comes from the IBGE municipal
boundaries; everything else is water. Every figure is written as SVG with a
title and description, plus a PNG for Substack, in data/derived/figures/.

`uv run python -m rio_accessibility.figures` draws all of them.
"""

import argparse
import json
from pathlib import Path
import tomllib

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import box

from rio_accessibility import style as st

METRIC = "EPSG:31983"
RIO = "3304557"

# Map frames (lon/lat bounds): the bay shore for walking, the metro area for
# driving, the municipality of Rio (with Niterói's shore) for transit.
FRAMES = {
    "walk": (-43.31, -22.99, -42.97, -22.64),
    "drive": (-43.95, -23.10, -42.55, -22.35),
    "transit": (-43.72, -23.09, -43.08, -22.74),
}
UNIT = {"walk": "a pé", "drive": "de carro (sem trânsito)", "transit": "de transporte público, sábado de manhã"}
SHORT = {"walk": "a pé", "drive": "de carro", "transit": "de transporte público"}
POPULATION = {"walk": "moradores dos 22 municípios", "drive": "moradores dos 22 municípios",
              "transit": "moradores do município do Rio"}


class Canvas:
    """Projects metric geometries into an SVG box."""

    def __init__(self, frame, x, y, width):
        lo = gpd.GeoSeries([box(*frame)], crs="EPSG:4326").to_crs(METRIC).total_bounds
        self.minx, self.miny, self.maxx, self.maxy = lo
        self.x, self.y, self.width = x, y, width
        self.scale = width / (self.maxx - self.minx)
        self.height = (self.maxy - self.miny) * self.scale
        self.clip = box(*lo)

    def line_path(self, geometry):
        geometry = geometry.intersection(self.clip).simplify(0.6 / self.scale)
        parts = []
        for line in getattr(geometry, "geoms", [geometry]):
            if line.geom_type != "LineString" or line.is_empty:
                continue
            xy = np.asarray(line.coords)
            px = self.x + (xy[:, 0] - self.minx) * self.scale
            py = self.y + (self.maxy - xy[:, 1]) * self.scale
            parts.append("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in zip(px, py)))
        return "".join(parts)

    def path(self, geometry):
        geometry = geometry.intersection(self.clip)
        if geometry.is_empty:
            return ""
        parts = []
        polygons = getattr(geometry, "geoms", [geometry])
        for polygon in polygons:
            if polygon.geom_type != "Polygon":
                continue
            for ring in [polygon.exterior, *polygon.interiors]:
                xy = np.asarray(ring.coords)
                px = self.x + (xy[:, 0] - self.minx) * self.scale
                py = self.y + (self.maxy - xy[:, 1]) * self.scale
                parts.append("M" + " L".join(f"{a:.1f},{b:.1f}" for a, b in zip(px, py)) + "Z")
        return "".join(parts)


def load_base(raw, sources):
    towns = gpd.read_file(f"zip://{raw / sources['ibge-municipalities-rj']['filename']}").to_crs(METRIC)
    towns["CD_MUN"] = towns["CD_MUN"].astype(str)
    return towns


REFERENCE = {}


def load_reference(derived):
    for name in ("roads", "rail", "green"):
        path = derived / "reference" / f"{name}.parquet"
        if path.exists():
            REFERENCE[name] = gpd.read_parquet(path).geometry.iloc[0]


def basemap(canvas, towns, metro_codes):
    land = shapely.union_all(towns.geometry.values).simplify(0.5 / canvas.scale)
    out = [f'<rect x="{canvas.x}" y="{canvas.y}" width="{canvas.width}" height="{canvas.height:.1f}" fill="{st.WATER}"/>',
           f'<path d="{canvas.path(land)}" fill="{st.LAND}" fill-rule="evenodd"/>']
    if "green" in REFERENCE:
        green = REFERENCE["green"].intersection(land).simplify(1.0 / canvas.scale)
        out.append(f'<path d="{canvas.path(green)}" fill="{st.FOREST}" fill-rule="evenodd"/>')
    return out


def network_lines(canvas):
    """Expressways and rail above the cells: thin, grey, recessive."""
    out = []
    if "roads" in REFERENCE:
        out.append(f'<path d="{canvas.line_path(REFERENCE["roads"])}" fill="none" stroke="{st.ROAD}" '
                   f'stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.85"/>')
    if "rail" in REFERENCE:
        out.append(f'<path d="{canvas.line_path(REFERENCE["rail"])}" fill="none" stroke="{st.RAIL}" '
                   f'stroke-width="1" stroke-dasharray="4 2" stroke-opacity="0.9"/>')
    return out


REFERENCE_LEGEND = [("vias expressas", "line:road"), ("trilhos (trem, metrô, VLT)", "line:rail"),
                    ("matas e florestas", "forest")]


def outlines(canvas, towns, metro_codes):
    metro = towns[towns["CD_MUN"].isin(metro_codes)]
    return [f'<path d="{canvas.path(g.boundary.buffer(1))}" fill="#9a9a9a" stroke="none"/>' for g in metro.geometry]


# Orientation labels (lon, lat, text); drawn only where they fall in the frame.
PLACES = [
    (-43.185, -22.905, "Centro do Rio"), (-43.19, -22.975, "Copacabana"), (-43.205, -22.79, "Ilha do Governador"),
    (-43.255, -22.855, "Maré e Ramos"), (-43.115, -22.905, "Niterói"), (-43.06, -22.83, "São Gonçalo"),
    (-43.11, -22.71, "Magé"), (-43.30, -22.74, "Duque de Caxias"), (-43.105, -22.765, "Paquetá"),
    (-43.36, -23.0, "Barra da Tijuca"), (-43.45, -22.88, "Bangu"), (-43.68, -22.91, "Campo Grande"),
    (-43.45, -22.76, "Nova Iguaçu"), (-42.86, -22.75, "Itaboraí"), (-43.18, -22.51, "Petrópolis"),
]


CROWDED = {"Centro do Rio", "Paquetá", "Maré e Ramos"}


def place_labels(canvas):
    out = []
    metro_scale = canvas.maxx - canvas.minx > 100_000
    for lon, lat, name in PLACES:
        if metro_scale and name in CROWDED:
            continue
        x, y = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs="EPSG:4326").to_crs(METRIC).iloc[0].coords[0]
        px, py = canvas.x + (x - canvas.minx) * canvas.scale, canvas.y + (canvas.maxy - y) * canvas.scale
        if canvas.x + 60 < px < canvas.x + canvas.width - 60 and canvas.y + 24 < py < canvas.y + canvas.height - 10:
            # Halo first, then the text: cairosvg ignores paint-order.
            out.append(st.text(px, py, name, size=13, fill="#ffffff", anchor="middle", weight=600,
                               extra='stroke="#ffffff" stroke-width="4" stroke-linejoin="round"'))
            out.append(st.text(px, py, name, size=13, fill=st.INK, anchor="middle", weight=600))
    return out


def band_layers(canvas, cells, minutes, status):
    """Merge cells by travel-time band; unresolved routes are hatched."""
    frame = cells.assign(minutes=minutes, status=status)
    frame["key"] = [("unresolved" if s in ("unsnapped", "no_path") else st.band(t)[0])
                    for t, s in zip(frame["minutes"], frame["status"])]
    out = []
    order = [label for _, label, _ in st.TIME_BANDS][::-1] + [st.BEYOND[0], "unresolved"]
    colours = {label: colour for _, label, colour in st.TIME_BANDS} | {st.BEYOND[0]: st.BEYOND[1]}
    for key in [st.BEYOND[0]] + order[:-2] + ["unresolved"]:
        subset = frame[frame["key"] == key]
        if subset.empty:
            continue
        merged = shapely.union_all(subset.geometry.values).simplify(0.5 / canvas.scale)
        fill = f"url(#{st.HATCH_ID})" if key == "unresolved" else colours[key]
        out.append(f'<path d="{canvas.path(merged)}" fill="{fill}" fill-rule="evenodd"/>')
    return out


def travel_time_map(mode, cells, before, after, status, towns, metro_codes, numbers, path):
    width, margin = 1000, 40
    title_h, panel_gap, legend_w = 110, 56, 0
    canvas_a = Canvas(FRAMES[mode], margin, title_h + 28, width - 2 * margin)
    canvas_b = Canvas(FRAMES[mode], margin, title_h + 28 + canvas_a.height + panel_gap, width - 2 * margin)
    height = canvas_b.y + canvas_b.height + 176
    body = [st.text(margin, 44, f"Tempo {SHORT[mode]} até a praia própria mais próxima", size=24, weight=700),
            st.text(margin, 72, f"Viagem {UNIT[mode]}; células habitadas da grade do Censo 2022.",
                    size=15, fill=st.MUTED),
            st.text(margin, 94, f"Em cima, a água de hoje; embaixo, a baía inteira própria para banho ({POPULATION[mode]}).",
                    size=15, fill=st.MUTED)]
    for canvas, minutes, label, figure in ((canvas_a, before, st.SCENARIOS["baseline"], numbers[0]),
                                           (canvas_b, after, st.SCENARIOS["restored"], numbers[1])):
        body += basemap(canvas, towns, metro_codes)
        body += band_layers(canvas, cells, minutes, status)
        body += network_lines(canvas)
        body += outlines(canvas, towns, metro_codes)
        body += place_labels(canvas)
        body.append(st.text(canvas.x, canvas.y - 10, label, size=16, weight=700))
        body.append(st.text(canvas.x + canvas.width, canvas.y - 10, figure, size=15, anchor="end"))
        body.append(f'<rect x="{canvas.x}" y="{canvas.y}" width="{canvas.width}" height="{canvas.height:.1f}" '
                    f'fill="none" stroke="#c8c8c8"/>')
    items = [(label, colour) for _, label, colour in st.TIME_BANDS] + [st.BEYOND]
    if mode != "transit":
        items.append((st.UNRESOLVED[0], "hatch"))
    items += [None] * (-len(items) % 3) + REFERENCE_LEGEND
    legend_y = canvas_b.y + canvas_b.height + 26
    for i, item in enumerate(items):
        if item:
            body += st.legend(margin + (i % 3) * 310, legend_y + (i // 3) * 26, [item])
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    description = (f"Dois mapas da região com o tempo {UNIT[mode]} até a praia própria mais próxima, "
                   f"hoje e com a baía despoluída. {numbers[0]}; {numbers[1]}.")
    st.write(st.document(width, int(height), body, f"Tempo {UNIT[mode]} até a praia", description), path)


def saved_map(mode, cells, before, after, towns, metro_codes, numbers, path):
    """Minutes saved each way where both scenarios reach a beach; hatched where either does not."""
    width, margin = 1000, 40
    canvas = Canvas(FRAMES[mode], margin, 138, width - 2 * margin)
    height = canvas.y + canvas.height + 202
    saved = np.where(np.isfinite(before) & np.isfinite(after), before - after, np.nan)
    frame = cells.assign(saved=saved)
    newly = ~np.isfinite(before) & np.isfinite(after)
    frame["key"] = [("newly" if n else "hatch" if not np.isfinite(v) else st.saved_band(v)[0])
                    for v, n in zip(frame["saved"], newly)]
    newly_label = f"passa a ter praia em até {FRAMES_HORIZON[mode]} min"
    colours = ({label: colour for _, label, colour in st.SAVED_BANDS} | {st.NO_GAIN[0]: st.NO_GAIN[1]}
               | {"newly": st.TIME_BANDS[0][2]})
    body = [st.text(margin, 44, f"Minutos economizados {SHORT[mode]} até a praia", size=24, weight=700),
            st.text(margin, 72, "Diferença, em cada sentido, entre hoje e a baía inteira própria para banho (simulação).",
                    size=15, fill=st.MUTED),
            st.text(margin, 94, f"{numbers}.", size=15, fill=st.MUTED)]
    body += basemap(canvas, towns, metro_codes)
    for key in [st.NO_GAIN[0]] + [label for _, label, _ in st.SAVED_BANDS][::-1] + ["newly", "hatch"]:
        subset = frame[frame["key"] == key]
        if subset.empty:
            continue
        merged = shapely.union_all(subset.geometry.values).simplify(0.5 / canvas.scale)
        fill = f"url(#{st.HATCH_ID})" if key == "hatch" else colours[key]
        body.append(f'<path d="{canvas.path(merged)}" fill="{fill}" fill-rule="evenodd"/>')
    body += network_lines(canvas)
    body += outlines(canvas, towns, metro_codes)
    body += place_labels(canvas)
    body.append(f'<rect x="{canvas.x}" y="{canvas.y}" width="{canvas.width}" height="{canvas.height:.1f}" '
                f'fill="none" stroke="#c8c8c8"/>')
    items = [(label, colour) for _, label, colour in st.SAVED_BANDS][::-1] + [st.NO_GAIN] + [
        (newly_label, st.TIME_BANDS[0][2]), (f"sem praia até {FRAMES_HORIZON[mode]} min nos dois cenários", "hatch")]
    items += [None] * (-len(items) % 3) + REFERENCE_LEGEND
    legend_y = canvas.y + canvas.height + 26
    for i, item in enumerate(items):
        if item:
            body += st.legend(margin + (i % 3) * 310, legend_y + (i // 3) * 26, [item])
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, f"Minutos economizados {UNIT[mode]}",
                         f"Mapa dos minutos economizados {UNIT[mode]} com a baía despoluída. {numbers}."), path)


FRAMES_HORIZON = {"walk": 60, "drive": 90, "transit": 90}


def band_shares(minutes, residents):
    """Share of residents per travel-time band, beyond and unresolved last."""
    keys = [st.band(t)[0] for t in minutes]
    total = residents.sum()
    out = []
    for _, label, colour in st.TIME_BANDS:
        out.append((label, colour, residents[np.array(keys) == label].sum() / total))
    out.append((st.BEYOND[0], st.BEYOND[1], residents[np.array(keys) == st.BEYOND[0]].sum() / total))
    return out


def bands_chart(series, path):
    """Stacked bars: share of residents per time band, today and restored, one pair per mode."""
    width, margin, label_w, bar_h = 1000, 40, 250, 26
    rows = [(f"{mode_label} · {st.SCENARIOS[key].split(' (')[0]}", shares) for mode_label, pairs in series
            for key, shares in pairs]
    top = 130
    height = top + len(series) * (2 * (bar_h + 10) + 46) + 120
    body = [st.text(margin, 44, "Quanto da população chega à praia em cada faixa de tempo", size=24, weight=700),
            st.text(margin, 72, "Parcela dos moradores por tempo até a praia própria mais próxima, hoje e com a baía "
                    "despoluída (simulação).", size=15, fill=st.MUTED),
            st.text(margin, 94, "A pé e de carro: 22 municípios. Transporte público: município do Rio.",
                    size=15, fill=st.MUTED)]
    y = top
    plot_x, plot_w = margin + label_w, width - margin - label_w - margin
    for mode_label, pairs in series:
        body.append(st.text(margin, y + 4, mode_label, size=16, weight=700))
        y += 16
        for key, shares in pairs:
            body.append(st.text(margin, y + bar_h - 8, st.SCENARIOS[key].split(" (")[0], size=14))
            x = plot_x
            for label, colour, share in shares:
                w = share * plot_w
                if w > 0.5:
                    body.append(f'<rect x="{x:.1f}" y="{y}" width="{max(w - 2, 0.5):.1f}" height="{bar_h}" '
                                f'fill="{colour}"/>')
                    if share >= 0.06:
                        ink = "#ffffff" if colour in (st.TIME_BANDS[0][2], st.TIME_BANDS[1][2]) else st.INK
                        body.append(st.text(x + w / 2, y + bar_h - 8, f"{st.number(share * 100)}%", size=12,
                                            fill=ink, anchor="middle"))
                x += w
            y += bar_h + 10
        y += 30
    items = [(label, colour) for _, label, colour in st.TIME_BANDS] + [st.BEYOND]
    for i, (label, fill) in enumerate(items):
        body += st.legend(margin + (i % 3) * 310, y + (i // 3) * 26, [(label, fill)])
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, "Moradores por faixa de tempo até a praia",
                         "Barras empilhadas com a parcela dos moradores em cada faixa de tempo, hoje e com a baía "
                         "despoluída, a pé, de carro e de transporte público."), path)


def small_bars(panels, title, subtitle, path):
    """Small multiples of horizontal bars, one measure per panel, each with its own scale."""
    width, margin, label_w, bar_h, gap = 1000, 40, 250, 18, 8
    names = list(panels[0][2].keys())
    panel_h = 34 + len(names) * (bar_h + gap)
    height = 120 + len(panels) * (panel_h + 30) + 40
    body = [st.text(margin, 44, title, size=24, weight=700), st.text(margin, 72, subtitle, size=15, fill=st.MUTED)]
    y = 110
    plot_x, plot_w = margin + label_w, width - margin - label_w - 150
    for heading, fmt, values in panels:
        body.append(st.text(margin, y + 16, heading, size=16, weight=700))
        y += 30
        top = max(v for v in values.values() if v is not None) or 1
        for name in names:
            v = values.get(name)
            body.append(st.text(plot_x - 10, y + bar_h - 4, name, size=13, anchor="end"))
            if v is None:
                body.append(st.text(plot_x, y + bar_h - 4, "sem dado (fora do Rio)", size=12, fill=st.MUTED))
            else:
                w = max(v / top * plot_w, 1)
                body.append(f'<rect x="{plot_x}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="3" '
                            f'fill="{st.TIME_BANDS[1][2]}"/>')
                body.append(st.text(plot_x + w + 8, y + bar_h - 4, fmt(v), size=13))
            y += bar_h + gap
        y += 30
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, title, subtitle), path)


def range_chart(rows, path):
    """For each mode, the gain with the Piscinão counted (lower) and the headline (upper)."""
    width, margin, label_w = 1000, 40, 270
    height = 140 + len(rows) * 92 + 60
    body = [st.text(margin, 44, "O ganho depende de quanto o Piscinão de Ramos substitui uma praia", size=24, weight=700),
            st.text(margin, 72, "Faixa entre o ganho contando o Piscinão como opção de banho atual e o ganho sem ele "
                    "(resultado principal).", size=15, fill=st.MUTED),
            st.text(margin, 94, "Cada linha tem a sua própria escala.", size=15, fill=st.MUTED)]
    y = 140
    plot_x, plot_w = margin + label_w, width - margin - label_w - 40
    for heading, unit, low, high, fmt in rows:
        body.append(st.text(margin, y + 14, heading, size=16, weight=700))
        body.append(st.text(margin, y + 36, unit, size=13, fill=st.MUTED))
        top = high * 1.05 if high else 1
        x_low, x_high = plot_x + low / top * plot_w, plot_x + high / top * plot_w
        body.append(f'<line x1="{plot_x}" y1="{y + 20}" x2="{plot_x + plot_w}" y2="{y + 20}" stroke="{st.GRID}" '
                    f'stroke-width="2"/>')
        body.append(f'<rect x="{x_low:.1f}" y="{y + 12}" width="{max(x_high - x_low, 2):.1f}" height="16" rx="4" '
                    f'fill="{st.TIME_BANDS[2][2]}"/>')
        for x in (x_low, x_high):
            body.append(f'<circle cx="{x:.1f}" cy="{y + 20}" r="6" fill="{st.TIME_BANDS[0][2]}" stroke="#ffffff" '
                        f'stroke-width="2"/>')
        body.append(st.text(plot_x, y + 52, f"de {fmt(low)} (com o Piscinão) a {fmt(high)} (sem o Piscinão)",
                            size=13))
        y += 92
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, "Faixa do ganho com e sem o Piscinão de Ramos",
                         "; ".join(f"{h}: de {fmt(lo)} a {fmt(hi)}" for h, _, lo, hi, fmt in rows)), path)


def catchment_map(cells, beach_before, beach_after, towns, metro_codes, path, top=6):
    """Each cell coloured by the beach group of its nearest qualifying beach by car, today and restored.

    One patch per beach, separated by white borders; colour is the beach's group
    (there are too many beaches for one colour each), and the largest
    catchments are named directly.
    """
    import csv
    groups = st.beach_groups()
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        names = {r["beach_id"]: r["beach_name"] for r in csv.DictReader(stream)}
    sand = gpd.read_parquet(Path("data/derived/beach-sand.parquet")).to_crs(METRIC).set_index("beach_id")
    width, margin, title_h, panel_gap = 1000, 40, 110, 56
    canvas_a = Canvas(FRAMES["drive"], margin, title_h + 28, width - 2 * margin)
    canvas_b = Canvas(FRAMES["drive"], margin, canvas_a.y + canvas_a.height + panel_gap, width - 2 * margin)
    height = canvas_b.y + canvas_b.height + 194
    body = [st.text(margin, 44, "Qual é a praia própria mais próxima, de carro", size=24, weight=700),
            st.text(margin, 72, "Cada mancha reúne os moradores cuja praia própria mais próxima é a mesma; "
                    "a cor indica o grupo de praias.", size=15, fill=st.MUTED),
            st.text(margin, 94, "Em cima, a água de hoje; embaixo, a baía inteira própria para banho (simulação).",
                    size=15, fill=st.MUTED)]
    present = set()
    for canvas, beaches, label in ((canvas_a, beach_before, st.SCENARIOS["baseline"]),
                                   (canvas_b, beach_after, st.SCENARIOS["restored"])):
        frame = cells.assign(beach=beaches.values)
        served = frame[frame["beach"] != ""]
        body += basemap(canvas, towns, metro_codes)
        nobeach = frame[frame["beach"] == ""]
        if not nobeach.empty:
            body.append(f'<path d="{canvas.path(shapely.union_all(nobeach.geometry.values).simplify(0.5 / canvas.scale))}" '
                        f'fill="{st.BEYOND[1]}" fill-rule="evenodd"/>')
        totals = served.groupby("beach")["residents"].sum().sort_values(ascending=False)
        shapes = {}
        for beach, subset in served.groupby("beach"):
            shapes[beach] = shapely.union_all(subset.geometry.values).simplify(0.5 / canvas.scale)
            group = groups.get(beach, "oceanicas")
            present.add(group)
            body.append(f'<path d="{canvas.path(shapes[beach])}" fill="{st.GROUP_LABELS[group][1]}" '
                        f'fill-rule="evenodd"/>')
        # Catchment edges: close the gaps between scattered cells so each beach
        # reads as one area, then draw only the outline in white.
        for beach, shape in shapes.items():
            closed = shape.buffer(600).buffer(-600).simplify(1.5 / canvas.scale)
            body.append(f'<path d="{canvas.path(closed)}" fill="none" stroke="#ffffff" stroke-width="1.8" '
                        f'stroke-linejoin="round"/>')
        body += network_lines(canvas)
        body += outlines(canvas, towns, metro_codes)
        # Beaches that serve someone: a dark dot on the sand.
        for beach in totals.index:
            if beach in sand.index:
                x, y = sand.loc[[beach]].geometry.iloc[0].representative_point().coords[0]
                px, py = canvas.x + (x - canvas.minx) * canvas.scale, canvas.y + (canvas.maxy - y) * canvas.scale
                body.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="{st.INK}" stroke="#ffffff" '
                            f'stroke-width="1.2"/>')
        # Direct labels on the largest catchments, at a point inside each patch.
        boxes = []
        for beach in totals.index[:top]:
            shape = shapes[beach].intersection(canvas.clip)
            if shape.is_empty:
                continue
            largest = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
            x, y = largest.representative_point().coords[0]
            px, py = canvas.x + (x - canvas.minx) * canvas.scale, canvas.y + (canvas.maxy - y) * canvas.scale
            text = f"{names.get(beach, beach)} · {st.number(totals[beach] / 1e6, 1)} milhão" if totals[beach] < 1.95e6 and totals[beach] >= 0.95e6 else (f"{names.get(beach, beach)} · {st.number(totals[beach] / 1e6, 1)} milhões" if totals[beach] >= 1.95e6 else f"{names.get(beach, beach)} · {st.number(round(totals[beach], -3) / 1e3)} mil")
            half = len(text) * 4.1  # half the label width at 13 px bold
            px = min(max(px, canvas.x + half + 6), canvas.x + canvas.width - half - 6)
            box_ = (px - half - 4, py - 15, px + half + 4, py + 5)
            if any(box_[0] < b[2] and b[0] < box_[2] and box_[1] < b[3] and b[1] < box_[3] for b in boxes):
                continue
            boxes.append(box_)
            body.append(st.text(px, py, text, size=13, fill="#ffffff", anchor="middle", weight=700,
                                extra='stroke="#ffffff" stroke-width="4" stroke-linejoin="round"'))
            body.append(st.text(px, py, text, size=13, fill=st.INK, anchor="middle", weight=700))
        body.append(st.text(canvas.x, canvas.y - 10, label, size=16, weight=700))
        body.append(st.text(canvas.x + canvas.width, canvas.y - 10,
                            f"{len(totals)} praias atendem a região", size=15, anchor="end"))
        body.append(f'<rect x="{canvas.x}" y="{canvas.y}" width="{canvas.width}" height="{canvas.height:.1f}" '
                    f'fill="none" stroke="#c8c8c8"/>')
    items = [st.GROUP_LABELS[g] for g in st.GROUP_LABELS if g in present]
    items += [(f"nenhuma praia em até {FRAMES_HORIZON['drive']} min", st.BEYOND[1])]
    items += [None] * (-len(items) % 3) + REFERENCE_LEGEND
    legend_y = canvas_b.y + canvas_b.height + 26
    for i, item in enumerate(items):
        if item:
            body += st.legend(margin + (i % 3) * 310, legend_y + (i // 3) * 26, [item])
    body.append(st.text(margin, height - 52, "Os pontos marcam as praias; cada rótulo fica sobre a área que a praia atende "
                        "e traz quantos moradores a têm como a mais próxima.", size=12, fill=st.MUTED))
    body.append(st.text(margin, height - 34, "Moradores próximos de uma praia não necessariamente iriam a ela: o mapa "
                        "mostra alcance, não escolha.", size=12, fill=st.MUTED))
    body.append(st.text(margin, height - 16, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, "Praia própria mais próxima, de carro",
                         f"Dois mapas com a área atendida por cada praia própria mais próxima, de carro. Hoje, "
                         f"{beach_before[beach_before != ''].nunique()} praias atendem a região; com a baía despoluída, "
                         f"{beach_after[beach_after != ''].nunique()}."), path)


# Section 1: Flamengo, Botafogo and Urca, from the metropolitan walking run.
SECTION1_FRAME = (-43.200, -22.975, -43.155, -22.915)
SECTION1_SCENARIOS = (("minutes_baseline", "beach_baseline", "Registros 2023–2025"),
                      ("minutes_recent", "beach_recent", "Registros 2024–2025"),
                      ("minutes_restored", "beach_restored", "Baía despoluída (simulação)"))
# One colour per beach here (few beaches); identity is also carried by labels.
SECTION1_BEACHES = {"copacabana": "#257de0", "leme": "#257de0", "flamengo": "#f47230", "botafogo": "#00b894",
                    "praia-vermelha-urca": "#f2a600", "urca": "#f2a600"}
SECTION1_PLACES = [(-43.176, -22.932, "Flamengo"), (-43.186, -22.946, "Laranjeiras"), (-43.182, -22.952, "Botafogo"),
                   (-43.163, -22.951, "Urca"), (-43.177, -22.925, "Catete"), (-43.198, -22.957, "Humaitá")]


def triptych(cells, title, subtitle, draw, legend_items, path, description, note=None, places=True):
    width, margin, gap = 1000, 40, 16
    panel_w = (width - 2 * margin - 2 * gap) / 3
    canvases = [Canvas(SECTION1_FRAME, margin + i * (panel_w + gap), 150, panel_w) for i in range(3)]
    height = canvases[0].y + canvases[0].height + 150 + (18 if note else 0)
    body = [st.text(margin, 44, title, size=24, weight=700), st.text(margin, 72, subtitle[0], size=15, fill=st.MUTED),
            st.text(margin, 94, subtitle[1], size=15, fill=st.MUTED)]
    for canvas, scenario in zip(canvases, SECTION1_SCENARIOS):
        body += basemap(canvas, TOWNS, set())
        body += draw(canvas, scenario)
        body += network_lines(canvas)
        for lon, lat, name in (SECTION1_PLACES if places else []):
            x, y = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs="EPSG:4326").to_crs(METRIC).iloc[0].coords[0]
            px, py = canvas.x + (x - canvas.minx) * canvas.scale, canvas.y + (canvas.maxy - y) * canvas.scale
            body.append(st.text(px, py, name, size=11, fill="#ffffff", anchor="middle", weight=600,
                                extra='stroke="#ffffff" stroke-width="3.5" stroke-linejoin="round"'))
            body.append(st.text(px, py, name, size=11, fill=st.INK, anchor="middle", weight=600))
        body.append(st.text(canvas.x, canvas.y - 10, scenario[2], size=14, weight=700))
        body.append(f'<rect x="{canvas.x:.1f}" y="{canvas.y}" width="{canvas.width:.1f}" height="{canvas.height:.1f}" '
                    f'fill="none" stroke="#c8c8c8"/>')
    legend_y = canvases[0].y + canvases[0].height + 26
    for i, item in enumerate(legend_items):
        if item:
            body += st.legend(margin + (i % 3) * 310, legend_y + (i // 3) * 24, [item])
    if note:
        body.append(st.text(margin, height - 34, note, size=12, fill=st.MUTED))
    body.append(st.text(margin, height - 16, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, title, description), path)


def section1(walk, out):
    import csv
    frame = gpd.GeoSeries([box(*SECTION1_FRAME)], crs="EPSG:4326").to_crs(METRIC).iloc[0]
    window = walk[walk.centroid.within(frame)]
    residents = int(window["residents"].sum())
    with Path("config/beaches.csv").open(encoding="utf-8") as stream:
        names = {r["beach_id"]: r["beach_name"] for r in csv.DictReader(stream)}

    def within30(column):
        return int(window.loc[window[column] <= 30, "residents"].sum())

    def time_panel(canvas, scenario):
        return band_layers(canvas, window, window[scenario[0]], window["status"])

    items = [(label, colour) for _, label, colour in st.TIME_BANDS] + [st.BEYOND, (st.UNRESOLVED[0], "hatch")]
    items += [None] * (-len(items) % 3) + REFERENCE_LEGEND
    counts = [within30(c) for c, _, _ in SECTION1_SCENARIOS]
    triptych(window, "Flamengo e Botafogo: o tempo a pé até a praia própria",
             ("A água de Flamengo melhorou a partir de 2024; a de Botafogo, não.",
              f"Moradores a até 30 min: {st.number(counts[0])} → {st.number(counts[1])} → {st.number(counts[2])} "
              f"(de {st.number(residents)} no recorte)."),
             time_panel, items, out / "secao1-tempo-a-pe.svg",
             f"Três mapas de Flamengo, Botafogo e Urca com o tempo a pé até a praia própria mais próxima: com os "
             f"registros de 2023–2025, de 2024–2025 e com a baía despoluída. Moradores a até 30 minutos: "
             f"{counts[0]}, {counts[1]} e {counts[2]}.")

    def beach_panel(canvas, scenario):
        column = scenario[1]
        body, shapes = [], {}
        nobeach = window[window[column] == ""]
        if not nobeach.empty:
            body.append(f'<path d="{canvas.path(shapely.union_all(nobeach.geometry.values))}" fill="{st.BEYOND[1]}" '
                        f'fill-rule="evenodd"/>')
        totals = window[window[column] != ""].groupby(column)["residents"].sum().sort_values(ascending=False)
        for beach in totals.index:
            shapes[beach] = shapely.union_all(window.loc[window[column] == beach].geometry.values)
            body.append(f'<path d="{canvas.path(shapes[beach])}" fill="{SECTION1_BEACHES.get(beach, st.MUTED)}" '
                        f'fill-rule="evenodd" stroke="#ffffff" stroke-width="1.2"/>')
        for beach in totals.index:
            if totals[beach] < 8000:
                continue
            shape = shapes[beach].intersection(canvas.clip)
            largest = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
            x, y = largest.representative_point().coords[0]
            px, py = canvas.x + (x - canvas.minx) * canvas.scale, canvas.y + (canvas.maxy - y) * canvas.scale
            for line, dy in ((names.get(beach, beach), 0), (f"{st.number(round(totals[beach], -3) / 1e3)} mil", 14)):
                body.append(st.text(px, py + dy, line, size=12, fill="#ffffff", anchor="middle", weight=700,
                                    extra='stroke="#ffffff" stroke-width="3.5" stroke-linejoin="round"'))
                body.append(st.text(px, py + dy, line, size=12, fill=st.INK, anchor="middle", weight=700))
        return body

    beach_items = [("Copacabana e Leme", "#257de0"), ("Flamengo", "#f47230"), ("Botafogo", "#00b894"),
                   ("Praia Vermelha e Urca", "#f2a600"), ("nenhuma praia em até 60 min", st.BEYOND[1])]
    beach_items += [None] * (-len(beach_items) % 3) + REFERENCE_LEGEND
    triptych(window, "Flamengo e Botafogo: qual é a praia própria mais próxima a pé",
             ("Cada mancha reúne os moradores que têm a mesma praia como a mais próxima.",
              "2023–2025: Copacabana e Praia Vermelha; 2024–2025: Flamengo; baía despoluída: Flamengo e Botafogo."),
             beach_panel, beach_items, out / "secao1-praia-mais-proxima.svg",
             "Três mapas de Flamengo, Botafogo e Urca com a praia própria mais próxima a pé de cada morador, com os "
             "registros de 2023–2025, de 2024–2025 e com a baía despoluída.",
             note="O mapa mostra alcance, não escolha: moradores podem preferir outra praia.", places=False)

    series = [("Recorte Flamengo–Botafogo", [(label, band_shares(window[c].values, window["residents"].values))
                                             for c, _, label in SECTION1_SCENARIOS])]
    bands_chart_labels(series, out / "secao1-faixas.svg", residents)


def bands_chart_labels(series, path, residents):
    """Section 1 variant of bands_chart with free-text row labels."""
    width, margin, label_w, bar_h = 1000, 40, 250, 26
    top = 130
    height = top + sum(len(rows) for _, rows in series) * (bar_h + 10) + 46 * len(series) + 120
    body = [st.text(margin, 44, "Flamengo e Botafogo: moradores por faixa de tempo a pé", size=24, weight=700),
            st.text(margin, 72, "Parcela dos moradores do recorte por tempo até a praia própria mais próxima.",
                    size=15, fill=st.MUTED),
            st.text(margin, 94, f"{st.number(residents)} moradores em células da grade do Censo 2022.",
                    size=15, fill=st.MUTED)]
    y = top
    plot_x, plot_w = margin + label_w, width - margin - label_w - margin
    for heading, rows in series:
        body.append(st.text(margin, y + 4, heading, size=16, weight=700))
        y += 16
        for label, shares in rows:
            body.append(st.text(margin, y + bar_h - 8, label, size=14))
            x = plot_x
            for band_label, colour, share in shares:
                w = share * plot_w
                if w > 0.5:
                    body.append(f'<rect x="{x:.1f}" y="{y}" width="{max(w - 2, 0.5):.1f}" height="{bar_h}" '
                                f'fill="{colour}"/>')
                    if share >= 0.06:
                        ink = "#ffffff" if colour in (st.TIME_BANDS[0][2], st.TIME_BANDS[1][2]) else st.INK
                        body.append(st.text(x + w / 2, y + bar_h - 8, f"{st.number(share * 100)}%", size=12,
                                            fill=ink, anchor="middle"))
                x += w
            y += bar_h + 10
        y += 30
    items = [(label, colour) for _, label, colour in st.TIME_BANDS] + [st.BEYOND]
    for i, item in enumerate(items):
        body += st.legend(margin + (i % 3) * 310, y + (i // 3) * 26, [item])
    body.append(st.text(margin, height - 18, st.SOURCE, size=12, fill=st.MUTED))
    st.write(st.document(width, int(height), body, "Flamengo e Botafogo: moradores por faixa de tempo a pé",
                         "Barras empilhadas com a parcela dos moradores do recorte em cada faixa de tempo a pé, com os "
                         "registros de 2023–2025, de 2024–2025 e com a baía despoluída."), path)


TOWNS = None


def run(raw, derived):
    import csv
    sources = {s["id"]: s for s in tomllib.loads(Path("config/sources.toml").read_text())["source"]}
    with Path("config/municipalities.csv").open(encoding="utf-8") as stream:
        metro_codes = {row["municipality_ibge"] for row in csv.DictReader(stream)}
    global TOWNS
    towns = TOWNS = load_base(raw, sources)
    cells = gpd.read_parquet(derived / "population-cells.parquet").to_crs(METRIC)
    load_reference(derived)
    out = derived / "figures"
    load = lambda name: json.loads((derived / name).read_text())
    walk_r, drive_r, transit_r = load("metro-walk.json"), load("metro-drive.json"), load("metro-transit.json")
    t_central = transit_r["scenarios"]["central"]

    walk = cells[["cell_id", "geometry"]].merge(pd.read_parquet(derived / "metro-walk-cells.parquet"), on="cell_id")
    drive = cells[["cell_id", "geometry"]].merge(pd.read_parquet(derived / "metro-drive-cells.parquet"), on="cell_id")
    transit = cells[["cell_id", "geometry"]].merge(pd.read_parquet(derived / "metro-transit-cells.parquet"),
                                                   on="cell_id")
    transit_before, transit_after = transit["minutes_baseline_central"], transit["minutes_restored_central"]

    w30 = walk_r["headline"]["within"]["30"]
    travel_time_map("walk", walk, walk["minutes_baseline"], walk["minutes_restored"], walk["status"], towns,
                    metro_codes, (f"{st.number(w30['baseline'])} moradores a até 30 min",
                                  f"{st.number(w30['restored'])} moradores a até 30 min"), out / "mapa-tempo-a-pe.svg")
    d45 = drive_r["headline_free_flow"]["within"]["45"]
    travel_time_map("drive", drive, drive["minutes_baseline"], drive["minutes_restored"], drive["status"], towns,
                    metro_codes, (f"{st.number(d45['baseline'])} moradores a até 45 min",
                                  f"{st.number(d45['restored'])} moradores a até 45 min"), out / "mapa-tempo-carro.svg")
    t45 = t_central["within"]["45"]
    travel_time_map("transit", transit, transit_before, transit_after, pd.Series("timed", index=transit.index), towns,
                    metro_codes, (f"{st.number(t45['baseline'])} moradores a até 45 min",
                                  f"{st.number(t45['restored'])} moradores a até 45 min"),
                    out / "mapa-tempo-transporte.svg")

    ds = drive_r["headline_free_flow"]["minutes_saved"]
    saved_map("drive", drive, drive["minutes_baseline"].values, drive["minutes_restored"].values, towns, metro_codes,
              f"Mediana de {st.number(ds['median_minutes_saved'], 1)} min; fora do Rio, "
              f"{st.number(drive_r['by_region']['metro_excluding_rio']['median_minutes_saved'], 1)} min",
              out / "mapa-minutos-carro.svg")
    ts = t_central["minutes_saved"]
    saved_map("transit", transit, transit_before.values, transit_after.values, towns, metro_codes,
              f"Mediana de {st.number(ts['median_minutes_saved'], 1)} min entre quem chega a uma praia em até 90 min "
              f"nos dois cenários", out / "mapa-minutos-transporte.svg")

    section1(walk, out)
    catchment_map(drive, drive["beach_baseline"], drive["beach_restored"], towns, metro_codes,
                  out / "mapa-praia-mais-proxima.svg")

    bands_chart([
        ("A pé", [("baseline", band_shares(walk["minutes_baseline"].values, walk["residents"].values)),
                  ("restored", band_shares(walk["minutes_restored"].values, walk["residents"].values))]),
        ("De carro", [("baseline", band_shares(drive["minutes_baseline"].values, drive["residents"].values)),
                      ("restored", band_shares(drive["minutes_restored"].values, drive["residents"].values))]),
        ("Transporte público (Rio)", [("baseline", band_shares(transit_before.values, transit["residents"].values)),
                                      ("restored", band_shares(transit_after.values, transit["residents"].values))]),
    ], out / "faixas-de-tempo.svg")

    units = list(st.CASE_LABELS)
    walk_units, drive_units = walk_r["newly_within_primary_by_case_unit"], drive_r["by_case_unit"]
    transit_units = t_central["by_case_unit"]
    small_bars([
        ("A pé: moradores que passam a ter praia a até 30 min", lambda v: f"{st.number(v)}%",
         {st.CASE_LABELS[u]: 100 * walk_units[u]["newly_within_primary"] / walk_units[u]["residents"] for u in units}),
        ("De carro: minutos economizados (mediana, cada sentido)", lambda v: f"{st.number(v, 1)} min",
         {st.CASE_LABELS[u]: drive_units[u]["median_minutes_saved"] for u in units}),
        ("Transporte público: moradores que passam a ter praia a até 45 min", lambda v: f"{st.number(v)}%",
         {st.CASE_LABELS[u]: (100 * transit_units[u]["newly_within_primary"] / transit_units[u]["residents"]
                              if u in transit_units else None) for u in units}),
    ], "O que muda em cada lugar", "Resultado principal em cada área do ensaio, com a baía despoluída (simulação).",
        out / "casos.svg")

    basin_w, basin_d = walk_r["artificial_basins_available_today"], drive_r["artificial_basins_available_today"]
    basin_t = t_central["artificial_basins_available_today"]
    range_chart([
        ("A pé", "novos moradores a até 30 min", basin_w["newly_within_primary"],
         walk_r["headline"]["newly_within_primary"], st.number),
        ("De carro", "minutos economizados (média, cada sentido)", basin_d["minutes_saved"]["mean_minutes_saved"],
         drive_r["headline_free_flow"]["minutes_saved"]["mean_minutes_saved"], lambda v: f"{st.number(v, 1)} min"),
        ("Transporte público (Rio)", "novos moradores a até 45 min", basin_t["newly_within_primary"],
         t_central["newly_within_primary"], st.number),
    ], out / "faixa-piscinao.svg")
    return sorted(p.name for p in out.glob("*.svg"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--derived", type=Path, default=Path("data/derived"))
    args = parser.parse_args()
    print(run(args.raw, args.derived))
