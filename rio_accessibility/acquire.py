"""Download the pinned sources into data/raw/ and verify each one.

Every source in config/sources.toml with a SHA-256 is fetched from its URL,
or copied from --from-dir, unless an identical file is already present.
Sources without a checksum are pending and are fetched only when named.
"""

import argparse
import csv
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile
import tomllib
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile


def inspect_file(path, format):
    if format == "csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader, [])
            first = next(reader, [])
        if len(header) < 2 or len(first) != len(header):
            raise ValueError("expected a CSV header and a first data row of equal width")
        return []
    if format == "pdf":
        with path.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise ValueError("expected a PDF signature")
        return []
    if format == "osm_pbf":
        with path.open("rb") as stream:
            if b"OSMHeader" not in stream.read(64):
                raise ValueError("expected an OSM PBF file starting with an OSMHeader block")
        return []
    if format == "json":
        with path.open(encoding="utf-8") as stream:
            document = json.load(stream)
        if not isinstance(document, list) or len(document) < 2:
            raise ValueError("expected a JSON array with a header and data rows")
        return []
    if format == "osm":
        root = ElementTree.parse(path).getroot()
        if root.tag != "osm" or root.find("way") is None:
            raise ValueError("expected OSM XML containing ways")
        return []

    with ZipFile(path) as archive:
        members = sorted(archive.namelist())
    paths = {name.casefold() for name in members}
    if format == "shapefile":
        stems = {name[:-4] for name in paths if name.endswith(".shp")}
        valid = any(
            all(stem + suffix in paths for suffix in (".dbf", ".shx", ".prj"))
            for stem in stems
        )
    elif format == "csv_zip":
        valid = any(name.endswith(".csv") for name in paths)
    elif format == "gtfs":
        required = {"agency.txt", "routes.txt", "trips.txt", "stops.txt", "stop_times.txt"}
        valid = required <= paths and bool({"calendar.txt", "calendar_dates.txt"} & paths)
    elif format == "xlsx":
        valid = {"[content_types].xml", "xl/workbook.xml"} <= paths
    else:
        raise ValueError(f"unknown format {format}")
    if not valid:
        raise ValueError(f"archive is missing expected {format} members")
    return members


def inspect_snapshot(path, source):
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    if source.get("sha256", checksum) != checksum:
        raise ValueError("SHA-256 differs from the pinned source")
    return {
        "sha256": checksum,
        "bytes": path.stat().st_size,
        "members": inspect_file(path, source["format"]),
    }


def acquire(source, raw, local_dir):
    name = source["filename"]
    if Path(name).name != name or name in ("", ".", ".."):
        raise ValueError(f"invalid manifest filename {name!r}")
    target = raw / name
    receipt = raw / f"{name}.receipt.json"
    now = datetime.now(UTC).isoformat()
    result = {**source, "checked_at": now}
    try:
        if target.exists():
            snapshot = inspect_snapshot(target, source)
            if receipt.exists():
                provenance = json.loads(receipt.read_text())
                if provenance["sha256"] != snapshot["sha256"]:
                    raise ValueError("cached file differs from its receipt")
                result.update(provenance)
            result.update(snapshot, acquisition="cache")
        else:
            with NamedTemporaryFile(dir=raw, prefix=".partial-", delete=False) as temp:
                partial = Path(temp.name)
            try:
                with partial.open("wb") as stream:
                    if local_dir is not None:
                        with (local_dir / name).open("rb") as original:
                            shutil.copyfileobj(original, stream)
                        provenance = {"acquisition": "local", "imported_at": now}
                    else:
                        request = Request(source["url"], headers={"User-Agent": "RioAccessibility/0.1"})
                        with urlopen(request, timeout=15) as response:
                            result.update(final_url=response.url, http_status=response.status)
                            shutil.copyfileobj(response, stream)
                        provenance = {
                            "acquisition": "http",
                            "retrieved_at": now,
                            "final_url": result["final_url"],
                            "http_status": result["http_status"],
                        }
                snapshot = inspect_snapshot(partial, source)
                # Publish without overwriting an immutable snapshot from another run.
                target.hardlink_to(partial)
                with NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=raw, prefix=".receipt-", delete=False
                ) as stream:
                    pending_receipt = Path(stream.name)
                    json.dump({**provenance, **snapshot}, stream, indent=2)
                    stream.write("\n")
                try:
                    pending_receipt.replace(receipt)
                finally:
                    pending_receipt.unlink(missing_ok=True)
                result.update(provenance, **snapshot)
            finally:
                partial.unlink(missing_ok=True)
        result["status"] = "structure_verified"
    except (OSError, URLError, BadZipFile, ValueError, KeyError, ElementTree.ParseError) as exc:
        result.update(status="failed", error=str(exc))
        if hasattr(exc, "code"):
            result.update(http_status=exc.code, final_url=exc.url)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("config/sources.toml"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--from-dir", type=Path)
    parser.add_argument("ids", nargs="*", help="source IDs, defaults to every pinned source")
    args = parser.parse_args()
    with args.manifest.open("rb") as stream:
        sources = {item["id"]: item for item in tomllib.load(stream)["source"]}
    selected = args.ids or [key for key, item in sources.items() if item.get("sha256")]
    if missing := set(selected) - sources.keys():
        parser.error(f"unknown source IDs: {', '.join(sorted(missing))}")
    args.raw.mkdir(parents=True, exist_ok=True)
    results = [acquire(sources[key], args.raw, args.from_dir) for key in selected]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return any(row["status"] == "failed" for row in results)


if __name__ == "__main__":
    sys.exit(main())
