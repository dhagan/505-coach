import json
import tempfile
import unittest
from pathlib import Path

from coach import maneuvers, straightline, tacks
from test_maneuvers import event_graph, track

BEAT_S, RUN_S = 1800, 900


def boat(offset, slow_port=0.0, gust=False, drop=()):
    """North beat then south run, a side every 150 s. A gust speeds every boat up at the same time."""
    side = lambda t: ((t + offset) // 150) % 2
    wind = lambda t: .8 if gust and (t // 300) % 2 else 0
    beat = [(45, 3 - slow_port + wind(t), 3) if side(t) else (315, 3 + wind(t), 3) for t in range(0, BEAT_S, 3)]
    run = [(225 if side(t) else 135, 6, 3) for t in range(0, RUN_S, 3)]
    return track(beat + [(270, 4, 3)] + run, drop=drop)


def race(**subject):
    paths = {f"USA {n}": boat(n * 25, gust=subject.get("gust", False)) for n in range(2, 14)}
    paths["USA 1"] = boat(25, **subject)
    graph = event_graph(paths, dict.fromkeys(paths, [0, BEAT_S + 1.5, BEAT_S + 3 + RUN_S]))
    found = maneuvers.analyse(graph, paths, maneuvers.read_config()[0])
    group = [dict(tracker_sail=s) for s in sorted(paths)]
    return straightline.analyse(graph, found, dict(race=group, overall=group[:6]), paths,
                                tacks.read_config()[0], straightline.read_config()[0])


def pick(result, kind="beat", sail="USA 1", cohort="race"):
    return next(c for c in result["comparisons"] if (c["sail"], c["kind"], c["cohort"]) == (sail, kind, cohort))


class StraightlineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.even, cls.weak = race(), race(slow_port=.4)

    def test_known_speed_angle_and_progress(self):
        leg = next(x for x in self.weak["boat_legs"] if x["sail"] == "USA 1" and x["leg"] == 1)
        self.assertAlmostEqual(leg["port"]["speed_mps"], 2.6, places=6)
        self.assertAlmostEqual(leg["starboard"]["speed_mps"], 3, places=6)
        self.assertAlmostEqual(leg["port"]["progress_mps"], 2.6 * .5 ** .5, delta=.01)
        run = next(x for x in self.weak["boat_legs"] if x["sail"] == "USA 1" and x["leg"] == 2)
        self.assertAlmostEqual(run["port"]["angle_deg"], 135, delta=.5)
        self.assertGreater(run["port"]["progress_mps"], 4)

    def test_turns_are_counted_on_each_leg(self):
        turns = {x["leg"]: x["turns"] for x in self.even["boat_legs"] if x["sail"] == "USA 1"}
        self.assertEqual(turns, {1: BEAT_S // 150, 2: RUN_S // 150})

    def test_weaker_tack_is_found_against_the_same_minutes(self):
        c = pick(self.weak)
        self.assertEqual((c["result"]["status"], c["result"]["weaker"]), ("clear_difference", "port"))
        self.assertAlmostEqual(c["port"]["speed_mps"], -.4, delta=.01)
        self.assertAlmostEqual(c["starboard"]["speed_mps"], 0, delta=.01)
        self.assertAlmostEqual(c["port"]["progress_metres"], -.4 * .5 ** .5 * c["port"]["seconds"], delta=5)
        self.assertNotIn("USA 1", c["port"]["boats"])

    def test_even_boat_and_shared_gusts_name_no_tack(self):
        for result in (self.even, race(gust=True)):
            c = pick(result)
            self.assertEqual((c["result"]["status"], c["result"]["weaker"]), ("no_clear_difference", None))
            self.assertAlmostEqual(c["port"]["speed_mps"], 0, delta=.02)

    def test_maneuvers_and_gaps_are_left_out(self):
        whole = pick(self.even)["own_seconds"]
        self.assertLess(whole, BEAT_S * .95)                            # every tack is excluded
        gap = race(drop=tuple(range(100, 120)))
        self.assertLess(pick(gap)["own_seconds"], whole)
        for b in gap["blocks"]:
            if b["sail"] == "USA 1" and b["leg"] == 1:
                self.assertFalse(b["start_us"] < 120 * 3e6 and b["end_us"] > 100 * 3e6)

    def test_too_little_sailing_is_unknown(self):
        cfg = straightline.read_config()[0]
        side = lambda blocks, tack: dict(blocks=blocks, tacks=tack, progress_mps=1.0, progress_error=.01)
        self.assertEqual(straightline.verdict(side(9, 2), side(9, 4), cfg)["status"], "unknown")
        self.assertIn("starboard", straightline.verdict(side(9, 4), side(1, 1), cfg)["reason"])
        # Large but uncertain differences are not named either.
        rough = dict(side(9, 4), progress_mps=.5, progress_error=.3)
        self.assertEqual(straightline.verdict(rough, side(9, 4), cfg)["status"], "no_clear_difference")

    def test_error_counts_tacks_not_minutes(self):
        rows = [dict(leg=1, tack=t, seconds=60, x=v) for t, v in ((1, 0.0), (2, 1.0)) for _ in range(10)]
        mean, error = straightline.mean_and_error(rows, "x")
        self.assertAlmostEqual(mean, .5)
        self.assertAlmostEqual(error, .5)
        self.assertIsNone(straightline.mean_and_error(rows[:10], "x")[1])

    def test_blocks_keep_source_fixes_and_repeat(self):
        for b in self.even["blocks"][:50]:
            self.assertLess(b["ordinals"][0], b["ordinals"][1])
        self.assertEqual(json.dumps(self.even), json.dumps(race()))

    def test_config_rejects_bad_values(self):
        cfg = straightline.read_config()[0]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"block_s": 0}, {"block_s": True}, {"block_minimum_support_s": 90},
                           {"minimum_tacks_per_side": 1}, {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**cfg, **change}))
                with self.assertRaises(ValueError):
                    straightline.read_config(p)


if __name__ == "__main__":
    unittest.main()
