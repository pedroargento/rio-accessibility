"""Publish the study's results and build the release assets.

    uv run python -m rio_accessibility.release publish   # copy results into results/
    uv run python -m rio_accessibility.release check     # regenerated outputs match results/?
    uv run python -m rio_accessibility.release assets    # build dist/ for a GitHub release

results/ holds the figures and summary tables the essay quotes, with their
SHA-256 in results/SHA256SUMS. After a fresh run of the pipeline, `check`
confirms that data/derived reproduces them byte for byte.

dist/ holds what a release attaches because it cannot be downloaded again
from the publisher: the OpenStreetMap exports from Overpass (ODbL) and the
saved transit travel-time tables, which R5 draws with random timetable
offsets and would not recompute identically.
"""

import argparse
import hashlib
import shutil
import sys
import tomllib
import zipfile
from pathlib import Path

DERIVED = Path("data/derived")
RAW = Path("data/raw")
RESULTS = Path("results")
DIST = Path("dist")

# Files under data/derived that make up the published results.
PUBLISHED = [
    "metro-walk.json",
    "metro-drive.json",
    "metro-transit.json",
    "population-check.json",
    "destination-screen.csv",
    *(f"figures/{name}.png" for name in [
        "mapa-tempo-a-pe", "mapa-tempo-carro", "mapa-tempo-transporte",
        "mapa-minutos-carro", "mapa-minutos-transporte", "mapa-praia-mais-proxima",
        "faixas-de-tempo", "casos", "faixa-piscinao",
        "secao1-tempo-a-pe", "secao1-praia-mais-proxima", "secao1-faixas",
    ]),
]

ODBL_NOTE = """OpenStreetMap exports used by the Rio beach access study.

© OpenStreetMap contributors. Available under the Open Database License
(ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/

Each file is the response to the Overpass query stored as its URL in
config/sources.toml, retrieved on the date recorded there. Unzip into
data/raw/; `uv run python -m rio_accessibility.acquire` then checks the
SHA-256 of each file against the manifest.
"""

MATRIX_NOTE = """Transit travel-time tables used by the Rio beach access study.

Median travel time from every inhabited grid cell in the municipality of
Rio to every beach approach point, for each rail scenario, computed with
r5py 1.1.7 (R5 7.5.1). R5 samples random timetable offsets for frequency-based
schedules, so a fresh computation differs by about a minute per cell. Unzip
into data/derived/transit/ to reproduce the published transit results
exactly; the pipeline reuses a table only if its input fingerprint matches.

Derived from OpenStreetMap data (© OpenStreetMap contributors, ODbL 1.0)
and the Prefeitura do Rio SMTR GTFS schedule.
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_sums(folder, names):
    lines = [f"{sha256(folder / name)}  {name}" for name in sorted(names)]
    (folder / "SHA256SUMS").write_text("\n".join(lines) + "\n")


def publish():
    missing = [name for name in PUBLISHED if not (DERIVED / name).exists()]
    if missing:
        sys.exit("missing outputs, run the pipeline first: " + ", ".join(missing))
    for name in PUBLISHED:
        target = RESULTS / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DERIVED / name, target)
    write_sums(RESULTS, PUBLISHED)
    print(f"copied {len(PUBLISHED)} files into {RESULTS}/ and wrote SHA256SUMS")


def check():
    sums = dict(reversed(line.split("  ", 1)) for line in (RESULTS / "SHA256SUMS").read_text().splitlines())
    bad = []
    for name, digest in sorted(sums.items()):
        path = DERIVED / name
        if not path.exists():
            bad.append(f"missing  {name}")
        elif sha256(path) != digest:
            bad.append(f"differs  {name}")
    for line in bad:
        print(line)
    if bad:
        sys.exit(f"{len(bad)} of {len(sums)} published files are not reproduced")
    print(f"all {len(sums)} published files reproduced byte for byte")


def zip_files(target, files, note, readme):
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(readme, note)
        for path in files:
            archive.write(path, path.name)


def assets(version):
    sources = tomllib.loads(Path("config/sources.toml").read_text())["source"]
    overpass = [RAW / s["filename"] for s in sources if "overpass-api" in s.get("url", "") and s.get("sha256")]
    present = [path for path in overpass if path.exists()]
    for path in sorted(set(overpass) - set(present)):
        print(f"skipped, not in data/raw: {path.name}")
    matrices = sorted((DERIVED / "transit").glob("matrix-*.npz"))
    if not matrices:
        sys.exit("no transit tables in data/derived/transit; run metro_transit first")
    DIST.mkdir(exist_ok=True)
    built = {
        f"osm-extracts-{version}.zip": (present, ODBL_NOTE, "README-osm-extracts.txt"),
        f"transit-matrices-{version}.zip": (matrices, MATRIX_NOTE, "README-transit-matrices.txt"),
    }
    for name, (files, note, readme) in built.items():
        zip_files(DIST / name, files, note, readme)
        print(f"wrote {DIST / name} ({len(files)} files)")
    write_sums(DIST, built)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["publish", "check", "assets"])
    parser.add_argument("--version", default="v1.0", help="version label for the asset names")
    args = parser.parse_args()
    if args.action == "publish":
        publish()
    elif args.action == "check":
        check()
    else:
        assets(args.version)


if __name__ == "__main__":
    main()
