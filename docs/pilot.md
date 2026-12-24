# Milestone 1 pilot status

The pilot now has pinned local snapshots, reconciled 2023–2025 station histories for Flamengo and Praia Vermelha, and paired walking runs on real OSM extracts and IBGE cells for small, deliberately chosen footprints. None of these runs is a neighborhood or metropolitan estimate. The study choices for the metropolitan run are frozen in [`config/study.toml`](../config/study.toml) and the [decision log](decisions.md). The walking fixture in `tests/fixtures/walking.json` is invented and carries no estimate for Rio.

## Reproduce the first pass

The project is a uv project with Python 3.12.3 and exact dependency pins in `pyproject.toml` and `uv.lock`. The PDF readers also need Poppler `pdftotext` 24.02.0 on the path.

```sh
uv sync
uv run pytest
uv run python -m rio_accessibility.walking tests/fixtures/walking.json
```

Add `--offline` to `uv run` once the environment is synced and the registry is unreachable.

```sh
mkdir -p data/raw
uv run --no-sync python -m rio_accessibility.acquire > data/raw/acquisition.json
uv run --no-sync python -m rio_accessibility.acquire --from-dir /path/to/downloads ibge-municipalities-rj
```

The manifest accepts exact source IDs as positional arguments. Each successful intake records a checksum, size, archive member names where applicable, and the available retrieval metadata. For HTTP it records the effective URL and response status. A project file copied from a local download is marked as a local import. Cache hits retain the acquisition receipt. The command exits with status 1 if any requested file fails and still reports the other files. Structure verification checks expected members or signatures. Schema, records, spatial coverage and service dates require their own validation. Add an independently recorded `sha256` to the manifest once a file is selected for a reproducible run.

## Input and output contract for walking

The controlled example uses explicit directed arcs with costs in minutes. Origin and entrance connector costs are explicit inputs. Each origin has a resident weight and may be unsnapped. Segments carry bay membership and a resolved reliable, unreliable or unknown baseline. The run uses verified entrances, with known unreliable bay segments added under restoration. The fixture also exercises the exclusion of closed entrances and unknown-baseline segments.

Walking output includes selected entrance IDs, route status, thresholds, totals, the resolved and full denominators as shares, and a newly served range for unsnapped origins. A route beyond the reporting horizon is distinguished from graph disconnection. This first version uses JSON to verify the routing contract independently of geospatial packages. The real-data pilot will need a GeoParquet adapter, graph construction and validation maps. A real run must build arc costs and connectors from reviewed geometries, and derive segment eligibility from checked campaigns.

## Acquisition and destination gates

| Area | Candidate | Current evidence and next validation |
| --- | --- | --- |
| West shore | Flamengo or Botafogo | Match stations in the 2025 history to independently reviewed shoreline stretches and entrances. Add 2023–2024 or revisit the proposed period based on coverage. |
| East shore | Icaraí or São Francisco | Verify Niterói feature records and the dated official campaign histories. Station coordinates require a separate entrance audit. |
| Island | Paquetá, with Moreninha or Tamoios as candidates | Browser inspection identified both station codes in the mirrored 2026 history. Obtain histories within the baseline period and audit local pedestrian access and separation from mainland routes. |
| Inner bay | Mauá, Magé | Historical inventory establishes a lead. Confirm current beach extent and public access, then determine whether dated station observations exist. |
| Atlantic | Copacabana or Piratininga | Validate coastline segmentation and competing public entrances. Confirm common-period status coverage. |

All nine URLs in the starter manifest initially failed DNS resolution from the workspace. Network access worked on the evening of 2026-12-24, when the INEA 2023 history was fetched with the acquisition command and the uv lock was resolved. The manually supplied boundary, grid, INEA and Flamengo OSM files have since been imported and pinned in the manifest. Grid tile 26 has been verified for the Flamengo screen. A complete metropolitan tile list still needs to be checked against the confirmed study geometry. The manually supplied corridor snapshot supports the four reviewed representative origins. A larger routing buffer and destination inventory are needed before extrapolation. The two mirrored INEA PDFs can be inspected through the browser as described in the [data audit](data-sources.md).

