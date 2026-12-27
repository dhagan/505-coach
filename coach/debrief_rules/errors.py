"""S4 E: where were our mistakes?

Each answer gives the verdict first, then the numbers. The limits are proposed, not approved by the
owner, and live in config/debrief-errors-defaults.json.
"""
import json
from math import isfinite
from pathlib import Path
from statistics import median

from ..debrief import BL, GROUPS, KNOT, fmt, ref, rows
from ..lengths import spot

DEFAULTS = Path(__file__).resolve().parents[2] / "config" / "debrief-errors-defaults.json"
SEC = 1_000_000
YES, MAYBE, NO, SAME, SPLIT, UNSURE = "yes", "maybe", "no", "about the same", "the groups disagree", "can't say"


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "debrief-errors-config-1":
        raise ValueError("invalid debrief errors configuration schema")
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("debrief errors limits must be positive numbers")
    return cfg


def headline(found):
    """'Yes.' when every part agrees, else 'Yes on leg 4; no on leg 1.' `found` is [(label, verdict)]."""
    seen = {}
    for label, verdict in found:
        seen.setdefault(verdict, []).append(label)
    order = [v for v in (YES, MAYBE, NO, SAME, SPLIT, UNSURE) if v in seen]
    text = order[0] if len(order) == 1 else "; ".join(f"{v} on {join(seen[v])}" for v in order)
    return text[0].upper() + text[1:] + "."


def join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def number(v):
    return fmt(v, 0 if float(v).is_integer() else 1)


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


class Errors:
    def __init__(self, report, cfg):
        self.r, self.cfg = report, cfg
        self.own, self.put, self.missing = report.own, report.put, report.missing
        members = report.data.get("cohorts", {})
        self.names = {g: f"{g} top {len(members.get(g, []))}" for g in GROUPS}
        self.members = {g: sum(m.get("tracker_sail") != report.subject for m in members.get(g, [])) for g in GROUPS}
        self.sails = {g: {m.get("tracker_sail") for m in members.get(g, [])} - {None, report.subject} for g in GROUPS}

    def theirs(self, source, key, value, where=lambda r: True):
        """{group: (median, boats with data, evidence)}, one value per boat, each group on its own."""
        out = {}
        for g in GROUPS:
            each, found = {}, []
            for i, r in rows(self.r.data.get(source, {}), key):
                if r.get("sail") in self.sails[g] and where(r) and (v := value(r)) is not None:
                    each.setdefault(r["sail"], []).append(v)
                    found.append(ref(source, key, i))
            if len(each) >= self.cfg["minimum_group"]:
                out[g] = (median(median(x) for x in each.values()), len(each), found)
        return out

    def beside(self, groups, label=number):
        return "theirs " + " and ".join(f"{label(v[0])} ({self.names[g]})" for g, v in groups.items())

    def counts(self, groups):
        return " and ".join(f"{v[1]} of the {self.names[g]}" for g, v in groups.items())

    def proof(self, *groups):
        return unique(e for found in groups for v in found.values() for e in v[2])

    def found(self, key, *when):
        """A mistake we name, and where: a time in microseconds, or words such as "leg 4"."""
        self.r.moments.setdefault(key, []).extend(w for w in when if w is not None)
        self.r.mistakes.setdefault(key, []).extend(w for w in (w if isinstance(w, str) or w is None else self.where(w) for w in when) if w)

    def where(self, us):
        """Leg, share of it and metres to the mark, never the clock: that is how the owner wants a moment named."""
        return spot(self.r.data.get("places"), self.r.subject, us)

    def whole(self, *groups):
        """Every boat of every group had data."""
        return all(set(found) == {g for g in GROUPS if self.sails[g]} and all(v[1] >= self.members[g] for g, v in found.items()) for found in groups)

    def supported(self, source, leg, sail):
        return any(r.get("leg") == leg and r.get("sail") == sail and r.get("supported")
                   for r in self.r.data.get(source, {}).get("boat_legs", []))


def unique(evidence):
    return [dict(artifact=a, pointer=p) for a, p in dict.fromkeys((e["artifact"], e["pointer"]) for e in evidence)]


def verdict(flags, same=False):
    """One word from one True/False per group."""
    return YES if all(flags) else SPLIT if any(flags) else SAME if same else NO


def answer(self):
    x = Errors(self, read_config())
    for rule in (start, rolled, first_tack, headers, turn_counts, corners, angles, overstood, cone, roundings,
                 gate, run_side, slow_turns):
        rule(x)
    self.missing("E16","Overlapping candidate losses cannot yet be ranked without double counting.")


def our_start(x, *ids):
    found = [(i, r) for i, r in x.own("start", "starts") if r.get("after_opening_s") is not None]
    if not found:
        for id in ids:
            x.missing(id, "Our start through the gate was not found in the GPS.")
        return None, None
    return found[0]


