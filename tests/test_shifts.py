import json
import tempfile
import unittest
from pathlib import Path

from coach import shifts
from coach.gate import SEC


def tack(n, side, *segments):
    """`segments` are (start second, end second, state)."""
    seconds = dict.fromkeys(("header", "lift", "average", "unknown"), 0.0)
    for a, b, state in segments:
        seconds[state] += b - a
    return dict(tack=n, side=side, start_us=segments[0][0] * SEC, end_us=segments[-1][1] * SEC, state_seconds=seconds,
                segments=[[a * SEC, b * SEC, s] for a, b, s in segments])


def points(values):
    return [dict(utc_us=60 * i * SEC, axis_offset_deg=v) for i, v in enumerate(values)]


class ShiftsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = shifts.read_config()[0]

    def test_wait_runs_from_the_header_to_the_tack(self):
        spells, turns = shifts.answers([
            tack(1, "port", (0, 100, "average"), (100, 160, "header")),
            tack(2, "starboard", (165, 200, "lift"), (200, 240, "header"), (240, 300, "average")),
            tack(3, "port", (305, 400, "header"))], self.cfg)
        self.assertEqual([(s["tack"], s["wait_s"], s["headed_s"], s["ended"]) for s in spells],
                         [(1, 60, 60, "tacked"), (2, 100, 40, "header_ended"), (3, 95, 95, "mark")])
        self.assertEqual([t["onto"] for t in turns], ["lift", "header"])

    def test_short_headers_are_ignored_and_gaps_stay_unknown(self):
        spells, turns = shifts.answers([
            tack(1, "port", (0, 50, "average"), (50, 60, "header")),
            tack(2, "starboard", (60, 90, "header"), (90, 95, "unknown")),
            tack(3, "port", (95, 200, "unknown"))], self.cfg)
        self.assertEqual([(s["tack"], s["ended"]) for s in spells], [(2, "unknown")])
        self.assertEqual([t["onto"] for t in turns], ["header", "unknown"])

    def test_drift_and_swings_are_told_apart(self):
        drift = shifts.pattern(points([5 - .5 * i for i in range(21)]), self.cfg)
        self.assertEqual(drift["kind"], "drift")
        self.assertAlmostEqual(drift["drift_deg"], -10)
        self.assertAlmostEqual(drift["swing_deg"], 0)
        self.assertEqual(shifts.pattern(points([5, -5] * 10), self.cfg)["kind"], "mixed")
        self.assertEqual(shifts.pattern(points([1.0] * 10), self.cfg)["kind"], "mixed")

    def test_unsupported_wind_gives_no_answers(self):
        legs = [dict(leg=1, kind="beat", shift=dict(status="unsupported", reason="not clear", points=[])),
                dict(leg=3, kind="run", shift=dict(status="unsupported", reason="beats only", points=[])),
                dict(leg=4, kind="beat", shift=dict(status="supported", reason=None, points=points(range(9))))]
        boats = [dict(sail=f"USA {i}", source_id="x", leg=leg, leg_id="l",
                      tacks=[tack(1, "port", (0, 60 + i, "header")), tack(2, "starboard", (70, 200, "lift"))])
                 for i in range(5) for leg in (1, 4)]
        cohorts = dict(race=[dict(tracker_sail=f"USA {i}") for i in range(5)], overall=[dict(tracker_sail="USA 1")])
        r = shifts.analyse(dict(schema_version=shifts.TACKS_SCHEMA, race="R1", legs=legs, boat_legs=boats), cohorts, self.cfg)
        self.assertEqual([(x["leg"], x["status"]) for x in r["legs"]], [(1, "unsupported"), (4, "supported")])
        self.assertEqual({x["leg"] for x in r["boat_legs"]}, {4})
        by = {t["group"]: t for t in r["typical"]}
        self.assertEqual((by["race"]["wait_s"], by["race"]["onto"]["lift"]), (62, 5))
        self.assertEqual((by["overall"]["wait_s"], by["overall"]["header_share"]), (None, None))   # one boat is too few

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"minimum_header_s": 0}, {"drift_share": 1.2}, {"minimum_group": "3"}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    shifts.read_config(p)


if __name__ == "__main__":
    unittest.main()
