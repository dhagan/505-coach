import json
import random
import tempfile
import unittest
from pathlib import Path

from coach import gatechoice, tacks
from coach.gate import SEC, PathTrack
from coach.maneuvers import SCHEMA as MANEUVERS

# Wind from the north. Boats run south to a gate 60 m wide, so looking downwind the left mark is to the east.
EAST, WEST = (30.0, 0.0), (-30.0, 0.0)
AXIS = 180


class Fixed:
    source_id = "mark"

    def __init__(self, xy):
        self.xy = xy

    def at(self, t):
        return self.xy, [0]

    def covers(self, a, b):
        return b > a

    def knots(self, a, b):
        return []


def boat(points, drop=()):
    """Fixes from (seconds, east, north)."""
    rows = [(round(t * SEC), (x, y), k, True) for k, (t, x, y) in enumerate(points)]
    return PathTrack(rows, [k not in drop for k in range(len(rows) - 1)], "boat")


def round_mark(side, late=0, drop=(), slow=0):
    """Run in, cross the gate at 60 s, round a mark tightly, and beat away on the tack it comes out on."""
    s = 1 if side == "left" else -1
    pts = [(t, 15 * t / 60, 300 - 5 * t) for t in range(0, 61, 3)]
    pts += [(63, s * 25, -8), (66, s * 33, -9), (69, s * 38, -4), (72, s * 40, 4)]
    v = 3 * .5 ** .5
    pts += [(72 + t * (1 + slow), s * (40 + v * t), 4 + v * t) for t in range(3, 301, 3)]
    return boat([(t + late, a, b) for t, a, b in pts], drop)


def event(path, late=0, **more):
    return dict(utc_us=(60 + late) * SEC, status="candidate", basis="line_crossing", **more)


