"""S2 L: what did the leaders do?

The race top 15 and the overall top 15 are always summed up apart, without our own boat,
and every figure says how many of them had data. Limits come from the measuring files.
"""
from statistics import median, quantiles

from ..debrief import BL, FILES, GROUPS, fmt, ref, rows

NTH = ("First", "Second", "Third", "Fourth", "Fifth")
SIDES = ("left", "middle", "right")


def num(v):
    """A median can be a half; a whole number is shown without a decimal."""
    return f"{v:.0f}" if float(v).is_integer() else f"{v:.1f}"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def plural(v, word):
    return f"{num(v)} {word}{'' if v == 1 else 's'}"


def side_at(offset, middle_m):
    return "middle" if abs(offset) < middle_m else "right" if offset > 0 else "left"


def side_counts(sides):
    return ", ".join(f"{n} {s}" for s in SIDES if (n := sum(x == s for x in sides)))


class Group:
    def __init__(self, report, key):
        members = report.data.get("cohorts", {}).get(key, [])
        others = [m for m in members if m.get("tracker_sail") != report.subject]
        self.key, self.size, self.total = key, len(members), len(others)
        self.us_in = len(others) < len(members)
        self.sails = {m["tracker_sail"] for m in others if m.get("tracker_sail")}
        self.name = f"{key} top {self.size}"
        self.by_gps = any(m.get("gps_finish") is not None for m in members) and key == "race"
        self.evidence = [dict(artifact=FILES["cohorts"], pointer=f"/{key}")]

    def of(self, n):
        return f"{n} of {self.total}"

    def pick(self, found):
        return [(i, r) for i, r in found if r.get("sail") in self.sails]


class Rules:
    def __init__(self, report):
        self.r, self.us = report, report.subject
        self.groups = [g for g in (Group(report, k) for k in GROUPS) if g.total]
        self.kinds = {x["leg"]: x.get("kind") for x in self.table("tacks", "legs")}
        for source, kind in (("courseside", "beat"), ("gybes", "run")):
            for x in self.table(source, "legs") + self.table(source, "boat_legs"):
                self.kinds.setdefault(x["leg"], kind)
        self.names = {}
        for kind in ("beat", "run"):
            for n, leg in enumerate(sorted(k for k, v in self.kinds.items() if v == kind)):
                self.names[leg] = f"{NTH[n]} {kind}" if n < len(NTH) else f"Leg {leg}"

    def table(self, source, key):
        return self.r.data.get(source, {}).get(key, [])

    def rows(self, source, key="boat_legs"):
        return rows(self.r.data.get(source, {}), key)

    def leg(self, n):
        return self.names.get(n, f"Leg {n}")

    def beats(self):
        return sorted(k for k, v in self.kinds.items() if v == "beat")

    def who(self, id):
        """Our own boat is never one of the leaders. Overlap and GPS-only results are said once, with L1 and L2."""
        out = []
        if id in ("L1", "L2") and len(self.groups) == 2:
            a, b = (g.sails for g in self.groups)
            out.append("Both groups are the same boats." if a == b else
                       f"{plural(len(a & b), 'boat')} in both groups." if a & b else "No boat is in both groups.")
        out += [f"We are in the {g.name}, so it is the other {g.total}." for g in self.groups if g.us_in]
        out += [f"The {g.name} is by GPS finish, not published results." for g in self.groups
                if g.by_gps and id in ("L1", "L2")]
        return " ".join(out)

    def put(self, id, parts, how, evidence):
        """Evidence keeps its order and lists a source once."""
        seen = {(e["artifact"], e["pointer"]): e for g in self.groups for e in g.evidence}
        seen.update({(e["artifact"], e["pointer"]): e for e in evidence})
        self.r.put(id, " ".join(parts), f"{how} {self.who(id)}".strip(), list(seen.values()))


