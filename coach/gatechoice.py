"""Which mark of each leeward gate a boat rounded, whether one was further upwind, and how each choice did.

Left and right are given twice, because they swap: looking downwind, as the crew
arrives, and looking upwind, as it leaves.
"""
import json
from math import atan2, cos, degrees, isfinite, radians, sin
from pathlib import Path
import random
from statistics import median

from .courseside import leftover
from .gate import SEC, cross, digest, dot, norm, partition, sub
from .maneuvers import USABLE, wrap
from .places import passages
from .race_inputs import run
from .tacks import fleet_shift, sailing, side_of

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "gatechoice-defaults.json"
SCHEMA = "gatechoice-1"
METHOD = "gate-line-return-1"
COHORTS = ("race", "overall")
SIDES = ("left", "right")                      # looking downwind
OTHER = {"left": "right", "right": "left"}


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "gatechoice-config-1":
        raise ValueError("invalid gate-choice configuration schema")
    positive = lambda v: type(v) in (int, float) and isfinite(v) and v > 0
    levels = cfg["levels_m"]
    if not isinstance(levels, list) or not levels or not all(map(positive, levels)) or sorted(set(levels)) != levels:
        raise ValueError("gate-choice levels must be increasing positive numbers")
    if not all(positive(v) for k, v in cfg.items() if k not in ("schema_version", "levels_m")):
        raise ValueError("gate-choice thresholds must be positive numbers")
    if (cfg["primary_level_m"] not in levels or cfg["clear_probability"] > 1 or cfg["wind_error_deg"] >= 90
            or type(cfg["permutations"]) is not int):
        raise ValueError("gate-choice threshold out of range")
    return cfg, digest(path or DEFAULTS)


def unit(deg):
    return sin(radians(deg)), cos(radians(deg))


def on_gate(path, left, right, t):
    """(metres along the gate from its left mark, metres downwind of the gate line, gate length)."""
    seen = [p.at(t) for p in (path, left, right)]
    if None in seen:
        return None
    here, a, b = (p[0] for p in seen)
    line = sub(b, a)
    if not norm(line):
        return None
    return dot(sub(here, a), line) / norm(line), cross(line, sub(here, a)) / norm(line), norm(line)


def turned(path, a, b):
    """Net change of course over [a, b], or None if GPS is missing. Clockwise is positive."""
    knots = [a, *path.knots(a, b), b]
    if not all(path.covers(x, y) for x, y in zip(knots, knots[1:])):
        return None
    moves = [sub(path.at(y)[0], path.at(x)[0]) for x, y in zip(knots, knots[1:]) if y - x >= SEC]
    course = [degrees(atan2(*m)) for m in moves if norm(m)]
    return sum(wrap(y - x) for x, y in zip(course, course[1:]))


