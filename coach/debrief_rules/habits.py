"""S5 H: what do we keep getting wrong?"""
from .. import habits, inversion
from ..debrief import BL, FILES
from ..lengths import BASIS

SOURCE = FILES["habits"]


def many(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def closest(rows, side):
    """The likeliest repeat that did not pass, one way only: side 0 costs us, side 1 gains."""
    found, by = [], {m["key"]: m for m in rows}
    for i, m in enumerate(rows):
        if m["key"] not in habits.WORDS or m["direction"] or not m["counted"]:
            continue
        more = sum(r["difference"] is not None and r["difference"] > 0 for r in m["races"])
        worse = more if m["costs"] == "more" else m["counted"] - more
        way = m["counted"] - worse if side else worse
        also = by.get(habits.PRACTICE.get(m["key"], (None, None))[1])
        if also and not (also["middle"] and (also["middle"] > 0) == (not side)):
            continue                # extra distance paid back in speed is a trade, not a loss
        if way * 2 > m["counted"]:
            found.append((m["chance"], i, way, m))
    return min(found, key=lambda x: x[:2], default=None)


def measured(rows, keys, side):
    by = {m["key"]: m for m in rows}
    return "; ".join(f"{habits.WORDS[k][side]}, {by[k]['same_way']} of {by[k]['counted']} races" for k in keys)


def points(result, keys=()):
    """The inversion call for each race, and the rows named."""
    rows = result["recurring"]["measures"]
    return [dict(artifact=SOURCE, pointer=f"/inversion/races/{i}") for i in range(len(result["inversion"]["races"]))] + \
        [dict(artifact=SOURCE, pointer=f"/recurring/measures/{i}") for i, m in enumerate(rows) if m["key"] in keys]


def support(result):
    """Which races count, which do not and why."""
    r, inv = result["recurring"], result["inversion"]
    limit, by = inv["config"]["places_below_average"], {x["race"]: x for x in inv["races"]}
    tracks = r["leaders_with_tracks"].values()
    rivals = len(set(result["rivals"]) - {result["subject"]})
    text = f"{many(len(r['races']), 'race')}, us against the middle of the overall top {len(result['rivals'])}"
    text += f" ({min(tracks)} to {max(tracks)} of {rivals} with tracks). " if tracks else ". "
    text += "Not the race top 15: those boats change every race."
    for name in r["left_out"]:
        x = by[name]
        text += f" {name} left out: inverted, {x['below_count']} of the {x['with_finish']} overall leaders with a finish were more than {limit} places below their average."
        if x["rests_on_missing_finishes_of"]:
            text += f" That could change if {', '.join(x['rests_on_missing_finishes_of'])} had a finish in every race."
    for name in r["unresolved"]:
        x = by[name]
        text += f" {name} counted, but can't be sure: {x['below_count']} were, and {', '.join(x['missing'])} had no finish."
    if r["without_unresolved"]:
        text += " Leaving it out too changes nothing." if r["without_unresolved"]["same"] else " Leaving it out too changes the answer."
    if result.get("not_built"):
        text += f" {', '.join(result['not_built'])} not built."
    return text


def size(row):
    """A usual cost in lengths."""
    return f"{row['metres'] / BL:.0f} BL"


def nothing(rows, side, lead):
    near = closest(rows, side)
    if near is None:
        return lead + ".", []
    _, _, way, m = near
    return f"{lead}. Closest: {habits.WORDS[m['key']][side]}, {way} of {m['counted']} races, which could be luck.", [m["key"]]


def answer(self):
    result = self.data.get("habits")
    if not result or "recurring" not in result:
        for id in ("H1", "H2", "H3", "H4", "H5"):
            self.missing(id, "Missing: the comparison across races (habits.json) with inverted races marked.")
        return
    if not result["rivals"]:
        for id in ("H1", "H2", "H3", "H4", "H5"):
            self.missing(id, "Missing: the overall standings. Races are compared with the same boats each time, the overall leaders.")
        return
    r, base = result["recurring"], support(result)
    if not r["races"]:
        for id in ("H1", "H2", "H3", "H4", "H5"):
            self.missing(id, "Missing: a race that was not inverted. " + base)
        return
    rows, limit = r["measures"], f"{result['config']['chance_limit']:.0%}"
    same = f"Same {many(len(r['races']), 'race')} and boats as H1" + (f", {', '.join(r['left_out'])} left out as inverted." if r["left_out"] else ".")
    test = f" Repeats means luck would do it at most {limit} of the time, on {r['config']['minimum_days']} days or more (days: proposed)."
    price = " Our leg times against the overall top boats, split so nothing counts twice. " + BASIS

    keys = r["mistakes"]
    text, near = (measured(rows, keys, 0).capitalize() + ".", keys) if keys else nothing(rows, 0, "Nothing repeats yet")
    self.put("H1", text, base + test, points(result, near))

    cost = [x for x in r["ranked"] if x["metres"] is not None]
    if cost:
        top = [x for x in cost if round(x["metres"] / BL) == round(cost[0]["metres"] / BL)]
        text = ", level with ".join(x["topic"] for x in top).capitalize() + f": {size(top[0])} in the middle race."
        used = [k for x in top for k in x["measures"]]
    elif keys:
        text, used = "Can't say: what repeats has no loss we can support.", keys
    else:
        text, used = "Nothing repeats, so there is nothing to rank.", []
        usual = next((c for c in r["usual_costs"] if c["metres"] is not None and c["metres"] > 0), None)
        if usual:
            text += f" Biggest usual loss: {usual['topic']}, {size(usual)} in the middle race, lost in {usual['lost_in']} of {usual['known']}. Not proven to repeat."
    costs = [dict(artifact=SOURCE, pointer=f"/recurring/usual_costs/{i}") for i in range(len(r["usual_costs"]))]
    self.put("H2", text, same + price, points(result, used) + costs)

    moved = [(i, t) for i, t in enumerate(r["trends"]) if t["status"] == "measured"]
    if moved:
        self.put("H3", "; ".join(f"{t['topic']}: {abs(t['slope']):.0f} BL an event {'worse' if t['slope'] > 0 else 'better'}" if round(t["slope"]) else
                                 f"{t['topic']}: no change" for _, t in moved) + ".",
                 "One point for each event." + price, [dict(artifact=SOURCE, pointer=f"/recurring/trends/{i}") for i, _ in moved])
    else:
        need = r["config"]["minimum_events"]
        self.missing("H3", f"Missing: more events. We have {many(r['events'], 'event')}, {many(len(r['days']), 'race')} counted; "
                     f"a trend needs {need} events (proposed). Races in one event share the wind, so they can't show we got better."
                     + ("" if keys else " And no mistake repeats yet to follow."))

    keys = r["strengths"]
    text, near = (measured(rows, keys, 1).capitalize() + ".", keys) if keys else nothing(rows, 1, "Nothing repeats yet")
    self.put("H4", text, same + test, points(result, near))

    top = r["practise"]
    if top:
        text = " and ".join(x["topic"] for x in top).capitalize() + "."
        if r["tied_with_last"]:
            text += f" Level on cost: {', '.join(r['tied_with_last'])}."
    else:
        text = "Nothing to pick: no mistake repeats." if not r["mistakes"] else "Nothing to pick: the topics that repeat were turned down."
    self.put("H5", text, f"Taken only from what repeats (H1) and what it costs (H2), {r['config']['practice_maximum']} at most. " + same,
             points(result, [k for x in top for k in x["measures"]]))
