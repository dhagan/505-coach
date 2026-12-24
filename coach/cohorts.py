"""Join published results to validated track IDs without replacing missing members."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from .fleet_inventory import SAIL
from .config import resolve

SCORE = re.compile(r"([0-9]+)(?:\.0+)?(?: ([A-Z][A-Za-z0-9-]*))?")


def parse_score(value):
    raw = value.strip()
    discarded = raw.startswith("(") and raw.endswith(")")
    parsed = raw[1:-1].strip() if discarded else raw
    m = SCORE.fullmatch(parsed)
    if not m or int(m[1]) < 1:
        raise ValueError("unsupported published score")
    points, code = int(m[1]), m[2]
    # Numeric score without a scoring code is a finish rank for this event's
    # Appendix A results. Discarded race scores remain valid race results.
    return dict(score_raw=raw, score_points=points, scoring_code=code,
                discarded=discarded, race_rank=points if code is None else None)


def read_results(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"overall_rank", "sail", "r1_score"}.issubset(reader.fieldnames or ()):
            raise ValueError("missing results columns")
        rows = []
        for row in reader:
            if not SAIL.fullmatch(row["sail"]):
                raise ValueError("invalid results sail")
            rows.append(dict(sail=row["sail"], overall_rank=int(row["overall_rank"]),
                             **parse_score(row["r1_score"])))
    rows.sort(key=lambda r: r["overall_rank"])
    if [r["overall_rank"] for r in rows] != list(range(1, len(rows)+1)):
        raise ValueError("incomplete or tied overall ranks require review")
    if len({r["sail"] for r in rows}) != len(rows):
        raise ValueError("duplicate results sail")
    finishes = sorted(r["race_rank"] for r in rows if r["race_rank"] is not None)
    if finishes != list(range(1, len(finishes)+1)):
        raise ValueError("ambiguous or incomplete race finishing ranks require review")
    return rows


def read_aliases(path):
    if path is None:
        return {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"official_sail", "tracker_sail", "review_note"}.issubset(reader.fieldnames or ()):
            raise ValueError("missing alias columns")
        result = {}
        for row in reader:
            official, tracker = row["official_sail"], row["tracker_sail"]
            if (not SAIL.fullmatch(official) or not SAIL.fullmatch(tracker)
                    or official in result or not row["review_note"].strip()
                    or tracker in result.values()):
                raise ValueError("invalid or nonunique reviewed alias")
            result[official] = tracker
    return result


def reconcile(results, inventory, aliases, *, subject, race_size, overall_size=15, individual=None):
    if any(type(n) is not int or n < 1 for n in (race_size, overall_size)):
        raise ValueError("cohort sizes must be positive integers")
    tracks = {t["sail"]: t for t in inventory["tracks"]}
    official = {r["sail"] for r in results}
    if len(tracks) != len(inventory["tracks"]):
        raise ValueError("duplicate inventory sail")
    if subject not in official or not SAIL.fullmatch(subject):
        raise ValueError("subject missing from published results")
    if individual is not None and (individual not in official or individual == subject):
        raise ValueError("individual reference must be a distinct published sail")
    if len(results) < overall_size or sum(r["race_rank"] is not None for r in results) < race_size:
        raise ValueError("cohort exceeds published ranking range")
    if len(set(aliases.values())) != len(aliases):
        raise ValueError("duplicate alias target")
    for a, b in aliases.items():
        if a not in official or b not in tracks or a in tracks or b in official:
            raise ValueError("alias conflicts with exact identity or missing source")
    members = []
    used = set()
    for r in results:
        sail = r["sail"]
        key = sail if sail in tracks else aliases.get(sail)
        t = tracks.get(key)
        if key is not None:
            used.add(key)
        support = t.get("quality", {}).get("supported_edges", 0) if t else 0
        state = t["state"] if t else "no_matching_track"
        candidate = sail != subject and state == "verified_nonempty" and support > 0
        members.append(dict(**r, tracker_sail=key,
                            identity_match="exact" if key == sail else ("reviewed_alias" if key else "unmatched"),
                            track_state=state, supported_edges=support, is_subject=sail == subject,
                            candidate_for_comparison=candidate))
    overall = [m for m in members if m["overall_rank"] <= overall_size]
    race = sorted((m for m in members if m["race_rank"] is not None and m["race_rank"] <= race_size),
                  key=lambda m: m["race_rank"])
    return dict(schema_version="cohorts-2", subject=subject,
                overall_size=overall_size, race_size=race_size,
                results=members, overall=overall, race=race,
                individual=next((m for m in members if m["sail"] == individual), None),
                tracker_only=sorted(set(tracks)-used))

CSV_FIELDS = ("sail", "tracker_sail", "identity_match", "overall_rank", "race_rank",
              "score_raw", "scoring_code", "discarded", "track_state", "supported_edges",
              "is_subject", "overall_member", "race_member", "candidate_for_comparison")


def export_csv(result, out):
    writer = csv.DictWriter(out, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    overall = {m["sail"] for m in result["overall"]}
    race = {m["sail"] for m in result["race"]}
    for m in result["results"]:
        writer.writerow(dict(**m, overall_member=m["sail"] in overall, race_member=m["sail"] in race))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results")
    parser.add_argument("inventory")
    parser.add_argument("--aliases")
    parser.add_argument("--config", help="Versioned settings file; default is config/analysis-defaults.json")
    parser.add_argument("--subject", help="Override subject sail")
    parser.add_argument("--overall-size", type=int, help="Override overall cohort size")
    parser.add_argument("--race-size", type=int, help="Override race finish cohort size")
    parser.add_argument("--individual", help="Optional distinct published-sail individual reference")
    parser.add_argument("--results-source", required=True)
    parser.add_argument("--results-as-of", required=True)
    parser.add_argument("--results-status", required=True, choices=["provisional", "final"])
    parser.add_argument("--race-size-status", choices=["provisional", "approved", "configured"], help="Optional explicit status, e.g. reproduce a historical provisional selection")
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    config, cfg_provenance = resolve(args.config, subject=args.subject,
                                     overall_size=args.overall_size, race_size=args.race_size,
                                     individual=args.individual)
    output = reconcile(read_results(args.results), json.loads(Path(args.inventory).read_text()),
                       read_aliases(args.aliases), subject=config["subject_sail"],
                       race_size=config["race_cohort_size"], overall_size=config["overall_cohort_size"],
                       individual=config["individual_reference_sail"])
    output["configuration"] = config
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else None
    output["provenance"] = dict(results_source=args.results_source, results_as_of=args.results_as_of,
                                results_status=args.results_status,
                                race_size_status=args.race_size_status or cfg_provenance["race_size_status"],
                                configuration=cfg_provenance,
                                results_sha256=digest(args.results), aliases_sha256=digest(args.aliases),
                                inventory_sha256=digest(args.inventory))
    if args.csv:
        export_csv(output, sys.stdout)
    else:
        print(json.dumps(output, indent=2, sort_keys=True))
