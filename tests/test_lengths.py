import unittest

from coach.lengths import BL, lengths, metres, rate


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

    def test_nothing_is_guessed_without_a_rate(self):
        for p, sail, leg in ((None, "USA 1", 1), (self.places(), "GER 2", 1), (self.places(), "USA 1", 2),
                             (self.places(length_m=None), "USA 1", 1)):
            self.assertIsNone(lengths(p, sail, leg, 10))
        gap = self.places()
        gap["boat_legs"][0]["ladder_us"] = None
        self.assertIsNone(rate(gap, "USA 1", 1))
