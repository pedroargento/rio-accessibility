# Rio Accessibility

Rio Accessibility is a reproducible urban accessibility research project for metropolitan Rio de Janeiro. The first study asks how access to public beaches would change if the existing beaches of Guanabara Bay became consistently suitable for bathing. The eventual publication is a general-audience essay with maps, quantitative results, methods and reproducible source code. The same workflow could later support studies of subway expansion and cycling infrastructure.

## Milestone 0

A walking-access pilot is conditionally feasible. IBGE publishes 2022 population and boundary products, OpenStreetMap has a regional extract, and sample INEA histories contain point-level bathing classifications. The main research dependency is matching those histories to beach segments with usable public entrances across the bay. A metropolitan transit estimate remains conditional on dated feeds for the relevant modes and operators, especially ferries and intermunicipal buses.

The evidence audit inspected publisher indexes, schemas and two historical PDFs served by a mirror. Local archive ingestion is outstanding because the workspace could not resolve external download hosts. This milestone produced research documentation only.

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
