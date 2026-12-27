"""T10b: candidate tacks, gybes and mark roundings with source-linked phases.

Turns are found from course over ground alone. A turn is called a tack or gybe
only where the fleet's own courses show a two-sided leg and an opposed one, told
apart by speed or by the first leg after a gate start being upwind; every other
turn stays unclassified with its reason. A turn that is too slow or too untidy for
those limits also counts if the boat held one side before it and the other after it.
Where the fleet's two courses are close together, as on a run in light wind, the
limits shrink with them.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import hashlib
import json
from math import atan2, cos, degrees, isfinite, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, build_paths, digest, norm, sub
from .gate import read_config as read_gate_config
from .lengths import BL
from .legs import SCHEMA as LEG_SCHEMA
from .legs import full_course, iso, write_private
from .observations import load_observations

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "maneuvers-defaults.json"
SCHEMA = "maneuver-phases-1"
METHOD = "course-change-phases-5"
PHASES = ("entry", "execution", "recovery")
USABLE = ("candidate", "ambiguous")


def read_config(path=None):
    raw = Path(path or DEFAULTS).read_bytes()
    cfg = json.loads(raw)
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "maneuvers-config-1":
        raise ValueError("invalid maneuvers configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("maneuver thresholds must be positive numbers")
    if type(cfg["turn_rate_edges"]) is not int:
        raise ValueError("turn_rate_edges must be an integer")
    if (cfg["execution_margin_fraction"] >= .5 or cfg["recovery_speed_fraction"] > 1 or
            not .5 < cfg["narrow_held_share"] <= 1 or cfg["full_limits_separation_deg"] > 180 or
            cfg["narrow_weaker_side_deg"] > cfg["minimum_side_deg"]):
        raise ValueError("fraction out of range")
    if cfg["minimum_side_deg"] >= cfg["maximum_side_deg"] or cfg["loop_rotation_deg"] > 360:
        raise ValueError("inconsistent course limits")
    return cfg, hashlib.sha256(raw).hexdigest()


def wrap(d):
    """Signed difference in [-180, 180); positive is clockwise."""
    return (d + 180) % 360 - 180


def mean_course(pairs):
    """Weighted circular mean of (course, weight)."""
    return degrees(atan2(sum(w * sin(radians(c)) for c, w in pairs),
                         sum(w * cos(radians(c)) for c, w in pairs))) % 360


class Courses:
    """Edge courses over one supported run of fixes, unwrapped so turns accumulate.

    Edge k joins fixes k and k+1. A run never contains an unsupported edge. Edges
    slower than `minimum_speed` have no usable direction of their own and take the
    middle course of their neighbours; their fixes and speeds are kept.
    """
    def __init__(self, path, first, last, minimum_speed):
        self.path = path
        self.rows = path.rows[first:last + 1]
        self.t = [r[0] for r in self.rows]
        self.speed, self.course = [], []
        waiting = 0
        for a, b in zip(self.rows, self.rows[1:]):
            d = sub(b[1], a[1])
            speed = norm(d) / ((b[0] - a[0]) / SEC)
            self.speed.append(speed)
            if speed < minimum_speed and self.course:
                self.course.append(self.course[-1])
                waiting += 1
                continue
            c = degrees(atan2(d[0], d[1])) % 360
            if self.course:
                c = self.course[-1] + wrap(c - self.course[-1])
                if waiting:
                    self.course[-waiting:] = [(self.course[-1] + c) / 2] * waiting
            waiting = 0
            self.course.append(c)

    def mean_speed(self, i, j):
        return (sum(self.speed[k] * (self.t[k + 1] - self.t[k]) for k in range(i, j)) /
                (self.t[j] - self.t[i]))

    def sailed_from(self, k, metres, way):
        """The first fix at least `metres` of sailing after fix k, or before it when `way` is -1. None if the run ends first."""
        far = 0.0
        while far < metres:
            edge = k if way > 0 else k - 1
            if not 0 <= edge < len(self.speed):
                return None
            far += self.speed[edge] * (self.t[edge + 1] - self.t[edge]) / SEC
            k += way
        return k


def supported_runs(path, lo, hi, cfg):
    """Maximal supported runs inside [lo, hi], and why each ended.

    A short slow stretch, as in a stalled tack, stays in its run; a longer one ends it.
    """
    floor, hold = cfg["minimum_course_speed_mps"], cfg["slow_hold_s"] * SEC
    first, stop = bisect_left(path.times, lo), bisect_right(path.times, hi) - 1
    pieces, start = [], first
    for k in range(first, stop):
        if not path.covers(path.times[k], path.times[k + 1]):
            pieces.append((start, k, "unsupported data"))
            start = k + 1
    pieces.append((start, stop, None))
    runs = []
    for a, b, why in pieces:
        slow = [norm(sub(path.rows[k + 1][1], path.rows[k][1])) <
                floor * (path.times[k + 1] - path.times[k]) / SEC for k in range(a, b)]
        start = k = a
        while k < b:
            if not slow[k - a]:
                k += 1
                continue
            end = k
            while end < b and slow[end - a]:
                end += 1
            # A slow stretch at either end of a run has no course on both sides.
            if path.times[end] - path.times[k] > hold or k == start or end == b:
                runs.append((start, k, "boat too slow for a course"))
                start = end
            k = end
        runs.append((start, b, why))
    return [(Courses(path, a, b, floor), why) for a, b, why in runs if b > a]


def steady(run, i, j):
    """Median unwrapped course between fixes i and j."""
    return median(run.course[i:j])


def find_turns(run, cfg, minimum_rate):
    """Sustained course changes at `minimum_rate` or faster, with before/after courses.

    Execution runs from the first edge that has left the earlier course to the last
    that has not settled on the later one, so its ends are original fixes.
    """
    n, m = cfg["turn_rate_edges"], len(run.course)
    mid = [(a + b) / 2 / SEC for a, b in zip(run.t, run.t[1:])]
    cores = []
    for k in range(m - n):
        rate = (run.course[k + n] - run.course[k]) / (mid[k + n] - mid[k])
        if abs(rate) < minimum_rate:
            continue
        sign, lo, hi = (1 if rate > 0 else -1), k + 1, k + n    # fixes bounding the change
        if cores and cores[-1][2] == sign and (
                run.t[lo] - run.t[cores[-1][1]] <= cfg["same_turn_gap_s"] * SEC):
            cores[-1][1] = hi
        else:
            cores.append([lo, hi, sign])
    # The rate window smears a turn, so opposite turns may share edges: divide them
    # at the extreme course between them.
    for a, b in zip(cores, cores[1:]):
        if b[0] < a[1]:
            cut = max(range(b[0], a[1] + 1), key=lambda k: (a[2] * run.course[min(k, m - 1)], -k))
            a[1], b[0] = max(cut, a[0]), max(cut, a[0])
    turns = []
    window = cfg["steady_window_s"] * SEC
    for q, (lo, hi, sign) in enumerate(cores):
        floor = cores[q - 1][1] if q else 0
        ceil = cores[q + 1][0] if q + 1 < len(cores) else m
        i = max(floor, bisect_left(run.t, run.t[lo] - window))
        j = min(ceil, bisect_right(run.t, run.t[hi] + window) - 1)
        turn = dict(cut_before=lo - i < 1 and i == 0, cut_after=j - hi < 1 and j == m)
        before = steady(run, i, lo) if lo > i else run.course[lo]
        after = steady(run, hi, j) if j > hi else run.course[min(hi, m) - 1]
        sweep = after - before
        if sweep * sign <= 0:
            continue                                       # a wiggle that did not last
        margin = cfg["execution_margin_fraction"]
        done = {k: (run.course[k] - before) / sweep for k in range(lo - 1, min(hi + 1, m))}
        begin = next((k for k, p in done.items() if abs(p) > margin), lo)
        end = max(max((k + 1 for k, p in done.items() if abs(p - 1) > margin), default=0), begin + 1)
        # Where the boat first reached the later course, and last held the earlier one.
        reached = next((k for k, p in done.items() if k >= begin and p >= 1 - margin), end)
        left = max((k + 1 for k, p in done.items() if k < reached and p <= margin), default=begin)
        # A chord that cuts the corner is short, so a speed dip next to the turn is
        # part of it even when its direction already matches a steady course.
        slowest = min(run.speed[begin:end])
        dip = lambda k, beyond: run.speed[k] < min(slowest, (1 - margin) * run.speed[beyond])
        early = begin - 2 >= floor and dip(begin - 1, begin - 2)
        late = end + 1 < ceil and dip(end, end + 1)
        begin, end = begin - early, end + late
        turns.append(dict(turn, i=begin, j=end, left=left, reached=reached, before=before, after=after,
                          start_us=run.t[begin], end_us=run.t[end]))
    return turns


def leg_reference(legs, cfg):
    """Two-sided fleet course pattern of one leg, or why there is none.

    `legs` holds one (edges, start_xy, end_xy) per boat; edges are
    (course, seconds, speed).
    """
    edges = [e for boat in legs for e in boat[0]]
    out = dict(status="unsupported", boats=len(legs), modes_deg=None, axis_deg=None,
               median_speed_mps=median(e[2] for e in edges) if edges else None)
    if len(legs) < cfg["reference_minimum_boats"]:
        return dict(out, reason="too few boats with this leg resolved")
    total = sum(e[1] for e in edges)
    bins = defaultdict(float)
    for c, w, _ in edges:
        bins[int(c % 360)] += w
    half = cfg["reference_mode_halfwidth_deg"]
    k = int(half)
    share = [sum(bins[(d + x) % 360] for x in range(-k, k + 1)) / total for d in range(360)]
    first = max(range(360), key=lambda d: (share[d], -d))
    apart = [d for d in range(360) if abs(wrap(d - first)) >= cfg["reference_mode_separation_deg"]]
    second = max(apart, key=lambda d: (share[d], -d))
    if share[second] < cfg["reference_minimum_mode_share"]:
        return dict(out, reason="fleet sailed one main course, not two sides")
    if share[first] + share[second] < cfg["reference_minimum_total_share"]:
        return dict(out, reason="fleet courses are too scattered")
    modes = [mean_course([(c, w) for c, w, _ in edges if abs(wrap(c - d)) <= half])
             for d in (first, second)]
    if wrap(modes[1] - modes[0]) < 0:
        modes.reverse()
    axis = (modes[0] + wrap(modes[1] - modes[0]) / 2) % 360
    made = [sub(b, a) for _, a, b in legs]
    bearing = degrees(atan2(sum(v[0] for v in made), sum(v[1] for v in made))) % 360
    if abs(wrap(bearing - axis)) >= wrap(modes[1] - modes[0]) / 2:
        return dict(out, reason="course to the next mark is not between the two sides")
    return dict(out, status="two_sided", modes_deg=modes, axis_deg=axis, leg_bearing_deg=bearing,
                mode_shares=[share[first], share[second]] if wrap(second - first) >= 0
                else [share[second], share[first]])


def assign_senses(refs, cfg):
    """Say which two-sided legs are tacked and which gybed, or why neither can be said.

    Needs two opposed groups of legs. Where ground speed clearly differs, the slower is
    taken as the beat, and must hold the first leg if that leg is two-sided. Where it does
    not, as in light wind, the group with the first leg is the beat, because a gate start is
    always sailed upwind. `label_basis` says which of the two decided.
    """
    sided = {n: r for n, r in refs.items() if r["status"] == "two_sided"}
    for r in refs.values():
        r.update(turn_label=None, label_reason=r.get("reason"), label_basis=None)
    if not sided:
        return refs
    tol, start = cfg["reference_opposed_tolerance_deg"], min(sided)
    groups = [[], []]
    for n in sorted(sided):
        off = abs(wrap(sided[n]["axis_deg"] - sided[start]["axis_deg"]))
        if off <= tol:
            groups[0].append(n)
        elif off >= 180 - tol:
            groups[1].append(n)
        else:
            sided[n]["label_reason"] = "leg is neither aligned with nor opposed to the others"
    reason, basis = None, "speed"
    if not groups[1]:
        reason = "no opposed two-sided leg to tell tacking from gybing"
    else:
        slow, fast = sorted(groups, key=lambda g: max(sided[n]["median_speed_mps"] for n in g))
        if (min(sided[n]["median_speed_mps"] for n in fast) <
                cfg["reference_minimum_speed_ratio"] * max(sided[n]["median_speed_mps"] for n in slow)):
            if start == 1:
                slow, basis = groups[0], "gate start"
            else:
                reason = "opposed legs have similar speeds"
        elif 1 in sided and 1 not in slow:
            reason = "first leg is not in the slower group"
    for n in groups[0] + groups[1]:
        sided[n].update(turn_label=None if reason else "tack" if n in slow else "gybe",
                        label_reason=reason, label_basis=None if reason else basis)
    return refs


def limit_scale(ref, cfg):
    """How far to shrink the turn and side limits on this leg: 1 unless its two courses are close together."""
    if not ref["modes_deg"]:
        return 1.0
    return min(1.0, wrap(ref["modes_deg"][1] - ref["modes_deg"][0]) / cfg["full_limits_separation_deg"])


def held(run, i, j, axis, way, cfg):
    """How far to one side of the axis the boat kept between fixes i and j, or 0 if it did not keep to it.

    `way` is that side's sign.
    """
    offsets = [(wrap(run.course[k] - axis) * way, run.t[k + 1] - run.t[k]) for k in range(i, j)]
    on = sum(w for x, w in offsets if x > 0)
    return max(0, median(x for x, _ in offsets)) if on >= cfg["narrow_held_share"] * (run.t[j] - run.t[i]) else 0


def sides_held(before, i, after, j, way, bounds, ref, cfg):
    """True if the boat held one side up to fix i of one run and the other side from fix j of another, or of the same.

    A boat often runs nearly straight down the middle just before or after a light-wind gybe,
    so only one of the two sides has to be a clear one. `bounds` are the leg's start and end;
    sailing outside them says nothing about its sides. `way` is the sign of the later side.
    """
    if ref["turn_label"] is None:
        return False
    scale, hold = limit_scale(ref, cfg), cfg["narrow_hold_lengths"] * BL
    lo, hi = before.sailed_from(i, hold, -1), after.sailed_from(j, hold, 1)
    if lo is None or hi is None or before.t[lo] < bounds[0] or after.t[hi] > bounds[1]:
        return False
    weak, strong = sorted((held(before, lo, i, ref["axis_deg"], -way, cfg),
                           held(after, j, hi, ref["axis_deg"], way, cfg)))
    return (weak >= cfg["narrow_weaker_side_deg"] * scale and
            cfg["minimum_side_deg"] * scale <= strong <= cfg["maximum_side_deg"])


def changed_sides(run, turn, bounds, ref, cfg):
    """True for a turn between two sides that the boat held, whatever its course did in between."""
    sweep = turn["after"] - turn["before"]
    return (cfg["minimum_turn_deg"] * limit_scale(ref, cfg) <= abs(sweep) < cfg["loop_rotation_deg"] and
            sides_held(run, turn["i"], run, turn["j"], 1 if sweep > 0 else -1, bounds, ref, cfg))


def crossings(before, sweep, axis, side):
    """How far into the turn it passes `axis`, counting only passes by `side` degrees each way."""
    a = wrap(before - axis)
    way = 1 if sweep > 0 else -1
    return [abs(x - a) for x in (-360, 0, 360)
            if (x - a) * way >= side and (a + sweep - x) * way >= side]


def classify(before, sweep, ref, cfg):
    """(label, reason) for a turn within one leg."""
    if abs(sweep) >= cfg["loop_rotation_deg"]:
        return "unclassified_turn", "rotated through most of a circle or more"
    if ref["turn_label"] is None:
        return "unclassified_turn", ref["label_reason"]
    a = wrap(before - ref["axis_deg"])
    end = a + sweep
    if abs(end) > 180:
        return "unclassified_turn", "turned the long way round, away from the leg axis"
    if a * end > 0:
        return "unclassified_turn", "stayed on one side of the leg axis"
    if min(abs(a), abs(end)) < cfg["minimum_side_deg"]:
        return "unclassified_turn", "began or ended too close to the leg axis"
    if max(abs(a), abs(end)) > cfg["maximum_side_deg"]:
        return "unclassified_turn", "began or ended pointing away from the next mark"
    return ref["turn_label"], None


def component(before, sweep, control, refs, cfg):
    """What a turn at a mark contained, using the nearest leg of each kind."""
    if abs(sweep) >= 360:
        return "full_circle"
    found = []
    for label in ("tack", "gybe"):
        near = [n for n in refs if refs[n]["turn_label"] == label]
        if near:
            axis = refs[min(near, key=lambda n: (abs(n - control - .5), n))]["axis_deg"]
            found += [(d, label) for d in crossings(before, sweep, axis, cfg["minimum_side_deg"])]
    if found:
        return "+".join(label for _, label in sorted(found))
    known = {r["turn_label"] for r in refs.values()}
    return "no_axis_crossing" if {"tack", "gybe"} <= known else "unknown"


def boat_legs(graph_nodes, key, last):
    """Resolved legs as (n, start_us, end_us, node), using the event graph's own bounds."""
    out = []
    for n in range(1, last + 1):
        leg = graph_nodes.get(f"{key}/leg/{n}")
        if leg and leg["status"] in USABLE:
            out.append((n, graph_nodes[f"{key}/event/{n - 1}"]["utc_us"],
                        graph_nodes[f"{key}/event/{n}"]["utc_us"], leg))
    return out


