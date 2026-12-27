"""What each wind shift on a beat was worth to each boat, in boat lengths. An estimate, always shown with an asterisk.

The boat nearer the new wind gains the sideways distance between the boats times the size of the shift. The wind
comes from the fleet's own courses, so a beat has to pass a strict check before anything is shown: the wind from
one half of the fleet must explain who gained in the other half, both ways round, by more than luck.
"""
from math import cos, fsum, radians, sin
from random import Random
from statistics import median

from .gate import SEC
from .lengths import BL
from .tacks import agreement, fleet_shift

LEAST_BOATS, SHUFFLES, LONGEST_GAP = 15, 500, 300


def courses(work, sails):
    return [[p for p in parts if p[:2] in clear] for boat, _, parts, clear in work if boat["sail"] in sails]


def worth(points, spans, boats, axis):
    """{sail: metres gained by the shifts}, against the boat in the middle of the fleet at the time."""
    across = lambda p: p[0] * cos(axis) - p[1] * sin(axis)              # to the right, looking upwind
    out = dict.fromkeys(spans, 0.0)
    for a, b in zip(points, points[1:]):
        if b["utc_us"] - a["utc_us"] > LONGEST_GAP * SEC:
            continue
        t, turned = (a["utc_us"] + b["utc_us"]) // 2, radians(b["axis_offset_deg"] - a["axis_offset_deg"])
        here = {s: across(p[0]) for s, (x, y) in spans.items() if x <= t <= y and (p := boats[s].at(t))}
        if len(here) >= LEAST_BOATS:
            middle = median(here.values())
            for s, x in here.items():
                out[s] += (x - middle) * turned
    return out


def without(values, standing):
    """What is left of each value once how good the boat is has been allowed for."""
    n = len(values)
    v, w = fsum(values) / n, fsum(standing) / n
    spread = fsum((s - w) ** 2 for s in standing)
    slope = fsum((s - w) * (x - v) for s, x in zip(standing, values)) / spread if spread else 0
    return [x - v - slope * (s - w) for s, x in zip(standing, values)]


def explains(shift, gained, standing, chance, seed):
    """Do the shifts explain who gained, by more than luck? A shuffled fleet is the test of luck."""
    sails = sorted(s for s in shift if s in gained and standing.get(s))
    if len(sails) < LEAST_BOATS:
        return False
    x, y = (without([d[s] for s in sails], [standing[s] for s in sails]) for d in (shift, gained))
    link = agreement(x, y)
    if link is None or link <= 0:
        return False
    rng = Random(seed)
    lucky = sum((agreement(rng.sample(x, len(x)), y) or 0) >= link for _ in range(SHUFFLES))
    return (lucky + 1) / (SHUFFLES + 1) <= chance


def beat(work, ref, boats, standing, tacks_cfg, chance, seed):
    """{sail: boat lengths} for a beat whose shifts pass the check, or None."""
    spans = {boat["sail"]: (parts[0][0], parts[-1][1]) for boat, _, parts, _ in work}
    sails, axis = sorted(spans), radians(ref["axis_deg"])
    whole = fleet_shift(courses(work, sails), ref, tacks_cfg)
    if whole["status"] != "supported":
        return None
    took = {s: (b - a) / SEC for s, (a, b) in spans.items()}
    usual = median(took.values())
    gained = {s: usual - t for s, t in took.items() if t < 1.5 * usual}
    halves = sails[::2], sails[1::2]
    for wind, tested in (halves, halves[::-1]):
        points = fleet_shift(courses(work, wind), ref, tacks_cfg)["points"]
        got = worth(points, spans, boats, axis)
        if not explains({s: got[s] for s in tested}, gained, standing, chance, seed):
            return None
    return {s: v / BL for s, v in worth(whole["points"], spans, boats, axis).items()}
