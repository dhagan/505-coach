import json
import tempfile
import unittest
from math import pi, sin
from pathlib import Path

from coach import maneuvers, tacks
from coach.gate import SEC
from test_maneuvers import event_graph, track

BEAT_S, RUN_S = 1200, 600


def swing(t):
    return 8 * sin(2 * pi * t / BEAT_S)


def boat(offset, port, starboard, drop=()):
    """North beat then south run, changing side every 150 s; wind is from the north."""
    beat = [((45 + port(t) if ((t + offset) // 150) % 2 else 315 + starboard(t)) % 360, 3, 3)
            for t in range(0, BEAT_S, 3)]
    run = [(225 if ((t + offset) // 150) % 2 else 135, 6, 3) for t in range(0, RUN_S, 3)]
    return track(beat + [(270, 4, 3)] + run, drop=drop)


def race(port=swing, starboard=swing, drop=()):
    paths = {f"USA {n}": boat(n * 25, port, starboard, drop if n == 1 else ()) for n in range(1, 13)}
    times = dict.fromkeys(paths, [0, BEAT_S + 1.5, BEAT_S + 3 + RUN_S])
    graph = event_graph(paths, times)
    found = maneuvers.analyse(graph, paths, maneuvers.read_config()[0])
    return tacks.analyse(graph, found, paths, tacks.read_config()[0])


class TacksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = race()

    def legs(self, result, leg):
        return [x for x in result["boat_legs"] if x["leg"] == leg]

    def test_sides_follow_the_wind(self):
        self.assertEqual([tacks.side_of(d, k) for k in ("tack", "gybe") for d in (-45, 45)],
                         ["starboard", "port", "port", "starboard"])

    def test_side_limit_shrinks_only_between_close_courses(self):
        path, cfg = track([(192, 3, 60)]), tacks.read_config()[0]
        def part(half):
            ref = dict(turn_label="gybe", axis_deg=180, modes_deg=[180 - half, 180 + half])
            return {p[2] for p in tacks.pieces(path, 0, 60 * SEC, ref, [], cfg)}
        self.assertEqual([part(h) for h in (25, 37.5, 50)], [{"starboard"}, {"unknown"}, {"unknown"}])

    def test_time_adds_up_and_both_sides_are_found(self):
        for leg, length in ((1, BEAT_S + 1.5), (2, RUN_S + 1.5)):
            for x in self.legs(self.result, leg):
                self.assertAlmostEqual(sum(x["seconds"].values()), length)
                self.assertGreater(min(x["seconds"]["port"], x["seconds"]["starboard"]), 100)
        self.assertEqual([x["kind"] for x in self.result["legs"]], ["beat", "run"])

    def test_known_swing_is_recovered(self):
        shift = self.result["legs"][0]["shift"]
        self.assertEqual(shift["status"], "supported")
        self.assertGreater(shift["agreement"], .9)
        for p in shift["points"][1:-1]:
            self.assertLess(abs(p["axis_offset_deg"] - swing(p["utc_us"] / SEC)), 2)

    def test_same_shift_heads_one_tack_and_lifts_the_other(self):
        # The wind goes right in the first half (lifting starboard) and left in the second.
        seen = set()
        for x in self.legs(self.result, 1):
            for t in x["tacks"]:
                self.assertAlmostEqual(sum(t["state_seconds"].values()), t["seconds"])
                self.assertEqual(sum(b - a for a, b, _ in t["segments"]) / SEC, t["seconds"])
                middle = (t["start_us"] + t["end_us"]) / 2 / SEC
                if abs(swing(middle)) < 6 or t["seconds"] < 100:
                    continue
                expected = "lift" if (swing(middle) > 0) == (t["side"] == "starboard") else "header"
                self.assertEqual(t["state"], expected)
                seen.add((t["side"], expected))
        self.assertEqual(len(seen), 4)

    def test_no_header_is_claimed_without_agreement(self):
        # Both sides point lower together: a change of angle, not of wind direction.
        for result in (race(starboard=lambda t: -swing(t)), race(port=lambda t: 0, starboard=lambda t: 0)):
            shift = result["legs"][0]["shift"]
            self.assertEqual(shift["status"], "unsupported")
            self.assertIn("did not swing together", shift["reason"])
            self.assertEqual({t["state"] for x in self.legs(result, 1) for t in x["tacks"]}, {"unknown"})

    def test_runs_never_claim_headers(self):
        self.assertEqual({t["state"] for x in self.legs(self.result, 2) for t in x["tacks"]}, {"unknown"})

    def test_gap_is_unknown_time_not_a_side(self):
        x = self.legs(race(drop=range(100, 120)), 1)[0]
        self.assertGreaterEqual(x["seconds"]["unknown"], 60)
        self.assertAlmostEqual(sum(x["seconds"].values()), BEAT_S + 1.5)

    def test_invalid_configuration_is_rejected(self):
        good = json.loads(tacks.DEFAULTS.read_text())
        for change in (dict(extra=1), dict(minimum_side_deg=95), dict(header_threshold_deg=0),
                       dict(shift_minimum_agreement=2), dict(full_limits_separation_deg=200)):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "c.json"
                path.write_text(json.dumps({**good, **change}))
                with self.subTest(change), self.assertRaises(ValueError):
                    tacks.read_config(path)


if __name__ == "__main__":
    unittest.main()
