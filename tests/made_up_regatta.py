"""A made-up regatta, for proving that nothing works only at Hayling. Every boat, place and time is invented.

    python tests/made_up_regatta.py FOLDER          write its tracks and course files, to try run.sh on by hand

Fourteen boats on open water in the southern hemisphere, in a wind from 120 degrees, with TracTrac's other names for
the start marks. Race 1 is two laps up and down with one bottom mark, Race 2 has a gate and a reach, Race 3 one lap.
"""
from datetime import datetime, timedelta, timezone
from html import escape
import gzip
import json
from math import cos, hypot, radians, sin
from pathlib import Path
from random import Random
import sys

EVENT = "Nowhere Bay Open 2031"
OURS = "USA 9252"
BOATS = (OURS, "AUS 11", "AUS 12", "GBR 21", "GBR 22", "GER 31", "GER 32", "DEN 41", "SWE 51", "FRA 61", "USA 71", "USA 72", "POL 81", "CAN 91")
LAT, LON, WIND = -31.0, 100.0, 120.0
UP, DOWN = 43, 38                       # degrees off the wind, sailing upwind and downwind
SPEED = dict(beat=3.0, run=4.6, reach=5.2)      # metres a second
# In metres: right of the wind and up the wind from the start mark, looking upwind.
TOP, BOTTOM, WING, LAST = (150, 900), (150, 150), (-250, 520), (150, 1000)
GATE = ((115, 150), (185, 150))
LINE = [("Start - 1", (0, 0)), ("Start - 2", None)]
COURSES = {
    1: [("Start", LINE), ("Top", [("Top", TOP)]), ("Bottom", [("Bottom", BOTTOM)]), ("Top", [("Top", TOP)]), ("Bottom", [("Bottom", BOTTOM)]),
        ("Finish", [("Finish - 1", (110, 1000)), ("Finish - 2", (190, 1000))])],
    2: [("Start", LINE), ("Top", [("Top", TOP)]), ("Wing", [("Wing", WING)]), ("Gate", [("Gate - 1", GATE[0]), ("Gate - 2", GATE[1])]),
        ("Top", [("Top", TOP)]), ("Finish", [("Finish - 1", (110, 200)), ("Finish - 2", (190, 200))])],
    3: [("Start", LINE), ("Top", [("Top", TOP)]), ("Finish", [("Finish - 1", (110, 200)), ("Finish - 2", (190, 200))])],
}
KINDS = {1: ("beat", "run", "beat", "run", "beat"), 2: ("beat", "reach", "run", "beat", "run"), 3: ("beat", "run")}
DAYS = {1: datetime(2031, 2, 3, 2, 0, tzinfo=timezone.utc), 2: datetime(2031, 2, 3, 4, 0, tzinfo=timezone.utc), 3: datetime(2031, 2, 4, 2, 0, tzinfo=timezone.utc)}
OPENS, STOPS, RETURNS, SHUTS = -60, 90, 130, 240        # the gate boat, in seconds from the signal
END = 2700


def name_of(number):
    return f"Race {number} (Open)"


def heading(degrees):
    return sin(radians(degrees)), cos(radians(degrees))


def gate_boat(t):
    """Close-hauled on port from the start mark, a stop, then back."""
    out = lambda s: tuple(3.0 * (s - OPENS) * v for v in heading(UP))
    far = out(STOPS)
    if t <= STOPS:
        return out(max(t, OPENS - 5))
    back = max(0.0, 1 - max(0, t - RETURNS) / (SHUTS - RETURNS))
    return far[0] * back, far[1] * back


def zigzag(start, end, angles, turns):
    """From start to end on two headings, beginning on the first, with this many turns."""
    (ax, ay), (bx, by) = map(heading, angles)
    dx, dy = end[0] - start[0], end[1] - start[1]
    det = ax * by - ay * bx
    one, two = (dx * by - dy * bx) / det, (ax * dy - ay * dx) / det        # metres on each
    first, second = turns // 2 + 1, (turns + 1) // 2
    out, at = [], start
    for i in range(turns + 1):
        metres, way = (one / first, (ax, ay)) if i % 2 == 0 else (two / second, (bx, by))
        at = at[0] + way[0] * metres, at[1] + way[1] * metres
        out.append(at)
    return out[:-1] + [end]


