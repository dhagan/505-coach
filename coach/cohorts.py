"""Join published results to validated track IDs without replacing missing members."""
import argparse
from collections import Counter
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


def read_results(path, column="r1_score"):
    """Published rows in overall order. `column` is None when this race's scores are not published."""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"overall_rank", "sail", *([column] if column else [])}.issubset(reader.fieldnames or ()):
            raise ValueError("missing results columns")
        rows = []
        for row in reader:
            if not SAIL.fullmatch(row["sail"]):
                raise ValueError("invalid results sail")
            rows.append(dict(sail=row["sail"], overall_rank=int(row["overall_rank"]),
                             **(parse_score(row[column]) if column else {})))
    rows.sort(key=lambda r: r["overall_rank"])
    if [r["overall_rank"] for r in rows] != list(range(1, len(rows)+1)):
        raise ValueError("incomplete or tied overall ranks require review")
    if len({r["sail"] for r in rows}) != len(rows):
        raise ValueError("duplicate results sail")
    if not column:
        return rows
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


def join(results, tracks, aliases, subject):
    """Published rows with their tracks, and the tracks used. Missing members are kept."""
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
    return members, used


def finish_order(graph):
    """Tracked boats in the order they crossed the finish, from the leg event graph.

    A boat that retired can still cross the finish on its way home, so one that was missed
    at more than one mark on the course is left out. GPS gaps alone hide at most one.
    """
    last = max(n["index"] for n in graph["nodes"] if n["type"] == "control_point")
    sails = {n["id"]: n["sail"] for n in graph["nodes"] if n["type"] == "boat"}
    unseen = Counter(n["id"].split("/event/")[0] for n in graph["nodes"] if n["type"] == "boundary_event"
                     and 0 < n["control"] < last and n["status"] in ("unresolved", "isolated"))
    done = sorted((n["utc_us"], sails[n["id"].split("/event/")[0]]) for n in graph["nodes"]
                  if n["type"] == "boundary_event" and n["control"] == last and n["status"] == "candidate" and unseen[n["id"].split("/event/")[0]] <= 1)
    return [sail for _, sail in done]


def unpublished(results, inventory, aliases, finishers, *, subject, race_size, overall_size, individual=None):
    """Groups for a race whose result is not published: the race group is the GPS finish order.

    `finishers` is None when no finish could be worked out. `race_rank` stays empty, so
    nothing here can be mistaken for a published result.
    """
    if any(type(n) is not int or n < 1 for n in (race_size, overall_size)):
        raise ValueError("cohort sizes must be positive integers")
    tracks = {t["sail"]: t for t in inventory["tracks"]}
    # Aliases are only for boats in the published list that raced under another sail.
    aliases = {a: b for a, b in aliases.items() if a not in tracks and b in tracks}
    members, used = join(results, tracks, aliases, subject)
    extra = [dict(sail=s, overall_rank=None) for s in sorted(set(tracks) - used)]
    members += join(extra, tracks, {}, subject)[0]
    place = {s: i for i, s in enumerate(finishers or [], 1)}
    for m in members:
        at = place.get(m["tracker_sail"])
        m.update(race_rank=None, score_points=None, scoring_code=None, discarded=False, gps_finish=at,
                 score_raw=f"not published ({at} by GPS)" if at else "not published")
    if subject not in {m["sail"] for m in members}:
        raise ValueError(f"no track or published result for {subject}")
    if individual is not None and individual not in {m["sail"] for m in members}:
        raise ValueError("individual reference is not in this race")
    race = sorted((m for m in members if m["gps_finish"] and m["gps_finish"] <= race_size),
                  key=lambda m: m["gps_finish"])
    overall = [m for m in members if m["overall_rank"] is not None and m["overall_rank"] <= overall_size]
    notes = [f"This race has no published result here. 'Race top {race_size}' means the first {len(race)} boats to "
             "finish by GPS, before any protest or penalty."] if race else [
        f"This race has no published result here and no finish times by GPS, so the race top {race_size} is empty."]
    if not overall:
        notes.append(f"No overall standings were available, so the overall top {overall_size} is empty.")
    return dict(schema_version="cohorts-2", subject=subject, overall_size=overall_size, race_size=race_size,
                results=members, overall=overall, race=race,
                individual=next((m for m in members if m["sail"] == individual), None),
                tracker_only=[m["sail"] for m in extra] if results else [], notes=notes)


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
    members, used = join(results, tracks, aliases, subject)
    overall = [m for m in members if m["overall_rank"] <= overall_size]
    race = sorted((m for m in members if m["race_rank"] is not None and m["race_rank"] <= race_size),
                  key=lambda m: m["race_rank"])
    return dict(schema_version="cohorts-2", subject=subject,
                overall_size=overall_size, race_size=race_size,
                results=members, overall=overall, race=race,
                individual=next((m for m in members if m["sail"] == individual), None),
                tracker_only=sorted(set(tracks)-used))


