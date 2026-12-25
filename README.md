# Rio Accessibility

A reproducible accessibility study for metropolitan Rio de Janeiro. The first study asks how access to public beaches would change if the existing beaches of Guanabara Bay became consistently suitable for bathing: how many residents would gain a suitable beach within reach, how much shorter their trips would be, and where. The result will be a general-audience essay with maps, quantitative results, methods and the code to reproduce them. The same workflow can later support studies of subway expansion and cycling infrastructure.

**Status.** Milestone 1, pilots. Study choices for the metropolitan estimate are frozen. Pilots on the Flamengo waterfront, the Niterói–Paquetá ferry crossings and the inner bay have tested the data, routing and reporting steps. The bay-wide beach inventory, common water-quality baseline and metropolitan network come next.

## Documents

| Document | Contents |
| --- | --- |
| [Research questions](docs/research-questions.md) | The question, scope and what the estimate cannot say |
| [Methodology](docs/methodology.md) | Population, destinations, scenarios, routing, estimands and validation |
| [Study configuration](config/study.toml) | Frozen choices: baseline rule, bay mouth, policies, walking profile, thresholds, sensitivities |
| [Decision log](docs/decisions.md) | Why each choice was made, and dated changes and checks |
| [Data sources](docs/data-sources.md) | Pinned and pending sources, terms and open checks |
| [Bay analysis scope](docs/bay-analysis.md) | Geographic boundaries, shoreline municipalities, neighborhood cases and bay-wide reporting |
| [Pilot results](docs/pilot.md) | Commands and verified results of every pilot |
| [Essay plan](docs/essay-plan.md) and [section 1 draft](docs/flamengo-essay.md) | Essay structure, figure system and the Flamengo–Botafogo opening |
| [Roadmap](docs/roadmap.md) | Current status, next tasks, pipeline architecture and milestones |
| [Editorial guide](docs/GUIA_EDITORIAL.md) | Voice and conventions for the essay, in Portuguese |

## Setup

Python 3.12.3 and dependencies are pinned in `pyproject.toml` and `uv.lock`. The PDF readers need Poppler `pdftotext` 24.02.0.

```sh
uv sync
uv run pytest
```

Raw snapshots in `data/raw/` and outputs in `data/derived/` stay local and out of version control. Fetch or import the pinned sources with `uv run python -m rio_accessibility.acquire`, then run the pilot commands listed in [pilot results](docs/pilot.md#commands).

Map data © OpenStreetMap contributors, ODbL. Population from IBGE Census 2022. Bathing classifications from INEA.
