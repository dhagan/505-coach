"""Our tracks on a phone: one leg at a time, a clean picture, and the detail on a tap.

    python -m coach.trackview OUT.html RACE_FOLDER TRACKS COURSE [RACE_FOLDER TRACKS COURSE ...] [--boat "USA 1"]

Every leg is drawn the way the boat was going, so left and right are as the crew saw them. The page is one
file with no links out. It holds other boats' tracks, so it is private.
"""
import argparse
from html import escape
import json
from math import atan2, cos, degrees, radians, sin
from pathlib import Path
from statistics import median

from . import chain, gains
from .gate import SEC, build_paths
from .gate import read_config as read_gate_config
from .legs import StaticMark, full_course
from .lengths import BL
from .results import write_private
from .storage_benchmark import load_observations
from .tacks import read_config as read_tacks_config

PAGE = Path(__file__).resolve().parent / "web" / "trackview.html"
MIDDLE_M = 50
LETTER = {"port": "P", "starboard": "S"}


def read(folder, name):
    return json.loads((Path(folder) / f"{name}.json").read_text(encoding="utf-8"))


def names(refs, last):
    out, seen = {}, {}
    for leg in range(1, last + 1):
        kind = {"tack": "Beat", "gybe": "Run"}.get(refs[leg]["turn_label"], "Reach")
        seen[kind] = seen.get(kind, 0) + 1
        out[leg] = f"{kind} {seen[kind]}"
    return out


def titles(pieces, kind, last_mark, first_mark):
    """What the crew would call each piece."""
    turn = "tack" if kind == "Beat" else "gybe"
    total = sum(p["kind"] == turn for p in pieces)
    out = []
    for i, p in enumerate(pieces):
        n = p["after_turn"]
        if p["kind"] == turn:
            sides = [next((q["side"] for q in way if q["kind"] == "straight" and q["side"]), None) for way in (reversed(pieces[:i]), pieces[i + 1:])]
            if sides[0] == sides[1]:
                sides[1] = None                      # it cannot turn onto the side it was on
            arrow = "\u2192".join(LETTER.get(s, "?") for s in sides)
            out.append((f"{'Last ' + turn if n == total and total > 1 else turn.capitalize() + ' ' + str(n)}, {arrow}", arrow))
        elif p["kind"] == "rounding":
            out.append((f"Rounding {first_mark}" if i == 0 else f"Rounding {last_mark}", None))
        elif kind == "Reach" or not total:
            out.append(("The whole leg" if len(pieces) < 3 else "Along the leg", None))
        else:
            start = first_mark if n == 0 else f"last {turn}" if n == total and total > 1 else f"{turn} {n}"
            end = last_mark if n == total else f"last {turn}" if n + 1 == total and total > 1 else f"{turn} {n + 1}"
            out.append((f"{LETTER.get(p['side'], 'Side not known')}, {start} to {end}", None))
    return out


def track(path, a, b, turn, zero):
    """[[x, y, seconds]] in boat lengths, thinned to what a phone can show."""
    knots = [a, *path.knots(a, b), b]
    keep = [t for i, t in enumerate(knots) if i in (0, len(knots) - 1) or i % 2 == 0]
    return [[*(round(v, 1) for v in turn(p[0])), round((t - zero) / SEC)] for t in keep if (p := path.at(t))]


