"""S6 P: how fast should we sail, at what angle?

Short answers for this race's wind only, and only over the ground, as everything else in
the debrief is. Targets with the tide taken off belong on the separate card and are refused.
"""
from ..targets import BL, CFG, KNOT, SCHEMA, TURN, WORDS

NAMES = dict(race="race leaders", overall="overall leaders")
CARD = "The separate target card has every wind with the tide model removed, so its numbers differ."


def join(parts):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def count(n, what):
    return f"{n} {what}{'s' * (n != 1)}"


def pace(kn):
    """VMG in knots as boat lengths a minute."""
    return kn / KNOT * 60 / BL


def moved(speed, gain):
    faster = "same speed" if abs(speed) < 0.05 else f"{abs(speed):.1f} kn {'faster' if speed > 0 else 'slower'}"
    lengths = f"{abs(pace(gain)):.1f}"
    return faster + ", " + ("level" if float(lengths) == 0 else f"{'gains' if gain > 0 else 'loses'} {lengths} lengths a minute")


def against(short):
    return f"{abs(short):.1f} lengths a minute {'over' if short < 0 else 'under'}"


def band_for(target, kind, bands):
    """The wind we mostly sailed this way in, taking one with firm support over a provisional one."""
    seen = target["race_parts"][target["race"]]["wind"]["bands"].get(kind, []) if target.get("race") else []
    total, have = sum(b["minutes"] for b in seen), {b["wind_band_kn"]: (i, b) for i, b in enumerate(bands) if b[kind]["both"]}
    busy = [b for b in seen if b["wind_band_kn"] in have and b["minutes"] >= CFG["minimum_wind_share"] * total]
    if not busy:
        return None
    return have[min(busy, key=lambda b: (have[b["wind_band_kn"]][1]["provisional"], -b["minutes"]))["wind_band_kn"]]


def chosen(target):
    """{kind: (pointer index, band)} from the event's targets."""
    return {k: found for k in ("upwind", "downwind") if (found := band_for(target, k, target["bands"]))}


def pointer(path):
    return dict(artifact="targets.json", pointer=path)


def number(b, kind):
    both = b[kind]["both"]
    turn = f", {TURN[kind]} through {both['turn_angle_deg']:.0f}°" if both["turn_angle_deg"] is not None else ""
    return f"{both['abs_angle_deg']:.0f}° at {both['speed_kn']:.1f} kn, VMG {both['vmg_kn']:.1f}{turn}"


def answer_targets(self, target, found):
    race, said, evidence, alone = target["race"], [], [], []
    for kind, (i, b) in found.items():
        said.append(f"{kind.capitalize()} in {b['wind_band_kn']} kn: {number(b, kind)}" + (
            f" (provisional, {count(len(b['races']), 'race')} only)" if b["provisional"] else "") + ".")
        evidence.append(pointer(f"/bands/{i}"))
        own = next(((j, x) for j, x in enumerate(target["race_parts"][race]["bands"]) if x["wind_band_kn"] == b["wind_band_kn"] and x[kind]["both"]), None)
        if own and len(target["races"]) > 1:
            both = own[1][kind]["both"]
            alone.append(f"{both['abs_angle_deg']:.0f}° at {both['speed_kn']:.1f} kn {kind}")
            evidence.append(pointer(f"/race_parts/{race}/bands/{own[0]}"))
    if alone:
        said.append(f"This race alone: {join(alone)}.")
    overall = [(kind, x[kind]) for kind, (_, b) in found.items() for x in target["top15"]["overall"] if x["wind_band_kn"] == b["wind_band_kn"] and x[kind]]
    if overall:
        said.append("The overall top 15: " + join(f"{t['abs_angle_deg']:.0f}° at {t['speed_kn']:.1f} kn {kind}" for kind, t in overall) + ".")
    boats = max(b["boat_names"] for _, b in found.values())
    more = join(f"{x['wind_band_kn']} kn {k}" for k in found for x in target["race_parts"][race]["wind"]["bands"][k]
                if x["wind_band_kn"] != found[k][1]["wind_band_kn"] and x["minutes"] >= 1) if any(
        x["wind_band_kn"] != found[k][1]["wind_band_kn"] and x["minutes"] >= 1 for k in found for x in target["race_parts"][race]["wind"]["bands"][k]) else ""
    self.put("P1", " ".join(said),
             f"The top {CFG['leaders']} finishers' best tenth of speed over {count(len(target['races']), 'race')}, {boats} boats, over the ground. Upwind angle is the lead "
             f"boats' average; downwind is best VMG on the curve. Wind direction from the fleet's own tacks, strength from {target['station']} off the course. "
             + (f"We also sailed in {more}. " if more else "") + CARD, evidence)


