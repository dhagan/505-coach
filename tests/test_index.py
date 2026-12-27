"""The shared race record: names for pieces, who we compare with, and shift costs, on made-up numbers."""
from math import radians
from random import Random
import unittest
from unittest import mock

from coach import gains, index, shiftcost
from coach.gate import SEC, PathTrack
from coach.lengths import BL


def piece(kind, side=None, after=0):
    return dict(kind=kind, side=side, after_turn=after)


class NamesTest(unittest.TestCase):
    def test_pieces_are_named_by_turns_never_by_percentages(self):
        leg = [piece("straight", "starboard"), piece("tack", after=1), piece("straight", "port", 1), piece("tack", after=2), piece("straight", "starboard", 2), piece("rounding", after=2)]
        said = index.titles(leg, "beat", "the gate", "the top mark")
        self.assertEqual([t for t, _ in said], ["Starboard, the gate to tack 1", "Tack 1, starboard to port", "Port, tack 1 to the last tack",
                                                "Last tack, port to starboard", "Starboard, the last tack to the top mark", "Rounding the top mark"])
        self.assertEqual(said[1][1], ("starboard", "port"))
        four = [piece("straight", "port")] + [p for n in range(1, 5) for p in (piece("gybe", after=n), piece("straight", "port" if n % 2 == 0 else "starboard", n))]
        self.assertEqual(index.titles(four, "run", "the top mark", "the gate")[4][0], "Port, gybe 2 to 3")

    def test_a_turn_onto_the_same_side_is_not_given_a_direction(self):
        leg = [piece("straight", "port"), piece("tack", after=1), piece("straight", "port", 1)]
        self.assertEqual(index.titles(leg, "beat", "a", "b")[1], ("Tack 1", ("port", None)))

    def test_marks_and_legs(self):
        refs = {1: dict(turn_label="tack"), 2: dict(turn_label=None), 3: dict(turn_label="gybe"), 4: dict(turn_label="tack")}
        self.assertEqual([n for _, n in index.leg_names(refs).values()], ["Beat 1", "Reach 1", "Run 1", "Beat 2"])
        marks = {0: ["PIN"], 1: ["Mark 1"], 2: ["Mark 1A"], 3: ["Gate 3P", "Gate 3S"], 4: ["Finish"]}
        self.assertEqual(list(index.mark_names(refs, marks).values()), ["the start", "the finish", "the top mark", "the top mark", "the gate"])


class RivalsTest(unittest.TestCase):
    def test_top_ten_and_nearest(self):
        cohorts = dict(results=[], race=[dict(tracker_sail=s, race_rank=i) for i, s in enumerate("ABCD", 1)])
        begins = dict(A=0, B=50, C=100, D=140, E=90)
        self.assertEqual(gains.top(cohorts, 2)("A", begins), ["B", "C"])
        self.assertEqual(gains.nearest(2)("C", begins), ["E", "D"])

    def test_a_boat_in_the_top_is_set_against_the_others_in_it(self):
        cohorts = dict(results=[], race=[dict(tracker_sail=s, race_rank=i) for i, s in enumerate("ABCD", 1)])
        self.assertEqual(gains.others_in_top(cohorts, "B", 3), ["A", "C"])
        self.assertEqual(gains.others_in_top(cohorts, "D", 3), ["A", "B", "C"])


class FreshTest(unittest.TestCase):
    def test_a_record_of_an_older_shape_is_made_again(self):
        for schema, good in ((index.SCHEMA, True), ("race-pieces-1", False)):
            with mock.patch.object(index, "read", lambda *a: dict(schema_version=schema, made_from="same")), mock.patch.object(index, "made_from", lambda folder: "same"):
                self.assertEqual(index.fresh("x"), good)


class ShiftTest(unittest.TestCase):
    def still(self, x):
        return PathTrack([(t * SEC, (float(x), 0.0), t, True) for t in range(0, 601, 5)], [True] * 120, "x")

    def test_the_boat_nearer_the_new_wind_gains_distance_times_shift(self):
        boats = {f"B{i:02}": self.still((i - 10) * 10) for i in range(21)}
        points = [dict(utc_us=100 * SEC, axis_offset_deg=0.0), dict(utc_us=160 * SEC, axis_offset_deg=10.0)]
        got = shiftcost.worth(points, {s: (0, 600 * SEC) for s in boats}, boats, 0.0)
        self.assertAlmostEqual(got["B20"], 100 * radians(10))
        self.assertAlmostEqual(got["B00"], -100 * radians(10))
        self.assertAlmostEqual(got["B10"], 0)

    def test_it_must_explain_who_gained_by_more_than_luck(self):
        rng = Random(4)
        shift = {f"B{i:02}": rng.uniform(-50, 50) for i in range(40)}
        standing = {s: i + 1 for i, s in enumerate(shift)}
        real = {s: v + rng.uniform(-20, 20) - standing[s] for s, v in shift.items()}
        noise = {s: rng.uniform(-50, 50) for s in shift}
        self.assertTrue(shiftcost.explains(shift, real, standing, .05, "x"))
        self.assertFalse(shiftcost.explains(shift, noise, standing, .05, "x"))
        self.assertFalse(shiftcost.explains(shift, {s: -v for s, v in real.items()}, standing, .05, "x"))
        few = dict(list(shift.items())[:10])
        self.assertFalse(shiftcost.explains(few, real, standing, .05, "x"))


if __name__ == "__main__":
    unittest.main()
