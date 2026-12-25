"""Question 24: speed into, through and out of each mark, what the rounding cost, and how wide it was.

The benchmark is a boat that keeps its own progress from just before the rounding all
the way to the mark, turns on the spot, and leaves at its own progress from just after.
Turns inside a rounding are part of its cost; `turncost` leaves those same turns out.
"""
from collections import defaultdict
import json
from math import cos, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median

from .gate import SEC, cross, digest, dot, norm, sub
from .heldspeed import held
from .race_inputs import run
from .tacks import sailing
from .turncost import supported

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "roundings-defaults.json"
SCHEMA = "roundings-1"
METHOD = "own-progress-to-and-from-mark-1"
COHORTS = ("race", "overall")
KINDS = {"tack": "beat", "gybe": "run"}
MEASURES = ("speed_in_mps", "slowest_mps", "speed_out_mps", "lost_s", "lost_m", "lost_in_s", "lost_between_s",
            "lost_out_s", "width_in_m", "width_out_m")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "roundings-config-1":
        raise ValueError("invalid roundings configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("rounding thresholds must be positive numbers")
    if (cfg["minimum_benchmark_s"] > cfg["benchmark_s"] or
            any(type(cfg[k]) is not int for k in ("slowest_minimum_edges", "minimum_noise_samples", "minimum_group"))):
        raise ValueError("rounding threshold out of range")
    return cfg, digest(path or DEFAULTS)


def directions(refs, work, nodes, boats):
    """Unit vector of progress on each leg: along the wind on beats and runs, else along the leg as sailed."""
    out = {}
    for leg, ref in refs.items():
        if ref["turn_label"]:
            angle = radians(ref["axis_deg"])
            out[leg] = sin(angle), cos(angle)
            continue
        made = []
        for boat, *_ in work[leg]:
            p, q = (boats[boat["sail"]].at(nodes[f"{boat['id']}/event/{k}"]["utc_us"]) for k in (leg - 1, leg))
            if p and q:
                made.append(sub(q[0], p[0]))
        total = sum(v[0] for v in made), sum(v[1] for v in made)
        if norm(total):
            out[leg] = total[0] / norm(total), total[1] / norm(total)
    return out


def speed(path, a, b):
    """Mean ground speed along the track, or None where GPS is missing."""
    if not supported(path, a, b):
        return None
    points = [path.at(t)[0] for t in (a, *path.knots(a, b), b)]
    return sum(norm(sub(q, p)) for p, q in zip(points, points[1:])) / ((b - a) / SEC)


def cost(path, turn, passed, limits, busy, ways, between, cfg):
    """Time lost from `before_turn_s` before the rounding to `after_turn_s` after it.

    `passed` is [(time, mark position)] in order, `ways` the directions of progress in
    and out, and `between` the seconds allowed for sailing from the first mark to the last.
    """
    out = dict(status="unknown", reason=None, window_us=None, before_mps=None, after_mps=None,
               **dict.fromkeys(("lost_s", "lost_m", "lost_in_s", "lost_between_s", "lost_out_s")))
    (first, m1), (last, m2) = passed[0], passed[-1]
    a, b = min(turn[0], first) - cfg["before_turn_s"] * SEC, max(turn[1], last) + cfg["after_turn_s"] * SEC
    lo = max([limits[0], *(e for _, e in busy if e <= turn[0])])
    hi = min([limits[1], *(s for s, _ in busy if s >= turn[1])])
    x, y = max(lo, a - cfg["benchmark_s"] * SEC), min(hi, b + cfg["benchmark_s"] * SEC)
    least = cfg["minimum_benchmark_s"] * SEC
    if a - x < least:
        return dict(out, reason="another turn was too close before the mark to know the boat's normal progress")
    if y - b < least:
        return dict(out, reason="another turn, or the end of the leg, was too close after the mark to know the boat's normal progress")
    if not supported(path, x, y):
        return dict(out, reason="GPS is missing near the mark")
    at = lambda t: path.at(t)[0]
    before = dot(sub(at(a), at(x)), ways[0]) / ((a - x) / SEC)
    after = dot(sub(at(y), at(b)), ways[1]) / ((y - b) / SEC)
    if before <= 0 or after <= 0:
        return dict(out, reason="the boat was not making progress before or after")
    to_go, gone = dot(sub(m1, at(a)), ways[0]), dot(sub(at(b), m2), ways[1])
    if to_go <= 0 or gone <= 0:
        return dict(out, reason="the boat was already past the mark before it began to turn, or not clear of it after")
    into, away = (first - a) / SEC - to_go / before, (b - last) / SEC - gone / after
    middle = (last - first) / SEC - between[0]
    return dict(out, status="measured", window_us=[a, b], before_mps=before, after_mps=after,
                lost_s=into + middle + away, lost_m=into * before + middle * between[1] + away * after,
                lost_in_s=into, lost_between_s=middle if len(passed) > 1 else None, lost_out_s=away)


def level(path, mark, way, near, bounds, cfg):
    """(time, metres off) when the boat drew level with the mark, going `way`, nearest in time to `near`."""
    a, b = max(bounds[0], near - cfg["width_search_s"] * SEC), min(bounds[1], near + cfg["width_search_s"] * SEC)
    found = []
    knots = [a, *path.knots(a, b), b] if a < b else []
    for x, y in zip(knots, knots[1:]):
        if not path.covers(x, y) or not (m := mark.at(x)) or not (n := mark.at(y)):
            continue
        p, q = sub(path.at(x)[0], m[0]), sub(path.at(y)[0], n[0])
        s, e = dot(p, way), dot(q, way)
        if s < 0 <= e:
            f = -s / (e - s)
            off = abs(cross(way, (p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1]))))
            if off <= cfg["width_limit_m"]:
                found.append((round(x + f * (y - x)), off))
    return min(found, key=lambda v: (abs(v[0] - near), v[0]), default=None)


