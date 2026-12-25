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
| Stations per stretch | Where several stations share an undivided stretch, a campaign is suitable only when all are suitable, unsuitable when any is unsuitable, otherwise unknown. Each campaign counts once per stretch. | Conservative and already in the methodology. It matters: Flamengo FL000 had 79.2% in 2024 while FL004 had 80.2%. |
| Baseline sensitivities | 2024–2025 reference period. Thresholds of 70%, 90% and 100%. A pooled 2023–2025 share of 80% with the same coverage rules. The margin in campaigns to flip each stretch's annual result. | The every-year rule is knife-edge for some stretches (FL004 2024 passes by one campaign). These checks show how much the headline depends on it. |
| Unknown water quality | Headline uses the planning case (`restore`). The `exclude` and `eligible_in_both` cases appear in the same table as the headline. | The planning gain can depend heavily on beaches with sparse or missing records, as in the inner bay. |
| Sparse adverse evidence | Separate restoration scenario for stretches with at least 3 classified campaigns in each of at least 2 baseline years and a majority unsuitable in each. | Applies to the four Magé stations so far. |
| Walking network | OSMnx 2.2.0 `walk` filter applied to the OSM tags, plus ways with explicit `foot=yes`, `designated` or `permissive`. Bidirectional, barrier nodes not modeled, manual exceptions only with evidence. 4.5 km/h, with 3.5 and 5.0 km/h checks. Snap caps of 150 m at origins and 75 m at entrances. | A standard profile instead of a hand-built filter. The override follows common foot routing profiles, because the plain OSMnx filter drops shared seafront paths tagged as cycleways and `foot=yes` roads with a separate sidewalk on one side. A straight-line × 1.3 check flags areas for review. |
| Thresholds | Walking: 30 minutes primary, with 15, 45 and 60 checks and a 60-minute horizon. Transit: 45 minutes primary, with 30 and 60 checks. The same thresholds for every origin in a table. | Avoids choosing a threshold per origin, which the first ferry table did. |
| Cars | Driving time to a legal road approach near each beach and round-trip road costs where supported. Parking excluded. | Parking search and fees are outside a water-quality scenario. |

Not frozen: the tract socioeconomic indicator and resident allocation, segment boundaries where stations may describe different water, the transit service date and operator coverage, and the essay case-selection rule. Each must be decided and logged before the step that needs it.

## Log

Decisions and checks outside the frozen table, newest first. Superseded proposals are in the git history.

| Date | Status | Decision or check | Evidence |
| --- | --- | --- | --- |
| 2026-12-24 | Open, freeze before the metropolitan estimate | Rule for choosing the essay's neighborhood cases. Proposed: largest weighted gain, a zero or near-zero case, a ferry-dependent island, a sparsely monitored inner-bay case and an inland case. | Choosing cases after seeing results would let the essay pick its conclusions. [Essay plan](essay-plan.md#2-neighborhoods) |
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
