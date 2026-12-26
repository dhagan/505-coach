import re
import unittest

from coach import debrief, target_card, targets
from tests.test_targets import block, race, report


def event(races=3, gps=True):
    """Three made-up races: four leaders and us, port and starboard at 44 to 50 degrees."""
    events = []
    for n in range(races):
        rows = []
        for slot in range(24):
            angle, side, tack = 44.0 + 2 * (slot % 4), "port" if slot % 8 < 4 else "starboard", slot // 4
            for i, sail in enumerate(["USA 9252", *"ABCD"]):
                rows.append(block(sail, slot, side, angle, 3 + .02 * (angle - 44) + .1 * i, 1.8 if i == 0 else 2 + .001 * slot, tack=tack))
        events.append((f"made-up-race-{n + 1}", *race(rows, gps=gps and n > 0)))
    return targets.build(events, [report(s, 12) for s in range(0, 25, 3)])


class CardTest(unittest.TestCase):
    def test_same_input_gives_identical_card(self):
        self.assertEqual(target_card.render(event()), target_card.render(event()))

    def test_marker_table_and_trade_off_read_the_same_target(self):
        result = event()
        html = target_card.render(result)
        for b in result["groups"]["overall"]["bands"]:
            t = b["reference"]
            x, y = target_card.place(t["angle_deg"], t["speed_kn"], b["side"], (340, 330, 300 / 8))
            self.assertIn(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6"', html)
            self.assertIn(f"{t['angle_deg']:.0f}° {t['speed_kn']:.1f} / {t['vmg_kn']:.2f}", html)
            self.assertEqual(targets.interpolate(b["curves"], t["angle_deg"]), t)

    def test_unsupported_cells_are_dashes_and_reaching_is_refused(self):
        html = target_card.render(event())
        self.assertIn("No targets for reaching", html)
        row = re.search(r"<tr><td class=l>12 kn</td>.*?</tr>", html)[0]
        self.assertEqual(row.count("<td>–</td>"), 4)            # nothing sailed downwind

    def test_no_best_angle_and_gps_groups_are_stated(self):
        html = target_card.render(event())
        self.assertIn("None can be named", html)
        self.assertIn("Provisional: 2 of 3 races have no published result", html)

    def test_one_race_and_unknown_race(self):
        result = event()
        html = target_card.render(result, ["made-up-race-2"])
        self.assertIn("Race 2: what its leaders sailed", html)
        self.assertNotIn("Race 1: what", html)
        with self.assertRaises(ValueError):
            target_card.render(result, ["made-up-race-9"])

    def test_text_is_escaped(self):
        result = event()
        result["station"] = "<script>"
        self.assertNotIn("<script>", target_card.render(result))


class AnswerTest(unittest.TestCase):
    def answers(self, target):
        return {r["id"]: r for r in debrief.build({"targets": target})["rows"] if r["id"][0] == "P"}

    def test_answers_are_short_low_confidence_and_evidence_resolves(self):
        view = targets.for_race(event(), "made-up-race-2")
        rows = self.answers(view)
        for r in rows.values():
            self.assertEqual(r["how_sure"], "Low")
            self.assertLess(len(r["answer"].split()), 70)
            for e in r["evidence"]:
                x = view
                for k in e["pointer"].split("/")[1:]:
                    x = x[int(k)] if isinstance(x, list) else x[k]
        self.assertIn("Upwind in 12 kn", rows["P1"]["answer"])
        self.assertIn("lost", rows["P3"]["answer"])
        self.assertIn("GPS order, provisional", rows["P3"]["how_we_know"])
        self.assertIn("race left out", rows["P4"]["answer"])

    def test_one_race_alone_says_it_was_not_tested(self):
        rows = self.answers(event(1))
        self.assertIn("No other race to test it on", rows["P4"]["answer"])

    def test_no_wind_station_leaves_targets_out_but_still_matches(self):
        s, c = race([block("USA 9252", n, progress=1.0, tack=n) for n in range(4)] + [block(b, n) for n in range(4) for b in "ABC"])
        rows = self.answers(targets.build([("race-1", s, c)], []))
        self.assertEqual(rows["P1"]["how_sure"], "Not enough data")
        self.assertIn("station wind", rows["P1"]["how_we_know"])
        self.assertIn("Upwind port: lost", rows["P3"]["answer"])

    def test_old_or_missing_targets_say_so(self):
        for target in ({}, {"schema_version": "empirical-targets-1"}):
            self.assertIn("not been built", self.answers(target)["P1"]["how_we_know"])


if __name__ == "__main__":
    unittest.main()
