"""T21/T27: time and distance on port and starboard, and estimated headers and lifts.

The side comes from which of the fleet's two courses a boat is on. A header or
lift is claimed only on a beat where port and starboard boats swung the same way
at the same time; otherwise it stays unknown, with the reason.
"""
import argparse
from bisect import bisect_right
from collections import defaultdict
import json
from math import atan2, degrees, isfinite, sqrt
from pathlib import Path
from statistics import median

from .gate import SEC, build_paths, digest, norm, sub
from .gate import read_config as read_gate_config
from .legs import full_course, write_private
from .maneuvers import SCHEMA as MANEUVER_SCHEMA
from .maneuvers import boat_legs, limit_scale, wrap
from .storage_benchmark import load_observations

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "tacks-defaults.json"
SCHEMA = "tack-analysis-1"
METHOD = "fleet-two-sided-shift-2"
PARTS = ("port", "starboard", "maneuver", "unknown")
STATES = ("header", "lift", "average", "unknown")


def read_config(path=None):
    raw = Path(path or DEFAULTS).read_bytes()
    cfg = json.loads(raw)
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "tacks-config-1":
        raise ValueError("invalid tacks configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("tack thresholds must be positive numbers")
    if (cfg["minimum_side_deg"] >= cfg["maximum_side_deg"] or cfg["shift_minimum_agreement"] > 1 or
            cfg["full_limits_separation_deg"] > 180):
        raise ValueError("tack threshold out of range")
    return cfg, digest(path or DEFAULTS)


def side_of(offset, label):
    """Tack for a course `offset` degrees clockwise of the leg axis.

    On a beat the axis points at the wind, so a course to its left has the wind on
    the starboard side. On a run the wind is astern and the sides swap.
    """
    return "starboard" if (offset < 0) == (label == "tack") else "port"


def pieces(path, start, end, ref, spans, cfg):
    """Cover [start, end] exactly once with (start, end, part, course offset, metres)."""
    out, at = [], start
    label = ref["turn_label"]
    least = cfg["minimum_side_deg"] * limit_scale(ref, cfg) if label else None
    k = max(0, bisect_right(path.times, start) - 1)
    while at < end:
        if k + 1 >= len(path.times) or path.times[k] > at:
            stop = end if k + 1 >= len(path.times) else min(end, path.times[k])
            out.append((at, stop, "unknown", None, 0.0))
            at = stop
            continue
        a, b = path.times[k], path.times[k + 1]
        stop = min(b, end)
        k += 1
        if stop <= at:
            continue
        if not path.covers(a, b):
            out.append((at, stop, "unknown", None, 0.0))
            at = stop
            continue
        move = sub(path.rows[k][1], path.rows[k - 1][1])
        offset = wrap(degrees(atan2(*move)) - ref["axis_deg"]) if label and norm(move) else None
        # Divide the edge where a maneuver begins or ends inside it.
        cuts = sorted({at, stop, *(t for s in spans for t in s[:2] if at < t < stop)})
        for x, y in zip(cuts, cuts[1:]):
            kind = next((s[2] for s in spans if s[0] <= x < s[1]), None)
            if kind is None:
                sided = offset is not None and least <= abs(offset) <= cfg["maximum_side_deg"]
                kind = side_of(offset, label) if sided else "unknown"
            out.append((x, y, kind, offset, norm(move) * (y - x) / (b - a)))
        at = stop
    return out


def split_tacks(parts, cfg):
    """Group pieces into tacks; a side held only briefly does not start one."""
    runs = []
    for p in parts:
        if p[2] not in ("port", "starboard"):
            continue
        if runs and runs[-1][0][2] == p[2]:
            runs[-1].append(p)
        else:
            runs.append([p])
    tacks = []
    for r in runs:
        if sum(p[1] - p[0] for p in r) < cfg["minimum_tack_s"] * SEC:
            continue
        if tacks and tacks[-1][0][2] == r[0][2]:
            tacks[-1] += r
        else:
            tacks.append(list(r))
    return tacks


def agreement(xs, ys):
    """Pearson correlation, or None when either side did not vary."""
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    vx, vy = sum((x - mx) ** 2 for x in xs), sum((y - my) ** 2 for y in ys)
    if not vx or not vy:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sqrt(vx * vy)


def fleet_shift(sailing, ref, cfg):
    """Shift of the middle of the fleet's two courses through one beat.

    `sailing` holds each boat's port and starboard pieces clear of maneuvers.
    """
    out = dict(status="unsupported", agreement=None, points=[])
    if ref["turn_label"] != "tack":
        return dict(out, reason="headers and lifts are estimated on beats only")
    used = [p for boat in sailing for p in boat]
    if not used:
        return dict(out, reason="no boat had supported port or starboard sailing")
    step, half = cfg["shift_step_s"] * SEC, cfg["shift_window_s"] * SEC // 2
    first, last = min(p[0] for p in used), max(p[1] for p in used)
    rows = []
    for t in range(first // step * step, last + step, step):
        found = {"port": [], "starboard": []}
        for boat in sailing:
            for side in found:
                mine = [p for p in boat if p[2] == side and t - half <= p[0] and p[1] <= t + half]
                if sum(p[1] - p[0] for p in mine) >= cfg["shift_minimum_boat_support_s"] * SEC:
                    found[side].append(median(p[3] for p in mine))
        if min(map(len, found.values())) >= cfg["shift_minimum_boats_per_side"]:
            p, s = median(found["port"]), median(found["starboard"])
            rows.append((t, p, s, len(found["port"]), len(found["starboard"])))
    if len(rows) < cfg["shift_minimum_points"]:
        return dict(out, reason="too little time with enough boats on both tacks")
    points = [dict(utc_us=t, axis_offset_deg=(p + s) / 2, port_offset_deg=p, starboard_offset_deg=s,
                   port_boats=np, starboard_boats=ns) for t, p, s, np, ns in rows]
    # Windows overlap, so test only ones that do not, and keep the weakest result so
    # that a leg cannot pass by the luck of which minutes were sampled.
    skip = max(1, -(-cfg["shift_window_s"] // cfg["shift_step_s"]))
    tests = [agreement([x[1] for x in part], [x[2] for x in part]) if len(part) >= 3 else None
             for part in (rows[q::skip] for q in range(skip))]
    r = None if None in tests else min(tests)
    out.update(agreement=r, points=points)
    if r is None or r < cfg["shift_minimum_agreement"]:
        return dict(out, reason="port and starboard boats did not swing together, so a wind shift is not clear")
    return dict(out, status="supported", reason=None)


def shift_at(shift, t, step_us):
    """Fleet axis offset at t, interpolated between neighbouring points, else None."""
    pts = shift["points"]
    k = bisect_right([p["utc_us"] for p in pts], t)
    if k and pts[k - 1]["utc_us"] == t:
        return pts[k - 1]["axis_offset_deg"]
    if not 0 < k < len(pts) or pts[k]["utc_us"] - pts[k - 1]["utc_us"] > step_us:
        return None
    a, b = pts[k - 1], pts[k]
    f = (t - a["utc_us"]) / (b["utc_us"] - a["utc_us"])
    return a["axis_offset_deg"] + f * (b["axis_offset_deg"] - a["axis_offset_deg"])


def lift_deg(offset, side):
    """Positive when the wind has moved so this tack can point closer to the mark's side."""
    return offset if side == "starboard" else -offset


def weighted_median(pairs):
    pairs = sorted(pairs)
    half, seen = sum(w for _, w in pairs) / 2, 0
    for value, w in pairs:
        seen += w
        if seen >= half:
            return value
    return None


def judge(tacks, shift, clear, cfg):
    """Header/lift state of every tack of one boat's beat."""
    step = cfg["shift_step_s"] * SEC
    at = {p[:2]: shift_at(shift, (p[0] + p[1]) // 2, step) for t in tacks for p in t} if (
        shift["status"] == "supported") else {}
    seen = [(v, p[1] - p[0]) for t in tacks for p in t if (v := at.get(p[:2])) is not None]
    usual = weighted_median(seen) if seen else None        # this boat's average wind on this beat
    own = {side: [(p[3], p[1] - p[0]) for t in tacks for p in t if p[2] == side and p[:2] in clear]
           for side in ("port", "starboard")}
    out = []
    for n, tack in enumerate(tacks, 1):
        side = tack[0][2]
        seconds, weighted, segments = dict.fromkeys(STATES, 0.0), 0.0, []
        for p in tack:
            v, dt = at.get(p[:2]), (p[1] - p[0]) / SEC
            lift = None if v is None else lift_deg(v - usual, side)
            state = ("unknown" if lift is None else "lift" if lift >= cfg["header_threshold_deg"] else
                     "header" if lift <= -cfg["header_threshold_deg"] else "average")
            seconds[state] += dt
            weighted += 0 if lift is None else lift * dt
            if segments and segments[-1][2] == state and segments[-1][1] == p[0]:
                segments[-1][1] = p[1]
            else:
                segments.append([p[0], p[1], state])
        known = sum(seconds.values()) - seconds["unknown"]
        # The boat's own course against its own average on this side: evidence, not proof.
        mine = [(p[3], p[1] - p[0]) for p in tack if p[:2] in clear]
        enough = lambda x: sum(w for _, w in x) >= cfg["own_course_minimum_s"] * SEC
        pointing = (lift_deg(weighted_median(mine) - weighted_median(own[side]), side)
                    if enough(mine) and len(own[side]) > len(mine) else None)
        mean = weighted / known if known else None
        main = max(("header", "lift", "average"), key=lambda s: seconds[s]) if known else "unknown"
        agrees = None
        if main in ("header", "lift") and pointing is not None:
            agrees = (pointing < 0) == (main == "header") and abs(pointing) >= cfg["header_threshold_deg"]
        out.append(dict(tack=n, side=side, start_us=tack[0][0], end_us=tack[-1][1],
                        seconds=sum(p[1] - p[0] for p in tack) / SEC, metres=sum(p[4] for p in tack),
                        state=main, state_seconds=seconds, mean_lift_deg=mean,
                        own_course_lift_deg=pointing, own_course_agrees=agrees, segments=segments))
    return out


def sailing(event_graph, maneuvers, boats, cfg):
    """Every boat's legs cut into pieces: ({leg: reference}, {leg: [(boat, leg node, pieces, clear)]}).

    `clear` names the port and starboard pieces outside every maneuver's entry,
    execution and recovery.
    """
    if maneuvers["schema_version"] != MANEUVER_SCHEMA:
        raise ValueError("unexpected maneuvers schema")
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    refs = {r["leg"]: r for r in maneuvers["leg_references"]}
    turning, busy = defaultdict(list), defaultdict(list)
    for m in maneuvers["maneuvers"]:
        if m["phases"]:
            x = m["phases"]["execution"]
            turning[m["sail"]].append((x["start_us"], x["end_us"], "maneuver"))
        else:
            turning[m["sail"]].append((m["start_us"], m["end_us"], "unknown"))
        busy[m["sail"]].append((m["start_us"], m["end_us"]))
    work = defaultdict(list)
    for n in sorted((n for n in nodes.values() if n["type"] == "boat"), key=lambda n: n["sail"]):
        sail = n["sail"]
        for leg, a, b, node in boat_legs(nodes, n["id"], max(refs)):
            parts = pieces(boats[sail], a, b, refs[leg], turning[sail], cfg)
            clear = {p[:2] for p in parts if p[2] in ("port", "starboard")
                     and not any(s < p[1] and p[0] < e for s, e in busy[sail])}
            work[leg].append((n, node, parts, clear))
    return refs, work


def analyse(event_graph, maneuvers, boats, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, cfg)
    legs, out = [], []
    for leg in sorted(refs):
        shift = fleet_shift([[p for p in parts if p[:2] in clear] for _, _, parts, clear in work[leg]],
                            refs[leg], cfg)
        kind = {"tack": "beat", "gybe": "run"}.get(refs[leg]["turn_label"])
        legs.append(dict(leg=leg, kind=kind, axis_deg=refs[leg]["axis_deg"], shift=shift,
                         side_reason=None if kind else refs[leg]["label_reason"]))
        for boat, node, parts, clear in work[leg]:
            time = {k: sum(p[1] - p[0] for p in parts if p[2] == k) / SEC for k in PARTS}
            metres = {k: sum(p[4] for p in parts if p[2] == k) for k in PARTS}
            out.append(dict(id=f"{boat['id']}/tacks/{leg}", sail=boat["sail"], source_id=boat["source_id"],
                            leg=leg, leg_id=node["id"], leg_status=node["status"], seconds=time, metres=metres,
                            tacks=judge(split_tacks(parts, cfg), shift, clear, cfg) if kind else [],
                            # Every tack or gybe seen on the leg, also two too close together to hold a course between.
                            turns=sum(m["sail"] == boat["sail"] and m["leg"] == leg and m["type"] == refs[leg]["turn_label"]
                                      for m in maneuvers["maneuvers"]) if kind else None))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Port and starboard are inferred from the fleet's two courses over ground, not measured wind.",
                    "A header or lift is a fleet-wide estimate against this boat's average on the same beat. "
                    "A shift that reached only part of the course is missed.",
                    "Current can move ground tracks the way a wind shift does; the two are not separated.",
                    "Shifts near the threshold are close to the noise in 3 s GPS fixes."],
                config=cfg, legs=legs, boat_legs=out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("event_graph", help="output of coach.legs")
    p.add_argument("maneuvers", help="output of coach.maneuvers for the same event graph")
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json", help="original course bytes, checked if the race is in config/races.json")
    p.add_argument("output")
    p.add_argument("--config")
    p.add_argument("--gate-config")
    a = p.parse_args()
    cfg, cfg_hash = read_config(a.config)
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    event_graph, maneuvers = (json.loads(Path(f).read_text()) for f in (a.event_graph, a.maneuvers))
    made = maneuvers["provenance"]
    if ((made["event_graph_sha256"], made["inventory_sha256"], made["gate_config_sha256"]) !=
            (digest(a.event_graph), digest(a.inventory), gate_hash)):
        raise ValueError("maneuvers were built from different inputs")
    course, _ = full_course(Path(a.course_json).read_bytes())
    boats, _ = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    result = analyse(event_graph, maneuvers, boats, cfg)
    result["provenance"] = dict(event_graph_sha256=digest(a.event_graph), maneuvers_sha256=digest(a.maneuvers),
                                inventory_sha256=digest(a.inventory), config_sha256=cfg_hash,
                                gate_config_sha256=gate_hash)
    write_private(a.output, result)


if __name__ == "__main__":
    main()
