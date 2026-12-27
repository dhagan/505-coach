"""T20a: build the private, self-contained sailor results page for one race.

The page joins the verified replay tracks (T08) to the leg event graph (T10a).
Tacks, headers and lifts come from T21/T27 when supplied. It adds no analysis of
its own: views whose results do not exist yet say so.
"""
import argparse
import json
import os
from pathlib import Path
from statistics import median

from .courseside import SCHEMA as COURSESIDE_SCHEMA
from .laylines import SCHEMA as LAYLINES_SCHEMA
from .legs import SCHEMA as LEGS_SCHEMA
from .replay import build_payload as replay_payload
from .replay import digest
from .observations import load_observations
from .topcone import SCHEMA as TOPCONE_SCHEMA
from .turncost import SCHEMA as TURNCOST_SCHEMA
from .places import SCHEMA as PLACES_SCHEMA
from .shifts import SCHEMA as SHIFTS_SCHEMA
from .timesplit import SCHEMA as TIMESPLIT_SCHEMA
from .windcheck import SCHEMA as WINDCHECK_SCHEMA
from .habits import SCHEMA as HABITS_SCHEMA
from .heldspeed import SCHEMA as HELDSPEED_SCHEMA
from .roundings import SCHEMA as ROUNDINGS_SCHEMA
from .gybes import SCHEMA as GYBES_SCHEMA
from .gatechoice import SCHEMA as GATECHOICE_SCHEMA
from .start import SCHEMA as START_SCHEMA
from .straightline import SCHEMA as STRAIGHTLINE_SCHEMA
from .tacks import SCHEMA as TACKS_SCHEMA

WEB = Path(__file__).resolve().parent / "web"
SCHEMA = "results-1"
# Seconds shown each side of a selected start, mark or finish. Display only.
EVENT_MARGIN_S = 30
EVENT_FIELDS = ("control", "name", "status", "reason", "utc_us", "bracket_us", "distance_m",
                "basis", "nearest_mark", "alternatives_us", "boat_ordinals", "marks")
LEG_FIELDS = ("leg", "name", "status", "reason", "elapsed_s", "supported_distance_m",
              "supported_fraction")

