# Guanabara Bay analysis scope

The metropolitan analysis asks what changes if existing public beaches around Guanabara Bay become consistently suitable for bathing. The Flamengo–Praia Vermelha result is a local worked example. The main analysis starts with a bay-wide shoreline inventory.

## Three geographic boundaries

- **Treatment destinations.** Inventory public beach stretches on the mainland and islands inside a reviewed Guanabara Bay shoreline and bay-mouth boundary. Survey the inner, west and east shores. Record protected areas, industrial shore, mangroves and access restrictions in the inventory. A clean-water scenario changes bathing suitability at eligible existing beaches. Creating new beaches, opening restricted shore and improving public space are distinct policy scenarios. [ICMBio coastal protection and mangroves](https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/unidades-de-biomas/marinho/lista-de-ucs/apa-de-guapa-mirim/bem-vindo-a-apa-de-guapimirim)
- **Resident origins.** Keep the 22 statutory metropolitan municipalities as the proposed population denominator. Report the bay-facing municipalities separately and keep inland origins, since residents can travel to another municipality for recreation. [State law and municipality list](https://www.rj.gov.br/irm/sites/default/files/2023-04/lei-complementar-184.pdf)
- **Routes and alternatives.** Include Atlantic and other reachable beaches that people could use in either scenario. Let routes cross administrative boundaries, and test a wider network buffer. Treat the watershed boundary as useful environmental context for the essay. The shoreline and bay-mouth rules determine beach treatment membership.

## Initial shoreline review

The working set below has seven municipalities. Their names and codes were verified against the pinned IBGE municipal archive. Confirm shoreline intersections with a pinned bay shoreline and explicit rules for river mouths before freezing the set. Record survey coverage and the class of each stretch even where no candidate bathing beach has been identified. The presence of shoreline alone does not establish an accessible beach. [INEA's historical bay beach inventory as mapped in the UNIRIO study](https://www.unirio.br/reitoria-2/ccbs/ecoturismo/produtos-dissertacoes-e-producao-tecnica/dissertacoes/2016/analise-do-historico-de-balneabilidade-das-praias-da-baia-de-guanabara-rio-de-janeiro-brasil-de-2000-a-2017-luiz-affonso-de-paula-junior-rio-de-janeiro-2018#page=20) · [Guapi-Mirim coastal management plan](https://www.gov.br/icmbio/pt-br/assuntos/biodiversidade/unidade-de-conservacao/unidades-de-biomas/marinho/lista-de-ucs/apa-de-guapa-mirim/arquivos/apa_guapi_mirim.pdf#page=20)

| Municipality | IBGE code | Initial inventory work |
| --- | --- | --- |
| Rio de Janeiro | 3304557 | Extend the Flamengo exercise to other mainland stretches, Ilha do Governador, Ramos and Paquetá. Review island connections and basin eligibility. |
| Duque de Caxias | 3301702 | Review the west and inner shore for existing bathing beaches, access barriers and gaps in monitoring. |
| Magé | 3302502 | Review Anil, Ipiranga, Mauá and Piedade and verify public approaches and campaign completeness. |
| Guapimirim | 3301850 | Survey the estuarine and protected shore. Verify bathing, conservation and public access rules site by site. |
| Itaboraí | 3301900 | Review the river-mouth shoreline and protected areas. Document whether existing public bathing destinations qualify. |
| São Gonçalo | 3304904 | Audit Praia da Luz and other candidate stretches for contemporary monitoring, public approaches and shoreline changes. |
| Niterói | 3303302 | Inventory the bay-facing beaches and distinguish them from ocean-facing alternatives. Check ferry and bus connections. |

### Candidate station map

The [station inventory](../config/bay-stations.csv) records 18 historical INEA sampling points representing 17 named beaches in Rio de Janeiro, Magé, São Gonçalo and Niterói. The points include two island areas and two outside-bay alternatives. The coordinates locate water sampling, and the access evidence is recorded in a separate field. In Niterói, the municipality documents public waterfront use at Icaraí and sidewalk maintenance along São Francisco. In Magé, the municipality documents an approach to the Anil waterfront and viewpoint. Those references help target a route audit. They give no snapped beach entrances. Duque de Caxias, Guapimirim and Itaboraí still need shoreline review. [INEA station coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf) · [Niterói waterfront](https://niteroi.rj.gov.br/praias-da-baia/) · [Magé municipal bulletin](https://mage.rj.gov.br/wp-content/uploads/BIO/2020/BIO620.pdf#page=1)

Run `uv run --offline --no-sync python -m rio_accessibility.bay_inventory` to generate `data/derived/bay-candidate-stations.geojson`. The Niterói 2025 partial-year history in the manifest is for a format test and station cross-check. A full-year file and comparable years are needed for baseline eligibility.

### First inner-bay station audit

Both local files have been verified and their checksums pinned. The 2023 official PDF agreed with the CSV on 28 overlapping station records. It also lists two dates absent from the CSV, June 28 and November 9, with unsuitable results at all four Magé stations. The PDF history has an empty December column. The 2024 CSV snapshot contains ten distinct classified dates per station, although the publisher's summary reports nine campaigns. Keep the snapshot count provisional until the discrepant year is checked against the official bulletins. The 2025 records also rely on the CSV. [Official 2023 history](https://www.inea.rj.gov.br/wp-content/uploads/2023/11/mage_-sao_goncalo_historico.pdf) · [PraiasHoje campaign dataset and license](https://praiashoje.com.br/relatorios/balneabilidade-mage-e-itaguai)

| Beach | Station | 2023 suitable / classified | 2024 | 2025 | Sparse monitoring screen |
| --- | --- | ---: | ---: | ---: | --- |
| Anil | AL0001 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Ipiranga | IN0000 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Mauá | MA0000 | 0 / 9 | 0 / 10 | 0 / 9 | Met |
| Piedade | PI0001 | 1 / 9 | 0 / 10 | 0 / 9 | Met |
| Luz, São Gonçalo | LZ0000 | 0 classified | No records in these inputs | No records in these inputs | Unknown water quality |

No station has enough validated annual coverage for the full strict-period screen. Under the [sparse monitoring specification](methodology.md#sparse-monitoring-with-repeated-unsuitable-results), the four Magé stations meet the rule for recurrent unsuitable results. Their beach stretches can enter that restoration sensitivity once public access and station-to-stretch matches are confirmed. At Praia da Luz the dated 2023 cells say sampling was not carried out, and the CSV covers Magé and Itaguaí. Luz remains an evidence gap and needs its own source review.

Rebuild locally with Python 3.12.3 and Poppler `pdftotext` 24.02.0.

```sh
uv run --offline --no-sync python -m rio_accessibility.mage
```

Output is `data/derived/mage-station-audit.json`. CSV data organization is credited to PraiasHoje under CC BY 4.0.

## What the analysis should measure

- **Access and time.** On the same resident denominator, compare first suitable-beach access and time savings to the closest suitable beach. Plot coverage curves for walking, public transport and car over common one-way thresholds and show mode-specific time bands. Keep 30 minutes as one shared comparison point rather than the sole endpoint.
- **Cost and mobility.** Compare time and round-trip out-of-pocket cost as separate measures. Use validated transit fares and transfer rules. For cars, document round-trip road costs such as tolls and fuel where supported. Report when a shorter walk becomes available. Changes in trip volumes, mode choice and traffic require demand evidence or explicit behavioral scenarios before they can be quantified.
- **Waterfront recovery.** Use cases across the bay to document public access, environmental protection, facilities and barriers. The water-quality scenario can identify places where bathing access could improve. Assess other changes to the waterfront separately.
- **Coverage.** Publish coverage by municipality, year and transport mode. For public transport, require checked schedules for the modeled Saturday service and report missing ferry or intermunicipal services. For cars, verify legal road approaches near the beach and measure driving time to those points. Exclude parking search, fees and walks from parking. Preserve destinations with unknown water quality and origins with unresolved network access in the audit.

## OpenStreetMap and transit schedules

OpenStreetMap provides the pedestrian links to platforms, docks and entrances, plus some stop locations and route geometry. It can also contain frequency, duration and operating-hour tags. Check those against dated operator data before using them in routing. The existing Flamengo–Vermelha highway-and-beach export incidentally contains six bus-stop nodes, one mapped railway station and seven subway entrances. The query selected ways and referenced nodes, so it supplies no transit route relations or schedules. [OSM public transport tags](https://wiki.openstreetmap.org/wiki/Public_transport)

Use official GTFS when it covers the operator, mode and date. Where an operator provides a usable timetable without GTFS, a small reviewed schedule table can support a focused pilot. Capture stops in order, direction, departure or service interval, trip duration, service day and exceptions. Include walks, boarding and transfers. Keep round-trip fare and transfer prices in a dated fare table. [GTFS Schedule reference](https://gtfs.org/documentation/schedule/reference/)

The first ferry pilot can use the Barcas Rio timetables and mapped access points at Praça XV, Arariboia and Paquetá. Check Cocotá and Charitas on the actual simulated service day. In particular, the operator lists no weekend service on the Charitas route. The [ferry inventory query](../config/bay-transit.overpassql) is saved for Overpass Turbo and listed in the manifest as `osm-bay-ferries`. The local request failed DNS. A reviewed Saturday timetable sample now supports a terminal timing audit. Terminal-to-network connectors still need to be checked. [Barcas Rio routes and fares](https://barcasrio.com.br/linhas-horarios-e-tarifas/) · [Paquetá timetable and weekend notice](https://barcasrio.com.br/linhas_/1009-3/)

### Saturday ferry timing audit

On 2026-12-24, the operator pages showed a regular Saturday pattern with half-hour departures on Praça XV–Arariboia and 90-minute departures in the tested morning window on Praça XV–Paquetá. The [reviewed input](../config/ferry-saturday.toml) uses the operator's advertised upper ride durations of 22 and 81 minutes, respectively. We simulated being ready at the terminal each minute from 08:00 through 10:59. Each minute has equal weight for this schedule check. An optional five-minute boarding buffer is a sensitivity assumption. The audit includes both directions. [Arariboia timetable](https://barcasrio.com.br/linhas_/1009/) · [Paquetá timetable](https://barcasrio.com.br/linhas_/1009-3/)

| Crossing | Median wait, no buffer | Median terminal-to-terminal with no buffer | Median with five-minute buffer |
| --- | ---: | ---: | ---: |
| Praça XV–Arariboia | 14.5 min | 36.5 min | 41.5 min |
| Praça XV–Paquetá | 44.5 min | 125.5 min | 130.5 min |

At the upper duration assumption, 30% of sampled readiness times fit a 30-minute Arariboia crossing with no boarding buffer. This falls to 13.3% with the five-minute buffer, before walking or transfers. The operator listed a full one-way fare of R$5 for these routes when reviewed. Applicable fares, service exceptions, boarding availability and actual crossing times require date-specific checks. The results describe a schedule scenario at the terminals. They cannot measure beach travel times, ridership or behavior.

Run `uv run --offline --no-sync python -m rio_accessibility.ferry` to generate `data/derived/ferry-saturday-audit.json`. The corridor uses the [walking link extract](../config/ferry-walk-links.overpassql) for Praça XV, Arariboia through Icaraí, and Paquetá. Its manifest entry is `osm-bay-ferry-walk-links`. The user-supplied Overpass Turbo export was renamed, imported and pinned. Its OSM base timestamp is 2026-12-24T22:40:54Z.

### First walk-plus-ferry comparison

Three representative origins and three candidate beaches are specified in the [pilot configuration](../config/ferry-beach-pilot.toml). In this route check all three beaches are assumed suitable. Boa Viagem, Icaraí and Moreninha use shoreline path proxies paired with monitoring stations. We use mapped station entrances, an explicit 5-minute boarding buffer, the operator's advertised upper crossing durations, fixed walking speed of 4.5 km/h and one sample per minute from 08:00 to 09:59. At Paquetá, ferry arrivals use the mapped terminal exit. Praça XV and Arariboia each use a shared terminal approach node for both directions. The ferry crosses water through scheduled terminal connections. Walking does not create a connection between disconnected extracts.

| Representative origin | Candidate beach | Walking-only median | Walking and ferry median |
| --- | --- | ---: | ---: |
| Rua São José × Rua da Quitanda, Rio | Boa Viagem | No modeled path | 78.7 min |
| Rua São José × Rua da Quitanda, Rio | Icaraí | No modeled path | 91.4 min |
| Rua São José × Rua da Quitanda, Rio | Moreninha | No modeled path | 145.3 min |
| Arariboia terminal approach, Niterói | Boa Viagem | 30.2 min | 30.2 min |
| Rua Furquim Werneck, Paquetá | Moreninha | 12.5 min | 12.5 min |

Walking links use the frozen standard pedestrian profile in [`config/study.toml`](../config/study.toml) since 2026-12-24. The earlier custom filter dropped shared seafront paths and roads with explicit pedestrian permission, which lengthened some Niterói walks by about six minutes.

Boa Viagem is within 90 minutes for 104 of the 120 tested ready times at the Rio origin once ferries are available. This is a share of model start times, with no population or behavior weights. It illustrates how itineraries might change if the candidate bathing destinations are suitable. The comparison uses a limited set of destinations and walking extracts. A water-quality baseline requires their histories and the competing beach inventory before estimating additional access. Mode comparisons with bus or road alternatives also require networks for those modes.

Run `uv run --offline --no-sync python -m rio_accessibility.ferry_beaches`. The command generates a JSON comparison with per-destination times, access curves and example itineraries, plus a GeoJSON of the verified shared-node walking paths. Operator fares are included as illustrative full-fare one-way costs for the example itineraries. [Barcas Rio timetables and fares](https://barcasrio.com.br/linhas-horarios-e-tarifas/)

### Water-quality inputs for the ferry comparison

All three official histories were imported and pinned. The Niterói release contains 82 campaigns through 29 December 2025 for the checked points. The Paquetá PDFs agree with the secondary transcription on every one of the 99 Moreninha dates and results across 2024–2025.

| Beach | Station | Year | Suitable / classified | Suitable share |
| --- | --- | ---: | ---: | ---: |
| Boa Viagem | BV001 | 2025 | 55 / 82 | 67.1% |
| Icaraí | IC001 | 2025 | 38 / 82 | 46.3% |
| Moreninha | MR0000 | 2024 | 38 / 49 | 77.6% |
| Moreninha | MR0000 | 2025 | 37 / 50 | 74.0% |
| Piratininga | PR003 | 2025 | 82 / 82 | 100.0% |

All listed station-years have classifications in each quarter. Boa Viagem, Icaraí and Moreninha already have an observed year below 80%, so they cannot satisfy the rule of passing every year of the baseline. Piratininga is a strong ocean alternative for a **2025-only station-based pilot**. Its three-year baseline still requires 2023 and 2024 source checks. Results refer to these stations and dated campaigns. [Paquetá 2024](https://www.inea.rj.gov.br/wp-content/uploads/2024/12/paqueta_historico-1.pdf) · [Paquetá 2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/paqueta_historico-5.pdf) · [Niterói 2025](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/niteroi_historico-4.pdf)

Run `uv run --offline --no-sync python -m rio_accessibility.ferry_bathing` to regenerate the station audit and dated campaign table. Icaraí is represented by the stretch monitored at IC001. The [overlapping east-shore extract](../config/niteroi-piratininga-walk.overpassql) was imported and pinned. It overlaps the ferry extract by 781 nodes and 118 ways with matching coordinates, tags and references.

### 2025 beach eligibility with and without ferries

The 2025 station records make Piratininga the baseline option in this four-beach inventory. Restoration also makes the monitored stretches at Boa Viagem, Icaraí and Moreninha eligible. Run the comparison with `uv run --offline --no-sync python -m rio_accessibility.ferry_beaches --water-quality-2025`. Outputs are `ferry-beach-2025-comparison.json` and `ferry-beach-2025-walking-links.geojson` under `data/derived/`.

Each cell counts start minutes, out of 120, with a beach within the threshold, as baseline → restoration. Every origin is shown at the same thresholds.

| Representative origin | Mode | 30 min | 45 min | 60 min | 90 min |
| --- | --- | ---: | ---: | ---: | ---: |
| Rio Centro | Walking only | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| Rio Centro | Walking and ferries | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 104 |
| Arariboia, Niterói | Walking only | 0 → 0 | 0 → 120 | 0 → 120 | 0 → 120 |
| Arariboia, Niterói | Walking and ferries | 0 → 0 | 0 → 120 | 0 → 120 | 0 → 120 |
| Rua Furquim Werneck, Paquetá | Either | 0 → 120 | 0 → 120 | 0 → 120 | 0 → 120 |
| Via Chico Xavier, Piratininga | Either | 120 → 120 | 120 → 120 | 120 → 120 | 120 → 120 |

Counts refer to the 120 Saturday start minutes at each origin. With the standard pedestrian profile the two extracts now join, and Arariboia reaches the Piratininga approach on foot in about 180 minutes, beyond every reported threshold. A straight-line last walk from any modeled ferry terminal would take at least 114 minutes at 4.5 km/h, so no 90-minute trip to that approach exists through these terminals. This check applies to the modeled ferry terminals, streets, speeds and destination set. Bus and car service could give different results. Via Chico Xavier already reaches the Piratininga seafront approach on foot in about 10 minutes. The results describe representative routes and start times. Population weights and a larger set of qualifying alternative beaches are needed for a regional gain estimate.

## Analysis sequence

1. Apply the frozen bay-mouth transect between Forte São José and Fortaleza de Santa Cruz ([study choices](../config/study.toml)), confirm the shoreline, then catalog candidate beaches, water quality stations and access points around every shore.
2. Complete the first inner-bay imports and pair them with a Niterói shore audit, including ocean alternatives and an island connection. Use a region-wide network snapshot with municipal and mode coverage checks before attempting region-wide routing.
3. Run walking and other modes where source coverage supports them, compare common time thresholds and baseline periods, then add validated cost comparisons and contextual recovery cases.
