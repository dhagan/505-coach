"""S6 P: how fast should we sail, at what angle?

Short answers for this race's wind only. Every band is on the target card.
"""
from ..debrief import GROUPS
from ..targets import CFG, SCHEMA

NAMES = dict(race="race leaders", overall="overall leaders")
POINT = dict(beat="Upwind", run="Downwind")
WHOSE = ("overall", "race")          # overall first: its members come from published results
CARD = "Every wind band is on the target card."


def signed(n):
    text = f"{n:+.1f}"
    return "no change in" if float(text) == 0 else text + " kn"


def race_count(n):
    return f"{n} race{'s' * (n != 1)}"


def gps_order(target):
    """How many of the races behind the race leaders had no published result."""
    members = list(memberships(target, "race").values())
    gps = sum(m["provisional"] for m in members)
    return f"Race leaders are GPS order, no published result, in {gps} of {race_count(len(members))}. " if gps else ""


def join(parts):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def main_band(target, kind):
    """The band we mostly sailed this point in. A well supported band beats a thin one."""
    race = target.get("race")
    seen = ((target.get("race_wind", {}).get(race) or {}).get("bands", {})).get(kind, [])
    total = sum(b["minutes"] for b in seen)
    rank = dict(provisional=0, thin=1, unsupported=2)

    def status(band):
        return min((rank[b["target_status"]] for g in GROUPS for b in target["groups"][g]["bands"]
                    if (b["wind_band_kn"], b["kind"]) == (band, kind)), default=3)
    busy = [b for b in seen if b["minutes"] >= CFG["minimum_wind_share"] * total]
    return min(busy, key=lambda b: (status(b["wind_band_kn"]), -b["minutes"]))["wind_band_kn"] if busy else None


def also(target):
    """Name the other bands we sailed in, so a mixed race does not read as one wind."""
    wind = (target.get("race_wind", {}).get(target.get("race")) or {}).get("bands", {})
    more = {f"{b['wind_band_kn']} kn {POINT[k].lower()}" for k in POINT for b in wind.get(k, [])
            if b["wind_band_kn"] != main_band(target, k)}
    return f"We also sailed in {join(sorted(more, key=lambda t: (t.split()[2], int(t.split()[0])), reverse=True))}. " if more else ""


def sides(target, group, kind, band):
    return {b["side"]: (i, b) for i, b in enumerate(target["groups"][group]["bands"])
            if (b["wind_band_kn"], b["kind"]) == (band, kind)}


def pointer(group, i, what="bands"):
    return dict(artifact="targets.json", pointer=f"/groups/{group}/{what}/{i}")


def held(bands, name):
    """Blocks-weighted held-out error over a few bands, or None."""
    rows = [b["holdouts"][name] for b in bands if b["holdouts"].get(name, {}).get("mae_kn") is not None]
    blocks = sum(r["blocks"] for r in rows)
    return sum(r["mae_kn"] * r["blocks"] for r in rows) / blocks if blocks else None


def boats(target, kind, band):
    return join(f"{max(b['boats'] for _, b in found.values())} {NAMES[g]}"
                for g in WHOSE if (found := sides(target, g, kind, band)))


def one(p):
    return f"{p['angle_deg']:.0f}° at {p['speed_kn']:.1f} kn (VMG {p['vmg_kn']:.1f})"


def same(a, b):
    return (abs(a["angle_deg"] - b["angle_deg"]) <= CFG["groups_agree_deg"] and
            abs(a["speed_kn"] - b["speed_kn"]) <= CFG["groups_agree_kn"])


