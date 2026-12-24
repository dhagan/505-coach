import json
import tempfile
import unittest
from pathlib import Path

from coach import places
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track


class PlacesTest(unittest.TestCase):
    def setUp(self):
        self.cfg = places.read_config()[0]

    def test_order_shares_ties(self):
        self.assertEqual(places.order({"A": 5, "B": 3, "C": 5, "D": 9}), {"B": 1, "A": 2, "C": 2, "D": 4})

    def test_first_time_at_each_rung(self):
        north = lambda p: p[1]
        # Up 180 m, back 90 m, up again: the first arrival counts.
        path = track([(0, 3, 60), (180, 3, 30), (0, 3, 60)])
        self.assertEqual(places.passages(path, 0, 150 * SEC, north, [0, 90, 150, 240, 999]),
                         [0, 30 * SEC, 50 * SEC, 140 * SEC, None])

    def test_a_rung_passed_in_a_gap_is_unknown(self):
        path = track([(0, 3, 90)], drop=range(10, 20))         # no GPS from 30 s to 60 s
        self.assertEqual(places.passages(path, 0, 90 * SEC, lambda p: p[1], [60, 120, 210]),
                         [20 * SEC, None, 70 * SEC])

    def test_whole_fleet(self):
        made = fleet(overstander(60))
        run = lambda: places.analyse(*made, self.cfg)
        result = run()
        top = {m["sail"]: m for m in result["mark_places"] if m["control"] == 1}
        self.assertEqual(sorted(m["place"] for m in top.values())[0], 1)
        times = {s: m["utc_us"] for s, m in top.items()}
        self.assertEqual({s: m["place"] for s, m in top.items()}, places.order(times))
        for r in result["boat_legs"]:
            if r["leg"] == 1:                                  # nobody has a place at a gate start
                self.assertEqual((r["place_before"], r["gained"]), (None, None))
            else:
                self.assertEqual(r["gained"], r["place_before"] - r["place_after"])
            if r["ladder_places"]:
                self.assertEqual(len(r["ladder_places"]), self.cfg["steps"] + 1)
                self.assertEqual(r["ladder_us"], sorted(r["ladder_us"]))
        self.assertEqual(sum(r["gained"] for r in result["boat_legs"] if r["leg"] == 2), 0)
        self.assertEqual(json.dumps(result), json.dumps(run()))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"steps": 1}, {"steps": 2.5}, {"minimum_boats": True}, {"extra": 3}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    places.read_config(p)


if __name__ == "__main__":
    unittest.main()
