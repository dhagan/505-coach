"""T10a: candidate leg boundaries and a readable, source-linked event graph.

Boundaries are geometric candidates from observed boat and mark tracks. They are
not official roundings, and legs are named by course marks, never by wind.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
from statistics import median

from bisect import bisect_left, bisect_right

from .course_context import course_route, extract
from .gate import (SEC, analyze, build_paths, digest, dot, lerp, moving_segment_crossings,
                   mul, norm, partition, sub)
from .gate import read_config as read_gate_config
from .races import source_of, start_time
from .storage_benchmark import load_observations, micros

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "legs-defaults.json"
SCHEMA = "leg-event-graph-1"
NO_APPROACH = "no supported approach in course order"
METHOD = "ordered-mark-passage-2"


def read_config(path=None):
    raw = Path(path or DEFAULTS).read_bytes()
    cfg = json.loads(raw)
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "legs-config-1":
        raise ValueError("invalid legs configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("leg thresholds must be positive numbers")
    if not cfg["earliest_share"] < 1 < cfg["latest_share"]:
        raise ValueError("leg time shares must lie either side of 1")
    return cfg, hashlib.sha256(raw).hexdigest()


def full_course(raw, **source):
    """Whole-race mark observations plus the ordered route.

    The file's identity is looked up unless the caller states it.
    """
    source = source or source_of(raw)
    meta = json.loads(raw)["metadata"]
    when = lambda text: datetime.fromisoformat(text.replace("Z", "+00:00"))
    signal, lo, hi = when(start_time(meta)[0]), when(meta["raceTrackingStartTime"]), when(meta["raceTrackingEndTime"])
    if not lo <= signal <= hi:
        raise ValueError("viewer signal outside tracking interval")
    controls = course_route(raw)
    names = tuple(dict.fromkeys(m for c in controls for m in c["marks"]))
    course = extract(raw, names=names, before_s=int((signal - lo).total_seconds()),
                     after_s=int((hi - signal).total_seconds()), **source)
    return course, controls


class StaticMark:
    """Viewer-declared static mark: one observation, held for the whole race."""
    def __init__(self, path):
        if len({r[1] for r in path.rows}) != 1:
            raise ValueError("static mark must have exactly one position")
        self.source_id, self.row = path.source_id, path.rows[0]

    def at(self, t):
        return self.row[1], [self.row[2]]

    def covers(self, a, b):
        return b > a

    def knots(self, a, b):
        return []


def close_windows(boat, marks, lo, hi, reach):
    """Boat edges that could come within `reach` of the marks' common box.

    Interpolated positions stay inside the box of their surrounding observations,
    so a skipped edge provably cannot contain a passage.
    """
    for i in range(max(0, bisect_right(boat.times, lo) - 1), bisect_left(boat.times, hi)):
        if i + 1 >= len(boat.rows):
            break
        a, b = boat.rows[i], boat.rows[i + 1]
        near = []
        for m in marks:
            if isinstance(m, StaticMark):
                near.append(m.row[1])
            else:
                near += [r[1] for r in m.rows[max(0, bisect_right(m.times, a[0]) - 1):
                                              bisect_left(m.times, b[0]) + 1]]
        if near and all(min(a[1][k], b[1][k]) - reach <= max(p[k] for p in near) and
                        max(a[1][k], b[1][k]) + reach >= min(p[k] for p in near) for k in (0, 1)):
            yield max(lo, a[0]), min(hi, b[0])


def refs(*points):
    return sorted({o for p in points for o in p[1]})


def intervals(paths, windows):
    for lo, hi in windows:
        knots = partition(paths, lo, hi)
        yield from zip(knots, knots[1:])


def mark_passages(boat, mark, lo, hi, cfg, radius=None, returns=False):
    """Local minima of boat/mark distance; nearby minima are one passage, timed at the closest.

    With `returns`, the other minima of a passage follow it, marked `returned`. Where two marks
    are close together a boat can pass one, round the other and come back within one passage.
    """
    radius = radius or cfg["mark_passage_radius_m"]
    segments = []
    for a, b in intervals([boat, mark], close_windows(boat, [mark], lo, hi, radius)):
        if not (boat.covers(a, b) and mark.covers(a, b)):
            continue
        pa, pb, ma, mb = boat.at(a), boat.at(b), mark.at(a), mark.at(b)
        r0, r1 = sub(pa[0], ma[0]), sub(pb[0], mb[0])
        v = sub(r1, r0)
        q = max(0, min(1, -dot(r0, v) / dot(v, v))) if dot(v, v) > 0 else 0
        dist = norm(lerp(r0, r1, q))
        if dist <= radius:
            segments.append(dict(utc_us=round(a + q * (b - a)), distance_m=dist, bracket_us=[a, b],
                                 boat_ordinals=refs(pa, pb),
                                 marks=[dict(source_id=mark.source_id, ordinals=refs(ma, mb))]))
    clusters = []
    for s in segments:
        if clusters and s["utc_us"] - clusters[-1][-1]["utc_us"] <= cfg["same_passage_window_s"] * SEC:
            clusters[-1].append(s)
        else:
            clusters.append([s])
    def turning(s):
        # A minimum at the edge of support is a truncated approach, not a passage.
        before, after = s["utc_us"] - SEC // 4, s["utc_us"] + SEC // 4
        sides = [(boat.at(t), mark.at(t)) for t in (before, after)]
        return (before >= lo and after <= hi and all(p and m for p, m in sides)
                and all(norm(sub(p[0], m[0])) >= s["distance_m"] - 1e-3 for p, m in sides))

    out = []
    for c in clusters:
        best = min(c, key=lambda s: (s["distance_m"], s["utc_us"]))
        if turning(best):
            out.append(best)
        if returns:
            seen = {best["utc_us"]}
            for s in c:
                if s["utc_us"] not in seen and turning(s):
                    seen.add(s["utc_us"])
                    out.append(dict(s, returned=True))
    return out


def line_passages(boat, marks, origin, lo, hi, cfg):
    """Crossings of a moving two-mark line, in the direction away from `origin`."""
    one, two = marks
    tol = cfg["line_endpoint_tolerance_m"]
    out = []
    for a, b in intervals([boat, one, two, *origin], close_windows(boat, marks, lo, hi, tol)):
        if not all(p.covers(a, b) for p in (boat, one, two)):
            continue
        ba, bb, oa, ob, ta, tb = (p.at(t) for p in (boat, one, two) for t in (a, b))
        speed = norm(sub(bb[0], ba[0])) / ((b - a) / SEC)
        if speed < cfg["minimum_crossing_speed_mps"]:
            continue
        prior = [p.at(a) for p in origin]
        if not all(prior):
            continue
        frm = mul((sum(p[0][0] for p in prior), sum(p[0][1] for p in prior)), 1 / len(prior))
        axis = sub(lerp(oa[0], ta[0], .5), frm)
        for hit in moving_segment_crossings((0, 0), sub(ta[0], oa[0]), sub(tb[0], ob[0]),
                                            sub(ba[0], oa[0]), sub(bb[0], ob[0]), axis,
                                            cfg["minimum_line_length_m"], -tol):
            along, length = hit["distance_along_gate_m"], hit["gate_length_m"]
            out.append(dict(utc_us=round(a + hit["fraction"] * (b - a)), bracket_us=[a, b],
                            distance_m=max(0.0, -along, along - length), along_line_m=along,
                            line_length_m=length, nearest_mark_index=int(along > length / 2),
                            boat_ordinals=refs(ba, bb),
                            marks=[dict(source_id=m.source_id, ordinals=refs(x, y))
                                   for m, x, y in ((one, oa, ob), (two, ta, tb))]))
    return out


def gate_passages(boat, control, marks, origin, lo, hi, cfg):
    """Line crossings, plus close roundings of one gate mark that never reach the line.

    GPS and tracker offsets can leave a tight rounding a few metres short of the
    line. Such an approach is used only when no crossing belongs to that passage.
    """
    found = [dict(c, basis="line_crossing", nearest_mark=control["marks"][c.pop("nearest_mark_index")])
             for c in line_passages(boat, marks, origin, lo, hi, cfg)]
    window = cfg["same_passage_window_s"] * SEC
    close = sorted((dict(p, basis="close_mark_approach", nearest_mark=name)
                    for name, m in zip(control["marks"], marks)
                    for p in mark_passages(boat, m, lo, hi, cfg, cfg["line_endpoint_tolerance_m"])),
                   key=lambda p: (p["distance_m"], p["utc_us"]))
    for p in close:
        if all(abs(p["utc_us"] - f["utc_us"]) > window for f in found):
            found.append(p)
    return sorted(found, key=lambda p: p["utc_us"])


def order_passages(candidates, after):
    """Longest strictly ordered chain through the course.

    Ties take the closest pass of each passage, then the earliest marks of the course,
    because a boat that retired sailed the first marks and not the last, then the earliest
    times. Returns one candidate or None per control point, so a missed detection stays
    unresolved and cannot shift a later lap's passage onto an earlier mark.
    """
    chains = [((0, 0, 0, 0), (), after)]  # (minus matched, returns, summed place, summed time), choices, last time
    for place, options in enumerate(candidates):
        grown = [(k, ch + (None,), t) for k, ch, t in chains]
        for c in options:
            worth = (-1, int(c.get("returned", False)), place, c["utc_us"])
            for k, ch, t in chains:
                if c["utc_us"] > t:
                    grown.append((tuple(x + y for x, y in zip(k, worth)), ch + (c,), c["utc_us"]))
        # For each end time only the best chain can matter downstream.
        best = {}
        for g in grown:
            if g[2] not in best or g[0] < best[g[2]][0]:
                best[g[2]] = g
        chains = list(best.values())
    return list(min(chains, key=lambda g: g[0])[1])


def usual_times(all_events, controls, opening, cfg):
    """Middle seconds from the gate opening to each control, or None where few boats were seen."""
    out = []
    for i in range(len(controls)):
        seen = [(e[i]["utc_us"] - opening) / SEC for e in all_events if e[i]["status"] == "candidate"]
        out.append(median(seen) if len(seen) >= cfg["minimum_fleet"] else None)
    return out


def possible(options, usual, opening, cfg):
    """Drop passes far too early or late, beside the fleet's middle time, to belong to the race."""
    return [o if u is None else [p for p in o if cfg["earliest_share"] * u <= (p["utc_us"] - opening) / SEC
                                 <= cfg["latest_share"] * u] for o, u in zip(options, usual[1:])]


