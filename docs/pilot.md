# Pilot results

Milestone 1 pilots on small, deliberately chosen footprints. None of these runs is a neighborhood or metropolitan estimate. They test the data, routing and reporting steps that the metropolitan run will use. Study choices are frozen in [`config/study.toml`](../config/study.toml). Walking runs use its standard pedestrian profile and 4.5 km/h. Geometries are based on © OpenStreetMap contributors ([license](https://www.openstreetmap.org/copyright)).

## Commands

Setup is in the [README](../README.md#setup). Every command reads pinned snapshots from `data/raw/` and writes to `data/derived/`. Add `--offline` to `uv run` when the registry is unreachable.

| Command | Output | Section |
| --- | --- | --- |
| `uv run python -m rio_accessibility.acquire [source-id ...]` | Snapshots and receipts in `data/raw/` | [Acquisition](#acquisition) |
| `uv run python -m rio_accessibility.flamengo` | `flamengo-baseline-screen.json`, `praia-vermelha-baseline-screen.json` | [South Zone stations](#south-zone-stations) |
| `uv run python -m rio_accessibility.flamengo_essay` | Essay figures, `flamengo-area-cells.geojson`, `flamengo-area-results.json` | [Flamengo window](#flamengo-window) |
| `uv run python -m rio_accessibility.corridor` | `flamengo-vermelha-comparison.json`, `flamengo-vermelha-routes.geojson` | [Four-origin corridor](#four-origin-corridor) |
| `uv run python -m rio_accessibility.bay_inventory` | `bay-candidate-stations.geojson` | [Bay stations](#bay-stations) |
| `uv run python -m rio_accessibility.mage` | `mage-station-audit.json` | [Inner bay](#inner-bay-stations) |
| `uv run python -m rio_accessibility.ferry` | `ferry-saturday-audit.json` | [Ferry timetable](#saturday-ferry-timetable) |
| `uv run python -m rio_accessibility.ferry_bathing` | `ferry-bathing-audit.json`, `ferry-bathing-campaigns.csv` | [Ferry beaches](#walk-plus-ferry-comparison) |
| `uv run python -m rio_accessibility.ferry_beaches` | `ferry-beach-comparison.json`, `ferry-beach-walking-links.geojson` | [Ferry beaches](#walk-plus-ferry-comparison) |
| `uv run python -m rio_accessibility.walking tests/fixtures/walking.json` | Paired comparison on an invented fixture | Routing contract only |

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

- The [Relevos transcription](https://relevos.com.br/wp-content/uploads/2026/12/relevos-balneabilidade-dados.csv) agrees with the official totals for FL004 and VR000 except for 2 January 2024, a suitable result missing from the CSV at both stations. 30 January 2024 is blank in the PDF. The CSV also has an impossible FL004 date, 31 April 2021, outside the window. The code applies the 2 January correction and fails if official and corrected counts disagree.
- Earlier uploads of the 2023 history end on 21 December or before and give FL004 33 / 92.
- FL004 passes 2024 by one campaign. FL000 misses it by one. The pilots use FL004 alone. Under the frozen multi-station rule, if both stations describe one stretch, Flamengo also fails 2024. Stretch delineation decides this.
- Botafogo is the essay's contrast case and is not yet a routed destination. It needs a reviewed entrance and a stretch definition.
- Praia Vermelha lies outside the frozen bay-mouth transect and is an alternative in both scenarios. Its endpoint is OSM node `6142911327`, where footway `655676263` meets the mapped beach, on the approach from Praça General Tibúrcio via Avenida Pasteur. [Riotur](https://www.riotur.rio/o-que-fazer/praia-vermelha) · [INEA station coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2018/12/Coordenadas-Geogr%C3%A1ficas-das-Esta%C3%A7%C3%B5es-de-Amostragem-Praias.pdf#page=5)

## Flamengo window

The [essay draft](flamengo-essay.md) describes this run: 24 inhabited grid cells (39,056 residents) in a window along the Flamengo waterfront, two destinations, the Flamengo promenade proxy near FL004 and Praia Vermelha.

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
| Rua Corrêa Dutra, Flamengo | 1,749 | 8.6 min | 62.3 min | Newly covered |
| Rua Barão de Itambi, Botafogo | 1,066 | 26.8 min | 38.4 min | Newly covered |
| Rua General Severiano, Botafogo | 302 | 45.9 min | 16.7 min | Already covered |
| Rua Urbano Santos, Urca | 125 | 58.5 min | 8.5 min | Already covered |

At 30 minutes the weighted count rises from 427 to 3,242 under the 2023–2025 baseline and does not change under 2024–2025. The Corrêa Dutra walk (643 m) passes under the two Avenida Infante Dom Henrique carriageways, which are mapped as bridges.

## Bay stations

The [station inventory](../config/bay-stations.csv) records 18 INEA sampling points for 17 named beaches in Rio de Janeiro, Magé, São Gonçalo and Niterói, including two island areas and two outside-bay alternatives. Coordinates locate water sampling from the [January 2019 INEA list](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf). The access field records leads, such as [Niterói's bay waterfront](https://niteroi.rj.gov.br/praias-da-baia/) and the [Magé bulletin on Anil](https://mage.rj.gov.br/wp-content/uploads/BIO/2020/BIO620.pdf#page=1). None is yet a snapped, reviewed entrance.

## Inner-bay stations

From the [official 2023 Magé–São Gonçalo history](https://www.inea.rj.gov.br/wp-content/uploads/2023/11/mage_-sao_goncalo_historico.pdf) and the [PraiasHoje campaign dataset](https://praiashoje.com.br/relatorios/balneabilidade-mage-e-itaguai) (CC BY 4.0). The PDF agrees with the CSV on 28 overlapping records and adds two dates, 28 June and 9 November 2023, unsuitable at all four Magé stations. 2024 and 2025 rely on the CSV. Its 2024 snapshot has ten classified dates per station, while the publisher's summary reports nine.

| Beach | Station | 2023 | 2024 | 2025 | Sparse adverse screen |
| --- | --- | ---: | ---: | ---: | --- |
| Anil | AL0001 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Ipiranga | IN0000 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Mauá | MA0000 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Piedade | PI0001 | 1 / 9 | 0 / 10 | 0 / 9 | Met |
| Luz, São Gonçalo | LZ0000 | Not sampled | No records | No records | Unknown water quality |

No station meets the strict coverage rule in every year. All four Magé stations meet the frozen sparse adverse rule and can enter that restoration scenario once public access and station-to-stretch matches are confirmed. Praia da Luz needs its own source review.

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

Official histories: [Niterói 2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/niteroi_historico-4.pdf) (82 campaigns through 29 December), [Paquetá 2024](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/paqueta_historico-1.pdf) and [2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/paqueta_historico-5.pdf), which agree with the transcription on all 99 Moreninha dates. Every station-year has all four quarters. Piratininga still needs 2023 and 2024 checks for the full baseline.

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

Arariboia reaches Piratininga on foot in about 180 minutes. A straight-line last walk from any modeled terminal takes at least 114 minutes, so no 90-minute trip to that approach exists through these terminals. The counts are shares of start times with no population weights. Bus and car networks could change the comparison.
