import json
import tempfile
import unittest
from pathlib import Path

from coach import turncost
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track

STOP = [(45, 3, 90), (0, .000001, 6), (315, 3, 90)]           # six seconds going nowhere
TURN, WHOLE = (90 * SEC, 96 * SEC), (0, 186 * SEC)


class TurnCostTest(unittest.TestCase):
    def setUp(self):
        self.cfg = turncost.read_config()[0]

    def cost(self, steps=STOP, turn=TURN, limits=WHOLE, busy=(), drop=()):
        return turncost.cost(track(steps, drop=drop), turn, limits, busy, 0, self.cfg)

    def test_known_stop_costs_what_it_should(self):
        r = self.cost()
        self.assertAlmostEqual(r["lost_s"], 6, places=3)
        self.assertAlmostEqual(r["lost_m"], 6 * 3 * .5 ** .5, places=3)

    def test_perfect_turn_costs_nothing_even_when_speed_changes(self):
        self.assertAlmostEqual(self.cost([(45, 3, 93), (315, 3, 93)])["lost_m"], 0, places=6)
        self.assertAlmostEqual(self.cost([(45, 3, 93), (315, 4, 93)])["lost_m"], 0, places=6)

    def test_downwind_progress_uses_the_leg_axis(self):
        r = turncost.cost(track([(135, 6, 90), (180, .000001, 6), (225, 6, 90)]), TURN, WHOLE, (), 180, self.cfg)
        self.assertAlmostEqual(r["lost_s"], 6, places=3)

    def test_not_enough_clean_sailing_is_unknown(self):
        for r in (self.cost(limits=(70 * SEC, WHOLE[1])), self.cost(busy=[(60 * SEC, 75 * SEC)]),
                  self.cost(busy=[(120 * SEC, 130 * SEC)]), self.cost(drop=(25,))):
            self.assertEqual((r["status"], r["lost_m"]), ("unknown", None))
            self.assertTrue(r["reason"])

    def test_straight_sailing_has_no_cost(self):
        found = turncost.noise(track([(45, 3, 600)]), (0, 600 * SEC), [], 0, 6, self.cfg)
        self.assertGreater(len(found), 3)
        self.assertLess(max(map(abs, found)), 1e-6)

    def test_whole_fleet_labels_and_repeats(self):
        inputs = fleet(overstander(0))
        result = turncost.analyse(*inputs, self.cfg)
        mine = [t for t in result["turns"] if t["sail"] == "USA 1" and t["leg"] == 1]
        self.assertEqual([(t["kind"], t["onto"]) for t in mine], [("tack", "starboard")])
        gybes = [t for t in result["turns"] if t["sail"] == "USA 1" and t["leg"] == 2]
        self.assertEqual([t["onto"] for t in gybes[:2]], ["starboard", "port"])   # run courses 135 then 225
        for t in result["turns"]:
            self.assertEqual(t["status"] == "measured", t["lost_m"] is not None)
        self.assertEqual(json.dumps(result), json.dumps(turncost.analyse(*inputs, self.cfg)))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"benchmark_s": 0}, {"benchmark_s": True}, {"minimum_benchmark_s": 99}, {"extra": 1},
                           {"schema_version": "x"}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    turncost.read_config(p)


if __name__ == "__main__":
    unittest.main()