def answer_change(self, target, found):
    said, evidence, proven = [], [], []
    for kind, (i, b) in found.items():
        both, parts = b[kind]["both"], []
        for word, name in zip(WORDS[kind], ("higher", "lower" if kind == "beat" else "deeper")):
            t = both[word]
            parts.append(f"2° {name}, {moved(t['speed_change_kn'], t['vmg_change_kn'])}" if t else f"2° {name}, not searched")
        said.append(f"{kind.capitalize()} in {b['wind_band_kn']} kn: {'; '.join(parts)}.")
        proven += [t.get("held_out", {}).get("race", {}).get("angle_helps", False) for t in b[kind]["sides"].values() if t]
        evidence.append(pointer(f"/bands/{i}"))
    sure = bool(proven) and all(proven)
    self.put("P2", ("" if sure else "Not proven. ") + " ".join(said),
             ("On races left out, the curve beat guessing no change. " if sure else
              "On races left out, or with none to leave out, angle did not reliably predict speed. ") +
             f"Read off the target curve, over the ground, each boat compared only with itself.", evidence)


def answer_ours(self, target, found):
    race, said, level, thin, evidence, used, off = target["race"], [], [], [], [], [], []
    part = target["race_parts"][race]
    where = part["compared"]
    if not any(w["summary"] for w in where.values()):
        self.missing("P3", f"No clear minute of ours had {CFG['minimum_peers']} leaders on the same leg and tack.")
        return
    for kind in ("upwind", "downwind"):
        for side in ("port", "starboard"):
            rows = {g: r for g, w in where.items() for r in w["summary"] if (r["kind"], r["side"]) == (kind, side)}
            name = f"{kind} {side}"
            if not any(r["enough_tacks"] for r in rows.values()):
                thin.append(name)
                continue
            clear = {g: r for g, r in rows.items() if r["clear"]}
            if not clear:
                level.append(name)
                continue
            parts = [f"{'gained' if r['gained_bl'] > 0 else 'lost'} {abs(r['gained_bl']):.0f} lengths on {NAMES[g]}" for g, r in clear.items()]
            parts += [f"no clear gap to {NAMES[g]}" for g in rows if g not in clear]
            r = next(iter(clear.values()))
            angle, speed = r["angle_delta_deg"], r["speed_delta_kn"]
            how = ([f"{abs(angle):.0f}° {'higher' if angle <= 0 else 'deeper' if 'downwind' in name else 'lower'}"] if abs(angle) >= 1 else []) + (
                [f"{abs(speed):.1f} kn {'faster' if speed > 0 else 'slower'}"] if abs(speed) >= 0.1 else [])
            said.append(f"{name.capitalize()}: {' and '.join(parts)}" + (f" ({', '.join(how)})" if how else "") + ".")
    if level:
        said.append(f"No clear gap: {join(level)}.")
    if thin:
        said.append(f"Too little to call: {join(thin)}.")
    for kind, (i, b) in found.items():
        rows = [a for a in part["against_target"] if (a["band"], a["kind"]) == (i, kind) and a["finishers"]]
        seconds = sum(a["own"]["seconds"] for a in rows)
        if seconds:
            us, them = (sum(a[w]["short_bl_per_minute"] * a["own"]["seconds"] for a in rows) / seconds for w in ("own", "finishers"))
            off.append(f"{kind} in {b['wind_band_kn']} kn we averaged {against(us)} it, the top {CFG['leaders']} {against(them)}")
    for g, w in where.items():
        evidence += [pointer(f"/race_parts/{race}/compared/{g}/matches/{n}") for n in range(len(w["matches"]))]
        label = NAMES[g] + (" (GPS order, provisional)" if w["membership"]["provisional"] else "")
        used.append(f"{sum(r['seconds'] for r in w['summary']) / 60:.0f} of our {w['own_seconds'] / 60:.0f} clear minutes against "
                    f"{len({b for r in w['summary'] for b in r['boats']})} {label}")
    self.put("P3", " ".join(said),
             f"Same minute, leg and tack: {'; '.join(used)}. Both over the ground. Each minute counts once, turns left out; the two groups do not add up. "
             f"Clear is past {CFG['minimum_gap_in_errors']} times its own error, over {CFG['minimum_tacks']} or more tacks or gybes (proposed). "
             + (f"The target is the leaders' best: {'; '.join(off)}. " if off else "") + "Tide and wind can differ across the course.", evidence)