def chains(legs):
    """Group legs that follow on without an unresolved boundary."""
    out = []
    for leg in legs:
        if out and out[-1][-1][0] == leg[0] - 1:
            out[-1].append(leg)
        else:
            out.append([leg])
    return out


def leg_edges(path, a, b, cfg):
    return [(run.course[k] % 360, (run.t[k + 1] - run.t[k]) / SEC, run.speed[k])
            for run, _ in supported_runs(path, a, b, cfg)
            for k in range(len(run.course)) if run.speed[k] >= cfg["minimum_course_speed_mps"]]


def phase(run, i, j):
    rows = run.rows[i:j + 1]
    return dict(start_us=rows[0][0], end_us=rows[-1][0], seconds=(rows[-1][0] - rows[0][0]) / SEC,
                ordinals=[r[2] for r in rows], mean_speed_mps=run.mean_speed(i, j),
                minimum_speed_mps=min(run.speed[i:j]))


def speed_target(edges, course, cfg):
    """The boat's own median ground speed on this leg near its new course."""
    near = [e for e in edges if abs(wrap(e[0] - course)) <= cfg["recovery_course_tolerance_deg"]]
    if sum(e[1] for e in near) < cfg["recovery_minimum_support_s"]:
        return None
    return median(e[2] for e in near)


