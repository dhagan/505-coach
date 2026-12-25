import json
import tempfile
import unittest
from pathlib import Path

from coach import roundings
from coach.gate import SEC
from test_laylines import Mark as Top
from test_laylines import fleet, overstander
from test_maneuvers import track

NORTH, SOUTH, EAST = (0, 1), (0, -1), (1, 0)


class Fixed:
    def __init__(self, x, y):
        self.spot = x, y

    def at(self, t):
        return self.spot, [0]


class RoundingsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = roundings.read_config()[0]

    def cost(self, steps, mark, at_s, turn_s, end_s, busy=(), ways=(NORTH, SOUTH), drop=()):
        path = track(steps, drop=drop)
        return roundings.cost(path, tuple(t * SEC for t in turn_s), [(at_s * SEC, mark)], (0, end_s * SEC), busy, ways,
                              (0, 0), self.cfg)

    def test_turn_on_the_spot_costs_nothing_whatever_the_speeds(self):
        r = self.cost([(0, 3, 90), (180, 6, 90)], (0, 270), 90, (90, 90), 180)
        self.assertEqual(r["status"], "measured")
        for k in ("lost_s", "lost_m", "lost_in_s", "lost_out_s"):
            self.assertAlmostEqual(r[k], 0, places=6)

    def test_known_stop_costs_what_it_should(self):
        r = self.cost([(0, 3, 90), (0, .000001, 12), (180, 6, 90)], (0, 270), 90, (90, 102), 192)
        self.assertAlmostEqual(r["lost_out_s"], 12, places=3)
        self.assertAlmostEqual(r["lost_in_s"], 0, places=3)
        self.assertAlmostEqual(r["lost_m"], 72, places=2)

    def test_sailing_past_the_mark_and_a_reach_out(self):
        # 30 m beyond the mark and back: 10 s at 3 m/s, then 5 s at 6 m/s.
        r = self.cost([(0, 3, 90), (180, 6, 90)], (0, 240), 81, (90, 90), 180)
        self.assertAlmostEqual(r["lost_s"], 9 - 0 + 5 + (81 - 80), places=6)
        reach = self.cost([(0, 3, 90), (90, 5, 90)], (0, 270), 90, (90, 90), 180, ways=(NORTH, EAST))
        self.assertAlmostEqual(reach["lost_s"], 0, places=6)

    def test_time_between_two_marks_rounded_together(self):
        path = track([(0, 3, 90), (90, 5, 18), (180, 6, 90)])
        r = roundings.cost(path, (90 * SEC, 108 * SEC), [(90 * SEC, (0, 270)), (108 * SEC, (90, 270))], (0, 198 * SEC), (),
                           (NORTH, SOUTH), (15, 6), self.cfg)
        self.assertAlmostEqual(r["lost_between_s"], 3, places=6)
        self.assertAlmostEqual(r["lost_m"], 18, places=5)

    def test_unknown_when_the_benchmark_is_not_there(self):
        steps, mark = [(0, 3, 90), (180, 6, 90)], (0, 270)
        for change in (dict(busy=[(50 * SEC, 70 * SEC)]), dict(busy=[(110 * SEC, 130 * SEC)]), dict(end_s=115),
                       dict(drop=(20,)), dict(mark=(0, 200)), dict(ways=(SOUTH, NORTH))):
            r = self.cost(**{**dict(steps=steps, mark=mark, at_s=90, turn_s=(90, 90), end_s=180), **change})
            self.assertEqual((r["status"], r["lost_s"]), ("unknown", None))
            self.assertTrue(r["reason"])

    def test_width_is_measured_level_with_the_mark(self):
        # Down past the mark 20 m to one side, then back up 6 m from it.
        path = track([(180, 5, 60), (90, 7, 2 * 3), (0, 3, 100)], start=(-20, 200))
        limits = 0, 160 * SEC
        into = roundings.level(path, Fixed(0, 0), SOUTH, 45 * SEC, limits, self.cfg)
        out = roundings.level(path, Fixed(28, 0), NORTH, 60 * SEC, limits, self.cfg)
        self.assertAlmostEqual(into[1], 20, places=6)
        self.assertEqual(into[0], 40 * SEC)
        self.assertAlmostEqual(out[1], 6, places=6)
        self.assertIsNone(roundings.level(path, Fixed(500, 0), SOUTH, 45 * SEC, limits, self.cfg))

    def test_straight_sailing_has_no_noise(self):
        found = roundings.noise(track([(45, 3, 600)]), (0, 600 * SEC), [(200 * SEC, 220 * SEC)], NORTH, self.cfg)
        self.assertGreater(len(found), 5)
        self.assertLess(max(map(abs, found)), 1e-6)

    def test_whole_fleet_and_no_overlap_with_the_cost_of_turns(self):
        from coach import turncost
        graph, found, cohorts, paths, marks, tacks_cfg = fleet(overstander(0))
        for n in graph["nodes"]:
            if n["type"] == "boundary_event":
                n["nearest_mark"] = None
        inputs = graph, found, cohorts, paths, marks, tacks_cfg
        result = roundings.analyse(*inputs, self.cfg)
        self.assertIsInstance(marks["Top"], Top)
        self.assertEqual(len(result["roundings"]), sum(m["type"] == "mark_rounding" for m in found["maneuvers"]))
        measured = [r for r in result["roundings"] if r["status"] == "measured"]
        self.assertTrue(measured)
        turns = turncost.analyse(*inputs, turncost.read_config()[0])["turns"]
        self.assertFalse({t["id"] for t in turns} & {r["id"] for r in result["roundings"]})
        for r in measured:
            self.assertAlmostEqual(r["lost_s"], r["lost_in_s"] + r["lost_out_s"], places=6)
            for t in turns:
                if t["sail"] == r["sail"] and t["window_us"]:
                    self.assertTrue(t["window_us"][1] <= r["window_us"][0] or t["window_us"][0] >= r["window_us"][1])
        self.assertEqual(sorted(r["place"] for r in measured)[0], 1)
        self.assertEqual(json.dumps(result), json.dumps(roundings.analyse(*inputs, self.cfg)))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"before_turn_s": 0}, {"benchmark_s": True}, {"minimum_benchmark_s": 99}, {"minimum_group": 1.5},
                           {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    roundings.read_config(p)


if __name__ == "__main__":
    unittest.main()
