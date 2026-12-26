# Roadmap

Status on 2026-12-25. Study choices are frozen in [`config/study.toml`](../config/study.toml). Pilot evidence is in [pilot results](pilot.md), and the essay structure in the [essay plan](essay-plan.md).

## Immediate priorities

1. Check the promenade approaches against aerial imagery, starting with Icaraí, Flechas and Boa Viagem, which provide almost the whole [six-window](local-walk.md) gain. Register the five Piratininga stairways. Add Leme's station and history, and locate Prainha (DM0000) before estimating a gain for Paquetá.
2. Complete reviews at Ilha do Governador and Ramos, Magé, São Gonçalo and the remaining Niterói waterfront. Check the three municipalities with no recorded beach candidates. Retain their residents regardless of destination eligibility.
3. Obtain a buffered regional street extract and close the 2023–2025 history gaps. Shoreline-only extracts cannot support comparable inland routes. Check population coverage before extending the walking comparison and moving to other modes.

## Where the study stands

| Component | Done | Still local or missing |
| --- | --- | --- |
| Boundaries and population | IBGE 2022 municipal archive with all 22 metro municipalities matched. Grid tiles 26 and 27 pinned. | Only tile 26 is used. The tile list for all 22 municipalities needs a spatial check. |
| Destinations | 85 named candidates, 58 georeferenced stations and 53 linked OSM beach outlines, all consistent with the closed-bay test. Four verified entrances and nine provisional promenade beaches. | Imagery checks for the promenade tier. 32 candidates without an outline and 37 unlinked OSM features. Three municipal shoreline gaps. |
| Water quality | Official 2023–2025 for the South Zone and Niterói. Magé 2023 and 2025 official, 2024 transcribed. Paquetá 2024–2025. Every monitored beach outside Ilha do Governador and Ramos has a settled baseline status. | Ilha do Governador and Ramos, 2023–2025: 2025 first, since one failing year settles a beach. About 30 beaches have no station and count as unsafe at baseline by assumption. Flamengo stretches are undecided. |
| Walking | Flamengo and corridor runs, two-beach entrance sensitivity, five mainland windows and a separate Paquetá reach test. | Local extracts only. No metropolitan network. |
| Ferries (later transit work) | Saturday timetable for Praça XV–Arariboia and Praça XV–Paquetá, and a four-origin walk-plus-ferry comparison. Not used by the walking estimate. | No population weights. No other transit modes. |
| Essay | Section 1 draft, historical Flamengo maps and three-scenario local walking panels. | Change panel, residents-by-band chart, catchment maps, neighborhood cases and metropolitan totals. |
| Reproducibility | Git, uv lock, pinned manifest with receipts, pytest. | GeoPandas and Shapely support shoreline checks. Pilots write GeoJSON and JSON. Regional GeoParquet and DuckDB work remains pending. |

## Next tasks

Priority 1 is needed for a metropolitan walking result.