class GateChoiceTest(unittest.TestCase):
    def setUp(self):
        self.cfg = gatechoice.read_config()[0]
        self.marks = Fixed(EAST), Fixed(WEST)

    def test_position_on_the_gate(self):
        along, below, length = gatechoice.on_gate(boat([(0, 20, -5), (3, 20, -6)]), *self.marks, 0)
        self.assertEqual((along, below, length), (10, 5, 60))

    def test_each_mark_is_told_apart(self):
        for side, sign in (("left", -1), ("right", 1)):
            path = round_mark(side)
            r = gatechoice.rounding(path, *self.marks, event(path), self.cfg)
            self.assertEqual((r["status"], r["side"], r["basis"]), ("measured", side, "returned_outside_mark"))
            self.assertGreater(sign * r["turn_deg"], 90)
            self.assertAlmostEqual(r["clearance_m"], 9, delta=1)

    def test_nearest_mark_at_the_line_does_not_decide(self):
        # Crosses 5 m from the left mark, then goes round the right one.
        pts = [(0, 25, 150), (30, 25, 0), (36, 0, -20), (45, -36, -10), (50, -38, 5), (80, -90, 60)]
        r = gatechoice.rounding(boat(pts), *self.marks, dict(utc_us=30 * SEC, basis="line_crossing"), self.cfg)
        self.assertEqual(r["side"], "right")

    def test_unclear_roundings_are_unknown(self):
        cases = {
            "between the marks": [(0, 0, 150), (30, 0, 0), (36, 10, -20), (45, 5, 5), (80, 5, 60)],
            "did not come back": [(0, 0, 150), (30, 0, 0), (200, 0, -400)],
            "do not agree": [(0, 0, 150), (30, 0, 0), (36, 0, -20), (39, -10, -30), (42, -10, -15), (55, 45, -10), (58, 48, 5), (80, 50, 90)]}
        for text, pts in cases.items():
            r = gatechoice.rounding(boat(pts), *self.marks, dict(utc_us=30 * SEC, basis="line_crossing"), self.cfg)
            self.assertEqual((r["status"], r["side"]), ("unknown", None), text)
            self.assertIn(text, r["reason"])
        path = round_mark("left", drop=(22,))
        self.assertIn("GPS is missing", gatechoice.rounding(path, *self.marks, event(path), self.cfg)["reason"])

    def test_further_upwind_mark(self):
        refs = {2: dict(turn_label="gybe", median_speed_mps=6, modes_deg=[140, 220]),
                3: dict(turn_label="tack", median_speed_mps=3, modes_deg=[315, 45])}
        winds = lambda *d: [dict(source=str(k), degrees=x) for k, x in enumerate(d)]
        # Looking downwind (south) the gate runs from east to west. Its west end is 10 m further north.
        got = gatechoice.upwind_mark((-60, 10), winds(0, 2), 2, refs, self.cfg)
        self.assertEqual((got["status"], got["side"]), ("likely", "right"))
        self.assertAlmostEqual(got["estimates"][0]["left_ahead_m"], -10)
        self.assertGreater(got["worth_s"], 5)
        for d in ((0, 8), (9.4,), (0, 20)):                # near level, or the estimates disagree
            self.assertEqual(gatechoice.upwind_mark((-60, 10), winds(*d), 2, refs, self.cfg)["status"], "not_clear")

    def test_matching_uses_time_place_and_gybe_once_each(self):
        row = lambda sail, side, t, x, g="port": dict(sail=sail, side=side, status="measured", approach_us=t * SEC,
                                                      approach_right_m=x, approach_gybe=g)
        pairs, options = gatechoice.match([row("A", "left", 0, 0), row("B", "right", 5, 0), row("C", "right", 20, 0),
                                           row("D", "right", 1, 500), row("E", "right", 1, 0, "starboard"),
                                           row("F", "right", 90, 0)], self.cfg)
        self.assertEqual(pairs, [("A", "B")])
        self.assertEqual([o[1:] for o in options], [("A", "B"), ("A", "C")])

    def test_a_real_difference_is_found_and_noise_is_not(self):
        rng = random.Random(3)
        names = [f"{s}{k}" for k in range(20) for s in "LR"]
        pairs, rank = [(f"L{k}", f"R{k}") for k in range(20)], {n: k for k, n in enumerate(names)}
        noise = {n: 100 + rank[n] + rng.uniform(-3, 3) for n in names}
        self.assertEqual(gatechoice.compare(pairs, noise, rank, self.cfg)["status"], "not_clear")
        slow = {n: v + 6 * (n[0] == "R") for n, v in noise.items()}
        got = gatechoice.compare(pairs, slow, rank, self.cfg)
        self.assertEqual((got["status"], got["better"]), ("clear", "left"))
        self.assertAlmostEqual(got["right_minus_left_s"], 6, delta=2)
        self.assertEqual(gatechoice.compare(pairs[:5], slow, rank, self.cfg)["status"], "unknown")

    def test_verdict_needs_every_wind_estimate(self):
        t = lambda status, better=None: dict(level_m=100, status=status, better=better, reason="x")
        self.assertEqual(gatechoice.verdict([t("clear", "left"), t("clear", "left")], self.cfg)["better"], "left")
        self.assertEqual(gatechoice.verdict([t("clear", "left"), t("not_clear")], self.cfg)["status"], "not_clear")
        self.assertEqual(gatechoice.verdict([t("clear", "left"), t("clear", "right")], self.cfg)["status"], "not_clear")
        self.assertEqual(gatechoice.verdict([t("unknown")], self.cfg)["status"], "unknown")

    def fleet(self, ends=("East", "West"), pairs=12, slow=.1):
        nodes = [dict(id=f"R1/course/{k}", type="control_point", index=k, name=n, marks=m) for k, (n, m) in enumerate(
            [("Start", ["S"]), ("Gate", list(ends)), ("Top", ["Top"])])]
        paths = {}
        for k in range(2 * pairs):
            side, late = ("left", "right")[k % 2], 40 * (k // 2)
            sail, key = f"USA {k + 1}", f"R1/USA-{k + 1}"
            paths[sail] = path = round_mark(side, late, slow=slow if side == "right" else 0)
            nodes.append(dict(id=key, type="boat", sail=sail, source_id=sail))
            times = late * SEC, (60 + late) * SEC, path.times[-1]
            nodes += [dict(event(path), id=f"{key}/event/{n}", type="boundary_event", utc_us=t) for n, t in enumerate(times)]
            nodes += [dict(id=f"{key}/leg/{n}", type="leg", leg=n, status="candidate") for n in (1, 2)]
        refs = [dict(leg=1, turn_label="gybe", axis_deg=AXIS, modes_deg=[135, 225], median_speed_mps=6, label_reason=None),
                dict(leg=2, turn_label="tack", axis_deg=0, modes_deg=[315, 45], median_speed_mps=3, label_reason=None)]
        group = [dict(tracker_sail=s) for s in paths]
        rank = {s: k for k, s in enumerate(paths, 1)}
        cohorts = dict(race=group, overall=group[:4], results=[dict(tracker_sail=s, overall_rank=r) for s, r in rank.items()])
        marks = {"East": self.marks[0], "West": self.marks[1], "Top": Fixed((0, 900)), "Close": Fixed((25.0, 0.0))}
        return (dict(race="Race 1", nodes=nodes), dict(schema_version=MANEUVERS, leg_references=refs, maneuvers=[]), cohorts,
                paths, marks, tacks.read_config()[0])

    def test_whole_fleet(self):
        for ends in (("East", "West"), ("West", "East")):          # the order in the course file must not matter
            result = gatechoice.analyse(*self.fleet(ends), self.cfg)
            g = result["gates"][0]
            self.assertEqual([(m["name"], m["looking_downwind"], m["looking_upwind"]) for m in g["marks"]],
                             [("East", "left", "right"), ("West", "right", "left")])
            self.assertEqual((g["rounded"], g["unknown"], len(g["pairs"])), ({"left": 12, "right": 12}, [], 12))
            self.assertEqual(g["upwind"]["status"], "not_clear")   # a square gate
            self.assertEqual((g["outcome"]["status"], g["outcome"]["better"]), ("clear", "left"))
            me = next(r for r in result["boat_legs"] if r["sail"] == "USA 1")
            self.assertEqual((me["mark"], me["tack_after"], me["tacked_in_rounding"], me["matched"]),
                             ("East", "port", False, ["USA 2"]))
        self.assertEqual(json.dumps(result), json.dumps(gatechoice.analyse(*self.fleet(("West", "East")), self.cfg)))

    def test_no_choice_or_no_answer(self):
        g = gatechoice.analyse(*self.fleet(("East",)), self.cfg)["gates"][0]
        self.assertEqual((g["status"], g["marks"]), ("no_choice", None))
        g = gatechoice.analyse(*self.fleet(("East", "Close")), self.cfg)["gates"][0]
        self.assertEqual(g["status"], "unknown")
        self.assertIn("too close together", g["reason"])

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"levels_m": [100, 50]}, {"primary_level_m": 70}, {"wind_error_deg": 0}, {"permutations": 1.5},
                           {"clear_probability": 2}, {"match_time_s": True}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    gatechoice.read_config(p)


if __name__ == "__main__":
    unittest.main()
