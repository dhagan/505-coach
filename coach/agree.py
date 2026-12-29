"""Holds the report's answers to what its own tables measured, so that no two pages of a race disagree.

The debrief's rules judge a whole race at once. The tables measure each leg, side and rounding. Where they differ:

* Angle: judged on each leg and tack, as the port and starboard table shows it, and not over both beats or both runs.
* Side: judged by what our side gained or lost next to the top ten, on every beat and run where a side clearly paid.
* Roundings: a wide or slow one isn't a mistake if it cost no more than the top ten's at the same mark.

The debrief's questions, limits and how sure it is are not changed. An answer it was not sure of stays Low, with the reason.
"""
from collections import namedtuple
import re

from . import gains
from .lengths import BL

# `where` holds (mistake, places, BL or None, sure, True if the BL is an estimate) for the list of mistakes; `why` is why it is Low, if we know better than the rule does.
Answer = namedtuple("Answer", "text sure why where", defaults=(None, ()))
YES = "Yes"
DOUBTS = {"short": "Too few minutes with enough of the top ten on the same tack.", "uneven": "The difference moved around too much from minute to minute."}


def join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def short(places):
    """"Run 1, port and starboard" for the same leg on both tacks."""
    legs = {}
    for leg, _, side in (p.partition(", ") for p in places):
        legs.setdefault(leg, []).append(side)
    return "; ".join(leg + (", " + join(sides) if all(sides) else "") for leg, sides in legs.items())


def answers(race, rules, moments, angle, least):
    """{question: Answer} for the questions the tables can settle. `angle` is in degrees and `least` in BL: less is not called a loss."""
    out = {"E10": roundings(race, rules["E10"]), "E14": sides(race, least)}
    for id, kind in (("E7", "beat"), ("E12", "run")):
        out[id] = angles(race, id, kind, rules[id], moments, angle, least)
    return {id: a for id, a in out.items() if a}


def angles(race, id, kind, rule, moments, limit, least):
    """Every leg and tack on which we were off the top ten's angle and lost by it."""
    words = {True: "too low", False: "pinching"} if kind == "beat" else {True: "too low", False: "too high"}
    said = {"too low": "too low" if kind == "beat" else "too deep", "pinching": "too high", "too high": "too high"}
    found = []
    for l in race.legs:
        for side, p in ((l["sailing"] or {}).get("tacks") or {}).items() if l["kind"] == kind else ():
            if p and p["minutes"] >= 2 and round(abs(p["deg"])) >= limit and p["bl"] <= -least:
                word = words[p["deg"] > 0]
                doubt = race.doubt(l["leg"], side)
                found.append(dict(leg=l, side=side, p=p, word=word, doubt=doubt, sure=not doubt or f"on {side}" in moments.get(f"{id} {word}", [])))
    if not found:
        return None
    part = lambda f: f"{f['leg']['title']} on {f['side']}: {race.sailed(f['p'], kind)}, lost {-f['p']['bl']:.0f} BL in {f['p']['minutes']:.0f} min."
    firm, soft = [f for f in found if f["sure"]], [f for f in found if not f["sure"]]
    lead = "; ".join(f"{said[w]} on {join(list(dict.fromkeys(f['leg']['title'] for f in found if f['word'] == w)))}" for w in dict.fromkeys(f["word"] for f in found))
    text = " ".join([f"{YES}, {lead}.", *map(part, firm), *(["Less sure:"] if firm and soft else []), *map(part, soft)])
    why = " ".join(DOUBTS[d] for d in dict.fromkeys(f["doubt"] for f in soft) if d)
    where = [(f"{id} {w}", [f"{f['leg']['title']}, {f['side']}" for f in mine], sum(f["p"]["bl"] for f in mine), any(f["sure"] for f in mine), False)
             for w in dict.fromkeys(f["word"] for f in found) if (mine := [f for f in found if f["word"] == w])]
    return Answer(text, "Medium" if firm else "Low", why, where)          # never High: it leans on an estimated wind


def sides(race, least):
    """Our side of every beat and run where a side clearly paid, by what it was worth next to the top ten."""
    wrong, parts, unknown, where = [], [], [], {"beat": [], "run": []}
    judged = [l for l in race.legs if l["side"] and l["side"]["ours"] is not None]
    for l in judged:
        s, title = l["side"], l["title"]
        if s["cost"] is None:
            unknown.append(title)
            continue
        said = f"{title}: {s['paid']} paid; you {race.spot(s['ours'])}, top ten {race.spot(s['lead'])}"
        parts.append(f"{said}, {'level' if abs(s['cost']) < 1 else ('gained' if s['cost'] > 0 else 'lost') + ' about ' + format(abs(s['cost']), '.0f') + ' BL'}.")
        if s["cost"] <= -least:
            wrong.append(title)
            where[l["kind"]].append((title, s["cost"]))
    if not parts:
        return None
    lead = f"{YES}, on {join(wrong)}." if wrong else "No."
    if unknown:
        parts.append(f"No side clearly paid on {join(unknown)}.")
    return Answer(" ".join([lead, *parts]), "Low" if unknown else "Medium", "It is only sure when a side clearly paid on every leg.",
                  [("E14" if kind == "run" else "E14 beat", [t for t, _ in found], sum(c for _, c in found), not unknown, True) for kind, found in where.items() if found])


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
    return Answer(f"{YES}, at {len(kept)} of {of[1]} roundings. " + " ".join(f"{n}: {t}" for n, t in kept) + note + tail, rule["how_sure"], None,
                  [("E10", [n for n, _ in kept], None, rule["how_sure"] != "Low", False)])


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
        for side, p in ((l["sailing"] or {}).get("tacks") or {}).items() if id else ():
            if p and p["minutes"] >= 2 and round(abs(p["deg"])) >= angle and p["bl"] <= -least and f"{l['title']} on {side}" not in said.get({"beat": "E7", "run": "E12"}[l["kind"]], ""):
                out.append(f"{l['title']} on {side}: off their angle and lost on page 2, not on page 3")
        if l["side"] and l["side"]["cost"] is not None and l["side"]["cost"] <= -least and not wrong("E14"):
            out.append(f"{l['title']}: the wrong side on page 2, not on page 3")
    rows = race.roundings()
    for name in mistakes.get("E10", {}).get("names", []):
        if no_loss(rows, name):
            out.append(f"{name}: a mistake on page 1, no worse than theirs on page 3")
    return out


def no_loss(rows, name):
    """True if every rounding by this name cost no more than the top ten's, or is at a gate mark the GPS is not sure of."""
    return all(r["clash"] or r["better"] is not None and (r["even"] or r["better"] > 0) for r in rows if r["names"] == name)