def start(x):
    i, r = our_start(x, "E1")
    if r is None:
        return
    when = x.theirs("start", "starts", lambda s: s.get("behind_gate_boat_m"))
    pace = x.theirs("start", "starts", lambda s: s.get("crossing_share"))
    if not when:
        return x.missing("E1", "Too few leaders with a measured start to compare with.")
    if r.get("behind_gate_boat_m") is None:
        return x.missing("E1", "The PIN has no GPS as we crossed behind it.")
    behind, limit = r["behind_gate_boat_m"], x.cfg["late_behind_pin_lengths"]
    late = behind >= limit * BL
    share = r.get("crossing_share")
    if late:
        x.found("late", r.get("start_us"))
    slow = {g: v[0] - share > x.cfg["slow_share"] for g, v in pace.items()} if share is not None else {}

    def says(word, flags):
        if not flags:
            return f"{word} not known"
        if all(flags.values()) or not any(flags.values()):
            return word if all(flags.values()) else "not " + word
        return f"{word} against the {x.names[next(g for g in flags if flags[g])]} only"

    if slow and all(slow.values()):
        x.found("slow_start", r.get("start_us"))
    mixed = slow and late != any(slow.values())
    lead = ("Yes: " if late or any(slow.values()) else "No: ") + ("late" if late else "not late") + (" but " if mixed else " and ") + says("slow", slow) + "."
    text = f"{lead} We crossed {behind / BL:.1f} BL behind the PIN; {x.beside(when, lambda v: f'{v / BL:.1f} BL')}."
    if slow:
        text += f" Speed at the gate was {share:.0%} of our settled speed; {x.beside(pace, lambda v: f'{v:.0%}')}."
    x.put("E1", text, f"GPS gate crossing, not official. Late is not always wrong. Late is {limit:g} BL or more behind the PIN. "
          f"Slow is {x.cfg['slow_share']:.0%} of settled speed below theirs (proposed). Data from {x.counts(when)}.",
          [ref("start", "starts", i)] + x.proof(when, pace),
          dict(clear=abs(behind - limit * BL) >= BL and bool(slow) and len(set(slow.values())) == 1, direct=True, whole=x.whole(when, pace)))


def rolled(x):
    """The owner's meaning: in a boat's wind shadow or its back wind, and we had to tack away."""
    i, r = our_start(x, "E2")
    if r is None:
        return
    if r.get("bad_air") is None:
        return x.missing("E2", "Without a wind direction on the first beat, nobody's bad air can be placed.")
    cfg, found = x.r.data["start"].get("config", {}), r["bad_air"]
    left = [b for b in found if b["tacked_us"] is not None]
    met = lambda b: f"{b['sail']}'s {b['kind']}" + (
        f" from {b['sailed_before_lengths']:.0f} BL after our start" if b.get("sailed_before_lengths") is not None else "")
    if left:
        x.found("rolled", *(b["start_us"] for b in left))
        text = f"Yes. In {met(left[-1])}, for {left[-1]['lengths']:.0f} BL, then we tacked away."
        if len(left) > 1:
            text += f" Also in bad air from {join(list(dict.fromkeys(b['sail'] for b in left[:-1])))}."
    elif found:
        worst = max(found, key=lambda b: (b["lengths"], b["sail"]))
        text = f"No. In {met(worst)}, for {worst['lengths']:.0f} BL, but we didn't tack away from it."
    else:
        text = "No. No boat's bad air reached us for long enough to count."
    # The same thing the other way round: who tacked out of our bad air.
    beaten = [(j, s) for j, s in rows(x.r.data["start"], "starts") if any(b["sail"] == x.r.subject and b["tacked_us"] is not None for b in s.get("bad_air") or [])]
    if beaten:
        rank = {m.get("tracker_sail"): m.get("overall_rank") for m in x.r.data.get("cohorts", {}).get("results", [])}
        names = [f"{s['sail']}{f', a top 10 boat ({rank[s["sail"]]} overall)' if (rank.get(s['sail']) or 99) <= x.cfg['top_boats'] else ''}" for _, s in beaten]
        text += f" We rolled {'; '.join(names)}."
    x.put("E2", text, f"Rolled is sitting in a boat's wind shadow or back wind for {cfg.get('bad_air_lengths', 5):g} BL and then tacking away. Shadow is within "
          f"{cfg.get('shadow_lengths', 6):g} BL downwind of a boat; back wind is within {cfg.get('backwind_lengths', 3):g} BL of one ahead and to leeward (proposed). "
          "Wind is estimated from the fleet, and GPS is good to about a boat length.", [ref("start", "starts", i)] + [ref("start", "starts", j) for j, _ in beaten], dict(clear=True, direct=False))


