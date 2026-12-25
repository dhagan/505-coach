"""T29 for runs: when and where each boat gybed, which side of the run it sailed, and whether a side paid.

Port and starboard gybe come from which of the fleet's two downwind courses a boat
is on. Left and right are looking downwind at the leeward mark or gate.
"""
import json
from math import atan2, degrees, isfinite
from pathlib import Path
from statistics import median

from .courseside import right_of, share_on, track_side, which_side_paid
from .gate import SEC, digest, dot, norm, sub
from .laylines import past_layline
from .maneuvers import wrap
from .race_inputs import run
from .tacks import PARTS, fleet_shift, sailing, shift_at, side_of, split_tacks

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "gybes-defaults.json"
SCHEMA = "gybes-1"
METHOD = "run-middle-line-1"
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "gybes-config-1":
        raise ValueError("invalid gybes configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("gybe thresholds must be positive numbers")
    if (type(cfg["permutations"]) is not int or max(cfg["minimum_support"], cfg["clear_probability"]) > 1
            or not .5 < cfg["long_gybe_share"] < 1):
        raise ValueError("gybe threshold out of range")
    return cfg, digest(path or DEFAULTS)


def middle(marks, t):
    """Middle of the leeward mark or gate at a time."""
    seen = [m.at(t) for m in marks]
    return None if None in seen else tuple(sum(p[0][i] for p in seen) / len(seen) for i in (0, 1))


def long_gybe(start, mark, axis, modes, cfg):
    """Which gybe the route needs more of, from a typical start of the run."""
    course = {side_of(wrap(m - axis), "gybe"): m for m in modes}
    past, port = past_layline(sub(mark, start), course["starboard"], course["port"])
    need = {"port": port, "starboard": -past}
    if min(need.values()) < 0:
        return dict(side=None, share=None, need_m=need)
    side = max(need, key=need.get)
    share = need[side] / sum(need.values())
    return dict(side=side if share >= cfg["long_gybe_share"] else None, share=share, need_m=need)


def gybes(path, holds, found, start, mark, cfg):
    """Every change of gybe between two held courses, with its time and place on the run.

    `found` are this boat's detected gybes on the leg. A change with none is a slow
    gybe, or one hidden by a gap; its time is the middle of the stretch between.
    """
    line, out = sub(mark, start), []
    for a, b in zip(holds, holds[1:]):
        lo, hi = a[-1][1], b[0][0]
        turn = next((m for m in found if m["phases"] and m["phases"]["execution"]["start_us"] <= hi
                     and lo <= m["phases"]["execution"]["end_us"]), None)
        if turn:
            x = turn["phases"]["execution"]
            lo, hi = x["start_us"], x["end_us"]
        t = (lo + hi) // 2
        here = path.at(t)
        offset = right_of(here[0], start, mark) if here else None
        out.append(dict(onto=b[0][2], utc_us=t, between_us=[lo, hi], maneuver_id=turn["id"] if turn else None,
                        progress=dot(sub(here[0], start), line) / dot(line, line) if here else None, offset_m=offset,
                        side=None if offset is None else "middle" if abs(offset) < cfg["middle_m"] else
                        "right" if offset > 0 else "left"))
    return out


def shift_test(sailed, ref, beats, tacks_cfg):
    """Could headers and lifts be read on this run? The beat's own two-sided test, applied downwind.

    `beats` are (axis, supported shift) of the beats, to compare minutes both were sailed.
    """
    shift = fleet_shift(sailed, {**ref, "turn_label": "tack"}, tacks_cfg)
    r, step = shift["agreement"], tacks_cfg["shift_step_s"] * SEC
    reason = shift["reason"]
    if r is not None and r <= -tacks_cfg["shift_minimum_agreement"]:
        reason = ("port and starboard boats came lower or higher together, which is a change of angle to the wind and "
                  "hides any change of wind direction")
    apart = [dict(utc_us=p["utc_us"], degrees=wrap(ref["axis_deg"] + p["axis_offset_deg"] + 180 - axis - up))
             for p in shift["points"] for axis, beat in beats if (up := shift_at(beat, p["utc_us"], step)) is not None]
    return dict(status=shift["status"], reason=reason, agreement=r, points=shift["points"], against_beat=apart)


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    standing = {m["tracker_sail"]: m["overall_rank"] for m in cohorts["results"] if m["overall_rank"] is not None}
    sailed = {leg: [[p for p in parts if p[:2] in clear] for _, _, parts, clear in work[leg]] for leg in refs}
    beats = [(refs[k]["axis_deg"], s) for k in sorted(refs) if refs[k]["turn_label"] == "tack"
             and (s := fleet_shift(sailed[k], refs[k], tacks_cfg))["status"] == "supported"]
    legs, rows, typical = [], [], []
    for leg in sorted(refs):
        if refs[leg]["turn_label"] != "gybe":
            continue
        ends, spans = [marks[m] for m in controls[leg]["marks"]], {}
        for boat, *_ in work[leg]:
            spans[boat["sail"]] = tuple(nodes[f"{boat['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg))
        begin = [p[0] for s, (a, _) in spans.items() if (p := boats[s].at(a))]
        finish = [p for _, b in spans.values() if (p := middle(ends, b))]
        if not begin or not finish:
            continue
        # One line for everyone: from the middle of where boats began the run to the mark or middle of the gate.
        start, bottom = (tuple(median(p[i] for p in x) for i in (0, 1)) for x in (begin, finish))
        plan = long_gybe(start, bottom, refs[leg]["axis_deg"], refs[leg]["modes_deg"], cfg)
        found = []
        for boat, node, parts, _ in work[leg]:
            sail = boat["sail"]
            a, b = spans[sail]
            half, path, holds = (a + b) // 2, boats[sail], split_tacks(parts, tacks_cfg)
            turns = gybes(path, holds, [m for m in maneuvers["maneuvers"] if m["sail"] == sail and m["leg"] == leg
                                        and m["type"] == "gybe"], start, bottom, cfg)
            found.append(dict(
                sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"], leg_seconds=(b - a) / SEC,
                **track_side(path, a, b, start, bottom, cfg),
                gybe_seconds={k: sum(p[1] - p[0] for p in parts if p[2] == k) / SEC for k in PARTS},
                holds=[dict(side=h[0][2], start_us=h[0][0], end_us=h[-1][1], seconds=sum(p[1] - p[0] for p in h) / SEC,
                            metres=sum(p[4] for p in h)) for h in holds],
                gybes=turns, gybe_count=len(turns), first_gybe_s=(turns[0]["utc_us"] - a) / SEC if turns else None,
                long_first=share_on(parts, plan["side"], a, half) if plan["side"] else None,
                long_second=share_on(parts, plan["side"], half, b) if plan["side"] else None))
        rows += found
        ranked = [r for r in found if r["supported"] and r["sail"] in standing]
        test = lambda key: which_side_paid([(r[key], r["leg_seconds"], standing[r["sail"]]) for r in ranked
                                            if r[key] is not None], cfg)
        # A boat that stays on one side also gybes less, so the side is tried again among boats with equal gybes.
        counts = [r["gybe_count"] for r in ranked]
        usual = min(set(counts), key=lambda c: (-counts.count(c), c)) if counts else None
        equal = which_side_paid([(r["mean_offset_m"], r["leg_seconds"], standing[r["sail"]]) for r in ranked
                                 if r["gybe_count"] == usual], cfg)
        order = test("long_first")
        order["side"] = {"right": "long_gybe_first", "left": "long_gybe_later", None: None}[order["side"]]
        if order["status"] == "not_clear":
            order["reason"] = "sailing the long gybe first made no clear difference once regatta standing is allowed for"
        elif not plan["side"]:
            order["reason"] = "neither gybe was clearly the longer one"
        legs.append(dict(leg=leg, line_deg=degrees(atan2(*sub(bottom, start))) % 360, line_m=norm(sub(bottom, start)),
                         ends_at=controls[leg]["marks"], long_gybe=plan, paid=test("mean_offset_m"),
                         paid_equal_gybes=dict(equal, gybe_count=usual), long_first_paid=order,
                         shift_test=shift_test(sailed[leg], refs[leg], beats, tacks_cfg)))
        for name in ("fleet", *COHORTS):
            names = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
            seen = [r for r in found if r["supported"] and (names is None or r["sail"] in names)]
            mid = lambda xs: median(xs) if len(xs := [x for x in xs if x is not None]) >= cfg["minimum_group"] else None
            share = lambda r, k: r[k] / t if (t := r["port"] + r["starboard"]) else None
            typical.append(dict(leg=leg, group=name, boats=sorted(r["sail"] for r in seen),
                                right_share=mid([r["seconds"]["right"] / sum(r["seconds"].values()) for r in seen]),
                                left_share=mid([r["seconds"]["left"] / sum(r["seconds"].values()) for r in seen]),
                                port_share=mid([share(r["gybe_seconds"], "port") for r in seen]),
                                **{k: mid([r[k] for r in seen]) for k in (
                                    "mean_offset_m", "gybe_count", "first_gybe_s", "long_first", "long_second",
                                    "leg_seconds")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Left and right are looking downwind at the leeward mark or gate, from one middle line for the whole fleet.",
                    "Whether a side paid is a link across the fleet in one race, after allowing for regatta standing. "
                    "It does not prove the side itself was faster.",
                    "A boat that holds one side also gybes less. Where the side stops mattering among boats with the "
                    "same number of gybes, the two cannot be told apart.",
                    "Headers and lifts are not claimed on runs. The test and why it failed are kept with each leg.",
                    "The longer gybe is worked out from the fleet's average courses. A wind shift or a change of sailing "
                    "angle during the run can change it.",
                    "GPS cannot show whether a gybe was for wind, clear air, waves or another boat."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                legs=legs, typical=typical, boat_legs=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
