# Reproducing the analysis

These steps rebuild every published number and figure from the original sources and check the result against `results/` byte for byte.

## Requirements

- [uv](https://docs.astral.sh/uv/). It installs Python 3.12.3 and the packages pinned in `uv.lock`.
- Java 21, for the R5 transit router (r5py downloads R5 7.5.1 on first use).
- Poppler `pdftotext` 24.02.0, for the Inea PDF histories.
- About 1 GB of downloads, 5 GB of disk and 8 GB of memory.

## Steps

```sh
git clone <repository-url> rio-accessibility
cd rio-accessibility
uv sync
uv run pytest
```

**1. Put the release assets in place.** Download `osm-extracts-v1.0.zip` and `transit-matrices-v1.0.zip` from the GitHub release that matches the commit, then:

```sh
mkdir -p data/raw data/derived/transit
unzip osm-extracts-v1.0.zip -d data/raw
unzip transit-matrices-v1.0.zip -d data/derived/transit
```

The OpenStreetMap exports came from Overpass queries, whose answers change as the map is edited, so they cannot be downloaded again identically. The transit tables are attached because R5 samples random timetable offsets (see [below](#without-the-release-assets)).

**2. Download and verify the sources.**

```sh
uv run python -m rio_accessibility.acquire
```

This fetches every pinned source in [`config/sources.toml`](../config/sources.toml) from its publisher, checks its SHA-256 and writes a receipt next to it in `data/raw/`. Files already present, such as the OpenStreetMap exports, are only verified. The largest download is the Geofabrik Sudeste extract of 1 January 2026 (830 MB). The command exits with an error and prints each failed source if a download fails or a file differs from its checksum.

**3. Run the pipeline.**

```sh
uv run python -m rio_accessibility.pipeline
```

It runs these steps in order, writing to `data/derived/` and finally regenerating [`docs/results.md`](results.md). With the release assets in place it takes about 6 minutes; it was checked this way from a fresh clone on 2026-12-26, reproducing every published file byte for byte. `--list` prints them and `--from <step>` resumes from one.

| Step | Produces |
| --- | --- |
| `population` | Population of each 2022 grid cell in the 22 municipalities |
| `cases` | Case units from official neighbourhood groupings |
| `screen` | Water-quality status of every beach and segment, 2023–2025 |
| `destinations` | Beach inventory and outlines |
| `regional_network` | Metropolitan walking network (about a minute, 5 GB of memory) |
| `approaches` | Approach points on every beach |
| `metro_walk` | Walking estimate |
| `drive_network`, `metro_drive` | Driving network and estimate |
| `rail_gtfs` | Assumed metro, VLT, train and ferry timetables |
| `metro_transit` | Transit estimate; reuses the attached tables when their inputs match |
| `reference_layers`, `figures` | Map layers and figures |
| `report` | `docs/results.md` |

**4. Check the result.**

```sh
uv run python -m rio_accessibility.release check
uv run python -m rio_accessibility.report --check
```

The first command compares every file listed in `results/SHA256SUMS` with the regenerated copy in `data/derived/`. The second confirms that `docs/results.md` is current.

## Without the release assets

- **OpenStreetMap exports.** You can re-run the Overpass query stored as each source's URL, but the answer will reflect today's map and fail its checksum. To use it anyway, remove the `sha256` line for that source. The beach inventory and shoreline review read these exports; the metropolitan networks use the permanent Geofabrik snapshot, which is unaffected.
- **Transit tables.** Without them, `metro_transit` computes the tables itself: about 20 minutes per rail scenario on 30 threads. R5 draws random timetable offsets for frequency-based schedules, so each cell's travel time can differ by about a minute from the published one. The gain from restoration is unaffected in kind, because both scenarios read the same table, but `release check` will report the transit files as different.
- **SMTR bus schedule.** The Prefeitura publishes the GTFS at a mutable endpoint. If the file there has changed, its checksum fails and transit cannot be reproduced exactly; the [roadmap](roadmap.md#before-publishing-the-repository) tracks whether it can be attached to releases.

## Cutting a release

1. Make sure the working tree is committed and the pipeline outputs are current.
2. `uv run python -m rio_accessibility.release publish` copies the published figures and tables from `data/derived/` into `results/` and writes `results/SHA256SUMS`. Commit them.
3. `uv run python -m rio_accessibility.release assets --version v1.0` writes the two zip files and their checksums to `dist/`, which git ignores.
4. Ideally run steps 1–4 above from a fresh clone and confirm `release check` passes.
5. Tag the commit (`git tag -a v1.0`), push, and create the GitHub release from the tag with the files in `dist/` attached. State in the release notes which essay the release supports and its publication date.
