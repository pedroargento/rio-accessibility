# Decision log

## Frozen for the metropolitan estimate, 2026-12-24

The values are in [`config/study.toml`](../config/study.toml). They were fixed before any metropolitan estimate was run. A later change needs a dated row below with evidence, rationale and affected outputs, and the frozen value stays reported as the pre-registered specification.

**Disclosure.** Before the freeze we had seen local pilot results: the Flamengo window (24 cells), the four-origin Flamengo–Vermelha corridor and the Niterói–Paquetá ferry probes. They showed that the baseline period can switch a local gain between zero and tens of thousands of residents. The freeze keeps the period and rule proposed before those runs, and adds sensitivities that report that dependence instead of choosing among periods.

| Area | Frozen choice | Reason |
| --- | --- | --- |
| Residents | 2022 IBGE grid `TOTAL` for the 22 municipalities in LC 184/2018. Cross-boundary routes and competing beaches allowed. | Common census vintage and statutory metro extent. |
| Bay membership | Transect from Forte São José (part of the Fortaleza de São João complex, OSM way 42291492) to Fortaleza de Santa Cruz da Barra (OSM way 203261900). Beaches on the bay side are treatment candidates. | Named in the methodology since Milestone 0. Coordinates are OSM centroids recorded in the config. Praia Vermelha and Piratininga fall outside. Flamengo, Botafogo and the Niterói bay beaches up to Charitas fall inside. |
| Destination classes | Existing public bathing beaches with an audited public approach, mainland and islands. Lagoons and artificial bathing basins, such as Piscinão de Ramos, stay in the inventory but are neither treatment destinations nor alternatives in the primary run. Rocky shore without a public bathing beach is not a destination. | Keeps the treatment to water quality at existing beaches. Basins and lagoons are separate policy questions. |
| Baseline rule | 2023–2025 INEA official classifications. A stretch is reliable when every year has at least 10 classified campaigns, all four quarters and at least 80% `Própria`. | Proposed before the pilots. Matches INEA's PBP minimum of 10 bulletins. |
| Stations per stretch | *Changed 2026-12-25: each station defines a segment and is screened on its own (see the log).* Frozen value, still reported as a sensitivity: where several stations share an undivided stretch, a campaign is suitable only when all are suitable, unsuitable when any is unsuitable, otherwise unknown. Each campaign counts once per stretch. | Conservative and already in the methodology. It matters: Flamengo FL000 had 79.2% in 2024 while FL004 had 80.2%. |
| Baseline sensitivities | 2024–2025 reference period. Thresholds of 70%, 90% and 100%. A pooled 2023–2025 share of 80% with the same coverage rules. The margin in campaigns to flip each stretch's annual result. | The every-year rule is knife-edge for some stretches (FL004 2024 passes by one campaign). These checks show how much the headline depends on it. |
| Unknown water quality | Headline uses the planning case (`restore`). The `exclude` and `eligible_in_both` cases appear in the same table as the headline. | The planning gain can depend heavily on beaches with sparse or missing records, as in the inner bay. |
| Sparse adverse evidence | Separate restoration scenario for stretches with at least 3 classified campaigns in each of at least 2 baseline years and a majority unsuitable in each. | Applies to the four Magé stations so far. |
| Walking network | OSMnx 2.2.0 `walk` filter applied to the OSM tags, plus ways with explicit `foot=yes`, `designated` or `permissive`. Bidirectional, barrier nodes not modeled, manual exceptions only with evidence. 4.5 km/h, with 3.5 and 5.0 km/h checks. Snap caps of 150 m at origins and 75 m at entrances. | A standard profile instead of a hand-built filter. The override follows common foot routing profiles, because the plain OSMnx filter drops shared seafront paths tagged as cycleways and `foot=yes` roads with a separate sidewalk on one side. A straight-line × 1.3 check flags areas for review. |
| Thresholds | Walking: 30 minutes primary, with 15, 45 and 60 checks and a 60-minute horizon. Transit: 45 minutes primary, with 30 and 60 checks. The same thresholds for every origin in a table. | Avoids choosing a threshold per origin, which the first ferry table did. |
| Cars | Driving time to a legal road approach near each beach and round-trip road costs where supported. Parking excluded. | Parking search and fees are outside a water-quality scenario. |

