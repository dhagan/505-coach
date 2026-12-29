"""Page 3 and the list of mistakes must say what the report's own tables say. Made-up numbers only."""
from types import SimpleNamespace
import unittest

from coach import agree, summary


def edge(name, kind="run", deg=0.0, bl=0.0, lost=None, doubt="uneven"):
    return dict(name=name, kind=kind, bl=lost if lost is not None else bl, how=dict(deg=deg, kn=-.6, bl=bl, minutes=5), doubt=doubt)


def leg(title, kind="run", cost=None):
    return dict(leg=int(title[-1]), title=title, kind=kind, side=dict(ours=-100.0, lead=100.0, cost=cost, paid="right" if cost is not None else None))


def race(legs=(), rows=(), edges=(), over=()):
    return SimpleNamespace(legs=list(legs), roundings=lambda: list(rows), edges=lambda: list(edges), overstands=lambda: list(over), sailed=lambda p, kind: summary.sailed(p, kind == "beat"),
                           spot=lambda m: f"{abs(m) / 5.05:.0f} BL {'right' if m > 0 else 'left'}")


def row(names, better, even=False, clash=False):
    return dict(names=names, better=better, even=even, clash=clash)


RULE = dict(answer="", how_sure="Low")


class AgreeTest(unittest.TestCase):
    def test_every_edge_is_judged_on_its_own(self):
        made = race(edges=[edge("Run 1, gybe 1 to 2, port", deg=-6.3, bl=-39, lost=-30), edge("Run 1, the top mark to gybe 1, starboard", deg=-2, bl=-23, lost=-11, doubt="short"),
                           edge("Run 2, gybe 1 to 2, port", deg=-4, bl=16)])
        got = agree.angles(made, "E12", "run", RULE, 2, 5)
        self.assertEqual([l.text for l in got.lines], ["Run 1, gybe 1 to 2, port: 6° higher, 0.6 kn slower, lost 30 BL.", "Run 1, the top mark to gybe 1, starboard: 2° higher, 0.6 kn slower, lost 11 BL."])
        self.assertIn("minute to minute", got.lines[0].why)
        self.assertIn("too few minutes", got.lines[1].why)
        self.assertEqual(got.where[0][:2], ("E12 too high", [("Run 1, gybe 1 to 2, port", -30), ("Run 1, the top mark to gybe 1, starboard", -11)]))   # two losses, not one of 41

    def test_a_clear_edge_is_medium_and_a_small_loss_is_no_mistake(self):
        judge = lambda **e: agree.angles(race(edges=[edge("Run 1, gybe 1 to 2, port", **e)]), "E12", "run", RULE, 2, 5)
        self.assertEqual(judge(deg=-6, bl=-39, doubt=None).sure, "Medium")
        for e in (dict(deg=-6, bl=-4), dict(deg=-1, bl=-40), dict(deg=-6, bl=-39, lost=3)):
            self.assertTrue(judge(**e).text.startswith("No."))

    def test_the_side_is_judged_leg_by_leg_by_what_it_cost(self):
        got = agree.sides(race([leg("Beat 1", "beat", cost=-93), leg("Run 1", cost=7), leg("Run 2")]), 5)
        self.assertEqual([l.wrong for l in got.lines], [True, False])
        self.assertIn("gained about 7 BL", got.text)
        self.assertEqual(got.where, [("E14 beat", [("Beat 1", -93)], True, True)])
        self.assertIsNone(agree.sides(race([leg("Run 1")]), 5))

    def test_each_overstand_is_on_its_own(self):
        got = agree.overstood(race(over=[dict(name="Beat 1, tack 6", extra=11.0, usual=0.0), dict(name="Beat 2, tack 3", extra=6.2, usual=None)]), dict(answer="Yes, 2 times: 17.2 BL extra", how_sure="Medium"))
        self.assertEqual([l.text for l in got.lines], ["Beat 1, tack 6: 11 BL extra, top ten usually 0 on that beat.", "Beat 2, tack 3: 6 BL extra."])

    def test_a_wide_rounding_that_cost_nothing_is_no_mistake(self):
        rule = dict(answer="Yes, at 2 of 4 roundings. Gate 3S: Wide in, 3.8 BL, theirs 2.4 BL. Mark 4: Slow out, 4.9 kn, theirs 7.2 kn. Not everything measured at Mark 1A.", how_sure="Low")
        got = agree.roundings(race(rows=[row("Gate 3S", 1.4), row("Mark 4", -3.0)]), rule)
        self.assertTrue(got.text.startswith("Yes, at 1 of 4 roundings. Mark 4: Slow out"))
        self.assertIn("At Gate 3S you were wide or slow too", got.text)
        self.assertEqual(got.where[0][1], [("Mark 4", None)])
        self.assertTrue(agree.roundings(race(rows=[row("Gate 3S", 1.4), row("Mark 4", 0, even=True)]), rule).text.startswith("No."))
        self.assertIsNone(agree.roundings(race(rows=[row("Gate 3S", -1.4), row("Mark 4", None)]), rule))

    def test_a_gate_mark_the_gps_is_not_sure_of_is_never_a_mistake(self):
        rule = dict(answer="Yes, at 1 of 4 roundings. Gate 3S: Wide out, 4.0 BL, theirs 1.5 BL.", how_sure="Low")
        self.assertEqual(agree.roundings(race(rows=[row("Gate 3S", None, clash=True)]), rule).text, "No.")

    def test_a_few_extra_tacks_are_not_called_the_same(self):
        self.assertEqual(summary.extra_or_same("About the same. Beat 1: 5 tacks, top ten 2."), "Not enough extra to count. Beat 1: 5 tacks, top ten 2.")
        same = "Yes on Beat 1; about the same on Beat 2. Beat 1: 7 tacks, top ten 2. Beat 2: 4 tacks, top ten 4."
        self.assertEqual(summary.extra_or_same(same), same)

    def test_red_for_wrong_and_green_for_right(self):
        self.assertIn('class="lt">Yes</span>, at', summary.verdict("Yes, at 1 of 4"))
        self.assertIn('class="gt">No</span>.', summary.verdict("No. None"))
        self.assertEqual(summary.verdict("Not known"), "Not known")


if __name__ == "__main__":
    unittest.main()
