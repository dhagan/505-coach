"""The short report, on made-up numbers."""
import unittest

from coach import gains, summary
from coach.lengths import BL

S = 1_000_000


def race(ours=(), leg=2):
    """A race with only what the hotspots need: what each of our pieces gained, one a minute, and nothing measured beside them."""
    r = summary.Race.__new__(summary.Race)
    r.me, r.leaders, r.kinds, r.title = "US", ["A", "B", "C"], {leg: "beat"}, {leg: "Beat 1"}
    r.pieces = [dict(leg=leg, kind="straight" if n % 2 == 0 else "tack", title=f"Tack {n // 2 + 1}, port to starboard" if n % 2 else f"Port {n}", bl=bl, near_bl=0.0,
                     start_us=n * 60 * S, end_us=(n + 1) * 60 * S, doubts=[]) for n, bl in enumerate(ours)]
    r.worth = {}
    r.d = dict(turncost=dict(turns=[]), laylines=dict(boat_legs=[]), roundings=dict(roundings=[]), straightline=dict(blocks=[]),
               gatechoice=dict(gates=[dict(name="Gate 3", marks=[dict(name="Gate 3S", looking_downwind="right")]), dict(name="Gate 5", marks=None)]))
    r.legs = [dict(leg=leg, start=None, side=None)]
    return r


