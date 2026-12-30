"""PROTOTYPE. A short report on each race: where we gained and lost against the race's top ten, and why.

    python -m coach.summary OUT.html RACE_FOLDER TRACKS [RACE_FOLDER TRACKS ...]

Two pages a race: a one-page summary in tables, then the map. When there is more than one race, a page on
which side paid and a regatta page come last. Mistakes and their fixes come from the full debrief's rules,
judged here against the race's top ten. What each piece of a leg gained or lost comes from `index`. Every word comes from a template and every number from the
built files. Lengths are boat lengths. The report is private: it is made from the whole fleet's tracks.

The parts of a leg are measured apart, from different samples, so they are not forced to add up. What they
leave over is shown as "Rest": side, wind, lanes, and sailing with no leader beside us to compare with.
"""
import argparse
from collections import defaultdict
from html import escape
import json
from math import fsum
from pathlib import Path
import re
from statistics import mean, median

from . import agree, courseside, debrief, gains, habits, index, ledger, pressure, questions, route, settings, straightline
from .cohorts import left_out_line
from .debrief_rules import errors
from .debrief_rules.advice import LINES
from .debrief_rules.result import CONFIG
from .gains import PEERS
from .gate import dot, norm, sub
from .gybes import middle
from .lengths import BL, rate
from .overlay import segments
from .results import write_private

SEC = 1_000_000
RULES = json.loads(errors.DEFAULTS.read_text())
SET = settings.read()     # config/coach.conf
TOP = SET["LEADERS"]                  # leaders are the race's top ten; those also top ten in the regatta are starred
NEAR = SET["START_NEIGHBORS"]                 # the start is judged against the ten boats that started closest to us in time
GOOD_START = SET["LATE_START"]     # lengths behind the PIN. The owner calls 2.6 good
SIDE_M = SET["MIDDLE"]             # metres off the middle line before a side is named
EDGES = 6                 # on the page with the maps
LONG = .55                # share of the leg on one tack before it is called the long one, and of the first half before it came first
HOT = SET["SMALLEST_HOTSPOT"]          # lengths
LEAST_FLEET = courseside.read_config()[0]["minimum_boats"]      # with a regatta standing, before a side can be said to have paid
SHOW = 1.0                # lengths below which a part is shown as level
FILES = ("cohorts", "legs", "places", "straightline", "turncost", "roundings", "laylines", "courseside", "gybes", "shifts",
         "start", "gate-analysis", "gatechoice", "topcone", "debrief", "fleet_inventory", "pieces")
MINUS = "\u2212"
# What each mistake the debrief can find is called here, and the priced loss in the ledger that belongs to it.
MISTAKES = {"late": ("Late start", None), "slow_start": ("Slow through the gate", None), "rolled": ("Rolled", None), "early_tack": ("Tacked away early", None),
            "E4": ("Sailed the headers", None), "E5": ("Too many tacks", "extra_tacks"), "E6": ("Banged a corner", None), "E7 too low": ("Too low upwind", None),
            "E7 pinching": ("Pinching", None), "E8": ("Overstood", "overstood"), "E9": ("Extra tacks near the mark", None), "E10": ("Wide in or slow out", "roundings"),
            "E11": ("Wrong gate", None), "E12 too high": ("Too high downwind", None), "E12 too low": ("Too deep downwind", None), "E13": ("Too many gybes", "extra_gybes"),
            "E14": ("Wrong side of the run", None), "E14 beat": ("Wrong side of the beat", None), "slow_tack": ("Slow tacks", "slow_tacks"), "slow_gybe": ("Slow gybes", "slow_gybes")}