def left_out_rows(sails, results, aliases):
    """The boats that raced but have no good track, with the place the published result gives them."""
    official = {tracker: sail for sail, tracker in aliases.items()}
    listed = {m["sail"]: m for m in results}
    rows = []
    for tracker in sails:
        sail = official.get(tracker, tracker)
        rows.append(dict(sail=sail, tracker_sail=tracker, race_rank=listed.get(sail, {}).get("race_rank")))
    return rows


def left_out_names(cohorts):
    """The boats left out for want of a good track, by name and published place, or nothing."""
    rows = cohorts.get("left_out") or []
    if not rows:
        return ""
    names = ", ".join(r["sail"] + (f" (place {r['race_rank']})" if r["race_rank"] else "") for r in rows)
    return f"Left out, no good track: {names}."


def left_out_line(cohorts, more=""):
    """The same in one plain line that says what it means for the numbers, or nothing."""
    names = left_out_names(cohorts)
    return names and f"{names} Not in any comparison or GPS place{more}."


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
    parser.add_argument("results", help="published results CSV, or - when there is none")
    parser.add_argument("inventory")
    parser.add_argument("--aliases")
    parser.add_argument("--config", help="Versioned settings file; default is config/analysis-defaults.json")
    parser.add_argument("--subject", help="Override subject sail")
    parser.add_argument("--overall-size", type=int, help="Override overall cohort size")
    parser.add_argument("--race-size", type=int, help="Override race finish cohort size")
    parser.add_argument("--individual", help="Optional distinct published-sail individual reference")
    parser.add_argument("--results-source", required=True)
    parser.add_argument("--results-as-of", required=True)
    parser.add_argument("--results-status", required=True, choices=["provisional", "final", "unpublished"],
                        help="status of this race's own result")
    parser.add_argument("--score-column", default="r1_score", help="this race's column in the results CSV")
    parser.add_argument("--finish-order", metavar="LEGS",
                        help="with --results-status unpublished: coach.legs output to take the finish order from")
    parser.add_argument("--race-size-status", choices=["provisional", "approved", "configured"], help="Optional explicit status, e.g. reproduce a historical provisional selection")
    parser.add_argument("--left-out", action="append", default=[], metavar="SAIL", help="a boat that raced but has no good track; repeatable")
    parser.add_argument("--csv", action="store_true")
    args = parser.parse_args()
    config, cfg_provenance = resolve(args.config, subject=args.subject,
                                     overall_size=args.overall_size, race_size=args.race_size,
                                     individual=args.individual)
    inventory = json.loads(Path(args.inventory).read_text())
    if set(args.left_out) & {t["sail"] for t in inventory["tracks"]}:
        raise ValueError("a boat cannot be left out and have a track")
    aliases = read_aliases(args.aliases)
    tracked = {a: b for a, b in aliases.items() if b not in args.left_out}
    chosen = dict(subject=config["subject_sail"], race_size=config["race_cohort_size"],
                  overall_size=config["overall_cohort_size"], individual=config["individual_reference_sail"])
    if args.results_status == "unpublished":
        graph = json.loads(Path(args.finish_order).read_text()) if args.finish_order else None
        if graph and graph["provenance"]["inventory_sha256"] != hashlib.sha256(Path(args.inventory).read_bytes()).hexdigest():
            raise ValueError("legs were built from a different inventory")
        output = unpublished([] if args.results == "-" else read_results(args.results, None), inventory,
                             tracked, finish_order(graph) if graph else None, **chosen)
    else:
        output = reconcile(read_results(args.results, args.score_column), inventory, tracked, **chosen)
    output["configuration"] = config
    if args.left_out:
        output["left_out"] = left_out_rows(args.left_out, output["results"], aliases)
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else None
    output["provenance"] = dict(results_source=args.results_source, results_as_of=args.results_as_of,
                                results_status=args.results_status,
                                race_size_status=args.race_size_status or cfg_provenance["race_size_status"],
                                configuration=cfg_provenance,
                                results_sha256=None if args.results == "-" else digest(args.results), aliases_sha256=digest(args.aliases),
                                inventory_sha256=digest(args.inventory))
    if args.finish_order:
        output["provenance"]["legs_sha256"] = digest(args.finish_order)
    if args.csv:
        export_csv(output, sys.stdout)
    else:
        print(json.dumps(output, indent=2, sort_keys=True))