def add_phases(run, why, items, targets, cfg):
    """Attach ordered phases to the accepted turns of one run.

    Time between neighbours is shared: an entry takes at most half of it and the
    earlier recovery stops where that entry begins.
    """
    last = len(run.t) - 1
    starts = []
    for q, it in enumerate(items):
        prev = items[q - 1]["j"] if q else 0
        want = bisect_left(run.t, run.t[it["i"]] - round(cfg["entry_window_s"] * SEC))
        half = bisect_left(run.t, (run.t[prev] + run.t[it["i"]]) / 2) if q else 0
        starts.append(min(max(want, half), it["i"] - 1))
        it["entry_limited_by"] = ("previous maneuver" if q and half >= want else
                                  "start of supported track" if want == 0 and
                                  run.t[it["i"]] - run.t[0] < cfg["entry_window_s"] * SEC else None)
    for q, it in enumerate(items):
        i, j = it["i"], it["j"]
        following = q + 1 < len(items)
        ceil = starts[q + 1] if following else last
        cap = bisect_right(run.t, run.t[j] + round(cfg["recovery_limit_s"] * SEC)) - 1
        # `cap` stops at the run's end too, so on a tie the outer limit is the true cause.
        stop, ended = min((ceil, "next maneuver" if following else why or "end of analysed legs"),
                          (cap, "time limit"), key=lambda x: x[0])
        goal, n = targets[q], cfg["turn_rate_edges"]
        if goal is not None:
            for k in range(j, stop):
                if k + n <= last and run.mean_speed(k, k + n) >= goal * cfg["recovery_speed_fraction"]:
                    stop, ended = max(k, j + 1), "speed regained"
                    break
        it["phases"] = dict(entry=phase(run, starts[q], i), execution=phase(run, i, j),
                            recovery=dict(phase(run, j, stop), ended_by=ended, target_speed_mps=goal))
    return items


