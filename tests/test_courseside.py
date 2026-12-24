import json
import random
import tempfile
import unittest
from pathlib import Path

from coach import courseside
from coach.gate import SEC
from test_laylines import fleet, overstander
from test_maneuvers import track


class CourseSideTest(unittest.TestCase):
    def setUp(self):
        self.cfg = courseside.read_config()[0]

    def test_right_is_right_when_looking_at_the_mark(self):
        self.assertAlmostEqual(courseside.right_of((10, 50), (0, 0), (0, 100)), 10)
        self.assertAlmostEqual(courseside.right_of((10, 50), (0, 100), (0, 0)), -10)

    def test_time_on_each_side_adds_up_and_gaps_are_unknown(self):
        path = track([(90, 3, 60), (0, 3, 60)])
        r = courseside.track_side(path, 0, 120 * SEC, (0, 0), (0, 1000), self.cfg)
        self.assertAlmostEqual(sum(r["seconds"].values()), 120)
        self.assertAlmostEqual(r["furthest_m"], 180, delta=1)
        self.assertEqual(r["seconds"]["left"], 0)
        broken = courseside.track_side(track([(90, 3, 60), (0, 3, 60)], drop=range(10)), 0, 120 * SEC, (0, 0), (0, 1000), self.cfg)
        self.assertEqual((broken["unknown_s"], broken["supported"], broken["mean_offset_m"]), (30, False, None))

    def test_a_side_that_paid_is_found_and_noise_is_not(self):
        rng = random.Random(4)
        offsets = [rng.uniform(-500, 500) for _ in range(60)]
        rank = list(range(1, 61))
        paid = courseside.which_side_paid([(o, 1000 - .2 * o + n, n) for o, n in zip(offsets, rank)], self.cfg)
        self.assertEqual((paid["status"], paid["side"]), ("clear", "right"))
        # Good boats went right, but the side itself made no difference.
        skill = courseside.which_side_paid([(-10 * n + rng.uniform(-80, 80), 1000 + 5 * n + rng.uniform(-20, 20), n)
                                            for n in rank], self.cfg)
        self.assertEqual(skill["status"], "not_clear")
        self.assertEqual(courseside.which_side_paid([(1, 1, 1)] * 5, self.cfg)["status"], "unknown")

    def test_long_tack(self):
        # Mark up and to the right of a north wind: the tack that heads right (port) is longer.
        self.assertEqual(courseside.long_tack((0, 0), (300, 1000), 0, [315, 45], self.cfg)["side"], "port")
        self.assertEqual(courseside.long_tack((0, 0), (-300, 1000), 0, [315, 45], self.cfg)["side"], "starboard")
        self.assertIsNone(courseside.long_tack((0, 0), (0, 1000), 0, [315, 45], self.cfg)["side"])

    def test_whole_fleet(self):
        graph, found, cohorts, paths, marks, cfg = fleet(overstander(0))
        cohorts["results"] = [dict(tracker_sail=s, overall_rank=i) for i, s in enumerate(sorted(paths), 1)]
        run = lambda: courseside.analyse(graph, found, cohorts, paths, marks, cfg, self.cfg)
        result = run()
        me = next(r for r in result["boat_legs"] if r["sail"] == "USA 1")
        self.assertGreater(me["mean_offset_m"], 400)                    # one long tack out to the right
        self.assertEqual(me["seconds"]["left"], 0)
        self.assertEqual(result["legs"][0]["paid"]["status"], "unknown")   # 17 boats is too few
        self.assertEqual(json.dumps(result), json.dumps(run()))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"middle_m": 0}, {"permutations": 10.5}, {"clear_probability": 2}, {"long_tack_share": .5}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    courseside.read_config(p)


if __name__ == "__main__":
    unittest.main()
