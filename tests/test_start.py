import json
import tempfile
import unittest
from pathlib import Path

from coach import start
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track


class Guard:
    def at(self, t):
        return (-10.0, 0.0), [0]


def race(delays=None):
    """The made-up fleet, everyone starting at the same place and time unless delayed."""
    graph, found, cohorts, paths, marks, cfg = fleet(overstander(0))
    graph["opening_proxy_utc_us"] = -30 * SEC
    for n in graph["nodes"]:
        if n["type"] == "boundary_event" and n["id"].endswith("/event/0"):
            sail = n["id"].split("/")[1].replace("-", " ")
            n.update(boat_ordinals=[0], reason="no_supported_candidate")
            n["utc_us"] = n["utc_us"] if sail not in (delays or {}) else delays[sail]
        elif n["type"] == "leg" and n["id"].endswith("/leg/1"):
            sail = n["id"].split("/")[1].replace("-", " ")
            if sail in (delays or {}) and delays[sail] is None:      # as in the real event graph
                n["status"] = "unresolved"
    return start.analyse(graph, found, cohorts, paths, {**marks, "PIN": Guard()}, cfg, start.read_config()[0])


class StartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = race({"USA 5": None, "USA 6": 60 * SEC})
        cls.rows = {r["sail"]: r for r in cls.result["starts"]}

    def test_time_order_and_place(self):
        me = self.rows["USA 1"]
        self.assertEqual((me["after_opening_s"], me["order"], me["boats_started"]), (30, 1, 16))
        self.assertAlmostEqual(me["behind_gate_boat_m"], 10)
        self.assertEqual(self.rows["USA 6"]["order"], 16)
        self.assertEqual(self.result["last_start_s"], 90)

    def test_missing_start_stays_unknown(self):
        r = self.rows["USA 5"]
        self.assertEqual((r["status"], r["reason"], r["order"], r["after"]), ("unknown", "no_supported_candidate", None, []))

    def test_equal_boats_gain_nothing_and_late_boats_are_not_neighbours(self):
        first = self.rows["USA 1"]["after"][0]
        self.assertAlmostEqual(first["gained_m"], 0, delta=.5)
        self.assertNotIn("USA 6", first["neighbours"])
        self.assertIsNone(self.rows["USA 6"]["after"][0]["gained_m"])       # nobody started near it

    def test_gain_measures_upwind_metres(self):
        fast, slow = track([(45, 4, 120)]), track([(45, 3, 120)])
        self.assertAlmostEqual(start.gain(fast, slow, 0, 60 * SEC, (0, 1)), 60 * .5 ** .5)
        self.assertIsNone(start.gain(fast, track([(45, 3, 120)], drop=(5,)), 0, 60 * SEC, (0, 1)))

    def test_boats_beside_us_are_listed_with_supported_gps_only(self):
        first = self.rows["USA 1"]["after"][-1]
        self.assertEqual((first["seconds"], [b["sail"] for b in first["beside"]]), (120, first["neighbours"]))
        self.assertEqual(first["started_beside"], len(first["neighbours"]))
        self.assertEqual((self.rows["USA 6"]["after"][-1]["started_beside"], self.rows["USA 6"]["after"][-1]["beside"]), (0, []))

        me, fast, slow = track([(45, 3, 180)]), track([(45, 4, 180)]), track([(45, 2, 180)])
        gap, short = track([(45, 4, 180)], drop=(5,)), track([(45, 4, 60)])      # a GPS gap, and no fix left at 120 s
        others = [("fast", fast, 0), ("gap", gap, 0), ("short", short, 0), ("slow", slow, 0)]
        got = start.beside_at(me, others, 0, 120 * SEC, (0, 1))
        self.assertEqual([b["sail"] for b in got], ["fast", "slow"])
        for b, sign in zip(got, (1, -1)):
            self.assertAlmostEqual(b["ahead_m"], sign * 120 * .5 ** .5)
            self.assertAlmostEqual(b["gained_on_us_m"], sign * 120 * .5 ** .5)

    def test_bad_air_is_a_shadow_from_upwind_or_back_wind_from_ahead_and_below(self):
        cfg, port = start.read_config()[0], (.5 ** .5, .5 ** .5)         # wind from north, sailing north-east on port tack
        at = lambda east, north: start.air((0.0, 0.0), (east * start.BL, north * start.BL), port, (0, 1), cfg)
        self.assertEqual(at(.8, 3), "wind shadow")
        self.assertIsNone(at(.8, 8))                                     # too far upwind
        self.assertIsNone(at(-3, 3))                                     # upwind, but its shadow falls behind us
        self.assertEqual(at(2.5, .5), "back wind")
        self.assertIsNone(at(-.8, -3))                                   # behind us

    def test_bad_air_must_last_and_says_if_we_tacked_away(self):
        cfg, me = start.read_config()[0], track([(45, 3, 60), (315, 3, 60)])
        above = track([(45, 3, 120)], start=(4.0, 14.0))
        got, = start.bad_air(me, [("X", above)], 0, 60 * SEC, lambda t: (0, 1), cfg)
        self.assertEqual((got["sail"], got["kind"], got["tacked_us"]), ("X", "wind shadow", 60 * SEC))
        self.assertGreater(got["lengths"], 30)
        self.assertIsNone(start.bad_air(me, [("X", above)], 0, None, lambda t: (0, 1), cfg)[0]["tacked_us"])
        self.assertEqual(start.bad_air(me, [("X", track([(45, 6, 120)], start=(4.0, 14.0)))], 0, 60 * SEC, lambda t: (0, 1), cfg), [])   # gone too soon

    def test_repeats_exactly_and_config_is_checked(self):
        self.assertEqual(json.dumps(self.result), json.dumps(race({"USA 5": None, "USA 6": 60 * SEC})))
        cfg = start.read_config()[0]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"after_s": []}, {"after_s": 60}, {"settle_s": 0}, {"guard_track_name": 3}, {"extra": 1}):
                p.write_text(json.dumps({**cfg, **change}))
                with self.assertRaises(ValueError):
                    start.read_config(p)


if __name__ == "__main__":
    unittest.main()
