"""PROTOTYPE. A short report on each race: where we gained and lost against the race's top ten, and why.

    python -m coach.summary OUT.html RACE_FOLDER TRACKS [RACE_FOLDER TRACKS ...]

Two pages a race: a one-page summary in tables, then the map. When there is more than one race, a page on
which side paid and a regatta page come last. Mistakes and their fixes come from the full debrief's rules,
which judge against the race's top 15. Every word comes from a template and every number from the
built files. Lengths are boat lengths. The report is private: it is made from the whole fleet's tracks.

The parts of a leg are measured apart, from different samples, so they are not forced to add up. What they
leave over is shown as "Rest": side, wind, lanes, and sailing with no leader beside us to compare with.
"""
import argparse
from collections import defaultdict
from html import escape
import json
from math import cos, fsum, radians
from pathlib import Path
from statistics import mean, median

from . import debrief, habits, ledger, settings
from .debrief_rules.advice import LINES
from .gate import build_paths, dot, norm, sub
from .gate import read_config as gate_config
from .gybes import middle
from .legs import StaticMark, full_course
from .lengths import BL, rate
from .overlay import segments
from .results import write_private
from .storage_benchmark import load_observations

SEC = 1_000_000
SET = settings.read()     # config/coach.conf
TOP = SET["LEADERS"]                  # leaders are the race's top ten; those also top ten in the regatta are starred
NEAR = SET["START_NEIGHBORS"]                 # the start is judged against the ten boats that started closest to us in time
GOOD_START = SET["LATE_START"]     # lengths behind the PIN. The owner calls 2.6 good
PEERS = SET["FEWEST_LEADERS"]                 # leaders on the same leg, tack and minute before we compare
WIDE = 15.0               # degrees between us and the leaders before a minute is left out
SIDE_M = SET["MIDDLE"]             # metres off the middle line before a side is named
LONG = .55                # share of the leg on one tack before it is called the long one, and of the first half before it came first
WINDOW, HOT = 3, SET["SMALLEST_HOTSPOT"]       # a hotspot is up to three tenths of a leg, and two lengths or more
SHOW = 1.0                # lengths below which a part is shown as level
FILES = ("cohorts", "legs", "places", "straightline", "turncost", "roundings", "laylines", "courseside", "gybes", "shifts",
         "start", "gate-analysis", "debrief", "fleet_inventory")
MINUS = "\u2212"
# What each mistake the debrief can find is called here, and the priced loss in the ledger that belongs to it.
MISTAKES = {"late": ("Late start", None), "slow_start": ("Slow through the gate", None), "rolled": ("Rolled", None), "early_tack": ("Tacked away early", None),
            "E4": ("Sailed the headers", None), "E5": ("Too many tacks", "extra_tacks"), "E6": ("Banged a corner", None), "E7 too low": ("Too low upwind", None),
            "E7 pinching": ("Pinching", None), "E8": ("Overstood", "overstood"), "E9": ("Extra tacks near the mark", None), "E10": ("Wide in or slow out", "roundings"),
            "E11": ("Wrong gate", None), "E12 too high": ("Too high downwind", None), "E12 too low": ("Too low downwind", None), "E13": ("Too many gybes", "extra_gybes"),
            "E14": ("Wrong side of the run", None), "slow_tack": ("Slow tacks", "slow_tacks"), "slow_gybe": ("Slow gybes", "slow_gybes")}


def signed(v, digits=0):
    if v is None:
        return "n/a"
    r = round(v, digits)
    return "0" if r == 0 else f"{'+' if r > 0 else MINUS}{abs(r):.{digits}f}"


def ordinal(n):
    return "n/a" if n is None else f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def side_of(m):
    return "middle" if abs(m) <= SIDE_M else "right" if m > 0 else "left"


def fit(rows):
    """Seconds a metre further right is worth over a leg, allowing for regatta standing. rows: (offset, seconds, standing)."""
    n = len(rows)
    a, b, c = (mean(r[i] for r in rows) for i in range(3))
    x, y, z = [r[0] - a for r in rows], [r[1] - b for r in rows], [r[2] - c for r in rows]
    xx, zz, xz = fsum(v * v for v in x), fsum(v * v for v in z), fsum(p * q for p, q in zip(x, z))
    xy, zy = fsum(p * q for p, q in zip(x, y)), fsum(p * q for p, q in zip(z, y))
    det = xx * zz - xz * xz
    return (xy * zz - zy * xz) / det if n >= 10 and det > 0 else None


