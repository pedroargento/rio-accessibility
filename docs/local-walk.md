# Walking access in six local windows

Milestone 1 · 25 December 2026 · [Maps](../data/derived/local-walk.svg) · [Cell routes](../data/derived/local-walk.geojson) · [Counts and station checks](../data/derived/local-walk.json)

The modeled 30-minute gain in the five mainland windows comes entirely from
the two windows around Icaraí and Boa Viagem. The estimate depends on assuming
the promenade approaches reach the sand. The study needs to verify these
approaches and expand the competing beach inventory before drawing regional conclusions.

## How many residents could walk to a qualifying beach?

| Walk | 2025 | Restored water | Restored plus five Icaraí links |
| --- | ---: | ---: | ---: |
| ≤15 min | 26,391 | 87,785 | 91,681 |
| ≤30 min | 58,624 | 142,510 | 142,510 |
| ≤45 min | 60,034 | 144,151 | 144,151 |
| ≤60 min | 60,090 | 145,518 | 145,518 |

The denominator is 149,837 residents of 236 occupied IBGE cells in disjoint
[rectangles](../config/local-walk.toml). Labels indicate approximate locations.
The windows were selected for data coverage and cannot represent entire
neighborhoods or the metropolitan population.

| Window | Residents | Within 30 min in 2025 | Within 30 min after restoration | Gain at 15 min from water alone |
| --- | ---: | ---: | ---: | ---: |
| Flamengo | 39,056 | 37,242 | 37,242 | 0 |
| Botafogo / Urca | 17,473 | 16,676 | 16,676 | 2,807 |
| Icaraí | 64,049 | 0 | 62,961 | 48,201 |
| Boa Viagem | 21,361 | 0 | 20,925 | 10,386 |
| Piratininga | 7,898 | 4,706 | 4,706 | 0 |

Flamengo's FL004 already qualifies in 2025. The [three-year comparison](flamengo-essay.md)
includes a much poorer 2023. In Botafogo / Urca the 15-minute gain disappears
if the Botafogo proxy is removed. Piratininga gains 1,311 residents only at
the 60-minute cutoff. The five hypothetical Icaraí links add 3,896 at 15 minutes
and none at 30 minutes. Whether they already exist remains uncertain.

## Sensitivity to access and missing destinations

| Mainland approach set | 30 min in 2025 | After restoration | Difference |
| --- | ---: | ---: | ---: |
| Pilot including proxies | 58,624 | 142,510 | 83,886 |
| Omit Icaraí | 58,624 | 104,867 | 46,243 |
| Omit Boa Viagem | 58,624 | 141,403 | 82,779 |
| Only the four registered entrances | 10,407 | 10,407 | 0 |

The two omission checks were added after inspecting the first results.
They overlap because a resident may reach both beaches. The registered-only
run omits several baseline beaches too. It retains just Adão on the bay side
and three ocean alternatives. These are assumptions about coverage, not
statistical confidence limits. Confirm the Icaraí and Boa Viagem approaches first.

**Paquetá** is reported separately. Under restoration, 3,431 of the 3,486
residents in 40 sampled cells can reach the Moreninha proxy within 30 minutes.
The other 55 lack a local origin node. Prainha (DM0000) was classified suitable in 44 of 50
campaigns but lacks a reviewed location in this inventory. A Moreninha-only
comparison would omit that baseline alternative. The six-window diagnostic
in the JSON retains this incomplete run for audit. Do not infer an island gain.

## Reproduce and interpret

Run `uv run python -m rio_accessibility.local_walk` with pinned [inputs](data-sources.md)
and Poppler 24.02.0. The run rebuilds the beach inventory, checks source hashes,
and writes the SVG, JSON and GeoJSON linked above. Sources include IBGE Census
2022 tile 26, INEA 2025 histories and © OpenStreetMap contributors, ODbL.

- Use the common 2025 pilot screen of at least 80% suitable among classified
  campaigns, at least ten classifications and all four quarters. The frozen
  metropolitan 2023–2025 rule remains unchanged. This annual screen does
  not describe current bathing safety.
- Reuse the [registered paths](../config/beach-entrances.csv) at Adão, Sossego,
  Camboinhas and Praia Vermelha. Assume the [corridor](../config/flamengo-vermelha.toml)
  and [ferry pilot](../config/ferry-beach-pilot.toml) endpoints at Flamengo,
  Botafogo, Boa Viagem, Moreninha and Piratininga reach the beach. Use the
  [Icaraí entrance test](pilot.md#entrance-sensitivity--2026-12-25) for three
  assumed transitions and five hypothetical additions. Use one station per
  destination as a pilot approximation. The 2025 baseline admits FL004, VR000,
  PR003, SG000 and CM000. Restoration adds BT001, BV001, IC001, AD000 and MR0000.
  The last scenario adds connections only at Icaraí. No ferries or other
  transport are included.
- Run reverse shortest paths at 4.5 km/h to the closest eligible approach.
  Use the Flamengo within-cell origin rule with a 150 m displacement limit.
  Keep 1,839 mainland residents without a snap and 2,208 without a route
  in the denominator. A further 85,700 are beyond 60 minutes at baseline
  and 272 after restoration. Never assign them an artificial 60-minute trip.
  Mean savings in the JSON cover only pairs within the horizon in both runs.
- The graphs use the corridor, ferry walking and Niterói–Piratininga street
  extracts. Paths may be truncated. Omitted qualifying alternatives include
  Itaipu and Itacoatiara. The other shoreline extracts cover only narrow
  strips and cannot support comparable inland walking estimates. Missing
  alternatives can inflate gains and missing restored beaches can reduce them.
