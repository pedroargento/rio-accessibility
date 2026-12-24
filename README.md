# Rio Accessibility

Rio Accessibility is a reproducible urban accessibility research project for metropolitan Rio de Janeiro. The first study asks how access to public beaches would change if the existing beaches of Guanabara Bay became consistently suitable for bathing. The eventual publication is a general-audience essay with maps, quantitative results, methods and reproducible source code. The same workflow could later support studies of subway expansion and cycling infrastructure.

## Milestone 0

A walking-access pilot is conditionally feasible. IBGE publishes 2022 population and boundary products, OpenStreetMap has a regional extract, and sample INEA histories contain point-level bathing classifications. The main research dependency is matching those histories to beach segments with usable public entrances across the bay. A metropolitan transit estimate remains conditional on dated feeds for the relevant modes and operators, especially ferries and intermunicipal buses.

The Milestone 0 evidence audit inspected publisher indexes, schemas and two historical PDFs served by a mirror, and produced research documentation only. Local ingestion began in Milestone 1. The source files are now pinned locally with checksums.

- [Research questions and study scope](docs/research-questions.md)
- [Data sources, evidence and verification gaps](docs/data-sources.md)
- [Proposed methodology, routing and validation](docs/methodology.md)
- [Decision log](docs/decisions.md)
- [Milestone 1 pilot and acceptance criteria](docs/roadmap.md)

The recommended architecture is a local Python pipeline managed with uv, using GeoPandas and Shapely for geometry, GeoParquet for durable tables, DuckDB Spatial for joins and summaries, and pytest for data contracts and routing fixtures. Milestone 1 will prove ingestion, beach access validation and paired walking scenarios on a small sample before the project scales.

## Milestone 1 in progress

The first pass includes the [pilot source manifest](config/sources.toml), a local acquisition command and a paired walking check on a synthetic directed network. See [pilot status and commands](docs/pilot.md) for the test procedure, source blockers and outstanding real-data validation.

A [Flamengo essay draft and static maps](docs/flamengo-essay.md) demonstrate the workflow for a bounded waterfront window and two beach destinations, including the effect of changing the baseline period.

The [analysis checkpoint](docs/analysis-checkpoint.md) lists verified inputs, remaining gaps and the first task after the pause.

## Frozen study choices

The baseline rule, bay-mouth line, destination classes, unknown water-quality policies, walking profile, thresholds and sensitivities for the metropolitan estimate were frozen on 2026-12-24 in [`config/study.toml`](config/study.toml). See the [decision log](docs/decisions.md) for the reasons and the pilot results seen before the freeze.

## Setup

The project uses uv with Python 3.12.3 and exact pins in `uv.lock`. The PDF readers need Poppler `pdftotext` 24.02.0.

```sh
uv sync
uv run pytest
```

Raw snapshots and derived outputs stay local in `data/` and are excluded from version control. Rebuild them from the [source manifest](config/sources.toml) with `python -m rio_accessibility.acquire`, then run the pilot commands in [pilot status](docs/pilot.md).