def first_tack(x):
    i, r = our_start(x, "E3")
    if r is None:
        return
    if r.get("first_tack_s") is None:
        return x.missing("E3", "No first tack was found on our first beat.")
    far = lambda s: None if s.get("first_tack_s") is None or not s.get("crossing_share") or not s.get("crossing_mps") else \
        s["first_tack_s"] * s["crossing_mps"] / s["crossing_share"] / BL
    group = x.theirs("start", "starts", far)
    if not group:
        return x.missing("E3", "Too few leaders with a first tack to compare with.")
    waited, ours, limit = r["first_tack_s"], far(r), x.cfg["early_tack_lengths"]
    if ours is None:
        return x.missing("E3", "Our settled speed off the start is not known, so the first tack has no distance.")
    early = verdict([v[0] - ours >= limit for v in group.values()])
    word = {YES: "We tacked early", NO: "No, not early", SPLIT: "Early against the " + next((x.names[g] for g, v in group.items() if v[0] - ours >= limit), "") + " only"}[early]
    if early == YES:
        x.found("early_tack", None if r.get("start_us") is None else r["start_us"] + round(waited * SEC))
    text = f"{word}: first tack {ours:.0f} BL after our start; {x.beside(group, lambda v: f'{v:.0f} BL')}."
    proof = [ref("start", "starts", i)] + x.proof(group)
    if early != NO:
        turn = next(((j, t) for j, t in x.own("turncost", "turns") if t.get("kind") == "tack" and t.get("leg") == 1
                     and r.get("start_us") is not None and abs((t["start_us"] - r["start_us"]) / SEC - waited) < 1), None)
        if turn and turn[1].get("lost_m") is not None:
            text += (f" The tack itself cost {turn[1]['lost_m'] / BL:.1f} BL." if turn[1]["lost_m"] >= x.cfg["tack_noise_m"] else
                     " The tack itself cost too little to measure.")
            proof.append(ref("turncost", "turns", turn[0]))
        else:
            text += " What it cost could not be measured."
    x.put("E3", text, "GPS shows that we tacked, not that we had to. Any cost is the turn alone, not the side it took us to. "
          f"Early means {limit:g} BL or more sooner. Lengths are at each boat's own settled speed. Data from {x.counts(group)}.", proof,
          dict(clear=early != SPLIT and all(abs(v[0] - ours - limit) >= 1 for v in group.values()), direct=True, whole=x.whole(group)))


def headers(x):
    shift = {l["leg"]: (i, l["shift"]["status"]) for i, l in rows(x.r.data.get("tacks", {}), "legs")
             if l.get("kind") == "beat" and l.get("shift")}
    station = {l["leg"]: (i, l["verdict"]) for i, l in rows(x.r.data.get("windcheck", {}), "legs")}
    own = {r["leg"]: (i, r) for i, r in x.own("tacks", "boat_legs")}
    found, parts, proof = [], [], []
    for leg in sorted(shift):
        i, status = shift[leg]
        if status != "supported" or leg not in own:
            continue
        j, r = own[leg]
        total = {s: {k: sum(t["state_seconds"].get(k, 0) for t in r["tacks"] if t["side"] == s) for k in ("header", "lift")}
                 for s in ("port", "starboard")}
        head, lift = (sum(total[s][k] for s in total) for k in ("header", "lift"))
        if head + lift == 0 and not any(t["state_seconds"].get("average", 0) for t in r["tacks"]):
            continue
        backing = station.get(leg, (None, None))[1]
        # One wind reading lasts this long, so a smaller difference is no difference.
        step = x.r.data["tacks"].get("config", {}).get("shift_step_s", 60)
        says = UNSURE if backing != "backed" else SAME if abs(head - lift) <= step else YES if head > lift else NO
        found.append((f"leg {leg}", says))
        why = {"backed": "", None: " Not checked against wind stations.", "not_backed": " Wind stations did not turn the same way.",
               }.get(backing, " Wind stations could not confirm it.")
        parts.append(f"Leg {leg}: {head:.0f} s on likely headers (port {total['port']['header']:.0f}, starboard "
                     f"{total['starboard']['header']:.0f}), {lift:.0f} s on lifts.{why}")
        proof += [ref("tacks", "legs", i), ref("tacks", "boat_legs", j)]
        if backing:
            proof.append(ref("windcheck", "legs", station[leg][0]))
    if not found:
        return x.missing("E4", "No wind shift was clear enough on a beat we have GPS for." if shift else
                         "There is no wind shift analysis for a beat.")
    vague = [str(leg) for leg in sorted(shift) if shift[leg][1] != "supported"]
    if vague:
        parts.append(f"No clear shift on leg {join(vague)}.")
        proof += [ref("tacks", "legs", shift[int(v)][0]) for v in vague]
    if any(v == YES for _, v in found):
        x.found("E4", *(label for label, v in found if v == YES))
    x.put("E4", " ".join([headline(found)] + parts), "Shifts are estimated from the fleet's courses. "
          "We only say yes or no where wind stations back the shift. Tide can look like a shift.", proof)