def start(z):
    """L1"""
    found = [(i, r) for i, r in z.rows("start", "starts") if r.get("after_opening_s") is not None]
    if not any(g.pick(found) for g in z.groups):
        return z.r.missing("L1", "No leader has a gate start time from GPS.")
    fleet = median(r["after_opening_s"] for _, r in found)
    parts, spread = [], []
    for g in z.groups:
        mine = [r["after_opening_s"] for _, r in g.pick(found)]
        if not mine:
            parts.append(f"{g.name.capitalize()}: not enough data (0 of {g.total}).")
            continue
        v = median(mine)
        apart = round(v - fleet)
        against = "with the fleet" if not apart else f"{abs(apart)}s {'later' if apart > 0 else 'earlier'} than the fleet"
        parts.append(f"{g.name.capitalize()}: {fmt(v, 0)}s after the gate opened, {against} "
                     f"({len(mine)} peers of {g.total} had data).")
        if len(mine) >= 4:
            q = quantiles(mine, n=4, method="inclusive")
            spread.append(f"Middle half of the {g.name}: {q[0]:.0f} to {q[2]:.0f}s.")
    own = next((r for _, r in found if r["sail"] == z.us), None)
    if own:
        ahead = sum(r["after_opening_s"] < own["after_opening_s"] for _, r in found)
        others = len(found) - 1
        parts.append(f"Us: {fmt(own['after_opening_s'], 0)}s" +
                     (f", earlier than {(others - ahead) / others:.0%} of the fleet." if others else "."))
    else:
        parts.append("Us: no start time.")
    z.put("L1", parts, f"Usual (median) time each boat crossed behind the gate boat, by GPS, not official. "
          f"Fleet {fmt(fleet, 0)}s, {len(found)} boats. " + " ".join(spread), z.r.evidence("start", "starts", found))


def sides(z):
    """L2"""
    parts, evidence, uses, short = [], [], [], []
    for source in ("courseside", "gybes"):
        middle = z.r.data.get(source, {}).get("config", {}).get("middle_m", 0)
        found = [(i, r) for i, r in z.rows(source) if r.get("supported") and r.get("mean_offset_m") is not None]
        for leg in sorted({r["leg"] for _, r in found}):
            here = [(i, r) for i, r in found if r["leg"] == leg]
            says = []
            for g in z.groups:
                mine = g.pick(here)
                evidence += [ref(source, "boat_legs", i) for i, _ in mine]
                if mine:
                    v = median(r["mean_offset_m"] for _, r in mine)
                    count = side_counts([side_at(r["mean_offset_m"], middle) for _, r in mine])
                    out = side_at(v, middle)
                    usual = "middle" if out == "middle" else f"{abs(v) / BL:.0f} BL {out}"
                    says.append((out, f"{g.name} usually {usual} ({count}; {g.of(len(mine))})"))
                else:
                    says.append((None, f"{g.name} not enough data (0 of {g.total})"))
            if not any(s for s, _ in says):
                continue
            own = next(((i, r) for i, r in here if r["sail"] == z.us), None)
            us = "us not enough data"
            if own:
                v = own[1]["mean_offset_m"]
                us = "us middle" if side_at(v, middle) == "middle" else f"us {abs(v) / BL:.0f} BL {side_at(v, middle)}"
                evidence.append(ref(source, "boat_legs", own[0]))
            called = {s for s, _ in says if s}
            short.append((leg, f"{z.leg(leg).lower()} {called.pop() if len(called) == 1 else 'the groups differ'}",
                          f"{z.leg(leg)}: {'; '.join(t for _, t in says)}; {us}."))
            uses.append(f"{middle:g}")
    if not short:
        return z.r.missing("L2", "No beat or run has leaders tracked for enough of the leg.")
    short.sort()
    head = ", ".join(h for _, h, _ in short)
    parts = [head[0].upper() + head[1:] + "."] + [t for *_, t in short]
    z.put("L2", parts, "Average distance from the middle line of the leg, looking at the next mark, so left on a run is "
          f"looking downwind. Within {'/'.join(dict.fromkeys(uses))} m is the middle (proposed). "
          "Which side they sailed, not whether it paid. "
          "To see their tracks over ours, build the private page with coach.overlay.", evidence)


def step_gain(ours, theirs, k, leg):
    """Seconds they gained on us over tenth k (from 0), or None where the tenth is not matched for both.

    Boats start the first beat at different places on the gate line, so its first tenth and any
    rung already behind a boat when it started are not the same water for both.
    """
    for t in (ours, theirs):
        if t[k] is None or t[k + 1] is None or t[k + 1] < t[k] or (leg == 1 and (k == 0 or t[k] <= t[0])):
            return None
    return ((ours[k + 1] - ours[k]) - (theirs[k + 1] - theirs[k])) / 1e6


