"""Our tracks on a phone: one leg at a time, a clean picture, and the detail on a tap.

    python -m coach.trackview OUT.html RACE_FOLDER TRACKS COURSE [RACE_FOLDER TRACKS COURSE ...] [--boat "USA 1"]

Every leg is drawn the way the boat was going, so left and right are as the crew saw them. The page is one
file with no links out. It holds other boats' tracks, so it is private.
"""
import argparse
from html import escape
import json
from math import atan2, cos, radians, sin
from pathlib import Path
from statistics import median

from . import index, settings
from .gate import SEC
from .lengths import BL
from .results import write_private

PAGE = Path(__file__).resolve().parent / "web" / "trackview.html"
MIDDLE_M = settings.read()["MIDDLE"]


def track(path, a, b, turn, zero):
    """[[x, y, seconds]] in boat lengths, thinned to what a phone can show."""
    knots = [a, *path.knots(a, b), b]
    keep = [t for i, t in enumerate(knots) if i in (0, len(knots) - 1) or i % 2 == 0]
    return [[*(round(v, 1) for v in turn(p[0])), round((t - zero) / SEC)] for t in keep if (p := path.at(t))]


def build(folder, tracks, course_file, boat=None):
    made, refs = index.read(folder, "pieces"), {r["leg"]: r for r in index.read(folder, "maneuvers")["leg_references"]}
    controls = {n["index"]: n["marks"] for n in index.read(folder, "legs")["nodes"] if n["type"] == "control_point"}
    boats, marks = index.paths_of(folder, tracks, course_file)
    me, legs = boat or index.read(folder, "cohorts")["subject"], []
    if me not in {p["sail"] for p in made["pieces"]}:
        raise SystemExit(f"No track for {me}")
    leaders = [s for s in made["leaders"] if s != me][:settings.read()["LEADERS"]]
    for info in made["legs"]:
        leg, kind = info["leg"], info["kind"]
        rows = {r["sail"]: r for r in made["boat_legs"] if r["leg"] == leg}
        mine = [p for p in made["pieces"] if p["sail"] == me and p["leg"] == leg]
        spans = {s: (rows[s]["begin_us"], rows[s]["end_us"]) for s in (me, *leaders) if s in rows}
        ends = [(p[0], q[0]) for s, (a, b) in spans.items() if (p := boats[s].at(a)) and (q := boats[s].at(b))]
        if not mine or me not in rows or not ends:
            continue
        o, f = (tuple(median(e[i][j] for e in ends) for j in (0, 1)) for i in (0, 1))
        way = radians(refs[leg]["axis_deg"]) if refs[leg]["turn_label"] else atan2(f[0] - o[0], f[1] - o[1])
        # The way the boat is going is up the screen, so left is the crew's left.
        turn = lambda p: (((p[0] - f[0]) * cos(way) - (p[1] - f[1]) * sin(way)) / BL, -((p[0] - f[0]) * sin(way) + (p[1] - f[1]) * cos(way)) / BL)
        zero = min(a for a, _ in spans.values())
        pieces = [dict(k=p["kind"], t=p["title"], a="\u2192".join((s or "?")[0].upper() for s in p["turned"]) if p["turned"] else None,
                       b=round((p["start_us"] - zero) / SEC), e=round((p["end_us"] - zero) / SEC), bl=None if p["bl"] is None else round(p["bl"], 1),
                       agree=p["agree"], left=None if p["left_m"] is None else round(p["left_m"]),
                       like=(k := p["like"]) and dict(n=k["boats"], kn=round(k["speed_mps"] * 1.94384, 1), deg=round(k["angle_deg"])), doubt=bool(p["doubts"])) for p in mine]
        lanes, others = dict(left=0, middle=0, right=0), []
        for s in leaders:
            if s in spans:
                line = track(boats[s], *spans[s], turn, zero)
                off = median(x for x, _, _ in line) * BL
                lanes["middle" if abs(off) <= MIDDLE_M else "left" if off < 0 else "right"] += 1
                others.append(dict(s=s, place=leaders.index(s) + 1, p=line))
        spots = [[round(v, 1) for v in turn(p[0])] for n, at in ((leg - 1, mine[0]["start_us"]), (leg, mine[-1]["end_us"]))
                 for name in controls[n] if n and name in marks and (p := marks[name].at(at))]
        total, start = (None if rows[me][k] is None else round(rows[me][k], 1) for k in ("total_bl", "start_bl"))
        legs.append(dict(name=info["name"], kind=kind.capitalize(), total=total, start=start, pieces=pieces, me=track(boats[me], *spans[me], turn, zero),
                         others=others, marks=spots, lanes=lanes))
    return dict(boat=me, race=made["race"], legs=legs)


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