# `task` is the backlog item in plan/tasks.md that will supply a missing view.
QUESTIONS = Path(__file__).resolve().parents[1] / "config" / "coaching-questions.json"
VIEWS = [
    dict(id="questions", title="Questions", available=True),
    dict(id="overview", title="Overview", available=True),
    dict(id="start", title="Start", available=True),
    dict(id="legs", title="Legs", available=True),
    dict(id="track", title="Track and speed", available=True),
    dict(id="tacks", title="Tacks and headers", available=True),
    dict(id="maneuvers", title="Tack and gybe cost", available=True),
    dict(id="gaps", title="Gaps", available=False,
         tasks=[dict(id="T13a", title="Gap and attribution")],
         will_show="Time and distance gained or lost against other boats at the same point on the course.",
         meanwhile="Legs shows how long each leg took. A longer leg time does not say where or why time was lost."),
    dict(id="wind", title="Wind and current", available=False,
         tasks=[dict(id="T11b", title="Environmental adapters"),
                dict(id="T11c", title="Fleet-derived wind graph"),
                dict(id="T11d", title="Current sensitivity")],
         will_show="Wind direction and shifts, and tidal current, each with its source and how sure we are.",
         meanwhile="Tacks and headers shows the wind direction the fleet's own angles suggest on the beats. No wind speed or current is used anywhere."),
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


def pack_tacks(tacks, boats, cohorts):
    """Per-boat tacks for the page's boats, plus both cohorts' typical split per leg."""
    if tacks["schema_version"] != TACKS_SCHEMA:
        raise ValueError("unsupported tack analysis schema")
    rows = {}
    for x in tacks["boat_legs"]:
        rows.setdefault(x["sail"], []).append(x)
    known = {b["sail"]: b for b in boats}
    for b in boats:
        mine = rows.get(b["tracker_sail"], [])
        if any(x["source_id"] != b["source_id"] for x in mine):
            raise ValueError("tack analysis used a different source track")
        timed = {x["leg"]: x["elapsed_s"] for x in b["legs"] if "elapsed_s" in x}
        if {x["leg"] for x in mine} != set(timed):
            raise ValueError("tack analysis and leg event graph resolve different legs")
        if any(abs(sum(x["seconds"].values()) - timed[x["leg"]]) > 1e-3 for x in mine):
            raise ValueError("tack times do not add up to the leg")
        b["tacks"] = [{k: x[k] for k in ("leg", "seconds", "metres", "tacks")} for x in mine]
    legs = []
    for leg in tacks["legs"]:
        typical = {}
        for name in ("race", "overall"):
            sides = [x["seconds"] for m in cohorts[name] if m["sail"] in known
                     for x in known[m["sail"]]["tacks"] if x["leg"] == leg["leg"]]
            share = [s["starboard"] / (s["starboard"] + s["port"]) for s in sides if s["starboard"] + s["port"]]
            typical[name] = dict(boats=len(share), starboard_share=median(share) if share else None)
        # A beat's axis points at the wind and a run's points away from it.
        from_deg = None if leg["kind"] is None else (leg["axis_deg"] + (180 if leg["kind"] == "run" else 0)) % 360
        shift = leg["shift"]
        legs.append(dict(leg=leg["leg"], kind=leg["kind"], side_reason=leg["side_reason"], wind_from_deg=from_deg,
                         shift_status=shift["status"], shift_reason=shift["reason"],
                         shift=[[p["utc_us"], p["axis_offset_deg"]] for p in shift["points"]]
                         if shift["status"] == "supported" else [], cohorts=typical))
    return dict(legs=legs, limitations=tacks["limitations"], review_status=tacks["review_status"],
                threshold_deg=tacks["config"]["header_threshold_deg"], method=tacks["method"],
                step_us=tacks["config"]["shift_step_s"] * 1_000_000)


def pack_straightline(straightline, boats, cohorts):
    """Per-boat comparison with each cohort on the same tack in the same minute."""
    if straightline["schema_version"] != STRAIGHTLINE_SCHEMA:
        raise ValueError("unsupported straight-line analysis schema")
    for name in ("race", "overall"):
        if straightline["cohorts"][name] != [m["tracker_sail"] for m in cohorts[name]]:
            raise ValueError("straight-line analysis used different cohorts")
    sources = {x["sail"]: x["source_id"] for x in straightline["boat_legs"]}
    keep = ("tacks", "seconds", "progress_metres", "speed_mps", "speed_error", "angle_deg", "angle_error",
            "progress_mps", "progress_error")
    for b in boats:
        if sources.get(b["tracker_sail"], b["source_id"]) != b["source_id"]:
            raise ValueError("straight-line analysis used a different source track")
        b["straightline"] = [
            dict(kind=c["kind"], cohort=c["cohort"], own_seconds=c["own_seconds"], result=c["result"],
                 **{side: dict({k: c[side].get(k) for k in keep}, boats=len(c[side]["boats"]))
                    for side in ("port", "starboard")})
            for c in straightline["comparisons"] if c["sail"] == b["tracker_sail"]]
        b["straight_legs"] = [{k: x[k] for k in ("leg", "kind", "turns", "port", "starboard")}
                              for x in straightline["boat_legs"] if x["sail"] == b["tracker_sail"]]
    return dict(typical=straightline["typical"], limitations=straightline["limitations"], method=straightline["method"])


def pack_laylines(laylines, boats, cohorts):
    """Per-boat overstands on each beat, plus what each cohort did."""
    if laylines["schema_version"] != LAYLINES_SCHEMA:
        raise ValueError("unsupported layline analysis schema")
    for name in ("race", "overall"):
        if laylines["cohorts"][name] != [m["tracker_sail"] for m in cohorts[name]]:
            raise ValueError("layline analysis used different cohorts")
    for b in boats:
        mine = [x for x in laylines["boat_legs"] if x["sail"] == b["tracker_sail"]]
        if any(x["source_id"] != b["source_id"] for x in mine):
            raise ValueError("layline analysis used a different source track")
        b["laylines"] = [dict({k: x[k] for k in ("leg", "judged", "overstood", "short", "possible", "unknown",
                                                 "overstood_s", "extra_m", "extra_s")},
                              tacks=[{k: t[k] for k in ("tack", "side", "status", "layline_us", "end_us", "overstood_s",
                                                        "past_m", "extra_m", "cause")}
                                     for t in x["tacks"] if t["status"] in ("overstood", "short", "possible")])
                         for x in mine]
    return dict(typical=[dict(leg=t["leg"], cohort=t["cohort"], boats=len(t["boats"]),
                              boats_overstood=t["boats_overstood"]) for t in laylines["typical"]],
                short_lengths=laylines["config"]["short_overstand_lengths"], limitations=laylines["limitations"],
                method=laylines["method"])


def checked(made, schema, what, boats, cohorts, rows):
    """Rows of one analysis by tracker sail, once its schema, cohorts and tracks agree with the page."""
    if made["schema_version"] != schema:
        raise ValueError(f"unsupported {what} analysis schema")
    if any(made["cohorts"][n] != [m["tracker_sail"] for m in cohorts[n]] for n in ("race", "overall")):
        raise ValueError(f"{what} analysis used different cohorts")
    found = {b["tracker_sail"]: [x for x in made[rows] if x["sail"] == b["tracker_sail"]] for b in boats}
    if any(x["source_id"] != b["source_id"] for b in boats for x in found[b["tracker_sail"]]):
        raise ValueError(f"{what} analysis used a different source track")
    return found


def pack_topcone(topcone, boats, cohorts):
    found = checked(topcone, TOPCONE_SCHEMA, "top-of-beat", boats, cohorts, "approaches")
    keep = ("leg", "radius_m", "status", "reason", "entry_us", "side", "seconds", "metres", "needed_m", "extra_m",
            "tacks", "place_at_entry", "place_at_mark", "places_gained")
    for b in boats:
        b["topcone"] = [{k: x[k] for k in keep} for x in found[b["tracker_sail"]]]
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in topcone["typical"]],
                distances_m=topcone["config"]["distances_m"], limitations=topcone["limitations"],
                method=topcone["method"])