def compare_counts(x, id, source, key, value, where, cover, kinds, how, lack, limit=None):
    """Our number of turns on each leg against each group, one verdict a leg."""
    found, parts, proof, counts, firm, whole = [], [], [], [], True, True
    for i, r in x.own(source, key):
        if not where(r) or value(r) is None:
            continue
        leg = r["leg"]
        if cover and not x.supported(cover, leg, x.r.subject):
            continue
        group = x.theirs(source, key, value, lambda p: where(p) and p.get("leg") == leg and
                         (not cover or x.supported(cover, leg, p["sail"])))
        if not group:
            continue
        past = lambda n: n >= x.cfg["extra_turns"] if limit is None else n > limit
        more = [past(value(r) - v[0]) for v in group.values()]
        fewer = all(past(v[0] - value(r)) for v in group.values())
        found.append((f"leg {leg}", verdict(more, same=not fewer)))
        firm &= found[-1][1] != SPLIT
        whole &= x.whole(group)
        parts.append(f"Leg {leg}: {many(value(r), kinds)}, {x.beside(group)}.")
        proof += [ref(source, key, i)] + x.proof(group)
        counts.append(f"leg {leg}, {x.counts(group)}")
    if not found:
        return x.missing(id, lack)
    parts += left_out({r["leg"] for _, r in rows(x.r.data[source], key) if where(r)}, found)
    x.put(id, " ".join([headline(found)] + parts), f"{how} " + (f"More means at least {x.cfg['extra_turns']} extra (proposed). " if limit is None else
          f"More means over {limit} extra, as the regatta's top three usually differ by {limit}. ") +
          f"Data from: {'; '.join(counts)}.", unique(proof), dict(clear=firm, direct=True, whole=whole))
    if any(v == YES for _, v in found):
        x.found(id, *(label for label, v in found if v == YES))


def left_out(legs, found):
    """One line for legs the fleet sailed that we cannot judge for us."""
    done = {label for label, _ in found}
    gone = [str(n) for n in sorted(legs) if f"leg {n}" not in done]
    return [f"Leg {join(gone)} left out: not enough GPS."] if gone else []


def turn_counts(x):
    counted = "Counted from GPS, only on legs with full tracks. It does not show whether an extra one paid."
    compare_counts(x, "E5", "straightline", "boat_legs", lambda r: r.get("turns"), lambda r: r.get("kind") == "beat",
                   "courseside", "tack", counted, "No beat has a full track for us and enough leaders, so tacks may be missing from the count.", x.cfg["extra_tacks"])
    compare_counts(x, "E13", "gybes", "boat_legs", lambda r: r.get("gybe_count"), lambda r: True,
                   "gybes", "gybe", counted, "No run has a full track for us and enough leaders, so gybes may be missing from the count.", x.cfg["extra_gybes"])


def cone(x):
    near = lambda r: r.get("radius_m") == 300 and r.get("status") == "measured"
    compare_counts(x, "E9", "topcone", "approaches", lambda r: r.get("tacks"), near, None, "tack",
                   "Tacks still to make from 300 m (proposed distance).", "Our last 300 m to a windward mark was not fully tracked.")


def corners(x):
    paid = {l["leg"]: (i, l) for i, l in rows(x.r.data.get("courseside", {}), "legs")}
    lay = {r["leg"]: (i, r) for i, r in x.own("laylines", "boat_legs")}
    found, parts, proof, firm = [], [], [], True
    for i, r in x.own("tacks", "boat_legs"):
        leg = r["leg"]
        if leg not in paid or leg not in lay or not paid[leg][1].get("line_m"):
            continue
        k, judged = lay[leg]
        if (not x.supported("courseside", leg, x.r.subject) or len(judged["tacks"]) != len(r["tacks"]) or not r["tacks"]
                or judged["tacks"][-1]["status"] != "last_tack"):
            continue
        # We were at the edge once we had to tack for the mark: at our last tack, or where we first sailed past the layline.
        edge = next((n for n, t in enumerate(judged["tacks"]) if t["status"] == "overstood"), len(r["tacks"]) - 2) + 1
        left = sum(t["metres"] for t in r["tacks"][edge:]) / paid[leg][1]["line_m"]
        # Port tack comes in from the left looking at the windward mark, starboard from the right.
        side = "left" if r["tacks"][edge]["side"] == "port" else "right"
        result = paid[leg][1].get("paid") or {}
        good = result.get("side") if result.get("status") == "clear" else None
        early = left >= x.cfg["corner_share"]
        firm &= abs(left - x.cfg["corner_share"]) >= .05                    # not on the limit itself
        found.append((f"leg {leg}", NO if not early or good == side else YES if good else UNSURE))
        parts.append(f"Leg {leg}: " + (f"at the {side} edge with {left:.0%} of the beat's length still to sail; " + (
            f"the {good} paid." if good else "neither side clearly paid.") if early else
            f"not at the edge until {left:.0%} of the beat's length was left."))
        proof += [ref("tacks", "boat_legs", i), ref("laylines", "boat_legs", k), ref("courseside", "legs", paid[leg][0])]
    if not found:
        return x.missing("E6", "Our track or the layline into the windward mark is not clear enough to place the edge.")
    gone = [str(n) for n in sorted(paid) if f"leg {n}" not in dict(found)]
    if gone:
        parts.append(f"Leg {join(gone)}: the edge is not clear enough to place.")
    if any(v == YES for _, v in found):
        x.found("E6", *(label for label, v in found if v == YES))
    x.put("E6", " ".join([headline(found)] + parts), "The edge is the estimated layline. A corner means reaching it with "
          f"{x.cfg['corner_share']:.0%} or more of the beat's length still to sail (proposed). A side that paid is a link "
          "across the fleet, not proof.", proof, dict(clear=firm and not gone and all(v in (YES, NO) for _, v in found), direct=False))


