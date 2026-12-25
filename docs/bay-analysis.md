# Guanabara Bay analysis scope

The metropolitan analysis asks what changes if existing public beaches around Guanabara Bay become consistently suitable for bathing. The [essay opening](flamengo-essay.md) uses the observed Flamengo and Botafogo bathing records to motivate a fixed-network walking comparison between Flamengo and Praia Vermelha. The metropolitan counterfactual starts with a bay-wide shoreline inventory and estimates the additional access that restoration could make possible.

## Three geographic boundaries

- **Treatment destinations.** Inventory public beach stretches on the mainland and islands on the bay side of the frozen bay-mouth transect. Survey the inner, west and east shores. Record protected areas, industrial shore, mangroves and access restrictions in the inventory. A clean-water scenario changes bathing suitability at eligible existing beaches. Creating new beaches, opening restricted shore and improving public space are distinct policy scenarios. [ICMBio coastal protection and mangroves](https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/unidades-de-biomas/marinho/lista-de-ucs/apa-de-guapa-mirim/bem-vindo-a-apa-de-guapimirim)
- **Resident origins.** Use the 22 statutory metropolitan municipalities as the population denominator (frozen). Report the bay-facing municipalities separately and keep inland origins, since residents can travel to another municipality for recreation. [State law and municipality list](https://www.rj.gov.br/irm/sites/default/files/2023-04/lei-complementar-184.pdf)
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

## Destination inventory

The [candidate register](../config/beaches.csv) reviewed on 2026-12-25 has 85 named entries. The initial assignments are 56 bay candidates, 26 alternatives and three pending assignments. These are source labels. Beach identities, continuous stretches, existing public access and water-quality eligibility still need separate checks. In particular, neighboring Atlantic labels may describe parts of one continuous beach. Ramos refers to the monitored shoreline. The artificial basin remains outside the destination set.

| Evidence for inclusion | Named entries | Station codes |
| --- | ---: | ---: |
| Rio South and Southwest, INEA 2025 | 22 | 39 |
| Ilha do Governador and Ramos, INEA 5 June 2024 | 12 | 13 |
| Paquetá, INEA 2025 | 9 | 9 |
| Paquetá, additional shoreline groups in the basin committee inventory | 5 | 0 |
| Bananal, Ilha do Governador, OSM only | 1 | 0 |
| Itaoca, additional names from the UFF study | 5 | 0 |
| Niterói, INEA 2025 | 14 | 29 |
| Niterói, additional OSM names | 11 | 0 |
| Magé and São Gonçalo, INEA 2023 | 5 | 5 |
| São Gonçalo municipal waterfront report | 1 | 0 |

Run `uv run python -m rio_accessibility.destinations` with the pinned raw files. The [register export](../data/derived/beach-inventory.json) checks the full station code sets in four pinned INEA histories and joins the 58 historical station coordinates. The 37 remaining codes lack a coordinate link here. The [manifest](../config/sources.toml) supplies release details, checksums and terms. Four additional register sources were reviewed online on 2026-12-25. Local DNS blocked downloading them. Redistribution terms remain open.

- The [basin committee inventory, entries 61–73](https://comitebaiadeguanabara.org.br/wp-content/uploads/2023/01/PF05-v02-Final-Lagoa-Rodrigo-de-Freitas.pdf#page=126) corroborates five additional Paquetá groups. Their bathing records and public approaches require review.
- The [INEA bulletin for Ilha do Governador and Ramos](https://www.inea.rj.gov.br/wp-content/uploads/2024/06/Ilha-do-Governador-e-Ramos-05-06-24.pdf#page=1) identifies stations on one date. Annual coverage needs the full histories.
- [São Gonçalo's report on Pedrinhas](https://www.saogoncalo.rj.gov.br/obras-na-orla-da-praia-das-pedrinhas-entram-em-reta-final/) describes waterfront works including a raised sand area. Check the existing waterline and public path before assigning bathing access.

The [GeoJSON review layer](../data/derived/beach-shoreline-review.geojson) contains 73 beach outlines and one point in longitude, latitude order. On 2026-12-25 we linked 51 outlines using names, locality and station evidence. The remaining 23 features retain OSM IDs. Twelve outlines share nodes with the walking graph. These contacts are leads for entrance review. Missing connections can reflect extract boundaries or mapping gaps. Map data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

The [Ilha and Ramos](../config/shore-ilha-ramos.overpassql), [Magé and Paquetá](../config/shore-mage-paqueta.overpassql) and [São Gonçalo](../config/shore-sao-goncalo.overpassql) exports added 43 unique outlines to the two corridor extracts. Twenty-one features appear in two batches. Merge by OSM type and ID after checking geometry and name, retaining both source IDs and the union of walking contacts. Assemble relation members before checking topology. Ramos has an inner hole and Coqueiros has two outer components. The three batches added links for Bica, Engenhoca, Guanabara, Ramos, Grossa, Tamoios, Catimbau, Imbuca, Moreninha, Coqueiros and Pedrinhas. Only Bica, Ramos and Moreninha among those eleven have shared walking nodes.

The register export also measures each georeferenced historical station's distance to the nearest available polygon in EPSG:31983. This checks the crosswalk without inferring entrances. The nearest outline can be across the water or have a different name. Keep the geometry match separate from the station-to-stretch assignment.

Three municipalities have no entry in this register. A [Duque de Caxias municipal publication](https://transparencia.duquedecaxias.rj.gov.br/diario_oficial_get_anexo.php?codigo=4742&ocr=s) describes a mangrove shore without beaches. Verify this against shoreline geometry. In Guapimirim and Itaboraí check river mouths and conservation boundaries against the [Guapi-Mirim protected area](https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/unidades-de-biomas/marinho/lista-de-ucs/apa-de-guapa-mirim/bem-vindo-a-apa-de-guapimirim). Keep residents of all three municipalities in the analysis.

### Numbered shoreline review

Run `uv run python -m rio_accessibility.shore_review` from the repository root. This regenerates the inventory, [review table](../data/derived/shore-review/review.csv), [Google Earth overlay](../data/derived/shore-review/guanabara.kmz) and eleven local SVG sheets. The overlay contains OSM geometry, walking links and INEA locations. Google Earth supplies its own imagery when opened. Check imagery dates before recording observations. The sheets use the pinned OSM extracts as a base. Each sheet shows just the numbered features and stations assigned to it, with surrounding network context. Empty areas may lack map coverage.

| Numbers | Review sheets |
| --- | --- |
| 1–2 | [Magé](../data/derived/shore-review/mage.svg) |
| 3–18 | [Paquetá north](../data/derived/shore-review/paqueta-north.svg) and [south](../data/derived/shore-review/paqueta-south.svg) |
| 19–33 | [Ilha do Governador](../data/derived/shore-review/ilha.svg) and [Ramos and surroundings](../data/derived/shore-review/ramos.svg) |
| 34–43 | [São Gonçalo and surroundings](../data/derived/shore-review/sao-goncalo.svg) and [Flamengo to Urca](../data/derived/shore-review/urca.svg) |
| 44–74 | [Niterói](../data/derived/shore-review/niteroi.svg), [Jurujuba](../data/derived/shore-review/jurujuba.svg), [Charitas](../data/derived/shore-review/charitas.svg) and [ocean beaches](../data/derived/shore-review/ocean.svg) |

Record a decision, evidence and date in the [number register](../config/shore-review.csv). Keep each number tied to its OSM type and ID. Green indicates an existing name link, orange a named feature awaiting reconciliation, red an unnamed feature, blue a historical sampling location and black the modeled walking network. Purple flags conflicting names and gray marks restricted or inland exclusions. Use independent evidence for public approaches and retain uncertain cases for review.

### Magé and Paquetá review · 2026-12-25

The screen measured distances in EPSG:31983 from each feature to the nearest of 58 historical stations and to the nearest walking edges. The review bands are overlap, under 50 m, 50–200 m and over 200 m. A zero gap can occur without a shared graph node. Only 1, 41 and 66 among the 23 unmatched features fall within 200 m of a mapped station. The review used pinned OSM extracts, INEA records and documentary evidence. Satellite imagery was unavailable. All additional links are provisional for inventory purposes.

| Map number | Evidence and disposition |
| --- | --- |
| 1 · Magé | Ipiranga IN0000 lies 186.3 m east of the unnamed polygon. Path 1175153723 runs from near IN0000 to node 10919992556 inside the polygon. Its mapped connection merits inspection. The station coverage of this stretch remains uncertain. |
| 2 · Magé | Keep Piedade as a disputed INEA reference. The 2023 history describes PI0001 as the beach center and its coordinates lie 7 m from this polygon. The nearest walking edge is Avenida Governador Roberto Silveira (760265641), 2.4 m away. No shared boundary node. Verify the final crossing. |
| 3–4 · vicinity of Paquetá | Polygonizing the coastline in the Magé–Paquetá export places Batata and Cidade on a separate island. Check island identity and boat access independently. |
| 6, 8, 9 · Paquetá | Add São Roque, Lameirão and Buraco by matching names and island location. |
| 11 and 13 · Paquetá | Group the two Frades polygons under Manuel Luís for inventory. Keep the outlines separate. Both carry OSM resurvey flags and the gap is 70 m. |
| 12 · Paquetá | Link Guarda to José Bonifácio. Both the basin inventory and local account identify this alias. JB0000 lies 10 m from the outline. |
| 15 · Paquetá | Add one provisional Moema and Iracema group. The basin inventory distinguishes two stretches within one cove. Keep the single mapped outline until a divide is supported. |
| 16 · Paquetá | Grossa station GS0000 is closer to the Tamoios outline (124 m) than to its namesake (183 m). Check against the Matriz church before applying a water-quality history. |
| 18 · Paquetá | Link Ribeira to the Gaivotas outline. RR0000 overlaps it. The INEA history and local account both locate Ribeira by the lighthouse. Footway 810522948 shares node 7578301004. Verify the final path to sand. |
| 40 and 41 · São Gonçalo | Correcting LZ0000 places it 0.4 m from 40 and 102.5 m from 41. The INEA history describes the middle of Luz. Keep 40 as a disputed INEA reference and review 41 separately. |

The Paquetá names draw on the [local account of the island beaches](https://www.paquetaense.com.br/2020/03/praias-da-ilha-de-paqueta.html), [basin committee inventory](https://comitebaiadeguanabara.org.br/wp-content/uploads/2023/01/PF05-v02-Final-Lagoa-Rodrigo-de-Freitas.pdf#page=126) and [2025 INEA station descriptions](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/paqueta_historico-5.pdf). For Magé and São Gonçalo see the [2023 history](https://www.inea.rj.gov.br/wp-content/uploads/2023/11/mage_-sao_goncalo_historico.pdf) and [coordinate register](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf#page=2).

The [metropolitan plan](https://www.rj.gov.br/irm/sites/default/files/arquivos_paginas/Resumo-executivo-Plano-Metropolitano-vers%C3%A3o-digital_PT-1-compressed.pdf#page=113) mentions Esperança near Mauá pier. Check the local names and limits around MA0000 and AL0001. Neither station has a nearby outline in these extracts. Praia Grande (44 and 46) and Várzea (60 and 62) remain separate pending shoreline review.

### Ilha do Governador, Ramos and São Gonçalo review · 2026-12-25

The [review register](../config/shore-review.csv) covers features 19–41. We transcribed 12 more station coordinates from [INEA pages 4–5](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf#page=4) and matched long IDs to the [June 2024 bulletin](https://www.inea.rj.gov.br/wp-content/uploads/2024/06/Ilha-do-Governador-e-Ramos-05-06-24.pdf). The pinned 2022 IBGE municipality polygons intersect 19–33 in Rio and 34–41 in São Gonçalo. The OSM coastline enclosing 29 and 31–33 separates Fundão from Ilha do Governador. The nearest walking way IDs are in the review table.

| Sheet | Findings |
| --- | --- |
| [Ilha do Governador](../data/derived/shore-review/ilha.svg) | Pelônias (20), Bandeira (21) and Pitangueiras (22) are 11.8, 6.0 and 14.2 m from their respective stations. Street names support the latter two. Capanema (23) needs a name check. Bananal (26) is an OSM-only candidate. Check Bica's western limit because BC0001 lies 147 m from the polygon. |
| [Ramos, Fundão and Galeão](../data/derived/shore-review/ramos.svg) | São Bento station lies 5.4 m from Belo Jardim (30). A municipal proposal associates the two names. Ramos (28) has two contacts with a cycleway permitting pedestrians. Review crossings to the bay edge outside the basin. Exclude the 74 m² inland feature 27, about 1.5 km from the nearest mapped coastline. Check campus access separately for 29 and 31–33. [Rio council proposal](https://aplicnt.camara.rj.gov.br/APL/Legislativos/scpro.nsf/8446f2be3d9bb8730325863200569352/644ccb47c42802fd03258c3c0075474e?OpenDocument) · [UFRJ on Catalão](https://prefeitura.ufrj.br/2023/09/ilha-do-catalao-um-patrimonio-ambiental-cultural-e-universitario/) |
| [São Gonçalo](../data/derived/shore-review/sao-goncalo.svg) | Verify passage near Neves (34–35). A [UFF study, section 4.1.1](https://pgta.uff.br/wp-content/uploads/sites/249/2020/06/pgta-024.francisco-tavares-filho.pdf#page=49) identifies six beaches in Itaoca. Added Beira, São Gabriel, Caieira, São João and Focinho de Porco alongside Luz as historical leads. Avoid assigning them by ordering polygons 36–38 and 40–41. Verify the current waterline and street contacts for Pedrinhas (39). |

**Hold station assignments for Piedade, Luz and Capanema.** The inventory keeps the INEA references so discrepancies remain visible. The export records each hold in `station_assignment_hold`. Public approaches and bathing stretches still require independent checks.

- The 2016 field survey's Table 1 places Mauá/Anil about 4.5 m from feature 2, near INEA's Piedade point. Its Beira point falls inside feature 40 beside INEA's Luz point, while its Luz point falls inside 38. Its Pedrinhas point agrees with 39. We converted rows 14, 19, 20 and 22 from degrees, minutes and seconds to decimal longitude and latitude, then compared to the polygons in EPSG:31983. These observations describe historical locations. [Praias da Baía de Guanabara, Table 1](https://rbgeomorfologia.org.br/rbg/article/download/839/536/8206#page=8)
- BP0000 overlaps feature 23 near the street named in INEA's bulletin, but OSM way 1075962621 bears the Cocotá name. Check alongshore limits, as the basin inventory lists Cocotá and Barão separately. [Basin committee inventory, entries 50–51](https://comitebaiadeguanabara.org.br/wp-content/uploads/2023/01/PF05-v02-Final-Lagoa-Rodrigo-de-Freitas.pdf#page=125)

### Niterói and public access · 2026-12-25

The 31 numbered features on [Centro and Icaraí](../data/derived/shore-review/niteroi.svg), [Jurujuba](../data/derived/shore-review/jurujuba.svg), [Charitas](../data/derived/shore-review/charitas.svg) and the [ocean shore](../data/derived/shore-review/ocean.svg) have review entries. The table uses all 29 Niterói campaign codes in the December 2025 history. We matched 22 additional INEA locations by full station ID, using page 2 for CM000 and page 3 for the other Niterói rows. Street context includes the ferry walking extract, which covers Boa Viagem. [INEA coordinates](https://www.inea.rj.gov.br/wp-content/uploads/2019/01/Esta%C3%A7%C3%B5es-de-Monitoramento-Atualiza%C3%A7%C3%A3o-JAN2019-Praias.pdf#page=3) · [2025 history](https://www.inea.rj.gov.br/wp-content/uploads/2025/12/niteroi_historico-4.pdf)

- **Station conflicts.** JR000 overlaps Várzea (62) and JR001 lies 8.6 m from Cais (59). Hold the link to Jurujuba (57) and the two neighboring assignments. Keep the two Várzea outlines under one provisional name and review their 94 m gap. PR000 lies 11.8 m from Barra de Piratininga (71), while PR001–003 are closest to Piratininga (72). Confirm stretch limits before combining observations. [Municipal Jurujuba map](https://www.urbanismo.niteroi.rj.gov.br/anexos/legislacoes/PUR/PUR%20PB/15-Fra%C3%A7%C3%A3o%20Jurujuba.pdf#page=1)
- **Coverage gaps.** Gragoatá, Flechas, Itaipu and Itacoatiara have station locations and need outlines. The urban promenades at Icaraí and São Francisco need precise transitions to the sand. Charitas also requires review of bridge levels and the bay-mouth line. [Municipal waterfront descriptions](https://niteroi.rj.gov.br/praias-da-baia/) · [Accessible beach program](https://codac.niteroi.rj.gov.br/?p=235)
- **Restrictions.** Imbuí (69) is excluded from ordinary public access on the pinned private tag and reported military controls. Recheck current permission before changing the decision. Verify access at Fora (58) separately. [Imbuí access reporting](https://odia.ig.com.br/niteroi/2015-01-24/praias-restritas-em-areas-militares-viraram-refugio-para-banhistas.html)

The [entrance register](../config/beach-entrances.csv) gives the exact terminal paths, OSM nodes, review date and external evidence. The [inventory export](../data/derived/beach-inventory.json) contains four desktop-verified approaches, one restricted candidate and 80 with unknown access. The latter include pilot proxies. The physical check can support walking probes while bathing records are being compiled.

| Approach | Endpoint | Evidence |
| --- | --- | --- |
| Adão | 1920404432 | Track 181629896 permits walking from Estrada General Eurico Gaspar Dutra into the polygon. [Municipal bay guide](https://niteroi.rj.gov.br/praias-da-baia/) |
| Sossego | 1941594705 | Named trail 181646919 enters the polygon. Check operating limits for the modeled day. [Municipal access works](https://niteroi.rj.gov.br/praia-do-sossego-tera-nova-etapa-de-melhorias-e-concorre-a-sexta-bandeira-azul/) |
| Camboinhas west | 320651251 | Footway 29151144 reaches the boundary. Both path and beach permit access. The pilot segment uses CM000 as a provisional reference. [Municipal ocean guide](https://niteroi.rj.gov.br/praias-oceanicas/) |
| Praia Vermelha | 6142911327 | Paved footway 655676263 ends on the mapped boundary. [Riotur](https://www.riotur.rio/o-que-fazer/praia-vermelha) |

### Proposed neighborhood cases for maps and reporting

*Frozen on 2026-12-25 as official units in [`config/study.toml`](../config/study.toml) `[cases]`. The table records the original proposal.*

The metropolitan calculation uses all occupied origin cells in scope. The cases below are proposed places to show in detail. They mix bairros, island areas and waterfront localities. Reporting polygons and names still need to be matched to official local boundaries where available. The cases shown in the essay are chosen from these candidates by the rule in the [essay plan](essay-plan.md#2-neighborhoods), which includes a zero or near-zero gain case and is frozen before the metropolitan estimate is inspected.

| Case | Places to start | Question to test |
| --- | --- | --- |
| Rio north shore | Maré and adjacent Ramos | Which public beaches can residents reach today, and where do crossings or restricted shore limit the gains from cleaner water? |
| Rio islands | Ribeira and Cocotá on Ilha do Governador, plus Paquetá | Can a nearby beach replace a trip off the island? Where would a ferry make another beach practical? |
| Niterói | Arariboia and Centro, Boa Viagem, Icaraí, São Francisco and Charitas | How do restored bay stretches compare with Piratininga and other ocean alternatives? |
| São Gonçalo | Itaoca and the candidate stretch at Praia da Luz | Would residents gain a closer public bathing option once water quality and access are verified? |
| Inner bay | Mauá, Anil, Ipiranga and Piedade in Magé, plus the Itambi area in Itaboraí and the Guapimirim shoreline | Where could cleanup change bathing access, and where is the appropriate waterfront case mangrove conservation or another form of recreation? |
| Inland access | A sample in Duque de Caxias plus an inland comparison in São João de Meriti or Belford Roxo | Would bus and road connections give inland residents a shorter or cheaper outing? Audit the Caxias shore separately for qualifying destinations. |
| Existing South Zone case | Flamengo and Botafogo, with Praia Vermelha as a comparison | Where might cleanup shorten a trip even when there is already an ocean alternative? |

Maré is within Rio de Janeiro, as are Ilha do Governador and Paquetá. Itaboraí belongs in the inner-bay review alongside Guapimirim. Verify public bathing opportunities along protected or industrial stretches before assigning a destination. [Redes da Maré](https://www.redesdamare.org.br/br/quemsomos/sobre) · [Niterói bay beaches](https://niteroi.rj.gov.br/praias-da-baia/) · [Niterói ocean beaches](https://niteroi.rj.gov.br/praias-oceanicas/) · [Itaboraí municipal inventory](https://turismo.ib.itaborai.rj.gov.br/c/pontos-turisticos/) · [ICMBio on Guapi-Mirim](https://www.gov.br/icmbio/pt-br/assuntos/unidade-de-conservacao/unidades-de-biomas/marinho/lista-de-ucs/apa-de-guapa-mirim/bem-vindo-a-apa-de-guapimirim)

### Pilot evidence so far

The [six-window walking comparison](local-walk.md) screens beaches with the
joint station rule for 2025 and routes to verified entrances and provisional
promenade approaches. Use the five mainland windows for comparisons.
Paquetá lacks a mapped baseline alternative at Prainha. The shoreline-only
exports for other areas support destination checks but leave inland routes incomplete.


Station checks for Flamengo, Botafogo, Praia Vermelha, Magé, Praia da Luz, Niterói and Paquetá, the candidate station layer, and the walking and walk-plus-ferry pilots are in [pilot results](pilot.md). Duque de Caxias, Guapimirim and Itaboraí still need shoreline review.

## What the analysis should measure

- **Access and time.** On the same resident denominator, compare first suitable-beach access and time savings to the closest suitable beach. Plot coverage curves for walking, public transport and car over common one-way thresholds and show mode-specific time bands. Keep 30 minutes as one shared comparison point rather than the sole endpoint.
- **Cost and mobility.** Compare time and round-trip out-of-pocket cost as separate measures. Use validated transit fares and transfer rules. For cars, document round-trip road costs such as tolls and fuel where supported. Report when a shorter walk becomes available. Changes in trip volumes, mode choice and traffic require demand evidence or explicit behavioral scenarios before they can be quantified.
- **Waterfront recovery.** Use cases across the bay to document public access, environmental protection, facilities and barriers. The water-quality scenario can identify places where bathing access could improve. Assess other changes to the waterfront separately.
- **Coverage.** Publish coverage by municipality, year and transport mode. For public transport, require checked schedules for the modeled Saturday service and report missing ferry or intermunicipal services. For cars, verify legal road approaches near the beach and measure driving time to those points. Exclude parking search, fees and walks from parking. Preserve destinations with unknown water quality and origins with unresolved network access in the audit.

## Bay-wide totals for the essay

Close with one comparison of baseline and restoration across the full bay destination inventory. Use residents of the 22 metropolitan municipalities as the main denominator. Include a separate subtotal for residents of the bay-facing municipalities once their shoreline membership is verified. The neighborhood cases illustrate how gains arise. The totals come from all modeled resident origins, each counted once per mode and threshold.

| Report | How to present it |
| --- | --- |
| First suitable option within reach | Show people and population share with a qualifying beach before and after restoration, plus the paired count who gain their first option within each time threshold. |
| Shorter travel | For residents with a finite route in both scenarios, report the population-weighted distribution of time savings and the share who save at least a stated number of minutes. Report transitions from outside the time limit alongside those savings. |
| More affordable trips | Where round-trip costs can be estimated, show how many residents gain an option under a stated time and cost limit. Compare travel minutes and reais on separate scales. |
| Already realized and still to come | Split each headline count into the gain already realized between the 2023–2025 and 2024–2025 records and the gain that remains against 2024–2025, as fixed in the [study configuration](../config/study.toml). |
| Uncertainty and coverage | Report unresolved population and incomplete destinations, and show how the totals change under the shorter baseline and the alternative treatments of beaches with unknown quality. |

Report walking, public transport and car totals separately because residents can appear in more than one mode. A combined unique-resident total would need explicit data or assumptions about which modes are available to each household. These outcomes measure changes in potential access under the fixed-network water-quality scenario. Keep projected changes in trip behavior and waterfront recovery separate.

The main map series will show modeled time to the nearest suitable beach for each inhabited census cell. Within each mode, use matching maps before and after restoration with the same extent and time bands. Keep the colors consistent across modes, distinguish times beyond the search horizon from unresolved routes, and retain the resident denominator. The [Flamengo travel-time prototype](../data/derived/flamengo-travel-time-map.svg) demonstrates the layout for walking. The [essay plan](essay-plan.md#figure-system) adds a change panel, a residents-by-time-band chart and before/after maps of the closest suitable beach, with shared conventions across sections. Regional panels require validated network and destination coverage.

## OpenStreetMap and transit schedules

OpenStreetMap provides the pedestrian links to platforms, docks and entrances, plus some stop locations and route geometry. It can also contain frequency, duration and operating-hour tags. Check those against dated operator data before using them in routing. The existing Flamengo–Vermelha highway-and-beach export incidentally contains six bus-stop nodes, one mapped railway station and seven subway entrances. The query selected ways and referenced nodes, so it supplies no transit route relations or schedules. [OSM public transport tags](https://wiki.openstreetmap.org/wiki/Public_transport)

Use official GTFS when it covers the operator, mode and date. Where an operator provides a usable timetable without GTFS, a small reviewed schedule table can support a focused pilot. Capture stops in order, direction, departure or service interval, trip duration, service day and exceptions. Include walks, boarding and transfers. Keep round-trip fare and transfer prices in a dated fare table. [GTFS Schedule reference](https://gtfs.org/documentation/schedule/reference/)

Ferries use the Barcas Rio timetables and mapped access points at Praça XV, Arariboia and Paquetá, as in the [ferry pilot](pilot.md#saturday-ferry-timetable). Check Cocotá and Charitas on the simulated service day; the operator lists no weekend service on the Charitas route. The [ferry inventory query](../config/bay-transit.overpassql) is listed in the manifest as `osm-bay-ferries` and has not been exported yet. [Barcas Rio routes and fares](https://barcasrio.com.br/linhas-horarios-e-tarifas/)

## Analysis sequence

1. Apply the frozen bay-mouth transect between Forte São José and Fortaleza de Santa Cruz, closed with the OSM coastline ([study choices](../config/study.toml)), confirm the shoreline, then catalog candidate beaches, water quality stations and access points around every shore.
2. Extend the first inner-bay and Niterói reviews, verify competing ocean destinations and resolve the Paquetá baseline. Use a region-wide network snapshot with municipal and mode coverage checks before attempting region-wide routing.
3. Run walking and other modes where source coverage supports them, compare common time thresholds and baseline periods, then add validated cost comparisons and contextual recovery cases.