def pack_turncost(turncost, boats, cohorts):
    found = checked(turncost, TURNCOST_SCHEMA, "turn-cost", boats, cohorts, "turns")
    keep = ("leg", "kind", "onto", "start_us", "end_us", "status", "reason", "lost_m", "lost_s", "entry_mps",
            "slowest_mps", "exit_mps", "turn_seconds", "turn_deg", "turn_rate_deg_s")
    for b in boats:
        b["turns"] = [{k: x[k] for k in keep} for x in found[b["tracker_sail"]]]
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in turncost["typical"]], noise=turncost["noise"],
                limitations=turncost["limitations"], method=turncost["method"])


def pack_start(start, boats, cohorts):
    found = checked(start, START_SCHEMA, "start", boats, cohorts, "starts")
    keep = ("status", "reason", "start_us", "after_opening_s", "order", "boats_started", "behind_gate_boat_m",
            "crossing_mps", "crossing_share", "first_tack_s")
    for b in boats:
        b["start"] = next((dict({k: x[k] for k in keep},
                                after=[dict(a, neighbours=len(a["neighbours"])) for a in x["after"]])
                           for x in found[b["tracker_sail"]]), None)
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in start["typical"]], last_start_s=start["last_start_s"],
                window_s=start["config"]["neighbour_window_s"], limitations=start["limitations"], method=start["method"])


def pack_courseside(courseside, boats, cohorts):
    found = checked(courseside, COURSESIDE_SCHEMA, "course-side", boats, cohorts, "boat_legs")
    keep = ("leg", "seconds", "unknown_s", "supported", "mean_offset_m", "furthest_m", "long_first", "long_second")
    for b in boats:
        b["courseside"] = [{k: x[k] for k in keep} for x in found[b["tracker_sail"]]]
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in courseside["typical"]], legs=courseside["legs"],
                limitations=courseside["limitations"], method=courseside["method"])


def pack_places(places, boats, cohorts):
    found = checked(places, PLACES_SCHEMA, "places", boats, cohorts, "boat_legs")
    marks = checked(places, PLACES_SCHEMA, "places", boats, cohorts, "mark_places")
    keep = ("leg", "compared", "place_before", "place_after", "gained", "ladder_places", "ladder_us", "step_places", "step_boats")
    for b in boats:
        b["places"] = dict(marks=[{k: x[k] for k in ("control", "place", "boats")} for x in marks[b["tracker_sail"]]],
                           legs=[{k: x[k] for k in keep} for x in found[b["tracker_sail"]]])
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in places["typical"]], steps=places["config"]["steps"],
                limitations=places["limitations"], method=places["method"])


