import unittest

from coach import debrief, target_card, targets
from tests.test_targets import part

NAMES = ("made-up-race-1", "made-up-race-2", "made-up-race-3")


def event(basis="ground", **more):
    return targets.assemble([part(n, basis) for n in NAMES], tide=basis == "water", **more)


class CardTest(unittest.TestCase):
    def test_same_input_gives_identical_card_with_the_event_page_first(self):
        html = target_card.render(event("water", race=NAMES[1]))
        self.assertEqual(html, target_card.render(event("water", race=NAMES[1])))
        self.assertLess(html.index("Fleet targets · event"), html.index("Fleet targets · race 2"))
        self.assertLess(html.index("Fleet targets · race 2"), html.index("<details>"))
        self.assertNotIn("Fleet targets · race 1", html)

    def test_front_shows_the_targets_numbers(self):
        d = event("water")
        html, both = target_card.render(d), d["bands"][0]["upwind"]["both"]
        for text in (f"{both['abs_angle_deg']:.0f}°", f"{both['speed_kn']:.1f} kn", f"VMG {both['vmg_kn']:.1f} kn", f"tack {both['turn_angle_deg']:.0f}°", ">L</sup>",
                     "pinch", "foot", "pays: S", "no target in this wind", "through the water, tide model removed"):
            self.assertIn(text, html)

    def test_the_polar_goes_through_the_target(self):
        d = event()
        t = d["bands"][0]["upwind"]["sides"]["port"]
        top = max(v for s in d["bands"][0]["upwind"]["sides"].values() for _, v in s["curve"])
        x, y = target_card.place(t["abs_angle_deg"], t["speed_kn"], "port", (320, 320, 290 / (int(top // 2 + 1) * 2)))
        self.assertIn(f'cx="{x:.1f}" cy="{y:.1f}"', target_card.polar(d["bands"]))

    def test_each_basis_is_named_and_a_missing_tide_file_is_said_loudly(self):
        html = target_card.render(event())
        self.assertIn("over the ground, tide included", html)
        self.assertNotIn("through the water", html)
        self.assertNotIn("NO TIDE FILE", html)
        lost = target_card.render(targets.assemble([part(NAMES[0], missing=True)], NAMES[0], tide=True))
        self.assertIn("NO TIDE FILE", lost)
        self.assertNotIn("through the water", lost)

    def test_unknown_race_and_escaping(self):
        d = event()
        with self.assertRaises(ValueError):
            target_card.render(d, ["made-up-race-9"])
        d["station"] = "<script>"
        self.assertNotIn("<script>", target_card.render(d))


class AnswerTest(unittest.TestCase):
    def answers(self, target):
        return {r["id"]: r for r in debrief.build({"targets": target})["rows"] if r["id"][0] == "P"}

    def test_answers_are_short_over_the_ground_and_their_evidence_exists(self):
        d = event(race=NAMES[1])
        rows = self.answers(d)
        for r in rows.values():
            self.assertIn(r["how_sure"], ("Low", "Medium", "High"))
            self.assertLess(len(r["answer"].split()), 80)
            self.assertIn("over the ground", r["how_we_know"])
            for e in r["evidence"]:
                x = d
                for k in e["pointer"].split("/")[1:]:
                    x = x[int(k)] if isinstance(x, list) else x[k]
        self.assertIn("Upwind in 12 kn: 48° at", rows["P1"]["answer"])
        self.assertIn("lengths a minute", rows["P2"]["answer"])
        self.assertIn("Upwind port: lost", rows["P3"]["answer"])
        self.assertIn("GPS order, provisional", rows["P3"]["how_we_know"])
        self.assertIn("race left out", rows["P4"]["answer"])

    def test_tide_corrected_targets_never_reach_the_debrief(self):
        for r in self.answers(event("water", race=NAMES[1])).values():
            self.assertEqual(r["how_sure"], "Not enough data")
            self.assertIn("only uses speeds over the ground", r["how_we_know"])

    def test_one_race_is_untested(self):
        rows = self.answers(targets.assemble([part(NAMES[0])], NAMES[0]))
        self.assertIn("No other race to test it on", rows["P4"]["answer"])

    def test_old_or_missing_targets_say_so(self):
        for target in ({}, {"schema_version": "empirical-targets-2"}):
            self.assertIn("not been built", self.answers(target)["P1"]["how_we_know"])


if __name__ == "__main__":
    unittest.main()