def sailed(path, a, b):
    """Supported ground distance and the fraction of the interval it covers."""
    knots = partition([path], a, b)
    metres = covered = 0
    for x, y in zip(knots, knots[1:]):
        if path.covers(x, y):
            metres += norm(sub(path.at(y)[0], path.at(x)[0]))
            covered += y - x
    return metres, covered / (b - a)


def approach_reason(boat, marks, lo, hi, radius):
    """Distinguish a data gap at the mark from never having been near it."""
    for t, xy, _, valid in boat.rows:
        if lo < t < hi and valid:
            for m in marks:
                q = m.at(t)
                if q and norm(sub(xy, q[0])) <= radius:
                    return "approach observed but closest point is unsupported or out of sequence"
    return NO_APPROACH


def passages(path, start, controls, marks, opening, end, cfg):
    """Every pass of each control after the start, before any is chosen."""
    lo = start["candidates"][0]["utc_us"] if start["status"] == "candidate" else opening
    options = []
    for prev, c in zip(controls, controls[1:]):
        here = [marks[m] for m in c["marks"]]
        origin = [marks[m] for m in prev["marks"]]
        if c["kind"] == "mark":
            options.append(mark_passages(path, here[0], lo, end, cfg, returns=True))
        elif c is controls[-1]:
            options.append([dict(h, nearest_mark=c["marks"][h.pop("nearest_mark_index")])
                            for h in line_passages(path, here, origin, lo, end, cfg)])
        else:
            options.append(gate_passages(path, c, here, origin, lo, end, cfg))
    return options


