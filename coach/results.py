"""T20a: build the private, self-contained sailor results page for one race.

The page joins the verified replay tracks (T08) to the leg event graph (T10a).
It adds no analysis: views whose results do not exist yet say so.
"""
import argparse
import json
import os
from pathlib import Path

from .legs import SCHEMA as LEGS_SCHEMA
from .replay import build_payload as replay_payload
from .replay import digest
from .storage_benchmark import load_observations

WEB = Path(__file__).resolve().parent / "web"
SCHEMA = "results-1"
# Seconds shown each side of a selected start, mark or finish. Display only.
EVENT_MARGIN_S = 30
EVENT_FIELDS = ("control", "name", "status", "reason", "utc_us", "bracket_us", "distance_m",
                "basis", "nearest_mark", "alternatives_us", "boat_ordinals", "marks")
LEG_FIELDS = ("leg", "name", "status", "reason", "elapsed_s", "supported_distance_m",
              "supported_fraction")

# `task` is the backlog item in plan/tasks.md that will supply a missing view.
VIEWS = [
    dict(id="overview", title="Overview", available=True),
    dict(id="legs", title="Legs", available=True),
    dict(id="track", title="Track and speed", available=True),
    dict(id="maneuvers", title="Maneuvers", available=False,
         tasks=[dict(id="T10b", title="Maneuver and rounding phases")],
         will_show="Each tack, gybe and mark rounding: how you went in, turned and got back up to speed.",
         meanwhile="Track and speed shows your path and speed over ground through any mark."),
    dict(id="gaps", title="Gaps", available=False,
         tasks=[dict(id="T13a", title="Gap and attribution")],
         will_show="Time and distance gained or lost against other boats at the same point on the course.",
         meanwhile="Legs shows how long each leg took. A longer leg time does not say where or why time was lost."),
    dict(id="wind", title="Wind and current", available=False,
         tasks=[dict(id="T11b", title="Environmental adapters"),
                dict(id="T11c", title="Fleet-derived wind graph"),
                dict(id="T11d", title="Current sensitivity")],
         will_show="Wind direction and shifts, and tidal current, each with its source and how sure we are.",
         meanwhile="Nothing on this page uses wind or current. Legs are named by their marks, not as upwind or downwind."),
    dict(id="polar", title="Polar", available=False,
         tasks=[dict(id="T12a", title="Empirical polar")],
         will_show="How your speed compares with what the fleet achieved at similar angles.",
         meanwhile="Track and speed shows speed over ground, without a target to compare it with."),
    dict(id="debrief", title="Debrief", available=False,
         tasks=[dict(id="T14a", title="Evidence-ranked debrief")],
         will_show="The biggest findings from the race, the evidence for each, and questions to talk through as a crew.",
         meanwhile="Use Legs and Track and speed to pick out moments you want to talk about."),
]


def pack_track(track):
    """Columnar form of a replay track; results-model.js expands it again.

    Edge endpoints are omitted because replay_payload has already checked that
    they equal consecutive fixes.
    """
    fixes, edges = track["fixes"], track["edges"]
    base = fixes[0]["utc_us"] if fixes else 0
    return dict(base_us=base,
                ordinal=[f["ordinal"] for f in fixes],
                offset_us=[f["utc_us"] - base for f in fixes],
                lat_deg=[f["lat_deg"] for f in fixes],
                lon_deg=[f["lon_deg"] for f in fixes],
                quality={str(i): f["quality"] for i, f in enumerate(fixes) if f["quality"] != "valid"},
                speed_mps=[None if e["gap"] else e["speed_mps"] for e in edges],
                gap_reason={str(i): e["gap_reason"] or "unsupported"
                            for i, e in enumerate(edges) if e["gap"]})


def default_boats(cohorts):
    """Every published member of both cohorts, including those without a track."""
    chosen = [m["sail"] for m in cohorts["race"] + cohorts["overall"]]
    if cohorts["individual"]:
        chosen.append(cohorts["individual"]["sail"])
    return list(dict.fromkeys(chosen))


def course_of_boat(nodes, track, controls):
    """One boat's boundary events and legs, checked against its own fixes."""
    node = next((n for n in nodes if n["type"] == "boat" and n["sail"] == track["tracker_sail"]), None)
    if node is None or not node["fixes"]:
        if track["fixes"]:
            raise ValueError("leg event graph is missing a tracked boat")
        return [], []
    if node["source_id"] != track["source_id"]:
        raise ValueError("leg event graph used a different source track")
    prefix = node["id"] + "/"
    mine = [n for n in nodes if n["id"].startswith(prefix)]
    events = sorted((n for n in mine if n["type"] == "boundary_event"), key=lambda n: n["control"])
    legs = sorted((n for n in mine if n["type"] == "leg"), key=lambda n: n["leg"])
    if ([e["control"] for e in events] != [c["index"] for c in controls]
            or [x["leg"] for x in legs] != [c["index"] for c in controls[1:]]):
        raise ValueError("leg event graph does not cover the course once")
    times = {f["ordinal"]: f["utc_us"] for f in track["fixes"]}
    for e in events:
        if e["utc_us"] is None:
            if not e.get("reason"):
                raise ValueError("unresolved boundary without a reason")
            continue
        seen = [times.get(o) for o in e["boat_ordinals"]]
        if not seen or None in seen or not min(seen) <= e["utc_us"] <= max(seen):
            raise ValueError("boundary event does not match its source fixes")
    for a, b, leg in zip(events, events[1:], legs):
        resolved = a["utc_us"] is not None and b["utc_us"] is not None
        if resolved != (leg["elapsed_s"] is not None) or (resolved and a["utc_us"] >= b["utc_us"]):
            raise ValueError("leg does not agree with its boundaries")
    keep = lambda n, fields: {k: n[k] for k in fields if n.get(k) is not None}
    return [keep(e, EVENT_FIELDS) for e in events], [keep(x, LEG_FIELDS) for x in legs]


