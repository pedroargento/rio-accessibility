"""Shared figure style for the essay: colours, Portuguese labels, number format, SVG and PNG.

Colour roles (validated with the dataviz palette checks on 2026-12-26):

- Travel-time bands are an ordinal teal ramp, one hue, darkest for the
  shortest time; the lightest step clears 2:1 on white.
- "Over 60 minutes / no beach within reach" is a light neutral, separable
  from the lightest band (normal-vision ΔE 18.5, protan 14.8).
- "Route unresolved" is a neutral grey hatch over the "beyond" grey: it
  recedes like "no beach", and the texture, not colour, tells them apart.
- Beach groups use the categorical slots in fixed order. Six groups cannot
  all pass the all-pairs checks a map needs, so every catchment carries a
  direct label, and the pairs that fail all-pairs (Paquetá or Niterói/São
  Gonçalo against Zona Sul) never touch on land.

Every figure states its source, unit, period, baseline years and mode
(docs/figures.md).
"""

import csv
from html import escape
from pathlib import Path

INK = "#191919"
MUTED = "#666666"
GRID = "#e4e4e4"
SURFACE = "#ffffff"
LAND = "#f4f4f2"
WATER = "#dfe9ee"
FOREST = "#e3eadc"  # recessive land tone for forest and woodland
ROAD = "#9a9a9a"
RAIL = "#555555"
FONT = "DejaVu Sans, sans-serif"

# Upper bound (minutes, inclusive), Portuguese label, colour.
TIME_BANDS = (
    (15, "até 15 min", "#0e4f4a"),
    (30, "15 a 30 min", "#17786f"),
    (45, "30 a 45 min", "#3a9f95"),
    (60, "45 a 60 min", "#79bdb3"),
)
BEYOND = ("mais de 60 min ou nenhuma praia", "#e2e6e7")
UNRESOLVED = ("rota não resolvida", "#a9b0b3")

GROUP_LABELS = {
    "oceanicas": ("Praias oceânicas", "#257de0"),
    "baia-zona-sul": ("Baía – Zona Sul do Rio", "#f47230"),
    "baia-ilha-ramos": ("Baía – Ilha do Governador e Ramos", "#00b894"),
    "baia-niteroi-sao-goncalo": ("Baía – Niterói e São Gonçalo", "#f2a600"),
    "baia-fundo": ("Baía – Magé", "#ee7fac"),
    "paqueta": ("Paquetá", "#008a17"),
    "piscinao-ramos": ("Piscinão de Ramos", "#6a4ce2"),
}

MODES = {"walk": "a pé", "drive": "de carro", "transit": "de transporte público"}
SCENARIOS = {"baseline": "Hoje (registros 2023–2025)", "recent": "Registros 2024–2025",
             "restored": "Baía despoluída (simulação)"}
SOURCE = ("Fontes: IBGE, Censo 2022 (grade estatística) · INEA, boletins de balneabilidade 2023–2025 · "
          "© colaboradores do OpenStreetMap")


def beach_groups(path="config/beach-groups.csv"):
    with Path(path).open(encoding="utf-8") as stream:
        return {row["beach_id"]: row["group"] for row in csv.DictReader(stream)}


def band(minutes):
    """Return (label, colour) for a travel time in minutes; None means no beach within reach."""
    if minutes is None or minutes != minutes or minutes > TIME_BANDS[-1][0]:
        return BEYOND
    return next((label, colour) for limit, label, colour in TIME_BANDS if minutes <= limit)


def number(value, decimals=0):
    """Brazilian format: 1.264.270 and 8,3."""
    text = f"{value:,.{decimals}f}"
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


def text(x, y, value, size=14, fill=INK, weight=400, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(value))}</text>')


HATCH_ID = "hatch-unresolved"
DEFS = (f'<defs><pattern id="{HATCH_ID}" width="6" height="6" patternUnits="userSpaceOnUse" '
        f'patternTransform="rotate(45)"><rect width="6" height="6" fill="{BEYOND[1]}"/>'
        f'<line x1="0" y1="0" x2="0" y2="6" stroke="{UNRESOLVED[1]}" stroke-width="2"/></pattern></defs>')


def document(width, height, contents, title, description):
    """A standalone SVG with title and description for screen readers."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="{FONT}" role="img" aria-labelledby="t d">'
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>{DEFS}'
            f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>' + "".join(contents) + "</svg>\n")


def legend(x, y, items, size=13, swatch=14, gap=8, row=22):
    """Vertical legend; items are (label, fill) where fill may be a colour or 'hatch'."""
    out = []
    for i, (label, fill) in enumerate(items):
        top = y + i * row
        if fill == "line:road":
            out.append(f'<line x1="{x}" y1="{top + swatch / 2}" x2="{x + swatch}" y2="{top + swatch / 2}" '
                       f'stroke="{ROAD}" stroke-width="2"/>')
        elif fill == "line:rail":
            out.append(f'<line x1="{x}" y1="{top + swatch / 2}" x2="{x + swatch}" y2="{top + swatch / 2}" '
                       f'stroke="{RAIL}" stroke-width="1.5" stroke-dasharray="4 2"/>')
        else:
            paint = (f"url(#{HATCH_ID})" if fill == "hatch" else FOREST if fill == "forest" else fill)
            out.append(f'<rect x="{x}" y="{top}" width="{swatch}" height="{swatch}" rx="2" fill="{paint}"/>')
        out.append(text(x + swatch + gap, top + swatch - 2, label, size=size))
    return out


def time_legend(x, y, include_unresolved=True):
    items = [(label, colour) for _, label, colour in TIME_BANDS] + [BEYOND]
    if include_unresolved:
        items.append((UNRESOLVED[0], "hatch"))
    return legend(x, y, items)


def write(svg, path, png_width=1600):
    """Write the SVG and a PNG for Substack next to it (cairosvg, which renders patterns)."""
    import cairosvg
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")
    cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(path.with_suffix(".png")),
                     output_width=png_width, background_color=SURFACE)
    return path

CASE_LABELS = {
    "niteroi-praias-da-baia": "Niterói – Praias da Baía",
    "rio-ra-ilha-do-governador": "Ilha do Governador",
    "rio-ra-mare": "Maré",
    "rio-ra-ramos": "Ramos",
    "mage-district-guia-de-pacobaiba": "Magé – Guia de Pacobaíba",
    "sao-goncalo-district-sede": "São Gonçalo – distrito sede",
    "duque-de-caxias-district-1": "Duque de Caxias – 1º distrito",
    "sao-joao-de-meriti": "São João de Meriti",
}

# Minutes saved each way (lower bound, exclusive; label; colour): an ordinal
# orange ramp, the second sequential context. Under 1 minute reads as no gain.
SAVED_BANDS = (
    (20, "mais de 20 min", "#7a3410"),
    (10, "10 a 20 min", "#b4521b"),
    (5, "5 a 10 min", "#e07a3c"),
    (1, "1 a 5 min", "#f0a271"),
)
NO_GAIN = ("menos de 1 min", "#e2e6e7")


def saved_band(minutes):
    if minutes is None or minutes != minutes:
        return None
    return next(((label, colour) for floor, label, colour in SAVED_BANDS if minutes > floor), NO_GAIN)