def pack_shifts(shifts, boats, cohorts):
    found = checked(shifts, SHIFTS_SCHEMA, "shifts", boats, cohorts, "boat_legs")
    for b in boats:
        b["shifts"] = [{k: x[k] for k in ("leg", "spells", "turns")} for x in found[b["tracker_sail"]]]
    return dict(typical=[dict(t, boats=len(t["boats"])) for t in shifts["typical"]], legs=shifts["legs"],
                limitations=shifts["limitations"], method=shifts["method"])


def pack_timesplit(timesplit, boats, cohorts):
    found = checked(timesplit, TIMESPLIT_SCHEMA, "time-split", boats, cohorts, "boat_legs")
    for b in boats:
        b["timesplit"] = [dict({k: v for k, v in x.items() if k not in ("sail", "source_id", "leg_id")}, boats=len(x["boats"]))
                          for x in found[b["tracker_sail"]]]
    return dict(limitations=timesplit["limitations"], method=timesplit["method"])


def pack_heldspeed(heldspeed, boats, cohorts):
    found = checked(heldspeed, HELDSPEED_SCHEMA, "held-speed", boats, cohorts, "boat_legs")
    for b in boats:
        b["heldspeed"] = [dict(leg=x["leg"], reason=x.get("reason"), against=x["against"] and {
            g: dict(status=a["status"], boats=len(a["boats"]), fade=a["fade"], error=a["error"], result=a["result"])
            for g, a in x["against"].items()}) for x in found[b["tracker_sail"]]]
    return dict(limitations=heldspeed["limitations"], method=heldspeed["method"])


def pack_roundings(roundings, boats, cohorts):
    found = checked(roundings, ROUNDINGS_SCHEMA, "rounding", boats, cohorts, "roundings")
    keep = ("controls", "marks", "start_us", "end_us", "status", "reason", "speed_in_mps", "slowest_mps", "speed_out_mps",
            "lost_s", "lost_in_s", "lost_out_s", "place")
    for b in boats:
        b["roundings"] = [{k: x[k] for k in keep} for x in found[b["tracker_sail"]]]
    return dict(marks=roundings["marks"], limitations=roundings["limitations"], method=roundings["method"],
                typical=[dict({k: t[k] for k in ("controls", "group", "lost_s", "speed_in_mps", "speed_out_mps")},
                              boats=t["counts"]["lost_s"]) for t in roundings["typical"] if t["turns"] is None])


def pack_gybes(gybes, boats, cohorts):
    found = checked(gybes, GYBES_SCHEMA, "gybe", boats, cohorts, "boat_legs")
    for b in boats:
        b["gybes"] = [{k: x[k] for k in ("leg", "supported", "mean_offset_m", "gybe_count", "first_gybe_s")}
                      for x in found[b["tracker_sail"]]]
    return dict(legs=[{k: x[k] for k in ("leg", "paid", "paid_equal_gybes")} for x in gybes["legs"]],
                typical=[dict(t, boats=len(t["boats"])) for t in gybes["typical"]],
                limitations=gybes["limitations"], method=gybes["method"])


def pack_gatechoice(gatechoice, boats, cohorts):
    found = checked(gatechoice, GATECHOICE_SCHEMA, "gate-choice", boats, cohorts, "boat_legs")
    for b in boats:
        b["gatechoice"] = [{k: x[k] for k in ("leg", "status", "side", "reason", "tacked_in_rounding")}
                           for x in found[b["tracker_sail"]]]
    keep = ("leg", "name", "status", "reason", "rounded", "upwind", "outcome")
    return dict(gates=[{k: x.get(k) for k in keep} for x in gatechoice["gates"]],
                limitations=gatechoice["limitations"], method=gatechoice["method"])


def pack_habits(habits, cohorts):
    """The answer drawn from several races, for the boat it was made for."""
    if habits["schema_version"] != HABITS_SCHEMA:
        raise ValueError("unexpected habits schema")
    rivals = {m["tracker_sail"] for m in cohorts["overall"]}
    untracked = sum(m["tracker_sail"] is None for m in cohorts["overall"])       # in this race, though perhaps not in the others
    if rivals - {None} - set(habits["rivals"]) or len(set(habits["rivals"]) - rivals) > untracked:
        raise ValueError("habits were built for different cohorts")
    return dict(habits["answer"], subject=habits["subject"], races=habits["races"])