def gains(z):
    """L3"""
    found = [(i, r) for i, r in z.rows("places") if r.get("ladder_us")]
    info = {x["leg"]: (i, x) for i, x in z.rows("places", "legs")}
    own = {r["leg"]: (i, r) for i, r in found if r["sail"] == z.us}
    if not own:
        return z.r.missing("L3", "We have no leg with a GPS time at every tenth.")
    parts, evidence, in_seconds, first = [], [], False, []
    for g in z.groups:
        best, quiet, counts = [], [], []
        for leg, (mine_i, mine) in sorted(own.items()):
            ours, peers = mine["ladder_us"], [(i, r) for i, r in g.pick(found) if r["leg"] == leg
                                              and len(r["ladder_us"]) == len(mine["ladder_us"])]
            steps = []
            for k in range(len(ours) - 1):
                got = [s for _, r in peers if (s := step_gain(ours, r["ladder_us"], k, leg)) is not None]
                if got:
                    steps.append((k, median(got), len(got)))
            if not steps:
                continue
            leg_i, x = info.get(leg, (None, {}))
            length = x.get("length_m") if x.get("status") == "measured" else None
            # A tenth is length/tenths long; at our own rate, how much of it we still had to do when they finished it.
            metres, tenth_m = bool(length), (length or 0) / (len(ours) - 1)

            def size(step):
                """Lengths gained, or seconds. We cannot have lost anything over a tenth that took us no time."""
                taken = (ours[step[0] + 1] - ours[step[0]]) / 1e6
                return step[1] if not metres else step[1] / taken * tenth_m / BL if taken else 0

            top = max(steps, key=lambda s: (size(s), -s[0]))
            in_seconds |= not metres
            counts.append(top[2])
            evidence += [ref("places", "boat_legs", mine_i)] + [ref("places", "boat_legs", i) for i, _ in peers]
            if leg_i is not None:
                evidence.append(ref("places", "legs", leg_i))
            if size(top) < (1 if metres else .5):
                quiet.append((metres, leg))
            else:
                best.append((metres, size(top), leg, top[0] + 1, len(ours) - 1))
        if not counts:
            parts.append(f"{g.name.capitalize()}: not enough data (0 of {g.total}).")
            continue
        # Lengths and seconds cannot be ranked together; legs in lengths come first.
        best.sort(key=lambda b: (not b[0], -b[1], b[2]))
        say = [f"{z.leg(leg).lower()}, {'last' if tenth == last else ordinal(tenth)} tenth, {v:.0f}{' BL' if m else 's'}"
               for m, v, leg, tenth, last in best]
        if best:
            first.append(best[0][2:4])
        text = f"most on the {say[0]}" if say and best[0][2] in z.names else f"most on {say[0]}" if say else ""
        if len(say) > 1:
            text += "; then " + "; ".join(say[1:])
        if quiet:
            text += ("; " if text else "") + "; ".join(
                f"under {'1 BL' if m else 'half a second'} in any tenth of " +
                ", ".join(z.leg(k).lower() for q, k in quiet if q == m)
                for m in sorted({q for q, _ in quiet}, reverse=True))
        had = g.of(min(counts)) if min(counts) == max(counts) else f"{min(counts)} to {max(counts)} of {g.total}"
        parts.append(f"{g.name.capitalize()}: {text} ({had}).")
    if not evidence:
        return z.r.missing("L3", "No leader has GPS times at the same tenths as us.")
    if len(first) == 2 and first[0] != first[1]:
        parts.append("The groups differ on where most was gained.")
    absent = sorted(set(info) - set(own))
    how = ("Each leg cut into tenths, the usual (median) leader's time over each tenth against ours. "
           "Lengths are how far short of the end of that tenth we were when they finished it, at our own rate through it, "
           "straight up or down the wind (along the leg elsewhere). Not a cause.")
    if 1 in own:
        how += " First tenth of the first beat left out: boats leave the gate from different places."
    if in_seconds:
        how += " Seconds where the leg has no measured length."
    if absent:
        how += f" No times for us on {', '.join(z.leg(k).lower() for k in absent)}."
    z.put("L3", parts, how, evidence)


def places_text(v):
    return "no places changed" if not v else f"{'gained' if v > 0 else 'lost'} {plural(abs(v), 'place')}"


def quicker(theirs, ours):
    """Time over the last 300 m, as lengths they made on us at our own rate through it."""
    if not ours:
        return f"{theirs:.0f}s"
    n = round((ours - theirs) * 300 / ours / BL)
    return "level with us on time" if not n else f"{abs(n)} BL {'quicker' if n > 0 else 'slower'} than us"