def sail(number, k):
    """[(x, y, metres a second)] for boat k: where each straight part ends and how fast it was sailed."""
    rng = Random(number * 100 + k)
    begins = OPENS + 15 + 126 * ((k * 5 + number) % len(BOATS)) / len(BOATS)
    gate, way = gate_boat(begins), heading(-UP)
    behind = 6 + rng.random() * 14                                         # metres behind the gate boat
    x, y = gate[0] - heading(UP)[0] * behind, gate[1] - heading(UP)[1] * behind
    path, at = [(x - way[0] * 45, y - way[1] * 45, 0)], (x - way[0] * 45, y - way[1] * 45)
    for (_, marks), kind in zip(COURSES[number][1:], KINDS[number]):
        mark = marks[k % len(marks)][1]
        to = mark[0] + rng.uniform(-12, 12), mark[1] + (8 if kind == "beat" else -8)
        if marks[0][0].startswith("Finish"):
            to = 150 + rng.uniform(-25, 25), mark[1] + (40 if kind == "beat" else -40)
        pace = SPEED[kind] * (1 - .004 * k + rng.uniform(-.015, .015))
        turns = 1 + (k + number) % 4 if kind == "beat" else 1 + (k + number) % 3
        angles = (-UP, UP) if kind == "beat" else ((180 - DOWN, 180 + DOWN) if k % 2 else (180 + DOWN, 180 - DOWN))
        legs = [to] if kind == "reach" else zigzag(at, to, angles, turns)
        path += [(*p, pace) for p in legs]
        at = to
    return begins - 45 / path[1][2], path


def track(number, k):
    """[(seconds from the signal, x, y)], slow for a few seconds after each turn, until a minute after the finish."""
    begins, path = sail(number, k)
    rng, (x, y, _), part, slow, over, out = Random(number * 1000 + k), path[0], 1, 0, 0, []
    for t in range(-150, END):
        if part == len(path):
            over += 1
            if over > 60:
                break
        elif t > begins:
            tx, ty, pace = path[part]
            step, left = pace * (.55 if slow > 0 else 1), hypot(tx - x, ty - y)
            if left <= step:
                x, y, part, slow = tx, ty, part + 1, 8
            else:
                x, y, slow = x + (tx - x) * step / left, y + (ty - y) * step / left, slow - 1
        if t % 2 == 0:
            out.append((t, x + rng.gauss(0, .15), y + rng.gauss(0, .15)))
    return out


def place(x, y):
    """Latitude and longitude of a point given beside and up the wind."""
    (rx, ry), (ux, uy) = heading(WIND + 90), heading(WIND)
    east, north = x * rx + y * ux, x * ry + y * uy
    return LAT + north / 111195, LON + east / (111195 * cos(radians(LAT)))


def stamp(number, t):
    return (DAYS[number] + timedelta(seconds=t)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def course(number, event=EVENT, line=None):
    controls = [(n, line or marks) if n == "Start" else (n, marks) for n, marks in COURSES[number]]
    marks = {name: spot for _, pair in controls for name, spot in pair}
    items = {name: dict(uuid=f"c-{name}", name=name, hasTwoPoints=len(pair) == 2, positionedItems=[dict(name=n) for n, _ in pair]) for name, pair in controls}

    def positions(spot):
        rows = ((t, place(*(spot or gate_boat(t)))) for t in range(-180, END, 3))
        return [dict(timestamp=round((DAYS[number] + timedelta(seconds=t)).timestamp() * 1000), latitude=a, longitude=b) for t, (a, b) in rows]
    return dict(captured_at_utc="made up", viewer_url="made up", source="made up", viewer_mark_positions=[
        dict(map_uuid="m", item_uuid=f"i-{n}", name=n, is_static=False, positions=positions(p)) for n, p in marks.items()],
        metadata=dict(eventName=event, raceName=name_of(number), raceId=f"made-up-{number}", status="UNOFFICIAL", raceStartTime=stamp(number, 0),
                      raceTrackingStartTime=stamp(number, -180), raceTrackingEndTime=stamp(number, END), mapItems=list(items.values()),
                      raceDefaultRouteUUID="r", routes=dict(r=dict(control_points=[f"c-{n}" for n, _ in controls]))))


def kml(number, k, event=EVENT):
    dots = "".join(f"<Placemark><TimeStamp><when>{stamp(number, t)}</when></TimeStamp><Point><coordinates>{b:.7f},{a:.7f},0</coordinates></Point></Placemark>"
                   for t, x, y in track(number, k) for a, b in [place(x, y)])
    return (f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>{escape(f"Event: {event}, Race: {name_of(number)}")}</name>'
            f"<Folder><name>{BOATS[k]} - Made Up</name>{dots}</Folder></Document></kml>")


def write(folder, races=(1, 2, 3), event=EVENT):
    """race1-fleet, race1-course and so on, as the download leaves them."""
    for n in races:
        fleet, at = Path(folder) / f"race{n}-fleet", Path(folder) / f"race{n}-course"
        fleet.mkdir(parents=True), at.mkdir()
        (at / "course.json").write_text(json.dumps(course(n, event)), encoding="utf-8")
        for k, boat in enumerate(BOATS):
            (fleet / f"{boat.replace(' ', '-')}.kml.gz").write_bytes(gzip.compress(kml(n, k, event).encode(), mtime=0))


if __name__ == "__main__":
    write(sys.argv[1])