def build_payload(observations, cohorts, graph, requested=None, tacks=None, straightline=None, laylines=None,
                  topcone=None, turncost=None, start=None, courseside=None, places=None, shifts=None, timesplit=None, windcheck=None,
                  heldspeed=None, roundings=None, gybes=None, gatechoice=None, habits=None):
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
    packed = pack_tacks(tacks, boats, cohorts) if tacks else None
    straight = pack_straightline(straightline, boats, cohorts) if straightline else None
    lay = pack_laylines(laylines, boats, cohorts) if laylines else None
    cone = pack_topcone(topcone, boats, cohorts) if topcone else None
    turns = pack_turncost(turncost, boats, cohorts) if turncost else None
    began = pack_start(start, boats, cohorts) if start else None
    sides = pack_courseside(courseside, boats, cohorts) if courseside else None
    ranked = pack_places(places, boats, cohorts) if places else None
    answered = pack_shifts(shifts, boats, cohorts) if shifts else None
    causes = pack_timesplit(timesplit, boats, cohorts) if timesplit else None
    if windcheck and windcheck["schema_version"] != WINDCHECK_SCHEMA:
        raise ValueError("unsupported wind-check schema")
    stations = windcheck and dict(legs=windcheck["legs"], limitations=windcheck["limitations"], method=windcheck["method"])
    late = pack_heldspeed(heldspeed, boats, cohorts) if heldspeed else None
    rounded = pack_roundings(roundings, boats, cohorts) if roundings else None
    downwind = pack_gybes(gybes, boats, cohorts) if gybes else None
    chosen = pack_gatechoice(gatechoice, boats, cohorts) if gatechoice else None
    payload = dict(schema_version=SCHEMA, race=graph["race"], subject=replay["subject"],
                start_us=replay["start_us"], end_us=replay["end_us"], event_margin_us=EVENT_MARGIN_S * 1_000_000,
                controls=[dict(index=c["index"], name=c["name"], kind=c["kind"]) for c in controls],
                boats=boats, views=VIEWS, questions=json.loads(QUESTIONS.read_text(encoding="utf-8"))["groups"], tacks=packed, straightline=straight, laylines=lay, topcone=cone, turncost=turns,
                start=began, courseside=sides, places=ranked, shifts=answered, timesplit=causes, windcheck=stations,
                heldspeed=late, roundings=rounded, gybes=downwind, gatechoice=chosen,
                habits=pack_habits(habits, cohorts) if habits else None,
                cohort_sizes=dict(race=cohorts["race_size"], overall=cohorts["overall_size"]),
                results_status=cohorts["provenance"].get("results_status"),
                review_status=graph["review_status"], limitations=graph["limitations"],
                provenance=dict(cohorts=cohorts["provenance"], legs=graph.get("provenance"),
                                legs_method=graph["method"]))
    # What the groups really are, when the race has no published result. The three lists below
    # are the ones the page shows; the title says it on every view.
    if cohorts.get("notes"):
        payload["race"] += " (result not published, order by GPS)"
        for name in ("start", "tacks", "turncost"):
            if payload[name]:
                payload[name]["limitations"] = [*cohorts["notes"], *payload[name]["limitations"]]
    # The title is on every view, so nobody takes a boat without a good track for one that was compared.
    if gone := cohorts.get("left_out"):
        payload["race"] += f" (left out, no good track: {', '.join(m['sail'] for m in gone)})"
    return payload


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
    p.add_argument("--tacks", help="coach.tacks output for the same event graph")
    p.add_argument("--straightline", help="coach.straightline output for the same event graph and cohorts")
    p.add_argument("--laylines", help="coach.laylines output for the same event graph and cohorts")
    p.add_argument("--topcone", help="coach.topcone output for the same event graph and cohorts")
    p.add_argument("--turncost", help="coach.turncost output for the same event graph and cohorts")
    p.add_argument("--start", help="coach.start output for the same event graph and cohorts")
    p.add_argument("--courseside", help="coach.courseside output for the same event graph and cohorts")
    p.add_argument("--places", help="coach.places output for the same event graph and cohorts")
    p.add_argument("--shifts", help="coach.shifts output for the same tack analysis and cohorts")
    p.add_argument("--timesplit", help="coach.timesplit output for the same event graph and cohorts")
    p.add_argument("--windcheck", help="coach.windcheck output for the same tack analysis")
    p.add_argument("--heldspeed", help="coach.heldspeed output for the same event graph and cohorts")
    p.add_argument("--roundings", help="coach.roundings output for the same event graph and cohorts")
    p.add_argument("--gybes", help="coach.gybes output for the same event graph and cohorts")
    p.add_argument("--gatechoice", help="coach.gatechoice output for the same event graph and cohorts")
    p.add_argument("--habits", help="coach.habits output for the same event")
    a = p.parse_args()
    private_output(a.output)
    inputs = dict(inventory_sha256=a.inventory, cohorts_sha256=a.cohorts, legs_sha256=a.legs)
    if a.tacks:
        inputs["tacks_sha256"] = a.tacks
    if a.straightline:
        inputs["straightline_sha256"] = a.straightline
    if a.laylines:
        inputs["laylines_sha256"] = a.laylines
    if a.topcone:
        inputs["topcone_sha256"] = a.topcone
    if a.turncost:
        inputs["turncost_sha256"] = a.turncost
    if a.start:
        inputs["start_sha256"] = a.start
    if a.courseside:
        inputs["courseside_sha256"] = a.courseside
    if a.places:
        inputs["places_sha256"] = a.places
    if a.shifts:
        inputs["shifts_sha256"] = a.shifts
    if a.timesplit:
        inputs["timesplit_sha256"] = a.timesplit
    if a.windcheck:
        inputs["windcheck_sha256"] = a.windcheck
    for name in ("heldspeed", "roundings", "gybes", "gatechoice", "habits"):
        if getattr(a, name):
            inputs[f"{name}_sha256"] = getattr(a, name)
    before = {k: digest(v) for k, v in inputs.items()}
    cohorts, graph = (json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.cohorts, a.legs))
    if any(x["provenance"]["inventory_sha256"] != before["inventory_sha256"] for x in (cohorts, graph)):
        raise ValueError("cohorts, legs and inventory must describe the same tracks")
    tacks = json.loads(Path(a.tacks).read_text(encoding="utf-8")) if a.tacks else None
    if tacks and tacks["provenance"]["event_graph_sha256"] != before["legs_sha256"]:
        raise ValueError("tack analysis was built from a different event graph")
    straightline, laylines, topcone, turncost, start, courseside, places, timesplit = (json.loads(Path(f).read_text(encoding="utf-8")) if f else None
                              for f in (a.straightline, a.laylines, a.topcone, a.turncost, a.start, a.courseside, a.places, a.timesplit))
    heldspeed, roundings, gybes, gatechoice = (json.loads(Path(f).read_text(encoding="utf-8")) if f else None
                                               for f in (a.heldspeed, a.roundings, a.gybes, a.gatechoice))
    for name, made in (("straight-line", straightline), ("layline", laylines),
                       ("top-of-beat", topcone), ("turn-cost", turncost), ("start", start), ("course-side", courseside),
                       ("places", places), ("time-split", timesplit), ("held-speed", heldspeed), ("rounding", roundings),
                       ("gybe", gybes), ("gate-choice", gatechoice)):
        if made and [made["provenance"][k] for k in ("event_graph_sha256", "cohorts_sha256")] != [
                before["legs_sha256"], before["cohorts_sha256"]]:
            raise ValueError(f"{name} analysis was built from a different event graph or cohorts")
    shifts = json.loads(Path(a.shifts).read_text(encoding="utf-8")) if a.shifts else None
    if shifts and [shifts["provenance"][k] for k in ("tacks_sha256", "cohorts_sha256")] != [
            before.get("tacks_sha256"), before["cohorts_sha256"]]:
        raise ValueError("shift analysis was built from a different tack analysis or cohorts")
    habits = json.loads(Path(a.habits).read_text(encoding="utf-8")) if a.habits else None
    windcheck = json.loads(Path(a.windcheck).read_text(encoding="utf-8")) if a.windcheck else None
    if windcheck and windcheck["provenance"]["tacks_sha256"] != before.get("tacks_sha256"):
        raise ValueError("wind check was built from a different tack analysis")
    payload = build_payload(load_observations(a.inventory, a.source_dir), cohorts, graph, a.boat, tacks, straightline,
                            laylines, topcone, turncost, start, courseside, places, shifts, timesplit, windcheck,
                            heldspeed, roundings, gybes, gatechoice, habits)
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