def boat_events(sail, path, start, controls, marks, opening, end, cfg, options=None):
    """Ordered boundary events for one boat; unresolved ones keep a reason."""
    first = start["candidates"][0] if start["status"] == "candidate" else None
    begin = dict(control=0, status="unresolved", reason=start["status"], utc_us=None)
    if first:
        begin = dict(control=0, status="provisional_start_proxy", utc_us=first["utc_us"],
                     bracket_us=first["bracket_us"], boat_ordinals=sorted(first["boat_ordinals"]),
                     marks=[dict(source_id=first["guard_source_id"], ordinals=sorted(first["guard_ordinals"])),
                            dict(source_id=first["limit_source_id"], ordinals=sorted(first["limit_ordinals"]))])
    lo = first["utc_us"] if first else opening
    if options is None:
        options = passages(path, start, controls, marks, opening, end, cfg)
    chosen = order_passages(options, lo)
    events = [begin]
    for i, (c, pick, opts) in enumerate(zip(controls[1:], chosen, options)):
        prior = next((p["utc_us"] for p in reversed(chosen[:i]) if p), lo)
        later = next((p["utc_us"] for p in chosen[i + 1:] if p), None)
        whole = [o for o in opts if not o.get("returned")]      # one per passage
        if pick is None:
            events.append(dict(control=c["index"], status="unresolved", utc_us=None, candidate_count=len(whole),
                               reason=approach_reason(path, [marks[m] for m in c["marks"]], prior,
                                                      later or end, cfg["mark_passage_radius_m"])))
            continue
        # Passes after the finish are the sail home and do not make it ambiguous.
        rivals = [o["utc_us"] for o in whole if o is not pick and prior < o["utc_us"]
                  and later is not None and o["utc_us"] < later
                  and not (pick.get("returned") and abs(o["utc_us"] - pick["utc_us"]) <= cfg["same_passage_window_s"] * SEC)]
        events.append(dict(control=c["index"], status="ambiguous" if rivals else "candidate",
                           candidate_count=len(whole), alternatives_us=rivals, **pick))
    # A lone passage with no approach at either neighbour is not evidence of sailing
    # the course: retired boats drift across the gate and finish lines.
    absent = [e["utc_us"] is None and (e["control"] == 0 or e["reason"] == NO_APPROACH) for e in events]
    for i in range(1, len(events)):
        if not absent[i] and events[i]["utc_us"] and absent[i - 1] and (i + 1 == len(events) or absent[i + 1]):
            events[i]["status"] = "isolated"
    return events


