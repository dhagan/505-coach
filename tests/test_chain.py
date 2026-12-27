"""The chain and the gains, on a made-up fleet that sails straight lines."""
import unittest
from unittest import mock

from coach import chain, gains
from coach.gate import SEC, PathTrack
from coach.lengths import BL

CFG = dict(schema_version="chain-config-1", minimum_known_share=.8)


def part(a, b, side):
    return a * SEC, b * SEC, side, None, 0.0


def turn(a, b, kind="tack"):
    return a * SEC, b * SEC, kind, f"m{a}"


class ChainTest(unittest.TestCase):
    def test_pieces_cover_the_leg_once_and_alternate(self):
        parts = [part(0, 50, "starboard"), part(50, 60, "maneuver"), part(60, 100, "port")]
        got = chain.link(parts, [turn(50, 60)], True, CFG)
        chain.check(got, 0, 100 * SEC)
        self.assertEqual([(p["kind"], p["side"]) for p in got], [("straight", "starboard"), ("tack", None), ("straight", "port")])
        self.assertEqual([p["doubts"] for p in got], [[], [], []])

    def test_doubts(self):
        same = chain.link([part(0, 50, "port"), part(50, 100, "port")], [turn(40, 50)], True, CFG)
        self.assertEqual(same[-1]["doubts"], ["same side after a turn"])
        missed = chain.link([part(0, 40, "port"), part(50, 100, "starboard")], [turn(40, 50, "rounding")], True, CFG)
        self.assertEqual(missed[-1]["doubts"], ["changed side without a turn"])
        mixed = chain.link([part(0, 60, "port"), part(60, 100, "starboard")], [], True, CFG)
        self.assertEqual(mixed[0]["doubts"], ["side not clear"])

    def test_a_turn_the_gps_does_not_settle_is_a_doubt_not_a_turn(self):
        parts, node = [part(0, 60, "port"), part(60, 100, "starboard")], dict(id="b", sail="US", source_id="x")
        found = dict(maneuvers=[dict(sail="US", type="unresolved_turn", phases=None, start_us=58 * SEC, end_us=61 * SEC, id="m1")])
        with mock.patch.object(chain, "sailing", return_value=({3: dict(turn_label="gybe")}, {3: [(node, node, parts, None)]})):
            piece, = chain.analyse(dict(race="R"), found, None, None, None, None, CFG)["pieces"]
        self.assertEqual((piece["kind"], piece["after_turn"]), ("straight", 0))
        self.assertIn(chain.TURN_MISSED[2], piece["doubts"])

    def test_turns_are_cut_to_the_leg_and_never_overlap(self):
        got = chain.link([part(10, 100, "port")], [turn(0, 20, "rounding"), turn(40, 60), turn(55, 70), turn(95, 120, "rounding")], True, CFG)
        chain.check(got, 10 * SEC, 100 * SEC)
        self.assertEqual([p["kind"] for p in got], ["rounding", "straight", "tack", "tack", "straight", "rounding"])
        with self.assertRaises(ValueError):
            chain.check(got[1:], 10 * SEC, 100 * SEC)


def path(speed, late=0, end=1000.0, base=0.0):
    """North at a steady speed, a fix every 5 s."""
    last = int(late + (end - base) / speed)
    rows = [(t * SEC, (0.0, base + (t - late) * speed), t, True) for t in range(0, last + 20, 5)]
    return PathTrack(rows, [True] * (len(rows) - 1), "x")


class GainsTest(unittest.TestCase):
    def fleet(self, leg, us, starts=None, marks=None, base=0.0):
        boats = dict(US=path(us, base=base), A=path(5.0), B=path(5.0), C=path(5.0))
        ends = dict(US=(1000 - base) / us, A=200, B=200, C=200)
        pieces = []
        for s in boats:
            cuts = [0, round(ends[s] * SEC * .4), round(ends[s] * SEC)]
            if s != "US":
                cuts = [cuts[0], cuts[2]]
            pieces += [dict(id=f"{s}/{a}", sail=s, leg=leg, kind="straight", side="port", start_us=a, end_us=b, sailing="beat") for a, b in zip(cuts, cuts[1:])]
        cohorts = dict(race=[dict(tracker_sail=s, race_rank=i + 1) for i, s in enumerate("ABC")])
        return gains.compare(dict(pieces=pieces), {leg: dict(turn_label="tack", axis_deg=0.0)}, gains.top(cohorts, 10), boats, marks or {},
                             dict(minimum_group=3))

    def test_pieces_add_up_to_the_leg(self):
        legs, rows = self.fleet(2, 4.0)
        us = next(l for l in legs if l["sail"] == "US")
        mine = [r for r in rows if r["id"].startswith("US")]
        self.assertAlmostEqual(sum(r["bl"] for r in mine), us["total_bl"])
        self.assertAlmostEqual(us["total_bl"], -50 * 4 / BL, places=3)               # 250 s against 200, at our 4 m/s
        self.assertAlmostEqual(mine[0]["bl"] / us["total_bl"], .4, places=2)
        self.assertTrue(all(r["agree"] == 1 for r in mine))

    def test_the_first_leg_starts_where_the_boat_did(self):
        legs, _ = self.fleet(1, 5.0, base=0.0)
        us = next(l for l in legs if l["sail"] == "US")
        self.assertAlmostEqual(us["start_bl"], 0)
        self.assertAlmostEqual(us["total_bl"], 0, places=3)

    def test_codes(self):
        self.assertEqual(gains.code(dict(angle_deg=-3, speed_mps=.2), "beat"), "HF")
        self.assertEqual(gains.code(dict(angle_deg=3, speed_mps=-.2), "beat"), "LS")
        self.assertEqual(gains.code(dict(angle_deg=-3, speed_mps=.2), "run"), "DF")
        self.assertEqual(gains.code(dict(angle_deg=1, speed_mps=.05), "run"), "")
        self.assertEqual(gains.code(None, "beat"), "")


if __name__ == "__main__":
    unittest.main()
