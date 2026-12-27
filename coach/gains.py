"""What every piece of every boat's race gained or lost against the race's leaders, over the same water.

Boats turn at different times and places, so pieces are never matched turn by turn. The leaders are timed over
the stretch of the leg each piece covered. One typical leader is followed all the way down the leg (the middle
time at each point), so the pieces add up exactly to the change in the gap between one mark and the next.

On the first leg boats leave a gate at different times. A leader who had not started yet is stood in for by the
gate boat, which climbs the course as it opens the gate; so the start is its own number, before the first piece.

How we sailed beside the leaders, faster or slower and higher or lower, is `matched` and `pooled`. The short report
and the phone tracks both take it from there.
"""
from collections import defaultdict
from math import cos, fsum, radians, sin
from statistics import median

from . import settings
from .gate import SEC, norm, sub
from .lengths import BL
from .places import passages

GATE_BOAT = "PIN"
PEERS = settings.read()["FEWEST_LEADERS"]      # leaders on the same leg, tack and minute before we compare
WIDE = 15.0               # degrees between us and the leaders before a minute is left out


def finishes(cohorts):
    """{sail: place in the race}, by GPS where none is published. 999 is a boat with neither."""
    return {m["tracker_sail"]: m.get("race_rank") or m.get("gps_finish") or 999 for m in [*cohorts["results"], *cohorts["race"]] if m.get("tracker_sail")}


def leaders_of(cohorts):
    """The race's leading boats in finishing order."""
    place = finishes(cohorts)
    return sorted((m["tracker_sail"] for m in cohorts["race"] if m.get("tracker_sail")), key=lambda s: (place[s], s))


def others_in_top(cohorts, me, many):
    """The boats that finished in the race's top `many`, without this one."""
    return [s for s in leaders_of(cohorts) if s != me][:many - (finishes(cohorts).get(me, 999) <= many)]


def top(cohorts, many):
    """Compare each boat with the race's leaders."""
    order = leaders_of(cohorts)
    return lambda sail, begins: [s for s in order if s != sail and s in begins][:many]


def nearest(many):
    """Compare each boat with those that began the leg closest to it in time."""
    return lambda sail, begins: sorted((s for s in begins if s != sail), key=lambda s: (abs(begins[s] - begins[sail]), s))[:many]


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


def matched(blocks, me, leaders, leg, a=None, b=None):
    """Our clear minutes on a leg with enough leaders on the same tack in the same minute, each against their middle.

    `blocks` are the straight-line minutes from `straightline`. With `a` and `b`, only minutes wholly between them count.
    """
    slots, mine = defaultdict(list), []
    for r in blocks:
        if r["leg"] != leg:
            continue
        if r["sail"] == me:
            mine.append(r)
        elif r["sail"] in leaders:
            slots[r["slot"], r["side"]].append(r)
    out = []
    for r in mine:
        them = slots[r["slot"], r["side"]]
        if len(them) >= PEERS and (a is None or r["start_us"] >= a) and (b is None or r["end_us"] <= b):
            them = {x: median(t[x] for t in them) for x in ("speed_mps", "angle_deg", "progress_mps")}
            fast, wide = r["speed_mps"] - them["speed_mps"], r["angle_deg"] - them["angle_deg"]
            gain = r["progress_mps"] - them["progress_mps"]
            by_speed = fast * abs(cos(radians((r["angle_deg"] + them["angle_deg"]) / 2)))
            if abs(wide) > WIDE:
                continue                 # that far apart they were not doing the same thing
            out.append(dict(side=r["side"], s=r["seconds"], fast=fast, wide=wide, gain=gain, made=r["progress_mps"], by_speed=by_speed, by_angle=gain - by_speed))
    return out


def pooled(rows):
    """One speed and angle difference from matched minutes, or None with none to go on."""
    s = fsum(r["s"] for r in rows)
    w = lambda x: fsum(r[x] * r["s"] for r in rows)
    return dict(minutes=s / 60, kn=w("fast") / s * 1.94384, deg=w("wide") / s, bl=w("gain") / BL, vmg=w("made") / s * 1.94384, theirs=w("made") / s * 1.94384 - w("gain") / s * 1.94384,
                speed_bl=w("by_speed") / BL, angle_bl=w("by_angle") / BL) if s else None


def compare(chain, refs, rivals, boats, marks, cfg):
    """`rivals(sail, {sail: when it began the leg})` names the boats to compare one boat with on one leg."""
    kept = defaultdict(list)
    for p in chain["pieces"]:
        kept[p["leg"], p["sail"]].append(p)
    out, legs = [], []
    for leg in sorted({k for k, _ in kept}):
        spans = {s: (ps[0]["start_us"], ps[-1]["end_us"]) for (k, s), ps in kept.items() if k == leg}
        ends = [(p[0], q[0]) for s, (a, b) in spans.items() if (p := boats[s].at(a)) and (q := boats[s].at(b))]
        if len(ends) < cfg["minimum_group"]:
            continue
        along, low, high = ladder(refs[leg], ends)
        gate = marks.get(GATE_BOAT) if leg == 1 else None
        window = (min(a for a, _ in spans.values()), max(a for a, _ in spans.values()))
        begins = {s: a for s, (a, _) in spans.items()}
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
            for other in rivals(sail, begins):
                if other not in origin:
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
            for i, p in enumerate(pieces):
                each = [((t[i + 1] - t[i]) - (mine[i + 1] - mine[i])) for t in times.values()]
                bl = behind[i + 1] - behind[i]
                out.append(dict(id=p["id"], bl=bl, agree=sum((v > 0) == (bl > 0) for v in each) / len(each), leaders=len(times),
                                covered_m=(levels[i + 1] if i + 1 < len(levels) else high) - levels[i],
                                left_m=high - (levels[i + 1] if i + 1 < len(levels) else high)))
            row.update(status="measured", start_bl=behind[0] if leg == 1 else None, pieces_bl=behind[-1] - behind[0], total_bl=behind[-1] - (behind[0] if leg > 1 else 0),
                       leaders=sorted(times))
    return legs, out