def angles(x):
    for kind, id in (("beat", "E7"), ("run", "E12")):
        angle_rule(x, kind, id)


def steady_and_after(x, kind):
    """Same-minute differences from the leaders, with the first minute after a leeward mark kept apart."""
    from ..straightline import compare, side_summary
    data = x.r.data["straightline"]
    legs = {r["leg"] for r in data["boat_legs"] if r["kind"] == kind}
    ends = {max(r["controls"]) + 1: r["end_us"] for _, r in x.own("roundings", "roundings") if r.get("end_us") is not None}
    blocks = [(i, b) for i, b in rows(data, "blocks") if b["leg"] in legs]
    mine = [(i, b) for i, b in blocks if b["sail"] == x.r.subject]
    fresh = lambda b: kind == "beat" and b["leg"] in ends and b["start_us"] < ends[b["leg"]] + x.cfg["after_mark_s"] * SEC
    out = {}
    for g in GROUPS:
        peers = {}
        for i, b in blocks:
            if b["sail"] in x.sails[g]:
                peers.setdefault((b["leg"], b["side"], b["slot"]), []).append((b["sail"], b))
        done = lambda want: compare([b for _, b in mine if fresh(b) == want], peers, dict(minimum_peers=x.cfg["minimum_group"]))
        steady, after = done(False), done(True)
        out[g] = {s: side_summary([r for r in steady if r["side"] == s]) for s in ("port", "starboard")}, after
    return out, [ref("straightline", "blocks", i) for i, _ in mine]


def clear(v, error, limit, cfg):
    return 0 if error is None or abs(v) < limit or abs(v) < cfg["errors"] * error else 1 if v > 0 else -1


def angle_rule(x, kind, id):
    own = [(i, r) for i, r in x.own("straightline", "comparisons") if r.get("kind") == kind]
    lack = f"Too little {'upwind' if kind == 'beat' else 'downwind'} sailing in the same minutes as the leaders."
    if not own:
        return x.missing(id, lack)
    proof, after = [ref("straightline", "comparisons", i) for i, _ in own], {}
    seen = {r["cohort"]: {s: r.get(s) or {} for s in ("port", "starboard")} for _, r in own}
    if x.r.data["straightline"].get("blocks"):
        made, blocks = steady_and_after(x, kind)
        proof += blocks
        seen, after = {g: v[0] for g, v in made.items()}, {g: v[1] for g, v in made.items()}
    # Beat: a wider angle is low, a closer one is high, which on a beat is pinching. Same signs on a run.
    wide = "lower" if kind == "beat" else "deeper"
    words = {1: "too low", -1: "pinching" if kind == "beat" else "too high"}
    states, parts, boats, thin, unclear = {}, [], {}, [], False
    for side in ("port", "starboard"):
        texts = {}
        for g in GROUPS:
            b = seen.get(g, {}).get(side, {})
            if b.get("blocks", 0) < x.cfg["minimum_blocks"] or b.get("angle_deg") is None:
                continue
            boats.setdefault(g, set()).update(b["boats"])
            way = clear(b["angle_deg"], b["angle_error"], x.cfg["angle_deg"], x.cfg)
            gain = clear(b["progress_mps"], b["progress_error"], x.cfg["progress_mps"], x.cfg)
            states[side, g] = way, gain
            turn = ("same angle" if abs(b["angle_deg"]) < x.cfg["angle_deg"] else "angle too variable to call") if not way else f"{abs(b['angle_deg']):.0f}° {wide if way > 0 else 'higher'}"
            if way and (pace := clear(b["speed_mps"], b["speed_error"], x.cfg["progress_mps"], x.cfg)):
                turn += f" and {'faster' if pace > 0 else 'slower'}"
            made = "no clear gain or loss" if not gain else (
                f"{'gained' if gain > 0 else 'lost'} {abs(b['progress_metres']) / BL:.0f} BL in {b['seconds'] / 60:.0f} min")
            texts[g] = f"{turn}, {made}"
            unclear |= turn.startswith("angle")
        if not texts:
            thin.append(side)
        elif len(texts) == 2 and len(set(texts.values())) == 1:
            parts.append(f"{side.capitalize()}: {texts['race']} against both groups.")
        else:
            parts.append(f"{side.capitalize()}: " + "; ".join(f"{t} against the {x.names[g]}" for g, t in texts.items()) + ".")
    if not states:
        return x.missing(id, lack)
    faults = []
    for side in ("port", "starboard"):
        here = {g: states[side, g] for g in GROUPS if (side, g) in states}
        bad = {g: v[0] for g, v in here.items() if v[0] and v[1] < 0}
        if bad and len(set(bad.values())) == 1:
            faults.append(f"{words[next(iter(bad.values()))]} on {side}"
                          + ("" if len(bad) == len(here) else f" against the {x.names[next(iter(bad))]} only"))
        elif bad:
            faults.append(f"the groups disagree on {side}")
    if faults:
        for word in ("too low", "pinching", "too high"):
            if any(f.startswith(word) for f in faults):
                x.found(f"{id} {word}", *(f"on {side}" for side in ("port", "starboard") if any(f.startswith(f"{word} on {side}") for f in faults)))
        lead = "Yes, " + "; ".join(f if kind == "beat" else f.replace("too low", "too deep") for f in faults) + "."
    elif any(v[0] for v in states.values()):
        lead = "No clear cost from our angle."
    else:
        lead = "No clear fault in our angle." if unclear else "No, our angle was about the same."
    weak = [s for s in ("port", "starboard") if any(v == (0, -1) for (side, _), v in states.items() if side == s)]
    if weak and not faults:
        lead = lead[:-1] + f", but we made slower progress on {join(weak)}."
    if thin:
        parts.append(f"Too little to compare on {join(thin)}.")
    first = [f"{abs(d):.0f}° {'lower' if d > 0 else 'higher'} than the {x.names[g]}" for g, found in after.items() if found
             and abs(d := sum(r["seconds"] * r["angle_deg"] for r in found) / sum(r["seconds"] for r in found)) >= x.cfg["angle_deg"]]
    if first:
        parts.append(f"First minute after the leeward mark: {' and '.join(first)} (too short to judge).")
    elif any(after.values()):
        parts.append("First minute after the leeward mark: about the same angle.")
    x.put(id, " ".join([lead] + parts), "Same minute, tack and leg. Angle is to the estimated wind, progress is over the ground. "
          f"Counts from {x.cfg['angle_deg']}° and {x.cfg['progress_mps'] * KNOT:.1f} kn, and {x.cfg['errors']} times the error (proposed). "
          f"Data from {' and '.join(f'{len(boats[g])} of the {x.names[g]}' for g in GROUPS if g in boats)}.", proof,
          dict(clear=bool(faults) and not any("disagree" in f or "only" in f for f in faults), direct=False))