def answer_trust(self, target, found):
    tested, weak, evidence, said = [], [], [], []
    for kind, (i, b) in found.items():
        rows = [t for t in b[kind]["sides"].values() if t]
        miss = {n: [t["held_out"][n]["speed_error_kn"] for t in rows if t["held_out"][n]["speed_error_kn"] is not None] for n in ("race", "boat")}
        if miss["race"]:
            tested.append(f"{sum(miss['race']) / len(miss['race']):.1f} kn {kind} in {b['wind_band_kn']} kn" + (
                f" ({sum(miss['boat']) / len(miss['boat']):.1f} on a boat left out)" if miss["boat"] else ""))
        if b["provisional"]:
            weak.append(f"{b['wind_band_kn']} kn rests on {count(len(b['races']), 'race')}")
        weak += [f"no {s} target {kind} in {b['wind_band_kn']} kn" for s, t in b[kind]["sides"].items() if not t]
        weak += [f"{b['wind_band_kn']} kn has a {c['text']}" for c in b["caveats"] if c["code"] == "side_gap"]
        evidence.append(pointer(f"/bands/{i}"))
    race_wind = target["race_parts"][target["race"]]["wind"]
    have = {b["wind_band_kn"] for b in target["bands"]}
    weak += [f"no target for the {x['wind_band_kn']} kn we sailed in" for x in race_wind["bands"]["upwind"] if x["wind_band_kn"] not in have]
    said.append(f"Rough guide only. Leaders' best speed on a race left out is off by {' and '.join(tested)}." if tested else
                "Rough guide only. No other race to test it on.")
    said += [f"Weak: {'; '.join(dict.fromkeys(weak))}."] if weak else []
    said.append("No targets for reaching.")
    shares = [o["share_in_another_band"] for o in race_wind["other_stations"]]
    gps = target["race_parts"][target["race"]]["compared"]["race"]["membership"]["provisional"]
    self.put("P4", " ".join(said),
             f"Made from {count(len(target['races']), 'race')}" + (", then made again without each race and each boat in turn" if tested else "") + ". Speeds are over the ground, so tide is in them." +
             (f" Wind strength is {target['station']}'s; another station would move {100 * min(shares):.0f} to {100 * max(shares):.0f}% of our "
                              "sailing to another wind band." if shares else "") +
             (f" The top {CFG['leaders']} here is GPS finish order, no published result." if gps else "") + " " + CARD, evidence)


def answer(self):
    target = self.data.get("targets", {})
    if target.get("schema_version") != SCHEMA or not target.get("race"):
        for id in ("P1", "P2", "P3", "P4"):
            self.missing(id, "The targets have not been built for this race.")
        return
    if target["basis"] != "ground":
        for id in ("P1", "P2", "P3", "P4"):
            self.missing(id, "These targets have the tide removed. The debrief only uses speeds over the ground.")
        return
    found = chosen(target)
    if found:
        answer_targets(self, target, found)
        answer_change(self, target, found)
        answer_trust(self, target, found)
    else:
        for id in ("P1", "P2", "P4"):
            self.missing(id, "Too few leaders sailed steadily in this race's wind for a target.")
    answer_ours(self, target, found)
