"""The fleet's GPS points and the steps between them, checked against the inventory and saved for quick reading."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .fleet_inventory import SAIL
from .ingest import normalize
from .kml import read_kml

def micros(t):
    d = t - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (d.days * 86400 + d.seconds) * 1000000 + d.microseconds


def read_tracks(inventory, source_dir):
    """Every fix and edge from the original track files, each checked against the inventory."""
    tracks, fixes, edges = [], [], []
    for t in inventory["tracks"]:
        if t["state"] not in ("verified_empty", "verified_nonempty"):
            raise ValueError("requires integrity-verified inventory")
        if not SAIL.fullmatch(t["sail"]) or t["source_file"] != t["sail"].replace(" ", "-") + ".kml.gz":
            raise ValueError("unexpected source filename")
        path = Path(source_dir) / t["source_file"]
        # No unverified empty or nonempty input silently included.
        if hashlib.sha256(path.read_bytes()).hexdigest() != t["file_sha256"]:
            raise ValueError("source hash mismatch")
        sail, source = t["sail"], t["file_sha256"]
        tracks.append(dict(sail=sail, source_id=source, state=t["state"]))
        if t["state"] == "verified_empty":
            continue
        kml = read_kml(path)
        if kml["file_sha256"] != source or kml["content_sha256"] != t["content_sha256"]:
            raise ValueError("source changed during read")
        fs, es, rejected = normalize(kml["rows"], source)
        q = t["quality"]
        if (len(fs), len(rejected), sum(e["gap"] for e in es)) != (
                q["accepted"], q["rejected_count"], q["gaps"]):
            raise ValueError("normalization differs from inventory")
        by = {f["ordinal"]: micros(f["utc"]) for f in fs}
        fixes.extend(dict(sail=sail, ordinal=f["ordinal"], utc_us=by[f["ordinal"]],
                          lat_deg=f["lat_deg"], lon_deg=f["lon_deg"], quality=f["quality"]) for f in fs)
        edges.extend(dict(sail=sail, from_ordinal=e["from_ordinal"], to_ordinal=e["to_ordinal"],
                          start_us=by[e["from_ordinal"]], end_us=by[e["to_ordinal"]],
                          seconds=e["seconds"], gap=e["gap"], gap_reason=e["gap_reason"],
                          metres=e["metres"], speed_mps=e["speed_mps"]) for e in es)
    return {"tracks": tracks, "fixes": fixes, "edges": edges}


def saved_name(inventory_path):
    """The saved copy for this inventory and this reading code, or None outside a race build.

    A change to either gives another name, so an old copy is never picked up.
    """
    folder = Path(inventory_path).parent
    if not (folder / "manifests").is_dir():
        return None
    here = Path(__file__).resolve().parent
    made = hashlib.sha256(Path(inventory_path).read_bytes())
    for name in ("observations.py", "ingest.py", "kml.py", "fleet_inventory.py"):
        made.update(hashlib.sha256((here / name).read_bytes()).digest())
    return folder / "tracks" / f"{made.hexdigest()}.json"


def pack(data):
    """Columns, not rows: smaller, and quicker to read back."""
    return json.dumps({kind: dict(fields=(f := list(rows[0]) if rows else []), columns=[[r[k] for r in rows] for k in f])
                       for kind, rows in data.items()}, separators=(",", ":"), allow_nan=False)


def unpack(text):
    return {kind: [dict(zip(t["fields"], row)) for row in zip(*t["columns"])] for kind, t in json.loads(text).items()}


def load_observations(inventory_path, source_dir):
    """The fleet's fixes and edges. Read from the original files once in a race build, then from a saved copy.

    The original files are hashed against the inventory every time, saved copy or not. The copy carries
    its own hash, and one that does not match is read again from the originals.
    """
    inventory = json.loads(Path(inventory_path).read_text())
    saved = saved_name(inventory_path)
    if saved and saved.is_file():
        for t in inventory["tracks"]:
            if hashlib.sha256((Path(source_dir) / t["source_file"]).read_bytes()).hexdigest() != t["file_sha256"]:
                raise ValueError("source hash mismatch")
        head, _, text = saved.read_text(encoding="utf-8").partition("\n")
        if head == hashlib.sha256(text.encode()).hexdigest():
            return unpack(text)
    data = read_tracks(inventory, source_dir)
    if saved:
        text = pack(data)
        saved.parent.mkdir(mode=0o700, exist_ok=True)
        for old in saved.parent.glob("*.json"):
            old.unlink(missing_ok=True)
        partial = saved.with_name(f"{saved.stem}.{os.getpid()}.partial")
        with os.fdopen(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.write(hashlib.sha256(text.encode()).hexdigest() + "\n" + text)
        os.replace(partial, saved)
    return data
