"""T29: which side of each beat a boat sailed, whether a side paid, and whether it sailed the long tack first."""
import json
from math import atan2, degrees, isfinite, sqrt
from pathlib import Path
import random
from statistics import median

from .gate import SEC, cross, digest, norm, sub
from .laylines import past_layline
from .race_inputs import run
from .tacks import sailing

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "courseside-defaults.json"
SCHEMA = "courseside-1"
METHOD = "middle-line-1"
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "courseside-config-1":
        raise ValueError("invalid course-side configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("course-side thresholds must be positive numbers")
    if (type(cfg["permutations"]) is not int or max(cfg["minimum_support"], cfg["clear_probability"]) > 1
            or not .5 < cfg["long_tack_share"] < 1):
        raise ValueError("course-side threshold out of range")
    return cfg, digest(path or DEFAULTS)


def right_of(point, start, mark):
    """Metres right of the line from `start` to `mark`, looking at the mark."""
    line = sub(mark, start)
    return -cross(line, sub(point, start)) / norm(line)


def track_side(path, a, b, start, mark, cfg):
    """Time and distance left, middle and right, and the time-weighted mean offset."""
    seconds, metres = (dict.fromkeys(("left", "middle", "right"), 0.0) for _ in range(2))
    total = weighted = 0.0
    far = 0.0
    knots = [a, *path.knots(a, b), b]
    for x, y in zip(knots, knots[1:]):
        if not path.covers(x, y):
            continue
        p, q, dt = path.at(x)[0], path.at(y)[0], (y - x) / SEC
        offset = (right_of(p, start, mark) + right_of(q, start, mark)) / 2
        side = "middle" if abs(offset) < cfg["middle_m"] else "right" if offset > 0 else "left"
        seconds[side] += dt
        metres[side] += norm(sub(q, p))
        weighted += offset * dt
        total += dt
        far = max(far, offset, key=abs)
    known = total * SEC / (b - a)
    return dict(seconds=seconds, metres=metres, unknown_s=(b - a) / SEC - total, supported=known >= cfg["minimum_support"],
                mean_offset_m=weighted / total if known >= cfg["minimum_support"] else None,
                furthest_m=far if known >= cfg["minimum_support"] else None)


def ranks(xs):
    order = sorted(xs)
    first, last = {}, {}
    for i, x in enumerate(order):
        first.setdefault(x, i)
        last[x] = i
    return [(first[x] + last[x]) / 2 for x in xs]


def correlation(xs, ys):
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    top = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    under = sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return top / under if under else 0.0


def leftover(ys, xs):
    """What is left of ys after a straight-line fit on xs."""
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    spread = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / spread if spread else 0.0
    return [y - my - slope * (x - mx) for x, y in zip(xs, ys)]


def which_side_paid(rows, cfg):
    """Did boats further right take less time than their regatta standing predicts?

    `rows` are (mean offset right, leg seconds, overall rank). Shuffling says how
    often a link this strong turns up by chance.
    """
    out = dict(status="unknown", side=None, boats=len(rows), link=None, chance=None)
    if len(rows) < cfg["minimum_boats"]:
        return dict(out, reason="too few boats with a full track and a regatta result")
    offset, taken, standing = (ranks(list(x)) for x in zip(*rows))
    x, y = leftover(offset, standing), leftover(taken, standing)
    link = correlation(x, y)
    rng, hits = random.Random(1), 0
    for _ in range(cfg["permutations"]):
        rng.shuffle(y)
        hits += abs(correlation(x, y)) >= abs(link)
    chance = (hits + 1) / (cfg["permutations"] + 1)
    out.update(link=link, chance=chance)
    if chance > cfg["clear_probability"]:
        return dict(out, status="not_clear", reason="neither side was clearly faster once regatta standing is allowed for")
    return dict(out, status="clear", side="right" if link < 0 else "left", reason=None)


def long_tack(start, mark, axis, modes, cfg):
    """Which tack the route needs more of, from a typical start of the leg."""
    offsets = {("starboard" if (o := (m - axis + 180) % 360 - 180) < 0 else "port"): o for m in modes}
    past, other = past_layline(sub(mark, start), axis + offsets["starboard"], axis + offsets["port"])
    need = {"starboard": -past, "port": other}
    if min(need.values()) < 0:
        return dict(side=None, share=None, need_m=need)
    side = max(need, key=need.get)
    share = need[side] / sum(need.values())
    return dict(side=side if share >= cfg["long_tack_share"] else None, share=share, need_m=need)


def share_on(parts, side, a, b):
    """Share of port and starboard time in [a, b) spent on `side`."""
    held = {"port": 0, "starboard": 0}
    for p in parts:
        if p[2] in held:
            held[p[2]] += max(0, min(p[1], b) - max(p[0], a))
    return held[side] / sum(held.values()) if sum(held.values()) else None


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    standing = {m["tracker_sail"]: m["overall_rank"] for m in cohorts["results"] if m["overall_rank"] is not None}
    legs, rows, typical = [], [], []
    for leg in sorted(refs):
        if refs[leg]["turn_label"] != "tack" or len(controls[leg]["marks"]) != 1:
            continue
        mark, spans = marks[controls[leg]["marks"][0]], {}
        for boat, *_ in work[leg]:
            spans[boat["sail"]] = tuple(nodes[f"{boat['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg))
        begin = [p[0] for s, (a, _) in spans.items() if (p := boats[s].at(a))]
        finish = [p[0] for s, (_, b) in spans.items() if (p := mark.at(b))]
        if not begin or not finish:
            continue
        # One line for everyone: from the middle of where boats began the leg to the mark.
        start, top = (tuple(median(p[i] for p in x) for i in (0, 1)) for x in (begin, finish))
        plan = long_tack(start, top, refs[leg]["axis_deg"], refs[leg]["modes_deg"], cfg)
        found = []
        for boat, node, parts, _ in work[leg]:
            a, b = spans[boat["sail"]]
            half = (a + b) // 2
            found.append(dict(sail=boat["sail"], source_id=boat["source_id"], leg=leg, leg_id=node["id"],
                              leg_seconds=(b - a) / SEC, **track_side(boats[boat["sail"]], a, b, start, top, cfg),
                              long_first=share_on(parts, plan["side"], a, half) if plan["side"] else None,
                              long_second=share_on(parts, plan["side"], half, b) if plan["side"] else None))
        rows += found
        paid = which_side_paid([(r["mean_offset_m"], r["leg_seconds"], standing[r["sail"]]) for r in found
                                if r["supported"] and r["sail"] in standing], cfg)
        legs.append(dict(leg=leg, line_deg=degrees(atan2(*sub(top, start))) % 360, line_m=norm(sub(top, start)),
                         long_tack=plan, paid=paid))
        for name in ("fleet", *COHORTS):
            names = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
            seen = [r for r in found if r["supported"] and (names is None or r["sail"] in names)]
            middle = lambda xs: median(xs) if len(xs := [x for x in xs if x is not None]) >= cfg["minimum_group"] else None
            typical.append(dict(leg=leg, group=name, boats=sorted(r["sail"] for r in seen),
                                right_share=middle([r["seconds"]["right"] / sum(r["seconds"].values()) for r in seen]),
                                left_share=middle([r["seconds"]["left"] / sum(r["seconds"].values()) for r in seen]),
                                **{k: middle([r[k] for r in seen]) for k in ("mean_offset_m", "long_first", "long_second")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Left and right are looking at the windward mark, from one middle line for the whole fleet.",
                    "Whether a side paid is a link across the fleet in one race, after allowing for regatta standing. "
                    "It does not prove the side itself was faster.",
                    "The long tack is worked out from the fleet's average courses over the leg. A wind shift during the "
                    "leg can change which tack was the long one."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                legs=legs, typical=typical, boat_legs=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