def answer_targets(self, target):
    said, evidence, counts, gaps = [], [], [], []
    for kind in POINT:
        band = main_band(target, kind)
        if band is None:
            gaps.append(f"no station wind for our {POINT[kind].lower()} sailing")
            continue
        found = {g: sides(target, g, kind, band) for g in WHOSE}
        have = {g: {s: x for s, x in found[g].items() if x[1]["reference"]} for g in WHOSE}
        lead = next((g for g in WHOSE if have[g]), None)
        if lead is None:
            gaps.append(f"{POINT[kind].lower()} in {band} kn: " +
                        (join(sorted({x[1]["reason"] for g in WHOSE for x in found[g].values()})) or "no leaders sailed it"))
            continue
        thin = any(x[1]["target_status"] == "thin" for x in have[lead].values())
        line = f"{POINT[kind]} in {band} kn: " + ", ".join(
            f"{s} {one(have[lead][s][1]['reference'])}" for s in ("port", "starboard") if s in have[lead])
        lost = [s for s in ("port", "starboard") if s not in have[lead]]
        line += f", no {lost[0]} target" if lost else ""
        line += f", from {race_count(min(x[1]['races'] for x in have[lead].values()))} only" if thin else ""
        said.append(line + ".")
        other = "race" if lead == "overall" else None
        if other and have[other]:
            differ = [s for s in ("port", "starboard") if s in have[other] and
                      not (s in have[lead] and same(have[lead][s][1]["reference"], have[other][s][1]["reference"]))]
            said.append("Race leaders: " + (", ".join(f"{s} {one(have[other][s][1]['reference'])}" for s in differ)
                                            if differ else "about the same") + ".")
        counts.append(f"{POINT[kind].lower()} {boats(target, kind, band)}")
        evidence += [pointer(g, i) for g in WHOSE for i, _ in have[g].values()]
    if not said:
        self.missing("P1", "No target: " + "; ".join(gaps) + ".")
        return
    self.put("P1", " ".join(said),
             f"What the leaders usually sailed, over {race_count(len(target['races']))}: {'; '.join(counts)}. Speed over the "
             f"ground, angle from estimated wind, wind strength from {target['station']} off the course. Not shown to be the "
             "best angle. " + gps_order(target) + (f"No target {'; '.join(gaps)}. " if gaps else "") + also(target) + CARD, evidence)


def answer_change(self, target):
    said, evidence, proven, whose = [], [], [], []
    for kind in POINT:
        band = main_band(target, kind)
        lead, found = next(((g, f) for g in WHOSE if band is not None and
                            (f := {s: x for s, x in sides(target, g, kind, band).items() if x[1]["reference"]})),
                           (None, {}))
        parts = []
        for d, word in ((-2, "2° higher"), (2, "2° lower")):
            seen = [t for _, b in found.values() for t in b["tradeoffs"] if t["delta_deg"] == d and t["point"]]
            if len(seen) == len(found) and seen:
                speed, gain = (sum(t[k] for t in seen) / len(seen) for k in ("speed_change_kn", "vmg_change_kn"))
                parts.append(f"{word}, {signed(speed)} speed and {signed(gain)} VMG")
        if parts:
            said.append(f"{POINT[kind]} in {band} kn: {'; '.join(parts)}.")
            whose.append(NAMES[lead])
            proven += [b["angle_helps"] for _, b in found.values()]
            evidence += [pointer(lead, i) for i, _ in found.values()]
    if not said:
        self.missing("P2", "Too few leaders sailed the angles either side of the target in this wind.")
        return
    sure = bool(proven) and all(proven)
    self.put("P2", ("" if sure else "Not proven. ") + " ".join(said),
             ("On races left out, the curve beat guessing no change. " if sure else
              "On races left out, or with none to leave out, angle did not reliably predict speed. ") +
             f"From the curve for {join(sorted(set(whose), reverse=True))}, each boat compared only with itself. VMG rises when higher upwind, or lower downwind, partly by geometry, so "
             "it is not proof that it pays. 1° to 3° for each tack and leader group is on the target card.", evidence)