def noise(path, limits, busy, way, cfg):
    """Seconds by which the benchmark misses on plain straight sailing, at separate places."""
    lead, length = cfg["benchmark_s"] * SEC, cfg["noise_window_s"] * SEC
    joined = []
    for s in sorted(busy):
        if s[1] <= limits[0] or s[0] >= limits[1]:
            continue
        if joined and s[0] <= joined[-1][1]:
            joined[-1] = joined[-1][0], max(joined[-1][1], s[1])
        else:
            joined.append(s)
    out, edges = [], [limits[0], *(t for s in joined for t in s), limits[1]]
    for lo, hi in zip(edges[::2], edges[1::2]):
        t = lo
        while t + lead + length <= hi:
            if supported(path, t, t + lead + length):
                p, q, r = (path.at(u)[0] for u in (t, t + lead, t + lead + length))
                rate = dot(sub(q, p), way) / cfg["benchmark_s"]
                if rate > 0:
                    out.append(cfg["noise_window_s"] - dot(sub(r, q), way) / rate)
            t += lead + length
    return out


def turns_in(row):
    """The tacks and gybes inside a rounding, in words: "gybe+tack", "none" or "unknown"."""
    if row["contains"] is None:
        return "unknown"
    return "+".join(c for c in row["contains"] if c != "no_axis_crossing") or "none"


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    ways = directions(refs, work, nodes, boats)
    kinds = {leg: KINDS.get(r["turn_label"]) for leg, r in refs.items()}
    spans = defaultdict(list)
    for m in maneuvers["maneuvers"]:
        spans[m["sail"]].append((m["start_us"], m["end_us"]))
    straight = defaultdict(list)
    for leg in sorted(refs):
        if kinds[leg]:
            for boat, *_ in work[leg]:
                limits = tuple(nodes[f"{boat['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg))
                straight[kinds[leg]] += noise(boats[boat["sail"]], limits, spans[boat["sail"]], ways[leg], cfg)
    wobble = {}
    for kind in ("beat", "run"):
        x = straight[kind]
        enough = len(x) >= cfg["minimum_noise_samples"]
        mid = median(x) if enough else None
        wobble[kind] = dict(samples=len(x), middle_s=mid,
                            spread_s=1.4826 * median(abs(v - mid) for v in x) if enough else None)
    rows = []
    for m in maneuvers["maneuvers"]:
        if m["type"] != "mark_rounding":
            continue
        path, events = boats[m["sail"]], [nodes[f"{m['boat_id']}/event/{c}"] for c in m["controls"]]
        names = [e.get("nearest_mark") or controls[c]["marks"][0] for c, e in zip(m["controls"], events)]
        row = dict(id=m["id"], sail=m["sail"], source_id=m["source_id"], leg=m["leg"], leg_id=m["leg_id"],
                   controls=m["controls"], marks=names, start_us=m["start_us"], end_us=m["end_us"], ordinals=None,
                   contains=[c["contains"] for c in m["components"]] if m.get("components") else None, turn_deg=None, turn_seconds=None,
                   status="unknown", reason=m["reason"], window_us=None, before_mps=None, after_mps=None,
                   **dict.fromkeys(MEASURES), place=None)
        row["turns"] = turns_in(row)
        rows.append(row)
        into, away = m["controls"][0], m["controls"][-1] + 1
        spots = [marks[n].at(e["utc_us"]) for n, e in zip(names, events)]
        if m["phases"] is None:
            continue
        x = m["phases"]
        turn = x["execution"]["start_us"], x["execution"]["end_us"]
        row.update(turn_deg=abs(m["course_change_deg"]), turn_seconds=x["execution"]["seconds"],
                   ordinals=[x["entry"]["ordinals"][0], x["recovery"]["ordinals"][-1]])
        if None in spots or into not in ways or away not in ways:
            row["reason"] = "the mark's position is not known at that time"
            continue
        end = nodes[f"{m['boat_id']}/event/{away}"]["utc_us"]
        start = nodes[f"{m['boat_id']}/event/{into - 1}"]["utc_us"]
        passed = [(e["utc_us"], s[0]) for e, s in zip(events, spots)]
        # Between two marks rounded together there is no straight sailing of the boat's own to go by.
        gaps = [(norm(sub(q, p)), refs[c + 1]["median_speed_mps"])
                for (_, p), (_, q), c in zip(passed, passed[1:], m["controls"])]
        between = sum(d / v for d, v in gaps), median(v for _, v in gaps) if gaps else 0
        a, b = min(turn[0], passed[0][0]) - cfg["before_turn_s"] * SEC, max(turn[1], passed[-1][0]) + cfg["after_turn_s"] * SEC
        a, b = max(a, start), min(b, end)
        inside = lambda s, t: speed(path, s, t) if s < t else None
        row.update(speed_in_mps=inside(a, turn[0]), speed_out_mps=inside(turn[1], b),
                   slowest_mps=held(path, a, b, cfg["slowest_s"], cfg["slowest_minimum_edges"], min)["speed_mps"])
        first = level(path, marks[names[0]], ways[into], passed[0][0], (start, end), cfg)
        last = level(path, marks[names[-1]], ways[away], passed[-1][0], (first[0] if first else passed[0][0], end), cfg)
        row.update(width_in_m=first and first[1], width_out_m=last and last[1])
        others = [s for s in spans[m["sail"]] if s != (m["start_us"], m["end_us"])]
        row.update(cost(path, turn, passed, (start, end), others, (ways[into], ways[away]), between, cfg))
    keys = sorted({tuple(r["controls"]) for r in rows})
    places, typical = [], []
    members = {n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS}
    for key in keys:
        here = [r for r in rows if tuple(r["controls"]) == key]
        measured = sorted(r["lost_s"] for r in here if r["lost_s"] is not None)
        for r in here:
            if r["lost_s"] is not None:
                r["place"] = 1 + measured.index(r["lost_s"])
        sides = [kinds[key[0]], kinds.get(key[-1] + 1)]
        spread = [wobble[k]["spread_s"] if k else None for k in sides]
        places.append(dict(controls=list(key), names=[controls[c]["name"] for c in key], into=sides[0], out=sides[1],
                           boats=len(here), measured=len(measured),
                           noise_s=sqrt(sum(s * s for s in spread)) if None not in spread else None))
        # A tack or gybe at the mark costs time of its own, so like is also set beside like.
        for name, turns in ((n, t) for n in ("fleet", *COHORTS) for t in (None, *sorted({turns_in(r) for r in here}))):
            seen = [r for r in here if (name == "fleet" or r["sail"] in members[name]) and turns in (None, turns_in(r))]
            if turns and not seen:
                continue
            values = {k: [r[k] for r in seen if r[k] is not None] for k in MEASURES}
            typical.append(dict(controls=list(key), group=name, turns=turns, boats=sorted(r["sail"] for r in seen),
                                counts={k: len(v) for k, v in values.items()},
                                **{k: median(v) if len(v) >= cfg["minimum_group"] else None for k, v in values.items()}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "The loss is against this boat's own progress just before and just after, with a turn on the spot at "
                    "the mark. Every real rounding loses something; compare it with other boats, not with zero.",
                    "A boat that was slow all the way in or out has a slow benchmark, so that slowness is not in the loss.",
                    "Marks passed close together are one rounding. The stretch between them is allowed the fleet's usual speed there.",
                    "Tacks and gybes inside a rounding are included here and are left out of the cost of tacks and gybes.",
                    "Widths rest on two GPS trackers, on the boat and on the mark. Differences of a boat length or two mean little.",
                    "Traffic, right of way and wind changes at the mark are not known."],
                config=cfg, cohorts=members, noise=wobble, marks=places, typical=typical, roundings=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
