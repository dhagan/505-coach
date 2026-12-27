"""Where the winners went: the words and what counts as most of them."""
from collections import Counter
import unittest

from coach import winners


class WinnersTest(unittest.TestCase):
    def test_most_means_two_in_three(self):
        self.assertEqual(winners.said(Counter(left=8, right=2)), "8 of 10 left")
        self.assertEqual(winners.said(Counter(right=9)), "All 9 right")
        self.assertEqual(winners.said(Counter(left=5, right=4, middle=1)), "Split: 5 left, 1 middle, 4 right")
        self.assertEqual([winners.went(c) for c in (Counter(left=8, right=2), Counter(left=5, right=5), Counter())], ["left", None, None])

    def test_where_they_went_and_what_paid_stay_apart(self):
        leg = lambda count, paid: dict(first=Counter(count), side=dict(paid=paid))
        self.assertEqual(winners.mark_of(leg(dict(left=9), "left")), ("L", True))
        self.assertEqual(winners.mark_of(leg(dict(left=9), "right")), ("L", False))
        self.assertEqual(winners.mark_of(leg(dict(left=9), None)), ("L", None))
        self.assertEqual(winners.mark_of(leg(dict(left=5, right=5), "right")), ("Split", None))

    def test_the_last_tack(self):
        race = type("R", (), {})()
        race.leaders = ["A", "B", "C"]
        pieces = lambda sail, side: [dict(sail=sail, leg=1, kind="tack", side=None, left_m=101.0), dict(sail=sail, leg=1, kind="straight", side=side, left_m=0.0)]
        race.d = dict(pieces=dict(pieces=[p for sail, side in zip("ABC", ("port", "starboard", "port")) for p in pieces(sail, side)]))
        self.assertEqual(winners.last_tack(race, 1), "Last tack 20 BL from the mark, coming in: 2 on port and 1 on starboard")

    def test_the_tide_line(self):
        self.assertEqual(winners.short_tide("0.7 kn towards the north-west, against you*"), "0.7 kn NW, against")
        self.assertEqual(winners.short_tide(None), "n/a")

    def test_a_race_without_a_wind_file(self):
        self.assertEqual(winners.wind_words(dict(kn=None, end=None, deg=123.4)), "Wind speed not known, from 123\u00b0")


if __name__ == "__main__":
    unittest.main()
