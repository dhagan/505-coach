"""Was there more pressure on one side of a leg?

Boats spread over the course are compared in the same minute, on the same tack. If those further right were faster on both tacks,
and got to the mark faster too, there was more pressure on the right. Three things that could fool it are taken out:

* A good boat is fast anywhere, so its own usual speed on the race's other legs of the same kind is taken off first.
* A boat near a layline sails freer, so only boats with room on both sides are used.
* One boat has many minutes, so the doubt is worked out from boat to boat and not from minute to minute.

Speeds are GPS speeds, so a difference in current between the sides is in them too.
"""
from collections import defaultdict
from math import cos, fsum, radians, sin, sqrt
from statistics import mean, median

from .lengths import BL

KN = 1.943844
GROUP = 6            # boats on the same tack in the same minute, or the minute isn't used
ROOM = .6            # metres to the side for each metre still to go: beyond that a boat is near a layline
USUAL = 5            # minutes on other legs, before a boat's own speed is taken off
ENOUGH = 60          # boat-minutes on a leg
TACK = 25            # and on each tack


def places(blocks, boats, refs, ends):
    """[(leg, tack, minute, boat, metres right, speed, progress)] for boats with room on both sides."""
    out = []
    for b in blocks:
        ref, end, boat = refs.get(b["leg"]), ends.get(b["leg"]), boats.get(b["sail"])
        at = boat.at((b["start_us"] + b["end_us"]) // 2) if boat and ref and end else None
        if not at:
            continue
        a, (x, y) = radians(ref["axis_deg"]), at[0][:2]
        off, to_go = (end[0] - x) * cos(a) - (end[1] - y) * sin(a), (end[0] - x) * sin(a) + (end[1] - y) * cos(a)
        if abs(off) <= ROOM * abs(to_go):
            out.append((b["leg"], b["side"], b["slot"], b["sail"], x * cos(a) - y * sin(a), b["speed_mps"] * KN, b["progress_mps"] * KN))
    return out


def beside(rows):
    """Each row less the average of the boats on the same tack in the same minute."""
    groups, out = defaultdict(list), []
    for r in rows:
        groups[r[:3]].append(r)
    for same in (g for g in groups.values() if len(g) >= GROUP):
        middle = [mean(r[n] for r in same) for n in (4, 5, 6)]
        out += [(*r[:4], *(r[n] - m for n, m in zip((4, 5, 6), middle))) for r in same]
    return out


def slope(rows, column):
    """(change for each metre further right, its standard error from boat to boat)."""
    square = fsum(r[4] ** 2 for r in rows)
    if not square:
        return 0.0, None
    per = fsum(r[4] * r[column] for r in rows) / square
    boats = defaultdict(list)
    for r in rows:
        boats[r[3]].append(r[4] * (r[column] - per * r[4]))
    return per, sqrt(fsum(fsum(v) ** 2 for v in boats.values())) / square


def sides(blocks, boats, refs, kinds, ends):
    """{leg: how much faster, in knots, boats were for each 100 BL further right}. A leg with too little to compare is left out."""
    rows, out = beside(places(blocks, boats, refs, ends)), {}
    for leg in sorted({r[0] for r in rows}):
        usual = defaultdict(list)
        for r in rows:
            if r[0] != leg and kinds[r[0]] == kinds[leg]:
                usual[r[3]].append(r)
        off = lambda r, n: mean(u[n] for u in usual[r[3]]) if len(usual[r[3]]) >= USUAL else 0
        mine = [(*r[:5], r[5] - off(r, 5), r[6] - off(r, 6)) for r in rows if r[0] == leg]
        tacks = {t: [r for r in mine if r[1] == t] for t in ("port", "starboard")}
        if len(mine) < ENOUGH or any(len(t) < TACK for t in tacks.values()):
            continue
        (speed, error), (made_good, _) = slope(mine, 5), slope(mine, 6)
        scale = 100 * BL
        out[leg] = dict(speed_kn=speed * scale, error_kn=None if error is None else error * scale, made_good_kn=made_good * scale,
                        tacks={t: [None if x is None else x * scale for x in slope(v, 5)] for t, v in tacks.items()}, minutes=len(mine), boats=len({r[3] for r in mine}))
    return out


def side(found, least):
    """"left", "right" or None. A side is named only if it was `least` knots faster, towards the mark too, and on each tack by twice that tack's own doubt."""
    if not found:
        return None
    speed = found["speed_kn"]
    clear = all(error and tack * speed > 0 and abs(tack) >= 2 * error for tack, error in found["tacks"].values())
    return ("right" if speed > 0 else "left") if clear and found["made_good_kn"] * speed > 0 and abs(speed) >= least else None


def middle_end(rows, boats, leaders):
    """Where a leg ended: the middle of where the leaders were when they finished it."""
    at = [p[0][:2] for r in rows if r["sail"] in leaders and r["end_us"] and (p := boats[r["sail"]].at(r["end_us"]))]
    return (median(x for x, _ in at), median(y for _, y in at)) if at else None