def rounding(path, left, right, event, cfg):
    """The mark a boat went round, from where it came back past the line of the gate.

    A boat that comes back outside a mark has gone round it. The way it turned is a
    separate check: left round the left-hand mark, right round the right-hand one.
    """
    out = dict(status="unknown", side=None, reason=None, basis=None, return_us=None, clearance_m=None, turn_deg=None)
    t0 = event["utc_us"]
    end = t0 + round(cfg["rounding_window_s"] * SEC)
    close = event.get("basis") == "close_mark_approach"
    back = None
    if not close:
        knots = partition([path, left, right], t0, end)
        for x, y in zip(knots, knots[1:]):
            p, q = on_gate(path, left, right, x), on_gate(path, left, right, y)
            if not p or not q or not all(k.covers(x, y) for k in (path, left, right)):
                return dict(out, reason="GPS is missing during the rounding")
            if p[1] > 0 >= q[1]:
                f = p[1] / (p[1] - q[1])
                back = round(x + f * (y - x)), p[0] + f * (q[0] - p[0]), p[2] + f * (q[2] - p[2])
                break
        if back is None:
            return dict(out, reason="the boat did not come back upwind past the gate in time")
        t, along, length = back
        # A tight rounding can show a metre or two inside the mark, so allow for GPS error.
        if cfg["mark_tolerance_m"] < along < length - cfg["mark_tolerance_m"]:
            return dict(out, reason="the boat came back between the marks, so the mark it rounded is not clear")
        side, clearance = "left" if along < length / 2 else "right", max(-along, along - length)
        basis = "returned_outside_mark" if clearance >= 0 else "returned_at_mark"
    else:                                      # GPS never shows it reaching the line, but it passed close to one mark
        apart = {s: norm(sub(path.at(t0)[0], m.at(t0)[0])) for s, m in (("left", left), ("right", right))
                 if path.at(t0) and m.at(t0)}
        if len(apart) < 2:
            return dict(out, reason="GPS is missing during the rounding")
        side = min(apart, key=apart.get)
        t, clearance, basis = t0, apart[side], "passed_close_to_mark"
    turn = turned(path, t0 - 15 * SEC, t + 15 * SEC)
    out.update(return_us=t, clearance_m=clearance, turn_deg=turn)
    if turn is None:
        return dict(out, reason="GPS is missing during the rounding")
    if (-turn if side == "left" else turn) < cfg["minimum_turn_deg"]:
        return dict(out, reason="where the boat went and the way it turned do not agree on the mark")
    return dict(out, status="measured", side=side, basis=basis)


def winds(leg, refs, shifts, first, last):
    """Every estimate of where the wind came from while boats were at the gate."""
    out = [dict(source="run", degrees=(refs[leg]["axis_deg"] + 180) % 360)]
    after = refs.get(leg + 1)
    if after and after["turn_label"] == "tack":
        out.append(dict(source="next_beat", degrees=after["axis_deg"] % 360))
        shift = shifts[leg + 1]
        near = [p["axis_offset_deg"] for p in shift["points"] if first <= p["utc_us"] <= last]
        if shift["status"] == "supported" and near:
            out.append(dict(source="next_beat_at_the_gate", degrees=(after["axis_deg"] + median(near)) % 360))
    return out


def upwind_mark(gate, found, leg, refs, cfg):
    """Which mark was further upwind, and whether that survives an error in the wind estimate.

    `gate` is the vector from the left to the right mark, looking downwind.
    """
    # The marks are level when the wind blows square across the line between them.
    level = (degrees(atan2(*gate)) + 90) % 360
    lead = [dict(w, left_ahead_m=norm(gate) * sin(radians(wrap(w["degrees"] - level))),
                 margin_deg=wrap(w["degrees"] - level)) for w in found]
    out = dict(status="not_clear", side=None, level_wind_deg=level, estimates=lead, metres=None, worth_s=None,
               reason="the marks were level within the error of the wind estimate")
    margins = [x["margin_deg"] for x in lead]
    if min(map(abs, margins)) <= cfg["wind_error_deg"] or min(margins) < 0 < max(margins):
        return out
    metres = median(abs(x["left_ahead_m"]) for x in lead)
    out.update(status="likely", side="left" if margins[0] > 0 else "right", metres=metres, reason=None)
    if leg + 1 in refs and refs[leg + 1]["turn_label"] == "tack":
        # The nearer mark shortens the run and then the beat, each at the fleet's usual progress.
        out["worth_s"] = sum(metres / (r["median_speed_mps"] * cos(radians(abs(wrap(r["modes_deg"][1] - r["modes_deg"][0])) / 2)))
                             for r in (refs[leg], refs[leg + 1]))
    return out


