"""V1 to V3 on made-up matched minutes."""
import unittest

from coach import debrief, targets
from coach.debrief_rules import vmg

NAME = "made-up-race-1"


def match(tack, kind="upwind", delta=-.4, speed=-.4, angle=0.0, ours=4.0, seconds=60.0, **more):
    at = dict(upwind=45.0, downwind=140.0)[kind]
    return dict(dict(kind=kind, steady=True, leg=1, tack=tack, seconds=seconds, vmg_delta_kn=delta, speed_delta_kn=speed,
                     angle_delta_deg=angle, vmg_kn=ours, speed_kn=6.0, angle_deg=at, leaders=[dict(sail=s) for s in "ABC"]), **more)


def ask(race, overall=(), **more):
    target = dict(dict(schema_version=targets.SCHEMA, basis="ground", race=NAME, bands=[], race_parts={NAME: dict(compared={
        g: dict(matches=list(m), summary=[]) for g, m in (("race", race), ("overall", overall))})}), **more)
    report = debrief.Report(dict(targets=target), "USA 9252")
    vmg.answer(report)
    for id in vmg.IDS:
        for e in report.result[id]["evidence"]:
            x = target
            for k in e["pointer"].split("/")[1:]:
                x = x[int(k)] if isinstance(x, list) else x[k]
    return report.result


class VmgTest(unittest.TestCase):
    def test_a_clear_loss_in_boat_lengths(self):
        r = ask([match(n, delta=-.4 - .01 * (n % 2)) for n in range(6)])
        # 0.405 kn for 6 minutes is 75 m.
        self.assertTrue(r["V1"]["answer"].startswith("15 BL lost to the race leaders. Our VMG was 4.0 kn"), r["V1"]["answer"])
        self.assertEqual(r["V2"]["how_sure"], "Not enough data")
        self.assertIn("speed. We sailed the same angle and 0.4 kn slower", r["V3"]["answer"])

    def test_groups_stay_apart(self):
        r = ask([match(n) for n in range(4)], [match(n, delta=.4, speed=.4) for n in range(4)])["V1"]["answer"]
        self.assertIn("lost to the race leaders and 10 BL gained on the overall leaders", r)

    def test_level_and_too_few_are_not_claimed(self):
        level = ask([match(n, delta=(-1) ** n * .4) for n in range(6)])
        self.assertIn("No clear gap to the race leaders", level["V1"]["answer"])
        self.assertEqual(level["V3"]["answer"], "No clear VMG gap to explain.")
        self.assertIn("Too few tacks or gybes", ask([match(n % 2) for n in range(6)])["V1"]["answer"])

    def test_angle_can_lose_what_speed_gains(self):
        rows = [match(n, "downwind", delta=-.5 - .01 * (n % 2), speed=.4, angle=-8.0) for n in range(4)]
        self.assertIn("Downwind against the race leaders: angle. We sailed 8° higher and 0.4 kn faster", ask(rows)["V3"]["answer"])
        part = vmg.compare(dict(matches=rows), "downwind")
        self.assertAlmostEqual(part["from_speed"] + part["from_angle"], part["vmg"])
        self.assertGreater(part["from_speed"], 0)

    def test_off_angle_minutes_and_tide_corrected_files_are_left_out(self):
        self.assertEqual(ask([match(n, steady=False) for n in range(6)])["V1"]["how_sure"], "Not enough data")
        r = ask([match(n) for n in range(6)], basis="water")
        self.assertTrue(all(r[i]["how_sure"] == "Not enough data" for i in vmg.IDS))


if __name__ == "__main__":
    unittest.main()
