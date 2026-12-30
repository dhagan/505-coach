"""One saved record of a race for every report to read: each boat's race in pieces, and what each piece was worth.

    python -m coach.index RACE_FOLDER TRACKS COURSE [RACE_FOLDER TRACKS COURSE ...]

It writes pieces.json in the race folder. A race whose record already matches its files, this code and the settings is
left alone. The pieces come from `chain`, their worth from `gains`: against the race's leaders, and against the
boats that began the leg nearest to that boat.
"""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

from . import chain, gains, pressure, shiftcost, settings
from .gate import build_paths
from .gate import read_config as read_gate_config
from .legs import StaticMark, full_course
from .observations import load_observations
from .results import write_private
from .tacks import read_config as read_tacks_config
from .tacks import sailing

SCHEMA = "race-pieces-4"
READS = ("legs", "maneuvers", "cohorts", "fleet_inventory", "conditions", "straightline")
CODE = ("index", "chain", "gains", "shiftcost", "pressure", "tacks", "places", "gate", "legs", "observations", "ingest")
NUMBERS = ("LEADERS", "START_NEIGHBORS", "FEWEST_LEADERS", "CHANCE", "MIDDLE")


def read(folder, name):
    path = Path(folder) / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def made_from(folder):
    """A fingerprint of everything the record depends on."""
    here, mark = Path(__file__).resolve().parent, hashlib.sha256()
    files = [Path(folder) / f"{n}.json" for n in READS] + [here / f"{n}.py" for n in CODE] + sorted(settings.CONFIG.glob("*-defaults.json"))
    for f in files:
        mark.update(hashlib.sha256(f.read_bytes() if f.is_file() else b"").digest())
    mark.update(repr([settings.read()[n] for n in NUMBERS]).encode())
    return mark.hexdigest()


def leg_names(refs):
    """{leg: (kind, name)}: beat 1, run 1, reach 1."""
    out, seen = {}, {}
    for leg in sorted(refs):
        kind = {"tack": "beat", "gybe": "run"}.get(refs[leg]["turn_label"], "reach")
        seen[kind] = seen.get(kind, 0) + 1
        out[leg] = kind, f"{kind.capitalize()} {seen[kind]}"
    return out


def mark_names(refs, controls):
    """{control: what the crew calls it}."""
    names, last = leg_names(refs), max(controls)
    out = {0: "the start", last: "the finish"}
    for n in controls:
        if 0 < n < last:
            top = names.get(n, ("",))[0] == "beat" or names.get(n + 1, ("",))[0] == "run"
            out[n] = "the gate" if len(controls[n]) > 1 else "the top mark" if top else "the mark"
    return out


def titles(pieces, kind, begins, ends):
    """[(what the crew would call each piece, the sides of a turn)] for one boat's leg, in words."""
    turn = "tack" if kind == "beat" else "gybe"
    total = sum(p["kind"] == turn for p in pieces)
    called = lambda n: f"the last {turn}" if n == total and total > 1 else f"{turn} {n}"
    out = []
    for i, p in enumerate(pieces):
        n = p["after_turn"]
        if p["kind"] == turn:
            sides = [next((q["side"] for q in way if q["kind"] == "straight" and q["side"]), None) for way in (reversed(pieces[:i]), pieces[i + 1:])]
            sides = sides[0], None if sides[0] == sides[1] else sides[1]      # it cannot turn onto the side it was on
            name = f"last {turn}" if n == total and total > 1 else f"{turn} {n}"
            out.append((name[0].upper() + name[1:] + (f", {sides[0]} to {sides[1]}" if all(sides) else ""), sides))
        elif p["kind"] == "rounding":
            out.append((f"Rounding {begins if i == 0 else ends}", None))
        elif kind == "reach":
            out.append(("Along the reach", None))
        else:
            side = p["side"].capitalize() if p["side"] else "Side not known"
            to = ends if n == total else called(n + 1)
            out.append((f"{side}, {begins if n == 0 else called(n)} to {to.removeprefix(turn + ' ') if n else to}", None))
    return out


def course_side(path, a, b, ref, begin, end):
    """Left, middle or right of the line between the marks, on average, looking the way the boat was going."""
    line = end[0] - begin[0], end[1] - begin[1]
    long = (line[0] ** 2 + line[1] ** 2) ** .5
    spots = [p[0] for i in range(5) if (p := path.at(round(a + (b - a) * (i + .5) / 5)))]
    if not spots or not long:
        return None
    off = median(((p[0] - begin[0]) * line[1] - (p[1] - begin[1]) * line[0]) / long for p in spots)
    return "middle" if abs(off) <= settings.read()["MIDDLE"] else "right" if off > 0 else "left"


def leg_ends(leg, kept, boats):
    """Where the fleet began and ended a leg, in the middle, or None."""
    spots = [(boats[s].at(ps[0]["start_us"]), boats[s].at(ps[-1]["end_us"])) for (k, s), ps in kept.items() if k == leg]
    spots = [(a[0], b[0]) for a, b in spots if a and b]
    return [tuple(median(p[i] for p in at) for i in (0, 1)) for at in zip(*spots)] if spots else None


