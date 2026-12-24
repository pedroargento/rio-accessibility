# Roadmap

## Milestone 0 feasibility assessment

A walking pilot is technically plausible with public census and OSM products and readable examples of INEA's official classifications. The study is conditional on successful file imports, sufficient monitoring histories, and a defensible inventory of entrances and water-quality segments. A region-wide transit estimate currently has a larger evidence gap. The study can advance with a defined walking estimand while the transit inventory proceeds. A small, zero or geographically concentrated benefit would all be reportable outcomes.

## Recommended architecture

A single local uv project should run four explicit stages using small Python entry points.

1. Acquire pinned releases into a local raw cache with a manifest and source terms. Keep original and final URLs and the status of each required file.
2. Normalize cells, boundaries, tracts, monitoring campaigns, beach segments and entrances with GeoPandas and Shapely. Write spatial tables as GeoParquet and nonspatial tables as Parquet. Use DuckDB Spatial for spatial joins, aggregate checks and scenario summaries where it simplifies the work.
3. Build a cached foot graph and route from a small sample of audited origins to active entrances. Tie the routing cache to the network checksum, connectors and routing settings. Put study-specific eligibility and scenario parameters in configuration.
4. Aggregate resident-weighted metrics and render static validation maps and tables. Collect reproducibility checks in pytest. Archive the run configuration and the manifest with each reported result.

A GeoParquet contract should include the CRS, stable keys, source or derivation, and explicit missingness. Route results should carry origin ID, destination or selected beach ID, mode, time, graph version and route status. Subsequent mobility studies can reuse the normalization and summary stages with their own scenarios.

## Milestone 1 — A reproducible pilot across the bay

**Pilot footprint.** Proposed candidates are Flamengo or Botafogo for the west shore, Icaraí or São Francisco for the east shore, Paquetá for an island disconnected by walking, a candidate on the inner bay shoreline such as Mauá in Magé, and an Atlantic alternative such as Copacabana or Piratininga. Select several audited entrances and a small reproducible origin sample across those settings. Include unreliable, reliable and unknown baseline classifications where the records support them.

| Work | Deliverable and check |
| --- | --- |
| Acquire and inspect | Pinned source manifest and reproducible local fetch/import for the municipal and tract files, intersecting grid tiles, one small OSM extract and representative INEA histories. Check headers and geometry, record dates and license evidence, and account for census and station join gaps. |
| Build pilot registry | Versioned beach segments, stations and entrances with review notes and a static map. Verify each pilot entrance and compare a hand-checked subset of PDF cells with normalized campaign rows. Log excluded candidates and reason. |
| Run paired walking cases | Reproducible CLI command, small GeoParquet outputs and a coverage table with weights, paired scenario totals, gain and unresolved status. Verify analytical fixtures and real paths including any expected disconnects. Record stage timing and peak memory. Pilot estimates apply to the sample footprint. |
| Audit transit in parallel | Mode/operator × municipality × service-date matrix and validator output for any obtained feed. Test one Saturday trip within a verified feed, plus a cross-bay or island itinerary if corresponding services are obtained. Record missing modes and terms. |
| Decide what scales | Revisit baseline window and rule, bay membership, scope of unknown destinations, tract equity indicators and routing coverage. Freeze headline choices before metropolitan estimation and record them in the decision log. |

Milestone 1 exits when a fresh run from the pinned inputs reproduces the pilot tables, audited paths and coverage checks. If full local acquisitions remain blocked, record the failing file or stage and use any verified source subsets to test the independent components. If a shoreline has no reliable baseline data, report it as a coverage gap and evaluate how it affects the estimand before extrapolating.

## Later milestones

- **Milestone 2.** Follow the [bay analysis scope](bay-analysis.md) to complete the destination inventory around all shores and islands. Run the metropolitan walking study and add public transport, car and out-of-pocket cost comparisons as source coverage supports them.
- **Milestone 3.** Review interpretation and uncertainty, prepare static publication maps and tables, and publish the essay, methods and reproducible code with permitted data and source attribution.
