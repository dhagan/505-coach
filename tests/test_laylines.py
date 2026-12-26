import json
import tempfile
import unittest
from math import atan2, degrees, hypot
from pathlib import Path

from coach import laylines, maneuvers, tacks
from coach.gate import SEC
from test_maneuvers import event_graph, track

SPEED, SIDE_S = 3, 600                    # every boat needs 600 s on each tack to reach the mark
MARK = (0.0, 2 * SPEED * SIDE_S * .5 ** .5)
RUN = [(225 if (t // 150) % 2 else 135, 6, 3) for t in range(0, 600, 3)]


class Mark:
    def at(self, t):
        return MARK, [0]


def ordinary(first, side):
    """150 s tacks after a first one of `first` seconds, ending at the mark."""
    left, steps, seconds = {45: SIDE_S, 315: SIDE_S}, [], first
    while any(left.values()):
        go = min(seconds, left[side])
        if go:
            steps.append((side, SPEED, go))
            left[side] -= go
        side, seconds = 360 - side, 150
    return steps


def overstander(late):
    """One long port tack held `late` seconds past the layline, then straight to the mark."""
    x = y = (SIDE_S + late) * SPEED * .5 ** .5
    direct = hypot(MARK[0] - x, MARK[1] - y)
    return [(45, SPEED, SIDE_S + late), (degrees(atan2(MARK[0] - x, MARK[1] - y)) % 360, SPEED, round(direct / 9) * 3)]


def fleet(subject):
    """A fleet that sails to the mark and back, with one boat of our choosing."""
    beats = {f"USA {n}": ordinary(30 + 9 * n, 45 if n % 2 else 315) for n in range(2, 18)}
    beats["USA 1"] = subject
    paths = {s: track(b + [(270, 4, 3)] + RUN) for s, b in beats.items()}
    top = {s: sum(x[2] for x in b) for s, b in beats.items()}
    graph = event_graph(paths, {s: [0, t + 1.5, t + 603] for s, t in top.items()})
    for n in graph["nodes"]:
        if n["type"] == "control_point":
            n["marks"] = [n["name"]]
    found = maneuvers.analyse(graph, paths, maneuvers.read_config()[0])
    group = [dict(tracker_sail=s) for s in sorted(paths)]
    return graph, found, dict(race=group, overall=group[:5]), paths, {"Top": Mark()}, tacks.read_config()[0]


def race(subject):
    result = laylines.analyse(*fleet(subject), laylines.read_config()[0])
    return result, next(x for x in result["boat_legs"] if x["sail"] == "USA 1")


class LaylinesTest(unittest.TestCase):
    def test_split_along_the_two_courses(self):
        # Mark due north; sailing 045 with 315 to come. Level with the line, short of it, past it.
        for east, past in ((100, 0), (50, -50 * 2 ** .5 / 2), (150, 50 * 2 ** .5 / 2)):
            got, _ = laylines.past_layline((-east, 100), 45, 315)
            self.assertAlmostEqual(got, past)
        self.assertAlmostEqual(laylines.past_layline((-100, 100), 45, 315)[1], 100 * 2 ** .5)

    def test_known_overstand_is_timed_and_measured(self):
        late = 60
        result, me = race(overstander(late))
        first = me["tacks"][0]
        self.assertEqual((first["status"], me["overstood"]), ("overstood", 1))
        self.assertAlmostEqual(first["overstood_s"], late, delta=6)
        self.assertAlmostEqual(first["past_m"], late * SPEED, delta=20)
        direct = hypot(SIDE_S * SPEED, late * SPEED)
        self.assertAlmostEqual(me["extra_m"], late * SPEED + direct - SIDE_S * SPEED, delta=20)
        self.assertAlmostEqual(me["extra_s"], me["extra_m"] / SPEED, delta=1)
        self.assertLess(first["clear_s"], first["overstood_s"])
        self.assertLess(first["ordinals"][0], first["ordinals"][1])
        self.assertIsNone(first["cause"])                  # no clear shift, so no cause is offered
        race_row = next(t for t in result["typical"] if t["cohort"] == "race")
        self.assertEqual(race_row["boats_overstood"], 1)

    def test_tacking_on_or_before_the_line_is_not_an_overstand(self):
        for steps in (overstander(0), ordinary(75, 45)):
            _, me = race(steps)
            self.assertEqual((me["overstood"], me["short"], me["extra_m"]), (0, 0, 0))
            self.assertGreater(me["judged"], 0)

    def test_small_overstand_is_kept_but_not_counted(self):
        _, me = race(overstander(9))
        self.assertIn(me["tacks"][0]["status"], ("possible", "short"))
        self.assertEqual((me["overstood"], me["overstood_s"]), (0, 0))

    def test_repeats_exactly(self):
        self.assertEqual(*(json.dumps(race(overstander(60))[0]) for _ in range(2)))

    def test_late_shift_is_told_apart_from_steady_courses(self):
        path = type("P", (), {"at": lambda self, t: ((100.0, 0.0), [0])})()
        mark = type("M", (), {"at": lambda self, t: ((0.0, 100.0), [0])})()
        # On 315 the wind is to starboard, so a clockwise turn is a lift and gives room to spare.
        steady, turned = lambda t: (315, 45), lambda t: (315 + 10 * t, 45 + 10 * t)
        self.assertFalse(laylines.shift_gave_room(path, mark, 0, 1, steady))
        self.assertTrue(laylines.shift_gave_room(path, mark, 0, 1, turned))
        self.assertFalse(laylines.shift_gave_room(path, mark, 0, 1, lambda t: (315 - 10 * t, 45 - 10 * t)))

    def test_a_swing_never_charges_more_than_was_sailed_past_the_line(self):
        class Swinging:
            """The other tack points 40 degrees higher from 106 s, which throws the layline back."""
            def at(self, t, side):
                return 45.0 if side == "port" else -45.0 if t < 106 * SEC else -5.0
        path = track([(45, 3, 120)], start=(-150.0, 0.0))
        parts = [(a, b, "port", 45.0, 9.0) for a, b in zip(path.times, path.times[1:])]
        mark = type("M", (), {"at": lambda self, t: ((0.0, 350.0), [0])})()
        t = laylines.judge_tack(path, mark, parts, False, 0.0, Swinging(), {}, dict(port=2.0, starboard=2.0), False,
                                laylines.read_config()[0])
        self.assertEqual(t["status"], "overstood")
        self.assertLessEqual(t["sailed_past_m"], 3 * t["overstood_s"] + 1e-6)
        self.assertGreater(t["past_m"], t["sailed_past_m"])            # the line moved, not the boat
        self.assertAlmostEqual(t["extra_m"], 2 * t["sailed_past_m"])

    def test_missing_fleet_courses_are_unknown(self):
        fleet = laylines.FleetCourses([dict(utc_us=t * SEC, port_offset_deg=40.0 + t, starboard_offset_deg=-45.0)
                                       for t in (0, 60, 300)], 60 * SEC)
        self.assertEqual(fleet.at(30 * SEC, "port"), 70)
        for t in (-1, 100, 301):
            self.assertIsNone(fleet.at(t * SEC, "port"))

    def test_config_rejects_bad_values(self):
        cfg = laylines.read_config()[0]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"short_overstand_lengths": 0}, {"short_overstand_lengths": True}, {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**cfg, **change}))
                with self.assertRaises(ValueError):
                    laylines.read_config(p)


if __name__ == "__main__":
    unittest.main()
