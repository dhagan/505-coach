"""Validate an original fleet manifest and privately inspect per-track quality."""
import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from .inspect_track import inspect

SAIL = re.compile(r"[A-Z]{3} [0-9]+")
HASH = re.compile(r"[a-fA-F0-9]{64}")
MANIFEST_FIELDS = {"sail", "source_kml_gz", "source_sha256", "points", "status"}


def read_manifest(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not MANIFEST_FIELDS.issubset(reader.fieldnames or ()):
            raise ValueError("missing manifest columns")
        rows = list(reader)
    if not rows:
        raise ValueError("empty fleet manifest")
    seen = set()
    for row in rows:
        sail = row["sail"]
        if not SAIL.fullmatch(sail) or sail in seen:
            raise ValueError("invalid or duplicate sail identity")
        seen.add(sail)
        if row["source_kml_gz"] != sail.replace(" ", "-") + ".kml.gz":
            raise ValueError("unexpected manifest filename for sail")
        if not HASH.fullmatch(row["source_sha256"]):
            raise ValueError("invalid manifest content SHA-256")
        points = int(row["points"])
        if points < 0 or row["status"] != ("ok" if points else "no_points"):
            raise ValueError("inconsistent manifest point count/status")
        row["points"] = points
    return rows


def sail_of(name):
    """The sail a track file is named after."""
    return name.removesuffix(".kml.gz").replace("-", " ", 1)


def points(root):
    return sum(len(p.findall(".//{*}Point")) for p in root.findall(".//{*}Placemark"))


def make_manifest(directory):
    """(rows, files left out) for a folder that came without a manifest.

    Its hashes describe the files as they are now, so they cannot show an earlier change.
    """
    rows, skipped = [], []
    for path in sorted(Path(directory).glob("*.kml.gz")):
        sail = sail_of(path.name)
        try:
            if not SAIL.fullmatch(sail):
                raise ValueError
            xml = gzip.decompress(path.read_bytes())
            count = points(ET.fromstring(xml))
        except (OSError, EOFError, ET.ParseError, ValueError, zlib.error):
            skipped.append(path.name)
            continue
        rows.append(dict(sail=sail, source_kml_gz=path.name, source_sha256=hashlib.sha256(xml).hexdigest(),
                         points=count, status="ok" if count else "no_points"))
    return rows, skipped


def inspect_entry(directory, row, expected_document):
    path = Path(directory) / row["source_kml_gz"]
    rec = dict(sail=row["sail"], source_file=row["source_kml_gz"],
               expected_points=row["points"], manifest_content_sha256=row["source_sha256"].lower(),
               state="missing", errors=[])
    if not path.is_file():
        rec["errors"] = ["source file missing"]
        return rec
    try:
        raw = path.read_bytes()
        rec["file_sha256"] = hashlib.sha256(raw).hexdigest()
        rec["git_blob_sha1"] = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        xml = gzip.decompress(raw)
        rec["content_sha256"] = hashlib.sha256(xml).hexdigest()
        root = ET.fromstring(xml)
        rec["observed_points"] = points(root)
        rec["document_match"] = root.findtext("./{*}Document/{*}name") == expected_document
        folder = root.findtext("./{*}Document/{*}Folder/{*}name") or ""
        rec["identity_match"] = folder.partition(" - ")[0].strip() == row["sail"]
        if rec["content_sha256"] != rec["manifest_content_sha256"]:
            rec["errors"].append("content hash mismatch")
        if rec["observed_points"] != row["points"]:
            rec["errors"].append("point count mismatch")
        if not rec["document_match"]:
            rec["errors"].append("race/document mismatch")
        if not rec["identity_match"]:
            rec["errors"].append("sail/folder identity mismatch")
        if rec["errors"]:
            rec["state"] = "integrity_error"
            return rec
        if not rec["observed_points"]:
            rec["state"] = "verified_empty"
            return rec
        quality = inspect(path, summary_only=True)
        if (quality["source"]["file_sha256"] != rec["file_sha256"] or
                quality["source"]["content_sha256"] != rec["content_sha256"]):
            rec["state"] = "integrity_error"
            rec["errors"].append("source changed between integrity and quality reads")
            return rec
        # No coordinates, individual timestamps, or crew names in inventory.
        rec["quality"] = {k: v for k, v in quality.items()
                          if k not in ("source", "schema_version")}
        rec["state"] = "verified_nonempty" if quality["accepted"] else "no_valid_fixes"
        return rec
    except (OSError, EOFError, ET.ParseError, ValueError, zlib.error) as exc:
        rec["state"] = "integrity_error"
        rec["errors"].append(type(exc).__name__)
        return rec


def inventory(manifest, directory, expected_document):
    if not expected_document.strip():
        raise ValueError("expected race document required")
    rows = read_manifest(manifest)
    tracks = [inspect_entry(directory, row, expected_document) for row in rows]
    return dict(schema_version="fleet-inventory-1",
                manifest_sha256=hashlib.sha256(Path(manifest).read_bytes()).hexdigest(),
                expected_document=expected_document, tracks=tracks)

CSV_FIELDS = ("sail", "source_file", "state", "expected_points", "observed_points",
              "accepted", "rejected_count", "supported_edges", "gaps",
              "source_timestamp_reversals", "duplicate_timestamp_groups",
              "conflicting_coordinate_groups", "content_sha256", "file_sha256", "git_blob_sha1")


def export_csv(result, out):
    writer = csv.DictWriter(out, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for track in result["tracks"]:
        quality = track.get("quality", {})
        diagnostics = quality.get("timestamp_diagnostics", {})
        writer.writerow({**track, **quality, **diagnostics})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("directory")
    parser.add_argument("--expected-document", required=True)
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    result = inventory(args.manifest, args.directory, args.expected_document)
    if args.csv:
        export_csv(result, sys.stdout)
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
    # Missing/empty files remain explicit; failed integrity checks fail the command.
    raise SystemExit(int(any(t["state"] == "integrity_error" for t in result["tracks"])))