Not frozen: the tract socioeconomic indicator and resident allocation, segment boundaries where stations may describe different water, and the transit service date and operator coverage. Each must be decided and logged before the step that needs it.

## Log

Decisions and checks outside the frozen table, newest first. Superseded proposals are in the git history.

| Date | Status | Decision or check | Evidence |
| --- | --- | --- | --- |
| 2026-12-25 | Adopted after the first metropolitan run | Origin snapping fallbacks: cells with no local street or footpath node keep the frozen 150 m cap but snap to the nearest walkable non-arterial node inside the cell, then within 150 m of the centre. Cells that already snapped keep their node. | The pilot rule left 311,257 residents (2.6%) unsnapped in the first run, 295,000 of them in 200 m urban cells whose only streets are tertiary, service or unclassified roads, or have no mapped street. With the fallbacks 59,075 remain unsnapped. The headline gain moved from 611,300 to 626,010 residents and the pilot check is unchanged. Made after seeing the first run; both figures are reported. [Metropolitan walking estimate](pilot.md#metropolitan-walking-estimate--first-run-2026-12-25) |
| 2026-12-25 | Check | First metropolitan walking run: 626,010 residents newly within 30 minutes of a qualifying beach (449,610 to 1,075,620); 114,780 already realized under the 2024–2025 reference; about 260,000 rest on beaches without complete records. | [Metropolitan walking estimate](pilot.md#metropolitan-walking-estimate--first-run-2026-12-25) |
| 2026-12-25 | Decided by the author, before any metropolitan estimate | Metropolitan approach rule. Headline: a beach is reachable wherever an existing walkable street or path node lies within 20 m of its mapped sand (nodes touching only trunk or primary roads excluded), plus hand-checked entrances; beaches without a mapped outline use the nearest such node within 150 m of an INEA station. Beaches with documented barriers (military land, private or fenced shore, walls without stairs) form a separate reported layer whose gain needs access works. The checked-entrances-only run is an audit diagnostic, not a result. | Only 13 of 85 beaches had audited approaches, so an audited-only run would measure audit coverage, not access. A beach with no walkable path near its sand is unreachable under the rule itself. The essay states the assumption and reports where approaches need work. [`config/study.toml`](../config/study.toml) `[walking]` |
| 2026-12-25 | Adopted by the author | The metropolitan walking network uses Geofabrik's permanent 1 January 2026 Sudeste snapshot rather than Overpass, clipped to the 22 municipalities plus 5 km. It can be downloaded again by any reader and matches the end of the 2023–2025 baseline; 2026 mapping changes are checked through the pilot windows. | [Regional walking network](pilot.md#regional-walking-network--2026-12-25) |
| 2026-12-25 | Changed by the author, before any metropolitan estimate | Multi-station beaches are split into station segments: each segment is the part of the beach nearer its station than the beach's other stations, is screened on that station alone, and only approaches in passing segments are baseline destinations. The frozen all-stations rule stays as a reported sensitivity. | Under the frozen rule one failing station removed a whole beach: Copacabana failed on CP100 alone (50/63 in 2025) while CP004, CP005 and CP008 passed every year. With segments, Copacabana, Ipanema and part of Barra are partial destinations. Bay results are unchanged for 2023–2025; under the 2024–2025 reference the FL004 segment of Flamengo passes, so the realized part of the gain is no longer zero. The local walking pilots are unaffected: every multi-station beach in their windows has stations that agree in 2025. 24 station coordinates were added from the INEA January 2019 list; IP010 and BD011 postdate it and are screened but not placed. Affects the destination screen and the metropolitan run. [Destination screen](pilot.md#destination-screen--2026-12-25) |
| 2026-12-25 | Check | Resident denominator: grid tile 26 covers the 22 municipalities; 12,011,690 residents, −0.085% against the 2022 census, every municipality within 0.5%. Shoreline cells whose centre lies in the water are assigned by largest overlap (191 cells, 9,789 residents). | [Metropolitan population](pilot.md#metropolitan-population--2026-12-25) |
| 2026-12-25 | Decided by the author, before any metropolitan estimate | Paquetá is dropped as an essay case: its 3,486 residents are below the frozen 5,000 minimum, and the frozen fallback (its municipality) would erase it. Its residents stay in every total. The "Rio islands" section becomes Ilha do Governador. The walking estimate needs no ferry data, so the ferry pilots move to later transit work, and the INEA reader they held moves to `rio_accessibility/inea.py`. | [Case units](pilot.md#case-units--2026-12-25) |
| 2026-12-25 | Check | Destination screen of all 85 candidates under the frozen rule: no bay beach passes 2023–2025 (26 fail on records, 32 unknown or without a station and assumed unsafe). Under the all-stations rule then in force, Copacabana, Ipanema, Vidigal and São Conrado failed and the realized gain was zero; superseded the same day by the segment rule. | [Destination screen](pilot.md#destination-screen--2026-12-25) |
| 2026-12-25 | Frozen by the author, before any metropolitan estimate | Essay cases are groups of residents in official units, named now with no slot ranked by results: Maré and Ramos; Ilha do Governador and Paquetá; Praias da Baía in Niterói; the São Gonçalo district containing Itaoca and Praia da Luz; the Magé district containing Mauá, Anil, Ipiranga and Piedade; São João de Meriti and the first district of Duque de Caxias. Cells are assigned by centre, the fallback unit is the municipality, the minimum is 5,000 residents, and a case is published only after its approaches pass the imagery check. | The study measures residents' access, and which beach a resident reaches is a model result, so beach-based cases would be partly chosen by the outcome. Naming cases before the run rules out picking them by result. The author judged that distance will dominate and any misjudged case washes out in the city total. The list follows the [proposed cases](bay-analysis.md#proposed-neighborhood-cases-for-maps-and-reporting) drafted on 2026-12-24. [`config/study.toml`](../config/study.toml) `[cases]` |
| 2026-12-25 | Confirmed by the author | Beaches without INEA records count as unsafe at baseline and available after restoration. This is the frozen `restore` policy. Report them as "assumed" rather than "measured" in every table and map, and keep the `exclude` and `eligible_in_both` sensitivities beside the headline. Ocean alternatives are not covered: the Niterói ocean beaches have records and pass 2023–2025. | Around 30 candidate beaches have no station. The author judged it safe to assume they are unsuitable. A beach that is actually clean would turn an already realized gain into a counted one, which `eligible_in_both` bounds. |
| 2026-12-25 | Data check | Niterói 2023 and 2024 and Magé–São Gonçalo 2025 pinned from official INEA files (user-supplied, byte-identical to INEA's December uploads). All Niterói bay stations fail every year. All Niterói ocean stations pass every year. Magé fails 2024 and 2025 on full coverage. Prainha fails 2024 even if every blank campaign were suitable. | [Pilot results](pilot.md#niterói-and-paquetá-across-the-baseline--2026-12-25). Outside Ilha do Governador and Ramos, no monitored beach's baseline status now depends on a missing year. |
| 2026-12-25 | Implementation correction | Decide bay side with the water closed by the OSM coastline and the segment between the two forts, not the infinite line through them. A beach is bay side if its outline is within 100 m of the closed bay, islands included. The frozen transect is unchanged. | Extended west, the line passed north of Praia da Urca, inside Botafogo cove, and labelled it outside. Extended east, it cut through Charitas and Várzea. The closed bay measures 398 km², matching the bay's published area. Bay-side outlines lie within 26 m of it and outside ones at least 420 m away. Urca and Várzea are now bay side, Praia de Fora outside. All 53 linked outlines are consistent. Source `osm-bay-coastline`. |
| 2026-12-25 | Pilot tier, provisional | Promenade access tier: for beaches whose public promenade runs along the sand, every node of a walkable pedestrian way within 20 m of the outline is an approach (cap 25 m in `config/study.toml`). Needs a public source per beach. It stays provisional until an imagery check is dated. Beaches behind seawalls with a few stairways need explicit entrances. | A desk check of every individual path does not scale to 85 beaches. The four verified entrances gave zero gain for reasons of coverage, not access. Carriageway nodes are excluded: before that filter, nodes on the Botafogo trunk road and Avenida Portugal counted. Piratininga is excluded because its calçadão has a retaining wall with five stairways ([Niterói](https://niteroi.rj.gov.br/calcadao-de-piratininga-revitalizado-agrada-moradores-comerciantes-e-praticantes-de-esportes/)). [Register](../config/promenade-access.csv) |
| 2026-12-25 | Pilot rework | Six-window run: beaches as destinations under the joint station rule for 2025, approaches from the inventory, restoration of all bay beaches in reach (Flechas, Gragoatá, São Francisco, Charitas and Urca were missing), gains attributed to the restored beach that provides them, and a change panel in place of the hypothetical-links scenario. The beach-omission checks are dropped. | The omitted beaches made the "without Icaraí" check overstate dependence on one beach: Flechas provides 25,371 of the 85,428 mainland gain. Hypothetical links are an infrastructure question outside the water-only comparison. They remain in the [entrance sensitivity](pilot.md#entrance-sensitivity--2026-12-25). [Results](local-walk.md) |
| 2026-12-25 | Operationalized public access | Require documentary evidence and a continuous mapped approach to shore. Apply unknown, closed or verified consistently across the register. | [Entrance review](bay-analysis.md#niterói-and-public-access--2026-12-25) identifies four desktop-verified approaches. Niterói station conflicts and controlled sites remain under review. Existing pilot proxies apply only to the published pilot comparisons. |
| 2026-12-25 | Inventory review | Hold Piedade, Luz and Capanema station assignments pending local verification. Record Bananal and five additional Itaoca names as leads. | [Review evidence](bay-analysis.md#numbered-shoreline-review) includes the 2016 survey, INEA station records and street names. Update maps and the register without inferring public access. |
| 2026-12-25 | Corrected station and expanded inventory | Praia da Luz LZ0000 longitude corrected from −43.16438056 to −43.06790833 using INEA page 5. Added six Paquetá coordinates from pages 4–5 and reviewed the shoreline crosswalk. | The earlier longitude repeated Praia Vermelha. Regenerate the station layer, polygon checks, sheets and overlay. The [review](bay-analysis.md#magé-and-paquetá-review--2026-12-25) documents provisional matches and open public access checks. |
| 2026-12-25 | Walking restriction correction | Retain the frozen OSMnx filter and pedestrian override. Apply an additional veto for access=no unless explicit pedestrian permission exists. | Four corridor routes crossed bus turnaround way 1229759507. The original profile yielded 37,242 newly covered residents at 30 minutes in Flamengo, 2,815 in the corridor and 104 newly covered Rio Centro ferry starts at 90 minutes. Report both profiles for the metropolitan run. Affects all walking legs. |
| 2026-12-25 | Pilot only | Probe the Botafogo path at node 3766700745 separately from the two-destination comparison. Test combined station histories as a sensitivity. | The pinned corridor shows foot permission on way 385763103 near BT001. Public access to sand and stretch boundaries still need review. |
| 2026-12-24 | Superseded 2026-12-25 | Rule for choosing the essay's neighborhood cases. Proposed: largest weighted gain, a zero or near-zero case, a ferry-dependent island, a sparsely monitored inner-bay case and an inland case. | Choosing cases after seeing results would let the essay pick its conclusions. [Essay plan](essay-plan.md#2-neighborhoods) |
| 2026-12-24 | Agreed | Essay structure: Flamengo and Botafogo open the essay and teach the method and figures, then neighborhood cases, then the metropolitan picture. Figures show travel time to the nearest suitable beach (before, after, change), residents by time band, and the closest beach before and after. | Botafogo stayed at 6–23% suitable in every year from 2023 to 2025, next to an improved Flamengo. [Essay plan](essay-plan.md) |
| 2026-12-24 | Added to reporting | Split every headline gain into already realized (gain against the 2023–2025 baseline minus gain against 2024–2025) and still to come (gain against 2024–2025). | Flamengo's water improved between 2023 and 2024. This adds a reporting line without changing the frozen baseline. Attributing the change to specific works needs a dated source. |
| 2026-12-24 | Verified | Flamengo FL004 and Praia Vermelha VR000 2023 counts match the final INEA 2023 history: 34 / 93 and 93 / 93. | Earlier uploads of the same file end on 21 December or before. |
| 2026-12-24 | Adopted | Replace the custom walking filter with the standard profile in the frozen table. | The custom filter treated `foot=permissive` as forbidden, blocked lift gates and untagged gates, and dropped main roads with untagged sidewalks. On the pilots, resident counts were unchanged, corridor times shifted by up to 0.7 minutes and the Arariboia and Piratininga extracts joined. |
| 2026-12-24 | Adopted | Pin dependencies in `uv.lock` and use GeoParquet and DuckDB for the metropolitan pipeline, with routed outputs cached by network and routing settings. | Reproducible paired scenarios without a server. See the [roadmap](roadmap.md#pipeline-architecture). |
| 2026-12-24 | Open | Tract socioeconomic indicator and resident allocation. | Confirm the census dictionary and coverage, compare contextual income with sanitation or other candidates, and quantify join uncertainty. |
| 2026-12-24 | Conditional | Publish transit estimates only for a network and dates with documented coverage. A Rio municipal bus and BRT run is a limited pilot. | No complete cross-bay service data yet, especially for ferries and intermunicipal routes. [Data sources](data-sources.md#public-transport) |
| Pilot | Adopted for the pilots | Use the mapped promenade endpoint near FL004 as the Flamengo destination. | The mapped route passes under the expressway. Test alternate endpoints when Flamengo entrances are inventoried. |
| Project scope | Set | Study existing public beaches and keep the direction and size of the finding open. Report small and zero gains. | Project brief. |

Source evidence and licensing gaps are in [data sources](data-sources.md). A change to a frozen value needs a dated row in the log with evidence, rationale and affected outputs.

### 2026-12-25 · Entrance sensitivity pilot

Before routing, fixed two local IBGE windows and pedestrian junctions in
[the pilot settings](../config/entrance-pilot.toml). Compare a registered entrance
where available, one proxy, and three distributed proxies at each beach. Check
Vermelha against mapped stairways as well. At Icaraí compare the three assumed
transitions with five additional hypothetical ones under the same assumed
suitable water conditions. Report weighted paired minutes and threshold counts
with missing routes explicit. This exploratory infrastructure scenario leaves
the frozen water-only comparison and the entrance register unchanged.

After observing the first Icaraí comparison, added a placement check using the
middle of the three selected junctions in promenade order (6446434157).
The ferry proxy lies toward the southeast end. Keep both single-point results.

### 2026-12-25 · Six local walking windows

Before the joint run, selected [six windows](../config/local-walk.toml) inside
the full street extracts. Use the common 2025 annual screen for this pilot
only. Keep the three-year essay comparison separate. Include the four
registered paths, the Flamengo and Botafogo probes, Boa Viagem, Moreninha,
Piratininga and the three Icaraí proxies from the entrance test. Use the pilot
stations including FL004, BT001 and IC001. Test water restoration alone,
then add the five hypothetical Icaraí links. Repeat with registered entrances
only and separately omit the Botafogo probe. Count occupied cell centers once
and compare the same origins within each run. Report finite routes separately
from disconnected origins and areas lacking an eligible destination.
No metropolitan extrapolation or changes to frozen settings.

After the first run, screened all registered Niterói and Paquetá codes in
the same 2025 PDFs. DM0000 passes at Prainha on Paquetá but has no reviewed
entrance or station location in the local register. Keep the original six-window
diagnostic for audit and separate the five mainland windows for reporting.
Treat Paquetá as a restoration reach test only. Itaipu and Itacoatiara are
additional qualifying ocean alternatives outside the eastern street extract.

### 2026-12-25 · Interpreting the walking results

*Superseded on 2026-12-25 by the pilot rework in the log above. Kept for the record.*
After the initial local comparison, removed Icaraí and
Boa Viagem separately in two sensitivity runs. The mainland 30-minute gain
fell from 83,886 residents to 46,243 without Icaraí and 82,779 without Boa
Viagem. These checks overlap. They show where to verify the route to the sand
first. They do not determine which neighborhoods the essay will feature.

Retain four desktop-verified entrances in the strict check. It shows no
30-minute gain and removes several baseline alternatives too. Keep the
promenade points flagged as pilot assumptions. Do not promote them to the
regional register based on modeled gains. Keep improvements separate from
water restoration, even where a new connection looks plausible.

Re-imported the [15 required snapshots](data-sources.md#inputs-for-the-six-window-run)
in an isolated directory. The entrance report, inventory, shoreline layer,
walking summary, cell layer and SVG matched the local outputs byte for byte.
This checks the local pipeline. Public access to the exact snapshots and
a fresh-clone test remain open.
