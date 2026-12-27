"""What every piece of every boat's race gained or lost against the race's leaders, over the same water.

Boats turn at different times and places, so pieces are never matched turn by turn. The leaders are timed over
the stretch of the leg each piece covered. One typical leader is followed all the way down the leg (the middle
time at each point), so the pieces add up exactly to the change in the gap between one mark and the next.

On the first leg boats leave a gate at different times. A leader who had not started yet is stood in for by the
gate boat, which climbs the course as it opens the gate; so the start is its own number, before the first piece.
"""
from collections import defaultdict
import json
from math import atan2, cos, degrees, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, digest, norm, sub
from .lengths import BL
from .places import passages
from .race_inputs import run

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "gains-defaults.json"
SCHEMA, METHOD = "gains-1", "same-water-gains-1"
GATE_BOAT = "PIN"
LEAST_OVERLAP_S, LEAST_SPEED, LEAST_ANGLE = 20, .1, 2.0


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "gains-config-1":
        raise ValueError("invalid gains configuration schema")
    if any(type(cfg[k]) is not int or cfg[k] < 1 for k in ("leaders", "minimum_group")):
        raise ValueError("gains limits must be positive whole numbers")
    return cfg, digest(path or DEFAULTS)


def leaders_of(cohorts):
    rank = lambda m: m.get("race_rank") or m.get("gps_finish") or 999
    return [m["tracker_sail"] for m in sorted((m for m in cohorts["race"] if m.get("tracker_sail")), key=lambda m: (rank(m), m["tracker_sail"]))]


def ladder(ref, ends):
    """(distance along the leg of a point, where the leg begins, where it ends) for one leg."""
    begin, finish = (tuple(median(e[i][j] for e in ends) for j in (0, 1)) for i in (0, 1))
    if ref["turn_label"]:
        way = sin(radians(ref["axis_deg"])), cos(radians(ref["axis_deg"]))
    else:
        line = sub(finish, begin)
        way = line[0] / norm(line), line[1] / norm(line)
    along = lambda p: p[0] * way[0] + p[1] * way[1]
    return along, along(begin), along(finish)


def motion(path, a, b, axis):
    """(speed over the ground, degrees off the leg's axis) between two moments, or None."""
    knots = [a, *path.knots(a, b), b]
    if not all(path.covers(x, y) for x, y in zip(knots, knots[1:])):
        return None
    spots = [path.at(t)[0] for t in knots]
    far = sub(spots[-1], spots[0])
    if norm(far) == 0:
        return None
    off = (degrees(atan2(*far)) - axis + 180) % 360 - 180
    return sum(norm(sub(q, p)) for p, q in zip(spots, spots[1:])) / ((b - a) / SEC), abs(off)


def like_for_like(piece, theirs, boats, axis, least):
    """Our speed and angle against the leaders on the same side in the same minutes."""
    fast, wide = [], []
    for sail, pieces in theirs.items():
        for p in pieces:
            a, b = max(p["start_us"], piece["start_us"]), min(p["end_us"], piece["end_us"])
            if p["side"] != piece["side"] or b - a < LEAST_OVERLAP_S * SEC:
                continue
            us, them = motion(boats[piece["sail"]], a, b, axis), motion(boats[sail], a, b, axis)
            if us and them:
                fast.append((us[0] - them[0], sail)), wide.append(us[1] - them[1])
    if len({s for _, s in fast}) < least:
        return None
    return dict(boats=len({s for _, s in fast}), speed_mps=median(v for v, _ in fast), angle_deg=median(wide))


def code(like, sailing):
    """HF is higher and faster, LS lower and slower; downwind D is deeper. A level part is left out."""
    if not like:
        return ""
    angle, speed = like["angle_deg"], like["speed_mps"]
    # The axis points upwind on a beat and downwind on a run, so a narrow angle is high on one and deep on the other.
    way = ("H" if angle < 0 else "L") if sailing == "beat" else ("D" if angle < 0 else "H")
    return (way if abs(angle) >= LEAST_ANGLE else "") + (("F" if speed > 0 else "S") if abs(speed) >= LEAST_SPEED else "")