| Priority | Task | Done when |
| --- | --- | --- |
| 1 | **Essay opening inputs.** Verify the Botafogo path to the sand, delineate Flamengo stretches using the combined-station sensitivity, and check dated evidence for the Flamengo improvement. | Section 1 can be published without the FL000 caveat. |
| 1 | **Bay shoreline and beach inventory.** Resolve the first review’s name and shoreline conflicts, apply the transect to remaining stretches and check public access across the seven shoreline municipalities. | Every surveyed stretch has a recorded disposition. Each eligible destination has stable beach and segment IDs, an audited public approach and evidence. Gaps, protected stretches and restricted access stay in the inventory. |
| 1 | **Outside-bay alternatives.** Check the Camboinhas and Piratininga station assignments, add Itaipu and Itacoatiara, and extend the Atlantic inventory across plausible routes. | Expanding the inventory or routing buffer again changes results by a measured, small amount. |
| 1 | **Common INEA baseline.** All 85 candidates screened and labelled measured or assumed ([destination screen](pilot.md#destination-screen--2026-12-25)); no bay beach passes. Long beaches are split into station segments. Remaining: Ilha do Governador and Ramos histories, 2025 first, and coordinates for IP010 and BD011. | Each campaign stored with date, station, original status and source, with duplicates, gaps and disagreements audited. |
| 1 | **Regional population and walking network.** Population done: tile 26 covers all 22 municipalities, within 0.09% of the census ([metropolitan population](pilot.md#metropolitan-population--2026-12-25)). Regional network built from the pinned 1 January 2026 Geofabrik snapshot ([regional walking network](pilot.md#regional-walking-network--2026-12-25)); routing reproduces the pilot windows ([routing check](pilot.md#routing-on-the-regional-network--2026-12-25)); first metropolitan run done ([estimate](pilot.md#metropolitan-walking-estimate--first-run-2026-12-25)); first driving run done ([driving](pilot.md#metropolitan-driving-estimate--first-run-2026-12-25)); first transit run for Rio residents done ([transit](pilot.md#transit-estimate-for-rio-residents--first-run-2026-12-25)). Remaining: evidence for the documented-barrier layer, the walking-speed and profile sensitivities, and the outlines missing from the snapshot. Move inputs to GeoParquet. | Weights reconcile within documented tolerances. Route coverage is reported by resident weight and municipality. Pilot results reproduce. |
| 1 | **Case boundaries.** Built from IBGE tracts ([case units](pilot.md#case-units--2026-12-25)). Paquetá dropped as a case (below the minimum). Remaining: check the Rio region lists against the city portal. | Every case unit has a pinned boundary or a reported fallback to its municipality. |
| 2 | **Transit coverage.** Rio residents only. SMTR bus and BRT feed pinned; Metro, VLT and train schedules built from OSM routes with assumed Saturday headways and speeds ([`config/transit-rail.toml`](../config/transit-rail.toml)), reported as central, optimistic and pessimistic runs; Barcas from the pinned timetable. | Each operator and mode inventoried, with cross-bay and island trips tested and partial coverage reported. |
| 2 | **Driving and cost.** Road routing to legal road approaches, fares, tolls and vehicle costs. | Driving time and round-trip road costs reported separately from transit time and fares. |
| 2 | **Distribution and sensitivity.** The frozen sensitivities, and the tract indicator if income groups are reported. | Headline tables with matched denominators, unresolved residents and the realized/remaining split. |
| 3 | **Publication.** Figures per the essay plan, methods note, redistribution terms and attributions. | A clean run reproduces every number and map from the pinned inputs. |

## Future improvements and contributions

These would improve the estimate and are good places for outside help.
Each replaces a documented assumption with data; the pipeline already
reads the inputs they would supply.

| Improvement | What it replaces | How to contribute |
| --- | --- | --- |
| **Official rail and metro timetables.** Saturday departures for MetrôRio Lines 1, 2 and 4, VLT 1–4 and every TrensRJ branch, ideally as a validated GTFS feed. | The assumed headways and commercial speeds in [`config/transit-rail.toml`](../config/transit-rail.toml), now reported as a range. | Publish or point to a GTFS feed, transcribe dated timetables from the operators' planners or apps with their source, or file a Lei de Acesso à Informação request to the state transport secretariat and MetrôRio and share the answer. |
| **Intermunicipal and Niterói/São Gonçalo buses.** | Their absence, which limits transit to Rio residents. | A GTFS feed for DETRO/RJ lines or the Niterói and São Gonçalo municipal systems. |
| **Ilha do Governador and Ramos bathing histories.** | The assumption that these beaches fail today: about 260,000 residents of the walking gain and about a million of the transit gain, most through Praia de Ramos (station RM0000). | Locate the INEA history files for these stations. |
| **Beach access evidence.** | The 20 m street-access rule where walls, fences or private land block the sand. | Dated imagery or site checks of approaches, recorded in `config/access-barriers.csv`. |
| **Planning-area boundaries for Rio.** | Reporting Rio as one municipality in the driving results. | Pin the official *Áreas de Planejamento* boundaries. |

## Pipeline architecture

One local uv project with four stages, each a small Python entry point:

1. **Acquire** pinned releases into `data/raw/` with the manifest and receipts.
2. **Normalize** cells, boundaries, tracts, campaigns, segments and entrances with GeoPandas and Shapely into GeoParquet (spatial) and Parquet (tables), with CRS, stable string keys, source and explicit missingness. Use DuckDB Spatial for joins and summaries where it simplifies the work.
3. **Route** on a cached foot graph tied to the network checksum and routing settings. Route results carry origin ID, selected beach and entrance, mode, time, graph version and status.
4. **Report** resident-weighted metrics, tables and figures, with the run configuration and manifest archived alongside each result. Checks run in pytest.

## Milestones

- **Milestone 1, pilot (current).** Exits when a fresh run from the pinned inputs reproduces the pilot tables, audited paths and coverage checks, and the open choices above are logged.
- **Milestone 2, metropolitan study.** Complete the destination inventory and run the walking study across the 22 municipalities, then public transport, car and cost comparisons where coverage supports them.
- **Milestone 3, publication.** Review interpretation and uncertainty, build the figures in the [essay plan](essay-plan.md), and publish the essay, methods and code with permitted data and attribution.

## Before publishing the repository

- Rewrite the git history so `docs/GUIA_EDITORIAL.md` never appears. It is in the first commit (`44f0f6b`) and is now ignored. Do this before the first push, since a rewrite changes every commit ID.
- Commit the essay plan and draft that the published docs link to.
- Decide how readers get the six pinned OSM extracts: publish the pinned snapshots under ODbL with attribution, or document the re-export and its expected differences.
- Confirm redistribution terms for every source and derived table or figure that ships.
- Commit the final essay figures, or replace the doc links to `data/derived/`, which git ignores. `flamengo-essay.md`, `local-walk.md`, `pilot.md` and `bay-analysis.md` link there.
- From a fresh clone, run `uv sync`, acquire the sources and every pilot command, and check that the numbers match.