def cone(z):
    """L4"""
    found = [(i, r) for i, r in z.rows("topcone", "approaches") if r.get("radius_m") == 300 and r.get("status") == "measured"]
    parts, evidence = [], []
    for leg in sorted({r["leg"] for _, r in found}):
        here, says, some = [(i, r) for i, r in found if r["leg"] == leg], [], False
        ours = next((r["seconds"] for _, r in here if r["sail"] == z.us), None)
        for g in z.groups:
            mine = g.pick(here)
            if not mine:
                says.append(f"{g.name} not enough data (0 of {g.total})")
                continue
            some = True
            evidence += [ref("topcone", "approaches", i) for i, _ in mine]
            mid = lambda k: median(x) if (x := [r[k] for _, r in mine if r.get(k) is not None]) else None
            text = [f"{g.name} came from {side_counts([r.get('side') for _, r in mine]) or 'an unknown side'}"]
            if mid("tacks") is not None:
                text.append(f"{plural(mid('tacks'), 'tack')} to go")
            text.append(quicker(mid("seconds"), ours))
            if mid("places_gained") is not None:
                text.append(places_text(mid("places_gained")))
            says.append(", ".join(text) + f" ({g.of(len(mine))})")
        if not some:
            continue
        own = next(((i, r) for i, r in here if r["sail"] == z.us), None)
        if own:
            r = own[1]
            evidence.append(ref("topcone", "approaches", own[0]))
            says.append(", ".join([f"us from {r.get('side') or 'an unknown side'}"] +
                                  ([f"{plural(r['tacks'], 'tack')} to go"] if r.get("tacks") is not None else []) +
                                  ([places_text(r["places_gained"])] if r.get("places_gained") is not None else [])))
        else:
            says.append("us not enough data")
        parts.append(f"{z.leg(leg)}: {'; '.join(says)}.")
    if not parts:
        return z.r.missing("L4", "No leader has a supported track over the last 300 m of a beat.")
    z.put("L4", parts, "Last 300 m to the windward mark (proposed), side looking upwind. Lengths are at our own rate through it. Tacks, time and places are the "
          "usual (median) boat, so halves can appear. Places are among tracked boats.", evidence)


def turns(z):
    """L5: a count of none is kept only where GPS covers the whole leg, since a gap could hide one."""
    whole = {}
    for source in ("courseside", "gybes"):
        for _, r in z.rows(source):
            whole[r["sail"], r["leg"]] = (bool(r.get("supported")), round(r.get("unknown_s", 1), 3) <= 0)

    def count(source, r):
        if source == "tacks":
            if z.kinds.get(r["leg"]) != "beat" or not r.get("tacks"):
                return None
            n = r["turns"] if r.get("turns") is not None else len(r["tacks"]) - 1
        else:
            n = r.get("gybe_count")
        enough, full = whole.get((r["sail"], r["leg"]), (False, False))
        return n if n is not None and enough and (n > 0 or full) else None

    lines, spread, evidence = [], [], []
    for source, word in (("tacks", "tack"), ("gybes", "gybe")):
        found = [(i, r, n) for i, r in z.rows(source) if (n := count(source, r)) is not None]
        for leg in sorted({r["leg"] for _, r, _ in found}):
            here, says, some = [x for x in found if x[1]["leg"] == leg], [], False
            for g in z.groups:
                mine = [x for x in here if x[1]["sail"] in g.sails]
                if mine:
                    some = True
                    ns = [n for *_, n in mine]
                    says.append(f"{g.name} did {num(median(ns))} ({g.of(len(ns))})")
                    spread.append((leg, f"{g.name} {min(ns)} to {max(ns)}"))
                    evidence += [ref(source, "boat_legs", i) for i, *_ in mine]
                else:
                    says.append(f"{g.name} not enough data (0 of {g.total})")
            if not some:
                continue
            own = next((x for x in here if x[1]["sail"] == z.us), None)
            if own:
                evidence.append(ref(source, "boat_legs", own[0]))
            lines.append((leg, f"{z.leg(leg)} {word}s: {'; '.join(says)}; us {own[2] if own else 'not enough data'}."))
    if not lines:
        return z.r.missing("L5", "No leader has a leg with enough GPS to count tacks or gybes.")
    # The leg check for support is evidence too.
    used = {(e["artifact"], e["pointer"]) for e in evidence}
    pairs = {(r["sail"], r["leg"]) for i, r in z.rows("tacks") if (FILES["tacks"], f"/boat_legs/{i}") in used}
    evidence += [ref("courseside", "boat_legs", i) for i, r in z.rows("courseside") if (r["sail"], r["leg"]) in pairs]
    ranges = "; ".join(f"{z.leg(k).lower()}: " + ", ".join(t for leg, t in spread if leg == k) for k, _ in sorted(lines))
    z.put("L5", [t for _, t in sorted(lines)], "Changes of tack or gybe held on each leg, usual (median) boat, so halves can "
          "appear. A boat with none counts only if GPS covered its whole leg; boats with big gaps are left out. "
          f"Fewest to most, {ranges}.", evidence)


