"""The blue line: an estimate of the fastest route down a leg, from where and when we began it.

Every boat's GPS says how fast, and which way, a boat could sail at that place, in that minute, on that tack. That has the wind,
the shifts and the tide in it already. Each boat's speeds are first brought to the pace of the quickest of the top ten, so a slow
boat still tells us about the water it was in. Then every route from our spot is tried, and the quickest kept.
It follows the leaders: a minute sailed away from water that two of them sailed, on the same tack, counts half as much again.
That pull fades the further behind them we began, and is gone once they were too long ago to tell us about our own minute.

It is only an estimate, and it is not drawn when:
* too few boats sailed where it would have to go,
* the speeds do not foretell what a leader really did there, once that leader is left out,
* it comes out slower than the leg we really sailed.
"""
from collections import defaultdict
from heapq import heappop, heappush
from math import exp, hypot
from statistics import mean, median

SEC = 1_000_000
STEP = 10            # seconds between readings of a boat's speed, and either side of one
PLACE, TIME = 130.0, 100.0      # metres and seconds: how far a reading still counts for much
BOATS = 4            # different boats near a spot, or no route goes there
READINGS = 5
QUICKEST = 3         # of the top ten: the pace everyone is brought to
AHEAD = 20           # seconds sailed at a time
CELL = 35.0          # metres: one visit on each tack to each square
THERE = 70.0         # metres from where a leader ended the leg
NARROW = 100.0       # metres: this close to a leader's track, on the same tack, is the leaders' water
FEWEST = 2           # leaders
ASTRAY = 1.5         # how much dearer a minute is outside it
TURN = {"beat": 8, "run": 6}    # seconds a tack or a gybe costs
TRIED = 15           # of a boat's readings, spread over the leg, to find its pace
CHECKED = 150        # leaders' readings the speeds are tried on
WRONG = .05          # and how far out they may be on average


def readings(pieces, leg, boats):
    """[(boat, on starboard, seconds, x, y, speed east, speed north)] every ten seconds of straight sailing on a leg."""
    out = []
    for p in pieces:
        if p["leg"] != leg or p["kind"] != "straight" or p["side"] not in ("port", "starboard") or p["sail"] not in boats:
            continue
        at, half = boats[p["sail"]].at, STEP * SEC
        for t in range(p["start_us"] + half, p["end_us"] - half + 1, half):
            before, here, after = at(t - half), at(t), at(t + half)
            if before and here and after:
                (a, b), (x, y), (c, d) = before[0][:2], here[0][:2], after[0][:2]
                out.append((p["sail"], p["side"] == "starboard", t / SEC, x, y, (c - a) / (2 * STEP), (d - b) / (2 * STEP)))
    return out