def compare(chain, event_graph, refs, cohorts, boats, marks, cfg):
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    kept = defaultdict(list)
    for p in chain["pieces"]:
        kept[p["leg"], p["sail"]].append(p)
    order, out, legs = leaders_of(cohorts), [], []
    for leg in sorted({k for k, _ in kept}):
        spans = {s: (ps[0]["start_us"], ps[-1]["end_us"]) for (k, s), ps in kept.items() if k == leg}
        ends = [(p[0], q[0]) for s, (a, b) in spans.items() if (p := boats[s].at(a)) and (q := boats[s].at(b))]
        if len(ends) < cfg["minimum_group"]:
            continue
        along, low, high = ladder(refs[leg], ends)
        gate = marks.get(GATE_BOAT) if leg == 1 else None
        window = (min(a for a, _ in spans.values()), max(a for a, _ in spans.values()))
        origin = {s: along(p[0]) for s, (a, _) in spans.items() if (p := boats[s].at(a))}
        for sail in sorted(spans):
            pieces, (begin, end) = kept[leg, sail], spans[sail]
            row = dict(sail=sail, leg=leg, status="unknown", start_bl=None, pieces_bl=None, total_bl=None, leaders=[])
            legs.append(row)
            if sail not in origin:
                continue
            first = origin[sail] if leg == 1 else low
            levels, top = [first], first
            for p in pieces[:-1]:
                spot = boats[sail].at(p["end_us"])
                if spot is None:
                    break
                top = min(high, max(top, along(spot[0])))
                levels.append(top)
            if len(levels) != len(pieces) or first >= high:
                continue
            times = {}
            for other in [s for s in order if s != sail][:cfg["leaders"]]:
                if other not in spans or other not in origin:
                    continue
                a, b = spans[other]
                got = passages(boats[other], a, b, along, levels)
                spot = boats[other].at(b)
                if spot:                             # a point level with or past where it rounded is reached at the mark
                    got = [b if t is None and x >= along(spot[0]) else t for t, x in zip(got, levels)]
                if leg == 1:
                    early = [i for i, x in enumerate(levels) if x < origin[other]]
                    if early and gate is not None:
                        stand = passages(gate, *window, along, [levels[i] for i in early]) if window[1] > window[0] else [None] * len(early)
                        for i, t in zip(early, stand):
                            got[i] = a if t is None else min(t, a)      # reached by its own start at the latest
                    elif early:
                        got = [None]
                else:
                    got[0] = a
                if None not in got:
                    times[other] = [*got, b]
            if len(times) < cfg["minimum_group"]:
                continue
            mine = [p["start_us"] for p in pieces] + [end]
            typical = [median(t[i] for t in times.values()) for i in range(len(mine))]
            pace = (high - first) / ((end - begin) / SEC) / BL
            behind = [(t - m) / SEC * pace for t, m in zip(typical, mine)]
            theirs = {s: [p for p in kept[leg, s] if p["kind"] == "straight" and p["side"]] for s in times}
            for i, p in enumerate(pieces):
                each = [((t[i + 1] - t[i]) - (mine[i + 1] - mine[i])) for t in times.values()]
                bl = behind[i + 1] - behind[i]
                like = like_for_like(p, theirs, boats, refs[leg]["axis_deg"], cfg["minimum_group"]) if p["side"] else None
                out.append(dict(id=p["id"], bl=bl, agree=sum((v > 0) == (bl > 0) for v in each) / len(each), leaders=len(times),
                                covered_m=(levels[i + 1] if i + 1 < len(levels) else high) - levels[i],
                                left_m=high - (levels[i + 1] if i + 1 < len(levels) else high), like=like, code=code(like, p["sailing"])))
            row.update(status="measured", start_bl=behind[0] if leg == 1 else None, pieces_bl=behind[-1] - behind[0], total_bl=behind[-1] - (behind[0] if leg > 1 else 0),
                       leaders=sorted(times))
    return legs, out


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    from . import chain
    made = chain.analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, chain.read_config()[0])
    refs = {r["leg"]: r for r in maneuvers["leg_references"]}
    legs, rows = compare(made, event_graph, refs, cohorts, boats, marks, cfg)
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=["The leaders sailed the same stretch of the leg, but may have been on the other side of it in other wind.",
                             "Boat lengths are at the boat's own pace on that leg.",
                             "A leader still waiting to start is stood in for by the gate boat."],
                config=cfg, legs=legs, pieces=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
