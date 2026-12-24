"""T25: place at each mark, places gained on each leg, and where within the leg they changed."""
import json
from math import cos, isfinite, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, digest, norm, sub
from .maneuvers import USABLE
from .race_inputs import run

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "places-defaults.json"
SCHEMA = "places-1"
METHOD = "ladder-passage-1"
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "places-config-1":
        raise ValueError("invalid places configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) is not int or not isfinite(val) or val < 2):
            raise ValueError("places thresholds must be whole numbers of 2 or more")
    return cfg, digest(path or DEFAULTS)


def order(times):
    """Place of every boat by time; equal times share a place."""
    ranked = sorted(times.values())
    return {s: 1 + ranked.index(t) for s, t in times.items()}


def passages(path, a, b, along, levels):
    """When the boat first got as far as each level in [a, b]; None where GPS is missing then.

    A level already behind the boat at `a` counts as reached at `a`.
    """
    out, k = [], 0
    knots = [a, *path.knots(a, b), b]
    first = path.at(a)
    if first is None:
        return [None] * len(levels)
    while k < len(levels) and along(first[0]) >= levels[k]:
        out.append(a)
        k += 1
    lost = False
    for x, y in zip(knots, knots[1:]):
        if k == len(levels):
            break
        if not path.covers(x, y):
            lost = True                      # it may have passed some levels unseen
            continue
        p, q = along(path.at(x)[0]), along(path.at(y)[0])
        if lost:
            while k < len(levels) and p >= levels[k]:
                out.append(None)
                k += 1
            lost = False
        while k < len(levels) and q >= levels[k]:
            out.append(round(x + (y - x) * (levels[k] - p) / (q - p)))
            k += 1
    return out + [None] * (len(levels) - k)


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    refs = {r["leg"]: r for r in maneuvers["leg_references"]}
    fleet = {n["sail"]: n for n in nodes.values() if n["type"] == "boat"}
    names = {n["index"]: n["name"] for n in nodes.values() if n["type"] == "control_point"}
    last = max(names)
    when = {k: {s: e["utc_us"] for s, n in fleet.items()
                if (e := nodes.get(f"{n['id']}/event/{k}")) and e["utc_us"] is not None
                and e.get("status") != "isolated"} for k in names}
    # Boats leave a gate start at different times, so the order there is not a place.
    controls = [dict(control=k, name=names[k], boats=len(when[k])) for k in range(1, last + 1)]
    at_mark = {k: order(when[k]) for k in range(1, last + 1)}
    legs, rows = [], []
    for leg in range(1, last + 1):
        spans = {s: (when[leg - 1][s], when[leg][s]) for s, n in fleet.items()
                 if s in when[leg - 1] and s in when[leg] and nodes[f"{n['id']}/leg/{leg}"]["status"] in USABLE}
        info = dict(leg=leg, boats=len(spans), status="unknown", ladder=None, dropped=[], steps=[],
                    reason="too few boats with a time at both ends")
        legs.append(info)
        if len(spans) < cfg["minimum_boats"]:
            continue
        ends = {s: (boats[s].at(a), boats[s].at(b)) for s, (a, b) in spans.items()}
        known = [e for e in ends.values() if None not in e]
        if not known:
            info["reason"] = "no boat has GPS at both ends"
            continue
        begin, finish = (tuple(median(e[i][0][j] for e in known) for j in (0, 1)) for i in (0, 1))
        # Rungs lie across the wind on beats and runs, and across the leg elsewhere.
        if refs[leg]["turn_label"]:
            angle, ladder = radians(refs[leg]["axis_deg"]), "wind"
            ahead = (sin(angle), cos(angle))
        else:
            line, ladder = sub(finish, begin), "leg"
            ahead = (line[0] / norm(line), line[1] / norm(line))
        along = lambda p: p[0] * ahead[0] + p[1] * ahead[1]
        low, high = along(begin), along(finish)
        if high <= low:
            info["reason"] = "the leg makes no progress along its ladder"
            continue
        levels = [low + (high - low) * k / cfg["steps"] for k in range(1, cfg["steps"])]
        passed = {s: passages(boats[s], a, b, along, levels) for s, (a, b) in spans.items()}
        whole = {s: [spans[s][0], *p, spans[s][1]] for s, p in passed.items() if None not in p}
        info.update(status="measured", reason=None, ladder=ladder, length_m=high - low,
                    dropped=sorted(set(spans) - set(whole)))
        # Both ends and every rung rank the same boats, so a change is never a boat appearing.
        both = [order({s: spans[s][i] for s in spans}) for i in (0, 1)]
        inside = [order({s: t[k] for s, t in whole.items()}) for k in range(cfg["steps"] + 1)] if whole else []
        split = [{s: (t[k + 1] - t[k]) / SEC for s, t in whole.items()} for k in range(cfg["steps"])]
        split_place = [order(x) for x in split]
        info["steps"] = [dict(step=k + 1, boats=len(whole), fastest=min(x, key=lambda s: (x[s], s)), seconds=min(x.values()))
                         for k, x in enumerate(split) if x]
        for s in sorted(spans):
            has = s in whole
            rows.append(dict(sail=s, source_id=fleet[s]["source_id"], leg=leg, leg_id=f"{fleet[s]['id']}/leg/{leg}",
                             compared=len(spans), place_before=both[0][s] if leg > 1 else None, place_after=both[1][s],
                             gained=both[0][s] - both[1][s] if leg > 1 else None,
                             ladder_places=[None if leg == 1 and k == 0 else o[s] for k, o in enumerate(inside)] if has else None,
                             ladder_us=whole[s] if has else None,
                             step_places=[o[s] for o in split_place] if has else None, step_boats=len(whole)))
    marks_out = [dict(sail=s, source_id=fleet[s]["source_id"], control=k, place=at_mark[k][s], boats=len(at_mark[k]),
                      utc_us=when[k][s]) for s in sorted(fleet) for k in at_mark if s in at_mark[k]]
    typical = []
    for name in COHORTS:
        sails = {m["tracker_sail"] for m in cohorts[name]}
        for leg in range(2, last + 1):
            seen = [r for r in rows if r["leg"] == leg and r["sail"] in sails]
            typical.append(dict(leg=leg, group=name, boats=sorted(r["sail"] for r in seen),
                                gained=median(r["gained"] for r in seen) if len(seen) >= cfg["minimum_group"] else None))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Places count only boats with a GPS time at that mark, so they can differ a little from the official ones.",
                    "Between marks, a place is the order in which boats first reached the same rung across the course. "
                    "On a beat, a boat out to the side can look ahead and still have further to sail.",
                    "The order at the gate start is not a place, because boats start at different times."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                controls=controls, legs=legs, typical=typical, mark_places=marks_out, boat_legs=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