def overstood(x):
    lay = [(i, r) for i, r in x.own("laylines", "boat_legs") if r.get("judged", 0) > 0]
    if not lay:
        return x.missing("E8", "No tack of ours could be judged against a layline.")
    total = lambda k: sum(r.get(k) or 0 for _, r in lay)
    when = [w for _, r in lay for t in r.get("tacks", []) if t["status"] == "overstood" and t.get("layline_us") is not None and (w := x.where(t["layline_us"]))]
    text = (f"Yes, {many(total('overstood'), 'time')}: {total('extra_m') / BL:.1f} BL extra{', past the layline from ' + '; '.join(when) if when else ''}." if total("overstood") else
            f"No clear overstand in the {many(total('judged') - total('possible'), 'tack')} we could judge.")
    if total("overstood"):
        x.found("E8", *(t.get("layline_us") for _, r in lay for t in r.get("tacks", []) if t["status"] == "overstood"))
    vague = total("possible") + total("unknown")
    if vague:
        text += f" {vague} more {'was' if vague == 1 else 'were'} too close or unclear to call."
    short = x.r.data["laylines"].get("config", {}).get("short_overstand_lengths", 6)
    legs, proof = {r["leg"] for _, r in lay}, []
    usual = {}
    for g in GROUPS:
        each = {}
        for i, r in enumerate(x.r.data["laylines"]["boat_legs"]):
            if r["sail"] in x.sails[g] and r["leg"] in legs and r.get("judged"):
                each.setdefault(r["sail"], []).append(r.get("extra_m") or 0)
                proof.append(ref("laylines", "boat_legs", i))
        whole = [sum(v) for v in each.values() if len(v) == len(legs)]        # judged on every beat we were
        if len(whole) >= x.cfg["minimum_group"]:
            usual[g] = median(whole) / BL, sum(v > 0 for v in whole), len(whole)
    if usual:
        text += " Theirs, usual boat: " + " and ".join(
            f"{v:.1f} BL extra ({x.names[g]}, {k} of {n} overstood)" for g, (v, k, n) in usual.items()) + "."
    x.put("E8", text, f"Laylines are estimated from the fleet's courses. A loss under {short} BL is left out.",
          [ref("laylines", "boat_legs", i) for i, _ in lay] + (proof if usual else []), dict(clear=bool(total("overstood")) or not vague, direct=False))