class Race:
    def __init__(self, folder, tracks=None, boat=None):
        self.folder = Path(folder)
        self.d = {n: json.loads((self.folder / f"{n}.json").read_text(encoding="utf-8")) for n in FILES}
        d, c = self.d, self.d["cohorts"]
        self.me, self.name = boat or c["subject"], d["places"]["race"]
        if self.me not in {n["sail"] for n in d["legs"]["nodes"] if n["type"] == "boat"}:
            raise SystemExit(f"No track for {self.me} in {self.name}")
        rank = lambda m: m.get("race_rank") or m.get("gps_finish") or 999
        self.finish = {m["tracker_sail"]: rank(m) for m in [*c["results"], *c["race"]] if m.get("tracker_sail")}
        self.standing = {m["tracker_sail"]: m.get("overall_rank") for m in c["results"] if m.get("tracker_sail")}
        order = sorted((m["tracker_sail"] for m in c["race"] if m.get("tracker_sail")), key=lambda s: (self.finish[s], s))
        self.leaders = [s for s in order if s != self.me][:TOP - (self.finish.get(self.me, 999) <= TOP)]
        self.stars = [s for s in self.leaders if (self.standing.get(s) or 999) <= TOP]
        nodes = {n["id"]: n for n in d["legs"]["nodes"]}
        self.boat_id = {n["sail"]: n["id"] for n in nodes.values() if n["type"] == "boat"}
        self.nodes = nodes
        self.controls = {n["index"]: n["marks"] for n in nodes.values() if n["type"] == "control_point"}
        self.kinds = {l["leg"]: k for f, k in (("courseside", "beat"), ("gybes", "run")) for l in d[f]["legs"]}
        self.pathfinder = d["gate-analysis"].get("pathfinder_hypothesis") == self.me
        self.steps = {(r["sail"], r["leg"]): r["ladder_us"] for r in d["places"]["boat_legs"] if r.get("ladder_us")}
        self.length = {l["leg"]: l.get("length_m") for l in d["places"]["legs"]}
        self.tracks = tracks
        self.data, _ = debrief.load(self.folder)         # what the debrief's own rules read
        count = defaultdict(int)
        self.title = {}
        for k in sorted(self.controls):
            if k:
                kind = self.kinds.get(k, "reach")
                count[kind] += 1
                self.title[k] = (kind, count[kind])
        self.title = {k: f"{kind.capitalize()} {n}" if count[kind] > 1 or kind != "reach" else "Reach" for k, (kind, n) in self.title.items()}
        self.legs = [self.leg(k) for k in sorted(self.title)]
        # The gap at the finish at our average pace round the course. Legs are each at their own pace, so they do not add up to it.
        raced = [(l["pace"], self.length[l["leg"]]) for l in self.legs if l["pace"] and self.length.get(l["leg"])]
        late = self.gap(max(self.title))
        self.behind = None if late is None or not raced else late * fsum(m for _, m in raced) / fsum(m / p for p, m in raced) / BL

    def at(self, sail, k):
        return (self.nodes.get(f"{self.boat_id.get(sail)}/event/{k}") or {}).get("utc_us")

    def pace(self, leg):
        """Our metres made good a second, or the leaders' where we have no start to time from."""
        own = rate(self.d["places"], self.me, leg)
        if own:
            return own, False
        took = [(s[-1] - s[0]) / SEC for x in self.leaders if (s := self.steps.get((x, leg)))]
        return (self.length[leg] / median(took), True) if took and self.length.get(leg) else (None, False)

    def gap(self, k):
        ours, theirs = self.at(self.me, k), [t for s in self.leaders if (t := self.at(s, k)) is not None]
        return None if ours is None or len(theirs) < PEERS else (ours - median(theirs)) / SEC

    def leg(self, k):
        pace, borrowed = self.pace(k)
        now, before = self.gap(k), 0.0 if k == 1 else self.gap(k - 1)
        to = lambda s: None if s is None or not pace else -s * pace / BL
        total = None if now is None or before is None else to(now - before)
        ours = self.at(self.me, k)
        row = dict(leg=k, kind=self.kinds.get(k, "reach"), title=self.title[k], mark=" / ".join(self.controls[k]), borrowed=borrowed, total=total, pace=pace,
                   place=None if ours is None else 1 + sum((t := self.at(s, k)) is not None and t < ours for s in self.boat_id))
        steps = self.steps.get((self.me, k))
        since = steps[1] if k == 1 and steps else None
        row["tenths"] = self.tenths(k, pace)
        row["start"] = to(self.rung_gap(k, 1)) if k == 1 and steps else None
        row["sailing"] = self.sailing(k, since)
        row["turns"] = self.turns(k, since)
        row["marks"] = self.marks(k, pace)
        row["side"] = self.side(k, pace) if row["kind"] != "reach" else None
        parts = [row["start"], *([row["sailing"]["speed_bl"], row["sailing"]["angle_bl"]] if row["sailing"] else []),
                 row["turns"]["bl"] if row["turns"] else None, row["marks"]]
        row["rest"] = None if total is None or row["kind"] == "reach" else total - fsum(p for p in parts if p is not None)
        return row

    def rung_gap(self, k, i):
        ours, theirs = self.steps.get((self.me, k)), [s[i] for x in self.leaders if (s := self.steps.get((x, k)))]
        return None if not ours or len(theirs) < PEERS else (ours[i] - median(theirs)) / SEC

    def tenths(self, k, pace):
        """Lengths gained on the leaders' middle boat in each tenth. The first tenth of a gate start is the start, not sailing."""
        ours, theirs = self.steps.get((self.me, k)), [s for x in self.leaders if (s := self.steps.get((x, k)))]
        if not ours or len(theirs) < PEERS or not pace:
            return []
        out = []
        for i in range(1 if k == 1 else 0, len(ours) - 1):
            took = (ours[i + 1] - ours[i]) / SEC
            out.append(dict(leg=k, step=i, of=len(ours) - 1, bl=(median((t[i + 1] - t[i]) / SEC for t in theirs) - took) * pace / BL,
                            start_us=ours[i], end_us=ours[i + 1], to_mark=(1 - (i + .5) / (len(ours) - 1)) * (self.length.get(k) or 0)))
        return out

    def matched(self, k, a=None, b=None):
        """Our clear minutes with enough leaders on the same leg and tack in the same minute."""
        slots, mine = defaultdict(list), []
        for r in self.d["straightline"]["blocks"]:
            if r["leg"] != k:
                continue
            if r["sail"] == self.me:
                mine.append(r)
            elif r["sail"] in self.leaders:
                slots[r["slot"], r["side"]].append(r)
        out = []
        for r in mine:
            them = slots[r["slot"], r["side"]]
            if len(them) >= PEERS and (a is None or r["start_us"] >= a) and (b is None or r["end_us"] <= b):
                them = {x: median(t[x] for t in them) for x in ("speed_mps", "angle_deg", "progress_mps")}
                fast, wide = r["speed_mps"] - them["speed_mps"], r["angle_deg"] - them["angle_deg"]
                gain = r["progress_mps"] - them["progress_mps"]
                by_speed = fast * abs(cos(radians((r["angle_deg"] + them["angle_deg"]) / 2)))
                if abs(wide) > WIDE:
                    continue                 # that far apart they were not doing the same thing
                out.append(dict(side=r["side"], s=r["seconds"], fast=fast, wide=wide, gain=gain, made=r["progress_mps"], by_speed=by_speed, by_angle=gain - by_speed))
        return out

    @staticmethod
    def pooled(rows):
        s = fsum(r["s"] for r in rows)
        w = lambda x: fsum(r[x] * r["s"] for r in rows)
        return dict(minutes=s / 60, kn=w("fast") / s * 1.94384, deg=w("wide") / s, bl=w("gain") / BL, vmg=w("made") / s * 1.94384, theirs=w("made") / s * 1.94384 - w("gain") / s * 1.94384,
                    speed_bl=w("by_speed") / BL, angle_bl=w("by_angle") / BL) if s else None

    def sailing(self, k, since=None):
        rows = self.matched(k, since)
        out = self.pooled(rows)
        if out:
            out["tacks"] = {side: self.pooled([r for r in rows if r["side"] == side]) for side in ("port", "starboard")}
        return out

    def turns(self, k, since=None):
        def cost(sail):
            mine = [t for t in self.d["turncost"]["turns"] if t["sail"] == sail and t["leg"] == k and (since is None or t["start_us"] >= since)]
            known = [t["lost_m"] for t in mine if t["lost_m"] is not None]
            # A turn that could not be measured is taken at the boat's own middle cost.
            return len(mine), fsum(known) + (len(mine) - len(known)) * (median(known) if known else 0), bool(known) or not mine
        ours, theirs = cost(self.me), [c for s in self.leaders if (s, k) in self.steps and (c := cost(s))[2]]
        if not ours[2] or len(theirs) < PEERS:
            return None
        every = lambda sail: sum(t["sail"] == sail and t["leg"] == k for t in self.d["turncost"]["turns"])
        return dict(ours=every(self.me), theirs=median(every(s) for s in self.leaders if (s, k) in self.steps), bl=(median(c[1] for c in theirs) - ours[1]) / BL)

    def marks(self, k, pace):
        """Getting away from the mark before this leg and getting into the one at its end, against the leaders."""
        out = []
        for part, leg in (("lost_out_s", k - 1), ("lost_in_s", k)):
            rows = [r for r in self.d["roundings"]["roundings"] if k - 1 in r["controls"] or k in r["controls"]]
            rows = [r for r in rows if (max(r["controls"]) == k - 1 if part == "lost_out_s" else min(r["controls"]) == k)]
            ours = [r[part] for r in rows if r["sail"] == self.me and r.get(part) is not None]
            theirs = [r[part] for r in rows if r["sail"] in self.leaders and r.get(part) is not None]
            if ours and len(theirs) >= PEERS and pace:
                out.append((median(theirs) - ours[0]) * pace / BL)
        return fsum(out) if out else None

    def side(self, k, pace):
        source = self.d["courseside" if self.kinds[k] == "beat" else "gybes"]
        info = next(l for l in source["legs"] if l["leg"] == k)
        rows = {r["sail"]: r for r in source["boat_legs"] if r["leg"] == k and r["supported"] and r["mean_offset_m"] is not None}
        lead = [rows[s]["mean_offset_m"] for s in self.leaders if s in rows]
        everyone = [(r["mean_offset_m"], r["leg_seconds"], self.standing[s]) for s, r in rows.items() if self.standing.get(s)]
        paid = info["paid"]["side"] if info["paid"]["status"] == "clear" else None
        worth = None
        if paid and pace and (per_m := fit(everyone)) is not None:
            worth = -per_m * pace            # metres made good for each metre further right
            if (worth > 0) != (paid == "right"):
                worth = None                 # the test and the size disagree, so no size is given
        ours = rows[self.me]["mean_offset_m"] if self.me in rows else None
        count = {n: sum(side_of(v) == n for v in lead) for n in ("left", "middle", "right")}
        if not lead:
            return None
        return dict(paid=paid, worth_100=None if worth is None else abs(worth) * 100, ours=ours, lead=median(lead), count=count, boats=len(lead),
                    fleet=median(e[0] for e in everyone) if everyone else None, checked=info["paid"]["boats"],
                    cost=None if worth is None or ours is None else worth * (ours - median(lead)) / BL, why=self.why(k, info, paid, median(lead)))

    def why(self, k, info, paid, lead):
        """Reasons the files support, and only those that point the same way as the leaders or the side that paid."""
        out, beat = [], self.kinds[k] == "beat"
        way = paid or side_of(lead)
        if beat:
            wind = next((l.get("wind") for l in self.d["shifts"]["legs"] if l["leg"] == k), None)
            if wind and wind["kind"] == "drift":
                to = "right" if wind["drift_deg"] > 0 else "left"
                out.append((to == way, f"Wind shifted {abs(wind['drift_deg']):.0f}\u00b0 {to}"))
        plan = info.get("long_tack" if beat else "long_gybe")
        if plan and plan.get("share") and plan["share"] >= LONG:
            goes = {"starboard": "left", "port": "right"}[plan["side"]] if beat else {"starboard": "right", "port": "left"}[plan["side"]]
            first = [r["long_first"] for r in self.d["courseside" if beat else "gybes"]["boat_legs"] if r["leg"] == k and r["sail"] in self.leaders and r["long_first"] is not None]
            # Sailing the long one first is what puts a boat on that side, so both have to be true.
            if first and median(first) >= LONG:
                out.append((goes == side_of(lead), f"Long {'tack' if beat else 'gybe'} first: {plan['side']}, {plan['share']:.0%} of the leg"))
        tide = next((r["answer"] for r in self.d["debrief"]["rows"] if r["id"] == "C4"), "")
        for part in tide.split("It helped the ")[1:]:
            if f"leg {k}" in part and part.split()[0] == way:
                out.append((True, f"Tide model helps the {way} by {part.split(' by ')[1].split(' kn')[0]} kn"))
        good = [t for ok, t in out if ok]
        return ". ".join(good) + "." if good else "Not known."

    def begin(self):
        """The start against the ten boats nearest us through the gate."""
        rows = {r["sail"]: r for r in self.d["start"]["starts"] if r["status"] == "measured"}
        me = rows.get(self.me)
        if not me:
            return None
        near = sorted((s for s in rows if s != self.me), key=lambda s: (abs(rows[s]["start_us"] - me["start_us"]), s))[:NEAR]
        back = [rows[s]["behind_gate_boat_m"] / BL for s in near if rows[s]["behind_gate_boat_m"] is not None]
        here = [t for s in near if (t := self.at(s, 1)) is not None]
        two = next((a for a in me["after"] if a["seconds"] == 120), None)
        own = None if me["behind_gate_boat_m"] is None else me["behind_gate_boat_m"] / BL
        air = [b for b in me.get("bad_air") or [] if b["tacked_us"] is not None]
        return dict(behind=own, near=median(back) if back else None, order=None if own is None else 1 + sum(b < own for b in back), of=len(back) + 1,
                    two=None if not two or two["gained_m"] is None else two["gained_m"] / BL, two_boats=len(two["beside"]) if two else 0,
                    mark=None if self.at(self.me, 1) is None else 1 + sum(t < self.at(self.me, 1) for t in here), mark_of=len(here) + 1, rolled=[b["sail"] for b in air])

    def hot(self, losses=SET["LOSSES_SHOWN"], gains=SET["GAINS_SHOWN"]):
        """The biggest losses and gains of the race, each with what we measured in the same stretch.

        A stretch is one to three tenths of a leg running, all the same way, and no tenth is used twice.
        """
        pool = []
        for leg in self.legs:
            tenths = leg["tenths"]
            for i in range(len(tenths)):
                for n in range(1, WINDOW + 1):
                    part = tenths[i:i + n]
                    if len(part) == n and all(t["bl"] * part[0]["bl"] > 0 for t in part) and abs(total := fsum(t["bl"] for t in part)) >= HOT:
                        pool.append(dict(leg=leg["leg"], way=1 if total > 0 else -1, bl=total, first=part[0]["step"], end=part[-1]["step"] + 1, of=part[0]["of"],
                                         start_us=part[0]["start_us"], end_us=part[-1]["end_us"]))
            if leg["leg"] == 1 and leg["start"] is not None and abs(leg["start"]) >= HOT:
                steps = self.steps[self.me, 1]
                pool.append(dict(leg=1, way=1 if leg["start"] > 0 else -1, bl=leg["start"], first=0, end=1, of=len(steps) - 1, start_us=steps[0], end_us=steps[1]))
        out = []
        for way, most in ((-1, losses), (1, gains)):
            used = set()
            for r in sorted((r for r in pool if r["way"] == way), key=lambda r: (-abs(r["bl"]), r["start_us"], r["end_us"])):
                mine = {(r["leg"], i) for i in range(r["first"], r["end"])}
                if not mine & used and most:
                    used |= mine
                    most -= 1
                    r["why"] = self.start_words() if r["leg"] == 1 and r["first"] == 0 else self.cause(r)
                    out.append(r)
        for i, r in enumerate(out):
            r["n"] = i + 1
        return out

    def vmg(self, kind):
        """Our ground made good and the leaders', in the same minutes on the same tack. None with too little to compare."""
        out = self.pooled([r for l in self.legs if l["kind"] == kind for r in self.matched(l["leg"], (self.steps.get((self.me, 1)) or [0, None])[1] if l["leg"] == 1 else None)])
        return out if out and out["minutes"] >= 2 else None

    def gate(self):
        """Our place through the start gate, the leaders' middle place, and how many boats went through."""
        order = sorted((r["start_us"], r["sail"]) for r in self.d["start"]["starts"] if r["status"] == "measured")
        place = {sail: i + 1 for i, (_, sail) in enumerate(order)}
        theirs = [place[s] for s in self.leaders if s in place]
        return None if self.me not in place or len(theirs) < PEERS else (place[self.me], median(theirs), len(order))

    def wind(self):
        c = self.data.get("conditions") or {}
        a, b = ((c.get(k) or {}).get("row", {}).get("speed_kn") for k in ("begin", "end"))
        if a is None or b is None:
            return None
        a, b = round(a), round(b)
        return f"{a} kn at {c['station']}, not on the course" if a == b else f"{a} kn at the start, {b} kn at the finish at {c['station']}, not on the course"

    def mistakes(self):
        """Every mistake the debrief's rules name, with where, what it cost if that was measured, and the approved fix."""
        report = debrief.Report(self.data, self.me)
        report.build()
        priced = ledger.analyse(self.data, self.me, ledger.read_config()[0])["groups"].get("race") or dict(ranked=[])
        cost = {r["kind"]: ledger.lost(r) / BL for r in priced["ranked"]}
        b, out = self.begin(), []
        for key in LINES:
            if key not in report.mistakes or key == "late" and b and b["behind"] is not None and b["behind"] < GOOD_START:
                continue
            name, kind = MISTAKES[key]
            bl = cost.get(kind)
            fix = LINES[key].partition(": ")[2]
            out.append(dict(key=key, name=name, where=self.places(report.mistakes[key]), bl=-bl if bl and bl >= .5 else None, fix=fix[0].upper() + fix[1:]))
        return sorted(out, key=lambda m: m["bl"] or 0)

    def places(self, spots):
        """ "leg 4, 91% in, 255 m to the mark" as "Beat 2, 91%"."""
        found = defaultdict(list)
        for text in dict.fromkeys(spots):
            leg, _, rest = text.partition(", ")
            k = int(leg[4:]) if leg.startswith("leg ") and leg[4:].isdigit() else None
            found[self.title.get(k, text)].append(rest.partition(" ")[0] if k else "")
        said = ["Start" if "0%" in at else name + (", " + " and ".join(at) if any(at) else "") for name, at in found.items()]
        text = "; ".join(said)
        return text[:1].upper() + text[1:]

    def start_words(self):
        b = self.begin()
        text = "The start"
        if b and b["behind"] is not None:
            text += f": {b['behind']:.1f} BL behind the PIN"
        if b and b["rolled"]:
            text += f", rolled by {b['rolled'][-1]}"
        return text + "."

    def cause(self, r):
        a, b, k = r["start_us"], r["end_us"], r["leg"]
        found, beat = [], self.kinds.get(k) == "beat"
        turns = [t for t in self.d["turncost"]["turns"] if t["sail"] == self.me and t["leg"] == k and a <= t["start_us"] < b]
        cost = fsum(t["lost_m"] or 0 for t in turns) / BL
        word = "tack" if beat else "gybe"
        if r["way"] < 0 and cost >= SHOW:
            found.append((cost, f"{len(turns)} {word}{'s' if len(turns) > 1 else ''} cost {cost:.0f} BL"))
        over = [t for x in self.d["laylines"]["boat_legs"] if x["sail"] == self.me and x["leg"] == k for t in x["tacks"]
                if t["status"] == "overstood" and a <= (t["layline_us"] or 0) < b]
        if r["way"] < 0 and over:
            found.append((sum(t["extra_m"] for t in over) / BL, f"overstood by {sum(t['extra_m'] for t in over) / BL:.0f} BL"))
        clear = self.pooled(self.matched(k, a, b))
        if clear and clear["bl"] * r["way"] >= SHOW:
            found.append((abs(clear["bl"]), f"{sailed(clear, beat)} ({signed(clear['bl'])} BL)"))
        for t in self.d["roundings"]["roundings"]:
            if t["sail"] == self.me and a <= t["start_us"] < b or t["sail"] == self.me and t["start_us"] <= a < t["end_us"]:
                theirs = [x["lost_m"] for x in self.d["roundings"]["roundings"] if x["sail"] in self.leaders and x["controls"] == t["controls"] and x["lost_m"] is not None]
                if t["lost_m"] is not None and len(theirs) >= PEERS and (median(theirs) - t["lost_m"]) / BL * r["way"] >= SHOW:
                    gain = (median(theirs) - t["lost_m"]) / BL
                    found.append((abs(gain), f"the rounding at {' / '.join(t['marks'])} ({signed(gain)} BL)"))
        found.sort(key=lambda f: -f[0])
        side = next(l for l in self.legs if l["leg"] == k)["side"]
        if side and side["cost"] is not None and side["cost"] * r["way"] >= SHOW:
            found.append((0, f"you were {'on' if r['way'] > 0 else 'off'} the side that paid ({side['paid']})"))
        if not found:
            return "Not your speed, turns or rounding. Likely wind or position, not proven."
        text = "; ".join(f[1] for f in found)
        rest = abs(r["bl"]) - fsum(f[0] for f in found)
        return text[0].upper() + text[1:] + "."