class Speeds:
    """How fast a quick boat went at any place and time, on each tack."""

    def __init__(self, rows):
        self.rows, self.boxes = rows, defaultdict(list)
        for r in rows:
            self.boxes[self.box(r[1], r[2], r[3], r[4])].append(r)

    @staticmethod
    def box(tack, t, x, y):
        return tack, int(t // (2 * TIME)), int(x // (2 * PLACE)), int(y // (2 * PLACE))

    def at(self, tack, t, x, y, without=None, boats=BOATS):
        """(speed east, speed north), or None where too few boats sailed."""
        _, i, j, k = self.box(tack, t, x, y)
        seen, n, total, east, north = set(), 0, 0.0, 0.0, 0.0
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                for c in (k - 1, k, k + 1):
                    for sail, _, u, p, q, v, w in self.boxes.get((tack, a, b, c), ()):
                        far = ((p - x) ** 2 + (q - y) ** 2) / PLACE ** 2 + ((u - t) / TIME) ** 2
                        if far < 4 and sail != without:
                            much = exp(-far / 2)
                            seen.add(sail)
                            n, total, east, north = n + 1, total + much, east + much * v, north + much * w
        return (east / total, north / total) if n >= READINGS and len(seen) >= boats else None

    def error(self, leaders):
        """How far out the speeds are, on average, on readings from leaders left out in turn. None if none can be tried."""
        rows = [r for r in self.rows if r[0] in leaders]
        out = []
        for r in rows[::max(1, len(rows) // CHECKED)]:
            v, real = self.at(*r[1:5], without=r[0]), hypot(*r[5:])
            if v and real:
                out.append(hypot(*v) / real - 1)
        return mean(out) if out else None


def paced(rows, leaders):
    """The same readings at the pace of the quickest leaders. A boat's pace is against the boats close by, so poor wind isn't taken for a slow boat."""
    speeds, own = Speeds(rows), defaultdict(list)
    for r in rows:
        own[r[0]].append(r)
    pace = {}
    for sail, mine in own.items():
        beside = [(hypot(*r[5:]), v) for r in mine[::max(1, len(mine) // TRIED)] if (v := speeds.at(*r[1:5], without=sail))]
        if beside:
            pace[sail] = mean(ours / hypot(*v) for ours, v in beside if hypot(*v))
    best = sorted(pace[s] for s in leaders if s in pace)[-QUICKEST:]
    if not best:
        return []
    return [(*r[:5], *(v * mean(best) / pace[r[0]] for v in r[5:])) for r in rows if pace.get(r[0])]


class Followed:
    """Where the leaders sailed: how many different leaders came by a place on each tack."""

    def __init__(self, rows, leaders):
        self.boxes = defaultdict(set)
        for r in rows:
            if r[0] in leaders:
                self.boxes[r[1], int(r[3] // NARROW), int(r[4] // NARROW)].add((r[0], r[3], r[4]))

    def at(self, tack, x, y):
        i, j = int(x // NARROW), int(y // NARROW)
        near = {s for a in (i - 1, i, i + 1) for b in (j - 1, j, j + 1) for s, p, q in self.boxes.get((tack, a, b), ()) if hypot(p - x, q - y) <= NARROW}
        return len(near) >= FEWEST


def pull(behind):
    """How much dearer a minute is outside the leaders' water, when we began the leg this many seconds after them."""
    return 1 + (ASTRAY - 1) * max(0, 1 - abs(behind) / (2 * TIME))


def quickest(speeds, start, begin, ends, turn, followed, astray=ASTRAY):
    """(seconds, [(x, y)], turns) of the quickest route from a spot to any of the ends, or None. Always the soonest place next."""
    queue, seen, count = [], set(), 0
    for tack in (True, False):
        heappush(queue, (begin, count := count + 1, tack, start, None, True, begin))
    while queue:
        cost, _, tack, (x, y), before, straight, t = heappop(queue)
        square = tack, round(x / CELL), round(y / CELL)
        if square in seen:
            continue
        seen.add(square)
        node = (x, y), tack, before
        end = min(ends, key=lambda e: hypot(e[0] - x, e[1] - y))
        left, v = hypot(end[0] - x, end[1] - y), speeds.at(tack, t, x, y)
        if left < THERE and v:
            way, turns = [end], 0
            while node:
                way.append(node[0])
                turns += bool(node[2] and node[2][1] != node[1])
                node = node[2]
            return t - begin + left / hypot(*v), way[::-1], turns
        if v:
            there = x + v[0] * AHEAD, y + v[1] * AHEAD
            heappush(queue, (cost + AHEAD * (1 if followed.at(tack, *there) else astray), count := count + 1, tack, there, node, True, t + AHEAD))
        if before and straight:
            heappush(queue, (cost + turn, count := count + 1, not tack, (x, y), node, False, t + turn))
    return None


def fastest(pieces, legs, leg, kind, me, leaders, boats):
    """(the route as {way, turns, seconds}, None), or (None, why it can't be told)."""
    ours = next((r for r in legs if r["leg"] == leg and r["sail"] == me), None)
    spot = boats[me].at(ours["begin_us"]) if ours and ours["begin_us"] and me in boats else None
    if not spot or not ours["end_us"]:
        return None, "no GPS for you at both ends"
    ends = [at[0][:2] for r in legs if r["leg"] == leg and r["sail"] in leaders and r["sail"] in boats and r["end_us"] and (at := boats[r["sail"]].at(r["end_us"]))]
    rows = readings(pieces, leg, boats)
    behind = (ours["begin_us"] - median(began)) / SEC if (began := [r["begin_us"] for r in legs if r["leg"] == leg and r["sail"] in leaders and r["begin_us"]]) else 0
    speeds = Speeds(paced(rows, leaders))
    out = speeds.error(leaders)
    if not ends or out is None:
        return None, "too few boats to tell"
    if abs(out) > WRONG:
        return None, "the boats there don't agree"
    found = quickest(speeds, spot[0][:2], ours["begin_us"] / SEC, ends, TURN[kind], Followed(rows, leaders), pull(behind))
    if not found:
        return None, "too few boats sailed there"
    if found[0] > (ours["end_us"] - ours["begin_us"]) / SEC:
        return None, "you sailed it as fast as our estimate"
    return dict(behind=behind, way=found[1], turns=found[2], seconds=found[0], error=out), None