class SummaryTest(unittest.TestCase):
    def test_hotspots_are_the_pieces_that_mattered_most(self):
        found = race([-12.0, 1.0, -8.0, None, 3.0, -1.0]).hot()
        self.assertEqual([(r["title"], r["bl"], r["way"]) for r in found], [("Port 0", -12.0, -1), ("Port 2", -8.0, -1), ("Port 4", 3.0, 1)])
        self.assertEqual([r["n"] for r in found], [1, 2, 3])
        self.assertIn("not proven", found[0]["why"])

    def test_the_blue_line_is_the_boat_near_us_that_gained_most_on_us(self):
        r = race()
        row = lambda sail, bl, leg=2: dict(sail=sail, leg=leg, total_bl=bl)
        r.d["pieces"] = dict(boat_legs=[row("US", -5.0), row("Z", 50.0), row("A", 3.0), row("B", 7.0), row("C", None), row("A", 40.0, 3)])
        r.worth = {2: dict(total_bl=-5.0, near=["A", "B", "C"])}
        self.assertEqual(summary.best_near(r, 2), ("B", 12.0))     # not a boat that began elsewhere, not another leg
        self.assertEqual(summary.best_said(("B", 12.0)), "Best from your spot: B, 12 BL up on you")
        self.assertEqual(summary.best_said(("B", -4.0)), "You were best. Next: B, 4 BL back")
        self.assertIsNone(summary.best_near(r, 4))

    def test_a_low_answer_says_which_limit_it_was_too_close_to(self):
        how = "Wide is over 3 BL in or 2 BL out, and wider than theirs."
        self.assertIn("wide in by 0.8 BL", summary.why_low("E10", "Yes. Gate 3: Wide in, 3.8 BL, top ten 2.4 BL.", how))
        clear = summary.why_low("E10", "Yes. Mark 1: Wide in, 7.7 BL, top ten 2.9 BL. Slow out, 4.0 kn, top ten 8.2 kn.", how)
        self.assertNotIn("Too close", clear)                       # well over the limit: only the speed is in doubt
        self.assertIn("speed out", clear)
        self.assertIn("You were 2.4", summary.why_low("E1", "Yes. You crossed 2.4 BL behind the PIN.", "Late is 3 BL or more behind the PIN."))

    def test_downwind_is_deeper_never_lower(self):
        p = dict(kn=0.0, deg=4.0)
        self.assertEqual((summary.sailed(p, True), summary.sailed(p, False)), ("4\u00b0 lower, same speed", "4\u00b0 deeper, same speed"))

    def test_speed_and_angle_add_up_to_the_gap(self):
        r = race()
        block = lambda sail, speed, angle, made: dict(sail=sail, leg=2, slot=1, side="port", start_us=0, end_us=60 * S, seconds=60.0,
                                                     speed_mps=speed, angle_deg=angle, progress_mps=made)
        r.d["straightline"]["blocks"] = [block("US", 3.2, 50.0, 2.05), *(block(s, 3.0, 45.0, 2.12) for s in "ABC")]
        p = gains.pooled(r.matched(2))
        self.assertAlmostEqual(p["speed_bl"] + p["angle_bl"], p["bl"])
        self.assertGreater(p["speed_bl"], 0)
        self.assertLess(p["angle_bl"], 0)
        self.assertEqual(summary.sailed(p, True), "5\u00b0 lower, 0.4 kn faster")
        r.d["straightline"]["blocks"][0]["angle_deg"] = 70.0         # not doing the same thing
        self.assertIsNone(gains.pooled(r.matched(2)))

    def test_a_side_is_worth_what_it_was_built_with(self):
        # Each metre right saves half a second, each place in the regatta costs two.
        rows = [(x, 1000 - .5 * x + 2 * n, n) for n, x in enumerate((-300, 200, -50, 100, 250, -200, 0, 50, -120, 310, 90, -10))]
        self.assertAlmostEqual(summary.fit(rows), -.5)
        self.assertIsNone(summary.fit(rows[:5]))

    def test_mistakes_are_placed_by_turn(self):
        r = race([0.0] * 5, leg=1)
        self.assertEqual(r.places([100 * S]), "Beat 1, tack 1")                   # in the tack
        self.assertEqual(r.places([130 * S, 190 * S, "Gate 3S"]), "Beat 1, tack 1 and tack 2; Gate 3, right mark")
        self.assertEqual(r.places([30 * S]), "Beat 1, off the start")
        self.assertEqual(r.places([0, "leg 1"]), "Start; Beat 1")

    def test_a_rounding_is_set_against_the_top_ten_at_the_same_mark(self):
        r = race([0.0])
        r.controls = {}
        row = lambda sail, control, bl, seconds, why=None: dict(sail=sail, controls=[control], marks=["Mark 1"], lost_m=None if bl is None else bl * summary.BL, lost_s=seconds, reason=why)
        r.d["roundings"]["roundings"] = [row("US", 2, 9.0, 12), row("A", 2, 4.0, 6), row("B", 2, 5.0, 7), row("C", 2, 6.0, 8), row("SLOW", 2, 90.0, 99), row("A", 3, 70.0, 80),
                                         row("US", 3, None, None, "GPS is missing near the mark")]
        good, lost = r.roundings()
        self.assertAlmostEqual(good["ours"], 9.0)
        self.assertAlmostEqual(good["theirs"], 5.0)                # only the top ten, only this mark
        self.assertAlmostEqual(good["better"], -4.0)
        self.assertEqual((good["boats"], good["even"]), (3, False))
        page = summary.rounded(r)
        self.assertIn("You were 4.0 BL worse", page)
        self.assertIn("Not measured: GPS missing", page)

    def test_a_short_answer_names_legs_and_drops_percentages(self):
        r = race([0.0], leg=5)
        said = summary.plain(r, "Yes, 1: gybe 1 on leg 5, 55% in, 1422 m to the mark, cost 9.4 BL; our others usually cost 3.8. We took Gate 3S; theirs 2 BL (race top 10), usual boat: 0.0 BL (race top 10, 4 of 8 overstood).")
        self.assertEqual(said, "Yes, 1: gybe 1 on Beat 1, cost 9.4 BL; your others usually cost 3.8. You took Gate 3, right mark; top ten 2 BL, usual boat: 0.0 BL (4 of 8 overstood).")

    def test_every_mistake_question_has_a_short_name(self):
        self.assertEqual(set(summary.SHORT) | {"E16", "E17"}, {f"E{n}" for n in range(1, 18)})
        self.assertLessEqual(set(summary.ASKS), set(summary.MISTAKES))

    def test_every_approved_fix_has_a_name(self):
        self.assertEqual(set(summary.MISTAKES) - {"E14 beat"}, set(summary.LINES))       # no fix is agreed yet for the wrong side of a beat

    def test_a_race_not_finished_gets_a_short_page(self):
        r = race()
        r.name, r.finish, r.legs = "Race 9", {"US": 999}, [dict(total=None, kind="beat")]
        r.behind, r.tracked = {1: None, 10: None}, True
        r.data = dict(cohorts=dict(results=[dict(tracker_sail="US", scoring_code=None)]))
        self.assertFalse(summary.raced(r))
        self.assertIn("Race 9: no finish", summary.no_race(r))
        r.tracked = False
        self.assertIn("There is no track for you", summary.no_race(r))
        r.data["cohorts"]["results"][0]["scoring_code"] = "DNF"
        self.assertEqual(summary.finished(r), "DNF")
        self.assertEqual(summary.headline(r), "")

    def test_a_side_is_named_only_when_more_than_half_took_it(self):
        words = lambda left, middle, right: summary.leader_words(dict(count=dict(left=left, middle=middle, right=right), boats=left + middle + right))
        self.assertEqual([words(8, 1, 1), words(0, 0, 9), words(5, 5, 0), words(4, 1, 5)], ["8 of 10 left", "All 9 right", "5 left, 5 middle", "4 left, 1 middle, 5 right"])

    def test_the_side_that_paid_is_told_next_to_the_top_ten(self):
        # We were right of the middle on both, but left of the top ten when we lost and right of them when we gained.
        for bl, cost, said in ((-9.0, -4.0, "Left"), (9.0, 4.0, "Right")):
            r = race([bl])
            r.legs[0]["side"] = dict(cost=cost, paid="right", ours=100.0)
            self.assertEqual(r.hot()[0]["why"], f"{said} of the top ten, and right paid.")

    def test_a_loss_is_not_called_best(self):
        r = race()
        r.behind = {1: None, 10: None}
        leg = lambda title, total: dict(title=title, total=total, kind="beat")
        r.legs = [leg("Beat 1", -60.0), leg("Beat 2", -53.0)]
        self.assertIn("The smallest loss was Beat 2", summary.headline(r))
        r.legs[1]["total"] = 4.0
        self.assertIn("The best was Beat 2", summary.headline(r))

    def test_the_finish_note_names_only_races_in_the_report(self):
        def made(name, rank, runs):
            r = race()
            r.name, r.data, r.legs = name, dict(cohorts=dict(results=[dict(race_rank=rank)])), [dict(kind="run")] * runs
            return r
        self.assertEqual(summary.finish_words([made("Race 8", None, 2), made("Race 9", None, 2)]), "Finish is by GPS.")
        self.assertEqual(summary.finish_words([made("Race 1", 3, 2), made("Race 5", None, 1)]), "Finish is by GPS, except Race 1. Race 5 had one run.")

    def test_words(self):
        self.assertEqual([summary.ordinal(n) for n in (1, 2, 3, 11, 12, 21, 56)], ["1st", "2nd", "3rd", "11th", "12th", "21st", "56th"])
        self.assertEqual([summary.signed(v) for v in (3.4, -3.6, .2, None)], ["+3", "\u22124", "0", "n/a"])
        self.assertEqual([summary.side_of(v) for v in (-60, 0, 60)], ["left", "middle", "right"])


if __name__ == "__main__":
    unittest.main()