# The question behind a mistake, where its name is not the question's own
ASKS = {"late": "E1", "slow_start": "E1", "rolled": "E2", "early_tack": "E3", "slow_tack": "E15", "slow_gybe": "E15"}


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
        if not (self.folder / "pieces.json").is_file():
            raise SystemExit(f"{self.folder.name} has no pieces.json. Run: sh run.sh report")
        self.d = {n: json.loads((self.folder / f"{n}.json").read_text(encoding="utf-8")) for n in FILES}
        d, c = self.d, self.d["cohorts"]
        self.me, self.name = boat or c["subject"], d["places"]["race"]
        self.finish = gains.finishes(c)
        self.standing = {m["tracker_sail"]: m.get("overall_rank") for m in c["results"] if m.get("tracker_sail")}
        self.leaders = gains.others_in_top(c, self.me, TOP)
        self.stars = [s for s in self.leaders if (self.standing.get(s) or 999) <= TOP]
        nodes = {n["id"]: n for n in d["legs"]["nodes"]}
        self.boat_id = {n["sail"]: n["id"] for n in nodes.values() if n["type"] == "boat"}
        self.tracked = self.me in self.boat_id
        self.nodes = nodes
        self.controls = {n["index"]: n["marks"] for n in nodes.values() if n["type"] == "control_point"}
        self.gates = {n["index"]: n["name"] for n in nodes.values() if n["type"] == "control_point" and len(n["marks"]) > 1}
        self.kinds = {l["leg"]: l["kind"] for l in d["pieces"]["legs"]}
        self.pathfinder = d["gate-analysis"].get("pathfinder_hypothesis") == self.me
        self.steps = {(r["sail"], r["leg"]): r["ladder_us"] for r in d["places"]["boat_legs"] if r.get("ladder_us")}
        self.length = {l["leg"]: l.get("length_m") for l in d["places"]["legs"]}
        self.tracks = tracks
        self.data, _ = debrief.load(self.folder)         # what the debrief's own rules read
        self.judged = self.kept = self.stretches = None
        self.pieces = [p for p in d["pieces"]["pieces"] if p["sail"] == self.me]
        self.worth = {r["leg"]: r for r in d["pieces"]["boat_legs"] if r["sail"] == self.me}
        self.shifts = {l["leg"]: self.shift(l["leg"]) for l in d["pieces"]["legs"] if l["shift_checked"]}
        count = defaultdict(int)
        self.title = {}
        for k in sorted(self.controls):
            if k:
                kind = self.kinds.get(k, "reach")
                count[kind] += 1
                self.title[k] = (kind, count[kind])
        self.title = {k: f"{kind.capitalize()} {n}" if count[kind] > 1 or kind != "reach" else "Reach" for k, (kind, n) in self.title.items()}
        self.legs = [self.leg(k) for k in sorted(self.title)]
        self.behind = {n: self.finish_gap(n) for n in (1, TOP)}

    def finish_gap(self, place):
        """Lengths behind the boat that finished in this place, at our average pace round the course. Below zero is ahead."""
        raced = [(l["pace"], self.length[l["leg"]]) for l in self.legs if l["pace"] and self.length.get(l["leg"])]
        last, them = max(self.title), next((s for s, p in self.finish.items() if p == place), None)
        ours, theirs = self.at(self.me, last), self.at(them, last)
        if ours is None or theirs is None or not raced or them == self.me:
            return None
        return (ours - theirs) / SEC * fsum(m for _, m in raced) / fsum(m / p for p, m in raced) / BL

    def shift(self, leg):
        """What the wind shifts on a beat were worth to us against the top ten. An estimate, only for beats that pass the check."""
        rows = {r["sail"]: r["shift_bl"] for r in self.d["pieces"]["boat_legs"] if r["leg"] == leg and r["shift_bl"] is not None}
        theirs = [rows[s] for s in self.leaders if s in rows]
        return rows[self.me] - median(theirs) if self.me in rows and len(theirs) >= PEERS else None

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
        worth = self.worth.get(k, {})
        total = worth.get("total_bl")
        if total is None and now is not None and before is not None:
            total = to(now - before)
        ours = self.at(self.me, k)
        row = dict(leg=k, kind=self.kinds.get(k, "reach"), title=self.title[k], mark=self.gates.get(k) or self.controls[k][0], borrowed=borrowed, total=total, pace=pace,
                   place=None if ours is None else 1 + sum((t := self.at(s, k)) is not None and t < ours for s in self.boat_id))
        row["near"], row["start"] = worth.get("near_bl"), worth.get("start_bl")
        row["sailing"] = self.sailing(k)
        row["turns"] = self.turns(k)
        row["marks"] = self.marks(k, pace)
        row["side"] = self.side(k, pace) if row["kind"] != "reach" else None
        parts = [row["start"], *([row["sailing"]["speed_bl"], row["sailing"]["angle_bl"]] if row["sailing"] else []),
                 row["turns"]["bl"] if row["turns"] else None, row["marks"]]
        row["rest"] = None if total is None or row["kind"] == "reach" else total - fsum(p for p in parts if p is not None)
        return row

    def matched(self, k, a=None, b=None):
        """Our clear minutes on a leg next to the top ten, or only those between two moments."""
        return gains.matched(self.d["straightline"]["blocks"], self.me, self.leaders, k, a, b)

    def sailing(self, k):
        rows = self.matched(k)
        out = gains.pooled(rows)
        if out:
            out["tacks"] = {side: gains.pooled([r for r in rows if r["side"] == side]) for side in ("port", "starboard")}
        return out

    def turns(self, k):
        def cost(sail):
            mine = [t for t in self.d["turncost"]["turns"] if t["sail"] == sail and t["leg"] == k]
            known = [t["lost_m"] for t in mine if t["lost_m"] is not None]
            # A turn that could not be measured is taken at the boat's own middle cost.
            return len(mine), fsum(known) + (len(mine) - len(known)) * (median(known) if known else 0), bool(known) or not mine
        ours, theirs = cost(self.me), [c for s in self.leaders if (s, k) in self.steps and (c := cost(s))[2]]
        if not ours[2] or (self.me, k) not in self.steps or len(theirs) < PEERS:
            return None
        # The same count as the debrief's own answer, which is made on full tracks only.
        answer = self.against_top_ten().result.get({"beat": "E5", "run": "E13"}.get(self.kinds.get(k)), {}).get("answer", "")
        said = re.search(rf"[Ll]eg {k}: (\d+) (?:tack|gybe)s?, theirs (\d+(?:\.\d)?)", answer)
        return dict(ours=int(said[1]) if said else ours[0], theirs=float(said[2]) if said else median(c[0] for c in theirs), bl=(median(c[1] for c in theirs) - ours[1]) / BL)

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

    def roundings(self):
        """Each mark rounding: what ours cost, what the top ten's usually cost at the same mark, and how many of them we could measure."""
        rows, out = self.d["roundings"]["roundings"], []
        took = {r["leg"]: r["mark"] for r in self.d["gatechoice"].get("boat_legs", []) if r["sail"] == self.me and r.get("mark")}
        gates = {m["name"] for g in self.d["gatechoice"]["gates"] for m in g["marks"] or []}
        for ours in (r for r in rows if r["sail"] == self.me):
            gate = took.get(ours["controls"][0])
            clash = bool(gate) and gate not in ours["marks"] and any(m in gates for m in ours["marks"])     # our track rounds one gate mark, but passes nearer the other
            theirs = [r for r in rows if r["controls"] == ours["controls"] and r["sail"] in self.leaders and r["lost_m"] is not None]
            row = dict(leg=self.title.get(ours["controls"][0], ""), names="/".join(ours["marks"]), clash=clash,
                       mark=self.marks_said([gate] if clash else ours["marks"]), ours=None if clash or ours["lost_m"] is None else ours["lost_m"] / BL,
                       theirs=median(r["lost_m"] for r in theirs) / BL if len(theirs) >= PEERS else None, boats=len(theirs), better=None, even=False, why="two gate marks" if clash else ours["reason"])
            if row["ours"] is not None and row["theirs"] is not None:
                row["better"] = row["theirs"] - row["ours"]
                row["even"] = abs(ours["lost_s"] - median(r["lost_s"] for r in theirs)) <= CONFIG["rounding_resolution_s"]
            out.append(row)
        return out

    def side(self, k, pace):
        source = self.d["courseside" if self.kinds[k] == "beat" else "gybes"]
        info = next((l for l in source["legs"] if l["leg"] == k), None)
        if info is None:                     # a beat to a finish line, which has no one mark to judge the sides from
            return None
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
        return dict(paid=paid, judged=info["paid"]["status"] != "unknown", worth_100=None if worth is None else abs(worth) * 100, ours=ours, lead=median(lead), count=count, boats=len(lead),
                    fleet=median(e[0] for e in everyone) if everyone else None, checked=info["paid"]["boats"],
                    cost=None if worth is None or ours is None else worth * (ours - median(lead)) / BL, why=self.why(k, info, paid, median(lead)))

    def why(self, k, info, paid, lead):
        """Reasons the files support, and only those that point the same way as the leaders or the side that paid."""
        out, beat = [], self.kinds[k] == "beat"
        way = paid or side_of(lead)
        faster = next((l.get("pressure") for l in self.d["pieces"]["legs"] if l["leg"] == k), None)
        more = pressure.side(faster, SET["PRESSURE"])
        if more:
            out.append((more == way, f"Pressure, {abs(faster['speed_kn']):.1f} kn"))
        if beat:
            wind = next((l.get("wind") for l in self.d["shifts"]["legs"] if l["leg"] == k), None)
            if wind and wind["kind"] == "drift":
                to = "right" if wind["drift_deg"] > 0 else "left"
                out.append((to == way, f"Angle, wind shifted {abs(wind['drift_deg']):.0f}\u00b0 {to}"))
        plan = info.get("long_tack" if beat else "long_gybe")
        if plan and plan.get("share") and plan["share"] >= LONG:
            goes = {"starboard": "left", "port": "right"}[plan["side"]] if beat else {"starboard": "right", "port": "left"}[plan["side"]]
            first = [r["long_first"] for r in self.d["courseside" if beat else "gybes"]["boat_legs"] if r["leg"] == k and r["sail"] in self.leaders and r["long_first"] is not None]
            # Sailing the long one first is what puts a boat on that side, so both have to be true.
            if first and median(first) >= LONG:
                out.append((goes == side_of(lead), f"Angle, long {plan['side']} {'tack' if beat else 'gybe'} first"))
        tide = next((r["answer"] for r in self.d["debrief"]["rows"] if r["id"] == "C4"), "")
        for part in tide.split("It helped the ")[1:]:
            if f"leg {k}" in part and part.split()[0] == way:
                out.append((True, f"Current, {part.split(' by ')[1].split(' kn')[0]} kn by the tide model"))
        good = [t for ok, t in out if ok]
        good = [t if n == 0 or t.split(", ")[0] != good[n - 1].split(", ")[0] else t.split(", ", 1)[1] for n, t in enumerate(good)]       # "Angle" once
        return ". ".join(t[0].upper() + t[1:] for t in good) + "." if good else "Can't tell."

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
        """The pieces of the race that lost and gained the most, each with what we measured in the same stretch."""
        pool = [dict(leg=p["leg"], title=p["title"], bl=p["bl"], near=p["near_bl"], start_us=p["start_us"], end_us=p["end_us"], doubt=bool(p["doubts"]))
                for p in self.pieces if p["bl"] is not None]
        first = self.worth.get(1, {})
        if first.get("start_bl") is not None:
            pool.append(dict(leg=1, title="Start", bl=first["start_bl"], near=None, start_us=first["begin_us"], end_us=first["begin_us"], doubt=False))
        pool = sorted((p for p in pool if abs(p["bl"]) >= HOT), key=lambda p: (-abs(p["bl"]), p["start_us"]))
        out = [p for p in pool if p["bl"] < 0][:losses] + [p for p in pool if p["bl"] > 0][:gains]
        for n, r in enumerate(out, 1):
            r.update(n=n, way=1 if r["bl"] > 0 else -1)
            r["why"] = self.start_words() if r["title"] == "Start" else self.cause(r)
        return out

    def vmg(self, kind):
        """Our ground made good and the leaders', in the same minutes on the same tack. None with too little to compare."""
        out = gains.pooled([r for l in self.legs if l["kind"] == kind for r in self.matched(l["leg"])])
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
        """Every mistake the debrief's rules name, with where, what it cost if that was measured, and the approved fix.

        """
        report = self.against_top_ten()
        priced = ledger.analyse(report.data, self.me, ledger.read_config()[0])["groups"].get("race") or dict(events=[], legs=[])
        pace, turns = {l["leg"]: l["made_good_mps"] for l in priced["legs"]}, self.d["turncost"]["turns"]

        def cost(kind, at):
            """What one mistake cost, in BL: on this leg, at this mark, or in the turn that began then. Never added over legs."""
            found = []
            for e in (e for e in priced["events"] if e["kind"] == kind):
                here = (e["pieces"][0]["leg"] == at[0] if kind in ("extra_tacks", "extra_gybes", "overstood") else e["label"] == at if kind == "roundings" else
                        turns[e["source"][1]]["start_us"] == at)
                if here:
                    far = ledger.made_good(((p["leg"], p["seconds"]) for p in e["pieces"]), pace)
                    found.append(-(e["metres"] if far is None else far) / BL)
            return min(found) if found else None

        def places(key, kind, moments):
            """[(where, BL or None)], one for each leg, mark or turn."""
            if key == "E8":                     # priced for the leg, so its turns go together
                legs = defaultdict(list)
                for m in moments:
                    legs[self.turn_at(m)[0]].append(m)
                return [(self.places(ms), cost(kind, (leg,))) for leg, ms in legs.items()]
            return [(self.places([m]), None if kind is None else cost(kind, (int(m.removeprefix("leg ")),) if isinstance(m, str) and m.startswith("leg ") else m)) for m in dict.fromkeys(moments)]

        def row(key, found, sure, guess=False, names=()):
            fix = LINES[key].partition(": ")[2] if key in LINES else "no agreed fix yet."
            found = sorted(((at, bl if bl is not None and bl <= -.5 else None) for at, bl in found), key=lambda f: f[1] or 0)
            dear = [f for f in found if f[1] is not None and f[1] <= -HOT]
            if len(found) - len(dear) > 1:                 # places that cost next to nothing, or can't be priced, share a line
                found = [*dear, ("; ".join(at for at, _ in found[len(dear):]), None)]
            return dict(key=key, name=MISTAKES[key][0] + ("" if sure else "*"), places=found, bl=found[0][1] if found else None, guess=guess, names=names, fix=fix[0].upper() + fix[1:])

        b, out, held = self.begin(), [], self.held()
        for key in LINES:
            if key.split()[0] in held and key != "E8" or key not in report.mistakes or key == "late" and b and b["behind"] is not None and b["behind"] < GOOD_START:
                continue
            sure = report.result[ASKS.get(key, key.split()[0])]["how_sure"] in ("High", "Medium")
            out.append(row(key, places(key, MISTAKES[key][1], report.moments.get(key, [])) or [("Start", None)], sure))
        for id, answer in held.items():
            for key, found, sure, guess in answer.where:
                names = [n for n, _ in found]
                out.append(row(key, places(key, "roundings", names) if id == "E10" else found, sure, guess, names))
        return sorted(out, key=lambda m: m["bl"] or 0)

    def edges(self):
        """Every edge of a beat or a run, the stretch between two turns: what it gained or lost, and how we sailed it next to the top ten."""
        if self.stretches is None:
            self.stretches = []
            for p in self.pieces:
                kind = self.kinds.get(p["leg"])
                if p["side"] and p["bl"] is not None and kind in ("beat", "run"):
                    span = p["title"].partition(", ")[2]
                    how = gains.pooled(self.matched(p["leg"], p["start_us"], p["end_us"]))
                    self.stretches.append(dict(leg=p["leg"], start_us=p["start_us"], kind=kind, bl=p["bl"], near=p["near_bl"], how=how, name=f"{self.title[p['leg']]}, {span}, {p['side']}",
                                               doubt="gps" if p["doubts"] else self.doubt(p["leg"], p["side"], p["start_us"], p["end_us"])))
        return self.stretches

    def held(self):
        """The answers that the tables settle, so that page 3 and the list of mistakes agree with them."""
        if self.kept is None:
            report = self.against_top_ten()
            self.kept = agree.answers(self, report.result, SET["ANGLE"], SET["SMALLEST_LOSS"])
        return self.kept

    def overstands(self):
        """Each time we overstood, with the lengths it added and what the top ten's middle boat lost that way on the same beat."""
        times, out = set(self.against_top_ten().moments.get("E8", [])), []
        rows = self.d["laylines"]["boat_legs"]
        for r in (r for r in rows if r["sail"] == self.me):
            theirs = [fsum(t["extra_m"] for t in x["tacks"] if t["status"] == "overstood") / BL for x in rows if x["leg"] == r["leg"] and x["sail"] in self.leaders and x["judged"]]
            out += [dict(name=self.places([t["layline_us"]]), extra=t["extra_m"] / BL, usual=median(theirs) if len(theirs) >= PEERS else None)
                    for t in r["tacks"] if t["status"] == "overstood" and times & {t["layline_us"], t["start_us"], t["end_us"]}]
        return sorted(out, key=lambda o: -o["extra"])

    def doubt(self, k, side, a, b):
        """Why our angle on one edge is not clear next to the top ten: "short", "uneven", or None if it is. The debrief's own test, on this edge alone."""
        blocks, peers = [x for x in self.d["straightline"]["blocks"] if x["leg"] == k and x["side"] == side], defaultdict(list)
        for x in blocks:
            if x["sail"] in self.leaders:
                peers[x["leg"], x["side"], x["slot"]].append((x["sail"], x))
        seen = straightline.side_summary(straightline.compare([x for x in blocks if x["sail"] == self.me and x["start_us"] >= a and x["end_us"] <= b], peers, dict(minimum_peers=PEERS)))
        if seen.get("blocks", 0) < RULES["minimum_blocks"]:
            return "short"
        way = errors.clear(seen["angle_deg"], seen["angle_error"], RULES["angle_deg"], RULES)
        return None if way and errors.clear(seen["progress_mps"], seen["progress_error"], RULES["progress_mps"], RULES) < 0 else "uneven"

    def sailed(self, p, kind):
        return sailed(p, kind == "beat")

    def spot(self, m):
        return "in the middle" if side_of(m) == "middle" else f"{abs(m) / BL:.0f} BL {side_of(m)}"

    def questions(self):
        """[(id, question, answer, how sure)] for what went wrong. What it cost and how to fix it are in `mistakes`."""
        held = self.held()
        return [(id, re.sub(r"\bwe\b", "you", q["question"]), held[id].text if id in held else q["answer"], held[id].sure if id in held else q["how_sure"]) for id, q in self.against_top_ten().result.items()
                if id[0] == "E" and id not in ("E16", "E17")]

    def against_top_ten(self):
        """The debrief's rules, given the race's top ten to compare with and nobody else."""
        if self.judged is None:
            members = [m for m in self.data["cohorts"]["race"] if m.get("tracker_sail") in self.leaders]
            self.judged = debrief.Report(dict(self.data, cohorts=dict(self.data["cohorts"], race=members, race_size=len(members), overall=[], overall_size=0)), self.me)
            self.judged.build()
        return self.judged

    def places(self, moments):
        """Where a mistake was, from its times or its words ("leg 4", "Gate 3S"): the turn we had just made. Never a percentage."""
        found = defaultdict(list)
        for m in dict.fromkeys(moments):
            if isinstance(m, str):
                leg = m.removeprefix("leg ")
                found[self.title.get(int(leg), m) if leg.isdigit() else self.marks_said(m.split("/"))].append(None)
            else:
                leg, turn = self.turn_at(m)
                found[self.title.get(leg, "Start")].append(turn)
        text = "; ".join(name + (", " + " and ".join(dict.fromkeys(filter(None, at))) if any(at) else "") for name, at in found.items())
        return text[:1].upper() + text[1:]

    def marks_said(self, names):
        """Gate marks by side, looking downwind: "Gate 3, right mark"."""
        side = {m["name"]: f"{g['name']}, {m['looking_downwind']} mark" for g in self.d["gatechoice"]["gates"] for m in g["marks"] or [] if m.get("looking_downwind")}
        return " / ".join(side.get(n, n) for n in names)

    def turn_at(self, us):
        """(leg, the turn being made at this moment or the last one before it, in words). Leg 0 is the start."""
        begun = [p for p in self.pieces if p["start_us"] <= us + 3 * SEC]
        if not begun or us <= self.pieces[0]["start_us"] + SEC:
            return 0, None
        turn = next((p for p in reversed(begun) if p["leg"] == begun[-1]["leg"] and p["kind"] in ("tack", "gybe")), None)
        return begun[-1]["leg"], turn["title"].partition(",")[0].lower() if turn else "off the start"

    def start_verdict(self):
        """Good, late, or close to the PIN but slow through the gate."""
        b = self.begin()
        return "late" if b["behind"] >= GOOD_START else "close but slow" if "slow_start" in self.against_top_ten().mistakes else "good"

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
        clear = gains.pooled(self.matched(k, a, b))
        if clear and clear["bl"] * r["way"] >= SHOW:
            found.append((abs(clear["bl"]), f"{sailed(clear, beat)} ({signed(clear['bl'])} BL)"))
        for t in self.d["roundings"]["roundings"]:
            if t["sail"] == self.me and a <= t["start_us"] < b or t["sail"] == self.me and t["start_us"] <= a < t["end_us"]:
                theirs = [x["lost_m"] for x in self.d["roundings"]["roundings"] if x["sail"] in self.leaders and x["controls"] == t["controls"] and x["lost_m"] is not None]
                if t["lost_m"] is not None and len(theirs) >= PEERS and (median(theirs) - t["lost_m"]) / BL * r["way"] >= SHOW:
                    gain = (median(theirs) - t["lost_m"]) / BL
                    found.append((abs(gain), f"the rounding at {self.marks_said(t['marks'])} ({signed(gain)} BL)"))
        found.sort(key=lambda f: -f[0])
        side = next(l for l in self.legs if l["leg"] == k)["side"]
        if side and side["cost"] is not None and side["cost"] * r["way"] >= SHOW:
            found.append((0, f"{side['paid'] if r['way'] > 0 else 'left' if side['paid'] == 'right' else 'right'} of the top ten, and {side['paid']} paid"))
        if not found and r["title"].startswith("Rounding"):
            return "The rounding, or the wind there. We can't tell which."
        if not found:
            return "Likely wind or position, not proven."
        text = "; ".join(f[1] for f in found)
        rest = abs(r["bl"]) - fsum(f[0] for f in found)
        return text[0].upper() + text[1:] + "."


