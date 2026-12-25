import json
import tempfile
import unittest
from pathlib import Path

from coach import heldspeed
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track


def boat(speeds, side="port", stage=lambda k: k // 10, skip=()):
    """Thirty half-minute blocks, ten to a third, with the given speed in each."""
    return {(side, k): dict(stage=stage(k), seconds=30, speed_mps=v, progress_mps=v * .7)
            for k, v in enumerate(speeds) if k not in skip}


class HeldSpeedTest(unittest.TestCase):
    def setUp(self):
        self.cfg = heldspeed.read_config()[0]
        # A dying breeze shared by everyone, with a little scatter that differs by boat.
        self.wind = [4 - .03 * k for k in range(30)]
        self.rivals = {f"GBR {n}": boat([w + .02 * ((k * n) % 3 - 1) for k, w in enumerate(self.wind)]) for n in range(1, 7)}

    def test_best_speed_held_for_each_time(self):
        path = track([(0, 3, 60), (0, 5, 21), (0, 3, 60)])
        got = lambda s, **k: heldspeed.held(path, 0, 141 * SEC, s, 3, **k)["speed_mps"]
        self.assertAlmostEqual(got(10), 5)
        self.assertAlmostEqual(got(30), (21 * 5 + 9 * 3) / 30)
        self.assertAlmostEqual(got(60), (21 * 5 + 39 * 3) / 60)
        self.assertAlmostEqual(got(10, pick=min), 3)
        self.assertEqual(heldspeed.held(path, 0, 141 * SEC, 10, 3)["start_us"] % (3 * SEC) % SEC, 0)

    def test_best_speed_agrees_with_a_brute_force_search(self):
        path = track([(0, 3 + (k * 7) % 5 / 3, 3) for k in range(50)])
        at = lambda t: path.at(round(t))[0][1]
        slow = max((at(t + 20 * SEC) - at(t)) / 20 for t in range(0, 130 * SEC + 1, SEC // 4))
        self.assertAlmostEqual(heldspeed.held(path, 0, 150 * SEC, 20, 3)["speed_mps"], slow, places=6)

    def test_best_speed_needs_close_fixes_and_no_gap(self):
        far = track([(0, 3, 120)], step=6)
        self.assertIn("too far apart", heldspeed.held(far, 0, 120 * SEC, 10, 3)["reason"])
        self.assertAlmostEqual(heldspeed.held(far, 0, 120 * SEC, 20, 3)["speed_mps"], 3)
        broken = track([(0, 3, 60)], drop=(9, 10))
        self.assertIsNone(heldspeed.held(broken, 0, 60 * SEC, 30, 3)["speed_mps"])
        self.assertIn("shorter", heldspeed.held(broken, 0, 20 * SEC, 30, 3)["reason"])

    def test_wind_drop_shared_by_all_is_not_fading(self):
        r = heldspeed.fade(boat(self.wind), self.rivals, self.cfg)
        self.assertEqual(r["result"], dict(speed_mps="no_clear_change", progress_mps="no_clear_change"))
        self.assertAlmostEqual(r["fade"]["speed_mps"], 0, delta=.02)

    def test_known_fade_is_found_and_measured(self):
        r = heldspeed.fade(boat([w - .4 * (k >= 20) for k, w in enumerate(self.wind)]), self.rivals, self.cfg)
        self.assertEqual(r["result"]["speed_mps"], "faded")
        self.assertAlmostEqual(r["fade"]["speed_mps"], -.4, delta=.02)
        self.assertEqual(r["rivals_agreeing"]["speed_mps"], 6)
        self.assertEqual([s["stage"] for s in r["stages"]], ["early", "middle", "late"])

    def test_change_of_company_is_not_fading(self):
        # Slow boats nearby early, quick ones late; only boats seen at both ends may count.
        early = {f"SLO {n}": boat([w - 1 for w in self.wind], skip=range(12, 30)) for n in range(9)}
        late = {f"FAS {n}": boat([w + 1 for w in self.wind], skip=range(18)) for n in range(9)}
        r = heldspeed.fade(boat(self.wind), {**self.rivals, **early, **late}, self.cfg)
        self.assertEqual(r["boats"], sorted(self.rivals))
        self.assertEqual(r["result"]["speed_mps"], "no_clear_change")
        self.assertEqual(heldspeed.fade(boat(self.wind), {**early, **late}, self.cfg)["status"], "unknown")

    def test_other_tack_and_other_stage_do_not_match(self):
        for other in (boat(self.wind, side="starboard"), boat(self.wind, stage=lambda k: 2 - k // 10)):
            r = heldspeed.fade(boat(self.wind), {f"X {n}": other for n in range(5)}, self.cfg)
            self.assertEqual((r["status"], r["fade"]), ("unknown", None))

    def test_whole_fleet_and_repeats(self):
        inputs = fleet(overstander(0))
        result = heldspeed.analyse(*inputs, self.cfg)
        for r in result["boat_legs"]:
            self.assertEqual([b["seconds"] for b in r["best"]], [10, 20, 30, 60])
            self.assertTrue(r["stages"] and r["source_id"])
            for a in r["against"].values():
                self.assertNotIn(r["sail"], a["boats"])
                self.assertEqual(a["status"] == "unknown", a["result"] is None)
        beat = next(r for r in result["boat_legs"] if r["leg"] == 1)
        self.assertAlmostEqual(beat["best"][3]["speed_mps"], 3, delta=.05)
        self.assertEqual(json.dumps(result), json.dumps(heldspeed.analyse(*inputs, self.cfg)))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"block_s": 0}, {"block_minimum_support_s": 99}, {"minimum_edges": 2.5}, {"minimum_blocks": 1},
                           {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    heldspeed.read_config(p)


if __name__ == "__main__":
    unittest.main()
