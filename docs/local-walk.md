# Walking access in six local windows

Milestone 1 · 25 December 2026 · [Maps](../data/derived/local-walk.svg) · [Cell routes](../data/derived/local-walk.geojson) · [Counts, beach screens and sensitivities](../data/derived/local-walk.json)

This pilot tests the method and the figure layout on five mainland windows and Paquetá. Its counts depend on which beaches the windows can reach, on a single year of bathing records and on provisional beach approaches. They are not estimates for any neighborhood or for metropolitan Rio.

## How many residents could walk to a qualifying beach?

| Walk | 2025 records | Restored bay water |
| --- | ---: | ---: |
| ≤15 min | 46,680 | 128,529 |
| ≤30 min | 58,624 | 144,052 |
| ≤45 min | 60,034 | 145,734 |
| ≤60 min | 60,090 | 145,790 |

The denominator is the 149,837 residents of 236 occupied IBGE cells in five disjoint [rectangles](../config/local-walk.toml). The windows were chosen for data coverage. Of these residents, 1,839 have no street node in their cell and 2,208 have no path in the local extracts. Both groups stay in the denominator and count as not reached.

| Window | Residents | ≤30 min, 2025 | ≤30 min, restored | Newly within 30 min, by restored beach |
| --- | ---: | ---: | ---: | --- |
| Flamengo | 39,056 | 37,242 | 37,242 | none: Flamengo already qualifies in 2025 |
| Botafogo / Urca | 17,473 | 16,676 | 16,676 | none. 11,082 residents get a shorter walk, 865 of them by 10 minutes or more |
| Icaraí | 64,049 | 0 | 62,961 | Icaraí 55,629 · Flechas 7,332 |
| Boa Viagem | 21,361 | 0 | 21,156 | Flechas 18,039 · Gragoatá 1,858 · Boa Viagem 1,259 |
| Piratininga | 7,898 | 4,706 | 6,017 | Charitas 1,311 |

Across the mainland windows, 85,428 residents gain a qualifying beach within 30 minutes. Most are in Icaraí and Boa Viagem, where every resident is more than an hour's walk from a qualifying beach under the 2025 records. In Flamengo nothing changes, because Flamengo's two stations already pass together in 2025. In Botafogo and Urca everyone was already within 30 minutes of Flamengo or Praia Vermelha, but restoring Botafogo and Urca shortens many walks.

**Paquetá** is reported separately. With restored water, 3,431 of 3,486 residents reach Moreninha within 30 minutes, against none in 2025, when Moreninha met the suitability threshold in 37 of 50 campaigns. Prainha (DM0000) met it in 44 of 50, but it has no reviewed location, so the 2025 baseline omits a likely alternative. Do not read this as an island gain.

## How sensitive is this to access and walking assumptions?

| Mainland run | ≤30 min, 2025 | ≤30 min, restored |
| --- | ---: | ---: |
| Pilot: verified entrances, provisional promenade points and two proxies | 58,624 | 144,052 |
| Verified entrances only (Praia Vermelha, Adão, Sossego, Camboinhas) | 10,407 | 10,407 |
| Pilot, with the walking profile from before the access=no correction | 58,624 | 144,052 |

The verified-only run is a floor set by the entrance register, not a finding about access. Of the bay beaches it includes only Adão, so it removes the restored beaches and also Flamengo from the baseline. The large gap between the two runs shows where verification matters. The promenade points still need an imagery check, especially at Icaraí, Flechas and Boa Viagem, which provide almost the whole gain. The walking correction does not change any count in these windows.

## How the run works

Run `uv run python -m rio_accessibility.local_walk` with the pinned [inputs](data-sources.md#inputs-for-the-six-window-run) and Poppler 24.02.0. The run rebuilds the beach inventory, checks source hashes, and writes the SVG, JSON and GeoJSON linked above. Sources include IBGE Census 2022 tile 26, INEA 2025 histories and © OpenStreetMap contributors, ODbL.

- **Destinations are beaches.** The bay or outside-bay label comes from the [closed-bay test](decisions.md#log). A beach qualifies in 2025 if, on campaigns where all its stations were classified, every station rated the water suitable on at least 80% of them. It also needs at least ten such campaigns covering all four quarters. This is the frozen multi-station rule applied to one pilot year. The frozen metropolitan baseline remains 2023–2025. Each beach's counts are in `beach_status` in the JSON.
- **Scenarios.** The 2025 baseline keeps qualifying beaches. Restoration adds every bay beach and keeps the outside-bay alternatives unchanged. Urca has no 2025 history and enters only the restored scenario, following the frozen policy for bay beaches with unknown water quality.
- **Approaches.** Verified entrances come from the [entrance register](../config/beach-entrances.csv). Promenade beaches use the provisional [promenade tier](../config/promenade-access.csv): every node of a pedestrian way within 20 m of the mapped sand counts as an approach, and the gap is walked at the study speed. Carriageway nodes do not count. Piratininga sits behind a retaining wall with five stairways, so it keeps its ferry-pilot endpoint until those stairways are registered. Moreninha keeps its ferry-pilot endpoint too.
- **Routing.** Reverse shortest paths at 4.5 km/h run to the closest qualifying approach, using the Flamengo within-cell origin rule with a 150 m displacement limit. Residents beyond 60 minutes are never given an artificial 60-minute trip. The JSON's mean minutes saved covers only residents timed in both scenarios. That excludes Icaraí and Boa Viagem, where the gain is largest.
- **Known gaps.** Missing alternatives would shrink gains. These are Leme, which is close to the Botafogo / Urca window and has no screened station yet; Itaipu and Itacoatiara, which lie outside the eastern street extract; and Prainha on Paquetá. Paths can be truncated at the edges of the local extracts.