## Manual intake on 2026-12-24

The cached originals and their receipts are in `data/raw/`. The two original files are also present in `data/`. The [manifest](../config/sources.toml) pins the SHA-256 of each local snapshot.

- **IBGE municipal boundaries.** All five archive members passed ZIP integrity checks. The DBF has 92 unique seven-character `CD_MUN` values plus municipality name, state and reported area. The shapefile index matched all 92 polygon records, and all 22 statutory metro municipality names matched. Attributes are UTF-8. The source CRS is geographic SIRGAS 2000 (EPSG:4674), with shapefile x/y ordered longitude/latitude. Geometry validity and the metro dissolve remain for spatial ingestion.
- **INEA 2025 classification history.** Both pages yielded searchable text using Poppler `pdftotext -layout` 24.02.0. The first page has 36 date columns and the second has 27. Spot checks using the printed campaign headers found that on January 2, `FL000` and `FL004` were classified suitable, while `BT000` and `BT001` were classified unsuitable. The July 30 cell for Vidigal (`VD000`) says `Não Realizada`, which must carry a missing classification. On Leblon, the beach name spans station rows in the PDF layout. These checks establish that dates and point statuses can be extracted from this snapshot. Multi-year eligibility and the mapping to public entrances remain open.

## Flamengo population grid intake

Both manually supplied grid archives passed ZIP integrity and member checks. Their checksums and original URLs are pinned in the manifest. The indexed polygon counts are 489,160 for tile 26 and 2,849 for tile 27. The source WKT declares geographic SIRGAS 2000. The tables contain the expected `ID_UNICO`, `QUADRANTE`, `TOTAL` and `TOTAL_DOM` fields.

A screening box around Flamengo (west −43.178, south −22.941, east −43.165, north −22.919) returned 99 grid-cell bounding-box intersections from tile 26 and none from tile 27. This is a source coverage check. The origin sample still needs a precise geometry clip, land-side representative points, and reviewed connectors. The first Flamengo map export exceeded the OSM API's node limit in a manual browser attempt. The manifest now requests a smaller box around the Corrêa Dutra approach (west −43.177, south −22.932, east −43.169, north −22.925). The INEA station location anchors the search. The pilot uses the promenade endpoint as a provisional destination, with entrance position to be tested for sensitivity. [INEA station coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf#page=4)

## Flamengo mapped walking trace

The manually supplied OSM snapshot was imported on 2026-12-24 and pinned in the manifest. Its declared bounds match the smaller request. It contains 5,776 nodes, 623 ways and 199 relations.

A first exploratory trace used shared OSM nodes, walkable highway tags, explicit access and direction tags, and straight-line geodesic lengths along the mapped ways. It starts on Rua Corrêa Dutra at node `5300230184`, contained in IBGE cell `200ME61134N87578`, and ends on the shoreline path at node `335714421`. The ordered way IDs are `5136170`, `1348034647`, `228343612`, `30420406`, `29727268`, `30420415` and `372935991`. The two Avenida Infante Dom Henrique carriageways that cross the trace in plan view are both tagged as bridges at layer 1. The trace uses the paths beneath and does not route along those carriageways.

