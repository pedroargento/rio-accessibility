# Pilot results

Milestone 1 pilots on small, deliberately chosen footprints. None of these runs is a neighborhood or metropolitan estimate. They test the data, routing and reporting steps that the metropolitan run will use. Study choices are frozen in [`config/study.toml`](../config/study.toml). Walking runs use its standard pedestrian profile and 4.5 km/h. Geometries are based on © OpenStreetMap contributors ([license](https://www.openstreetmap.org/copyright)).

## Commands

Setup is in the [reproducing guide](reproducing.md). Analysis commands use local snapshots in `data/raw/` and write to `data/derived/`. Acquisition populates the raw directory. The routing fixture needs no downloads. Add `--offline` to `uv run` when the registry is unreachable.

| Command | Output | Section |
| --- | --- | --- |
| `uv run python -m rio_accessibility.acquire [source-id ...]` | Snapshots and receipts in `data/raw/` | [Acquisition](#acquisition) |
| `uv run python -m rio_accessibility.regional_network` | `walk-network/nodes.parquet`, `edges.parquet`, `network.json` | [Regional walking network](#regional-walking-network--2026-12-25) |
| `uv run python -m rio_accessibility.approaches` | `approaches.parquet`, `approaches.json` (run after `regional_network`, `screen`, `destinations`) | [Metropolitan walking estimate](#metropolitan-walking-estimate--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.metro_walk` | `metro-walk.json`, `metro-walk-cells.parquet` (run after `approaches`, `population`, `cases`) | [Metropolitan walking estimate](#metropolitan-walking-estimate--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.drive_network` | `drive-network/` (after `regional_network`) | [Metropolitan driving estimate](#metropolitan-driving-estimate--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.metro_drive` | `metro-drive.json`, `metro-drive-cells.parquet` (after `drive_network`, `approaches`) | [Metropolitan driving estimate](#metropolitan-driving-estimate--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.rail_gtfs` | `transit/rail-<scenario>.zip`, `rail-feeds.json` (after `regional_network`) | [Transit estimate](#transit-estimate-for-rio-residents--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.metro_transit` | `metro-transit.json`, `metro-transit-cells.parquet`, `transit/matrix-<scenario>.npz` (after `rail_gtfs`, `approaches`) | [Transit estimate](#transit-estimate-for-rio-residents--first-run-2026-12-25) |
| `uv run python -m rio_accessibility.reference_layers` | Map reference layers (expressways, rail, forest) from the 1 January 2026 snapshot in `data/derived/reference/` | [Figures](figures.md) |
| `uv run python -m rio_accessibility.figures` | Essay figures (SVG + PNG, Portuguese labels) in `data/derived/figures/` | [Figures](figures.md) |
| `uv run python -m rio_accessibility.report` | `docs/results.md` (after the three metropolitan runs; `--check` fails if stale) | [Results](results.md) |
| `uv run python -m rio_accessibility.metro_walk --pilot-check` | `metro-walk-pilot-check.json` (run after `regional_network`, `population` and `local_walk`) | [Routing check](#routing-on-the-regional-network--2026-12-25) |
| `uv run python -m rio_accessibility.population` | `population-cells.parquet`, `population-check.json` | [Metropolitan population](#metropolitan-population--2026-12-25) |
| `uv run python -m rio_accessibility.cases` | `case-units.geojson`, `case-units.json` (run after `population`) | [Case units](#case-units--2026-12-25) |
| `uv run python -m rio_accessibility.screen` | `destination-screen.json`, `destination-screen.csv` | [Destination screen](#destination-screen--2026-12-25) |
| `uv run python -m rio_accessibility.entrance_pilot` | `entrance-pilot.json` | [Entrance sensitivity](#entrance-sensitivity--2026-12-25) |
| `uv run python -m rio_accessibility.local_walk` | Rebuilt inventory and `local-walk.svg`, `local-walk.json`, `local-walk.geojson` | [Six-window comparison](local-walk.md) |
| `uv run python -m rio_accessibility.flamengo` | `south-zone-stations.json`, `flamengo-baseline-screen.json`, `praia-vermelha-baseline-screen.json` | [South Zone stations](#south-zone-stations) |
| `uv run python -m rio_accessibility.flamengo_essay` | Essay figures, `flamengo-area-cells.geojson`, `flamengo-area-results.json` | [Flamengo window](#flamengo-window) |
| `uv run python -m rio_accessibility.corridor` | `flamengo-vermelha-comparison.json`, `flamengo-vermelha-routes.geojson` | [Four-origin corridor](#four-origin-corridor) |
| `uv run python -m rio_accessibility.shore_review` | `shore-review/` maps, table and KMZ | [Numbered review](bay-analysis.md#numbered-shoreline-review) |
| `uv run python -m rio_accessibility.destinations` | `beach-inventory.json`, `beach-shoreline-review.geojson` | [Destination inventory](bay-analysis.md#destination-inventory) |
| `uv run python -m rio_accessibility.bay_inventory` | `bay-candidate-stations.geojson` | [Bay stations](#bay-stations) |
| `uv run python -m rio_accessibility.mage` | `mage-station-audit.json` | [Inner bay](#inner-bay-stations) |
| `uv run python -m rio_accessibility.inea` | `inea-station-audit.json`, `inea-station-campaigns.csv` | [Niterói and Paquetá stations](#niterói-and-paquetá-across-the-baseline--2026-12-25) |
| `uv run python -m rio_accessibility.walking tests/fixtures/walking.json` | Paired comparison on an invented fixture | Routing contract only |

Ferry pilots, kept for later transit work and not used by the walking estimate:

| Command | Writes | Results |
| --- | --- | --- |
| `uv run python -m rio_accessibility.ferry` | `ferry-saturday-audit.json` | [Ferry timetable](#saturday-ferry-timetable) |
| `uv run python -m rio_accessibility.ferry_beaches` | `ferry-beach-comparison.json`, `ferry-beach-walking-links.geojson` | [Ferry beaches](#walk-plus-ferry-comparison) |

## Acquisition

The [source manifest](../config/sources.toml) lists every source. Pinned entries carry the SHA-256 of the local snapshot. The acquisition command takes source IDs, downloads over HTTP or imports with `--from-dir /path/to/downloads`, and writes a receipt with checksum, size, archive members, effective URL and status. It exits with status 1 if any requested file fails. Structure checks cover signatures and archive members. Schema, records, coverage and dates are checked by each pilot.

Verified at intake:

- **IBGE municipal boundaries.** 92 unique seven-character `CD_MUN` values, all 22 statutory metro municipalities matched, UTF-8 attributes, geographic SIRGAS 2000 (EPSG:4674) with x = longitude.
- **IBGE grid tiles 26 and 27.** 489,160 and 2,849 polygons with `ID_UNICO`, `QUADRANTE`, `TOTAL` and `TOTAL_DOM`, geographic SIRGAS 2000. The Flamengo pilots use tile 26. The full metro tile list still needs a spatial check.
- **INEA histories.** Read with Poppler `pdftotext -layout` 24.02.0. Each reader checks the number of campaign cells per station row against the reviewed page layout and keeps `Não Realizada` as a missing classification. INEA re-uploads each year's history as campaigns accumulate, so the manifest pins the final upload of each year.
- **OSM extracts.** Manual Overpass Turbo exports from the saved queries in `config/*.overpassql`, pinned by checksum. A new export is a new snapshot. The corridor export has OSM base timestamp 2026-12-24T21:01:05Z, the ferry walk-link export 2026-12-24T22:40:54Z. The Niterói–Piratininga extract overlaps the ferry extract by 781 nodes and 118 ways with matching coordinates, tags and references.

## South Zone stations

Suitable over classified campaigns in the official INEA histories ([2023](https://www.inea.rj.gov.br/wp-content/uploads/2023/12/barra_e_zona_sul_historico-6.pdf), [2024](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/barra_e_zona_sul_historico-4.pdf), [2025 via the Relevos mirror](https://relevos.com.br/wp-content/uploads/2026/12/inea-historico-balneabilidade-barra-zona-sul-2025.pdf)). Every station-year below has classified campaigns in all four quarters.

| Beach | Station | 2023 | 2024 | 2025 | Frozen annual rule |
| --- | --- | ---: | ---: | ---: | --- |
| Flamengo | FL004 | 34 / 93 (36.6%) | 77 / 96 (80.2%) | 57 / 63 (90.5%) | Fails 2023 |
| Flamengo | FL000 | 31 / 93 (33.3%) | 76 / 96 (79.2%) | 53 / 63 (84.1%) | Fails 2023 and 2024 |
| Botafogo | BT000 | 6 / 93 (6.5%) | 12 / 96 (12.5%) | 7 / 63 (11.1%) | Fails every year |
| Botafogo | BT001 | 11 / 93 (11.8%) | 22 / 96 (22.9%) | 13 / 63 (20.6%) | Fails every year |
| Praia Vermelha | VR000 | 93 / 93 (100%) | 88 / 96 (91.7%) | 59 / 63 (93.7%) | Passes |

- The [Relevos transcription](https://relevos.com.br/wp-content/uploads/2026/12/relevos-balneabilidade-dados.csv) agrees with the official totals for all five stations except for 2 January 2024, a suitable result missing from the CSV at all five stations. 30 January 2024 is blank in the PDF. The CSV also has an impossible FL004 date, 31 April 2021, outside the window. The code applies the 2 January correction and fails if official and corrected counts disagree.
- Earlier uploads of the 2023 history end on 21 December or before and give FL004 33 / 92.
- FL004 passes 2024 by one campaign. FL000 misses it by one. The pilots use FL004 alone. Under the frozen multi-station rule, if both stations describe one stretch, Flamengo also fails 2024. Stretch delineation decides this.
- The undivided-beach sensitivity pairs stations by campaign date. The same 252 dates appear at all five stations after the January correction. Both Flamengo stations were suitable on 30/93, 71/96 and 53/63 dates in 2023–2025 respectively. Both Botafogo stations were suitable on 6/93, 9/96 and 4/63. These joint counts agree with an independent comparison by PDF column. Stretch boundaries remain open.
- Praia Vermelha lies outside the frozen bay-mouth transect and is an alternative in both scenarios. Its endpoint is OSM node `6142911327`, where footway `655676263` meets the mapped beach, on the approach from Praça General Tibúrcio via Avenida Pasteur. [Riotur](https://www.riotur.rio/o-que-fazer/praia-vermelha) · [INEA station coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2018/12/Coordenadas-Geogr%C3%A1ficas-das-Esta%C3%A7%C3%B5es-de-Amostragem-Praias.pdf#page=5)

## Flamengo window

The first essay draft described this run; the essay's section 1 now uses the metropolitan walking run instead: 24 inhabited grid cells (39,056 residents) in a window along the Flamengo waterfront, two destinations, the Flamengo promenade proxy near FL004 and Praia Vermelha.

| Threshold | 2023 records (= 2023–2025 baseline) | 2024–2025 records (= restoration) |
| ---: | ---: | ---: |
| 15 min | 0 | 23,003 |
| 30 min | 0 | 37,242 |
| 45 min | 3,793 | 37,242 |
| 60 min | 29,885 | 37,242 |

Two cells with 1,814 residents have no path to either destination in the extract and are unresolved in every column. With only these two destinations the whole gain is already realized. At 3.5 and 5.0 km/h the 30-minute gain is unchanged. A straight-line check with a 1.3 detour factor approximately reproduces the 15- and 30-minute results, while plain straight-line distance overstates baseline access to Praia Vermelha because of the hills between Botafogo and Urca.

## Four-origin corridor

Four representative street points, each weighted by the population of the IBGE cell that contains it. The route costs are checked against mapped path lengths and straight-line lower bounds.

| Representative origin | Cell residents | To Flamengo | To Praia Vermelha | Within 30 minutes after restoration |
| --- | ---: | ---: | ---: | --- |
| Rua Corrêa Dutra, Flamengo | 1,749 | 8.6 min | 62.4 min | Newly covered |
| Rua Barão de Itambi, Botafogo | 1,066 | 26.8 min | 38.5 min | Newly covered |
| Rua General Severiano, Botafogo | 302 | 46.6 min | 16.7 min | Already covered |
| Rua Urbano Santos, Urca | 125 | 59.2 min | 8.5 min | Already covered |

At 30 minutes the weighted count rises from 427 to 3,242 under the 2023–2025 baseline and does not change under 2024–2025. The Corrêa Dutra walk (643 m) passes under the two Avenida Infante Dom Henrique carriageways, which are mapped as bridges.

### Botafogo path probe

Reviewed on 2026-12-25 in the pinned corridor extract. Node `3766700745` on Ciclovia Mané Garrincha (way `385763103`, `foot=yes`) is about 51 m from BT001. The extract lacks the beach outline here. The probe ends on the path and is excluded from coverage until the public connection to the sand is verified. The corridor output records the route to each endpoint and the ways used. [OSM path](https://www.openstreetmap.org/way/385763103)

| Origin | Closest qualifying walk under 2024–2025 FL004 and VR000 | Walk to Botafogo path | Potential minutes saved if added |
| --- | ---: | ---: | ---: |
| Corrêa Dutra | 8.6 | 37.7 | 0 |
| Barão de Itambi | 26.8 | 13.8 | 13.0 |
| General Severiano | 16.7 | 8.4 | 8.3 |
| Urbano Santos | 8.5 | 21.0 | 0 |

All four points already have a qualifying option within 30 minutes in this comparison. These probes support no neighborhood-wide population inference.

## Bay stations

The [station inventory](../config/bay-stations.csv) records 58 INEA sampling points for 42 named beaches in Rio de Janeiro, Magé, São Gonçalo and Niterói, including two island areas and six outside-bay alternatives. Coordinates locate water sampling from the [January 2019 INEA list](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf). The access field records leads, such as [Niterói's bay waterfront](https://niteroi.rj.gov.br/praias-da-baia/) and the [Magé bulletin on Anil](https://mage.rj.gov.br/wp-content/uploads/BIO/2020/BIO620.pdf#page=1). The [entrance register](../config/beach-entrances.csv) records actual walking endpoints separately.

## Inner-bay stations

From the official Magé–São Gonçalo histories for [2023](https://www.inea.rj.gov.br/wp-content/uploads/2023/11/mage_-sao_goncalo_historico.pdf) and [2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/mage_e_sao_gon%C3%A7alo_historico-1.pdf), and the [PraiasHoje campaign dataset](https://praiashoje.com.br/relatorios/balneabilidade-mage-e-itaguai) (CC BY 4.0). The PDFs agree with the CSV on all 64 overlapping records. They add four dates the CSV omits, all unsuitable at the four Magé stations: 28 June and 9 November 2023, and 8 January and 25 February 2025. 2024 relies on the CSV, whose snapshot has ten classified dates per station while the publisher's summary reports nine.

| Beach | Station | 2023 | 2024 | 2025 | Sparse adverse screen |
| --- | --- | ---: | ---: | ---: | --- |
| Anil | AL0001 | 0 / 9 | 0 / 10 | 0 / 11 | Met |
| Ipiranga | IN0000 | 0 / 9 | 0 / 10 | 0 / 11 | Met |
| Mauá | MA0000 | 0 / 9 | 0 / 10 | 0 / 11 | Met |
| Piedade | PI0001 | 1 / 9 | 0 / 10 | 0 / 11 | Met |
| Luz, São Gonçalo | LZ0000 | Not sampled | No records | Not sampled | Unknown water quality |

With the official 2025 file, all four Magé stations have full coverage in 2024 and 2025 and fail both years, so they fail the baseline on measured records. They also meet the frozen sparse adverse rule. Praia da Luz was not sampled in any 2025 campaign. It counts as unsafe at baseline by assumption, under the frozen restore policy.

## Saturday ferry timetable

Operator pages reviewed on 2026-12-24 showed half-hourly Saturday departures on Praça XV–Arariboia and 90-minute departures in the morning window on Praça XV–Paquetá. The [reviewed input](../config/ferry-saturday.toml) uses the advertised upper crossing times of 22 and 81 minutes and samples readiness at the terminal each minute from 08:00 to 10:59, both directions. [Arariboia timetable](https://barcasrio.com.br/linhas_/1009/) · [Paquetá timetable](https://barcasrio.com.br/linhas_/1009-3/)

| Crossing | Median wait, no buffer | Median terminal to terminal, no buffer | With a 5-minute boarding buffer |
| --- | ---: | ---: | ---: |
| Praça XV–Arariboia | 14.5 min | 36.5 min | 41.5 min |
| Praça XV–Paquetá | 44.5 min | 125.5 min | 130.5 min |

30% of readiness times fit a 30-minute Arariboia crossing without a buffer, 13.3% with it. The full one-way fare was R$5 when reviewed. The operator lists no weekend service on the Charitas route. Fares, exceptions and actual crossing times need date-specific checks.

## Walk-plus-ferry comparison

Four representative origins and four beaches, set in [`config/ferry-beach-pilot.toml`](../config/ferry-beach-pilot.toml). Baseline eligibility uses each station's 2025 result. Restoration makes the bay beaches eligible. Boa Viagem, Icaraí and Moreninha use shoreline path proxies, Piratininga a seafront intersection. Ferries connect mapped terminal access points on schedule, with a 5-minute boarding buffer and one sample per minute from 08:00 to 09:59.

| Beach | Station | Year | Suitable / classified | Share |
| --- | --- | ---: | ---: | ---: |
| Boa Viagem | BV001 | 2025 | 55 / 82 | 67.1% |
| Icaraí | IC001 | 2025 | 38 / 82 | 46.3% |
| Moreninha | MR0000 | 2024 | 38 / 49 | 77.6% |
| Moreninha | MR0000 | 2025 | 37 / 50 | 74.0% |
| Piratininga | PR003 | 2025 | 82 / 82 | 100.0% |

Official histories: [Niterói 2023](https://www.inea.rj.gov.br/wp-content/uploads/2023/12/niteroi_historico-6.pdf), [2024](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/niteroi_historico-4.pdf) and [2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/niteroi_historico-4.pdf) (82 campaigns through 29 December), [Paquetá 2024](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/paqueta_historico-1.pdf) and [2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/paqueta_historico-5.pdf), which agree with the transcription on all 99 Moreninha dates. Every Niterói station-year has all four quarters.

### Niterói and Paquetá across the baseline · 2026-12-25

All 29 Niterói stations now have 2023, 2024 and 2025. The ocean beaches (Piratininga, Camboinhas, Sossego, Itaipu and Itacoatiara) pass every year at every station, with at least 86 of 92 campaigns suitable. Every bay station fails every year. The closest is Eva, at 70 / 93 in 2023. On Paquetá every station fails 2025 except Prainha (DM0000, 44 / 50). Prainha's station began in the second quarter of 2024, at 19 / 34. Even if all 15 blank 2024 campaigns had been suitable, it would reach 34 / 49 (69%). It fails the baseline without Paquetá 2023.

Two reader changes made this possible. Rows with blank cells (a station added mid-year) are placed by column against a complete row, accepting only exact, distinct columns. A not-sampled cell that pdftotext splits as "n ão realizada" (2023, second half) is recognized.

Median door-to-beach times when every beach is reachable:

| Origin | Beach | Walking only | Walking and ferries |
| --- | --- | ---: | ---: |
| Rua São José × Rua da Quitanda, Rio | Boa Viagem | No path | 78.7 min |
| Rua São José × Rua da Quitanda, Rio | Icaraí | No path | 91.4 min |
| Rua São José × Rua da Quitanda, Rio | Moreninha | No path | 145.3 min |
| Arariboia terminal, Niterói | Boa Viagem | 30.2 min | 30.2 min |
| Rua Furquim Werneck, Paquetá | Moreninha | 12.5 min | 12.5 min |
| Via Chico Xavier, Piratininga | Piratininga | 10.1 min | 10.1 min |

Start minutes, out of 120, with a suitable beach within each threshold, as baseline → restoration:

| Origin | Mode | 30 min | 45 min | 60 min | 90 min |
| --- | --- | ---: | ---: | ---: | ---: |
| Rio Centro | Walking only | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Rio Centro | Walking and ferries | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 104 |
| Arariboia, Niterói | Either | 0 → 0 | 0 → 120 | 0 → 120 | 0 → 120 |
| Rua Furquim Werneck, Paquetá | Either | 0 → 120 | 0 → 120 | 0 → 120 | 0 → 120 |
| Via Chico Xavier, Piratininga | Either | 120 → 120 | 120 → 120 | 120 → 120 | 120 → 120 |

Arariboia reaches Piratininga on foot in about 187 minutes. A straight-line last walk from any modeled terminal takes at least 114 minutes, so no 90-minute trip to that approach exists through these terminals. The counts are shares of start times with no population weights. Bus and car networks could change the comparison.

## Regional walking network · 2026-12-25

The metropolitan network comes from Geofabrik's permanent 1 January 2026
Sudeste snapshot (OSM timestamp 2026-01-01T21:21:30Z), read with pyosmium
4.4.0. Every way passing the frozen walking profile is kept if any of its
nodes lies within the 22 municipalities plus 5 km. The pilot extracts and the
regional build share one walking predicate (`network.way_walkable`).

| | Value |
| --- | ---: |
| Highway ways read (Sudeste) | 2,788,340 |
| Walkable ways kept | 199,856 |
| Nodes | 1,402,612 |
| Walkable length | 41,885 km |
| Connected components | 1,352 |
| Nodes in the largest component | 97.3% |

Ilha do Governador, Fundão, Niterói and Magé are in the main component.
Paquetá is a separate 440-node component, as expected without ferries. The
share of each pilot extract's walkable segments also present in the regional
network: Flamengo–Vermelha corridor 93.6%, Ilha do Governador and Ramos
98.3%, Magé and Paquetá 99.3%, São Gonçalo 95.9%. The pilots were exported
in December 2026, so the gaps include a year of mapping. The build takes
about a minute and 5 GB of memory.

## Metropolitan walking estimate · first run, 2026-12-25

All 12,011,690 residents of the 22 municipalities, routed on the
1 January 2026 network to the approaches of 72 beaches (3,444 points:
3,432 within 20 m of mapped sand, 7 station fallbacks, 4 checked entrances
and the Piratininga proxy). Water status follows the destination screen
with station segments; unknown and unmonitored bay beaches follow the
restore policy; outside-bay alternatives are held at their 2023–2025
status.

| Residents within | 2023–2025 records | Restored bay |
| --- | ---: | ---: |
| 15 min | 247,983 | 569,662 |
| 30 min | 449,610 | 1,075,620 |
| 45 min | 649,734 | 1,491,151 |
| 60 min | 799,725 | 1,901,950 |

**626,010 residents gain a qualifying beach within 30 minutes.** Under the
2024–2025 reference, 564,390 are already within 30 minutes, so 114,780 of
the gain has been realized (the cells near Flamengo's FL004 segment) and
511,230 remains.

| Unknown-beach policy | Within 30 min, baseline | Restored | Newly within 30 |
| --- | ---: | ---: | ---: |
| Restore (headline) | 449,610 | 1,075,620 | 626,010 |
| Exclude unknown bay beaches | 449,610 | 1,040,013 | 590,403 |
| Unknown bay beaches eligible in both | 516,136 | 1,075,620 | 559,484 |
| Piscinão de Ramos counted as available today | 523,764 | 1,075,620 | 551,856 |

Since the Ilha do Governador and Ramos stations were classified from INEA's
raw counts (decision log, 2026-12-26), only Praia da Luz and the 19
unmonitored bay beaches remain assumed; the sensitivities above
sit close to the headline. Current values for every mode are in
[results.md](results.md).

| Municipality | Newly within 30 min |
| --- | ---: |
| Rio de Janeiro | 391,161 |
| Niterói | 177,604 |
| São Gonçalo | 35,607 |
| Magé | 21,638 |
| Other 18 municipalities | 0 |

| Case unit | Residents | Newly within 30 min |
| --- | ---: | ---: |
| Niterói Praias da Baía | 199,848 | 176,015 |
| Ilha do Governador | 184,531 | 151,506 |
| Maré | 124,836 | 37,634 |
| Ramos | 130,770 | 34,517 |
| Magé, Guia de Pacobaíba | 28,247 | 21,638 |
| São Gonçalo seat district | 286,155 | 3,858 |
| Duque de Caxias first district | 298,012 | 0 |
| São João de Meriti | 441,351 | 0 |

Restored beaches serving the most newly reached residents: Icaraí
116,957, Flamengo 85,430, Botafogo 76,640, Ramos 74,154, Pedrinhas 32,481,
Flechas 28,805.

**Origins.** The pilot origin rule snaps 11,700,433 residents. Cells with
no local street node fall back to the nearest walkable non-arterial node
inside the cell (158,264) or within 150 m of its centre (93,918). 59,075
residents (0.5%) stay unsnapped and 90,804 have no path to any approach.

**Limits of this run.**

- The documented-barrier layer holds only Imbuí, so the run excluding
  barriers equals the headline. Evidence for the Galeão and air-base shore,
  Ramos and Jurujuba harbour is still to be gathered.
- Four outlines mapped after 1 January 2026 (Secreta, Samanguaiá,
  Havaizinho, Barra de Piratininga) are missing, and nine beaches have no
  approach: Glória, Pelônias, Curvo, Paquetá's Prainha and the five Itaoca
  beaches.
- Promenade approaches are not yet checked against imagery.
- The walking-speed and pre-correction profile sensitivities are not yet
  run.

## Metropolitan driving estimate · first run, 2026-12-25

Free-flow driving time from all 12,011,690 residents to a road point near
59 beaches (3,957 points). The car network is the OSMnx drive filter on the
1 January 2026 snapshot: 1,031,027 nodes, 97.9% in the main network, with
posted speed limits on 11,917 ways and road-type defaults elsewhere.
Parking and the walk from road to sand are outside the measure, and the
Paquetá beaches are car-free.

| Residents within (free-flow) | 2023–2025 records | Restored bay |
| --- | ---: | ---: |
| 30 min | 8,243,672 | 10,610,368 |
| 45 min | 11,117,710 | 11,722,525 |
| 60 min | 11,715,476 | 11,923,836 |

**By car, almost everyone already reaches a beach, so restoration mostly
saves time.** Among the 11,959,643 residents timed in both scenarios, the
mean saving is 8.3 minutes each way (median 8.8); 6.9 million save at least
5 minutes and 5.6 million at least 10. 604,815 residents come newly within
45 minutes, almost all on the edges of the metro area (Petrópolis 127,983,
Magé 101,007, Japeri 90,935, Guapimirim 50,984, Rio Bonito 50,240). Under the
2024–2025 reference 37,021 of them are already within 45 minutes.

**Report driving by area, not as one metro-wide average.** Rio holds half
the residents, and half of them save under 2 minutes because they already
live near an ocean beach (South Zone, Barra, West Zone coast). This is
geography: the model does not know who uses a car.

| Free-flow minutes saved each way | Residents | Median | Mean | Saving 10+ min |
| --- | ---: | ---: | ---: | ---: |
| Whole metro area | 11,959,643 | 8.8 | 8.3 | 47% |
| Rio de Janeiro | 6,164,112 | 2.1 | 3.7 | 13% |
| **Metro area excluding Rio** | 5,795,531 | **12.8** | 13.2 | 83% |
| São Gonçalo | 895,670 | 17.6 | 16.3 | 84% |
| Duque de Caxias | 805,845 | 12.0 | 12.7 | 100% |
| Nova Iguaçu | 786,950 | 12.8 | 11.5 | 87% |
| Belford Roxo | 484,044 | 12.8 | 12.6 | 100% |
| Niterói | 481,769 | 11.6 | 9.4 | 61% |
| São João de Meriti | 441,190 | 12.8 | 12.5 | 100% |
| Petrópolis | 274,629 | 12.0 | 13.2 | 100% |
| Magé | 228,270 | 24.8 | 27.2 | 100% |

Residents counted are those timed in both scenarios. Rio is itself mixed:
Ilha do Governador's mean saving is about 20 minutes. Splitting Rio by its
planning areas needs their official boundaries, a new source.

| Sensitivity | Within 45 min, today → restored | Newly within 45 | Mean minutes saved |
| --- | --- | ---: | ---: |
| Free-flow (headline) | 11,117,710 → 11,722,525 | 604,815 | 8.3 |
| Congestion, speeds × 0.6 | 6,806,614 → 9,932,591 | 3,125,977 | 13.2 |
| Unknown bay beaches excluded | 11,117,710 → 11,682,026 | 564,316 | 7.5 |
| Unknown bay beaches eligible in both | 11,373,990 → 11,722,525 | 348,535 | 5.8 |
| Piscinão de Ramos counted as available today | | 173,901 | 2.8 (median 0) |

The count of residents newly within 45 minutes depends heavily on speed:
with congestion, most of the Baixada crosses the threshold. The minutes
saved are the more stable measure. By case unit, the mean saving is about
20 minutes on Ilha do Governador and in São Gonçalo's seat district,
13 in Niterói's Praias da Baía, 11–12 in Maré, Ramos, Duque de Caxias and
São João de Meriti, and 48 in Magé's Guia de Pacobaíba.

19,507 residents (0.2%) have no drivable road within 300 m.

By car the Piscinão de Ramos, beside Avenida Brasil, is within easy reach
of much of the North Zone and the Baixada. Counted as available today, it
cuts the mean saving from 8.3 to 2.8 minutes, with a median of zero.

## Transit estimate for Rio residents · first run, 2026-12-25

The 6,199,977 residents of the municipality of Rio (15,989 cells), routed
with r5py 1.1.7 (R5 7.5.1) on the snapshot clipped to Rio and Niterói plus
3 km. Feeds: the pinned SMTR bus and BRT feed and the assumed Metro, VLT,
train and Barcas schedules ([`config/transit-rail.toml`](../config/transit-rail.toml)).
Median travel time over departures between 08:00 and 10:00 on Saturday
17 October 2026; destinations are the walking approaches thinned to 293
points. Commands: `uv run python -m rio_accessibility.rail_gtfs`, then
`uv run python -m rio_accessibility.metro_transit` (about 20 minutes per
rail scenario on 30 threads; saved travel-time tables are reused).

| Residents within, central rail | 2023–2025 records | Restored bay |
| --- | ---: | ---: |
| 30 min | 742,881 | 1,294,209 |
| 45 min | 1,228,803 | 2,493,073 |
| 60 min | 2,114,386 | 3,893,264 |

**1,264,270 residents come newly within 45 minutes**; 201,817 are already
within reach under the 2024–2025 reference and 1,062,453 remain. Among the
4,631,797 timed within 90 minutes in both scenarios, the median saving is
7.0 minutes and the mean 13.9.

| Sensitivity | Within 45 min today | Newly within 45 | Median minutes saved |
| --- | ---: | ---: | ---: |
| Central rail (headline) | 1,228,803 | 1,264,270 | 7.0 |
| Optimistic rail | 1,275,764 | 1,238,878 | 6.9 |
| Pessimistic rail | 1,184,522 | 1,292,674 | 7.9 |
| Unknown bay beaches excluded | | 1,264,270 | |
| Unknown bay beaches eligible in both | | 1,084,730 | |
| Piscinão de Ramos counted as available today | 2,203,863 | 289,210 | 0.0 (mean 2.1) |

The rail assumptions barely move the result. Two choices do:

- **Praia de Ramos** is the nearest restored beach for 926,442 of the newly
  reached residents, as the bay beach closest to the Leopoldina trains and
  Avenida Brasil. Its station RM0000 was suitable in none of 59 campaigns
  in 2023–2025 (classified from INEA's raw counts), so it fails on
  measured records.
- **Piscinão de Ramos**, the treated artificial basin beside it, already
  draws large crowds. The frozen headline leaves artificial basins out,
  because a pool is not a beach; counted as available today, the gain falls
  to 289,210. The truth lies between the two, depending on how far the
  pool substitutes for a beach. The model measures access, not choice.

| Case unit | Residents | Newly within 45 min | Median minutes saved |
| --- | ---: | ---: | ---: |
| Ilha do Governador | 184,531 | 183,235 | 66.0 |
| Maré | 124,836 | 124,836 | 43.9 |
| Ramos | 130,770 | 125,856 | 33.9 |

587,170 residents have no qualifying beach within 90 minutes even after
restoration, mostly in the far West Zone; the Sepetiba-side beaches are
outside the inventory. R5 samples 60 random schedule phases for
frequency-based trips, so times vary by about 0.6 minutes between runs;
both water scenarios use the same saved table.

## Routing on the regional network · 2026-12-25

`metro_walk` routes on compressed arrays of the regional network: one
multi-source search per scenario from every eligible approach, stopped at
the 60-minute horizon, with ties broken by approach label as in the pilot
engine. Origins follow the pilot rule: the local street or footpath node
inside each cell nearest its centre, within 150 m. A cell that is not
reached is beyond the horizon when its network component holds an
approach, and has no path otherwise. Each scenario takes about a second.

The check reruns the six pilot windows on the 1 January 2026 network with
the pilot's approaches and 2025 water status, and compares every cell with
the December 2026 pilot output:

| | Pilot (Dec 2026 extracts) | Regional (Jan 2026 snapshot) |
| --- | ---: | ---: |
| Mainland residents within 30 min, baseline | 58,624 | 58,624 |
| Mainland residents within 30 min, restored | 144,052 | 142,964 |
| Paquetá within 30 min, restored | 3,431 | 3,431 |

- **The whole restored gap is one Icaraí cell (1,088 residents).** Its pilot
  origin node was created during 2026, so in January the cell has no local
  street node within 150 m and is unsnapped.
- **Two promenade approach nodes** (one each at Gragoatá and São
  Francisco) did not exist in January; 336 approaches were used.
- **Times agree.** Where both networks time a cell at baseline, the median
  difference is 0.0 minutes. Nine cells (3,215 residents) shift by more
  than 2 minutes after restoration, all inside 30 minutes either way: eight
  Boa Viagem cells are about 8 minutes faster in January and one Icaraí
  cell is 2 minutes slower.

## Metropolitan population · 2026-12-25

IBGE grid tile 26 alone covers the 22 municipalities listed in
[`config/municipalities.csv`](../config/municipalities.csv). Each populated
cell goes to the municipality containing its centre. The 191 shoreline cells
whose centre falls in the water (9,789 residents, mostly on the Rio and
Niterói waterfronts) go to the municipality they overlap most. Without that
rule those residents, the ones nearest the beaches, would drop out.

| | Value |
| --- | ---: |
| Populated cells | 53,994 |
| Grid residents | 12,011,690 |
| Census 2022 residents (SIDRA table 4709) | 12,021,871 |
| Difference | −0.085% |
| Largest municipal gap | Mesquita −0.47%, Nilópolis +0.42% |

The pipeline stops if any municipality differs from the census by more
than 1%. Per-municipality figures are in `population-check.json`.

## Case units · 2026-12-25

The frozen cases are built from IBGE 2022 tract neighbourhoods and
districts ([`config/case-units.csv`](../config/case-units.csv)). Rio's
administrative regions follow the city's Bairros Cariocas listing.
Niterói's Praias da Baía region follows Map 01 of Lei 3.385/2019
(17 neighbourhoods). Cells are assigned to the tract containing their
centre; every cell was assigned.

| Unit | Residents | Meets 5,000 |
| --- | ---: | --- |
| Maré (RA XXX) | 124,836 | yes |
| Ramos (RA X: Bonsucesso, Manguinhos, Olaria, Ramos) | 130,770 | yes |
| Ilha do Governador (RA XX, 15 neighbourhoods) | 184,531 | yes |
| Paquetá (RA XXI), dropped as a case on 2026-12-25; residents stay in totals | 3,486 | no |
| Niterói Praias da Baía | 199,848 | yes |
| São Gonçalo district (seat), containing Itaóca and Praia da Luz | 286,155 | yes |
| Magé district Guia de Pacobaíba, containing the four stations | 28,247 | yes |
| São João de Meriti | 441,351 | yes |
| Duque de Caxias first district | 298,012 | yes |

The São Gonçalo seat district is large; Itaóca alone (3,485 residents) is
also below the minimum. The Rio region lists come from the city portal as
cited by Wikipedia and have not been checked against the portal itself.

## Destination screen · 2026-12-25

Every candidate in [`config/beaches.csv`](../config/beaches.csv) is screened
over 2023–2025, reading the official histories listed in
[`config/inea-histories.toml`](../config/inea-histories.toml). Each station
defines a segment of its beach, the part nearer that station than the
beach's other stations, and is screened on its own record. A year fails
outright when coverage is complete and the share is below 80%, or when the
share could not reach 80% even if every unclassified campaign had been
suitable. One failing year settles a segment. A beach is *partial* when some
segments pass, and its passing segments are baseline destinations.

| Area | Pass | Partial | Fail | Unknown (assumed) | No station (assumed) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bay | 0 | 0 | 38 | 1 | 19 |
| Outside the bay | 10 | 6 | 6 | 1 | 4 |

Under the frozen all-stations rule, kept as a sensitivity, the outside-bay
row is 11 pass, 9 fail and 3 unknown, with no partial beaches.

- **No bay beach passes 2023–2025.** Both Flamengo segments fail 2023.
  Every other monitored bay beach fails at least one year at every station,
  usually all three. Under the restore policy, restoration adds every bay
  beach.
- **Flamengo's FL004 segment passes 2024–2025** (77/96 and 57/63), while
  FL000 misses 2024 at 76/96. Under the 2024–2025 reference, that segment
  is already a destination, so the realized part of the gain is the
  access it provides.
- **Long ocean beaches are partial, not excluded.** Copacabana's CP004,
  CP005 and CP008 segments pass every year; only the CP100 segment fails
  (50/63 in 2025). Ipanema's IP003 segment fails while IP006 and IP010
  pass. In Barra da Tijuca only the BD007 segment passes. Vidigal, São
  Conrado and Leblon fail on their own stations.
- **Unplaced stations.** IP010 and BD011 postdate the January 2019
  coordinate list, so they are screened but cannot define a segment; their
  stretch takes the status of the nearest placed station.
- **Ilha do Governador and Ramos** have no published 2023–2025 history.
  Their campaigns are classified from INEA's raw enterococci counts with
  the CONAMA 274 five-sample rule, which reproduces INEA's published Magé
  labels. Every station fails every year (Ramos 0/21, 0/19, 0/19; best,
  Bica BC0003, 8/19 in 2025).
- **The one unknown bay beach** is Praia da Luz (never sampled).
- **Western alternatives.** The 2023 rows for Recreio, Recreio/Reserva,
  Prainha and Grumari GM001 are blank before March in the official file,
  so their first quarter is missing; the Relevos transcription has results
  for those dates. These beaches are hours from the bay on foot.
- **Reader checks.** The general reader reads all 38–39 South Zone and
  Barra stations in each year. It matches the reconciled FL004, FL000,
  BT000, BT001 and VR000 counts exactly, and agrees with the Relevos
  transcription on all 9,350 shared records. The 2023 and 2024 files split
  "Própria" as "P rópria", and the reader rejoins it.

## Entrance sensitivity · 2026-12-25

Run `uv run python -m rio_accessibility.entrance_pilot` with the pinned local
IBGE tile 26 and OSM extracts listed in the [pilot configuration](../config/entrance-pilot.toml).
The local JSON (`data/derived/entrance-pilot.json`) records source hashes,
endpoints, gaps, cell times and population counts. Sources include IBGE 2022
and © OpenStreetMap contributors, ODbL. See [source inventory](data-sources.md).

Compare walking to each beach individually, assuming the whole beach is
suitable. This isolates entrance choice without competition or a water-quality
change. The rectangular windows are local demonstrations. They do not follow
neighborhood limits. Use the Flamengo pilot origin rule with the same occupied
cells in each comparison, a 150 m maximum displacement and 4.5 km/h walking.
For each cell minimize network minutes plus the promenade gap to the beach
polygon in EPSG:31983 divided by 75 m/min. Gaps inside the polygon count as
zero. The desktop screen accepts selected pedestrian junctions within 10 m
and checks tags. A gap can conceal a wall, change of level or other obstruction.
Mapped paths use the actual network edges. Count residents at or below each
threshold before rounding. Average time differences over residents with both
routes, including zero differences.

| Beach and assumed approaches | Within 15 min | Within 30 min |
| --- | ---: | ---: |
| Vermelha, each of the four variants | 1,660 | 7,811 |
| Icaraí, ferry pilot point | 32,297 | 53,620 |
| Icaraí, central point | 41,215 | 59,461 |
| Icaraí, three distributed points | 48,201 | 62,961 |
| Icaraí, three plus five hypothetical links | 52,097 | 62,961 |

- **Vermelha** has routes for 16,676 of 17,473 residents. One registered
  path, its promenade proxy, three proxies and the path plus six mapped
  stairways give identical counts at all four thresholds. The three proxies
  differ from the seven mapped paths by 0.20 minutes on average in absolute
  terms. Steps assume an ambulatory traveler.
- **Icaraí** has routes for 62,961 of 64,049 residents. There is no verified
  terminal path in the register, so that comparison is unavailable. Three
  proxies reduce mean time by 7.57 minutes versus the ferry point or 3.86
  versus the central point selected in a follow-up check. The hypothetical
  links reduce it a further 0.97 minutes. All routed residents fall within
  45 minutes under every variant.

The Icaraí exercise assumes five extra promenade-to-sand transitions at
existing crossings. Some may already exist. Construction feasibility, cost
and rights of way remain unassessed. No routes cross newly built roads or
bridges. Limited extracts can truncate paths. Keep the 797 and 1,088
unresolved residents visible in their respective denominators.

See the [six-window walking analysis](local-walk.md) for the common 2025 comparison and access sensitivity.