def group_marks(events, cfg):
    """Marks passed in quick succession are rounded as one, the same way for every boat."""
    groups = []
    for control, t in events:
        if groups and t - groups[-1][-1][1] <= cfg["composite_rounding_s"] * SEC:
            groups[-1].append((control, t))
        else:
            groups.append([(control, t)])
    return groups


def trim_swings(parts, cfg):
    """Drop small bends at either end that go against the main turn, such as swinging wide."""
    size = [x["after"] - x["before"] for x in parts]
    main = max(size, key=abs)
    keep = [q for q, d in enumerate(size) if d * main > 0 or abs(d) >= cfg["minimum_turn_deg"]]
    return parts[keep[0]:keep[-1] + 1]


def place_roundings(runs, groups, cfg):
    """Find the turns that make up each rounding, or say why it is unresolved.

    Returns {run index: [item]} and [(group, reason)]. Turns near a mark may be
    gentler than a maneuver elsewhere, because the mark itself supports them.
    """
    near = cfg["rounding_window_s"] * SEC
    gentle = [[x for x in find_turns(run, cfg, cfg["rounding_turn_rate_deg_s"])
               if abs(x["after"] - x["before"]) >= cfg["minimum_rounding_turn_deg"]] for run, _ in runs]
    placed, failed = defaultdict(list), []
    for group in groups:
        lo, hi = group[0][1], group[-1][1]
        home = next((r for r, (run, _) in enumerate(runs) if run.t[0] <= lo and hi <= run.t[-1]), None)
        if home is None:
            failed.append((group, "no continuous supported course through the mark passage"))
            continue
        parts = [x for x in gentle[home] if x["start_us"] <= hi + near and x["end_us"] >= lo - near]
        if not parts:
            failed.append((group, "no sustained turn found near the mark passage"))
            continue
        placed[home].append(dict(controls=[c for c, _ in group], parts=trim_swings(parts, cfg)))
    return placed, failed


