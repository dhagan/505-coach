"""Normalize a pinned environmental input manifest into a new private directory."""
import argparse
import json
from pathlib import Path
import os
from .environment import model_current, station_wind


def normalize(entry, raw, manifest):
    """One listed file's readings. An entry added on this computer names its own source; the others are the manifest's."""
    where = entry if "repo" in entry else dict(repo=manifest["repository"], commit=manifest["commit"])
    identity = dict(repo=where["repo"], commit=where["commit"], path=entry["path"], expected_blob=entry["git_blob_sha1"])
    if entry["kind"] == "current":
        return model_current(raw, source=identity)
    if entry["kind"] == "wind":
        return station_wind(raw, source=identity, station=entry["station"],
            date_local=entry["date_local"], offset_minutes=entry["offset_minutes"],
            station_position=manifest["station_positions"].get(entry["station"]))
    raise ValueError("unknown environmental source kind")


def run(manifest, source_dir, output_dir):
    """Resolve only explicit local names; fail closed on source/hash or output collisions."""
    source_dir, output_dir = Path(source_dir).resolve(), Path(output_dir).resolve()
    if "docs" in output_dir.parts:
        raise ValueError("private output directory required")
    entries = manifest["sources"]
    names = [s["local_name"] for s in entries]
    if len(names) != len(set(names)) or any(Path(n).name != n or n in (".","..") for n in names):
        raise ValueError("invalid or duplicate local source name")
    if output_dir.exists():
        raise FileExistsError(output_dir)
    normalized = []
    for entry in entries:
        raw = (source_dir / entry["local_name"]).read_bytes()
        normalized.append((entry["local_name"], normalize(entry, raw, manifest)))
    output_dir.mkdir(mode=0o700,parents=True)
    summary = []
    for name, artifact in normalized:
        out = output_dir / (name + ".normalized.json")
        with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            json.dump(artifact, f, separators=(",",":"), allow_nan=False)
            f.write("\n")
        rows = artifact["rows"]
        summary.append({"name":name,"kind":artifact["kind"],"station":artifact.get("station"),
            "rows":len(rows),"supported_vectors":sum(r["null_reason"] is None for r in rows),
            "first_utc":min((r["utc"] for r in rows),default=None),
            "last_utc":max((r["utc"] for r in rows),default=None),
            "sha256":artifact["source"]["sha256"]})
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest"); p.add_argument("input_dir"); p.add_argument("output_dir")
    args=p.parse_args()
    result=run(json.loads(Path(args.manifest).read_text()),args.input_dir,args.output_dir)
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