def approach(path, left, right, begin, t0, wind, axis, cfg):
    """When, where and on which gybe a boat came within `approach_m` of the gate, measured downwind."""
    up, out = unit(wind), dict(approach_us=None, approach_right_m=None, approach_gybe=None)
    def place(t):
        p, a, b = path.at(t), left.at(t), right.at(t)
        if None in (p, a, b):
            return None
        d = sub(p[0], ((a[0][0] + b[0][0]) / 2, (a[0][1] + b[0][1]) / 2))
        return dot(d, up), -cross((-up[0], -up[1]), d)
    knots = partition([path, left, right], begin, t0)
    for x, y in reversed(list(zip(knots, knots[1:]))):
        p, q = place(x), place(y)
        if not p or not q or not path.covers(x, y):
            return out
        if p[0] >= cfg["approach_m"] > q[0]:
            f = (p[0] - cfg["approach_m"]) / (p[0] - q[0])
            offset = wrap(degrees(atan2(*sub(path.at(y)[0], path.at(x)[0]))) - axis)
            return dict(approach_us=round(x + f * (y - x)), approach_right_m=p[1] + f * (q[1] - p[1]),
                        approach_gybe=side_of(offset, "gybe"))
    return out


def climb(path, left, right, start, end, wind, levels):
    """First time the boat is each distance upwind of the gate; None where GPS is missing or it never got there."""
    a, b = left.at(start), right.at(start)
    if None in (a, b):
        return [None] * len(levels)
    up, mid = unit(wind), ((a[0][0] + b[0][0]) / 2, (a[0][1] + b[0][1]) / 2)
    return passages(path, start, end, lambda p: dot(sub(p, mid), up), levels)


def match(rows, cfg):
    """Boats that took the other mark after arriving close in time and place on the same gybe."""
    def near(a, b):
        dt, dx = abs(a["approach_us"] - b["approach_us"]) / SEC, abs(a["approach_right_m"] - b["approach_right_m"])
        if a["approach_gybe"] != b["approach_gybe"] or dt > cfg["match_time_s"] or dx > cfg["match_place_m"]:
            return None
        return dt / cfg["match_time_s"] + dx / cfg["match_place_m"]
    seen = [r for r in rows if r["status"] == "measured" and r["approach_us"] is not None]
    options = sorted((d, a["sail"], b["sail"]) for a in seen if a["side"] == "left" for b in seen
                     if b["side"] == "right" and (d := near(a, b)) is not None)
    used, pairs = set(), []
    for _, a, b in options:                    # closest first, each boat once
        if a not in used and b not in used:
            used |= {a, b}
            pairs.append((a, b))
    return pairs, options


def compare(pairs, value, standing, cfg):
    """Seconds the right-hand mark took beyond the left-hand one, over matched pairs.

    `value` is allowed for regatta standing first. Swapping the two boats of a pair
    at random says how often a difference this large turns up by chance.
    """
    known = sorted(s for s in value if value[s] is not None and s in standing)
    pairs = [(a, b) for a, b in pairs if a in known and b in known]
    out = dict(status="unknown", better=None, pairs=len(pairs), right_minus_left_s=None, unadjusted_s=None, chance=None)
    if len(pairs) < cfg["minimum_pairs"]:
        return dict(out, reason="too few boats took different marks after arriving together")
    fair = dict(zip(known, leftover([value[s] for s in known], [standing[s] for s in known])))
    gaps = [fair[b] - fair[a] for a, b in pairs]
    mean, rng, hits = sum(gaps) / len(gaps), random.Random(1), 0
    for _ in range(cfg["permutations"]):
        hits += abs(sum(g * rng.choice((-1, 1)) for g in gaps)) / len(gaps) >= abs(mean) - 1e-9
    chance = (hits + 1) / (cfg["permutations"] + 1)
    out.update(right_minus_left_s=mean, unadjusted_s=sum(value[b] - value[a] for a, b in pairs) / len(pairs), chance=chance)
    if chance > cfg["clear_probability"]:
        return dict(out, status="not_clear", reason="the difference between the marks could easily be chance")
    return dict(out, status="clear", better="left" if mean > 0 else "right", reason=None)