def part_quick_pairs(items, crosses):
    """Give two quick turns there and back room for their own phases, where the boat reached each side.

    Settling after the first runs into the second, so each is cut to the swing itself.
    """
    for a, b in zip(items, items[1:]):
        x, y = a["parts"][-1], b["parts"][0]
        end, begin = min(x["j"], max(x["reached"], x["i"] + 1)), max(y["i"], min(y["left"], y["j"] - 1))
        if (y["i"] - x["j"] < 2 <= begin - end and not a["controls"] and not b["controls"]
                and crosses(x) and crosses(y)):
            x["j"], y["i"] = end, begin


def join_close(items):
    """Order one run's items and join any without room for separate phases between them."""
    out = []
    for it in items:
        if out and it["parts"][0]["i"] - out[-1]["parts"][-1]["j"] < 2:
            out[-1]["controls"] += it["controls"]
            out[-1]["parts"] += [x for x in it["parts"] if x not in out[-1]["parts"]]
        else:
            out.append(it)
    for it in out:
        it.update(i=it["parts"][0]["i"], j=max(x["j"] for x in it["parts"]),
                  before=it["parts"][0]["before"], after=it["parts"][-1]["after"])
    return out


def wiggle(it, leg, refs, cfg):
    """True for turns that cancel out at once without passing through a leg axis."""
    return (not it["controls"] and len(it["parts"]) > 1 and
            abs(it["after"] - it["before"]) < cfg["minimum_turn_deg"] and
            all(component(p["before"], p["after"] - p["before"], leg - .5, refs, cfg) == "no_axis_crossing"
                for p in it["parts"]))


