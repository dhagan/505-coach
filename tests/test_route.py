"""The estimated fastest route, on made-up boats only."""
from math import cos, hypot, radians, sin
from types import SimpleNamespace
import unittest

from coach import route

S = route.SEC
LEADERS = ["B0", "B1", "B2"]


def fleet(speed=lambda x: 3.0, wide=range(-6, 7), pace=lambda n: 1.0):
    """Boats spread across a beat to a mark 1,000 m to windward. Each sails both tacks at 45 degrees, faster where `speed` says."""
    pieces, boats, n = [], {}, 0
    for across in wide:
        for up in range(0, 1000, 150):
            for side, way in (("port", 1), ("starboard", -1)):
                name, v = f"B{n}", speed(across * 100.0) * pace(n)
                east, north = way * v * sin(radians(45)), v * cos(radians(45))
                boats[name] = SimpleNamespace(at=lambda t, a=across * 100.0, u=float(up), e=east, m=north: ((a + e * ((t / S) % 40 - 20), u + m * ((t / S) % 40 - 20)), []))
                pieces += [dict(leg=1, kind="straight", side=side, sail=name, start_us=k * 40 * S, end_us=(k * 40 + 39) * S) for k in range(20)]
                n += 1
    return pieces, boats


def found(pieces, boats, leaders=None):
    speeds = route.Speeds(route.paced(route.readings(pieces, 1, boats), LEADERS))
    return speeds, route.quickest(speeds, (0.0, 0.0), 0.0, [(0.0, 1000.0)], route.TURN["beat"], route.Followed(route.readings(pieces, 1, boats), leaders or list(boats)))


class RouteTest(unittest.TestCase):
    def test_even_wind_takes_as_long_as_the_distance_says(self):
        _, (seconds, way, turns) = found(*fleet())
        self.assertAlmostEqual(seconds, 1000 / (3 * cos(radians(45))), delta=45)
        self.assertGreaterEqual(turns, 1)
        self.assertEqual(way[0], (0.0, 0.0))
        self.assertEqual(way[-1], (0.0, 1000.0))

    def test_it_goes_where_the_boats_were_faster(self):
        for side in (1, -1):
            _, (_, way, _) = found(*fleet(speed=lambda x: 3.0 + side * x / 400))
            self.assertGreater(side * sum(x for x, _ in way), 0)

    def test_it_follows_the_leaders_where_the_other_side_is_only_a_little_faster(self):
        pieces, boats = fleet(speed=lambda x: 3.0 + x / 4000)
        left = [s for s, b in boats.items() if b.at(20 * S)[0][0] <= -100]
        side = lambda who: sum(x for x, _ in found(pieces, boats, who)[1][1])
        self.assertGreater(side(None), 0)
        self.assertLess(side(left), 0)

    def test_the_pull_of_the_leaders_fades_the_further_behind_we_began(self):
        self.assertEqual([route.pull(s) for s in (0, 100, 200, 900)], [1.5, 1.25, 1, 1])

    def test_it_does_not_go_where_too_few_boats_sailed(self):
        self.assertIsNone(found(*fleet(wide=range(5, 8)))[1])

    def test_a_boat_in_poor_wind_all_leg_is_not_taken_for_a_slow_boat(self):
        speeds, _ = found(*fleet(speed=lambda x: 3.0 + x / 600))
        self.assertGreater(hypot(*speeds.at(True, 300.0, 500.0, 450.0)) - hypot(*speeds.at(True, 300.0, -500.0, 450.0)), 1.2)      # 1.67 in truth

    def test_everyone_is_brought_to_the_pace_of_the_quickest_leaders(self):
        pieces, boats = fleet(pace=lambda n: 1.0 if n < 3 else .8)
        speeds, _ = found(pieces, boats)
        self.assertAlmostEqual(hypot(*speeds.at(True, 300.0, 0.0, 450.0)), 3.0, delta=.25)

    def test_no_route_is_given_when_we_were_quicker_or_have_no_gps(self):
        pieces, boats = fleet()
        boats["US"] = SimpleNamespace(at=lambda t: ((0.0, 0.0), []))
        for s in LEADERS:
            boats[s] = SimpleNamespace(at=lambda t, real=boats[s].at: ((0.0, 1000.0), []) if t == 999 * S else real(t))
        legs = lambda took: [dict(leg=1, sail="US", begin_us=1, end_us=took and took * S)] + [dict(leg=1, sail=s, begin_us=0, end_us=999 * S) for s in LEADERS]
        go = lambda took: route.fastest(pieces, legs(took), 1, "beat", "US", LEADERS, boats)
        self.assertIsNone(go(900)[1])
        self.assertEqual(go(100), (None, "you sailed it as fast as our estimate"))
        self.assertIsNone(go(None)[0])


if __name__ == "__main__":
    unittest.main()
