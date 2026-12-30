"""Holds the report's answers to what its own tables measured, so that no two pages of a race disagree.

Nothing is added up over legs, and nothing over the edges of a leg: a fast one would hide a slow one. An edge is the stretch
between two turns. The debrief's rules judge a whole race at once, so where they differ from the edges, the edges count:

* Angle: judged on every edge, by the same comparison and the same loss as the map and the tables show.
* Overstanding: each one on its own.
* Side: judged leg by leg, by what our side gained or lost next to the top ten, on every beat and run where a side clearly paid.
* Roundings: a wide or slow one isn't a mistake if it cost no more than the top ten's at the same mark.

The debrief's questions, limits and rule for how sure it is are not changed.
"""
from collections import namedtuple
import re

# `lines` holds a Line for each edge, leg or mark judged; `text` is the whole answer in words. `where` is for the list of mistakes:
# (mistake, [(place, BL or None)], sure, True if the BL is an estimate).
Answer = namedtuple("Answer", "text sure lines where", defaults=((), ()))
Line = namedtuple("Line", "text sure why wrong", defaults=(None, True))
YES = "Yes"
DOUBTS = {"short": "too few minutes with enough of the top ten beside you", "uneven": "the difference jumped around from minute to minute", "gps": "the GPS is not clear there"}


def join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def answers(race, rules, angle, least):
    """{question: Answer} for the questions the tables can settle. `angle` is in degrees and `least` in BL: less is not called a loss."""
    out = {"E8": overstood(race, rules["E8"]), "E10": roundings(race, rules["E10"]), "E14": sides(race, least)}
    for id, kind in (("E7", "beat"), ("E12", "run")):
        out[id] = angles(race, id, kind, rules[id], angle, least)
    return {id: a for id, a in out.items() if a}


def off_angle(race, kind, limit, least):
    """Every edge of this kind of leg that lost, where we were higher or lower than the top ten and lost by it."""
    return [e for e in race.edges() if e["kind"] == kind and e["how"] and round(abs(e["how"]["deg"])) >= limit and round(e["bl"]) <= -least and round(e["how"]["bl"]) <= -least]


def angles(race, id, kind, rule, limit, least):
    words = {True: "too low", False: "pinching"} if kind == "beat" else {True: "too low", False: "too high"}
    found = sorted(off_angle(race, kind, limit, least), key=lambda e: e["bl"])
    if not found:
        measured = any(e["how"] for e in race.edges() if e["kind"] == kind)
        return Answer(f"No. No edge lost {least:g} BL or more with you higher or lower than they were.", "Low") if measured else Answer("Not enough data", rule["how_sure"])
    lines = [Line(f"{e['name']}: {race.sailed(e['how'], kind)}, lost {-e['bl']:.0f} BL.", "Low" if e["doubt"] else "Medium", DOUBTS.get(e["doubt"])) for e in found]     # never High: it leans on an estimated wind
    where = [(f"{id} {w}", [(e["name"], e["bl"]) for e in mine], any(not e["doubt"] for e in mine), False)
             for w in dict.fromkeys(words.values()) if (mine := [e for e in found if words[e["how"]["deg"] > 0] == w])]
    return Answer(f"{YES}. " + " ".join(l.text for l in lines), max((l.sure for l in lines), key=("Low", "Medium").index), lines, where)


def sides(race, least):
    """Our side of every beat and run where a side clearly paid, by what it was worth next to the top ten."""
    lines, where, unknown = [], {"beat": [], "run": []}, []
    for l in race.legs:
        s = l["side"]
        if not s or s["ours"] is None:
            continue
        if s["cost"] is None:
            unknown.append(l["title"])
            continue
        wrong = s["cost"] <= -least
        what = "level" if abs(s["cost"]) < 1 else f"{'gained' if s['cost'] > 0 else 'lost'} about {abs(s['cost']):.0f} BL"
        lines.append((s["cost"], Line(f"{l['title']}: {s['paid']} paid; you {race.spot(s['ours'])}, top ten {race.spot(s['lead'])}, {what}.", "Medium", None, wrong)))
        if wrong:
            where[l["kind"]].append((l["title"], s["cost"]))
    if not lines:
        return None
    lines = [l for _, l in sorted(lines, key=lambda x: x[0])]
    return Answer(f"{YES if any(l.wrong for l in lines) else 'No'}. " + " ".join(l.text for l in lines) + (f" No side clearly paid on {join(unknown)}." if unknown else ""), "Medium", lines,
                  [("E14" if kind == "run" else "E14 beat", sorted(found, key=lambda x: x[1]), True, True) for kind, found in where.items() if found])


