"""T28: laylines to the windward mark, and how often and how long each boat overstood.

A boat has overstood when, still on one tack, it is past the line from which the
other tack would have reached the mark. The line uses the courses the fleet was
sailing at that time, so it is an estimate with a stated spread, not a drawn line.
"""
import argparse
from collections import defaultdict
import json
from math import cos, isfinite, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, build_paths, cross, digest, norm, sub
from .gate import read_config as read_gate_config
from .lengths import BL
from .legs import StaticMark, full_course, sailed, write_private
from .storage_benchmark import load_observations
from .tacks import fleet_shift, read_config as read_tacks_config
from .tacks import sailing, split_tacks, weighted_median

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "laylines-defaults.json"
SCHEMA = "laylines-1"
METHOD = "fleet-course-layline-2"
OTHER = {"port": "starboard", "starboard": "port"}
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "laylines-config-1":
        raise ValueError("invalid laylines configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("layline thresholds must be positive numbers")
    return cfg, digest(path or DEFAULTS)


def unit(deg):
    return sin(radians(deg)), cos(radians(deg))


def past_layline(to_mark, course, other):
    """(metres sailed past the layline, metres left on the other tack if it had been on it).

    `to_mark` is split into some distance along each of the two courses. A negative
    amount along the present course means the boat should already have tacked.
    """
    a, b = unit(course), unit(other)
    area = cross(a, b)
    return -cross(to_mark, b) / area, cross(a, to_mark) / area


class FleetCourses:
    """Port and starboard course at a time, as offsets from the leg axis."""
    def __init__(self, points, step_us):
        self.points, self.step = points, step_us

    def at(self, t, side):
        key = f"{side}_offset_deg"
        for a, b in zip(self.points, self.points[1:]):
            if a["utc_us"] <= t <= b["utc_us"]:
                if b["utc_us"] - a["utc_us"] > self.step:
                    return None
                f = (t - a["utc_us"]) / (b["utc_us"] - a["utc_us"])
                return a[key] + f * (b[key] - a[key])
        return None


def own_and_spread(tacks_by_boat, fleet, cfg, tacks_cfg):
    """Each boat's usual offset from the fleet's course, and how far whole tacks stray from it."""
    residual = defaultdict(list)
    for sail, tacks in tacks_by_boat.items():
        for number, side, parts in tacks:
            pairs = [(p[3] - f, p[1] - p[0]) for p in parts
                     if (f := fleet.at((p[0] + p[1]) // 2, side)) is not None]
            seconds = sum(w for _, w in pairs) / SEC
            if pairs:
                residual[sail, side].append((seconds, weighted_median(pairs)))
    own, stray = {}, {"port": [], "starboard": []}
    for (sail, side), rows in residual.items():
        if sum(s for s, _ in rows) >= tacks_cfg["own_course_minimum_s"]:
            own[sail, side] = weighted_median([(v, s) for s, v in rows])
        long = [r for r in rows if r[0] >= cfg["minimum_tack_residual_s"]]
        for r in long:
            # Judge a tack only from the boat's other tacks, or its own error would look too small.
            rest = [(v, s) for s, v in rows if (s, v) != r]
            stray[side].append(r[1] - (weighted_median(rest) if rest else 0.0))
    spread = {side: max(cfg["minimum_layline_spread_deg"], 1.4826 * median(abs(v - median(x)) for v in x))
              if len(x) >= tacks_cfg["shift_minimum_boats_per_side"] else None for side, x in stray.items()}
    return own, spread


def judge_tack(path, mark, tack, final, axis, fleet, own, spread, supported, cfg):
    """One tack against the other tack's layline. Times are only those GPS supports."""
    side = tack[0][2]
    other = OTHER[side]
    out = dict(side=side, start_us=tack[0][0], end_us=tack[-1][1], final=final, status="unknown", reason=None,
               overstood_s=None, clear_s=None, past_m=None, sailed_past_m=None, extra_m=None, layline_us=None, cause=None)
    if spread[side] is None or spread[other] is None:
        return dict(out, reason="too few long tacks to know how steady the fleet's courses were")
    # A course further from the wind on the other tack moves the layline out.
    wider = -spread[other] if other == "starboard" else spread[other]

    def courses(t, extra=0.0):
        now, then = fleet.at(t, side), fleet.at(t, other)
        if now is None or then is None:
            return None
        return (axis + now + own.get(side, 0.0), axis + then + own.get(other, 0.0) + extra)

    def look(t, extra=0.0):
        p, m, c = path.at(t), mark.at(t), courses(t, extra)
        return None if None in (p, m, c) else past_layline(sub(m[0], p[0]), *c)

    times = sorted({t for p in tack for t in p[:2]})
    seen = [(t, look(t), look(t, wider)) for t in times]
    known = [x for x in seen if x[1]]
    if not known or known[-1][0] != times[-1]:
        return dict(out, reason="too few boats were on both tacks to place the layline here")
    if final:
        # The last tack should reach the mark. Room to spare that only appears later points to a shift.
        far = [t for t, *_ in known if norm(sub(mark.at(t)[0], path.at(t)[0])) >= cfg["shift_minimum_distance_m"]]
        shifted = supported and len(far) > 1 and shift_gave_room(path, mark, far[0], far[-1], courses)
        return dict(out, status="last_tack", cause="shift_after_tack" if shifted else None)
    # Only the unbroken stretch that ends with the tack counts as overstanding it.
    start = clear = None
    for t, middle, outer in reversed(seen):
        if middle is None or middle[0] <= 0:
            break
        if outer[0] > 0 and clear == start:
            clear = t
        start = t
    if start is None:
        return dict(out, status="inside", overstood_s=0.0, clear_s=0.0, past_m=0.0, sailed_past_m=0.0, extra_m=0.0)
    end = times[-1]
    to_mark = sub(mark.at(end)[0], path.at(end)[0])
    direct, (past, left), outer = norm(to_mark), known[-1][1], known[-1][2]
    if left < 0:
        return dict(out, reason="the boat was already above the mark")
    seconds = (end - start) / SEC
    # The same place, judged with the courses the fleet sailed when this tack began.
    began = past_layline(to_mark, *courses(known[0][0]))[0]
    # The courses can swing while the boat is past the line, which moves the line back over water sailed before it.
    # Going out and coming back costs at most twice what was sailed past the line, so nothing more is charged.
    beyond = sailed(path, start, end)[0] if end > start else 0.0
    extra = min(past + direct - left, 2 * beyond)
    # What counts is the loss, not how far past the line the boat went.
    status = ("possible" if outer[0] <= 0 else "short" if extra < cfg["short_overstand_lengths"] * BL else "overstood")
    return dict(out, status=status, layline_us=start, overstood_s=seconds,
                clear_s=(end - clear) / SEC if clear is not None else 0.0, past_m=past, sailed_past_m=beyond,
                extra_m=extra, distance_to_mark_m=direct,
                ordinals=[path.at(start)[1][0], path.at(end)[1][-1]],
                cause=None if not supported else "shift" if began <= 0 else "sailed_past")


def shift_gave_room(path, mark, a, b, courses):
    """On the last tack: is the boat above its line at `b` only because courses changed since `a`?"""
    to_mark = sub(mark.at(b)[0], path.at(b)[0])
    spare = lambda c: past_layline(to_mark, c[1], c[0])[0]
    return spare(courses(b)) > 0 >= spare(courses(a))


def summary(tacks):
    count = lambda *s: sum(t["status"] in s for t in tacks)
    counted = [t for t in tacks if t["status"] == "overstood"]
    return dict(judged=count("overstood", "short", "possible", "inside"), overstood=len(counted), short=count("short"),
                possible=count("possible"), unknown=count("unknown"),
                overstood_s=sum(t["overstood_s"] for t in counted), extra_m=sum(t["extra_m"] for t in counted),
                extra_s=None)


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    controls = {n["index"]: n for n in event_graph["nodes"] if n["type"] == "control_point"}
    legs, rows = [], []
    for leg in sorted(refs):
        if refs[leg]["turn_label"] != "tack" or len(controls[leg]["marks"]) != 1:
            continue
        name, axis, tacks_by_boat, fair = controls[leg]["marks"][0], refs[leg]["axis_deg"], {}, []
        for boat, _, parts, clear in work[leg]:
            tacks = split_tacks(parts, tacks_cfg)
            # A boat's last tack is steered for the mark, so it says nothing about the fleet's free course.
            free = [[p for p in t if p[:2] in clear] for t in tacks[:-1]]
            tacks_by_boat[boat["sail"]] = [(n, t[0][2], t) for n, t in enumerate(free) if t]
            fair.append([p for t in free for p in t])
        # Whether the wind clearly shifted is T21's call, on all clear sailing, so the two analyses agree.
        shift = fleet_shift([[p for p in parts if p[:2] in clear] for _, _, parts, clear in work[leg]],
                            refs[leg], tacks_cfg)
        courses = fleet_shift(fair, refs[leg], tacks_cfg)["points"]
        fleet = FleetCourses(courses, tacks_cfg["shift_step_s"] * SEC)
        own, spread = own_and_spread(tacks_by_boat, fleet, cfg, tacks_cfg)
        supported = shift["status"] == "supported"
        legs.append(dict(leg=leg, mark=name, axis_deg=axis, spread_deg=spread, shift_status=shift["status"],
                         shift_reason=shift["reason"], courses=courses))
        for boat, node, parts, clear in work[leg]:
            sail, found = boat["sail"], split_tacks(parts, tacks_cfg)
            mine = {side: own[sail, side] for side in OTHER if (sail, side) in own}
            judged = [dict(tack=n, **judge_tack(boats[sail], marks[name], t, n == len(found), axis, fleet, mine,
                                                spread, supported, cfg)) for n, t in enumerate(found, 1)]
            total = summary(judged)
            free = [p for _, _, t in tacks_by_boat[sail] for p in t]
            if free:
                speed = sum(p[4] for p in free) / (sum(p[1] - p[0] for p in free) / SEC)
                total["extra_s"] = total["extra_m"] / speed if speed else None
            rows.append(dict(sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"], own_offset_deg=mine,
                             tacks=judged, **total))
    typical = []
    for entry in legs:
        for name in COHORTS:
            names = {m["tracker_sail"] for m in cohorts[name]}
            seen = [r for r in rows if r["leg"] == entry["leg"] and r["sail"] in names and r["judged"]]
            typical.append(dict(leg=entry["leg"], cohort=name, boats=sorted(r["sail"] for r in seen),
                                boats_overstood=sum(r["overstood"] > 0 for r in seen),
                                **{k: median(r[k] for r in seen) if seen else None
                                   for k in ("overstood", "overstood_s", "extra_m")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Laylines come from the courses other boats sailed at that time and this boat's own habit, not "
                    "from a wind instrument.",
                    "An overstand is counted only when the boat was past the line even with the other tack pointing "
                    "lower by the fleet's usual spread. Smaller ones are kept as possible.",
                    "Extra metres assume the other tack would have been sailed at the fleet's course to the mark. "
                    "Speed gained by easing off is not taken away.",
                    "Sailing on for clear air, room at the mark or another boat looks the same as overstanding."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                legs=legs, typical=typical, boat_legs=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("event_graph", help="output of coach.legs")
    p.add_argument("maneuvers", help="output of coach.maneuvers for the same event graph")
    p.add_argument("cohorts", help="output of coach.cohorts for the same inventory")
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json", help="original course bytes, checked if the race is in config/races.json")
    p.add_argument("output")
    p.add_argument("--config")
    p.add_argument("--tacks-config")
    p.add_argument("--gate-config")
    a = p.parse_args()
    cfg, cfg_hash = read_config(a.config)
    tacks_cfg, tacks_hash = read_tacks_config(a.tacks_config)
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    event_graph, maneuvers, cohorts = (json.loads(Path(f).read_text(encoding="utf-8"))
                                       for f in (a.event_graph, a.maneuvers, a.cohorts))
    made, inventory = maneuvers["provenance"], digest(a.inventory)
    if ((made["event_graph_sha256"], made["inventory_sha256"], made["gate_config_sha256"]) !=
            (digest(a.event_graph), inventory, gate_hash)):
        raise ValueError("maneuvers were built from different inputs")
    if cohorts["provenance"]["inventory_sha256"] != inventory:
        raise ValueError("cohorts were built from a different inventory")
    course, _ = full_course(Path(a.course_json).read_bytes())
    boats, paths = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    marks = {n: StaticMark(x) if n in static else x for n, x in paths.items()}
    result = analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg)
    result["provenance"] = dict(event_graph_sha256=digest(a.event_graph), maneuvers_sha256=digest(a.maneuvers),
                                cohorts_sha256=digest(a.cohorts), inventory_sha256=inventory, config_sha256=cfg_hash,
                                tacks_config_sha256=tacks_hash, gate_config_sha256=gate_hash)
    write_private(a.output, result)


if __name__ == "__main__":
    main()