def answer_ours(self, target):
    race, said, level, evidence, used, thin, off = target.get("race"), [], [], [], [], [], []
    where = {g: target["groups"][g]["races"].get(race) for g in GROUPS} if race else {}
    if not any(w and w["match_summary"] for w in where.values()):
        self.missing("P3", f"No clear minute of ours had {CFG['minimum_peers']} leaders on the same leg and tack.")
        return
    for kind in POINT:
        for side in ("port", "starboard"):
            rows = {g: r for g in GROUPS for r in where[g]["match_summary"] if (r["kind"], r["side"]) == (kind, side)}
            name = f"{POINT[kind].lower()} {side}"
            if not rows:
                thin.append(name)
                continue
            if not any(r["enough_tacks"] for r in rows.values()):
                thin.append(name)
                continue
            if not any(r["clear"] for r in rows.values()):
                level.append(name)
                continue
            parts = [f"{'gained' if r['gained_bl'] > 0 else 'lost'} {abs(r['gained_bl']):.0f} lengths on {NAMES[g]}"
                     for g, r in rows.items() if r["clear"]]
            parts += [f"no clear gap to {NAMES[g]}" for g, r in rows.items() if not r["clear"]]
            r = next(r for r in rows.values() if r["clear"])
            angle, speed = r["angle_delta_deg"], r["speed_delta_kn"]
            how = ([f"{abs(angle):.0f}° {'lower' if (angle > 0) == (kind == 'beat') else 'higher'}"] if abs(angle) >= 1 else []) + (
                [f"{abs(speed):.1f} kn {'faster' if speed > 0 else 'slower'}"] if abs(speed) >= 0.1 else [])
            if kind == "run":        # a bigger angle downwind is deeper, which is lower as well
                how = [h.replace("higher", "@").replace("lower", "higher").replace("@", "lower") if "°" in h else h for h in how]
            said.append(f"{name.capitalize()}: {' and '.join(parts)}" + (f" ({', '.join(how)})" if how else "") + ".")
    if level:
        said.append(f"No clear gap: {join(level)}.")
    if thin:
        said.append(f"Too little to call: {join(thin)}.")
    for g in GROUPS:
        w = where[g]
        a, _ = w["matches"]
        evidence += [pointer(g, a + n, "matches") for n in range(w["matches"][1] - a)]
        minutes = sum(r["seconds"] for r in w["match_summary"]) / 60
        label = NAMES[g] + (" (GPS order, provisional)" if w["membership"]["provisional"] else "")
        used.append(f"{minutes:.0f} of our {w['own_seconds'] / 60:.0f} clear minutes against "
                    f"{len({b for r in w['match_summary'] for b in r['boats']})} {label}")
        if w["off_angle"]["blocks"]:
            off.append(f"{w['off_angle']['seconds'] / 60:.0f} min and {w['off_angle']['gained_bl']:+.0f} lengths against {NAMES[g]}")
    self.put("P3", " ".join(said),
             f"Same minute, leg and tack: {'; '.join(used)}. Each minute counts once, turns left out; the two groups are "
             f"separate and do not add up. A gap is clear past {CFG['minimum_gap_in_errors']} times its own error, over {CFG['minimum_tacks']} or more tacks or gybes "
             "(proposed). "
             + (f"Left out, sailing off normal angles: {'; '.join(off)}. " if off else "") +
             "Tide and wind can differ across the course.", evidence)


def answer_trust(self, target):
    said, evidence, tested, missing = [], [], [], []
    for kind in POINT:
        band = main_band(target, kind)
        found = {g: sides(target, g, kind, band) for g in WHOSE} if band is not None else {}
        bands = [b for f in found.values() for _, b in f.values()]
        if not bands:
            continue
        evidence += [pointer(g, i) for g in WHOSE for i, _ in found[g].values()]
        race, boat = held(bands, "race"), held(bands, "boat")
        if race is not None:
            tested.append(f"{race:.1f} kn {POINT[kind].lower()} in {band} kn" + (f" ({boat:.1f} on a boat left out)" if boat is not None else ""))
        if any(b["target_status"] == "thin" for b in bands):
            missing.append(f"{band} kn {POINT[kind].lower()} (too few races)")
        missing += sorted({f"{band} kn {POINT[kind].lower()} {b['side']} ({NAMES[g]}: {b['reason']})" for g in WHOSE if g in found
                           for _, b in found[g].values() if b["target_status"] == "unsupported"})
    if not evidence:
        self.missing("P4", "No leaders sailed steadily in this race's wind with a station report near it.")
        return
    said.append(f"Rough guide only. Speed on a race left out is off by {' and '.join(tested)}." if tested else
                "Rough guide only. No other race to test it on.")
    if missing:
        said.append(f"Weak or missing: {'; '.join(missing)}.")
    said.append("No targets for reaching.")
    race = target.get("race")
    wind = (target.get("race_wind") or {}).get(race) or {}
    shares = [o["share_in_another_band"] for o in wind.get("other_stations", [])]
    how = [f"Built from {race_count(len(target['races']))}"
           f"{', then rebuilt without each race and each boat in turn' if tested else ''}."]
    if shares:
        how.append(f"Wind bands use {target['station']}; another station would move {100 * min(shares):.0f} to "
                   f"{100 * max(shares):.0f}% of our minutes to another band.")
    self.put("P4", " ".join(said), " ".join(how) + " " + gps_order(target) + CARD, evidence)


def memberships(target, group):
    g = target["groups"][group]
    return g.get("membership") or {r: v["membership"] for r, v in g["races"].items()}


def answer(self):
    target = self.data.get("targets", {})
    if target.get("schema_version") != SCHEMA:
        for id in ("P1", "P2", "P3", "P4"):
            self.missing(id, "The targets have not been built for this race.")
        return
    for rule in (answer_targets, answer_change, answer_ours, answer_trust):
        rule(self, target)
