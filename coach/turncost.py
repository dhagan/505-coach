"""T23: metres and seconds lost in each tack and gybe, against the same boat sailing straight.

The benchmark is the boat's own progress up or down the wind just before and just
after the turn. The same sum done where nobody turned shows how much is noise.
"""
from collections import defaultdict
import json
from math import cos, isfinite, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, digest, dot, sub
from .race_inputs import run
from .tacks import sailing

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "turncost-defaults.json"
SCHEMA = "turncost-1"
METHOD = "own-progress-before-after-1"
COHORTS = ("race", "overall")
KINDS = ("tack", "gybe")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "turncost-config-1":
        raise ValueError("invalid turn-cost configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("turn-cost thresholds must be positive numbers")
    if cfg["minimum_benchmark_s"] > cfg["benchmark_s"]:
        raise ValueError("turn-cost threshold out of range")
    return cfg, digest(path or DEFAULTS)


def supported(path, a, b):
    knots = [a, *path.knots(a, b), b]
    return all(path.covers(x, y) for x, y in zip(knots, knots[1:]))


def cost(path, turn, limits, busy, axis, cfg):
    """Progress missed around `turn` (start, end), staying inside `limits` and clear of `busy` spans."""
    out = dict(status="unknown", reason=None, window_us=None, lost_m=None, lost_s=None, before_mps=None, after_mps=None)
    a, b = turn[0] - cfg["before_turn_s"] * SEC, turn[1] + cfg["after_turn_s"] * SEC
    lo = max([limits[0], *(e for _, e in busy if e <= turn[0])])
    hi = min([limits[1], *(s for s, _ in busy if s >= turn[1])])
    x, y = max(lo, a - cfg["benchmark_s"] * SEC), min(hi, b + cfg["benchmark_s"] * SEC)
    least = cfg["minimum_benchmark_s"] * SEC
    if a - x < least or y - b < least:
        return dict(out, reason="too close to another turn, or to a mark, to know the boat's normal progress")
    if not supported(path, x, y):
        return dict(out, reason="GPS is missing near the turn")
    ahead = sin(radians(axis)), cos(radians(axis))
    gain = lambda s, t: dot(sub(path.at(t)[0], path.at(s)[0]), ahead)
    before, after = gain(x, a) / ((a - x) / SEC), gain(b, y) / ((y - b) / SEC)
    if before <= 0 or after <= 0:
        return dict(out, reason="the boat was not making progress before or after")
    middle = (turn[0] + turn[1]) / 2
    due = (before * (middle - a) + after * (b - middle)) / SEC
    lost = due - gain(a, b)
    return dict(out, status="measured", window_us=[a, b], lost_m=lost, lost_s=lost / ((before + after) / 2),
                before_mps=before, after_mps=after)


def noise(path, limits, busy, axis, seconds, cfg):
    """The same sum on straight sailing, at places at least one full window apart."""
    half = (cfg["before_turn_s"] + cfg["after_turn_s"] + seconds + 2 * cfg["benchmark_s"]) * SEC
    out, edges = [], [limits[0], *(t for s in sorted(busy) for t in s), limits[1]]
    for lo, hi in zip(edges[::2], edges[1::2]):
        t = lo
        while t + half <= hi:
            at = t + (cfg["benchmark_s"] + cfg["before_turn_s"]) * SEC
            r = cost(path, (at, at + seconds * SEC), (t, t + half), [], axis, cfg)
            if r["status"] == "measured":
                out.append(r["lost_m"])
            t += half
    return out


def turn_facts(m, axis, kind):
    x, before = m["phases"], (m["course_before_deg"] - axis + 180) % 360 - 180
    onto = "starboard" if (before > 0) == (kind == "tack") else "port"
    return dict(onto=onto, entry_mps=x["entry"]["mean_speed_mps"], slowest_mps=min(p["minimum_speed_mps"] for p in x.values()),
                exit_mps=x["recovery"]["mean_speed_mps"], turn_seconds=x["execution"]["seconds"],
                turn_deg=abs(m["course_change_deg"]),
                turn_rate_deg_s=abs(m["course_change_deg"]) / x["execution"]["seconds"])


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    spans, mine = defaultdict(list), defaultdict(list)
    for m in maneuvers["maneuvers"]:
        spans[m["sail"]].append((m["start_us"], m["end_us"]))
        if m.get("type") in KINDS and m["phases"] and m["leg"]:
            mine[m["sail"], m["leg"]].append(m)
    rows, straight = [], defaultdict(list)
    for leg in sorted(refs):
        kind, axis = refs[leg]["turn_label"], refs[leg]["axis_deg"]
        if kind is None:
            continue
        for boat, node, _, _ in work[leg]:
            sail = boat["sail"]
            limits = tuple(nodes[f"{boat['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg))
            busy = sorted((max(a, limits[0]), min(b, limits[1])) for a, b in spans[sail]
                          if a < limits[1] and b > limits[0])
            joined = []
            for s in busy:
                if joined and s[0] <= joined[-1][1]:
                    joined[-1] = (joined[-1][0], max(joined[-1][1], s[1]))
                else:
                    joined.append(s)
            straight[kind] += noise(boats[sail], limits, joined, axis, 6, cfg)
            for m in sorted(mine[sail, leg], key=lambda m: m["start_us"]):
                if m["type"] != kind:
                    continue
                turn = m["phases"]["execution"]["start_us"], m["phases"]["execution"]["end_us"]
                others = [s for s in spans[sail] if s != (m["start_us"], m["end_us"])]
                rows.append(dict(id=m["id"], sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"],
                                 kind=kind, start_us=turn[0], end_us=turn[1],
                                 ordinals=[m["phases"]["entry"]["ordinals"][0], m["phases"]["recovery"]["ordinals"][-1]],
                                 **turn_facts(m, axis, kind), **cost(boats[sail], turn, limits, others, axis, cfg)))
    spread = {}
    for kind in KINDS:
        x = straight[kind]
        mid = median(x) if x else None
        spread[kind] = dict(samples=len(x), middle_m=mid,
                            spread_m=1.4826 * median(abs(v - mid) for v in x) if x else None)
    typical = []
    members = {n: {m["tracker_sail"] for m in cohorts[n]} for n in COHORTS}
    for kind in KINDS:
        for name in ("fleet", *COHORTS):
            for onto in (None, "port", "starboard"):
                each = defaultdict(list)
                for r in rows:
                    if (r["kind"] == kind and r["status"] == "measured" and onto in (None, r["onto"])
                            and (name == "fleet" or r["sail"] in members[name])):
                        each[r["sail"]].append(r)
                # One value per boat first, so boats that turned often do not count more.
                per = [{k: median(r[k] for r in v) for k in ("lost_m", "lost_s", "slowest_mps", "turn_rate_deg_s")}
                       for v in each.values()]
                enough = len(per) >= cfg["minimum_group"]
                typical.append(dict(kind=kind, group=name, onto=onto, boats=sorted(each), turns=sum(map(len, each.values())),
                                    **{k: median(p[k] for p in per) if enough else None
                                       for k in ("lost_m", "lost_s", "slowest_mps", "turn_rate_deg_s")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "The loss is progress up or down the estimated wind that was missed, compared with this boat just "
                    "before and after the turn. It does not say whether the turn was worth making.",
                    "A wind change during the turn looks like a gain or a loss.",
                    "Turns inside a mark rounding are not included."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                noise=spread, typical=typical, turns=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
