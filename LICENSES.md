# Licenses

This repository mixes code, written material, results and third-party data.
Each part has its own terms.

| Part | Where | License |
| --- | --- | --- |
| Code | `rio_accessibility/`, `tests/`, `pyproject.toml`, `uv.lock` | [MIT](LICENSE) |
| Documentation, figures and results | `docs/`, `results/`, `README.md` | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Pedro Argento, Rio beach access study" and link the repository. |
| Study configuration and reviewed tables | `config/` | CC BY 4.0, except values transcribed from third-party sources, which keep their source's terms (see `config/sources.toml`). |
| OpenStreetMap extracts and travel-time tables attached to releases | release assets | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). © OpenStreetMap contributors. |
| Third-party source data | downloaded into `data/raw/`, not redistributed here | The publisher's terms, recorded per source in [`config/sources.toml`](config/sources.toml) and [docs/data-sources.md](docs/data-sources.md). |

## Attribution for the figures and results

The figures and results are produced works built from:

- IBGE, Censo Demográfico 2022: statistical grid, census tracts and municipal boundaries.
- Inea (Instituto Estadual do Ambiente, Rio de Janeiro): bathing-quality histories and raw bacteriology data.
- © OpenStreetMap contributors, under ODbL, via the Geofabrik Sudeste extract of 1 January 2026 and Overpass exports.
- Prefeitura do Rio de Janeiro, SMTR: GTFS schedule for municipal buses and BRT.
- Relevos and PraiasHoje (CC BY 4.0): transcriptions used only where reconciled with official files.

Anyone reusing a figure or table must keep this attribution, including
"© OpenStreetMap contributors".

## Data not redistributed

Source files are not committed. `uv run python -m rio_accessibility.acquire`
downloads each one from its publisher and checks it against the SHA-256 in
the manifest. For several official sources the redistribution terms are
unconfirmed (marked "Redistribution terms pending" in the manifest), so they
are neither committed nor attached to releases. The OpenStreetMap exports
from Overpass cannot be downloaded again byte for byte, so they are attached
to each release under ODbL instead.