def roundings(x):
    """Width in, width out and speed out are judged apart: a wide boat may still come out fast."""
    faults, proof, seen, counts, parts, firm, whole = {}, [], [], [], [], True, True
    measures = (("width_in_m", "wide in", lambda a, b: a > max(b, x.cfg["wide_in_lengths"] * BL), lambda v: f"{v / BL:.1f} BL"),
                ("width_out_m", "wide out", lambda a, b: a > max(b, x.cfg["wide_out_lengths"] * BL), lambda v: f"{v / BL:.1f} BL"),
                ("speed_out_mps", "slow out", lambda a, b: b - a >= x.cfg["slow_out_share"] * b, lambda v: f"{v * KNOT:.1f} kn"))
    absent = []
    for i, r in x.own("roundings", "roundings"):
        name, texts, any_group = "/".join(r["marks"]), [], False
        same = lambda p: p.get("controls") == r["controls"]
        for key, word, bad, label in measures:
            group = x.theirs("roundings", "roundings", lambda p: p.get(key), same)
            if r.get(key) is None:
                absent.append(name)
                continue
            if not group:
                continue
            any_group = True
            proof += [ref("roundings", "roundings", i)] + x.proof(group)
            counts.append(min(v[1] for v in group.values()))
            flags = {g: bad(r[key], v[0]) for g, v in group.items()}
            if key != "speed_out_mps":                                          # widths are good to about a length
                wide = x.cfg["wide_in_lengths" if key == "width_in_m" else "wide_out_lengths"] * BL
                firm &= all(abs(r[key] - max(v[0], wide)) >= BL for v in group.values())
            else:
                firm &= not any(flags.values())                                 # there is no agreed error for speed out
            whole &= x.whole(group)
            if any(flags.values()):
                only = "" if all(flags.values()) else f" against the {x.names[next(g for g in flags if flags[g])]} only"
                text = f"{word}{only}, {label(r[key])}, {x.beside(group, label)}"
                if key == "speed_out_mps":
                    text += lost_out(x, r, same)
                texts.append(text)
        if any_group:
            seen.append(name)
        if texts and not any("slow out" in t for t in texts) and r.get("speed_out_mps") is not None:
            more = lost_out(x, r, same)
            texts.append("speed out was not slow" + (more if ". Lost" in more else ""))
        if texts:
            faults[name] = texts
            parts.append(f"{name}: {'. '.join(t[0].upper() + t[1:] for t in texts)}.")
    if not seen:
        return x.missing("E10", "No rounding of ours has a width or speed out to compare with enough leaders.")
    if faults:
        x.found("E10", *faults)
    lead = f"Yes, at {len(faults)} of {len(seen)} roundings." if faults else f"No, at none of {len(seen)} roundings."
    if absent:
        parts.append(f"Not everything measured at {join(list(dict.fromkeys(absent)))}.")
    x.put("E10", " ".join([lead] + parts), f"GPS on the boat and the mark. Wide is over {x.cfg['wide_in_lengths']:g} BL in or {x.cfg['wide_out_lengths']:g} BL out, and wider than theirs: "
          f"three in four of the regatta's top three were inside that. Slow out is {x.cfg['slow_out_share']:.0%} under theirs (proposed). At least {min(counts)} boats of each group had data at each mark.", unique(proof),
          dict(clear=firm, direct=True, whole=whole and not absent))


def lost_out(x, r, same):
    """Lengths lost getting away, at our own rate after the mark, only where the gap is bigger than the 2 s the measure is good to."""
    group = x.theirs("roundings", "roundings", lambda p: p.get("lost_out_s"), same)
    if r.get("lost_out_s") is None or not group:
        return ""
    gaps = [r["lost_out_s"] - v[0] for v in group.values()]
    if min(gaps) < x.cfg["rounding_s"]:
        return ". What we lost getting away is too close to call"
    pace, unit = (r["after_mps"] / BL, "BL") if r.get("after_mps") else (1, "s")
    low, high = f"{min(gaps) * pace:.0f}", f"{max(gaps) * pace:.0f}"
    return f". Lost {low if low == high else low + ' to ' + high} {unit} more getting away"


def gate(x):
    gates = {g["leg"]: (i, g) for i, g in rows(x.r.data.get("gatechoice", {}), "gates") if g.get("status") == "measured"}
    found, parts, proof, reasons = [], [], [], []
    for i, r in x.own("gatechoice", "boat_legs"):
        if r["leg"] not in gates or r.get("side") not in ("left", "right"):
            if r["leg"] in gates:
                reasons.append(r.get("reason") or "which mark we took is not known")
            continue
        j, g = gates[r["leg"]]
        up, out = g.get("upwind") or {}, g.get("outcome") or {}
        better = up.get("side") if up.get("status") == "likely" else None
        did = out.get("better") if out.get("status") == "clear" else None
        other = next((m["name"] for m in g["marks"] if m["looking_downwind"] != r["side"]), "the other mark")
        if better and did and better != did:
            says, text = UNSURE, "the wind estimate and the boats that split there point to different marks"
        elif did or better:
            says = NO if (did or better) == r["side"] else YES if did else MAYBE
            text = (f"our mark was about {up['metres'] / BL:.1f} BL further upwind" if better == r["side"] else
                    f"{other} was about {up['metres'] / BL:.1f} BL further upwind" if better else "the marks were about level")
            text += (f", and boats that took {'our mark' if did == r['side'] else other} did better" if did else
                     ", but boats that split there show no clear gain" if out.get("status") == "not_clear" else
                     ", but too few boats split there to check")
        else:
            says, text = SAME, "neither mark was clearly further upwind"
        found.append((r.get("mark") or g["name"], says))
        parts.append(f"We took {r.get('mark') or 'the ' + r['side'] + ' mark'}; {text}.")
        proof += [ref("gatechoice", "gates", j), ref("gatechoice", "boat_legs", i)]
    if not found:
        return x.missing("E11", f"At the gate: {reasons[0]}." if reasons else "No leeward gate with a choice of two marks was measured.")
    if any(v == YES for _, v in found):
        x.found("E11", *(label for label, v in found if v == YES))
    x.put("E11", " ".join([headline(found)] + parts), "Rests on a wind direction estimated from the fleet, good to a few degrees. "
          "Traffic, room and tide are not known.", proof, dict(clear=all(v in (YES, NO) for _, v in found), direct=False))


