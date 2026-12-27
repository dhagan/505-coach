"""S6 V: how was our VMG against the leaders?

Read from the same matched minutes as the targets: same minute, same leg, same tack, both over
the ground. Nothing is corrected for tide.
"""
from math import cos, fsum, radians

from ..debrief import FILES
from ..straightline import mean_and_error
from ..targets import BL, CFG, KNOT, SCHEMA
from .polars import NAMES, join

IDS = ("V1", "V2", "V3")


def compare(found, kind):
    """One group, one way of sailing: every steady matched minute, both tacks together."""
    rows = [(i, m) for i, m in enumerate(found["matches"]) if m["kind"] == kind and m["steady"]]
    if not rows:
        return None
    mine = [m for _, m in rows]
    seconds = fsum(m["seconds"] for m in mine)
    mean = lambda key: fsum(m[key] * m["seconds"] for m in mine) / seconds
    vmg, error = mean_and_error(mine, "vmg_delta_kn")
    speed, angle = mean("speed_delta_kn"), mean("angle_delta_deg")
    # What the speed gap alone is worth at the angle between ours and theirs. The rest is angle.
    from_speed = speed * abs(cos(radians(mean("angle_deg") - angle / 2)))
    return dict(rows=[i for i, _ in rows], seconds=seconds, tacks=len({(m["leg"], m["tack"]) for m in mine}),
                boats=len({x["sail"] for m in mine for x in m["leaders"]}), ours=mean("vmg_kn"), vmg=vmg, speed=speed, angle=angle,
                from_speed=from_speed, from_angle=vmg - from_speed, lengths=vmg / KNOT * seconds / BL,
                enough=len({(m["leg"], m["tack"]) for m in mine}) >= CFG["minimum_tacks"],
                clear=error is not None and abs(vmg) > CFG["minimum_gap_in_errors"] * error)


def one(r, name):
    if not r["enough"]:
        return f"too few tacks or gybes to call it against the {name}"
    size = f"{abs(r['lengths']):.0f} BL {'gained on' if r['lengths'] > 0 else 'lost to'} the {name}"
    return size if r["clear"] else f"no clear gap to the {name}"


def answer(self):
    target = self.data.get("targets", {})
    race = target.get("race")
    if target.get("schema_version") != SCHEMA or not race or target["basis"] != "ground":
        for id in IDS:
            self.missing(id, "The matched sailing over the ground has not been built for this race.")
        return
    where = target["race_parts"][race]["compared"]
    point = lambda g, i: dict(artifact=FILES["targets"], pointer=f"/race_parts/{race}/compared/{g}/matches/{i}")
    limit = (f"Clear is past {CFG['minimum_gap_in_errors']} times its own error, over {CFG['minimum_tacks']} or more tacks or gybes (proposed).")
    why, proof = [], []
    for id, kind in (("V1", "upwind"), ("V2", "downwind")):
        found = {g: r for g, w in where.items() if (r := compare(w, kind))}
        if not found:
            self.missing(id, f"No clear minute of ours {kind} had {CFG['minimum_peers']} leaders on the same leg and tack.")
            continue
        parts = [one(r, NAMES[g]) for g, r in found.items()]
        first = next(iter(found.values()))
        rates = [f"{r['ours']:.1f} kn to the {NAMES[g]}' {r['ours'] - r['vmg']:.1f}" for g, r in found.items()]
        used = [f"{r['seconds'] / 60:.0f} minutes against {r['boats']} {NAMES[g]}" for g, r in found.items()]
        text = join(parts)
        self.put(id, f"{text[0].upper() + text[1:]}. Our VMG was {join(rates)}.",
                 f"Same minute, leg and tack: {'; '.join(used)}. Over the ground, tide not removed. Turns left out. " + limit,
                 [point(g, i) for g, r in found.items() for i in r["rows"]],
                 dict(clear=all(r["enough"] and r["clear"] for r in found.values())))
        for g, r in found.items():
            if not (r["enough"] and r["clear"]):
                continue
            proof += [point(g, i) for i in r["rows"]]
            same = r["from_speed"] * r["vmg"], r["from_angle"] * r["vmg"]
            cause = "speed" if same[0] > 0 >= same[1] else "angle" if same[1] > 0 >= same[0] else (
                "both, mostly " + ("speed" if same[0] >= same[1] else "angle"))
            how = [f"{abs(r['angle']):.0f}° {'higher' if r['angle'] <= 0 else 'lower' if kind == 'upwind' else 'deeper'}"] if abs(r["angle"]) >= .5 else ["the same angle"]
            how.append(f"{abs(r['speed']):.1f} kn {'faster' if r['speed'] > 0 else 'slower'}" if abs(r["speed"]) >= .05 else "the same speed")
            why.append(f"{kind.capitalize()} against the {NAMES[g]}: {cause}. We sailed {' and '.join(how)}.")
    if why:
        self.put("V3", " ".join(why), "The speed gap is priced at the angle between ours and theirs; the rest of the VMG gap is angle. "
                 "Only clear gaps are explained.", proof, dict(clear=True))
    elif any(self.result[id]["evidence"] for id in IDS[:2]):
        self.put("V3", "No clear VMG gap to explain.", "Only clear gaps in V1 and V2 are explained. " + limit,
                 [e for id in IDS[:2] for e in self.result[id]["evidence"]])
    else:
        self.missing("V3", "There is no matched sailing to explain.")
