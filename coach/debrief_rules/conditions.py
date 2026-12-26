"""S3 C: what were the wind and tide doing?"""
from ..debrief import ref

HERE = "conditions.json"
POINTS = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")


def at(pointer):
    return dict(artifact=HERE, pointer=pointer)


def turn(degrees):
    size = f"{abs(degrees):.0f}°"
    return size if size == "0°" else f"{size} {'right' if degrees > 0 else 'left'}"


def sentence(text):
    return text[:1].upper() + text[1:] + "."


def named(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def timing(c):
    """How far the station's reports were from the two times, and where the station is."""
    when = lambda r: f"{abs(r['age_s']):.0f} s {'before' if r['age_s'] < 0 else 'after'}"
    where = f", {c['from_start_m'] / 1000:.1f} km from the start" if c.get("from_start_m") is not None else ""
    return (f"{c['station']} is a wind station off the course{where}. Its reports are {when(c['begin'])} {c['start_basis']} "
            f"and {when(c['end'])} our finish.")


def speed(self, c):
    limit = c["config"]["steady_change_kn"]
    word = lambda d: "built" if d >= limit else "dropped" if d <= -limit else "held steady"
    change = lambda s: round(s["end"]["row"]["speed_kn"] - s["begin"]["row"]["speed_kn"], 1)
    a, b, d = c["begin"]["row"]["speed_kn"], c["end"]["row"]["speed_kn"], change(c)
    text = f"{word(d).capitalize()}: {a:.1f} kn at the start, {b:.1f} kn at the finish ({d:+.1f}) at {c['station']}."
    other = {}
    evidence = [at("/begin"), at("/end")]
    for i, s in enumerate(c["stations"]):
        if s["station"] != c["station"] and s["begin"] and s["end"] and word(change(s)) != word(d):
            other.setdefault(word(change(s)), []).append(s["station"])
            evidence += [at(f"/stations/{i}/begin"), at(f"/stations/{i}/end")]
    if other:
        text += " Stations disagree: it " + ", and ".join(f"{w} at {named(n)}" for w, n in sorted(other.items())) + "."
    self.put("C1", text, f"{timing(c)} Under {limit:g} kn of change counts as steady (proposed).", evidence)


def direction(self, c):
    a, b = (c[k]["row"]["direction_from_deg"] for k in ("begin", "end"))
    shift = (b - a + 180) % 360 - 180
    beats = [(i, x) for i, x in enumerate(c["beats"]) if x["station_from_deg"] is not None]
    legs = self.data.get("windcheck", {}).get("legs", [])
    against = []
    for leg in legs:
        if leg["verdict"] == "not_backed":
            ours = next((s for s in leg["stations"] if s["station"] == c["station"]), None)
            against.append(f"on leg {leg['leg']} the fleet's angles turned {turn(leg['fleet_turned_deg'])}, " + (
                f"{c['station']} {turn(ours['turned_deg'])}, and " if ours else "and ") +
                f"{len(leg['same_way']) or 'none'} of {len(leg['stations'])} stations backed the fleet")
    apart = c["config"]["station_fleet_difference_deg"]
    for _, x in beats:
        gap = (x["station_from_deg"] - x["fleet_from_deg"] + 180) % 360 - 180
        if abs(gap) > apart:
            against.append(f"on leg {x['leg']} {c['station']} said {x['station_from_deg']:.0f}° and the fleet's angles "
                           f"{x['fleet_from_deg']:.0f}°, more than {apart:g}° apart (proposed limit)")
    across = c.get("between_beats")
    if across and across["verdict"] == "disagree":
        against.append(f"from leg {across['legs'][0]} to leg {across['legs'][1]} the fleet's angles turned "
                       f"{turn(across['fleet_turned_deg'])} and {c['station']} {turn(across['station_turned_deg'])}")
    if against:
        self.missing("C2", "The wind stations and the fleet disagree: " + "; ".join(against) + ".")
        return
    small = c.get("minimum_turn_deg", 4)
    text = f"From {a:.0f}° at the start and {b:.0f}° at the finish at {c['station']}: " + (
        "no clear shift." if abs(shift) < small else f"{turn(shift)}.")
    if beats:
        text += " The fleet's angles say " + ", ".join(f"{x['fleet_from_deg']:.0f}° on leg {x['leg']}" for _, x in beats) + "."
    backed = [leg["leg"] for leg in legs if leg["verdict"] == "backed"]
    how = (f"Most stations backed the fleet's shift on leg {', '.join(map(str, backed))}." if backed else
           "Too few stations had reports to check the fleet's shift." if any(leg["verdict"] == "unknown" for leg in legs) else
           "The fleet showed no clear shift within a beat to check the station against." if "windcheck" in self.data else
           "The fleet's own shifts were not available to check the station against.")
    if across and across["verdict"] == "agree":
        how += (f" From leg {across['legs'][0]} to leg {across['legs'][1]} the fleet's angles turned "
                f"{turn(across['fleet_turned_deg'])} and {c['station']} {turn(across['station_turned_deg'])}.")
    self.put("C2", text, f"{timing(c)} {how}",
             [at("/begin"), at("/end")] + [at(f"/beats/{i}") for i, _ in beats] +
             [ref("tacks", "legs", x["tacks_index"]) for _, x in beats if "tacks" in self.data] +
             [ref("windcheck", "legs", i) for i, _ in enumerate(legs)])


def tide(self, c):
    beats = [(i, b) for i, b in enumerate(c.get("beats", [])) if b.get("tide", {}).get("status") == "modelled"]
    if not beats:
        self.missing("C4", "No tide model file covers the place and time of our beats." if c.get("beats") else
                     "The place and time of the beats are not known, so no tide model can be matched.")
        return
    parts, unsure, sides, small = [], {}, [], c["config"]["side_gap_kn"]
    for _, b in beats:
        m = b["tide"]["models"][0]
        mid = m["middle"]
        way = "with you" if mid["up_kn"] >= small else "against you" if mid["up_kn"] <= -small else "across you"
        parts.append(f"leg {b['leg']}, {mid['speed_kn']:.1f} kn towards the {POINTS[round(mid['to_deg'] / 45) % 8]}, {way}")
        if b["tide"]["side"]:
            sides.append(f"helped the {b['tide']['side']} by {abs(m['right_gain_kn']):.1f} kn on leg {b['leg']}")
        else:
            unsure.setdefault(b["tide"]["reason"], []).append(str(b["leg"]))
    text = "Model, not measured: " + "; ".join(parts) + ". " + (
        "It " + " and ".join(sides) + "." if sides else "No side clearly helped.")
    gone = [str(b["leg"]) for b in c["beats"] if b.get("tide", {}).get("status") != "modelled"]
    how = ("Tide model values near the middle of each beat and halfway out to each side, looking upwind. "
           f"A side counts only if it gains {small:g} kn (proposed) and more than the models differ from each other.")
    if unsure:
        how += " " + sentence("no side called on " + "; ".join(f"leg{'s' * (len(n) > 1)} {' and '.join(n)}, {why}" for why, n in unsure.items()))
    if gone:
        how += f" No model covers leg {', '.join(gone)}."
    self.put("C4", text, how, [at(f"/beats/{i}/tide/models/{j}") for i, b in beats for j, _ in enumerate(b["tide"]["models"])])


def answer(self):
    c = self.data.get("conditions")
    if not c:
        for id in ("C1", "C2", "C3"):
            self.missing(id, "No wind station files for the race day." if id != "C3" else
                         "This needs wind measured on both sides of the course at the same time.")
        self.missing("C4", "No tide model files for the race day.")
        return
    if c.get("begin") and c.get("end") and not c.get("reason"):
        speed(self, c)
        direction(self, c)
    else:
        for id in ("C1", "C2"):
            self.missing(id, sentence(c.get("reason") or "no wind station report near the start and finish"))
    self.missing("C3", c.get("side_wind_reason") or
                 "Stations measured both sides, but there is no agreed way to compare them yet.")
    tide(self, c)
