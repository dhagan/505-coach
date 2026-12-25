import json
import tempfile
import unittest
from pathlib import Path

from coach import timesplit
from coach.legs import SCHEMA as LEGS
from coach.turncost import SCHEMA as TURNS


def made(boats, turns=()):
    """`boats` maps a sail to (seconds, metres, coverage) on leg 1; `turns` are (sail, seconds or None)."""
    nodes = []
    for s, (seconds, metres, share) in boats.items():
        nodes += [dict(id=s, type="boat", sail=s, source_id="x"),
                  dict(id=f"{s}/leg/1", type="leg", leg=1, elapsed_s=seconds, supported_distance_m=metres, supported_fraction=share)]
    cohorts = {n: [dict(tracker_sail=s) for s in boats] for n in ("race", "overall")}
    lost = [dict(leg_id=f"{s}/leg/1", lost_s=v, status="unknown" if v is None else "measured") for s, v in turns]
    return dict(schema_version=LEGS, race="R", nodes=nodes), dict(schema_version=TURNS, turns=lost), cohorts


class TimeSplitTest(unittest.TestCase):
    def setUp(self):
        self.cfg = timesplit.read_config()[0]
        self.fleet = {f"T{i}": (100 + i, 400, 1.0) for i in range(5)}

    def rows(self, boats, turns=()):
        return {r["sail"]: r for r in timesplit.analyse(*made(boats, turns), self.cfg)["boat_legs"] if r["group"] == "race"}

    def test_parts_add_up_and_swap_sign(self):
        a = dict(elapsed_s=130, turns_s=12, metres=520)
        b = dict(elapsed_s=101, turns_s=3, metres=410)
        x, y = timesplit.split(a, b), timesplit.split(b, a)
        self.assertAlmostEqual(sum(x.values()), 29)
        for k in x:
            self.assertAlmostEqual(x[k], -y[k])

    def test_each_cause_is_found_alone(self):
        me = lambda **k: {**dict(elapsed_s=100, turns_s=0, metres=400), **k}
        for cause, other in (("turns", me(elapsed_s=110, turns_s=10)), ("distance", me(elapsed_s=110, metres=440)),
                             ("speed", me(elapsed_s=110))):
            got = timesplit.split(other, me())
            self.assertAlmostEqual(got[cause], 10)
            self.assertTrue(all(abs(v) < 1e-9 for k, v in got.items() if k != cause))

    def test_low_and_fast_is_distance_given_back_as_speed(self):
        r = self.rows({**self.fleet, "ME": (102, 440, 1.0)})["ME"]
        self.assertAlmostEqual(r["gap_s"], 0)
        self.assertAlmostEqual(r["further_m"], 40)
        self.assertGreater(r["parts"]["distance"]["seconds"], 9)
        self.assertLess(r["parts"]["speed"]["seconds"], -9)
        self.assertAlmostEqual(sum(p["seconds"] for p in r["parts"].values()), r["gap_s"])

    def test_boat_is_left_out_of_its_own_group_and_thin_groups_abstain(self):
        self.assertEqual(self.rows(self.fleet), {})
        rows = self.rows({**self.fleet, "ME": (110, 400, 1.0)})
        self.assertNotIn("ME", rows["ME"]["boats"])

    def test_gaps_in_gps_leave_the_boat_out(self):
        rows = self.rows({**self.fleet, "T9": (100, 400, 1.0), "ME": (110, 380, .9)})
        self.assertNotIn("ME", rows)
        self.assertNotIn("ME", rows["T9"]["boats"])

    def test_unmeasured_turns_are_counted_not_guessed(self):
        r = self.rows({**self.fleet, "ME": (110, 400, 1.0)}, [("ME", 4), ("ME", None), ("T0", None)])["ME"]
        self.assertEqual((r["turns"], r["unmeasured_turns"], r["others_unmeasured"]), (2, 1, 1))
        self.assertAlmostEqual(r["parts"]["turns"]["seconds"], 4)

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"minimum_coverage": 1.1}, {"minimum_group": 1}, {"clear_errors": 0}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    timesplit.read_config(p)


if __name__ == "__main__":
    unittest.main()