def race_key(name):
    """Short race name for node IDs, whose parts are separated by slashes."""
    return name.replace("Race ", "R").replace("/", "-")


def iso(us):
    t = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=us)
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def graph(obs, course, controls, gate_result, gate_cfg, cfg):
    boats, paths = build_paths(obs, course, gate_cfg)
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    marks = {n: StaticMark(p) if n in static else p for n, p in paths.items()}
    primary = [s for s in gate_result["scenarios"] if s.get("primary") and s["status"] == "estimated"]
    if len(primary) != 1:
        raise ValueError("a single primary start scenario is required")
    opening = primary[0]["opening_proxy_utc_us"]
    starts = {b["tracker_sail"]: b for b in primary[0]["boats"]}
    end = course["extraction_end_us"]
    race = race_key(course["race_name"])
    nodes, edges = [], []
    for c in controls:
        nodes.append(dict(id=f"{race}/course/{c['index']}", type="control_point", **c))
    # First every boat by itself, then again without passes the fleet's own times rule out.
    found = {s: passages(p, starts[s], controls, marks, opening, end, cfg) for s, p in boats.items() if p.rows}
    decide = lambda s, options: boat_events(s, boats[s], starts[s], controls, marks, opening, end, cfg, options)
    usual = usual_times([decide(s, o) for s, o in found.items()], controls, opening, cfg)
    for sail in sorted(boats):
        path, key = boats[sail], f"{race}/{sail.replace(' ', '-')}"
        nodes.append(dict(id=key, type="boat", sail=sail, source_id=path.source_id,
                          fixes=len(path.rows)))
        if not path.rows:
            continue
        events = decide(sail, possible(found[sail], usual, opening, cfg))
        for e in events:
            c = controls[e["control"]]
            eid = f"{key}/event/{e['control']}"
            nodes.append(dict(id=eid, type="boundary_event", name=c["name"], **e,
                              utc=iso(e["utc_us"]) if e["utc_us"] else None))
            edges.append(dict(type="sailed_by", source=eid, target=key))
            edges.append(dict(type="at_control", source=eid, target=f"{race}/course/{e['control']}"))
        for a, b in zip(events, events[1:]):
            n = b["control"]
            leg = dict(id=f"{key}/leg/{n}", type="leg", leg=n,
                       name=f"{controls[n - 1]['name']} -> {controls[n]['name']}")
            if a["utc_us"] and b["utc_us"]:
                metres, support = sailed(path, a["utc_us"], b["utc_us"])
                ambiguous = "ambiguous" in (a["status"], b["status"])
                leg.update(status="ambiguous" if ambiguous else "candidate",
                           elapsed_s=(b["utc_us"] - a["utc_us"]) / SEC,
                           supported_distance_m=metres, supported_fraction=support)
            else:
                missing = [controls[e["control"]]["name"] for e in (a, b) if not e["utc_us"]]
                leg.update(status="unresolved", elapsed_s=None, supported_distance_m=None,
                           supported_fraction=None, reason="unresolved boundary: " + ", ".join(missing))
            nodes.append(leg)
            edges.append(dict(type="starts_at", source=leg["id"], target=f"{key}/event/{n - 1}"))
            edges.append(dict(type="ends_at", source=leg["id"], target=f"{key}/event/{n}"))
    return dict(schema_version=SCHEMA, method=METHOD, race=course["race_name"],
                viewer_status=course["viewer_status"], signal_utc_us=gate_result["signal_utc_us"],
                opening_proxy_utc_us=opening, review_status="unreviewed",
                limitations=["Boundaries are geometric candidates, not official roundings.",
                             "Start is the provisional T09 moving-gate proxy.",
                             "Legs are named by marks; no wind direction is implied."],
                config=cfg, nodes=nodes, edges=edges)