def sailed(p, beat):
    """"Higher and slower", from one pooled comparison. Upwind a wider angle is lower; downwind it is deeper."""
    kn = "same speed" if abs(p["kn"]) < .15 else f"{abs(p['kn']):.1f} kn {'faster' if p['kn'] > 0 else 'slower'}"
    deg = "same angle" if abs(p["deg"]) < 1 else f"{abs(p['deg']):.0f}\u00b0 {'lower' if p['deg'] > 0 else 'higher'}"
    return "about the same speed and angle" if deg == "same angle" and kn == "same speed" else f"{deg}, {kn}"


# ---- pages ------------------------------------------------------------------------------------------------

def num(v, digits=0):
    way = "" if v is None or round(v, digits) == 0 else "up" if v > 0 else "down"
    return f'<td class="n {way}">{signed(v, digits)}</td>'


def table(head, rows, css=""):
    return (f'<table class="{css}"><thead><tr>' + "".join(f'<th{" class=n" if h.startswith("#") else ""}>{escape(h.lstrip("#"))}</th>' for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(c if c.startswith("<td") else f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


def where(race, r):
    leg = next(l for l in race.legs if l["leg"] == r["leg"])
    return f"{leg['title']}, {100 * r['first'] // r['of']} to {100 * r['end'] // r['of']}%"


def finished(race):
    """The place as words. 999 is how a boat with no published place and no GPS finish is held."""
    place = race.finish.get(race.me)
    if place is not None and place != 999:
        return ordinal(place)
    code = next((m.get("scoring_code") for m in race.data["cohorts"]["results"] if m.get("tracker_sail") == race.me), None)
    return code or ("no finish" if race.behind is None else "place not known")


def raced(race):
    return any(l["total"] is not None for l in race.legs)


def no_race(race):
    """One short page for a race the boat did not sail through."""
    return (f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: {escape(finished(race))}</h1>'
            '<p class="lead">No debrief for this race. The GPS shows no mark roundings or finish for you.</p></section>')


def headline(race):
    big = [l for l in race.legs if l["total"] is not None and l["kind"] != "reach"]
    if not big:
        return ""
    worst, best = min(big, key=lambda l: l["total"]), max(big, key=lambda l: l["total"])
    text = "" if race.behind is None else f"You finished {abs(race.behind):.0f} lengths {'behind' if race.behind > 0 else 'ahead of'} the middle of the race's top ten."
    if worst["total"] <= -SHOW:
        text += f" The worst leg was {worst['title']} ({signed(worst['total'])})."
    text += f" The best was {best['title']} ({signed(best['total'])})." if best is not worst else ""
    return text.strip()


def leader_words(s):
    c = s["count"]
    big = max(c, key=lambda n: (c[n], n))
    return f"{c[big]} of {s['boats']} {big}" if c[big] < s["boats"] else f"All {s['boats']} {big}"


def spot_words(m):
    return "n/a" if m is None else "Middle" if side_of(m) == "middle" else f"{abs(m) / BL:.0f} BL {side_of(m)}"


def paid_words(s):
    return f"<b>{s['paid'].capitalize()}</b>" + (f", {s['worth_100']:.0f} BL" if s["worth_100"] is not None else "") if s["paid"] else "No clear side"


def conditions_words(race):
    said = []
    if wind := race.wind():
        said.append(f"<b>Wind:</b> {escape(wind)}.")
    if (gate := race.gate()) and not race.pathfinder:
        said.append(f"<b>Gate:</b> you went through {ordinal(gate[0])} of {gate[2]}, the top ten's middle boat {ordinal(round(gate[1]))}.")
    vmg = [f"{word} {v['vmg']:.1f} kn, theirs {v['theirs']:.1f}" for word, kind in (("upwind", "beat"), ("downwind", "run")) if (v := race.vmg(kind))]
    if vmg:
        said.append(f"<b>VMG:</b> {'; '.join(vmg)}.")
    return " ".join(said)


def summary(race):
    out = [f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: {escape(finished(race))}</h1><p class="lead">{headline(race)}</p>']
    b = race.begin()
    if race.pathfinder:
        out.append("<p><b>Start:</b> you were the pathfinder, so there is no start to judge.</p>")
    elif b and b["behind"] is not None:
        good = b["behind"] < GOOD_START
        text = f"<b>Start: {'good' if good else 'late'}.</b> {b['behind']:.1f} BL behind the PIN. Your ten neighbours were {b['near']:.1f}, and you were {ordinal(b['order'])} of {b['of']}."
        if b["two"] is not None:
            text += f" After two minutes you had {'gained' if b['two'] > 0 else 'lost'} {abs(b['two']):.1f} BL on the {b['two_boats']} beside you."
        if b["mark"]:
            text += f" At the first mark you were {ordinal(b['mark'])} of those {b['mark_of']}."
        if b["rolled"]:
            text += f" Rolled by {escape(', '.join(dict.fromkeys(b['rolled'])))}."
        out.append(f"<p>{text}</p>")
    else:
        out.append("<p><b>Start:</b> no clear gate crossing in the GPS.</p>")
    out.append(f"<p>{conditions_words(race)}</p>")
    out.append("<h2>Leg by leg, in boat lengths</h2>")
    rows = []
    for l in race.legs:
        s = l["sailing"]
        parts = [l["start"] if l["leg"] == 1 else None, s and s["speed_bl"], s and s["angle_bl"], l["turns"] and l["turns"]["bl"], l["marks"], l["rest"]]
        dash = '<td class="n soft">\u2013</td>'
        rows.append([f"{l['title']}{'*' if l['borrowed'] else ''}", ordinal(l["place"]), num(l["total"]).replace('class="n', 'class="n big')]
                    + [dash if l["kind"] == "reach" or p is None else num(p) for p in parts]
                    + [dash if l["kind"] == "reach" or not l["turns"] else f'<td class="n">{l["turns"]["ours"]}, theirs {l["turns"]["theirs"]:g}</td>'])
    out.append(table(["Leg", "Place", "#Total", "#Start", "#Speed", "#Angle", "#Turns", "#Marks", "#Rest", "#Tacks or gybes"], rows, "legs"))
    out.append('<p class="soft">+ gained, \u2212 lost, against the middle boat of the race\'s top ten. Rest is side, wind, lanes and anything we could not measure.'
               + (" * Lengths at the leaders' pace, as we have no start time." if any(l["borrowed"] for l in race.legs) else "") + "</p>")
    hot = race.hot()
    out.append("<h2>Where you gained and lost, and why</h2>")
    out.append(table(["", "Where", "#BL", "Why"], [[f'<td><span class="dot {"g" if r["way"] > 0 else "l"}">{r["n"]}</span></td>', where(race, r), num(r["bl"]), escape(r["why"])] for r in hot], "hot"))
    out.append("<h2>Mistakes and fixes</h2>")
    found = race.mistakes()
    out.append(table(["Mistake", "Where", "#BL", "Fix"], [[f"<b>{m['name']}</b>", escape(m["where"]), num(m["bl"]) if m["bl"] else '<td class="n soft">\u2013</td>', escape(m["fix"])] for m in found], "fix")
               if found else "<p>None found.</p>")
    out.append("</section>")
    return "".join(out)


def leaders_went(race):
    out = []
    out.append("<h2>Where the leaders went, and why</h2>")
    out.append(table(["Leg", "Leaders", "You", "Side that paid*", "Why"],
                     [[l["title"], leader_words(l["side"]), spot_words(l["side"]["ours"]), paid_words(l["side"]), escape(l["side"]["why"])] for l in race.legs if l["side"]], "sides"))
    out.append('<p class="soft">* The lengths are what each 100 BL further that way was worth.</p>')
    return "".join(out)


def panels(race):
    """One drawing for each beat and run, turned so the next mark is at the top."""
    c, _ = full_course((race.folder / "inputs/course.json").read_bytes())
    boats, paths = build_paths(load_observations(race.folder / "fleet_inventory.json", race.tracks), c, gate_config()[0])
    fixed = {m["name"] for m in c["marks"] if m["is_static"]}
    marks = {n: StaticMark(p) if n in fixed else p for n, p in paths.items()}
    hot, out = race.hot(), []
    for l in race.legs:
        if l["kind"] == "reach":
            continue
        k, a, b = l["leg"], race.at(race.me, l["leg"] - 1), race.at(race.me, l["leg"])
        if b is None or (a is None and k > 1):
            out.append(f'<figure><figcaption><b>{l["title"]}</b> to {escape(l["mark"])}.</figcaption><p class="soft">No map: the GPS does not show when you passed a mark on this leg.</p></figure>')
            continue
        steps = race.steps.get((race.me, k))
        a = a if a is not None else race.d["start"]["opening_us"]
        begin = boats[race.me].at(a)[0] if k == 1 else middle([marks[m] for m in race.controls[k - 1] if m in marks], a)
        end = middle([marks[m] for m in race.controls[k] if m in marks], b)
        if begin is None or end is None:
            continue
        if k == 1:                          # the middle of the leaders' starts, so the beat is not turned by ours
            starts = [boats[s].at(t)[0] for s in race.leaders if (t := race.at(s, 0)) is not None and boats[s].at(t)]
            begin = (mean(p[0] for p in starts), mean(p[1] for p in starts)) if starts else begin
        lead = []
        for s in race.leaders:
            x, y = race.at(s, k - 1), race.at(s, k)
            if x is not None and y is not None:
                lead += [(s in race.stars, piece) for piece in segments(boats[s], x, y, begin, end)]
        if steps:
            worth = {t["step"]: t["bl"] for t in l["tenths"]}
            if k == 1 and l["start"] is not None:
                worth[0] = l["start"]
            own = [(worth.get(i, 0), piece) for i in range(len(steps) - 1) for piece in segments(boats[race.me], steps[i], steps[i + 1], begin, end)]
        else:
            own = [(0, piece) for piece in segments(boats[race.me], a, b, begin, end)]
        spots = []
        for r in hot:
            if r["leg"] == k:
                p = boats[race.me].at((r["start_us"] + r["end_us"]) // 2)
                if p:
                    v, line = sub(p[0], begin), sub(end, begin)
                    spots.append((r, ((v[0] * line[1] - v[1] * line[0]) / norm(line), dot(v, line) / norm(line))))
        turns = []
        for t in race.d["turncost"]["turns"]:
            if t["sail"] == race.me and t["leg"] == k and (p := boats[race.me].at((t["start_us"] + t["end_us"]) // 2)):
                v, line = sub(p[0], begin), sub(end, begin)
                turns.append(((v[0] * line[1] - v[1] * line[0]) / norm(line), dot(v, line) / norm(line)))
        out.append(draw(l, lead, own, spots, turns, norm(sub(end, begin)), race))
    return "".join(out)


def draw(l, lead, own, spots, turns, length, race):
    W, H, pad = 330, 200, 12
    xs = [p[0] for _, piece in [*lead, *own] for p in piece] or [0]
    ys = [p[1] for _, piece in [*lead, *own] for p in piece] + [0, length]
    span = max(max(abs(min(xs)), abs(max(xs))) * 2 / (W - 2 * pad), (max(ys) - min(ys)) / (H - 2 * pad))
    X, Y = lambda x: W / 2 + x / span, lambda y: H - pad - (y - min(ys)) / span
    line = lambda piece: " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in piece)
    g = [f'<line x1="{W / 2}" y1="{Y(0):.1f}" x2="{W / 2}" y2="{Y(length):.1f}" class="mid"/>']
    g += [f'<polyline points="{line(p)}" class="lead{" star" if star else ""}"/>' for star, p in lead]
    g += [f'<polyline points="{line(p)}" class="halo"/>' for _, p in own]
    g += [f'<polyline points="{line(p)}" class="us {"gain" if v >= SHOW else "loss" if v <= -SHOW else "even"}" style="stroke-width:{min(8, 2.6 + abs(v) * .3):.1f}"/>' for v, p in own]
    g += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.3" class="turn"/>' for x, y in turns]
    g.append(f'<circle cx="{W / 2}" cy="{Y(length):.1f}" r="5" class="mark"/>')
    for r, (x, y) in spots:
        px, py = X(x), Y(y)
        right = px < W - 78
        g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" class="{"gdot" if r["way"] > 0 else "ldot"}"/><text x="{px:.1f}" y="{py + 3.6:.1f}" class="dn">{r["n"]}</text>'
                 f'<text x="{px + (13 if right else -13):.1f}" y="{py + 4:.1f}" class="lab" text-anchor="{"start" if right else "end"}">{signed(r["bl"])} BL</text>')
    g.append(f'<line x1="{pad}" x2="{pad + 100 * BL / span:.1f}" y1="{H - 5}" y2="{H - 5}" class="bar"/><text x="{pad + 100 * BL / span + 5:.1f}" y="{H - 2}" class="tiny">100 BL</text>')
    s = l["side"]
    text = f"Side that paid: {s['paid']}" if s and s["paid"] else "No side clearly paid"
    return (f'<figure><figcaption><b>{l["title"]}</b> to {escape(l["mark"])}. {signed(l["total"])} BL. {text}.</figcaption>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(l["title"])}: our track over the leaders\' tracks">{"".join(g)}</svg></figure>')


def map_page(race):
    rows = []
    for l in race.legs:
        if l["sailing"] and l["kind"] != "reach":
            cells = []
            for side in ("port", "starboard"):
                p = l["sailing"]["tacks"][side]
                cells += [f"{sailed(p, l['kind'] == 'beat').capitalize()} <span class=soft>({p['minutes']:.0f} min)</span>", num(p["bl"])] if p and p["minutes"] >= 2 else [
                    '<span class="soft">Too little to compare</span>', '<td class="n soft">\u2013</td>']
            rows.append([l["title"], *cells])
    out = [f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: hotspots</h1><p class="soft">Thick <span class="gt">green</span> is where you gained, thick <span class="lt">red</span> where you lost. '
           "Numbers match the page before. Grey is the race's top ten, darker if also top ten overall. Small dots are your tacks and gybes. The next mark is at the top.</p>",
           f'<div class="maps">{panels(race)}</div>']
    if rows:
        out.append("<h2>Where you were higher, lower, faster or slower than the leaders</h2>" + table(["Leg", "Port", "#BL", "Starboard", "#BL"], rows, "sail"))
        out.append('<p class="soft">Only minutes when three or more of the top ten were on the same leg and tack. Turns left out. Tide not removed.</p>')
    return "".join(out) + leaders_went(race) + "</section>"


def event(races):
    boat = escape(races[0].me)
    most = max(sum(l["kind"] != "reach" for l in r.legs) for r in races)
    rows = []
    for r in races:
        main = [l for l in r.legs if l["kind"] != "reach"]
        b = r.begin()
        start = "Pathfinder" if r.pathfinder else "n/a" if not b or b["behind"] is None else f"{b['behind']:.1f}, {'good' if b['behind'] < GOOD_START else 'late'}"
        cells = {(l["kind"], int(l["title"].split()[-1])): l for l in main}
        legs = [num(cells[x]["total"]) if x in cells else '<td class="n soft">\u2013</td>' for x in (("beat", 1), ("run", 1), ("beat", 2), ("run", 2))]
        reach = [l["total"] for l in r.legs if l["kind"] == "reach" and l["total"] is not None]
        reach = fsum(reach) if reach else None
        rows.append([escape(r.name), escape(finished(r)), start, *legs, num(reach), num(None if r.behind is None else -r.behind).replace('class="n', 'class="n big')])
    legs = [l for r in races for l in r.legs if l["kind"] != "reach"]
    add = lambda f: fsum(v for l in legs if (v := f(l)) is not None)
    parts = [("Start", add(lambda l: l["start"])), ("Speed", add(lambda l: l["sailing"] and l["sailing"]["speed_bl"])), ("Angle", add(lambda l: l["sailing"] and l["sailing"]["angle_bl"])),
             ("Turns", add(lambda l: l["turns"] and l["turns"]["bl"])), ("Marks", add(lambda l: l["marks"])), ("Rest: side, wind, lanes, not measured", add(lambda l: l["rest"]))]
    split = []
    for kind in ("beat", "run"):
        mine = [l for l in legs if l["kind"] == kind]
        g = lambda f: fsum(v for l in mine if (v := f(l)) is not None)
        split.append([f"{kind.capitalize()}s", num(g(lambda l: l["total"])).replace('class="n', 'class="n big'), num(g(lambda l: l["start"])) if kind == "beat" else '<td class="n soft">\u2013</td>',
                      num(g(lambda l: l["sailing"] and l["sailing"]["speed_bl"])), num(g(lambda l: l["sailing"] and l["sailing"]["angle_bl"])),
                      num(g(lambda l: l["turns"] and l["turns"]["bl"])), num(g(lambda l: l["marks"])), num(g(lambda l: l["rest"]))])
    assert most <= 4
    known = [("The start", parts[0][1]), ("Speed and angle together", parts[1][1] + parts[2][1]), *parts[3:5]]
    worst = min(known, key=lambda p: p[1])
    lead = (f"Of what we can measure, {worst[0].lower()} cost you most: {abs(worst[1]):.0f} lengths over the event." if worst[1] <= -SHOW
            else "Nothing we can measure cost you lengths over the event.")
    return (f'<section class="page"><h1>{boat}: {len(races)} races in boat lengths</h1><p class="lead">{lead}</p>'
            "<h2>Every race</h2>" + table(["Race", "Finish", "Start, BL behind PIN", "#Beat 1", "#Run 1", "#Beat 2", "#Run 2", "#Reaches", "#At finish"], rows, "event")
            + '<p class="soft">Against the middle boat of each race\'s top ten. Beat 1 includes the start. Finish is by GPS, except Race 1. Race 5 had a reach to the gate and one run. Each leg is at that leg\'s own speed, so the legs don\'t add up to the gap at the finish.</p>'
            + "<h2>What it was made of</h2>" + table(["Legs", "#Total", "#Start", "#Speed", "#Angle", "#Turns", "#Marks", "#Rest"], split, "event")
            + '<p class="soft">Speed and angle count only minutes with three or more of the top ten on the same tack, so they are low.</p>' + repeats(races)
            + '<p class="soft">In the race pages, where the reasons add up to less than the loss, the rest is not explained by anything we can measure.</p></section>')


def repeats(races):
    """Every mistake over the event, then the debrief's four answers on habits."""
    seen = defaultdict(list)
    for r in races:
        for m in r.mistakes():
            seen[m["name"]].append((r.name.replace("Race ", ""), m["bl"]))
    rows = []
    for name, found in sorted(seen.items(), key=lambda x: (fsum(b or 0 for _, b in x[1]), -len(x[1]), x[0])):
        known = [b for _, b in found if b]
        rows.append([name, f"{len(found)} of {len(races)}", num(fsum(known)) if known else '<td class="n soft">\u2013</td>'])
    out = "<h2>Your mistakes over the event</h2>" + '<div class="two">' + "".join(table(["Mistake", "Races", "#BL"], part, "often") for part in (rows[:-(-len(rows) // 2)], rows[-(-len(rows) // 2):]) if part) + "</div>"
    out += '<p class="soft">BL is what we could price, against each race\'s top 15. A dash means it can\'t be priced on its own.</p>'
    folder, me = races[0].folder.parent, races[0].me
    try:
        report = debrief.Report({"habits": habits.compare(folder, subject=me)}, me)
    except (OSError, ValueError, KeyError):
        return out
    report.build()
    ask = [("What keeps coming back", "H1"), ("What costs you most", "H2"), ("What you do well", "H4"), ("What to practice next", "H5")]
    return out + "<h2>Habits</h2>" + table(["", ""], [[f"<b>{q}</b>", escape(report.result[i]["answer"])] for q, i in ask], "habit")


def sides(races):
    rows = []
    for r in races:
        for l in r.legs:
            if l["side"]:
                rows.append([escape(r.name.replace("Race ", "")), l["title"], paid_words(l["side"]), leader_words(l["side"]), spot_words(l["side"]["ours"]), num(l["side"]["cost"]) if l["side"]["cost"] is not None else '<td class="n soft">\u2013</td>', escape(l["side"]["why"])])
    clear = [(r, l) for r in races for l in r.legs if l["side"] and l["side"]["paid"]]
    told = [(r, l) for r, l in clear if l["side"]["ours"] is not None]
    hit = lambda v, paid: side_of(v) == paid
    us, them = sum(hit(l["side"]["ours"], l["side"]["paid"]) for _, l in told), sum(hit(l["side"]["lead"], l["side"]["paid"]) for _, l in told)
    head = (f'<section class="flow"><h1>Which side paid, race by race</h1><p class="lead">A side clearly paid on {len(clear)} of {len(rows)} beats and runs. '
            f"You were on it in {us} of {len(told)}, and the leaders' middle boat in {them}.</p>")
    return (head + table(["Race", "Leg", "Side that paid*", "Leaders went", "You", "#BL to you", "Why"], rows, "allsides")
            + '<p class="soft">* What each 100 BL further that way was worth, across the fleet and by more than luck. Left and right are as you look at the next mark. '
            "\"BL to you\" is an estimate.</p></section>")


CSS = """@page{size:Letter;margin:.55in .6in .6in}*{box-sizing:border-box}
:root{--ink:#1c2430;--soft:#566070;--rule:#cfd6df;--gain:#17692f;--loss:#a3211a}
body{font:10.5pt/1.35 "Liberation Sans",Arial,Helvetica,sans-serif;color:var(--ink);background:#fff;margin:0 auto;max-width:7.4in}
h1{font-size:20pt;line-height:1.15;margin:0 0 3pt}h2{font-size:12.5pt;margin:8pt 0 1pt}p{margin:0 0 5pt}.lead{font-size:12pt}.soft{color:var(--soft)}p.soft{font-size:9.5pt}
.page{break-after:page;margin-bottom:28pt}.flow{break-after:page}body>:last-child{break-after:auto}table{border-collapse:collapse;width:100%;margin:2pt 0 4pt}tr{break-inside:avoid}
th,td{text-align:left;padding:3pt 6pt 3pt 0;border-bottom:.6pt solid var(--rule);vertical-align:top}th{font-size:9.5pt;color:var(--soft);border-bottom:1.1pt solid var(--ink)}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.up{color:var(--gain)}.down{color:var(--loss)}.big{font-weight:700}
.hot td:nth-child(1){width:22pt}.hot td:nth-child(2){width:116pt}.hot td:nth-child(3){width:34pt;padding-right:12pt}.sides td:nth-child(1){width:44pt}.sides td:nth-child(2){width:78pt}.sides td:nth-child(3){width:74pt}.sides td:nth-child(4){width:84pt}
.allsides{font-size:9pt;line-height:1.2}.allsides td{padding-top:1.35pt;padding-bottom:1.35pt}.allsides td:nth-child(1){width:26pt}.allsides td:nth-child(2){width:40pt}.allsides td:nth-child(3){width:82pt}.allsides td:nth-child(4){width:80pt}.allsides td:nth-child(5){width:68pt}.allsides td:nth-child(6){width:52pt;padding-right:12pt}
.sail td:nth-child(3),.sail th:nth-child(3){padding-right:18pt}.sail td:nth-child(1){width:46pt}
.fix,.hot,.sides,.sail,.legs,.often,.habit,.event{font-size:9.5pt}.legs td,.hot td,.fix td,.sides td,.sail td,.often td,.event td,.habit td{padding-top:2pt;padding-bottom:2pt}.fix{font-size:9pt;line-height:1.2}.fix td{padding-top:1.6pt;padding-bottom:1.6pt}.fix td:nth-child(1){width:112pt}.fix td:nth-child(2){width:84pt}.fix td:nth-child(3){width:28pt;padding-right:12pt}
.often td,.habit td,.event td{padding-top:1.3pt!important;padding-bottom:1.3pt!important}.two{display:grid;grid-template-columns:1fr 1fr;gap:0 24pt;align-items:start}.habit thead{display:none}.habit td:nth-child(1){width:130pt}
.dot{display:inline-block;width:14pt;height:14pt;border-radius:50%;color:#fff;font-size:9pt;font-weight:700;text-align:center;line-height:14pt}.dot.g{background:var(--gain)}.dot.l{background:var(--loss)}
.gt{color:var(--gain);font-weight:700}.lt{color:var(--loss);font-weight:700}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:4pt 12pt}figure{margin:0;break-inside:avoid}figcaption{font-size:9.5pt}svg{width:100%;height:auto;border:.6pt solid var(--rule)}
polyline{fill:none;stroke-linejoin:round;stroke-linecap:round}.lead{}polyline.lead{stroke:#b9c1cc;stroke-width:1}polyline.star{stroke:#6d7887;stroke-width:1.2}.halo{stroke:#fff;stroke-width:9;opacity:.75}.us.even{stroke:#26313f}.us.gain{stroke:#2a9a4a}.us.loss{stroke:#d2433a}
.mid{stroke:#cfd6df;stroke-dasharray:3 4}.turn{fill:#1c2430}.mark{fill:#e8a100;stroke:#1c2430}.gdot{fill:var(--gain);stroke:#fff;stroke-width:1.5}.ldot{fill:var(--loss);stroke:#fff;stroke-width:1.5}
.dn{fill:#fff;font:700 10px Arial;text-anchor:middle}.lab{font:700 11px Arial;fill:#1c2430;stroke:#fff;stroke-width:3px;paint-order:stroke}.tiny{font:9px Arial;fill:#566070}.bar{stroke:#1c2430;stroke-width:1.5}
@media(max-width:640px){body{padding:12px}.maps{grid-template-columns:1fr}table{display:block;overflow-x:auto}}@media print{body{max-width:none}.page,.flow{margin-bottom:0}.page:last-child{break-after:auto}}"""


def render(races):
    body = "".join(summary(r) + map_page(r) if raced(r) else no_race(r) for r in races) + (sides(races) + event(races) if len(races) > 1 else "")
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'
            f"{escape(races[0].me)} race summary</title>"
            f"<style>{CSS}</style>{body}</html>")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("output")
    p.add_argument("pairs", nargs="+", help="a built race folder and its tracks folder, for each race")
    p.add_argument("--boat", help="another boat, by sail number. Every race is built for the whole fleet, so nothing has to be rebuilt")
    a = p.parse_args()
    if len(a.pairs) % 2:
        p.error("give a tracks folder for each race folder")
    write_private(Path(a.output), render([Race(f, t, a.boat) for f, t in zip(a.pairs[::2], a.pairs[1::2])]))


if __name__ == "__main__":
    main()