def overstood(race, rule):
    """Each overstand on its own, next to what the top ten usually lost to it on that beat."""
    if not rule["answer"].startswith(YES):
        return None
    lines = [Line(f"{o['name']}: {o['extra']:.0f} BL extra" + (f", top ten usually {o['usual']:.0f} on that beat." if o["usual"] is not None else "."), rule["how_sure"]) for o in race.overstands()]
    return Answer(f"{YES}. " + " ".join(l.text for l in lines), rule["how_sure"], lines) if lines else None


def roundings(race, rule):
    """The debrief's wide and slow roundings, less those that cost no more than the top ten's and those at a gate mark the GPS is not sure of."""
    text = rule["answer"]
    if not text.startswith(YES):
        return None
    rows = race.roundings()
    names = list(dict.fromkeys(r["names"] for r in rows))
    cut = re.split("(" + "|".join(rf"(?:(?<=\. )|^){re.escape(n)}: " for n in sorted(names, key=len, reverse=True)) + ")", text)
    faults = [(cut[i][:-2], cut[i + 1].strip()) for i in range(1, len(cut), 2)]
    tail = ""
    if faults and "Not everything measured" in faults[-1][1]:
        body, _, rest = faults[-1][1].partition("Not everything measured")
        faults[-1], tail = (faults[-1][0], body.strip()), " Not everything measured" + rest
    kept, gone = [f for f in faults if not no_loss(rows, f[0])], [n for n, _ in faults if no_loss(rows, n)]
    if not gone:
        return None
    of = re.search(r"of (\d+) roundings", text)
    fine = [n for n in gone if not any(r["clash"] for r in rows if r["names"] == n)]
    note = f" At {join(fine)} you were wide or slow too, but it cost no more than the top ten's." if fine else ""
    if not kept:
        return Answer(("No." + note.replace(" too,", ",")) if note else "No.", rule["how_sure"])
    return Answer(f"{YES}, at {len(kept)} of {of[1]} roundings. " + " ".join(f"{n}: {t}" for n, t in kept) + note + tail, rule["how_sure"], (),
                  [("E10", [(n, None) for n, _ in kept], rule["how_sure"] != "Low", False)])


def clashes(race, rules, angle, least):
    """Every place where the pages of one race would still disagree, in words. Empty when they agree. `rules` is what page 3 says."""
    out, mistakes = [], {m["key"]: m for m in race.mistakes()}
    said = {id: text for id, _, text, _ in rules}
    wrong = lambda id: said.get(id, "").startswith((YES, "Maybe", "We tacked early", "You tacked early"))
    for id, keys in (("E1", ("late", "slow_start")), ("E2", ("rolled",)), ("E3", ("early_tack",)), ("E5", ("E5",)), ("E6", ("E6",)), ("E7", ("E7 too low", "E7 pinching")),
                     ("E8", ("E8",)), ("E9", ("E9",)), ("E10", ("E10",)), ("E12", ("E12 too high", "E12 too low")), ("E13", ("E13",)), ("E14", ("E14", "E14 beat")), ("E15", ("slow_tack", "slow_gybe"))):
        if wrong(id) != any(k in mistakes for k in keys):
            out.append(f"{id}: page 3 says {said.get(id, 'nothing')[:40]!r}, the list of mistakes {'has' if any(k in mistakes for k in keys) else 'does not have'} it")
    start = race.begin()
    if start and start["behind"] is not None and not race.pathfinder and wrong("E1") == (race.start_verdict() == "good"):
        out.append(f"start: {race.start_verdict()} on page 1, {said['E1'][:40]!r} on page 3")
    for l in race.legs:
        turns, id = l["turns"], {"beat": "E5", "run": "E13"}.get(l["kind"])
        count = re.search(rf"[Ll]eg {l['leg']}: (\d+) (?:tack|gybe)s?, theirs (\d+(?:\.\d)?)", said.get(id, "")) if turns else None
        if count and (int(count[1]), float(count[2])) != (turns["ours"], float(turns["theirs"])):
            out.append(f"{l['title']}: {turns['ours']}, theirs {turns['theirs']:g} on page 1, {count[0]!r} on page 3")
        if l["side"] and l["side"]["cost"] is not None and l["side"]["cost"] <= -least and not wrong("E14"):
            out.append(f"{l['title']}: the wrong side on page 2, not on page 3")
    for kind, id in (("beat", "E7"), ("run", "E12")):
        out += [f"{e['name']}: higher or lower than theirs and lost on the map, not on page 3" for e in off_angle(race, kind, angle, least) if e["name"] not in said.get(id, "")]
    rows = race.roundings()
    for name in mistakes.get("E10", {}).get("names", []):
        if no_loss(rows, name):
            out.append(f"{name}: a mistake on page 1, no worse than theirs on page 3")
    return out


def no_loss(rows, name):
    """True if every rounding by this name cost no more than the top ten's, or is at a gate mark the GPS is not sure of."""
    return all(r["clash"] or r["better"] is not None and (r["even"] or r["better"] > 0) for r in rows if r["names"] == name)