def paths_of(folder, tracks, course_file):
    """(every boat's track, every mark's) in metres."""
    course, _ = full_course(Path(course_file).read_bytes())
    boats, paths = build_paths(load_observations(Path(folder) / "fleet_inventory.json", tracks), course, read_gate_config()[0])
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    return boats, {n: StaticMark(x) if n in static else x for n, x in paths.items()}


def build(folder, tracks, course_file):
    graph, maneuvers, cohorts = (read(folder, n) for n in ("legs", "maneuvers", "cohorts"))
    boats, marks = paths_of(folder, tracks, course_file)
    tacks_cfg, number = read_tacks_config()[0], settings.read()
    made = chain.analyse(graph, maneuvers, cohorts, boats, marks, tacks_cfg, chain.read_config()[0])
    refs = {r["leg"]: r for r in maneuvers["leg_references"]}
    cfg = dict(minimum_group=number["FEWEST_LEADERS"])
    lead, near = (gains.compare(made, refs, who, boats, marks, cfg) for who in
                  (gains.top(cohorts, number["LEADERS"]), gains.nearest(number["START_NEIGHBORS"])))
    standing = {m["tracker_sail"]: m.get("overall_rank") for m in cohorts["results"] if m.get("tracker_sail")}
    _, work = sailing(graph, maneuvers, boats, tacks_cfg)
    shifts = {leg: shiftcost.beat(work[leg], refs[leg], boats, standing, tacks_cfg, number["CHANCE"] / 100, f"{graph['race']}/{leg}")
              for leg in work if refs[leg]["turn_label"] == "tack"}
    controls = {n["index"]: n["marks"] for n in graph["nodes"] if n["type"] == "control_point"}
    names, places = leg_names(refs), mark_names(refs, controls)
    top, close = ({r["id"]: r for r in rows} for _, rows in (lead, near))
    kept = {}
    for p in made["pieces"]:
        kept.setdefault((p["leg"], p["sail"]), []).append(p)
    ends = {leg: leg_ends(leg, kept, boats) for leg in {k for k, _ in kept}}
    pieces, beside = [], {(r["leg"], r["sail"]): r for r in near[0]}
    for (leg, sail), mine in sorted(kept.items()):
        said = titles(mine, names[leg][0], places[leg - 1], places[leg])
        for p, (title, turned) in zip(mine, said):
            g, n = top.get(p["id"], {}), close.get(p["id"], {})
            pieces.append(dict(id=p["id"], sail=sail, leg=leg, kind=p["kind"], title=title, turned=turned, side=p["side"], start_us=p["start_us"], end_us=p["end_us"],
                               part=course_side(boats[sail], p["start_us"], p["end_us"], refs[leg], *ends[leg]) if ends[leg] else None,
                               bl=g.get("bl"), near_bl=n.get("bl"), agree=[round(g["agree"] * g["leaders"]), g["leaders"]] if g else None,
                               left_m=g.get("left_m"), doubts=p["doubts"]))
    rows = [dict(leg=r["leg"], sail=r["sail"], begin_us=kept[r["leg"], r["sail"]][0]["start_us"], end_us=kept[r["leg"], r["sail"]][-1]["end_us"],
                 start_bl=r["start_bl"], total_bl=r["total_bl"], near_bl=beside[r["leg"], r["sail"]]["total_bl"], near=beside[r["leg"], r["sail"]]["leaders"],
                 shift_bl=(shifts.get(r["leg"]) or {}).get(r["sail"])) for r in lead[0]]
    first = set(gains.leaders_of(cohorts))
    ending = {leg: pressure.middle_end([r for r in rows if r["leg"] == leg], boats, first) for leg in refs}
    faster = pressure.sides(read(folder, "straightline").get("blocks", []), boats, refs, {k: names[k][0] for k in refs}, ending)
    wind = (read(folder, "conditions").get("begin") or {}).get("row") or {}
    return dict(schema_version=SCHEMA, race=graph["race"], made_from=made_from(folder), leaders=gains.leaders_of(cohorts), standing=standing,
                wind=dict(station=read(folder, "conditions").get("station"), speed_kn=wind.get("speed_kn"), from_deg=wind.get("direction_from_deg"), utc=wind.get("utc")),
                legs=[dict(leg=k, kind=names[k][0], name=names[k][1], begins=places[k - 1], ends=places[k], shift_checked=bool(shifts.get(k)), pressure=faster.get(k)) for k in sorted(refs)],
                boat_legs=rows, pieces=pieces)


def fresh(folder):
    made = read(folder, "pieces")
    return made.get("schema_version") == SCHEMA and made.get("made_from") == made_from(folder)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("race", nargs="+", help="race folder, folder of tracks and course file, for each race")
    a = p.parse_args()
    if len(a.race) % 3:
        p.error("give a race folder, a folder of tracks and a course file for each race")
    for folder, tracks, course in zip(a.race[::3], a.race[1::3], a.race[2::3]):
        if not fresh(folder):
            made, out = build(folder, tracks, course), Path(folder) / "pieces.json"
            out.unlink(missing_ok=True)
            write_private(out, json.dumps(made, separators=(",", ":"), allow_nan=False))
            print(f"{made['race']}: {len(made['pieces'])} pieces")


if __name__ == "__main__":
    main()
