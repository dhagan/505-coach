"""Build a private synchronized GPS track/speed replay, without event inference."""
import argparse
import hashlib
import json
from pathlib import Path

from .storage_benchmark import load_observations

WEB = Path(__file__).resolve().parent / "web"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_payload(observations, cohorts, requested=None):
    """Use published identities, not numeric-sail guesses; retain missing selections."""
    members = {m["sail"]: m for m in cohorts["results"]}
    tracks = {t["sail"]: t for t in observations["tracks"]}
    subject = cohorts["subject"]
    if requested is None:
        requested = [subject]
        for group in ("overall", "race"):
            peer = next((m["sail"] for m in cohorts[group] if m["candidate_for_comparison"]), None)
            if peer is not None:
                requested.append(peer)
        if cohorts["individual"]:
            requested.append(cohorts["individual"]["sail"])
    selected = list(dict.fromkeys([subject, *requested]))
    if any(s not in members for s in selected):
        raise ValueError("replay selection must use exact published sail identities")
    out = []
    for sail in selected:
        member = members[sail]
        tracker = member["tracker_sail"]
        track = tracks.get(tracker)
        if member["track_state"] != "no_matching_track" and (track is None or track["state"] != member["track_state"]):
            raise ValueError("cohort/observation track state mismatch")
        fs = sorted((f for f in observations["fixes"] if f["sail"] == tracker), key=lambda f:f["utc_us"])
        es = sorted((e for e in observations["edges"] if e["sail"] == tracker), key=lambda e:e["start_us"])
        if len(es) != max(0, len(fs)-1):
            raise ValueError("replay edges must correspond to consecutive normalized fixes")
        for a, b, e in zip(fs, fs[1:], es):
            if (e["from_ordinal"], e["to_ordinal"], e["start_us"], e["end_us"]) != (a["ordinal"], b["ordinal"], a["utc_us"], b["utc_us"]):
                raise ValueError("replay endpoint lineage mismatch")
            if not e["gap"] and (a["quality"] != "valid" or b["quality"] != "valid" or e["speed_mps"] is None):
                raise ValueError("unsupported replay edge")
        out.append(dict(sail=sail, tracker_sail=tracker, subject=sail == subject,
                        source_id=track["source_id"] if track else None,
                        state=member["track_state"], identity_match=member["identity_match"],
                        fixes=[{k:v for k,v in f.items() if k != "sail"} for f in fs],
                        edges=[{k:v for k,v in e.items() if k != "sail"} for e in es]))
    times = [f["utc_us"] for t in out for f in t["fixes"]]
    if not times:
        raise ValueError("no observations for replay selection")
    return dict(schema_version="replay-1", subject=subject, tracks=out,
                start_us=min(times), end_us=max(times),
                semantics={"time":"UTC integer microseconds", "speed":"edge-average ground speed (m/s)",
                           "position":"observed fix or estimated within supported edge; never across gap",
                           "edge_interval":"start inclusive, end exclusive",
                           "event_status":"unreviewed; no inferred event labels"},
                configuration=cohorts["configuration"], cohort_provenance=cohorts["provenance"])


def render_html(payload):
    template = (WEB / "replay.html").read_text(encoding="utf-8")
    # Embed only structured JSON; escape HTML-significant characters to prevent script injection.
    data = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return template.replace("/*REPLAY_MODEL*/", (WEB/"replay-model.js").read_text(encoding="utf-8"), 1).replace("/*REPLAY_UI*/", (WEB/"replay-ui.js").read_text(encoding="utf-8"), 1).replace("/*REPLAY_DATA*/", data, 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("cohorts")
    p.add_argument("output", help="Private HTML path; never write original tracks into docs/")
    p.add_argument("--boat", action="append", help="Additional exact published sail; repeat to select")
    args = p.parse_args()
    out = Path(args.output).resolve()
    if "docs" in out.parts or not out.parent.is_dir():
        raise ValueError("use an existing private output directory, outside docs/")
    inv_hash = digest(args.inventory)
    cohorts_hash = digest(args.cohorts)
    cohorts = json.loads(Path(args.cohorts).read_text(encoding="utf-8"))
    if cohorts["provenance"]["inventory_sha256"] != inv_hash:
        raise ValueError("cohort inventory hash mismatch")
    payload = build_payload(load_observations(args.inventory, args.source_dir), cohorts, args.boat)
    if digest(args.inventory) != inv_hash or digest(args.cohorts) != cohorts_hash:
        raise ValueError("input metadata changed during replay build")
    payload["input_hashes"] = dict(inventory_sha256=inv_hash, cohorts_sha256=cohorts_hash)
    # Exclusive safe permissions even when umask is permissive.
    import os
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(render_html(payload))
    print(json.dumps({"schema_version":payload["schema_version"], "tracks":len(payload["tracks"]),
        "fixes":sum(len(t["fixes"]) for t in payload["tracks"]),
        "supported_edges":sum(not e["gap"] for t in payload["tracks"] for e in t["edges"]),
        "gaps":sum(e["gap"] for t in payload["tracks"] for e in t["edges"])}, sort_keys=True))

if __name__ == "__main__":
    main()
