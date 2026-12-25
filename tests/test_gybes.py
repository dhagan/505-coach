import json
import tempfile
import unittest
from pathlib import Path

from coach import gybes, tacks
from coach.gate import SEC
from test_laylines import MARK, fleet, overstander
from test_maneuvers import track


class Finish:
    """The runs of the made-up fleet end up due south of the windward mark."""
    def at(self, t):
        return (0.0, MARK[1] - 600 * 6 * .5 ** .5), [0]


class GybesTest(unittest.TestCase):
    def setUp(self):
        self.cfg = gybes.read_config()[0]

    def test_longer_gybe(self):
        # Wind from the north, running south. Heading south-east is on port gybe: the wind is over the port quarter.
        self.assertEqual(tacks.side_of(-45, "gybe"), "port")
        plan = gybes.long_gybe((0, 0), (300, -1000), 180, [135, 225], self.cfg)
        self.assertEqual(plan["side"], "port")
        self.assertAlmostEqual(plan["need_m"]["port"], 1300 * .5 ** .5)
        self.assertEqual(gybes.long_gybe((0, 0), (-300, -1000), 180, [135, 225], self.cfg)["side"], "starboard")
        self.assertIsNone(gybes.long_gybe((0, 0), (0, -1000), 180, [135, 225], self.cfg)["side"])

    def test_place_and_time_of_a_gybe(self):
        path = track([(225, 6, 90), (135, 6, 90)])
        hold = lambda side, a, b: [(a * SEC, b * SEC, side, 0, 0)]
        turn = dict(id="m1", phases=dict(execution=dict(start_us=87 * SEC, end_us=93 * SEC)))
        holds = [hold("starboard", 0, 87), hold("port", 93, 180)]
        g, = gybes.gybes(path, holds, [turn], (0, 0), (0, -180 * 6 * .5 ** .5), self.cfg)
        self.assertEqual((g["onto"], g["utc_us"], g["maneuver_id"]), ("port", 90 * SEC, "m1"))
        self.assertAlmostEqual(g["progress"], .5)
        self.assertAlmostEqual(g["offset_m"], 540 * .5 ** .5)      # west is right when looking south
        self.assertEqual(g["side"], "right")
        slow, = gybes.gybes(path, holds, [], (0, 0), (0, -764), self.cfg)
        self.assertEqual((slow["maneuver_id"], slow["between_us"]), (None, [87 * SEC, 93 * SEC]))

    def test_a_gybe_in_a_gap_has_no_place(self):
        path = track([(225, 6, 90), (135, 6, 90)], drop=range(28, 32))
        holds = [[(0, 84 * SEC, "starboard", 0, 0)], [(97 * SEC, 180 * SEC, "port", 0, 0)]]
        g, = gybes.gybes(path, holds, [], (0, 0), (0, -764), self.cfg)
        self.assertEqual((g["progress"], g["offset_m"], g["side"]), (None, None, None))

    def test_change_of_angle_is_not_taken_for_a_shift(self):
        cfg = tacks.read_config()[0]
        ref = dict(turn_label="gybe", axis_deg=180)
        def sailed(port, starboard):
            return [[(t * SEC, (t + 3) * SEC, side, f(t), 18) for t in range(0, 1500, 3)]
                    for side, f in (("port", port), ("starboard", starboard)) for _ in range(6)]
        wave = lambda t: 8 * abs((t % 600) / 300 - 1)
        both = gybes.shift_test(sailed(lambda t: -40 + wave(t), lambda t: 40 + wave(t)), ref, [], cfg)
        self.assertEqual((both["status"], both["reason"]), ("supported", None))
        angle = gybes.shift_test(sailed(lambda t: -40 + wave(t), lambda t: 40 - wave(t)), ref, [], cfg)
        self.assertEqual(angle["status"], "unsupported")
        self.assertIn("change of angle", angle["reason"])
        beat = dict(points=[dict(utc_us=t * SEC, axis_offset_deg=1.0) for t in range(0, 1501, 60)])
        near = gybes.shift_test(sailed(lambda t: -40, lambda t: 40), ref, [(2.0, beat)], cfg)
        self.assertTrue(near["against_beat"])
        self.assertAlmostEqual(near["against_beat"][0]["degrees"], -3)

    def test_whole_fleet(self):
        graph, found, cohorts, paths, marks, cfg = fleet(overstander(0))
        cohorts["results"] = [dict(tracker_sail=s, overall_rank=i) for i, s in enumerate(sorted(paths), 1)]
        for n in graph["nodes"]:
            if n["id"] == "R1/course/2":
                n["marks"] = ["A", "B"]                            # a gate: its middle is used
        marks = {**marks, "A": Finish(), "B": Finish()}
        run = lambda: gybes.analyse(graph, found, cohorts, paths, marks, cfg, self.cfg)
        result = run()
        self.assertEqual({r["leg"] for r in result["boat_legs"]}, {2})
        for r in result["boat_legs"]:
            self.assertEqual([g["onto"] for g in r["gybes"]], ["starboard", "port", "starboard"])
            self.assertTrue(all(g["maneuver_id"] for g in r["gybes"]))
            self.assertAlmostEqual(sum(r["gybe_seconds"].values()), r["leg_seconds"])
            self.assertAlmostEqual(sum(r["seconds"].values()) + r["unknown_s"], r["leg_seconds"])
        leg = result["legs"][0]
        self.assertEqual(leg["paid"]["status"], "unknown")          # 17 boats is too few
        self.assertEqual(leg["shift_test"]["status"], "unsupported")
        self.assertEqual(leg["paid_equal_gybes"]["gybe_count"], 3)
        self.assertEqual(json.dumps(result), json.dumps(run()))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"middle_m": 0}, {"permutations": 1.5}, {"clear_probability": 2}, {"long_gybe_share": 1}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    gybes.read_config(p)


if __name__ == "__main__":
    unittest.main()
