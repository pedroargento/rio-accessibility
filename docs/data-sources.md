# Data sources

Status on 2026-12-25. **Pinned** sources have a local snapshot in `data/raw/` with its SHA-256 in the [source manifest](../config/sources.toml) and an acquisition receipt. **Pending** sources are listed in the manifest or below without a snapshot yet. Intake checks for pinned files are in [pilot results](pilot.md#acquisition). Redistribution terms are unverified for every source unless stated, so raw files and derived tables stay out of version control.

## Local data folder

`data/` stays out of version control. Its layout:

| Folder | Contents |
| --- | --- |
| `data/raw/` | Pinned snapshots named in the [manifest](../config/sources.toml), each with a `.receipt.json`. Nothing else. |
| `data/incoming/` | New downloads waiting for review. Pin with `uv run python -m rio_accessibility.acquire --from-dir data/incoming <source-id>` after adding a manifest entry, then delete the download. Rename files locally when INEA reuses a filename across years. |
| `data/archive/` | Retired or superseded snapshots: the original Flamengo scout extract, and an earlier export of the Ilha do Governador and Ramos extract that differs from the pinned one only in its timestamp. |
| `data/logs/acquisition/` | Saved acquisition reports. Redirect the acquisition command's output here. |
| `data/derived/` | Pipeline outputs. Safe to delete and regenerate. |

## Inputs for the six-window run

The [walking analysis](local-walk.md) uses the 17 snapshots below,
including the sources read while rebuilding the inventory and checking
station histories. It routes over the three street extracts. The shore
extracts and the South Zone and Niterói beach outlines support the
inventory. The coastline closes the bay for the bay-side test.

To import exact copies with their manifest filenames, replace the directory
below with the folder containing the snapshots. A new Overpass export can
differ from the pinned snapshot. Record and review any replacement separately.

```sh
uv run python -m rio_accessibility.acquire --from-dir /path/to/snapshots \
  ibge-grid-26 relevos-bathing-campaigns \
  inea-west-atlantic-2023 inea-west-atlantic-2024 inea-west-atlantic-2025 \
  inea-mage-sao-goncalo-2023 inea-niteroi-2025-december \
  inea-paqueta-2024-december inea-paqueta-2025-december \
  osm-flamengo-vermelha-corridor osm-bay-ferry-walk-links osm-niteroi-piratininga-walk \
  osm-shore-ilha-ramos osm-shore-mage-paqueta osm-shore-sao-goncalo \
  osm-beaches-south osm-bay-coastline \
  inea-niteroi-2023-december inea-niteroi-2024-december
```

Municipal boundaries, grid tile 27 and the Magé transcription are pinned
for other checks. The tract polygons, census totals and Niterói Plano Diretor are pinned for
the population and case units. Pending manifest entries cover the income
table and dictionary, INEA raw workbook, SMTR timetable and OSM ferry query.
Running acquisition without IDs requests every entry. Regional street coverage
and missing years of official histories remain separate acquisition needs.

## Population and boundaries

| Source | Status | Notes and open checks |
| --- | --- | --- |
| IBGE 2022 statistical grid, [ZIP index](https://geoftp.ibge.gov.br/recortes_para_fins_estatisticos/grade_estatistica/censo_2022/grade_estatistica/) · [methodological notes and tile map](https://geoftp.ibge.gov.br/recortes_para_fins_estatisticos/grade_estatistica/censo_2022/Notas_metodologicas_grade_estatistica_2022.pdf#page=13) | Tiles 26 and 27 pinned | Census reference year 2022, released June 2025. 200 m urban and 1 km rural cells with `ID_UNICO`, `QUADRANTE`, `TOTAL` and `TOTAL_DOM`. Tile 26 alone covers the 22 municipalities; sums reconcile with SIDRA table 4709 within 0.5% per municipality ([check](pilot.md#metropolitan-population--2026-12-25)). |
| IBGE municipal boundaries 2022, [ZIP index](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2022/UFs/RJ/) | Pinned | Select the 22 municipalities in [LC 184/2018, Article 1](https://www.rj.gov.br/irm/sites/default/files/2023-04/lei-complementar-184.pdf). The 2023 municipal product states CC BY 4.0-compatible terms ([IBGE](https://www.ibge.gov.br/biblioteca/visualizacao/livros/liv102152.pdf#page=10)). Confirm the 2022 archive notice. |
| IBGE 2022 tract polygons, [ZIP index](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_de_setores_censitarios__divisoes_intramunicipais/censo_2022/setores/shp/UF/?C=N%3BO%3DD) | Pinned 2026-12-25 | State file `RJ_setores_CD2022.zip`, members dated 2024-11-11. Carries district and neighbourhood names used to build the [case units](pilot.md#case-units--2026-12-25). |
| IBGE 2022 tract aggregates and earnings of the household reference person, [release page](https://www.ibge.gov.br/estatisticas/sociais/populacao/22827-censo-demografico-2022.html?edicao=41852&t=downloads) | Pending | Earnings release added May 2026, with its dictionary in the manifest. Tracts without residents can be absent. The indicator choice is open ([decisions](decisions.md)). |

## Beaches, water quality and streets

| Source | Status | Notes and open checks |
| --- | --- | --- |
| INEA bathing histories, [publication page](https://www.inea.rj.gov.br/ar-agua-e-solo/balneabilidade-das-praias/) | South Zone 2023–2025, Niterói 2023–2025, Magé–São Gonçalo 2023 and 2025, Paquetá 2024–2025 pinned | Official bulletin classifications by station and campaign, published as PDFs that INEA re-uploads during each year. Pin the final upload of each year, and rename locally when INEA reuses a filename across years. The 2025 South Zone file is INEA's history as mirrored by Relevos. Ilha do Governador and Ramos have no published history for 2023–2025; their campaigns are classified from the raw-count workbook (`inea-raw-2026-10`, see the decision log). Other gaps do not affect any beach's baseline status ([pilot results](pilot.md#niterói-and-paquetá-across-the-baseline--2026-12-25)). The 2026 South Zone and Niterói histories are pinned but outside the frozen window, so no pipeline reads them. A dataset reuse license was not located. |
| Secondary transcriptions: [Relevos](https://relevos.com.br/wp-content/uploads/2026/12/relevos-balneabilidade-dados.csv) and [PraiasHoje](https://praiashoje.com.br/relatorios/balneabilidade-mage-e-itaguai) (CC BY 4.0) | Pinned | Used only where reconciled with official histories, or where no official file was obtained (Magé 2024). Known errors are listed in [pilot results](pilot.md). |
| INEA raw bacteriology workbook and annual PBP | Pending | The [raw workbook](https://www.inea.rj.gov.br/wp-content/uploads/2026/10/Dados-brutos_Praias_Portal-atualiz.-22-10-26.xlsx) holds assay values from 2005. The [PBP report](https://www.inea.rj.gov.br/wp-content/uploads/2026/03/Percentual-de-Boletins-Pr%C3%B3prios-ERJ-2025.final_-1.pdf) gives annual shares with at least 10 bulletins. Use for cross-checks only. The study uses official classifications. |
| INEA station coordinates, [January 2019 list](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf#page=5) | Transcribed to [`config/bay-stations.csv`](../config/bay-stations.csv) | Decimal coordinates given as latitude then longitude. Check moves and code changes against bulletin text. Niterói also publishes an [INEA bulletin point layer](https://geo.niteroi.rj.gov.br/arcgis/rest/services/Aplicacoes/AplicacaoINEA/FeatureServer/layers) in EPSG:31983. |
| Beaches and entrances | [Candidate register](../config/beaches.csv) and [review evidence](bay-analysis.md#destination-inventory) | No public registry of bay beach geometry and entrances was found. Use OSM beach and footpath topology, station maps and municipal evidence, and record each entrance with evidence. The [OSM beach tag](https://wiki.openstreetmap.org/wiki/Tag%3Anatural%3Dbeach) describes a landform. Federal law sets public beach access with exceptions ([Law 7,661, Article 10](https://planalto.gov.br/ccivil_03/leis/l7661.htm)). A [historical bay beach inventory](https://www.unirio.br/reitoria-2/ccbs/ecoturismo/produtos-dissertacoes-e-producao-tecnica/dissertacoes/2016/analise-do-historico-de-balneabilidade-das-praias-da-baia-de-guanabara-rio-de-janeiro-brasil-de-2000-a-2017-luiz-affonso-de-paula-junior-rio-de-janeiro-2018#page=20) gives leads. |
| OpenStreetMap | Three pilot and three [shoreline extracts](bay-analysis.md#destination-inventory) pinned; [Geofabrik Sudeste](https://download.geofabrik.de/south-america/brazil/sudeste.html) 1 January 2026 snapshot pinned 2026-12-25 | Small Overpass exports from the saved queries in `config/` for the pilots. The metropolitan network uses `sudeste-260101.osm.pbf` (MD5 checked against Geofabrik), a permanent yearly snapshot clipped to the 22 municipalities plus 5 km ([regional walking network](pilot.md#regional-walking-network--2026-12-25)). ODbL: credit OpenStreetMap contributors and assess share-alike obligations for published derived databases ([license](https://www.openstreetmap.org/copyright)). |

## Public transport

| Candidate | Status | Notes and open checks |
| --- | --- | --- |
| Rio SMTR GTFS, municipal buses and BRT, [endpoint](https://dados.mobilidade.rio/gtfs/schedule) | Pinned 2026-12-25 | Mutable endpoint, so a later download may fail its checksum ([reproducing](reproducing.md#without-the-release-assets)). Transitland reports an August 2026 snapshot with calendar dates through 2026-12-31 and extensive `frequencies.txt` use ([Transitland](https://www.transit.land/data/feeds/f-rioonibus~br)). CC BY 4.0 is reported for 2026, CC BY-NC 4.0 in an older catalog record ([SMTR item](https://www.data.rio/datasets/8ffe62ad3b2f42e49814bf941654ea6c/about)). Capture the publisher's terms for the exact file. |
| Niterói buses, TransNit and TransOceânico | Pending | March 2026 snapshots documented by [NetMob](https://github.com/lprm-ufes/Netmob2026/blob/main/README_GTFS.md), with request-based access. Seek an issuer download. Do not merge overlapping dated schedules. |
| Ferries, [Barcas Rio](https://barcasrio.com.br/linhas-horarios-e-tarifas/) | Reviewed timetable sample in [`config/ferry-saturday.toml`](../config/ferry-saturday.toml) | Saturday morning sample for Praça XV–Arariboia and Praça XV–Paquetá. No validated public GTFS. |
| Intermunicipal buses, MetrôRio, SuperVia, VLT and other municipal operators | Not located | No jointly dated public feeds found. Leads: historical Fetranspor GTFS ([Transitland archive](https://github.com/transitland/transitland-atlas/blob/main/feeds/dadosabertos2.rio.rj.gov.br.dmfr.json)), [UFF catalog](https://portaldados.ppgau.uff.br/dataset/transporte-publico-gtfs), and the regulator's [open-data plan](https://www.agetransp.rj.gov.br/informacoes-gerais/plano-de-dados-abertos#page=5). Run the [GTFS validator](https://gtfs-validator.mobilitydata.org/) on every feed and check service on the modeled date. |
