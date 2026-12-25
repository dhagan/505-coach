import copy
import json
import tempfile
import unittest
from pathlib import Path

from coach import habits, race

RIVALS = [f"R {i}" for i in range(6)]


def made_race(name, angle=2.0, distance=40.0, speed=5.0, start=30.0):
    """One race's outputs, cut down to what the comparison reads."""
    side = dict(seconds=100.0, angle_deg=angle, progress_mps=-.1, speed_mps=0.0)
    parts = {k: dict(seconds=v) for k, v in dict(distance=distance, speed=speed, turns=0.0).items()}
    starts = [dict(sail=s, status="measured", after_opening_s=v, crossing_share=.9, first_tack_s=60.0,
                   after=[dict(seconds=120, gained_m=0.0)])
              for s, v in [("USA 1", start)] + [(r, 10.0 + i) for i, r in enumerate(RIVALS)]]
    return name, dict(
        legs=dict(race=name), cohorts=dict(subject="USA 1", overall=[dict(tracker_sail=r) for r in RIVALS]),
        tacks=dict(legs=[dict(leg=1, kind="beat"), dict(leg=2, kind=None)]), start=dict(starts=starts),
        timesplit=dict(boat_legs=[dict(sail="USA 1", leg=n, group="overall", parts=parts) for n in (1, 2)]),
        straightline=dict(boat_legs=[dict(sail=s, leg=1, turns=t) for s, t in [("USA 1", 5)] + [(r, 3) for r in RIVALS]],
                          comparisons=[dict(sail="USA 1", kind="beat", cohort="overall", port=side, starboard=None)]))


class HabitsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = habits.read_config()[0]

    def run_races(self, *races):
        return habits.analyse(list(races), "USA 1", self.cfg)

    def measure(self, result, key):
        return next(m for m in result["measures"] if m["key"] == key)

    def test_chance_is_two_sided_and_exact(self):
        self.assertEqual(habits.chance(6, 6), 2 / 64)
        self.assertEqual(habits.chance(8, 9), habits.chance(1, 9))
        self.assertAlmostEqual(habits.chance(8, 9), 20 / 512)
        self.assertEqual(habits.chance(2, 4), 1)

    def test_a_pattern_needs_enough_races_the_same_way(self):
        few = self.run_races(*(made_race(f"Race {i}") for i in range(5)))
        self.assertIsNone(self.measure(few, "beat_distance")["direction"])
        six = self.run_races(*(made_race(f"Race {i}") for i in range(6)))
        found = self.measure(six, "beat_distance")
        self.assertEqual((found["direction"], found["effect"], found["middle"]), ("more", "worse", 40.0))  # leg 2 is no beat
        self.assertIsNone(self.measure(six, "start_time")["effect"])       # later is neither better nor worse
        self.assertEqual(self.measure(six, "start_time")["races"][0]["difference"], 17.5)
        self.assertEqual(self.measure(six, "tacks")["middle"], 2)
        mixed = self.run_races(*(made_race(f"Race {i}", distance=40 if i % 2 else -40) for i in range(6)))
        self.assertIsNone(self.measure(mixed, "beat_distance")["direction"])

    def test_practise_ranks_costs_and_never_rewards_a_trade(self):
        six = self.run_races(*(made_race(f"Race {i}") for i in range(6)))
        self.assertEqual([p["key"] for p in six["practise"]], ["beat_distance", "beat_speed"])
        self.assertIn("extra distance on the beats (6 of 6 races, 40 s", habits.answer(six)[0])
        # Extra distance fully paid back in speed is a way of sailing, not a loss.
        traded = self.run_races(*(made_race(f"Race {i}", speed=-60) for i in range(6)))
        self.assertEqual(traded["practise"], [])
        said, missing = habits.answer(traded)
        self.assertIn("No single cost", said)
        self.assertIn("In 6 of 6 races you sailed lower on the beats", said)
        self.assertIn("could be luck", missing)
        self.assertIn(habits.ELSEWHERE, missing)
        self.assertNotIn(habits.ELSEWHERE, habits.render(traded))

    def test_missing_measures_and_races_stay_unknown(self):
        name, short = made_race("Race 6")
        del short["start"], short["straightline"]
        result = self.run_races(*(made_race(f"Race {i}") for i in range(5)), (name, short))
        self.assertIsNone(self.measure(result, "start_time")["races"][5]["difference"])
        self.assertEqual(self.measure(result, "start_time")["known"], 5)
        self.assertEqual(self.measure(result, "rounding")["known"], 0)
        page = habits.render(result)
        self.assertIn('<td class="none">', page)
        self.assertEqual(page.count("<tr data-measure="), len(habits.MEASURES))

    def test_rivals_must_be_the_same_every_time(self):
        name, other = made_race("Race 2")
        other["cohorts"]["overall"].pop()
        with self.assertRaisesRegex(ValueError, "not the same"):
            self.run_races(made_race("Race 1"), (name, other))
        with self.assertRaisesRegex(ValueError, "no finished races"):
            self.run_races()

    def write(self, folder, name, event="Cup", finished=True):
        title, made = made_race(name)
        place = Path(folder) / name.lower().replace(" ", "-")
        place.mkdir()
        for f, content in made.items():
            (place / f"{f}.json").write_text(json.dumps(content))
        if finished:
            (place / "race.json").write_text(json.dumps(dict(race=name, event=event)))
        return place

    def test_files_are_read_in_order_and_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            for n in (10, 9, 2):
                self.write(folder, f"Race {n}")
            self.write(folder, "Race 1", event="Other")
            now = self.write(folder, "Race 11", finished=False)
            (Path(folder) / "race-9" / "legs.json").unlink()
            result = habits.update(folder, "Cup", (now.name, "Race 11"))
            self.assertEqual((result["races"], result["left_out"]), (["Race 2", "Race 10", "Race 11"], ["Race 9"]))
            self.assertIn("Race 9", (Path(folder) / "habits.html").read_text(encoding="utf-8"))
            stale = json.loads((now / "tacks.json").read_text())
            (now / "tacks.json").write_text(json.dumps(dict(stale, provenance=dict(event_graph_sha256="x"))))
            with self.assertRaisesRegex(ValueError, "different legs"):
                habits.update(folder, "Cup", (now.name, "Race 11"))
            made = dict(folder=now, event="Cup", race="Race 11")
            self.assertIn("different legs", race.compare_races(made)[1])     # reported, and the page still builds

    def test_text_is_escaped(self):
        result = self.run_races(made_race("Race <1>"))
        self.assertNotIn("<1>", habits.render(copy.deepcopy(result)))


if __name__ == "__main__":
    unittest.main()