def separate(run, turn, cfg):
    """A turn that went most of the way round, as the separate turns it was made of.

    A penalty turn or a stop can end just before a tack, and the two were joined.
    """
    if abs(turn["after"] - turn["before"]) < cfg["loop_rotation_deg"]:
        return [turn]
    parts = [x for x in find_turns(run, {**cfg, "same_turn_gap_s": 0}, cfg["turn_rate_deg_s"])
             if x["i"] < turn["j"] and x["j"] > turn["i"]]
    return parts if len(parts) > 1 else [turn]


def gentle_turns(run, known, leg_at, refs, cfg):
    """Turns too slow or too small for the usual limits, between two sides the boat held.

    They must leave room for separate phases beside every turn already `known`.
    """
    rates = {cfg["turn_rate_deg_s"] * limit_scale(r, cfg) for r in refs.values()} - {cfg["turn_rate_deg_s"]}
    out = []
    for rate in sorted(rates, reverse=True) + [cfg["rounding_turn_rate_deg_s"]]:
        for x in find_turns(run, cfg, rate):
            n, a, b, _ = leg_at((x["start_us"] + x["end_us"]) / 2)
            if (all(x["i"] - y["j"] >= 2 or y["i"] - x["j"] >= 2 for y in known + out) and
                    changed_sides(run, x, (a, b), refs[n], cfg)):
                out.append(x)
    return out


def analyse_boat(key, sail, path, legs, refs, cfg):
    """All maneuver records for one boat in time order, and the count of smaller turns."""
    records, small = [], 0
    own = {n: leg_edges(path, a, b, cfg) for n, a, b, _ in legs}
    for chain in chains(legs):
        def leg_at(t):
            return next((leg for leg in chain if t < leg[2]), chain[-1])

        runs = supported_runs(path, chain[0][1], chain[-1][2], cfg)
        groups = group_marks([(n, b) for n, _, b, _ in chain[:-1]], cfg)
        placed, failed = place_roundings(runs, groups, cfg)
        for r, (run, why) in enumerate(runs):
            items = placed[r]
            taken = [(it["parts"][0]["i"], max(x["j"] for x in it["parts"])) for it in items]
            minor = []
            quick = [p for x in find_turns(run, cfg, cfg["turn_rate_deg_s"]) for p in separate(run, x, cfg)]
            for x in quick:
                if any(x["i"] < j and x["j"] > i for i, j in taken):
                    continue
                if abs(x["after"] - x["before"]) < cfg["minimum_turn_deg"]:
                    minor += [x] * (abs(x["after"] - x["before"]) >= cfg["minimum_rounding_turn_deg"])
                    continue
                items.append(dict(controls=[], parts=[x]))
            extra = gentle_turns(run, [x for it in items for x in it["parts"]], leg_at, refs, cfg)
            items += [dict(controls=[], parts=[x]) for x in extra]
            small += sum(not any(x["i"] < y["j"] and x["j"] > y["i"] for y in extra) for x in minor)
            items.sort(key=lambda it: it["parts"][0]["i"])
            part_quick_pairs(items, lambda x: classify(x["before"], x["after"] - x["before"], refs[leg_at(
                (x["start_us"] + x["end_us"]) / 2)[0]], cfg)[1] is None)
            keep = []
            for it in join_close(items):
                if wiggle(it, leg_at(run.t[it["i"]])[0], refs, cfg):
                    small += 1
                    continue
                if it["i"] < 1 or it["j"] > len(run.t) - 2 or it["parts"][0]["cut_before"] or (
                        it["parts"][-1]["cut_after"]):
                    leg = next((x for x in chain if x[0] in it["controls"]), leg_at(run.t[it["i"]]))
                    records.append(unresolved(run.t[it["i"]], run.t[it["j"]], it["controls"], leg,
                                              "turn is cut off where the supported track ends",
                                              run.rows[it["i"]:it["j"] + 1]))
                else:
                    keep.append(it)
            targets = []
            for it in keep:
                n = it["controls"][-1] + 1 if it["controls"] else leg_at(run.t[it["j"]])[0]
                targets.append(speed_target(own[n], it["after"], cfg))
            for it in add_phases(run, why, keep, targets, cfg):
                records.append(describe(run, it, chain, leg_at, refs, cfg))
        for group, reason in failed:
            records.append(unresolved(group[0][1], group[-1][1], [n for n, _ in group],
                                      leg_at(group[0][1] - 1), reason, []))
        # A course change across a break is evidence of a turn, never of its timing.
        window = cfg["steady_window_s"] * SEC
        for (a, why), (b, _) in zip(runs, runs[1:]):
            i, j = bisect_left(a.t, a.t[-1] - window), bisect_right(b.t, b.t[0] + window) - 1
            change = wrap(steady(b, 0, max(j, 1)) - steady(a, min(i, len(a.course) - 1), len(a.course)))
            at_mark = any(g[0][1] <= b.t[0] and g[-1][1] >= a.t[-1] for g, _ in failed)
            leg = leg_at(a.t[-1])
            sided = sides_held(a, len(a.t) - 1, b, 0, 1 if change > 0 else -1, leg[1:3], refs[leg[0]], cfg)
            if (abs(change) >= cfg["minimum_turn_deg"] or sided) and not at_mark:
                records.append(unresolved(a.t[-1], b.t[0], [], leg,
                                          f"course changed across a break ({why}); number and timing of turns unknown",
                                          [a.rows[-1], b.rows[0]]))
    records.sort(key=lambda r: (r["start_us"], r["end_us"], r["type"]))
    race = key.split("/")[0]
    for q, r in enumerate(records, 1):
        r.update(id=f"{key}/maneuver/{q}", sail=sail, boat_id=key, source_id=path.source_id,
                 leg_id=f"{key}/leg/{r['leg']}", utc=iso(r["start_us"]),
                 boundary_event_ids=[f"{key}/event/{c}" for c in r["controls"]],
                 control_ids=[f"{race}/course/{c}" for c in r["controls"]])
    return records, small


