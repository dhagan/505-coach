"""S4 E16: which mistake hurt most? Read from the ledger, so nothing is counted twice."""
from .. import ledger
from ..debrief import BL, FILES
from ..lengths import BASIS

NAMES = dict(roundings="mark roundings", overstood="overstanding", extra_tacks="extra tacks", slow_tacks="slow tacks",
             extra_gybes="extra gybes", slow_gybes="slow gybes")
WHERE = dict(extra_tacks="on ", extra_gybes="on ", overstood="on ", roundings="at ", slow_tacks="", slow_gybes="")
GROUP = dict(race="race top", overall="overall top")


def pointer(source, key, i):
    return dict(artifact=FILES.get(source, f"{source}.json"), pointer=f"/{key}/{i}")


def cost(row):
    """ "8.1 BL". Without a rate for the leg, the metres measured at the turn; seconds only when neither is known."""
    m = ledger.lost(row)
    return f"{m / BL:.1f} BL" if m > 0 else f"{row['seconds']:.0f} s"


def total(group, key):
    """A leg total in lengths, or in seconds where a leg has no rate."""
    m = group.get(key + "_m")
    return (round(group[key + "_s"]), "s") if m is None else (round(m / BL), "BL")


def said(row):
    where = f"{WHERE[row['kind']]}{row['worst']['label']}"
    return f"{NAMES[row['kind']]}, {cost(row)}, {'mostly ' if row['events'] > 1 else ''}{where}"


def title(group):
    return f"{GROUP[group['group']]} {group['members']}"


def one_group(group):
    """The answer against one group of leaders."""
    top = ledger.mistakes(group)
    if top:
        return ", level with ".join(said(r) for r in top) + f", against the {title(group)}."
    best = next((r for r in group["ranked"] if ledger.lost(r) > 0), None)
    near = f": {NAMES[best['kind']]} at {cost(best)} is too small to be sure of" if best else ""
    return f"can't name one against the {title(group)}{near}."


def both(groups):
    """The two groups stay apart. Said once where they name the same mistake."""
    kinds = [[r["kind"] for r in ledger.mistakes(g)] for g in groups]
    lines = [one_group(g) for g in groups]
    if len(groups) == 2 and kinds[0] == kinds[1] and len(kinds[0]) == 1:
        lines[1] = f"{cost(ledger.mistakes(groups[1])[0])} against the {title(groups[1])}."
    text = " ".join(x[0].upper() + x[1:] for x in lines)
    if len(groups) == 2 and set(kinds[0]) != set(kinds[1]):
        text += " The two groups disagree." if all(kinds) else " Only one group shows it clearly."
    big = [g for g, k in zip(groups, kinds) if k and g["gap_s"] > 0 and g["unexplained_s"] * 2 > g["gap_s"]]
    if big:
        text += f" Most of the {total(big[0], 'gap')[0]} {total(big[0], 'gap')[1]} we lost to the {title(big[0])} is not explained."
    return text


def adds_up(group):
    """The whole sum for one group, in one line."""
    boats = [r["boats"] for r in group["legs"]]
    seen = f"{min(boats)}" if min(boats) == max(boats) else f"{min(boats)} to {max(boats)}"
    (gap, unit), (known, _) = total(group, "gap"), total(group, "explained")
    text = f"{title(group)} ({seen} with data): {gap:+d} {unit} on the legs = {known:+d} {unit} handling and overstanding, {gap - known:+d} {unit} not explained."
    return (text[0].upper() + text[1:]).replace("-", "\u2212")


def evidence(self, group, kinds):
    legs, data = {r["leg"] for r in group["legs"]}, self.data
    out = [pointer("timesplit", "boat_legs", i) for i, r in enumerate(data["timesplit"]["boat_legs"])
           if r["sail"] == self.subject and r["group"] == group["group"] and r["leg"] in legs]
    peers = {m["tracker_sail"] for m in data["cohorts"][group["group"]]} | {self.subject}
    for source, key, wanted in (("roundings", "roundings", {"roundings"}), ("laylines", "boat_legs", {"overstood"}),
                                ("turncost", "turns", {"extra_tacks", "slow_tacks", "extra_gybes", "slow_gybes"})):
        if not wanted & kinds:
            continue
        for i, r in enumerate(data[source][key]):
            if r["sail"] in peers and (source != "turncost" or {f"extra_{r['kind']}s", f"slow_{r['kind']}s"} & kinds):
                out.append(pointer(source, key, i))
    return out


def answer(self):
    cfg, _ = ledger.read_config()
    found = ledger.analyse(self.data, self.subject, cfg)
    if found["missing"]:
        self.missing("E16", "Missing: " + ", ".join(FILES.get(k, f"{k}.json") for k in found["missing"]) + ", so leg times cannot be split.")
        return
    if not found["groups"]:
        self.missing("E16", f"Missing: a leg of ours, and of at least {cfg['minimum_group']} leaders, with full GPS cover.")
        return
    groups = list(found["groups"].values())
    if not any(g["ranked"] for g in groups):
        self.missing("E16", "Missing: tacks, gybes, roundings or laylines measured for us and enough leaders, so no mistake can be priced.")
        return
    points = []
    for g in groups:            # every kind that was ranked is evidence when none could be named
        kinds = {r["kind"] for r in ledger.mistakes(g)} or {r["kind"] for r in g["ranked"]}
        points += [p for p in evidence(self, g, kinds) if p not in points]
    how = f"Our leg times less their average; no second counts twice. {BASIS} Ranked by boat lengths lost. " + " ".join(map(adds_up, groups))
    if len(groups) == 1:
        how += f" Not enough of the {GROUP['overall' if groups[0]['group'] == 'race' else 'race']} group had data."
    lost = groups[0]["legs_without_total"]
    if lost:
        how += f" Leg {', '.join(map(str, lost))} left out: no leg time to compare."
    left = {s["label"] for g in groups for s in g["not_compared"]}
    if left:
        how += f" Not explained includes {len(left)} of our turns and roundings we couldn't measure."
    if any(r["kind"].startswith("extra") for g in groups for r in ledger.mistakes(g)):
        how += " Extra turns may have been worth it."
    how += f" Proposed limits: {cfg['minimum_group']} leaders or more, and a loss over {cfg['clear_errors']} times its likely error."
    named = [tuple(r["kind"] for r in ledger.mistakes(g)) for g in groups]
    self.put("E16", both(groups), how, points, dict(clear=len(groups) == 2 and len(set(named)) == 1 and len(named[0]) == 1))
