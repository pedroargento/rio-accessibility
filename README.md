# Rio Accessibility

A reproducible accessibility study for metropolitan Rio de Janeiro. The first study asks how access to public beaches would change if the existing beaches of Guanabara Bay became consistently suitable for bathing: how many residents would gain a suitable beach within reach, how much shorter their trips would be, and where. The result will be a general-audience essay with maps, quantitative results, methods and the code to reproduce them. The same workflow can later support studies of subway expansion and cycling infrastructure.

**Milestone 1 · Local pilots · 25 December 2026**

The [latest walking analysis](docs/local-walk.md) compares the 2025 bathing
records, restored bay water and five hypothetical pedestrian links at Icaraí.
It covers five mainland windows with 149,837 residents and a separate Paquetá
test with 3,486 residents.

In the mainland windows, the number within a 30-minute walk rises from
58,624 to 142,510 **when the assumed entrances are usable**. With only the
four verified entrances, the count stays at 10,407. The two runs cover
different beaches. Verifying access at Icaraí and Boa Viagem is the next
priority. These local results cannot be extrapolated to metropolitan Rio.

The metropolitan study retains the 2023–2025 baseline, a fixed network for
the water-only comparison and all 22 municipalities. Regional walking data,
additional bathing histories and a more complete beach inventory are still needed.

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

Raw snapshots in `data/raw/` and outputs in `data/derived/` stay local and out of version control. See the [required snapshots](docs/data-sources.md#inputs-for-the-six-window-run) before importing data. With those files in place, run the following from the repository root.

```sh
uv run python -m rio_accessibility.entrance_pilot
uv run python -m rio_accessibility.local_walk
```

The first command tests entrance placement. The second independently rebuilds
the inventory and produces `local-walk.svg`, `local-walk.json` and
`local-walk.geojson` in `data/derived/`. See [all pilot commands](docs/pilot.md#commands)
for the historical Flamengo comparison, ferries and shoreline review.

Map data © OpenStreetMap contributors, ODbL. Population from IBGE Census 2022. Bathing classifications from INEA.
