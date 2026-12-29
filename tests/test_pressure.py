"""More pressure on one side, found by comparing boats in the same minute. Made-up boats only."""
from types import SimpleNamespace
import unittest

from coach import pressure

REFS, ENDS, KINDS = {1: dict(axis_deg=0.0), 2: dict(axis_deg=0.0)}, {1: (0.0, 5000.0), 2: (0.0, 5000.0)}, {1: "run", 2: "run"}


def race(gain=.001, leg=1, quick=None, cross=0.0, at=lambda n: (n - 5) * 100.0):
    """Ten boats spread over the course, on both gybes for ten minutes. `gain` is m/s for each metre further right; `cross` is a current that helps one gybe only."""
    boats = {f"B{n}": SimpleNamespace(at=lambda t, n=n: ((at(n), 0.0), [])) for n in range(10)}
    blocks = []
    for side in ("port", "starboard"):
        for slot in range(10):
            for n in range(10):
                push = at(n) * (gain + (cross if side == "port" else -cross)) + ((n * 7 + slot * 3) % 5 - 2) * .02
                push += (quick or {}).get(n, 0)
                blocks.append(dict(leg=leg, side=side, slot=slot, sail=f"B{n}", start_us=0, end_us=60, speed_mps=5 + push, progress_mps=4 + push))
    return blocks, boats


def judged(blocks, boats, leg=1):
    found = pressure.sides(blocks, boats, REFS, KINDS, ENDS).get(leg)
    return found, pressure.side(found, .2)


class PressureTest(unittest.TestCase):
    def test_faster_on_the_right_on_both_gybes_is_pressure_on_the_right(self):
        found, side = judged(*race())
        self.assertEqual(side, "right")
        self.assertAlmostEqual(found["speed_kn"], .001 * 505 * pressure.KN, delta=.1)
        self.assertEqual(judged(*race(gain=-.001))[1], "left")

    def test_the_same_speed_everywhere_is_not(self):
        self.assertIsNone(judged(*race(gain=0))[1])

    def test_faster_on_one_gybe_only_is_not(self):
        self.assertIsNone(judged(*race(gain=.0005, cross=.001))[1])

    def test_good_boats_on_one_side_are_not_pressure(self):
        quick = {n: (n - 5) * .1 for n in range(10)}                        # fast boats, always on the right on this leg
        here, boats = race(gain=0, quick=quick)
        there, _ = race(gain=0, quick=quick, leg=2)                         # and as fast on the other run
        self.assertEqual(judged(here, boats)[1], "right")                   # one leg alone can't tell
        self.assertIsNone(judged(here + there, boats)[1])

    def test_boats_near_a_layline_are_not_used(self):
        self.assertIsNone(judged(*race(at=lambda n: 4000.0 + n * 100))[0])


if __name__ == "__main__":
    unittest.main()