def verdict(tests, cfg):
    """Clear only if every wind estimate gives the same answer at the main level."""
    main = [t for t in tests if t["level_m"] == cfg["primary_level_m"]]
    unknown = next((t for t in main if t["status"] == "unknown"), None)
    if unknown or not main:
        return dict(status="unknown", better=None, reason=unknown["reason"] if unknown else "no wind estimate")
    if all(t["status"] == "clear" for t in main) and len({t["better"] for t in main}) == 1:
        return dict(status="clear", better=main[0]["better"], reason=None)
    return dict(status="not_clear", better=None, reason="no difference that holds for every wind estimate")


def first_tack(parts, start):
    """Side of the beat's first tack after `start`, and when the boat first sailed the other one."""
    sides = [p for p in parts if p[1] > start and p[2] in ("port", "starboard")]
    change = next((p[0] for p in sides if p[2] != sides[0][2]), None) if sides else None
    return (sides[0][2] if sides else None), change


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    standing = {m["tracker_sail"]: m["overall_rank"] for m in cohorts["results"] if m["overall_rank"] is not None}
    shifts = {k: fleet_shift([[p for p in parts if p[:2] in clear] for _, _, parts, clear in work[k]], refs[k], tacks_cfg)
              for k in refs}
    pieces = {(boat["sail"], leg): parts for leg in work for boat, _, parts, _ in work[leg]}
    gates, rows, typical = [], [], []
    for leg in sorted(refs):
        if refs[leg]["turn_label"] != "gybe":
            continue
        names = controls[leg]["marks"]
        info = dict(leg=leg, control=leg, name=controls[leg]["name"], marks=None, status="unknown", reason=None)
        gates.append(info)
        if len(names) != 2:
            info.update(status="no_choice", reason="the course has one mark here, not a gate")
            continue
        if leg == max(controls):
            info.update(status="no_choice", reason="this is the finish line, not a gate")
            continue
        events = {n["sail"]: e for n in nodes.values() if n["type"] == "boat"
                  and (e := nodes.get(f"{n['id']}/event/{leg}")) and e["utc_us"] is not None
                  and e.get("status") in USABLE}
        ends = [marks[m] for m in names]
        spots = [(p[0], q[0]) for e in events.values() if (p := ends[0].at(e["utc_us"])) and (q := ends[1].at(e["utc_us"]))]
        if not spots:
            info["reason"] = "no position for both gate marks while boats were there"
            continue
        gate = tuple(median(q[i] - p[i] for p, q in spots) for i in (0, 1))
        if norm(gate) < cfg["minimum_gate_m"]:
            info["reason"] = "the two marks are too close together in the data to tell apart"
            continue
        down = unit(refs[leg]["axis_deg"])
        if cross(down, gate) > 0:              # the second mark is on the left looking downwind
            names, ends, gate = names[::-1], ends[::-1], (-gate[0], -gate[1])
        left, right = ends
        times = sorted(e["utc_us"] for e in events.values())
        found = winds(leg, refs, shifts, times[0], times[-1])
        wind = found[-1]["degrees"]            # the estimate closest to the time at the gate
        info.update(status="measured", length_m=norm(gate), wind=found, wind_used_deg=wind,
                    marks=[dict(name=n, looking_downwind=s, looking_upwind=OTHER[s]) for n, s in zip(names, SIDES)],
                    upwind=upwind_mark(gate, found, leg, refs, cfg))
        here = []
        for n in sorted((n for n in nodes.values() if n["type"] == "boat" and n["sail"] in events), key=lambda n: n["sail"]):
            sail, e = n["sail"], events[n["sail"]]
            path, t0 = boats[sail], e["utc_us"]
            before, after = (nodes.get(f"{n['id']}/event/{k}") or {} for k in (leg - 1, leg + 1))
            row = dict(sail=sail, source_id=n["source_id"], leg=leg, leg_id=f"{n['id']}/leg/{leg}", crossed_us=t0,
                       **rounding(path, left, right, e, cfg))
            row["mark"] = names[SIDES.index(row["side"])] if row["side"] else None
            row.update(approach(path, left, right, before.get("utc_us") or t0 - 300 * SEC, t0, wind,
                                refs[leg]["axis_deg"], cfg))
            row.update(tack_after=None, tacked_in_rounding=None, early_tack_s=None, next_mark_s=None, levels=[])
            end = after.get("utc_us")
            if row["status"] == "measured" and (sail, leg + 1) in pieces and refs[leg + 1]["turn_label"] == "tack":
                side, change = first_tack(pieces[sail, leg + 1], row["return_us"])
                wait = None if change is None else (change - row["return_us"]) / SEC
                # Turning left round the left-hand mark brings a boat out on port, and the other way on starboard.
                row.update(tack_after=side, tacked_in_rounding=side != {"left": "port", "right": "starboard"}[row["side"]]
                           if side else None, early_tack_s=wait if wait is not None and wait <= cfg["early_tack_s"] else None)
            if row["status"] == "measured" and row["approach_us"] is not None and end:
                row["next_mark_s"] = (end - row["approach_us"]) / SEC
                for w in found:
                    got = climb(path, left, right, row["return_us"], end, w["degrees"], cfg["levels_m"])
                    row["levels"] += [dict(wind=w["source"], level_m=m, seconds=None if t is None else
                                           (t - row["approach_us"]) / SEC) for m, t in zip(cfg["levels_m"], got)]
            here.append(row)
        pairs, options = match(here, cfg)
        for r in here:
            r["matched"] = sorted((b if a == r["sail"] else a) for _, a, b in options if r["sail"] in (a, b))
        rows += here
        at = lambda source, m: {r["sail"]: next((x["seconds"] for x in r["levels"] if (x["wind"], x["level_m"]) == (source, m)),
                                                None) for r in here}
        tests = [dict(wind=w["source"], level_m=m, **compare(pairs, at(w["source"], m), standing, cfg))
                 for w in found for m in cfg["levels_m"]]
        ranked = [abs(standing[a] - standing[b]) for a, b in pairs if a in standing and b in standing]
        info.update(rounded={s: sum(r["side"] == s for r in here) for s in SIDES},
                    unknown=sorted(r["sail"] for r in here if r["status"] != "measured"),
                    pairs=[list(p) for p in pairs], pair_rank_gap=median(ranked) if ranked else None,
                    tests=tests, next_mark=compare(pairs, {r["sail"]: r["next_mark_s"] for r in here}, standing, cfg),
                    outcome=verdict(tests, cfg))
        for name in ("fleet", *COHORTS):
            who = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
            for s in SIDES:
                seen = [r for r in here if r["side"] == s and (who is None or r["sail"] in who)]
                reached = [v for r in seen if (v := next((x["seconds"] for x in r["levels"] if (x["wind"], x["level_m"]) ==
                           (found[-1]["source"], cfg["primary_level_m"])), None)) is not None]
                typical.append(dict(leg=leg, group=name, side=s, boats=sorted(r["sail"] for r in seen),
                                    tacked_in_rounding=sum(r["tacked_in_rounding"] is True for r in seen),
                                    early_tacks=sum(r["early_tack_s"] is not None for r in seen),
                                    seconds_to_level=median(reached) if len(reached) >= cfg["minimum_group"] else None))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Left and right are looking downwind, as the boats arrive. Looking upwind they swap.",
                    "Which mark was further upwind depends on a wind direction estimated from the fleet's courses, "
                    "not measured. Tide at the gate is not known.",
                    "Boats are compared with ones that arrived close in time and place, but traffic, room at the mark "
                    "and boat handling also differ.",
                    "Climbing upwind is measured straight up the estimated wind, so an error in that direction favours "
                    "one side. A result is called clear only if every wind estimate agrees.",
                    "GPS cannot show why a boat chose a mark."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                gates=gates, typical=typical, boat_legs=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