def run_side(x):
    legs = {l["leg"]: (i, l) for i, l in rows(x.r.data.get("gybes", {}), "legs")}
    middle = x.r.data.get("gybes", {}).get("config", {}).get("middle_m", 50)
    found, parts, proof = [], [], []
    for i, r in x.own("gybes", "boat_legs"):
        if r["leg"] not in legs:
            continue
        if not r.get("supported") or r.get("mean_offset_m") is None:
            continue
        leg, offset = r["leg"], r["mean_offset_m"]
        j, l = legs[leg]
        ours = "middle" if abs(offset) < middle else "right" if offset > 0 else "left"
        paid = l.get("paid") or {}
        good = paid.get("side") if paid.get("status") == "clear" else None
        found.append((f"leg {leg}", UNSURE if not good else YES if ours not in (good, "middle") else NO))
        text = f"Leg {leg}: we were mostly {ours}; " if ours != "middle" else f"Leg {leg}: we stayed near the middle; "
        text += f"the {good} paid" if good else "neither side clearly paid"
        if good and (l.get("paid_equal_gybes") or {}).get("status") != "clear":
            text += ", though fewer gybes may explain it"
        parts.append(text + ".")
        proof += [ref("gybes", "legs", j), ref("gybes", "boat_legs", i)]
    if not found:
        return x.missing("E14", "No run has a full enough track for us to know our side.")
    parts += left_out(legs, found)
    if any(v == YES for _, v in found):
        x.found("E14", *(label for label, v in found if v == YES))
    x.put("E14", " ".join([headline(found)] + parts), "Left and right looking downwind, on our average position. "
          "A side that paid is a link across the fleet, not proof.", proof, dict(clear=all(v in (YES, NO) for _, v in found), direct=False))


def slow_turns(x):
    """A turn is slow when it cost well over our own usual, by more than one turn can be measured to."""
    noise = x.r.data.get("turncost", {}).get("noise") or {}
    place, slow, checked, thin, proof, usuals, near = {}, [], [], [], [], [], []
    turns = {k: [] for k in ("tack", "gybe")}
    for i, t in x.own("turncost", "turns"):
        n = place[t["leg"], t["kind"]] = place.get((t["leg"], t["kind"]), 0) + 1
        if t.get("lost_m") is not None and t.get("status", "measured") == "measured":
            turns[t["kind"]].append((i, t, n))
    for kind, found in turns.items():
        if len(found) <= x.cfg["minimum_other_turns"]:
            thin.append(kind + "s")
            continue
        checked.append(many(len(found), kind))
        limit = max(x.cfg[f"slow_{kind}_lengths"] * BL, x.cfg["errors"] * ((noise.get(kind) or {}).get("spread_m") or 0))
        usuals.append(f"{max(0, median(t['lost_m'] for _, t, _ in found)) / BL:.1f} BL a {kind}")
        proof += [ref("turncost", "turns", i) for i, _, _ in found]
        for i, t, n in found:
            usual = max(0, median(o["lost_m"] for j, o, _ in found if j != i))      # a gain is only noise
            over = t["lost_m"] - usual - limit
            near.append((over > 0, abs(over) < x.cfg[f"{kind}_noise_m"]))
            if over > 0:
                x.found(f"slow_{kind}", t.get("start_us"))
                at = x.where(t["start_us"]) if t.get("start_us") is not None else None
                slow.append(f"{kind} {n} on {at + ',' if at else 'leg ' + str(t['leg'])} cost {t['lost_m'] / BL:.1f} BL; our others usually cost {usual / BL:.1f}")
    if not checked:
        return x.missing("E15", f"Too few measured turns to know our usual cost: more than {x.cfg['minimum_other_turns']} of a kind are needed.")
    text = (f"Yes, {len(slow)}: {'. '.join(slow)}." if slow else
            f"No, none of {join(checked)} stood out. Our usual cost: {join(usuals)}.")
    text = text.replace(". tack", ". Tack").replace(". gybe", ". Gybe")
    if thin:
        text += f" Too few measured {join(thin)} to judge."
    x.put("E15", text, f"Slow is over {x.cfg['slow_tack_lengths']:g} BL more than our usual tack, or {x.cfg['slow_gybe_lengths']:g} BL more than our usual gybe: "
          f"nine in ten of the regatta's top three were inside that. One tack is good to about {x.cfg['tack_noise_m'] / BL:.1f} BL, one gybe to {x.cfg['gybe_noise_m'] / BL:.0f}. "
          f"Checked {join(checked)}.", proof, dict(clear=not any(close for was_slow, close in near if was_slow or not slow), direct=True, whole=not thin))
