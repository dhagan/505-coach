"""Private page for reviewing T10b maneuvers by hand; it records verdicts, never supplies them."""
import argparse
from datetime import datetime
import json
from math import atan2, degrees
import os
from pathlib import Path

from .course_context import SOURCE_BLOB, SOURCE_COMMIT, SOURCE_PATH, SOURCE_REPO
from .gate import SEC, build_paths, digest, norm, sub
from .gate import read_config as read_gate_config
from .legs import full_course, iso
from .maneuvers import PHASES, SCHEMA, mean_course, wrap
from .storage_benchmark import load_observations, micros

PAGE = Path(__file__).resolve().parent / "web" / "maneuver-review.html"
MARGIN_S = 30


def choose(maneuvers, sail, per_reason):
    """Every record of the subject, then the first few of each doubtful kind elsewhere."""
    picked = [(m, "subject") for m in maneuvers if m["sail"] == sail]
    if not picked:
        raise ValueError("no maneuvers for this boat")
    seen, boats = {}, set()
    for m in maneuvers:
        key = (m["type"], m["reason"])
        if m["sail"] == sail or not m["reason"] or (key, m["sail"]) in boats or seen.get(key, 0) >= per_reason:
            continue
        seen[key] = seen.get(key, 0) + 1
        boats.add((key, m["sail"]))
        picked.append((m, "sample"))
    return picked


def window(path, a, b, marks):
    """Fixes, edges and marks around [a, b], in metres from the first fix shown."""
    keep = [r for r in path.rows if a - MARGIN_S * SEC <= r[0] <= b + MARGIN_S * SEC]
    if len(keep) < 2:
        raise ValueError("no track in review window")
    zero, t0 = keep[0][1], keep[0][0]
    fixes = [dict(t=(r[0] - t0) / SEC, x=r[1][0] - zero[0], y=r[1][1] - zero[1], ordinal=r[2]) for r in keep]
    edges, last = [], None
    for p, q in zip(keep, keep[1:]):
        if not path.covers(p[0], q[0]):
            edges.append(None)
            continue
        d = sub(q[1], p[1])
        course = degrees(atan2(d[0], d[1])) % 360
        last = course if last is None else last + wrap(course - last)
        edges.append(dict(course=last, speed=norm(d) / ((q[0] - p[0]) / SEC)))
    near = []
    for name, m in marks:
        # A static mark has one observation, held for the race as in coach.legs.
        at = (m.rows[0][1],) if len(m.rows) == 1 else m.at((a + b) / 2)
        if at:
            near.append(dict(name=name, x=at[0][0] - zero[0], y=at[0][1] - zero[1]))
    return dict(start=iso(t0), t0_us=t0, fixes=fixes, edges=edges, marks=near)


def upwind_estimate(references):
    """Middle of the fleet's tacking courses, for turning the map; not a measured wind."""
    beats = [(r["axis_deg"], 1) for r in references if r["turn_label"] == "tack"]
    return mean_course(beats) if beats else None


def build_payload(result, boats, marks, controls, sail, per_reason=2, extra=()):
    if result["schema_version"] != SCHEMA:
        raise ValueError("unexpected maneuver schema")
    refs = {r["leg"]: r for r in result["leg_references"]}
    items = []
    for m, group in choose(result["maneuvers"], sail, per_reason):
        path = boats[m["sail"]]
        if path.source_id != m["source_id"]:
            raise ValueError("maneuver was built from a different track")
        names = [n for c in m["controls"] for n in controls[c]["marks"]]
        item = dict(id=m["id"], group=group, sail=m["sail"], type=m["type"], reason=m["reason"],
                    leg=m["leg"], controls=[controls[c]["name"] for c in m["controls"]],
                    contains=[p["contains"] for p in m.get("components", [])], phases=None,
                    before=m.get("course_before_deg"), change=m.get("course_change_deg"),
                    sides=refs[m["leg"]]["modes_deg"],
                    **window(path, m["start_us"], m["end_us"], [(n, marks[n]) for n in names]))
        if m["phases"]:
            item["phases"] = [dict(name=k, seconds=m["phases"][k]["seconds"],
                                   mean=m["phases"][k]["mean_speed_mps"], low=m["phases"][k]["minimum_speed_mps"],
                                   first=m["phases"][k]["ordinals"][0], last=m["phases"][k]["ordinals"][-1],
                                   a=(m["phases"][k]["start_us"] - item["t0_us"]) / SEC,
                                   b=(m["phases"][k]["end_us"] - item["t0_us"]) / SEC) for k in PHASES]
            item["ended_by"] = m["phases"]["recovery"]["ended_by"]
        items.append(item)
    for boat, t in extra:
        if boat not in boats:
            raise ValueError("unknown boat for an extra window")
        items.append(dict(id=f"{boat}@{iso(t)}", group="not detected", sail=boat, type="nothing_detected",
                          reason="side change found by a separate count, not by the detector", leg=None,
                          controls=[], contains=[], phases=None, before=None, change=None, sides=None,
                          **window(boats[boat], t, t, [])))
    return dict(schema_version="maneuver-review-1", race=result["race"], subject=sail,
                config=result["config"], upwind_deg=upwind_estimate(result["leg_references"]), items=items)


def render(payload):
    data = json.dumps(payload, allow_nan=False, separators=(",", ":"))
    for c in "<>&":
        data = data.replace(c, f"\\u{ord(c):04x}")
    return PAGE.read_text(encoding="utf-8").replace("/*REVIEW_DATA*/", data, 1)


def extra_window(text, day):
    boat, _, clock = text.partition("@")
    return boat, micros(datetime.fromisoformat(f"{day}T{clock}+00:00"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("maneuvers", help="output of coach.maneuvers")
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json")
    p.add_argument("output", help="private HTML path, outside docs/")
    p.add_argument("--sail", default="USA 9252")
    p.add_argument("--per-reason", type=int, default=2, help="sampled records per doubtful kind")
    p.add_argument("--at", action="append", default=[], metavar="SAIL@HH:MM:SS", help="extra UTC moment to show")
    p.add_argument("--gate-config")
    a = p.parse_args()
    out = Path(a.output).resolve()
    if "docs" in out.parts or not out.parent.is_dir():
        raise ValueError("private output required")
    result = json.loads(Path(a.maneuvers).read_text())
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    made = result["provenance"]
    if (made["inventory_sha256"], made["gate_config_sha256"]) != (digest(a.inventory), gate_hash):
        raise ValueError("maneuvers were built from a different inventory or gate configuration")
    course, controls = full_course(Path(a.course_json).read_bytes(), repo=SOURCE_REPO, commit=SOURCE_COMMIT,
                                   path=SOURCE_PATH, expected_blob=SOURCE_BLOB)
    boats, marks = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    day = result["maneuvers"][0]["utc"][:10]
    payload = build_payload(result, boats, marks, controls, a.sail, a.per_reason,
                            [extra_window(x, day) for x in a.at])
    payload["maneuvers_sha256"] = digest(a.maneuvers)
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(render(payload))
    print(f"{len(payload['items'])} items to review")


if __name__ == "__main__":
    main()
