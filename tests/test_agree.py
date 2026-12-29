"""Page 3 and the list of mistakes must say what the report's own tables say. Made-up numbers only."""
from types import SimpleNamespace
import unittest

from coach import agree, summary


def leg(title, kind="run", deg=0.0, bl=0.0, minutes=6.0, cost=None):
    p = dict(deg=deg, kn=-.6, bl=bl, minutes=minutes)
    side = dict(ours=-100.0, lead=100.0, cost=cost, paid="right" if cost is not None else None)
    return dict(leg=int(title[-1]), title=title, kind=kind, sailing=dict(tacks=dict(port=p, starboard=None)), side=side)


def race(legs=(), rows=(), doubt="uneven"):
    return SimpleNamespace(legs=list(legs), roundings=lambda: list(rows), doubt=lambda k, side: doubt, sailed=lambda p, kind: summary.sailed(p, kind == "beat"),
                           spot=lambda m: f"{abs(m) / 5.05:.0f} BL {'right' if m > 0 else 'left'}")


def row(names, better, even=False, clash=False):
    return dict(names=names, better=better, even=even, clash=clash)


class AgreeTest(unittest.TestCase):
    def test_one_fast_run_does_not_hide_a_high_and_slow_one(self):
        got = agree.angles(race([leg("Run 1", deg=-6.3, bl=-39), leg("Run 2", deg=-4, bl=16)]), "E12", "run", {}, {}, 2, 5)
        self.assertTrue(got.text.startswith("Yes, too high on Run 1. Run 1 on port: 6° higher, 0.6 kn slower, lost 39 BL"))
        self.assertNotIn("Run 2", got.text)
        self.assertEqual(got.sure, "Low")
        self.assertIn("minute to minute", got.why)
        self.assertEqual(got.where[0][:3], ("E12 too high", ["Run 1, port"], -39))

    def test_a_clear_one_is_medium_and_a_small_loss_is_no_mistake(self):
        self.assertEqual(agree.angles(race([leg("Run 1", deg=-6, bl=-39)], doubt=None), "E12", "run", {}, {}, 2, 5).sure, "Medium")
        self.assertIsNone(agree.angles(race([leg("Run 1", deg=-6, bl=-4)]), "E12", "run", {}, {}, 2, 5))
        self.assertIsNone(agree.angles(race([leg("Run 1", deg=-1, bl=-40)]), "E12", "run", {}, {}, 2, 5))

    def test_the_side_is_judged_by_what_it_cost_on_beats_too(self):
        got = agree.sides(race([leg("Beat 1", "beat", cost=-93), leg("Run 1", cost=7)]), 5)
        self.assertTrue(got.text.startswith("Yes, on Beat 1."))
        self.assertIn("gained about 7 BL", got.text)
        self.assertEqual((got.sure, got.where[0][0]), ("Medium", "E14 beat"))
        self.assertEqual(agree.sides(race([leg("Run 1", cost=-19), leg("Run 2")]), 5).sure, "Low")
        self.assertIsNone(agree.sides(race([leg("Run 1")]), 5))

    def test_a_wide_rounding_that_cost_nothing_is_no_mistake(self):
        rule = dict(answer="Yes, at 2 of 4 roundings. Gate 3S: Wide in, 3.8 BL, theirs 2.4 BL. Mark 4: Slow out, 4.9 kn, theirs 7.2 kn. Not everything measured at Mark 1A.", how_sure="Low")
        got = agree.roundings(race(rows=[row("Gate 3S", 1.4), row("Mark 4", -3.0)]), rule)
        self.assertTrue(got.text.startswith("Yes, at 1 of 4 roundings. Mark 4: Slow out"))
        self.assertIn("At Gate 3S you were wide or slow too", got.text)
        self.assertEqual(got.where[0][1], ["Mark 4"])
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
