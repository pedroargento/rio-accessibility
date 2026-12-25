# Roadmap

Status on 2026-12-25. Study choices are frozen in [`config/study.toml`](../config/study.toml). Pilot evidence is in [pilot results](pilot.md), and the essay structure in the [essay plan](essay-plan.md).

## Immediate priorities

1. Verify the Icaraí and Boa Viagem approaches to the sand. The [six-window run](local-walk.md) attributes the entire mainland 30-minute gain to these two windows. Locate Prainha (DM0000) before estimating a gain for Paquetá.
2. Complete reviews at Ilha do Governador and Ramos, Magé, São Gonçalo and the remaining Niterói waterfront. Check the three municipalities with no recorded beach candidates. Retain their residents regardless of destination eligibility.
3. Obtain a buffered regional street extract and close the 2023–2025 history gaps. Shoreline-only extracts cannot support comparable inland routes. Check population coverage before extending the walking comparison and moving to other modes.

## Where the study stands

| Component | Done | Still local or missing |
| --- | --- | --- |
| Boundaries and population | IBGE 2022 municipal archive with all 22 metro municipalities matched. Grid tiles 26 and 27 pinned. | Only tile 26 is used. The tile list for all 22 municipalities needs a spatial check. |
| Destinations | 85 named candidates, 95 station codes, 58 georeferenced stations and 73 OSM beach outlines (51 linked). | Four desktop-verified entrances, one restricted site and 80 unresolved candidates. Three municipal shoreline gaps and 23 unlinked OSM features. |
| Water quality | Official 2023–2025 counts for Flamengo, Botafogo and Praia Vermelha. Magé 2023–2025, Niterói 2025, Paquetá 2024–2025. | Most beaches lack a full 2023–2025 history. Praia da Luz has no records. Flamengo stretches are undecided. |
| Walking | Flamengo and corridor runs, two-beach entrance sensitivity, five mainland windows and a separate Paquetá reach test. | Local extracts only. No metropolitan network. |
| Ferries | Saturday timetable for Praça XV–Arariboia and Praça XV–Paquetá, and a four-origin walk-plus-ferry comparison. | No population weights. No other transit modes. |
| Essay | Section 1 draft, historical Flamengo maps and three-scenario local walking panels. | Change panel, residents-by-band chart, catchment maps, neighborhood cases and metropolitan totals. |
| Reproducibility | Git, uv lock, pinned manifest with receipts, pytest. | GeoPandas and Shapely support shoreline checks. Pilots write GeoJSON and JSON. Regional GeoParquet and DuckDB work remains pending. |

## Next tasks

Priority 1 is needed for a metropolitan walking result.

| Priority | Task | Done when |
| --- | --- | --- |
| 1 | **Essay opening inputs.** Verify the Botafogo path to the sand, delineate Flamengo stretches using the combined-station sensitivity, and check dated evidence for the Flamengo improvement. | Section 1 can be published without the FL000 caveat. |
| 1 | **Bay shoreline and beach inventory.** Resolve the first review’s name and shoreline conflicts, apply the transect to remaining stretches and check public access across the seven shoreline municipalities. | Every surveyed stretch has a recorded disposition. Each eligible destination has stable beach and segment IDs, an audited public approach and evidence. Gaps, protected stretches and restricted access stay in the inventory. |
| 1 | **Outside-bay alternatives.** Check the Camboinhas and Piratininga station assignments, add Itaipu and Itacoatiara, and extend the Atlantic inventory across plausible routes. | Expanding the inventory or routing buffer again changes results by a measured, small amount. |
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

## Before publishing the repository

- Rewrite the git history so `docs/GUIA_EDITORIAL.md` never appears. It is in the first commit (`44f0f6b`) and is now ignored. Do this before the first push, since a rewrite changes every commit ID.
- Commit the essay plan and draft that the published docs link to.
- Decide how readers get the six pinned OSM extracts: publish the pinned snapshots under ODbL with attribution, or document the re-export and its expected differences.
- Confirm redistribution terms for every source and derived table or figure that ships.
- From a fresh clone, run `uv sync`, acquire the sources and every pilot command, and check that the numbers match.