def unresolved(a, b, controls, leg, reason, rows):
    return dict(type="mark_rounding" if controls else "unresolved_turn", status="unresolved", reason=reason,
                start_us=a, end_us=b, controls=list(controls), leg=leg[0], leg_status=leg[3]["status"],
                ordinals=[r[2] for r in rows], phases=None)


def describe(run, it, chain, leg_at, refs, cfg):
    sweep = it["after"] - it["before"]
    leg = leg_at((run.t[it["i"]] + run.t[it["j"]]) / 2)
    if it["controls"]:                                     # a rounding ends the leg sailed into the mark
        leg = next(x for x in chain if x[0] == it["controls"][0])
    r = dict(status="candidate", reason=None, start_us=it["phases"]["entry"]["start_us"],
             end_us=it["phases"]["recovery"]["end_us"], controls=it["controls"], leg=leg[0],
             leg_status=leg[3]["status"], course_before_deg=it["before"] % 360,
             course_after_deg=it["after"] % 360, course_change_deg=sweep,
             entry_limited_by=it["entry_limited_by"], phases=it["phases"])
    if it["controls"] or len(it["parts"]) > 1:
        at = it["controls"][-1] if it["controls"] else leg[0] - .5
        r["components"] = [dict(contains=component(p["before"], p["after"] - p["before"], at, refs, cfg),
                                start_us=p["start_us"], end_us=p["end_us"], start_ordinal=run.rows[p["i"]][2],
                                end_ordinal=run.rows[p["j"]][2], course_change_deg=p["after"] - p["before"])
                           for p in it["parts"]]
    if it["controls"]:
        plain = len(it["controls"]) == 1 and all(
            p["contains"] in ("no_axis_crossing", "unknown") for p in r["components"])
        return dict(r, type="mark_rounding", composite=not plain)
    ref = refs[leg[0]]
    if len(it["parts"]) > 1:
        label, reason = "unclassified_turn", "successive turns with no steady course between them"
        once = sum(p["contains"] != "no_axis_crossing" for p in r["components"]) <= 1
    else:
        (label, reason), once = classify(it["before"], sweep, ref, cfg), True
    if reason and once and changed_sides(run, it, leg[1:3], ref, cfg):
        return dict(r, type=ref["turn_label"], reason=None, basis="sides_held")
    return dict(r, type=label, reason=reason)