def sailed(p, beat):
    """"Higher and slower", from one pooled comparison. A wider angle off the wind is lower upwind and deeper downwind."""
    kn = "same speed" if abs(p["kn"]) < .15 else f"{abs(p['kn']):.1f} kn {'faster' if p['kn'] > 0 else 'slower'}"
    level = "same height" if beat else "same depth"
    deg = level if abs(p["deg"]) < 1 else f"{abs(p['deg']):.0f}\u00b0 {'higher' if p['deg'] < 0 else 'lower' if beat else 'deeper'}"
    return f"about the {level} and speed" if deg == level and kn == "same speed" else f"{deg}, {kn}"


# ---- pages ------------------------------------------------------------------------------------------------

def num(v, digits=0):
    way = "" if v is None or round(v, digits) == 0 else "up" if v > 0 else "down"
    return f'<td class="n {way}">{signed(v, digits)}</td>'


def table(head, rows, css=""):
    return (f'<table class="{css}"><thead><tr>' + "".join(f'<th{" class=n" if h.startswith("#") else ""}>{escape(h.lstrip("#"))}</th>' for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(c if c.startswith("<td") else f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


def where(race, r):
    leg = next(l for l in race.legs if l["leg"] == r["leg"])
    return r["title"] if r["title"] == "Start" else f"<b>{leg['title']}.</b> {escape(r['title'])}{'*' if r['doubt'] else ''}"


def finished(race):
    """The place as words. 999 is how a boat with no published place and no GPS finish is held."""
    place = race.finish.get(race.me)
    if place is not None and place != 999:
        return ordinal(place)
    code = next((m.get("scoring_code") for m in race.data["cohorts"]["results"] if m.get("tracker_sail") == race.me), None)
    return code or ("no finish" if race.behind[1] is None else "place not known")


def raced(race):
    return any(l["total"] is not None for l in race.legs)


def no_race(race):
    """One short page for a race the boat did not sail through."""
    return (f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: {escape(finished(race))}</h1>'
            f'<p class="lead">No debrief for this race. {"The GPS shows no mark roundings or finish for you" if race.tracked else "There is no track for you"}.</p></section>')


def left_out(race):
    """The boats with no good track, in one line, and what that does to the top ten."""
    c = race.data["cohorts"]
    moved = any((m["race_rank"] or 999) <= TOP for m in c.get("left_out", []))
    line = left_out_line(c, ", so the next boat moves up" if moved else "")
    return f"<p>{escape(line)}</p>" if line else ""


def headline(race):
    big = [l for l in race.legs if l["total"] is not None and l["kind"] != "reach"]
    if not big:
        return ""
    worst, best = min(big, key=lambda l: l["total"]), max(big, key=lambda l: l["total"])
    said = lambda v, who: None if v is None else f"{abs(v):.0f} BL {'behind' if v > 0 else 'ahead of'} {who}"
    gaps = [t for t in (said(race.behind[1], "the winner"), said(race.behind[TOP], ordinal(TOP))) if t]
    text = f"{', '.join(gaps)}." if gaps else ""
    if worst["total"] <= -SHOW:
        text += f" Worst leg {worst['title']} ({signed(worst['total'])})."
    text += f" {'Best' if best['total'] > -SHOW else 'Smallest loss'} {best['title']} ({signed(best['total'])})." if best is not worst else ""
    return text.strip()


def leader_words(s):
    """"8 of 10 left", or every side where no side had more than half of them."""
    c = s["count"]
    big = max(c, key=lambda n: (c[n], n))
    if c[big] * 2 <= s["boats"]:
        return ", ".join(f"{c[n]} {n}" for n in ("left", "middle", "right") if c[n])
    return f"{c[big]} of {s['boats']} {big}" if c[big] < s["boats"] else f"All {s['boats']} {big}"


def spot_words(m):
    return "n/a" if m is None else "Middle" if side_of(m) == "middle" else f"{abs(m) / BL:.0f} BL {side_of(m)}"


def paid_words(s):
    return f"<b>{s['paid'].capitalize()}</b>" + (f", {s['worth_100']:.0f} BL" if s["worth_100"] is not None else "") if s["paid"] else "No clear side" if s["judged"] else "Not known"


def conditions_words(race):
    said = []
    if wind := race.wind():
        said.append(f"<b>Wind:</b> {escape(wind)}.")
    if (gate := race.gate()) and not race.pathfinder:
        said.append(f"<b>Gate:</b> you went through {ordinal(gate[0])} of {gate[2]}, the top ten typically around {ordinal(round(gate[1]))}.")
    vmg = [f"{word} {v['vmg']:.1f} kn, theirs {v['theirs']:.1f}" for word, kind in (("upwind", "beat"), ("downwind", "run")) if (v := race.vmg(kind))]
    if vmg:
        said.append(f"<b>VMG:</b> {'; '.join(vmg)}.")
    return " ".join(said)


def summary(race):
    out = [f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: {escape(finished(race))}</h1><p class="lead">{headline(race)}</p>{left_out(race)}']
    b = race.begin()
    if race.pathfinder:
        out.append("<p><b>Start:</b> you were the pathfinder, so there is no start to judge.</p>")
    elif b and b["behind"] is not None:
        text = f"<b>Start: {race.start_verdict()}.</b> {b['behind']:.1f} BL behind the PIN. Your {'ten' if b['of'] == 11 else b['of'] - 1} neighbors were {b['near']:.1f}, and you were {ordinal(b['order'])} of {b['of']}."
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
    rows, unsure = [], {e["leg"] for e in race.edges() if e["doubt"] == "gps"}
    for l in race.legs:
        if l["kind"] == "reach":
            continue
        s = l["sailing"]
        parts = [l["start"] if l["leg"] == 1 else None, s and s["speed_bl"], s and s["angle_bl"], l["turns"] and l["turns"]["bl"], l["marks"], l["rest"]]
        dash = '<td class="n soft">\u2013</td>'
        rows.append([f"{l['title']}{'*' if l['borrowed'] else ''}", ordinal(l["place"]), num(l["total"]).replace('class="n', 'class="n big').replace("</td>", "*</td>" if l["leg"] in unsure else "</td>"), num(l["near"])]
                    + [dash if p is None else num(p) for p in parts]
                    + [dash if not l["turns"] else f'<td class="n">{l["turns"]["ours"]}, theirs {l["turns"]["theirs"]:g}</td>'])
    out.append(table(["Leg", "Place", "#Top ten", "#Near you", "#Start", "#Speed", "#Height", "#Turns", "#Marks", "#Rest", "#Tacks or gybes"], rows, "legs"))
    reaches = [signed(l["total"]) for l in race.legs if l["kind"] == "reach" and l["total"] is not None]
    out.append('<p class="soft">+ gained, \u2212 lost. After Near you: the top ten figure split up.'
               + (f" Reaches: {', '.join(reaches)}." if reaches else "")
               + (" * GPS not clear on part of that leg." if unsure & {l["leg"] for l in race.legs if l["kind"] != "reach"} else "")
               + (" * After a leg's name: lengths at the leaders' pace, as we have no start time." if any(l["borrowed"] for l in race.legs) else "") + "</p>")
    for k, v in race.shifts.items():
        if v is not None and abs(v) >= SHOW:
            out.append(f"<p><b>Wind shifts, {race.title[k]}:</b> about {abs(v):.0f} BL* {'in your favor' if v > 0 else 'against you'}, next to the top ten. An estimate, not added to the table.</p>")
    hot = race.hot()
    out.append("<h2>Where you gained and lost, and why</h2>")
    out.append(table(["", "Where", "#Top ten", "#Near you", "Why"], [[f'<td><span class="dot {"g" if r["way"] > 0 else "l"}">{r["n"]}</span></td>', where(race, r), num(r["bl"]), num(r["near"]) if r["near"] is not None else '<td class="n soft">\u2013</td>', escape(r["why"])] for r in hot], "hot"))
    found = race.mistakes()
    out.append("<h2>Mistakes and fixes" + (' <span class="soft guess">* a best guess, or an estimate</span>' if any(m["name"].endswith("*") or m.get("guess") for m in found) else "") + "</h2>")
    out.append(mistake_table(found) if found else "<p>None found.</p>")
    out.append("</section>")
    return "".join(out)


def mistake_table(found):
    """A row for each place a mistake was made, so nothing is added over legs or edges."""
    rows = []
    for m in found:
        tall = f' rowspan="{len(m["places"])}"'
        for n, (at, bl) in enumerate(m["places"]):
            cost = '<td class="n soft">\u2013</td>' if bl is None else num(bl).replace("</td>", "*</td>" if m["guess"] else "</td>")
            middle = [f'<td class="w">{escape(at)}</td>', cost]
            rows.append([f"<td{tall}><b>{m['name']}</b></td>", *middle, f"<td{tall}>{escape(m['fix'])}</td>"] if n == 0 else middle)
    return table(["Mistake", "Where", "#BL", "Fix"], rows, "fix")


def edge_table(race):
    """The other edges that lost or gained, each on its own. Page 1 has the biggest."""
    least = SET["SMALLEST_LOSS"]
    words = lambda e: sailed(e["how"], e["kind"] == "beat").capitalize() if e["how"] else "Too little to compare"
    first = {(h["leg"], h["start_us"]) for h in race.hot()}
    edges = sorted((e for e in race.edges() if round(abs(e["bl"])) >= least and (e["leg"], e["start_us"]) not in first), key=lambda e: -abs(e["bl"]))
    rows = [[f"<b>{escape(e['name'])}</b>{'*' if e['doubt'] == 'gps' else ''}", num(e["bl"]), num(e["near"]) if e["near"] is not None else '<td class="n soft">\u2013</td>', words(e)] for e in edges[:EDGES]]
    if not rows:
        return ""
    note = f" {len(edges) - EDGES} more of {least:g} BL or over are not shown." if len(edges) > EDGES else ""
    return ("<h2>The other edges that gained or lost, after those on the first page</h2>" + table(["Edge", "#Top ten", "#Near you", "Next to the top ten"], rows, "edge")
            + (f'<p class="soft">{"* The GPS is not clear there." if any(e["doubt"] == "gps" for e in edges[:EDGES]) else ""}{note}</p>' if note or any(e["doubt"] == "gps" for e in edges[:EDGES]) else ""))


def leaders_went(race):
    out = []
    out.append("<h2>Trends: where the leaders went, and why</h2>")
    out.append(table(["Leg", "Leaders", "You", "Side that paid*", "Why"],
                     [[l["title"], leader_words(l["side"]), spot_words(l["side"]["ours"]), paid_words(l["side"]), escape(l["side"]["why"])] for l in race.legs if l["side"]], "sides"))
    return "".join(out)


def frame(race, l, boats, marks):
    """Where a leg is drawn from and to, and the top ten's tracks on it as [(top ten overall too, sail, piece)]. None without GPS at both ends."""
    k = l["leg"]
    ends = [(race.at(s, k - 1), race.at(s, k), s) for s in race.leaders]
    ends = [(a, b, s) for a, b, s in ends if a is not None and b is not None]
    b = race.at(race.me, k) or (ends[0][1] if ends else None)
    a = race.at(race.me, k - 1) or (ends[0][0] if ends else None)
    if a is None or b is None:
        return None
    end = middle([marks[m] for m in race.controls[k] if m in marks], b)
    if k == 1:                              # the middle of the leaders' starts, so the beat is not turned by ours
        starts = [p[0] for x, _, s in ends if (p := boats[s].at(x))] or [boats[race.me].at(a)[0]]
        begin = mean(p[0] for p in starts), mean(p[1] for p in starts)
    else:
        begin = middle([marks[m] for m in race.controls[k - 1] if m in marks], a)
    if begin is None or end is None:
        return None
    return begin, end, [(s in race.stars, s, piece) for x, y, s in ends for piece in segments(boats[s], x, y, begin, end)]


def panels(race):
    """One drawing for each beat and run, turned so the next mark is at the top."""
    boats, marks = index.paths_of(race.folder, race.tracks, race.folder / "inputs/course.json")
    hot, out = race.hot(), []
    for l in race.legs:
        if l["kind"] == "reach":
            continue
        k, seen = l["leg"], frame(race, l, boats, marks)
        if seen is None or race.at(race.me, k) is None:
            out.append(f'<figure><figcaption><b>{l["title"]}</b> to {escape(l["mark"])}.</figcaption><p class="soft">No map: the GPS does not show when you passed a mark on this leg.</p></figure>')
            continue
        begin, end, lead = seen
        own = [(p["bl"] or 0, piece) for p in race.pieces if p["leg"] == k for piece in segments(boats[race.me], p["start_us"], p["end_us"], begin, end)]
        spots = []
        for r in hot:
            if r["leg"] == k:
                p = boats[race.me].at((r["start_us"] + r["end_us"]) // 2)
                if p:
                    spots.append((r, across(p[0], begin, end)))
        turns = []
        for p in race.pieces:
            if p["leg"] == k and p["kind"] in ("tack", "gybe") and (at := boats[race.me].at((p["start_us"] + p["end_us"]) // 2)):
                arrow = "\u2192".join(s[0].upper() for s in p["turned"]) if all(p["turned"]) else ""
                turns.append((*across(at[0], begin, end), f"{p['kind'][0].upper()}{len(turns) + 1} {arrow}".strip()))
        found, why = route.fastest(race.d["pieces"]["pieces"], race.d["pieces"]["boat_legs"], k, l["kind"], race.me, race.leaders, boats)
        blue = [("route", [across(p, begin, end) for p in found["way"]])] if found else []
        out.append(draw(l, lead, own, spots, turns, norm(sub(end, begin)), blue, route_said(found, why, l["kind"])))
    return "".join(out)


def across(p, begin, end):
    """Where a spot is on a leg's drawing: metres to the right of the line between the marks, and metres along it."""
    v, line = sub(p, begin), sub(end, begin)
    return (v[0] * line[1] - v[1] * line[0]) / norm(line), dot(v, line) / norm(line)


def route_said(found, why, kind):
    """What the blue line is, under the leg's name."""
    if not found:
        return f"No blue line: {why}"
    n = found["turns"]
    return f"Estimated fastest route from your spot*: {n or 'no'} {'tack' if kind == 'beat' else 'gybe'}{'' if n == 1 else 's'}"


def draw(l, lead, own, spots, turns, length, blue, said):
    W, H, pad = 330, 218, 12
    xs = [p[0] for *_, piece in [*lead, *own, *blue] for p in piece] or [0]
    ys = [p[1] for *_, piece in [*lead, *own, *blue] for p in piece] + [0, length]
    span = max(max(abs(min(xs)), abs(max(xs))) * 2 / (W - 2 * pad), (max(ys) - min(ys)) / (H - 2 * pad))
    X, Y = lambda x: W / 2 + x / span, lambda y: H - pad - (y - min(ys)) / span
    line = lambda piece: " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in piece)
    g = [f'<line x1="{W / 2}" y1="{Y(0):.1f}" x2="{W / 2}" y2="{Y(length):.1f}" class="mid"/>']
    g += [f'<polyline points="{line(p)}" class="lead"/>' for *_, p in lead]
    g += [f'<polyline points="{line(p)}" class="halo"/>' for _, p in own]
    g += [f'<polyline points="{line(p)}" class="us {"gain" if v >= SHOW else "loss" if v <= -SHOW else "even"}" style="stroke-width:{min(8, 2.6 + abs(v) * .3):.1f}"/>' for v, p in own]
    g += [f'<polyline points="{line(p)}" class="best"/>' for _, p in blue]
    g += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.3" class="turn"/>' for x, y, _ in turns]
    g.append(f'<circle cx="{W / 2}" cy="{Y(length):.1f}" r="5" class="mark"/>')
    for r, (x, y) in spots:
        px, py = X(x), Y(y)
        right = px < W - 78
        g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" class="{"gdot" if r["way"] > 0 else "ldot"}"/><text x="{px:.1f}" y="{py + 3.6:.1f}" class="dn">{r["n"]}</text>'
                 f'<text x="{px + (13 if right else -13):.1f}" y="{py + 4:.1f}" class="lab" text-anchor="{"start" if right else "end"}">{signed(r["bl"])} BL</text>')
    taken = [(X(x), Y(y)) for _, (x, y) in spots]
    for n, (x, y, name) in enumerate(turns):               # a turn is named only where there is room to read it
        px, py = X(x), Y(y)
        if all(abs(px - a) > 62 or abs(py - b) > 13 for a, b in taken) and all(abs(px - X(q[0])) > 34 or abs(py - Y(q[1])) > 9 for i, q in enumerate(turns) if i != n):
            taken.append((px, py))
            right = px < W / 2
            g.append(f'<text x="{px + (-5 if right else 5):.1f}" y="{py + 3:.1f}" class="tn" text-anchor="{"end" if right else "start"}">{name}</text>')
    g.append(f'<line x1="{pad}" x2="{pad + 100 * BL / span:.1f}" y1="{H - 5}" y2="{H - 5}" class="bar"/><text x="{pad + 100 * BL / span + 5:.1f}" y="{H - 2}" class="tiny">100 BL</text>')
    s = l["side"]
    text = "Side that paid not known" if not s or not s["judged"] else f"Side that paid: {s['paid']}" if s["paid"] else "No side clearly paid"
    return (f'<figure><figcaption><b>{l["title"]}</b> to {escape(l["mark"])}. {signed(l["total"])} BL. {text}.{"" if own else " No track for you: no start time."}'
            f'<br><span class="bt">{said}</span></figcaption>'
            f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(l["title"])}: our track over the leaders\' tracks">{"".join(g)}</svg></figure>')


NOT_MEASURED = (("two gate marks", "the GPS is not sure which gate mark"), ("before the mark", "you turned too close before it"), ("after the mark", "you turned too close after it"), ("already past", "no clean way in or out"), ("GPS", "GPS missing"))


def rounded(race):
    """How we rounded each mark against how the top ten rounded the same mark."""
    rows, blank = [], '<td class="n soft">\u2013</td>'
    cost = lambda v: blank if v is None else f'<td class="n">{v:.1f}</td>'
    for r in race.roundings():
        if r["ours"] is None:
            said = "Not measured: " + next((words for key, words in NOT_MEASURED if key in (r["why"] or "")), "the GPS is not clear")
        elif r["better"] is None:
            said = "Too few of the top ten measured"
        else:
            said = "Even" if r["even"] else f"You were {abs(r['better']):.1f} BL {'better' if r['better'] > 0 else 'worse'}"
        rows.append([f"<b>{r['leg']}</b>, {escape(r['mark'])}", cost(r["ours"]), cost(r["theirs"]), said])
    return ("<h2>Mark roundings: how you rounded against how the top ten rounded</h2>" + table(["At the end of", "#You", "#Top ten", "You against them"], rows, "round")) if rows else ""


def top_of_beat(race, leg):
    """How we came into the top mark: from which side, with how many tacks to go, and the places won or lost."""
    rows = {r["sail"]: r for r in race.d["topcone"]["approaches"] if r["leg"] == leg["leg"] and r["radius_m"] == SET["TOP_OF_CONE"] and r["status"] == "measured"}
    ours = rows.get(race.me)
    if not ours:
        return None
    places, tacks = ours["places_gained"], ours["tacks"]
    moved = f"{'up' if places > 0 else 'down'} {abs(places)} place{'s' if abs(places) > 1 else ''}" if places else "no places changed"
    return f"{leg['title']} from the {ours['side']}, {tacks} tack{'' if tacks == 1 else 's'} to go, {moved}."


def also(race):
    """What the rest of the debrief adds. Anything the tables above already say, or that has no answer, is left out."""
    targets = next((r["answer"] for r in race.d["debrief"]["rows"] if r["id"] == "P1"), "")
    top = [t for l in race.legs if l["kind"] == "beat" and (t := top_of_beat(race, l))]
    rows = (("Top of the beat", " ".join(top)), ("Gate", gate_said(race)), ("Leaders' targets", targets_said(targets)))
    top, *rest = [f"<b>{a}:</b> {escape(b)}" for a, b in rows if b] or [""]
    return f'<p class="soft">{" ".join([top, *rest])}</p>'


def gate_said(race):
    """Which gate mark we and the top ten took, looking downwind."""
    took = defaultdict(dict)
    for r in race.d["gatechoice"]["boat_legs"]:
        if r.get("side"):
            took[r["leg"]][r["sail"]] = r["side"]
    out = []
    for leg, sides in sorted(took.items()):
        theirs = [sides[s] for s in race.leaders if s in sides]
        if race.me in sides and len(theirs) >= PEERS:
            out.append(f"you {sides[race.me]}, top ten {theirs.count('left')} left, {theirs.count('right')} right.")
    return " ".join(out)


def targets_said(text):
    """The leading boats' own angles and speeds in this race."""
    found = re.search(r"This race alone: ([^.]*(?:\.\d[^.]*)*)\.", text)
    return found[1][:1].upper() + found[1][1:] + "." if found else ""


def map_page(race):
    return (f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: hotspots</h1><p class="soft"><span class="gt">Green</span> is where you gained, <span class="lt">red</span> where you lost. '
            "<span class=bt>Blue</span> is the fastest route we can estimate* from where and when you began. It follows the top ten, less so the further behind you were. Grey is the top ten. T is a tack, G a gybe. The next mark is at the top.</p>"
            f'<div class="maps">{panels(race)}</div>{edge_table(race)}{leaders_went(race)}</section>')


SHORT = {"E1": "your start", "E2": "bad air off the start", "E3": "an early first tack", "E4": "sailing the headers", "E5": "too many tacks", "E6": "the corners", "E7": "your height upwind",
         "E8": "overstanding", "E9": "extra tacks near the mark", "E10": "wide or slow roundings", "E11": "the gate you took", "E12": "your depth downwind", "E13": "too many gybes",
         "E14": "your side of the course", "E15": "slow tacks and gybes"}


WRONG = ("Yes", "Maybe", "You tacked early")
SURE = ("High", "Medium", "Low")


def join(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def why_low(id, answer, how):
    """Why an answer is only Low, in a line or two: which of the debrief's own tests for a clear answer it did not pass."""
    number = lambda pattern, text: float(found[1]) if (found := re.search(pattern, text)) else None
    if id == "E1":
        behind, limit = number(r"crossed ([\d.]+) BL behind", answer), number(r"Late is ([\d.]+) BL", how)
        if behind is not None and limit is not None and abs(behind - limit) < 1:
            return f"Late starts at {limit:g} BL. You were {behind:g}, and GPS is only good to about 1 BL."
    if id == "E6":
        return "On one beat no side clearly paid." if "neither side" in answer else "One beat is too close to our limit for a corner to call."
    if id == "E10":
        near, limits = [], dict(zip(("in", "out"), (number(r"over ([\d.]+) BL in", how), number(r"or ([\d.]+) BL out", how))))
        for way, ours, theirs in re.findall(r"[Ww]ide (in|out), ([\d.]+) BL, top ten ([\d.]+) BL", answer):
            if limits[way] is not None and abs(float(ours) - max(limits[way], float(theirs))) < 1:
                near.append(f"wide {way} by {float(ours) - max(limits[way], float(theirs)):.1f} BL")
        said = [f"Too close to call: {join(list(dict.fromkeys(near)))}, and GPS is only good to about 1 BL."] if near else []
        said += ["We don't know how exact speed out of a mark is."] if re.search("slow out", answer, re.I) else []
        return " ".join(said) or "Another width at these marks is within 1 BL of the limit, which is all GPS is good for."
    if id == "E11":
        return ("The wind says the other mark was better, but it is only an estimate, and " +
                ("too few boats split there to check." if "too few" in answer else "the boats that split there don't show it."))
    if id == "E14":
        return "On the other run neither side clearly paid, and that marks the whole answer down."
    if id == "E15":
        tack, gybe = number(r"One tack is good to about ([\d.]+) BL", how), number(r"one gybe to ([\d.]+)", how)
        if tack is not None and gybe is not None:
            return f"One of them is only just over the line for slow. One tack is measured to about {tack:g} BL, one gybe to {gybe:g}."
    return "Too close to the limit to call, or too few boats measured."


def verdict(answer):
    """The answer's first words in red where something went wrong and green where it didn't."""
    first = re.match(r"(Yes|Maybe|You tacked early|No|About the same|Not enough extra to count)(?![a-z])", answer)
    return answer if not first else f'<span class="{"lt" if first[1] in WRONG else "gt"}">{first[1]}</span>{answer[first.end():]}'


def writeup_page(race):
    """The debrief's own questions: everything we did wrong first, then what was fine, with how sure we are and why when it is Low."""
    held = race.held()
    how = {id: q["how_we_know"] for id, q in race.against_top_ten().result.items()}
    said = [(id, q, plain(race, a), sure) for id, q, a, sure in race.questions()]
    wrong = sorted((r for r in said if r[2].startswith(WRONG)), key=lambda r: SURE.index(r[3]) if r[3] in SURE else len(SURE))
    fine = [r for r in said if r[2].startswith(("No:", "No,", "No.", "No ", "About the same", "Not enough extra"))]
    unknown = [SHORT[r[0]] for r in said if r not in wrong and r not in fine]
    low = lambda why: f'<br><span class="soft">Why low: {escape(why)}</span>'

    def rows(some, good):
        """One row an answer. An answer judged edge by edge or leg by leg has one row for each, with its own How sure."""
        out = []
        for id, q, a, sure in some:
            lines = [l for l in (held[id].lines if id in held else ()) if l.wrong != good]
            if not lines:
                out.append([f"<b>{escape(q)}</b>", verdict(escape(a)) + (low(why_low(id, a, how[id])) if sure == "Low" else ""), sure])
            for n, l in enumerate(lines):
                same = n + 1 < len(lines) and lines[n + 1].why == l.why           # a reason that covers several in a row is said once
                cells = [escape(l.text) + (low(l.why[:1].upper() + l.why[1:] + ".") if l.sure == "Low" and not same else ""), l.sure]
                out.append([f'<td class="q" rowspan="{len(lines)}"><b>{escape(q)}</b></td>', *cells] if n == 0 else [f'<td class="more">{cells[0]}</td>', cells[1]])
        return out
    head = ["Question", "Answer, against the race's top ten", "How sure"]
    out = [f'<section class="page"><h1>{escape(race.me)}, {escape(race.name)}: what went wrong, and what didn\'t</h1>',
           '<h2 class="lt">What you did wrong</h2>', table(head, rows(wrong, False), "write bad") if wrong else "<p>Nothing the GPS can see.</p>"]
    good = lambda r: r[0] in held and any(not l.wrong for l in held[r[0]].lines)
    if right := [r for r in said if good(r) or r in fine and r[3] != "Low"]:
        out += ['<h2 class="gt">What you did right</h2>', table(head, rows(right, True), "write fine")]
    ends = [('<span class="gt">No sign of a problem</span>, but Low', [SHORT[r[0]] for r in fine if r[3] == "Low" and not good(r)]), ("The GPS can\'t tell", unknown)]
    out.append('<p class="soft">' + " ".join(f"<b>{a}:</b> {escape(', '.join(b))}." for a, b in ends if b) + "</p>")
    return "".join(out) + rounded(race) + also(race) + "</section>"


def extra_or_same(text):
    """"About the same" only where we turned as often as they did. With a few extra, but fewer than the limit, it says so."""
    more = {leg for leg, a, b in re.findall(r"((?:Beat|Run) \d): (\d+) (?:tack|gybe)s?, top ten (\d+(?:\.\d)?)", text) if float(a) - float(b) >= 1}
    if more and text.startswith("About the same."):
        return text.replace("About the same.", "Not enough extra to count.", 1)
    return re.sub(r"about the same on ([^.;]*)", lambda m: ("not enough extra to count on " if any(leg in m[1] for leg in more) else "about the same on ") + m[1], text)


def plain(race, text):
    """A debrief answer in fewer words: legs by name, "you" for us, no percentages of a leg and no repeated group name."""
    text = re.sub(r"(,| from)? ?\d+% in, \d+ m to the mark", "", text)
    text = re.sub(r" \(race top \d+\)| against the race top \d+", "", text)
    text = re.sub(r"\(race top \d+, ", "(", text).replace("than the race top 10", "than the top ten")
    text = re.sub(r"\b([Ll])eg (\d+)", lambda m: race.title.get(int(m[2]), m[0]), text)
    text = re.sub(r"\b(Gate \d[PS])\b", lambda m: race.marks_said([m[1]]), text)
    for ours, yours in (("we were", "you were"), ("We", "You"), ("we", "you"), ("Our", "Your"), ("our", "your"), ("us", "you"), ("Theirs", "Top ten"), ("theirs", "top ten")):
        text = re.sub(rf"\b{ours}\b", yours, text)
    return extra_or_same(text.strip())


def finish_words(races):
    """Where the finishing places come from, and the races that had one run."""
    official = [r.name for r in races if any(m.get("race_rank") for m in r.data["cohorts"]["results"])]
    text = "Finish is by GPS" + (f", except {' and '.join(official)}." if official else ".")
    if len(official) == len(races):
        text = "Finish is the published place."
    one = [r.name for r in races if sum(l["kind"] == "run" for l in r.legs) == 1]
    return text + (f" {' and '.join(one)} had one run." if one else "")


def event(races):
    boat = escape(races[0].me)
    laps = max([2, *(int(l["title"].split()[-1]) for r in races for l in r.legs if l["kind"] != "reach")])
    seen = {l["title"] for r in races for l in r.legs}
    slots = [(kind, n) for n in range(1, laps + 1) for kind in ("beat", "run") if n < 3 or f"{kind.capitalize()} {n}" in seen]
    rows = []
    for r in races:
        main = [l for l in r.legs if l["kind"] != "reach"]
        b = r.begin()
        start = "Pathfinder" if r.pathfinder else "n/a" if not b or b["behind"] is None else f"{b['behind']:.1f}, {r.start_verdict()}"
        cells = {(l["kind"], int(l["title"].split()[-1])): l for l in main}
        legs = [num(cells[x]["total"]) if x in cells else '<td class="n soft">\u2013</td>' for x in slots]
        reach = [l["total"] for l in r.legs if l["kind"] == "reach" and l["total"] is not None]
        reach = fsum(reach) if reach else None
        rows.append([escape(r.name), escape(finished(r)), start, *legs, num(reach), num(None if r.behind[1] is None else -r.behind[1]).replace('class="n', 'class="n big'), num(None if r.behind[TOP] is None else -r.behind[TOP])])
    every = sorted(((e["bl"], r.name, e) for r in races for e in r.edges()), key=lambda x: x[0])
    lead = f"Your worst edge was {every[0][1]}, {escape(every[0][2]['name'])}: {-every[0][0]:.0f} BL lost." if every and every[0][0] <= -SHOW else "No edge we could measure cost you lengths."
    line = lambda x: [escape(f"{x[1]}, {x[2]['name']}") + ("*" if x[2]["doubt"] == "gps" else ""), num(x[0]), sailed(x[2]["how"], x[2]["kind"] == "beat").capitalize() if x[2]["how"] else "Too little to compare"]
    return (f'<section class="page"><h1>{boat}: {len(races)} races in boat lengths</h1><p class="lead">{lead}</p>'
            "<h2>Every race</h2>" + table(["Race", "Finish", "Start, BL behind PIN", *(f"#{kind.capitalize()} {n}" for kind, n in slots), "#Reaches", "#To the winner", f"#To {ordinal(TOP)}"], rows, "event")
            + '<p class="soft">Legs are against each race\'s top ten. Beat 1 includes the start. ' + escape(finish_words(races)) + ' Each leg is at that leg\'s own speed, so the legs don\'t add up to the gap at the finish.</p>'
            + "<h2>Your worst edges, and your best</h2>" + table(["Edge", "#Top ten", "Next to the top ten"], [line(x) for x in every[:8] if x[0] < 0], "edge")
            + table(["Edge", "#Top ten", "Next to the top ten"], [line(x) for x in every[::-1][:5] if x[0] > 0], "edge")
            + '<p class="soft">Boats ahead tend to pull away, so a loss to the top ten is not all yours.' + (" * The GPS is not clear there." if any(x[2]["doubt"] == "gps" for x in every[:8] + every[-5:]) else "") + "</p>" + repeats(races)
            + '</section><section class="page"><h1>Your questions, and how to read this</h1>' + asked(races) + conventions() + '</section>')


def asked(races):
    """The questions saved in config/questions.conf, answered from every race in the report."""
    rows, out = [r for race in races for r in questions.rows_of(race.d["pieces"])], []
    for words, picked, split in questions.saved():
        found = questions.answer(rows, races[0].me, picked, split)
        them = "the boats near you" if picked.get("against") == "near" else "the top ten"
        out += [[f"<b>{escape(words)}</b> <span class=soft>{them}</span>" if i == 0 else "", f"{v.capitalize()}{'*' if doubt else ''}", num(bl), f"Lost in {lost} of {n} races"]
                for i, (v, bl, n, lost, _, doubt) in enumerate(found)]
    return "<h2>Your saved questions</h2>" + table(["Question", "", "#BL", ""], out, "asked") + (
        '<p class="soft">* Includes a piece the GPS is not clear about. The start is not in these figures. Change these questions in config/questions.conf, or use the lists on the questions page.</p>') if out else ""


def conventions():
    """How to read it, with today's limits taken from config/coach.conf."""
    say = lambda n: f"{SET[n]:g}"
    rows = [("BL", f"One boat length, {BL:g} m. Gains are +, losses \u2212."),
            ("Top ten, near you", f"The race's first {TOP} boats, or the {NEAR} that began that leg closest to you. At least {PEERS} are needed."),
            ("Height, Rest", "Height is sailing higher, lower or deeper than the top ten. Rest is side, wind, lanes and what we could not measure."),
            ("An edge", "The stretch between two turns, or between a turn and a mark. Each is judged on its own."),
            ("Left and right", "The way you are looking: upwind on a beat, downwind on a run. The right gate mark is the right-hand turn."),
            ("Side that paid", "What each 100 BL further that way was worth. The reason given is why the leaders went there."),
            ("Why a side paid", "Pressure: boats were that much faster for each 100 BL further to that side, on both tacks in the same minute. GPS speed has the current in it too. "
             "Angle: a wind shift, or a course with one long tack. Current: the tide model, on beats only. Only reasons that point the same way are given."),
            ("The blue line", "An estimate, from how fast boats were going at each place and minute, from where and when you began. Nothing is judged by it."),
            ("A mistake is", f"A start {say('LATE_START')} BL or more behind the PIN. {say('OVERSTOOD')} BL lost by overstanding. {say('SMALLEST_LOSS')} BL lost by being too high, too low, too deep or on the wrong side."),
            ("Mark roundings", "BL each rounding cost, on its own. Nothing lost earlier in the race is in it. Even means the GPS can't tell you apart."),
            ("Too many turns", "Extra tacks and gybes are priced on their own. The Turns column also counts how well you did each one, so it can be better."),
            ("A turn", "Named in order on each leg. "),
            ("*", "A best guess, or an estimate. Estimates of the wind and the side are never added in."),
            ("Speed", "Over the ground, straight from the GPS. If the tide pushed you along, that is in it.")]
    return "<h2>How to read this</h2>" + table(["", ""], [[f"<b>{a}</b>", b] for a, b in rows], "habit")


def repeats(races):
    """Every mistake over the event, then the debrief's four answers on habits."""
    seen = defaultdict(list)
    for r in races:
        for m in r.mistakes():
            seen[m["name"].rstrip("*")].append((m["bl"], f"{r.name}, {m['places'][0][0]}" if m["places"] else r.name, m["name"].endswith("*"), m["guess"]))
    rows, unpriced = [], []
    for name, found in sorted(seen.items(), key=lambda x: (min(b or 0 for b, *_ in x[1]), -len(x[1]), x[0])):
        bl, at, _, guess = min(found, key=lambda f: f[0] or 0)
        star = "*" if any(f[2] for f in found) else ""
        if bl:
            rows.append([f"<b>{name}</b>{star}", f"{len(found)} of {len(races)}", escape(at), num(bl).replace("</td>", "*</td>" if guess else "</td>")])
        else:
            unpriced.append(f"{name.lower()}{star} {len(found)}")
    out = f'</section><section class="page"><h1>{escape(races[0].me)}: your mistakes over the event</h1>' + table(["Mistake", "Races", "The worst one", "#BL"], rows, "often tight")
    if unpriced:
        out += f"<p><b>Not priced, and in how many races:</b> {escape(', '.join(unpriced))}.</p>"
    out += '<p class="soft">Each is its own edge, leg, turn or mark, never added up. * A best guess in at least one race, or an estimate.</p>'
    folder, me = races[0].folder.parent, races[0].me
    try:
        report = debrief.Report({"habits": habits.compare(folder, subject=me)}, me)
    except (OSError, ValueError, KeyError):
        return out
    report.build()
    if not any(r["overall_rank"] for race in races for r in race.data["cohorts"]["results"]):
        return out + "<h2>Habits</h2><p>Not known: races are compared with the overall leaders, and there are no overall standings.</p>"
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
    us = sum(hit(l["side"]["ours"], l["side"]["paid"]) for _, l in told)
    them = sum(l["side"]["count"][l["side"]["paid"]] > l["side"]["boats"] / 2 for _, l in told)
    lead = (f"A side clearly paid on {len(clear)} of {len(rows)} beats and runs. You were on it in {us} of {len(told)}, and most of the top ten in {them}."
            if any(l["side"]["judged"] for r in races for l in r.legs if l["side"]) else
            f"Not known. It takes {LEAST_FLEET} boats with a place in the overall standings.")
    head = f'<section class="flow"><h1>Which side paid, race by race</h1><p class="lead">{lead}</p>'
    return (head + table(["Race", "Leg", "Side that paid*", "Leaders went", "You", "#BL to you", "Why"], rows, "allsides")
            + '<p class="soft">* What each 100 BL further that way was worth. Left and right are as you look at the next mark. '
            "\"BL to you\" is an estimate. A long tack or gybe is why the leaders went that way, not why a side paid.</p></section>")


CSS = """@page{size:Letter;margin:.4in .6in .35in}*{box-sizing:border-box}
:root{--ink:#1c2430;--soft:#566070;--rule:#cfd6df;--gain:#17692f;--loss:#a3211a}
body{font:10.5pt/1.35 "Liberation Sans",Arial,Helvetica,sans-serif;color:var(--ink);background:#fff;margin:0 auto;max-width:7.4in}
h1{font-size:20pt;line-height:1.15;margin:0 0 3pt}h2{font-size:12.5pt;margin:6pt 0 1pt}p{margin:0 0 5pt}.lead{font-size:12pt}.soft{color:var(--soft)}p.soft{font-size:9.5pt}
.page{break-after:page;margin-bottom:28pt}.flow{break-after:page}body>:last-child{break-after:auto}table{border-collapse:collapse;width:100%;margin:2pt 0 4pt}tr{break-inside:avoid}
th,td{text-align:left;padding:3pt 6pt 3pt 0;border-bottom:.6pt solid var(--rule);vertical-align:top}th{font-size:9.5pt;color:var(--soft);border-bottom:1.1pt solid var(--ink)}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.up{color:var(--gain)}.down{color:var(--loss)}.big{font-weight:700}
.hot td:nth-child(1){width:22pt}.hot td:nth-child(2){width:186pt}.hot td:nth-child(3){width:42pt}.hot td:nth-child(4){width:46pt;padding-right:12pt}.allsides td{padding-top:1pt!important;padding-bottom:1pt!important;font-size:9pt}.allsides td:nth-child(7){width:205pt}.sides td:nth-child(1){width:44pt}.sides td:nth-child(2){width:78pt}.sides td:nth-child(3){width:74pt}.sides td:nth-child(4){width:84pt}
.allsides{font-size:9pt;line-height:1.2}.allsides td{padding-top:1.35pt;padding-bottom:1.35pt}.allsides td:nth-child(1){width:26pt}.allsides td:nth-child(2){width:40pt}.allsides td:nth-child(3){width:82pt}.allsides td:nth-child(4){width:80pt}.allsides td:nth-child(5){width:68pt}.allsides td:nth-child(6){width:52pt;padding-right:12pt}
.sail td:nth-child(3),.sail th:nth-child(3){padding-right:18pt}.sail td:nth-child(1){width:46pt}
.fix,.hot,.sides,.sail,.legs,.often,.habit,.event{font-size:9.5pt}.legs td,.hot td,.fix td,.sides td,.sail td,.often td,.event td,.habit td{padding-top:2pt;padding-bottom:2pt}.fix{font-size:9pt;line-height:1.2}.fix td{padding-top:.8pt;padding-bottom:.8pt}.fix td:nth-child(1):not(.w){width:104pt}.fix td.w{width:102pt}.fix td.n{width:28pt;padding-right:12pt}
.round td:nth-child(3){padding-right:18pt}.guess{font-size:9.5pt;font-weight:400}.write{font-size:9.5pt}.write td{padding-top:1pt;padding-bottom:1pt;line-height:1.2}.fine thead{display:none}.bad td:first-child:not(.more){border-left:3pt solid var(--loss);padding-left:5pt;color:var(--loss)}.fine td:first-child:not(.more){border-left:3pt solid var(--gain);padding-left:5pt;color:var(--gain)}.write td:nth-child(1):not(.more){width:142pt}.write td:nth-child(3){width:50pt}.round{font-size:9.5pt}.round td,.sail td,.sides td{padding-top:1.2pt;padding-bottom:1.2pt}.asked td{padding-top:3pt}.asked td:nth-child(3){padding-right:24pt}.asked td:nth-child(1){width:250pt}.often td,.habit td,.event td{padding-top:1.3pt!important;padding-bottom:1.3pt!important}.two{display:grid;grid-template-columns:1fr 1fr;gap:0 24pt;align-items:start}.habit thead{display:none}.habit td:nth-child(1){width:130pt}
.hot td{padding-top:1.5pt!important;padding-bottom:1.5pt!important}.event td,.habit td{padding-top:1.4pt!important;padding-bottom:1.4pt!important}.tight td{padding-top:1pt;padding-bottom:1pt}.edge{font-size:9.5pt}.edge td{padding-top:1.2pt;padding-bottom:1.2pt}.edge td:nth-child(1){width:228pt}.edge td.n{width:52pt;padding-right:14pt}
.dot{display:inline-block;width:14pt;height:14pt;border-radius:50%;color:#fff;font-size:9pt;font-weight:700;text-align:center;line-height:14pt}.dot.g{background:var(--gain)}.dot.l{background:var(--loss)}
.gt{color:var(--gain);font-weight:700}.lt{color:var(--loss);font-weight:700}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:4pt 12pt}figure{margin:0;break-inside:avoid}figcaption{font-size:9.5pt}svg{width:100%;height:auto;border:.6pt solid var(--rule)}
polyline{fill:none;stroke-linejoin:round;stroke-linecap:round}.lead{}polyline.lead{stroke:#d3d8df;stroke-width:1}polyline.best{stroke:#1f6fd6;stroke-width:2.4}.bt{color:#1f6fd6;font-weight:700}.halo{stroke:#fff;stroke-width:9;opacity:.75}.us.even{stroke:#26313f}.us.gain{stroke:#2a9a4a}.us.loss{stroke:#d2433a}
.mid{stroke:#cfd6df;stroke-dasharray:3 4}.turn{fill:#1c2430}.mark{fill:#e8a100;stroke:#1c2430}.gdot{fill:var(--gain);stroke:#fff;stroke-width:1.5}.ldot{fill:var(--loss);stroke:#fff;stroke-width:1.5}
.dn{fill:#fff;font:700 10px Arial;text-anchor:middle}.lab{font:700 11px Arial;fill:#1c2430;stroke:#fff;stroke-width:3px;paint-order:stroke}.tn{font:8.5px Arial;fill:#1c2430;stroke:#fff;stroke-width:2.5px;paint-order:stroke}.tiny{font:9px Arial;fill:#566070}.bar{stroke:#1c2430;stroke-width:1.5}
@media(max-width:640px){body{padding:12px}.maps{grid-template-columns:1fr}table{display:block;overflow-x:auto}}@media print{body{max-width:none}.page,.flow{margin-bottom:0}.page:last-child{break-after:auto}}"""


def check(races):
    """Every place where two pages would disagree about the same race. There should be none."""
    return [f"{r.name}, {c}" for r in races if raced(r) for c in agree.clashes(r, r.questions(), SET["ANGLE"], SET["SMALLEST_LOSS"])]


def render(races):
    body = "".join(summary(r) + map_page(r) + writeup_page(r) if raced(r) else no_race(r) for r in races) + (sides(races) + event(races) if len(races) > 1 else "")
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
    races = [Race(f, t, a.boat) for f, t in zip(a.pairs[::2], a.pairs[1::2])]
    if not any(r.tracked for r in races):
        raise SystemExit(f"No track for {races[0].me} in any race")
    for clash in check(races):
        print(f"DISAGREES {clash}")
    write_private(Path(a.output), render(races))


if __name__ == "__main__":
    main()