def build_payload(observations, cohorts, graph, requested=None):
    if graph["schema_version"] != LEGS_SCHEMA:
        raise ValueError("unsupported leg event graph schema")
    replay = replay_payload(observations, cohorts, default_boats(cohorts) + list(requested or []))
    controls = sorted((n for n in graph["nodes"] if n["type"] == "control_point"), key=lambda n: n["index"])
    members = {m["sail"]: m for m in cohorts["results"]}
    overall = {m["sail"] for m in cohorts["overall"]}
    race = {m["sail"] for m in cohorts["race"]}
    boats = []
    for t in replay["tracks"]:
        events, legs = course_of_boat(graph["nodes"], t, controls)
        m = members[t["sail"]]
        boats.append(dict(sail=t["sail"], tracker_sail=t["tracker_sail"], subject=t["subject"],
                          source_id=t["source_id"], state=t["state"],
                          race_rank=m["race_rank"], score_raw=m["score_raw"], overall_rank=m["overall_rank"],
                          in_race_cohort=t["sail"] in race, in_overall_cohort=t["sail"] in overall,
                          events=events, legs=legs, track=pack_track(t)))
    return dict(schema_version=SCHEMA, race=graph["race"], subject=replay["subject"],
                start_us=replay["start_us"], end_us=replay["end_us"], event_margin_us=EVENT_MARGIN_S * 1_000_000,
                controls=[dict(index=c["index"], name=c["name"], kind=c["kind"]) for c in controls],
                boats=boats, views=VIEWS,
                cohort_sizes=dict(race=cohorts["race_size"], overall=cohorts["overall_size"]),
                results_status=cohorts["provenance"].get("results_status"),
                review_status=graph["review_status"], limitations=graph["limitations"],
                provenance=dict(cohorts=cohorts["provenance"], legs=graph.get("provenance"),
                                legs_method=graph["method"]))


def render_html(payload):
    read = lambda name: (WEB / name).read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    for char in "<>&":
        data = data.replace(char, f"\\u{ord(char):04x}")
    page = read("results.html")
    # Data goes last so text inside it can never be taken for a placeholder.
    for slot, text in (("/*REPLAY_MODEL*/", read("replay-model.js")),
                       ("/*RESULTS_MODEL*/", read("results-model.js")),
                       ("/*RESULTS_UI*/", read("results-ui.js")),
                       ("/*RESULTS_DATA*/", data)):
        if page.count(slot) != 1:
            raise ValueError(f"template must contain {slot} once")
        page = page.replace(slot, text)
    return page


def private_output(path):
    out = Path(path).resolve()
    if "docs" in (p.casefold() for p in out.parts) or not out.parent.is_dir():
        raise ValueError("use an existing private output directory, outside docs/")
    return out


def write_private(path, text):
    """Create, never overwrite, an owner-only file outside docs/."""
    out = private_output(path)
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(text)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("cohorts", help="coach.cohorts output for the same inventory")
    p.add_argument("legs", help="coach.legs event graph for the same inventory")
    p.add_argument("output", help="new private HTML file, outside docs/")
    p.add_argument("--boat", action="append", help="also include this exact published sail; repeatable")
    a = p.parse_args()
    private_output(a.output)
    inputs = dict(inventory_sha256=a.inventory, cohorts_sha256=a.cohorts, legs_sha256=a.legs)
    before = {k: digest(v) for k, v in inputs.items()}
    cohorts, graph = (json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.cohorts, a.legs))
    if any(x["provenance"]["inventory_sha256"] != before["inventory_sha256"] for x in (cohorts, graph)):
        raise ValueError("cohorts, legs and inventory must describe the same tracks")
    payload = build_payload(load_observations(a.inventory, a.source_dir), cohorts, graph, a.boat)
    if {k: digest(v) for k, v in inputs.items()} != before:
        raise ValueError("inputs changed while building the page")
    payload["input_hashes"] = before
    page = render_html(payload)
    write_private(a.output, page)
    print(json.dumps(dict(schema_version=SCHEMA, boats=len(payload["boats"]),
                          boats_without_track=sum(not b["track"]["ordinal"] for b in payload["boats"]),
                          fixes=sum(len(b["track"]["ordinal"]) for b in payload["boats"]),
                          html_bytes=len(page.encode("utf-8"))), sort_keys=True))


if __name__ == "__main__":
    main()