def build(folder, tracks, course_file, boat=None):
    graph, maneuvers, cohorts = (read(folder, n) for n in ("legs", "maneuvers", "cohorts"))
    course, _ = full_course(Path(course_file).read_bytes())
    boats, paths = build_paths(load_observations(Path(folder) / "fleet_inventory.json", tracks), course, read_gate_config()[0])
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    marks = {n: StaticMark(x) if n in static else x for n, x in paths.items()}
    made = chain.analyse(graph, maneuvers, cohorts, boats, marks, read_tacks_config()[0], chain.read_config()[0])
    refs = {r["leg"]: r for r in maneuvers["leg_references"]}
    cfg = gains.read_config()[0]
    totals, rows = gains.compare(made, graph, refs, cohorts, boats, marks, cfg)
    me = boat or cohorts["subject"]
    if me not in {p["sail"] for p in made["pieces"]}:
        raise SystemExit(f"No track for {me}")
    gained, total = {r["id"]: r for r in rows}, {r["leg"]: r for r in totals if r["sail"] == me}
    leaders = [s for s in gains.leaders_of(cohorts) if s != me][:cfg["leaders"]]
    control = {n["index"]: n for n in graph["nodes"] if n["type"] == "control_point"}
    title, legs = names(refs, max(refs)), []
    for leg in sorted(total):
        mine = [p for p in made["pieces"] if p["sail"] == me and p["leg"] == leg]
        spans = {}
        for p in made["pieces"]:
            if p["leg"] == leg and p["sail"] in (me, *leaders):
                a, b = spans.get(p["sail"], (p["start_us"], p["end_us"]))
                spans[p["sail"]] = min(a, p["start_us"]), max(b, p["end_us"])
        ends = [(p[0], q[0]) for s, (a, b) in spans.items() if (p := boats[s].at(a)) and (q := boats[s].at(b))]
        if not mine or not ends:
            continue
        kind = title[leg].split()[0]
        o, f = (tuple(median(e[i][j] for e in ends) for j in (0, 1)) for i in (0, 1))
        way = radians(refs[leg]["axis_deg"]) if refs[leg]["turn_label"] else atan2(f[0] - o[0], f[1] - o[1])
        # The way the boat is going is up the screen, so left is the crew's left.
        turn = lambda p: (((p[0] - f[0]) * cos(way) - (p[1] - f[1]) * sin(way)) / BL, -((p[0] - f[0]) * sin(way) + (p[1] - f[1]) * cos(way)) / BL)
        zero = min(a for a, _ in spans.values())
        short = lambda n: "the start" if n == 0 else "the finish" if n == max(control) else "the gate" if len(control[n]["marks"]) > 1 else "the top mark" if kind == "Beat" and n == leg or kind == "Run" and n == leg - 1 else "the mark"
        said = titles(mine, kind, short(leg), short(leg - 1))
        pieces = []
        for p, (words, arrow) in zip(mine, said):
            g = gained.get(p["id"], {})
            like = g.get("like")
            pieces.append(dict(k=p["kind"], t=words, a=arrow, b=round((p["start_us"] - zero) / SEC), e=round((p["end_us"] - zero) / SEC),
                               bl=None if "bl" not in g else round(g["bl"], 1), agree=None if "agree" not in g else [round(g["agree"] * g["leaders"]), g["leaders"]],
                               left=None if "left_m" not in g else round(g["left_m"]),
                               like=like and dict(n=like["boats"], kn=round(like["speed_mps"] * 1.94384, 1), deg=round(like["angle_deg"])), doubt=bool(p["doubts"])))
        lanes = dict(left=0, middle=0, right=0)
        others = []
        for s in leaders:
            if s in spans:
                line = track(boats[s], *spans[s], turn, zero)
                off = median(x for x, _, _ in line) * BL
                lanes["middle" if abs(off) <= MIDDLE_M else "left" if off < 0 else "right"] += 1
                others.append(dict(s=s, place=leaders.index(s) + 1, p=line))
        spots = []
        for n, at in ((leg - 1, mine[0]["start_us"]), (leg, mine[-1]["end_us"])):
            for name in control[n]["marks"]:
                if n and name in marks and (p := marks[name].at(at)):
                    spots.append([round(v, 1) for v in turn(p[0])])
        legs.append(dict(name=title[leg], kind=kind, total=None if total[leg]["total_bl"] is None else round(total[leg]["total_bl"], 1),
                         start=None if total[leg]["start_bl"] is None else round(total[leg]["start_bl"], 1), pieces=pieces, me=track(boats[me], *spans[me], turn, zero),
                         others=others, marks=spots, lanes=lanes))
    return dict(boat=me, race=cohorts.get("race_name") or read(folder, "places")["race"], legs=legs)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("output")
    p.add_argument("race", nargs="+", help="race folder, folder of tracks and course file, for each race")
    p.add_argument("--boat")
    p.add_argument("--paper", action="store_true", help="one leg a page, to print as a PDF a phone can show")
    a = p.parse_args()
    if len(a.race) % 3:
        p.error("give a race folder, a folder of tracks and a course file for each race")
    data = [build(*a.race[i:i + 3], a.boat) for i in range(0, len(a.race), 3)]
    data = [d for d in data if d["legs"]]
    if not data:
        raise SystemExit("No legs to draw")
    text = PAGE.read_text(encoding="utf-8").replace("{{TITLE}}", escape(f"{data[0]['boat']} tracks"))
    text = text.replace("{{PAPER}}", "true" if a.paper else "false")
    text = text.replace("{{DATA}}", json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"))
    out = Path(a.output)
    if "docs" in out.resolve().parts:
        raise ValueError("private output required")
    out.unlink(missing_ok=True)
    write_private(str(out), text)
    print(out)


if __name__ == "__main__":
    main()