The mapped length is 643 m, approximately 8.6 minutes at 4.5 km/h before any origin or beach entrance connectors. The cell contains 1,749 residents. That census count describes the whole cell and is not assigned to this single test route. The promenade endpoint represents this stretch for the pilot. The route length measures the walk to that proxy endpoint. The local trace is in `data/derived/flamengo-scout-route.geojson`. Geometries are based on © OpenStreetMap contributors. [OSM attribution and license](https://www.openstreetmap.org/copyright)

### Rebuild the scout route and bulletin check

Run from the project root with Poppler `pdftotext` 24.02.0, the Python version pinned by the project, and the three pinned inputs in `data/raw/`.

```sh
uv run --offline --no-sync python -m rio_accessibility.flamengo
```

The command replays the selected OSM ways and writes `flamengo-scout-route.geojson` and `flamengo-2025-screen.json` in `data/derived/`. The origin cell and population are recorded from the earlier IBGE point-in-polygon check. The command verifies the grid snapshot checksum and reuses that recorded association. It checks the PDF station row widths against the manually inspected page headers.

At FL004, 57 of 63 published 2025 classifications were suitable (90.5%). This clears the fraction screen for the one observed year. This standalone check only describes 2025. The separate multi-year screen below tests the provisional baseline.

### Reconcile the 2023–2025 station baseline

Run `uv run --offline --no-sync python -m rio_accessibility.flamengo --baseline` after importing the Relevos CSV and the INEA 2023 and 2024 PDFs. The extra output is `data/derived/flamengo-baseline-screen.json`.

| Year | Suitable / classified | Share | Evidence |
| --- | ---: | ---: | --- |
| 2023 | 34 / 93 | 36.6% | INEA final 2023 history (upload of 28 December 2023, campaigns through 27 December) agrees with the transcription. |
| 2024 | 77 / 96 | 80.2% | INEA PDF. Added its January 2 suitable classification, absent from the CSV. January 30 is blank in the PDF and absent from the CSV. |
| 2025 | 57 / 63 | 90.5% | Relevos CSV totals agree with the INEA history. |

All three years have classified observations in each quarter. The 2023 share fails the 80% threshold, so the station baseline is unreliable. INEA re-uploads each year's history as campaigns accumulate. Earlier 2023 uploads end on 21 December or before and give 33 / 92, so the manifest pins the final upload.

Flamengo's second station, FL000, gives 31 / 93 (33.3%) in 2023, 76 / 96 (79.2%) in 2024 and 53 / 63 (84.1%) in 2025 in the same official files. Its 2024 share is just under the rule. The pilot uses FL004 alone. Under the frozen multi-station rule, or if FL000 marks a separate stretch, Flamengo also fails the 2024–2025 reference period. The zero gain reported below for that period depends on the single-station choice and must be revisited when the Flamengo stretches are delineated. The 2024 PDF reconciliation confirms aggregate status counts. The January 2 and January 30 checks used the PDF's word coordinates. The CSV also has an impossible FL004 date, April 31, 2021, outside the pilot window. This reinforces the need to validate dates before using the broader transcription. No paired accessibility estimate follows from this station check alone. [Relevos dataset](https://relevos.com.br/wp-content/uploads/2026/12/relevos-balneabilidade-dados.csv) · [INEA 2024 history](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/barra_e_zona_sul_historico-4.pdf)

## Atlantic comparison — Praia Vermelha

Praia Vermelha in Urca is the provisional comparison outside the bay treatment area. Use the beach approach from Praça General Tibúrcio via Avenida Pasteur. The INEA water sampling point `VR000` locates the monitored stretch. Snap a land-side endpoint at the public approach after checking the walking map. [Rio tourism listing](https://www.riotur.rio/o-que-fazer/praia-vermelha) · [Rio Film Commission access description](https://www.riofilmcommission.com/locacoes/praia-vermelha/) · [INEA station coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2018/12/Coordenadas-Geogr%C3%A1ficas-das-Esta%C3%A7%C3%B5es-de-Amostragem-Praias.pdf#page=5)

| Year | Suitable / classified | Share |
| --- | ---: | ---: |
| 2023 | 93 / 93 | 100.0% |
| 2024 | 88 / 96 | 91.7% |
| 2025 | 59 / 63 | 93.7% |

All four quarters are represented in each year. All three years reconcile with the official-history PDFs. As at Flamengo, the 2024 transcription omits a suitable January 2 result and has no January 30 result, which is blank in the PDF. Praia Vermelha clears the provisional reliability rule and is a candidate in both scenarios. Flamengo enters the restored scenario under the provisional baseline rule. The two-beach run requires a connected network and reviewed endpoints.

The command with `--baseline` writes `data/derived/praia-vermelha-baseline-screen.json`. The source manifest pins the successful manually exported Overpass corridor snapshot, with OSM base timestamp 2026-12-24T21:01:05Z. The [saved Overpass query](../config/flamengo-vermelha.overpassql) can be run in [Overpass Turbo](https://overpass-turbo.eu/) and exported using **Export → raw OSM data → download**. A new live export is a new snapshot and will have its own checksum. [Overpass Turbo export documentation](https://wiki.openstreetmap.org/wiki/Overpass_turbo)

## First two-beach walking comparison

Run from the project root with the pinned inputs in `data/raw/`. The outputs are `flamengo-vermelha-comparison.json` and `flamengo-vermelha-routes.geojson` in `data/derived/`.

```sh
uv run --offline --no-sync python -m rio_accessibility.corridor
```

| Representative origin | Cell residents | To Flamengo | To Praia Vermelha | Within 30 minutes after restoration |
| --- | ---: | ---: | ---: | --- |
| Rua Corrêa Dutra, Flamengo | 1,749 | 8.6 min | 62.3 min | Newly covered |
| Rua Barão de Itambi, Botafogo | 1,066 | 26.8 min | 38.4 min | Newly covered |
| Rua General Severiano, Botafogo | 302 | 45.9 min | 16.7 min | Already covered |
| Rua Urbano Santos, Urca | 125 | 58.5 min | 8.5 min | Already covered |

At 30 minutes the resident-weighted count rises from 427 to 3,242 in these four deliberately selected cells, a difference of 2,815. The shorter 2024–2025 baseline yields zero gain because both stations clear the rule in those years and both destinations start eligible. The contrast quantifies dependence on the study period for this sample.

The route uses shared OSM nodes, the frozen standard pedestrian profile and 4.5 km/h with no off-network connectors. Replacing the earlier custom filter with that profile on 2026-12-24 shortened some routes by up to 0.7 minutes and left every count unchanged. The IBGE population weight comes from the polygon containing each representative street node. Flamengo uses the documented promenade proxy and Praia Vermelha uses node `6142911327`, where footway `655676263` meets the mapped beach. The route check reproduced the Flamengo scout walk and verified costs against the mapped path lengths and straight-line lower bounds. Under the assumed speed, even the straight-line distances to Praia Vermelha from the two gaining origins exceed 30 minutes. The 62-minute route is available in the path diagnostics and falls outside the 60-minute scenario reporting horizon.

The sample omits other beaches, travel modes and variation within cells. It cannot estimate either neighborhood-wide or metropolitan gains. Some mapped major roads use explicit pedestrian permission or sidewalk tags. A broader pilot should test alternative network filters, walking speeds and destinations. Geometries are based on © OpenStreetMap contributors. [OSM attribution and license](https://www.openstreetmap.org/copyright)

## Transit coverage to check

| Operator or mode | Coverage to check | Date evidence and status |
| --- | --- | --- |
| SMTR conventional buses and BRT | Rio municipality | Aug 2026 snapshot reported by Transitland. Current endpoint not retrieved locally. Saturday calendars and frequencies pending. |
| TransNit and TransOceânico | Niterói | March 2026 request-based snapshots documented. Joint operating periods and access pending. |
| Intermunicipal bus and other municipal operators | Cross-municipality corridors and local feeders | Historical Fetranspor material is a lead. Current matching schedules pending. |
| Ferries | Rio–Niterói and Paquetá | Routes and official times require review. No compatible public GTFS validated. |
| MetrôRio, suburban rail and VLT | Metro and local rail corridors | Current matched GTFS pending. |

Operator and source evidence is linked in the [data audit](data-sources.md). The transit gate remains open until actual files can be checked for service and transfers on a common date.
