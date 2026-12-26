import unittest

from coach.lengths import BL, lengths, metres, rate, spot


class LengthsTest(unittest.TestCase):
    def places(self, **leg):
        return dict(legs=[dict(dict(leg=1, length_m=1010.0), **leg)],
                    boat_legs=[dict(sail="USA 1", leg=1, ladder_us=[0, 250_000_000, 500_000_000])])

    def test_time_is_worth_our_own_ground_made_good(self):
        p = self.places()
        self.assertAlmostEqual(rate(p, "USA 1", 1), 2.02)
        self.assertAlmostEqual(metres(p, "USA 1", 1, 10), 20.2)
        self.assertAlmostEqual(lengths(p, "USA 1", 1, 10), 20.2 / BL)
        self.assertAlmostEqual(lengths(p, "USA 1", 1, -10), -20.2 / BL)

    def test_the_marks_stand_in_when_a_gap_hides_the_ladder(self):
        p = self.places(leg=2)
        p["boat_legs"] = [dict(sail="USA 1", leg=2, ladder_us=None)]
        p["mark_places"] = [dict(sail="USA 1", control=k, utc_us=t) for k, t in ((1, 0), (2, 500_000_000))]
        self.assertAlmostEqual(rate(p, "USA 1", 2), 2.02)

    def test_nothing_is_guessed_without_a_rate(self):
        for p, sail, leg in ((None, "USA 1", 1), (self.places(), "GER 2", 1), (self.places(), "USA 1", 2),
                             (self.places(length_m=None), "USA 1", 1)):
            self.assertIsNone(lengths(p, sail, leg, 10))
        gap = self.places()
        gap["boat_legs"][0]["ladder_us"] = None
        self.assertIsNone(rate(gap, "USA 1", 1))

    def test_a_moment_is_named_by_leg_and_distance_to_the_mark(self):
        p = dict(legs=[dict(leg=1, length_m=505.0), dict(leg=2, length_m=None)],
                 boat_legs=[dict(sail="USA 1", leg=1, ladder_us=[0, 10, 30]), dict(sail="USA 1", leg=2, ladder_us=[30, 40, 50])])
        self.assertEqual([spot(p, "USA 1", t) for t in (0, 5, 20, 30)], [
            f"leg 1, {n}% in, {m} m to the mark" for n, m in ((0, 505), (25, 379), (75, 126), (100, 0))])
        for args in ((p, "USA 1", 45), (p, "USA 1", 99), (p, "GER 2", 5), (None, "USA 1", 5)):
            self.assertIsNone(spot(*args))
