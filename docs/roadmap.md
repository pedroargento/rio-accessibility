# Roadmap

Status on 2026-12-24. Study choices are frozen in [`config/study.toml`](../config/study.toml). Pilot evidence is in [pilot results](pilot.md), and the essay structure in the [essay plan](essay-plan.md).

## Where the study stands

| Component | Done | Still local or missing |
| --- | --- | --- |
| Boundaries and population | IBGE 2022 municipal archive with all 22 metro municipalities matched. Grid tiles 26 and 27 pinned. | Only tile 26 is used. The tile list for all 22 municipalities needs a spatial check. |
| Destinations | 18 INEA sampling points at 17 beaches. Frozen bay-mouth transect and destination classes. | Two reviewed endpoints (Flamengo proxy, Praia Vermelha). No bay-wide shoreline inventory or entrance registry. |
| Water quality | Official 2023–2025 counts for Flamengo, Botafogo and Praia Vermelha. Magé 2023–2025, Niterói 2025, Paquetá 2024–2025. | Most beaches lack a full 2023–2025 history. Praia da Luz has no records. Flamengo stretches are undecided. |
| Walking | Standard pedestrian profile, tested routing, Flamengo window and corridor runs. | Local extracts only. No metropolitan network. |
| Ferries | Saturday timetable for Praça XV–Arariboia and Praça XV–Paquetá, and a four-origin walk-plus-ferry comparison. | No population weights. No other transit modes. |
| Essay | Section 1 draft and travel-time maps. | Change panel, residents-by-band chart, catchment maps, neighborhood cases and metropolitan totals. |
| Reproducibility | Git, uv lock, pinned manifest with receipts, pytest. | Pilot code still uses GeoJSON and hand-written readers. GeoPandas, GeoParquet and DuckDB are installed but unused. |

## Next tasks

Priority 1 is needed for a metropolitan walking result.

| Priority | Task | Done when |
| --- | --- | --- |
| 1 | **Essay opening inputs.** Botafogo as a destination with a reviewed entrance, Flamengo stretches with the multi-station rule, and a dated source for the Flamengo improvement. | Section 1 can be published without the FL000 caveat. |
| 1 | **Bay shoreline and beach inventory.** Apply the frozen transect and survey the mainland and islands of the seven shoreline municipalities, starting with Magé and Niterói, then Duque de Caxias, Guapimirim, Itaboraí and São Gonçalo. | Every surveyed stretch has a recorded disposition. Each eligible destination has stable beach and segment IDs, an audited public approach and evidence. Gaps, protected stretches and restricted access stay in the inventory. |
| 1 | **Outside-bay alternatives.** Extend beyond Praia Vermelha and Piratininga to the Atlantic beaches plausible within the routing horizon. | Expanding the inventory or routing buffer again changes results by a measured, small amount. |
| 1 | **Common INEA baseline.** 2023–2025 histories for the destination list. Priorities: Niterói 2023–2024, Paquetá 2023, Ilha do Governador and Ramos, São Gonçalo, missing inner-bay campaigns, and Magé 2024–2025 against official records. | Each campaign stored with date, station, original status and source, with duplicates, gaps and disagreements audited. |
| 1 | **Regional population and walking network.** Grid tiles for all 22 municipalities, reconciled with published totals. One buffered OSM network with the frozen profile. Move inputs to GeoParquet. | Weights reconcile within documented tolerances. Route coverage is reported by resident weight and municipality. Pilot results reproduce. |
| 1 | **Case-selection rule.** Freeze the rule for the essay's neighborhood cases. | Logged in the decision log before the metropolitan estimate is inspected. |
| 2 | **Transit coverage.** Dated GTFS or operator schedules for buses, rail, metro, VLT and ferries on the chosen Saturday. | Each operator and mode inventoried, with cross-bay and island trips tested and partial coverage reported. |
| 2 | **Driving and cost.** Road routing to legal road approaches, fares, tolls and vehicle costs. | Driving time and round-trip road costs reported separately from transit time and fares. |
| 2 | **Distribution and sensitivity.** The frozen sensitivities, and the tract indicator if income groups are reported. | Headline tables with matched denominators, unresolved residents and the realized/remaining split. |
| 3 | **Publication.** Figures per the essay plan, methods note, redistribution terms and attributions. | A clean run reproduces every number and map from the pinned inputs. |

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
