import json
import tempfile
import unittest
from pathlib import Path

from coach import topcone
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track


class TopConeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = fleet(overstander(0))              # comes in from the right on one long tack
        cls.result = topcone.analyse(*cls.inputs, topcone.read_config()[0])
        cls.rows = {(r["sail"], r["radius_m"]): r for r in cls.result["approaches"]}

    def test_side_is_judged_looking_upwind(self):
        me = self.rows["USA 1", 300]
        self.assertEqual((me["side"], me["tacks"]), ("right", 0))
        self.assertAlmostEqual(me["off_middle_deg"], 45, delta=3)
        self.assertAlmostEqual(me["seconds"], 100, delta=3)
        self.assertEqual([topcone.side_of_course(d, 5) for d in (-20, -4, 4, 20)], ["left", "middle", "middle", "right"])

    def test_route_left_depends_on_where_the_boat_came_in(self):
        self.assertAlmostEqual(topcone.needed(300, 0, 45), 300 * 2 ** .5)
        self.assertAlmostEqual(topcone.needed(300, -45, 45), 300)
        self.assertEqual(topcone.needed(300, 60, 45), 300)
        for r in self.result["approaches"]:
            if r["status"] == "measured":
                self.assertAlmostEqual(r["extra_m"], r["metres"] - r["needed_m"])
                self.assertLess(abs(r["extra_m"]), 25)              # nobody here sails further than needed

    def test_places_use_the_same_boats_at_both_ends(self):
        for radius in (300, 400):
            rows = [r for r in self.result["approaches"] if r["radius_m"] == radius and r["status"] == "measured"]
            self.assertEqual({r["boats_ranked"] for r in rows}, {len(rows)})
        rows = [dict(entry_us=1, mark_us=9), dict(entry_us=2, mark_us=8), dict(entry_us=3, mark_us=10)]
        topcone.places(rows)
        self.assertEqual([r["places_gained"] for r in rows], [-1, 1, 0])

    def test_last_entry_counts_and_gaps_are_unknown(self):
        out_and_back = [(0, 3, 600), (180, 3, 60), (0, 3, 300)]
        path, end = track(out_and_back), 900 * SEC
        t = topcone.entry(path, type("M", (), {"at": lambda s, t: ((0.0, 2520.0), [0])})(), 0, end, 800)
        self.assertAlmostEqual(t / SEC, 660 + (1720 - 1620) / 3, delta=.01)
        broken = track(out_and_back, drop=(250,))
        cfg = topcone.read_config()[0]
        r = topcone.approach(broken, type("M", (), {"at": lambda s, t: ((0.0, 2520.0), [0])})(), 0, end, 800,
                             lambda t: 0, 45, [], dict(cfg, minimum_support=1))
        self.assertEqual((r["status"], r["seconds"]), ("unknown", None))
        self.assertTrue(r["reason"])

    def test_repeats_exactly_and_config_is_checked(self):
        cfg = topcone.read_config()[0]
        self.assertEqual(json.dumps(self.result), json.dumps(topcone.analyse(*self.inputs, cfg)))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"distances_m": []}, {"distances_m": [400, 300]}, {"distances_m": 300}, {"middle_deg": 0},
                           {"minimum_support": 2}, {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**cfg, **change}))
                with self.assertRaises(ValueError):
                    topcone.read_config(p)


if __name__ == "__main__":
    unittest.main()
