# Who would gain a beach if Guanabara Bay were clean?

A reproducible study of access to bathing beaches in metropolitan Rio de Janeiro. It asks how many residents would live within reach of a beach that is suitable for bathing if the existing beaches of Guanabara Bay became consistently clean, how much shorter their trips would be, and where they live. Results are given for walking, driving and public transport.

The study supports an essay in Brazilian Portuguese; the figures keep its Portuguese labels. Everything here regenerates from pinned public data with one command.

## Main results

Each 2022 census grid cell is routed to the nearest beach that passes the bathing-quality rule. The comparison is made twice: once with the 2023–2025 water records, and once with every public bay beach counted as suitable while ocean beaches stay as they are. Streets, population and beach approaches are identical in both runs, so the difference isolates the effect of the water.

| Mode | Population covered | Threshold | Within reach today | With a clean bay | Newly within reach |
| --- | ---: | ---: | ---: | ---: | ---: |
| Walking | 12.0 million (22 municipalities) | 30 min | 449,610 | 1,075,620 | **626,010** |
| Driving, free flow | 12.0 million | 45 min | 11,117,710 | 11,722,525 | 604,815 |
| Public transport | 6.2 million (Rio municipality only) | 45 min | 1,228,803 | 2,493,073 | **1,264,270** |

- **Walking:** the gain is concentrated in Niterói's bay shore (Icaraí, Flechas), Ilha do Governador, Flamengo and Botafogo, and Maré and Ramos. Of the walking gain, 114,780 residents are already within reach under the 2024–2025 records alone, mostly thanks to the improvement at Flamengo.
- **Driving:** almost everyone already reaches a suitable beach within 45 minutes, so time saved is the better measure. The median saving is 2.1 minutes in the city of Rio, where the ocean beaches are close, and 12.8 minutes elsewhere in the metropolitan area.
- **Public transport:** the gain follows the North Zone rail lines and Avenida Brasil towards Praia de Ramos. If the Piscinão de Ramos, an artificial pool of treated bay water, is counted as a bathing option people have today, the gain falls to 289,210. The truth lies between the two figures.

Every sensitivity is in [docs/results.md](docs/results.md), generated from the run outputs.

![Nearest suitable beach by car, today (15 beaches, mostly ocean beaches) and with a clean bay (49 beaches)](results/figures/mapa-praia-mais-proxima.png)

*Nearest suitable beach by car, today and with a clean bay (simulation). Colors mark beach groups; labels give the beach and the residents for whom it is nearest. Nearest is not a prediction of where people would go.*

![Walking time to the nearest suitable beach, today and with a clean bay](results/figures/mapa-tempo-a-pe.png)

*Walking time to the nearest suitable beach. Colored areas are inhabited 2022 grid cells.*

![Minutes saved by public transport for residents of the city of Rio](results/figures/mapa-minutos-transporte.png)

*Minutes saved each way by public transport, Rio residents, Saturday morning.*

All published figures are in [results/figures/](results/figures/) and described in [docs/figures.md](docs/figures.md).

## What the estimate cannot say

It measures access, not behaviour: it does not predict who would go to the beach, crowding, health effects, traffic or the cost of cleaning the bay. Transit covers only residents of the city of Rio, because intermunicipal buses, trains and other municipalities lack usable published schedules. Rail and metro intervals are assumptions tested in optimistic and pessimistic scenarios. Twenty bay beaches have no water records and are treated as unsuitable today. The [research questions](docs/research-questions.md) and the [decision log](docs/decisions.md) give the full list.

## Reproducing the analysis

Requirements: [uv](https://docs.astral.sh/uv/), Java 21 (for the transit router), Poppler `pdftotext` 24.02.0, about 1 GB of downloads and 8 GB of memory. Python 3.12.3 and every package are pinned in `uv.lock`.

```sh
uv sync
uv run pytest
uv run python -m rio_accessibility.acquire          # download and verify the sources
uv run python -m rio_accessibility.pipeline         # run every step
uv run python -m rio_accessibility.release check    # outputs match results/ byte for byte?
```

The OpenStreetMap exports and the transit travel-time tables are attached to each GitHub release, because they cannot be downloaded again identically. [docs/reproducing.md](docs/reproducing.md) explains where to put them, the order of the steps and what changes without them.

## Repository

| Path | Contents |
| --- | --- |
| `rio_accessibility/` | The pipeline: acquisition, population, water screen, networks, routing, figures and reports |
| `config/` | Source manifest with checksums, frozen study choices (`study.toml`), beach and station registers, reviewed edits |
| `results/` | Published figures and summary tables, with `SHA256SUMS` |
| `docs/` | Methods, decisions, data sources, pilot notes and generated results |
| `tests/` | Data contracts and small deterministic examples |
| `data/` | Local only, not in version control: raw snapshots and derived outputs |

| Document | Contents |
| --- | --- |
| [Research questions](docs/research-questions.md) | The question, scope and what the estimate cannot say |
| [Methodology](docs/methodology.md) | Population, destinations, scenarios, routing, estimands and validation |
| [Study configuration](config/study.toml) | Frozen choices: water rule, bay mouth, policies, walking profile, thresholds, sensitivities |
| [Decision log](docs/decisions.md) | Why each choice was made, with dated changes, including those made after seeing results |
| [Data sources](docs/data-sources.md) | Sources, terms and open checks |
| [Results](docs/results.md) | Every headline and sensitivity table, generated from the run outputs |
| [Figures](docs/figures.md) | Figure conventions and the list of published figures |
| [Pilot results](docs/pilot.md) | Step-by-step run notes, checks and the earlier local pilots |
| [Bay analysis scope](docs/bay-analysis.md) and [six-window pilot](docs/local-walk.md) | Destination inventory, shoreline review and local walking tests |
| [Reproducing](docs/reproducing.md) | Full reproduction steps and how to cut a release |
| [Roadmap](docs/roadmap.md) | Status, open items and [improvements where contributions would help](docs/roadmap.md#future-improvements-and-contributions) |

The biggest open improvement is real Saturday timetables for the metro, VLT and trains; see the roadmap if you can help.

## License and attribution

Code is under the [MIT License](LICENSE). Documentation, figures and results are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). OpenStreetMap-derived release assets are under ODbL. Source data keep their publishers' terms and are downloaded, not redistributed. Details are in [LICENSES.md](LICENSES.md).

Population: IBGE, Censo Demográfico 2022. Bathing quality: Inea. Map data © OpenStreetMap contributors, ODbL. Bus and BRT schedules: Prefeitura do Rio, SMTR.

To cite this work, see [CITATION.cff](CITATION.cff).
