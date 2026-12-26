# Rio Accessibility

A reproducible accessibility study for metropolitan Rio de Janeiro. The first study asks how access to public beaches would change if the existing beaches of Guanabara Bay became consistently suitable for bathing: how many residents would gain a suitable beach within reach, how much shorter their trips would be, and where. The result will be a general-audience essay with maps, quantitative results, methods and the code to reproduce them. The same workflow can later support studies of subway expansion and cycling infrastructure.

**Status, 25 December 2026: Milestone 1, local pilots.** Study choices for the metropolitan estimate are frozen. The destination inventory lists 85 candidate beaches with bay-side labels checked against the closed bay. Beach approaches come from four verified entrances and a provisional promenade tier. Local pilots have tested the data, routing, reporting and figures on the Flamengo waterfront, six walking windows, the Niterói–Paquetá ferries and the inner bay. Their counts illustrate the method and are not estimates for metropolitan Rio. Next come imagery checks of the promenade approaches, the missing 2023–2024 histories and a regional street network.

## Documents

| Document | Contents |
| --- | --- |
| [Research questions](docs/research-questions.md) | The question, scope and what the estimate cannot say |
| [Methodology](docs/methodology.md) | Population, destinations, scenarios, routing, estimands and validation |
| [Study configuration](config/study.toml) | Frozen choices: baseline rule, bay mouth, policies, walking profile, thresholds, sensitivities |
| [Decision log](docs/decisions.md) | Why each choice was made, and dated changes and checks |
| [Data sources](docs/data-sources.md) | Pinned and pending sources, terms and open checks |
| [Bay analysis scope](docs/bay-analysis.md) | Geographic boundaries, shoreline municipalities, neighborhood cases and bay-wide reporting |
| [Pilot results](docs/pilot.md) | Commands, local inputs, station checks and entrance sensitivity |
| [Six-window analysis](docs/local-walk.md) | Walking maps, resident counts, omitted beaches and access assumptions |
| [Essay plan](docs/essay-plan.md) and [section 1 draft](docs/flamengo-essay.md) | Essay structure, figure system and the Flamengo–Botafogo opening |
| [Roadmap](docs/roadmap.md) | Current status, next tasks, pipeline architecture and milestones |

## Setup

Python 3.12.3 and dependencies are pinned in `pyproject.toml` and `uv.lock`. The PDF readers need Poppler `pdftotext` 24.02.0.

```sh
uv sync
uv run pytest
```

Raw snapshots in `data/raw/` and outputs in `data/derived/` stay local and out of version control. The [data folder layout](docs/data-sources.md#local-data-folder) explains where new downloads, archives and logs go. See the [required snapshots](docs/data-sources.md#inputs-for-the-six-window-run) before importing data. With those files in place, run the following from the repository root.

```sh
uv run python -m rio_accessibility.entrance_pilot
uv run python -m rio_accessibility.local_walk
```

The first command tests entrance placement. The second independently rebuilds
the inventory and produces `local-walk.svg`, `local-walk.json` and
`local-walk.geojson` in `data/derived/`. See [all pilot commands](docs/pilot.md#commands)
for the historical Flamengo comparison, ferries and shoreline review.

Some inputs are assumptions waiting for better data, most importantly the Saturday rail and metro timetables. The roadmap lists [future improvements and contributions](docs/roadmap.md#future-improvements-and-contributions) where outside help would replace an assumption with data.

Map data © OpenStreetMap contributors, ODbL. Population from IBGE Census 2022. Bathing classifications from INEA.