def analyse(event_graph, boats, cfg):
    if event_graph["schema_version"] != LEG_SCHEMA:
        raise ValueError("unexpected event graph schema")
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    last = max(n["index"] for n in nodes.values() if n["type"] == "control_point")
    known = {n["sail"]: n for n in event_graph["nodes"] if n["type"] == "boat"}
    if set(known) != set(boats):
        raise ValueError("event graph and tracks list different boats")
    for sail, n in known.items():
        if n["source_id"] != boats[sail].source_id or n["fixes"] != len(boats[sail].rows):
            raise ValueError("event graph was built from different tracks")
    legs = {s: boat_legs(nodes, n["id"], last) for s, n in known.items()}
    support = defaultdict(list)
    for s in sorted(legs):
        for n, a, b, _ in legs[s]:
            p, q = boats[s].at(a), boats[s].at(b)
            edges = leg_edges(boats[s], a, b, cfg)
            if p and q and edges:
                support[n].append((edges, p[0], q[0]))
    refs = assign_senses({n: leg_reference(support[n], cfg) for n in range(1, last + 1)}, cfg)
    out, coverage = [], []
    for s in sorted(known):
        records, small = analyse_boat(known[s]["id"], s, boats[s], legs[s], refs, cfg)
        out += records
        have = {leg[0] for leg in legs[s]}
        coverage.append(dict(boat_id=known[s]["id"], sail=s, legs_analysed=sorted(have),
                             legs_skipped=[n for n in range(1, last + 1) if n not in have],
                             skip_reason=None if len(have) == last else "leg boundary unresolved in event graph",
                             turns_below_threshold=small))
    counts = Counter((r["leg"], r["type"], r["status"]) for r in out)
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=["Turns come from course over ground, not heading; current and leeway are included.",
                             "Tack and gybe labels rest on fleet course patterns and ground speed, or on the first leg "
                             "after a gate start being upwind, not on measured wind.",
                             "Phases are half-open intervals between original fixes; adjoining phases share a fix.",
                             "Recovery compares ground speed with the boat's own median, not a polar or VMG."],
                config=cfg, leg_references=[dict(leg=n, **refs[n]) for n in sorted(refs)],
                counts=[dict(leg=k[0], type=k[1], status=k[2], count=v) for k, v in sorted(counts.items())],
                coverage=coverage, maneuvers=out)


def explain(result, sail):
    """Plain-text account of one boat's maneuvers with the fixes behind each phase."""
    cover = next((c for c in result["coverage"] if c["sail"] == sail), None)
    if cover is None:
        raise ValueError("boat not in maneuver results")
    out = [f"{result['race']} {sail} maneuvers ({result['review_status']} candidates from course over ground)"]
    mine = [m for m in result["maneuvers"] if m["sail"] == sail]
    for ref in result["leg_references"]:
        n = ref["leg"]
        if n in cover["legs_skipped"]:
            out.append(f"leg {n}: skipped ({cover['skip_reason']})")
            continue
        if ref["status"] == "two_sided":
            text = "fleet courses about {:.0f} and {:.0f} deg".format(*ref["modes_deg"])
            text += f"; crossing turns labelled {ref['turn_label']}" if ref["turn_label"] else (
                f"; turns unclassified: {ref['label_reason']}")
        else:
            text = f"turns unclassified: {ref['reason']}"
        out.append(f"leg {n}: {text}")
        for m in (m for m in mine if m["leg"] == n):
            name = m["type"].replace("_", " ")
            if m["controls"]:
                name += " at control " + "+".join(map(str, m["controls"]))
            if m["phases"] is None:
                out.append(f"  {m['utc']} {name}: unresolved ({m['reason']})")
                continue
            if m.get("composite"):
                name += " (composite: " + ", then ".join(p["contains"] for p in m["components"]) + ")"
            out.append(f"  {iso(m['phases']['execution']['start_us'])} {name}: "
                       f"{m['course_before_deg']:.0f} -> {m['course_after_deg']:.0f} deg "
                       f"({m['course_change_deg']:+.0f})" + (f"; {m['reason']}" if m["reason"] else ""))
            for p in PHASES:
                x = m["phases"][p]
                out.append(f"    {p:9} {x['seconds']:5.1f} s, {x['mean_speed_mps']:.1f} m/s mean, "
                           f"{x['minimum_speed_mps']:.1f} min, fixes {x['ordinals'][0]}-{x['ordinals'][-1]}"
                           + (f", ended by {x['ended_by']}" if p == "recovery" else ""))
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("event_graph", help="output of coach.legs")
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
    event_graph = json.loads(Path(a.event_graph).read_text())
    made = event_graph["provenance"]
    if (made["inventory_sha256"], made["gate_config_sha256"]) != (digest(a.inventory), gate_hash):
        raise ValueError("event graph was built from a different inventory or gate configuration")
    course, _ = full_course(Path(a.course_json).read_bytes())
    boats, _ = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    result = analyse(event_graph, boats, cfg)
    result["provenance"] = dict(event_graph_sha256=digest(a.event_graph), inventory_sha256=digest(a.inventory),
                                config_sha256=cfg_hash, gate_config_sha256=gate_hash)
    write_private(a.output, result)
    if a.explain:
        print(explain(result, a.explain))


if __name__ == "__main__":
    main()