def explain(g, sail):
    """Plain-text account of one boat, with the original observations behind it."""
    key = f"{race_key(g['race'])}/{sail.replace(' ', '-')}"
    nodes = {n["id"]: n for n in g["nodes"]}
    if key not in nodes:
        raise ValueError("boat not in event graph")
    out = [f"{g['race']} {sail} ({g['review_status']} geometric candidates)"]
    controls = [n for n in g["nodes"] if n["type"] == "control_point"]
    for c in controls:
        leg = nodes.get(f"{key}/leg/{c['index']}")
        if leg:
            out.append(f"  leg {leg['leg']}  {leg['name']}: " + (
                f"{leg['elapsed_s']:.1f} s, {leg['supported_distance_m']:.0f} m sailed, "
                f"{leg['supported_fraction']:.0%} supported" if leg["elapsed_s"] else leg["reason"]))
        e = nodes.get(f"{key}/event/{c['index']}")
        if e is None:
            out.append("  no observations")
            break
        if e["utc_us"] is None:
            out.append(f"{c['name']}: unresolved ({e['reason']})")
            continue
        near = f", {e['distance_m']:.1f} m from mark" if c["kind"] == "mark" else (
            f", nearest {e['nearest_mark']}" if "nearest_mark" in e else "")
        out.append(f"{c['name']}: {e['utc']} [{e['status']}]{near}, boat fixes "
                   + ",".join(map(str, e["boat_ordinals"])))
    return "\n".join(out)


def write_private(path, value):
    out = Path(path).resolve()
    if "docs" in out.parts or not out.parent.is_dir():
        raise ValueError("private output required")
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(value, f, indent=1, allow_nan=False)
        f.write("\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json", help="original course bytes, checked if the race is in config/races.json")
    p.add_argument("output")
    p.add_argument("--config")
    p.add_argument("--gate-config")
    p.add_argument("--explain", metavar="SAIL")
    a = p.parse_args()
    cfg, cfg_hash = read_config(a.config)
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    course, controls = full_course(Path(a.course_json).read_bytes())
    obs = load_observations(a.inventory, a.source_dir)
    result = graph(obs, course, controls, analyze(obs, course, gate_cfg), gate_cfg, cfg)
    result["provenance"] = dict(inventory_sha256=digest(a.inventory), course_source=course["source"],
                                config_sha256=cfg_hash, gate_config_sha256=gate_hash)
    write_private(a.output, result)
    if a.explain:
        print(explain(result, a.explain))


if __name__ == "__main__":
    main()