def gate(z):
    """L6"""
    parts, evidence = [], []
    found = z.rows("gatechoice")
    for gate_i, x in z.rows("gatechoice", "gates"):
        if x.get("status") != "measured":
            continue
        facing = {m["name"]: m["looking_downwind"] for m in x.get("marks", [])}

        def picked(r):
            """The side looking downwind, dropped if it does not match the mark the boat rounded."""
            side = r.get("side")
            return side if side in ("left", "right") and facing.get(r.get("mark"), side) == side else None

        here, says, better = [(i, r) for i, r in found if r["leg"] == x["leg"]], [], []
        for g in z.groups:
            mine = [(i, r) for i, r in g.pick(here) if picked(r)]
            evidence += [ref("gatechoice", "boat_legs", i) for i, _ in mine]
            if mine:
                n = {s: sum(picked(r) == s for _, r in mine) for s in ("left", "right")}
                better.append((n["left"] > n["right"]) - (n["left"] < n["right"]))
                says.append(f"{g.name} went {n['left']} left, {n['right']} right ({g.of(len(mine))})")
            else:
                says.append(f"{g.name} not enough data (0 of {g.total})")
        if not better:
            continue
        evidence.append(ref("gatechoice", "gates", gate_i))
        own = next(((i, r) for i, r in here if r["sail"] == z.us and picked(r)), None)
        if own:
            evidence.append(ref("gatechoice", "boat_legs", own[0]))
        parts.append(f"{x.get('name', z.leg(x['leg']))}: {'; '.join(says)}; us {picked(own[1]) if own else 'not enough data'}." +
                     (" The groups differ." if {1, -1} <= set(better) else ""))
    if not parts:
        return z.r.missing("L6", "No downwind gate with a mark choice we could see for the leaders.")
    z.put("L6", parts, "Which gate mark each boat went round, left and right looking downwind. Boats whose mark GPS cannot "
          "tell are left out.", evidence)


def second_beat(z):
    """L7: the same boat on both beats; near the middle is neither side."""
    beats = z.beats()
    if len(beats) < 2:
        return z.r.missing("L7", "This race has fewer than two beats we can recognise.")
    middle = z.r.data.get("courseside", {}).get("config", {}).get("middle_m", 0)
    by = {}
    for i, r in z.rows("courseside"):
        if r["leg"] in beats[:2] and r.get("supported") and r.get("mean_offset_m") is not None:
            by.setdefault(r["sail"], {})[r["leg"]] = (i, side_at(r["mean_offset_m"], middle))
    paired = {s: [v[k] for k in beats[:2]] for s, v in by.items() if len(v) == 2}
    parts, evidence, calls = [], [], []
    for g in z.groups:
        mine = [paired[s] for s in sorted(g.sails) if s in paired]
        if not mine:
            parts.append(f"{g.name.capitalize()}: not enough data (0 of {g.total}).")
            continue
        clear = [(a[1], b[1]) for a, b in mine if "middle" not in (a[1], b[1])]
        same = sum(a == b for a, b in clear)
        other, near = len(clear) - same, len(mine) - len(clear)
        call = "can't call it" if not clear else "split" if same == other else "yes" if same > other else "no"
        calls.append(call)
        if call in ("yes", "no"):
            call = f"mostly {call}" if 2 * max(same, other) > len(mine) else \
                f"more {call} than {'no' if call == 'yes' else 'yes'}"
        parts.append(f"{g.name.capitalize()}: {call}, {same} same side, {other} switched" +
                     (f", {near} too near the middle to say" if near else "") + f" ({g.of(len(mine))} had both beats).")
        evidence += [ref("courseside", "boat_legs", i) for pair in mine for i, _ in pair]
    if not calls:
        return z.r.missing("L7", "No leader has enough GPS on both of the first two beats.")
    if {"yes", "no"} <= set(calls):
        parts.append("The groups differ.")
    if z.us in paired:
        a, b = paired[z.us]
        parts.append(f"Us: {a[1]}, then {b[1]}.")
        evidence += [ref("courseside", "boat_legs", i) for i, _ in (a, b)]
    else:
        parts.append("Us: not enough data on both beats.")
    z.put("L7", parts, f"Each boat's own first beat against its own second, by average side looking upwind. Within {middle:g} m "
          "of the middle line counts as neither (proposed).", evidence)


def answer(self):
    z = Rules(self)
    if not z.groups:
        for n in range(1, 8):
            self.missing(f"L{n}", "The leader groups are missing.")
        return
    for rule in (start, sides, gains, cone, turns, gate, second_beat):
        rule(z)
