"""The error answers (E1 to E15) on small made-up races."""
import json
import tempfile
import unittest
from pathlib import Path

from coach import debrief, laylines
from coach.debrief_rules import errors
from test_laylines import fleet, overstander, race as layline_race

ME = "USA 9252"
RACE, OVERALL = ("A 1", "A 2", "A 3"), ("B 1", "B 2", "B 3")
MIN = 60_000_000


def cohorts(race=RACE, overall=OVERALL):
    return {g: [dict(tracker_sail=s) for s in (ME, *names)] for g, names in (("race", race), ("overall", overall))}


def three(race, overall, make):
    """Three boats a group, each with the value given for its group."""
    return [make(s, race) for s in RACE] + [make(s, overall) for s in OVERALL]


def ask(id, **data):
    report = debrief.build(dict(dict(cohorts=cohorts()), **data))
    row = next(r for r in report["rows"] if r["id"] == id)
    for e in row["evidence"]:                       # every pointer must resolve
        at = data[e["artifact"][:-5]]
        for k in e["pointer"][1:].split("/"):
            at = at[int(k) if k.isdigit() else k]
    return row


class Case(unittest.TestCase):
    def says(self, row, start, *parts):
        self.assertTrue(row["answer"].startswith(start), row["answer"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))
        for p in parts:
            self.assertIn(p, row["answer"])

    def silent(self, row, reason):
        self.assertEqual((row["answer"], row["how_sure"], row["evidence"]), ("Not enough data", "Not enough data", []))
        self.assertIn(reason, row["how_we_know"])


def begin(sail, behind=5.05, share=.95, tack=600, **more):
    """`behind` is metres behind the PIN. At 3 m/s and a share of .95 a boat sails 0.625 BL a second."""
    return dict(sail=sail, start_us=0, after_opening_s=None if behind is None else 60, behind_gate_boat_m=behind, crossing_mps=3.0, order=1, boats_started=9, crossing_share=share,
                first_tack_s=tack, after=[], **more)


class StartTest(Case):
    def e1(self, me, race=5.05, overall=5.05):
        return ask("E1", start=dict(starts=[me] + three(race, overall, lambda s, v: begin(s, v))))

    def test_late_and_slow_are_judged_apart(self):
        self.says(self.e1(begin(ME, 15.15, 1.0)), "Yes: late but not slow", "3.0 BL behind the PIN", "1.0 BL (race top 4)", "1.0 BL (overall top 4)")
        self.says(self.e1(begin(ME, 5.05, .7)), "Yes: not late but slow", "70% of our settled speed")
        self.says(self.e1(begin(ME, 10.0)), "No: not late and not slow")
        self.says(self.e1(begin(ME, 15.2)), "Yes: late")                     # three lengths is already late
        self.assertIn("Late is not always wrong", self.e1(begin(ME, 15))["how_we_know"])

    def test_late_does_not_depend_on_the_leaders(self):
        self.says(self.e1(begin(ME, 15.15), 20, 20), "Yes: late")
        self.says(self.e1(begin(ME, 15.15, None)), "Yes: late and slow not known")
        self.silent(ask("E1", start=dict(starts=[begin(ME), begin("A 1"), begin("A 2")])), "Too few leaders")
        self.silent(self.e1(begin(ME, None)), "not found")

    def e2(self, *air):
        return ask("E2", start=dict(config={}, starts=[dict(begin(ME), bad_air=[dict(
            sail=s, kind=k, start_us=0, end_us=9, lengths=n, sailed_before_lengths=30.0, tacked_us=t) for s, k, n, t in air])]))

    def test_rolled_is_bad_air_we_had_to_tack_out_of(self):
        self.says(self.e2(("X", "wind shadow", 14, 99)), "Yes. In X's wind shadow from 30 BL after our start, for 14 BL, then we tacked away.")
        self.says(self.e2(("X", "back wind", 8, 99), ("Y", "wind shadow", 9, 99)), "Yes. In Y's wind shadow", "Also in bad air from X.")
        self.says(self.e2(("X", "back wind", 12, None)), "No. In X's back wind", "for 12 BL, but we didn't tack away")
        self.says(self.e2(), "No. No boat's bad air")
        mine = dict(sail=ME, kind="wind shadow", start_us=0, end_us=9, lengths=9.0, sailed_before_lengths=1.0, tacked_us=5)
        both = ask("E2", start=dict(config={}, starts=[dict(begin(ME), bad_air=[]), dict(begin("Z 1"), bad_air=[mine])]))
        self.says(both, "No. No boat's bad air", "We rolled Z 1.")
        big = ask("E2", cohorts=dict(cohorts(), results=[dict(tracker_sail="Z 1", overall_rank=4)]),
                  start=dict(config={}, starts=[dict(begin(ME), bad_air=[]), dict(begin("Z 1"), bad_air=[mine])]))
        self.says(big, "No.", "We rolled Z 1, a top 10 boat (4 overall).")
        self.silent(ask("E2", start=dict(starts=[begin(ME)])), "Without a wind direction")

    def e3(self, tack, overall=600, turns=()):
        return ask("E3", start=dict(starts=[begin(ME, tack=tack)] + three(600, overall, lambda s, v: begin(s, tack=v))),
                   turncost=dict(turns=list(turns)))

    def test_first_tack(self):
        turn = dict(sail=ME, kind="tack", leg=1, start_us=MIN, lost_m=10.1)
        self.says(self.e3(60, turns=[turn]), "We tacked early", "cost 2.0 BL")
        self.says(self.e3(60, turns=[dict(turn, lost_m=3)]), "We tacked early", "too little to measure")
        self.says(self.e3(60, turns=[dict(turn, lost_m=None)]), "We tacked early", "could not be measured")
        self.says(self.e3(60, turns=[dict(turn, start_us=5 * MIN)]), "We tacked early", "could not be measured")
        self.assertNotIn("forced", json.dumps(self.e3(60)))
        later = self.e3(590, turns=[turn])
        self.says(later, "No, not early")
        self.assertNotIn("cost", later["answer"])
        self.says(self.e3(567), "We tacked early", "355 BL after our start", "375 BL (race top 4)")      # 20 BL sooner
        self.says(self.e3(570), "No, not early")
        self.says(self.e3(60, 70), "Early against the race top 4 only")
        self.silent(self.e3(None), "No first tack")


class BeatTest(Case):
    def e4(self, header, lift, verdict="backed", shift="supported"):
        states = [dict(side="port", state_seconds=dict(header=header, lift=0)), dict(side="starboard", state_seconds=dict(header=0, lift=lift))]
        data = dict(tacks=dict(config=dict(shift_step_s=60), legs=[dict(leg=1, kind="beat", shift=dict(status=shift))],
                               boat_legs=[dict(sail=ME, leg=1, tacks=states)]))
        if verdict:
            data["windcheck"] = dict(legs=[dict(leg=1, verdict=verdict)])
        return ask("E4", **data)

    def test_headers(self):
        self.says(self.e4(200, 100), "Yes.", "200 s on likely headers (port 200, starboard 0)", "100 s on lifts")
        self.says(self.e4(100, 200), "No.")
        self.says(self.e4(100, 160), "About the same.")
        self.says(self.e4(200, 0, "not_backed"), "Can't say.", "did not turn the same way")
        self.says(self.e4(200, 0, None), "Can't say.", "Not checked against wind stations")
        self.silent(self.e4(0, 0, None, "unsupported"), "No wind shift was clear enough")
        self.silent(self.e4(0, 0), "No wind shift was clear enough")          # no interval of ours
        self.silent(ask("E4"), "no wind shift analysis")

    def turns(self, id, mine, race, overall, covered=True):
        beat = id == "E5"
        make = lambda s, n: dict(sail=s, leg=1, kind="beat", turns=n) if beat else dict(sail=s, leg=1, gybe_count=n, supported=True)
        legs = [make(ME, mine)] + three(race, overall, make)
        if not beat:
            legs[0]["supported"] = covered
            return ask(id, gybes=dict(legs=[], boat_legs=legs))
        return ask(id, straightline=dict(boat_legs=legs, comparisons=[]), courseside=dict(
            legs=[], boat_legs=[dict(sail=r["sail"], leg=1, supported=covered or r["sail"] != ME) for r in legs]))

    def test_turn_counts_against_each_group(self):
        # Over 3 more tacks, or over 1 more gybe, is too many.
        for id, word, over in (("E5", "tack", 4), ("E13", "gybe", 2)):
            self.says(self.turns(id, 5 + over, 3, 5), "Yes.", f"{5 + over} {word}s, theirs 3 (race top 4) and 5 (overall top 4)")
            self.says(self.turns(id, 2 + over, 3, 3), "About the same.")
            self.says(self.turns(id, 1, 1 + over, 1 + over), "No.", f"1 {word},")
            self.says(self.turns(id, 3 + over, 3, 6), "The groups disagree.")
            self.says(self.turns(id, 0, over, over), "No.", f"0 {word}s")           # none is not missing
            self.silent(self.turns(id, None, 2, 2), "may be missing")
            self.silent(self.turns(id, 7, 3, 3, covered=False), "may be missing")

    def e6(self, final, paid="right", side="port", status="last_tack", line=1000, tacks=("inside",)):
        return ask("E6", tacks=dict(legs=[], boat_legs=[dict(sail=ME, leg=1, tacks=[
                       *(dict(side="starboard", metres=500, state_seconds={}) for _ in tacks), dict(side=side, metres=final, state_seconds={})])]),
                   laylines=dict(boat_legs=[dict(sail=ME, leg=1, tacks=[*(dict(status=t) for t in tacks), dict(status=status)])]),
                   courseside=dict(legs=[dict(leg=1, line_m=line, paid=dict(status="clear" if paid else "not_clear", side=paid))],
                                   boat_legs=[dict(sail=ME, leg=1, supported=True)]))

    def test_corner(self):
        self.says(self.e6(400), "Yes.", "left edge with 40%", "the right paid")
        self.says(self.e6(400, paid="left"), "No.", "the left paid")
        self.says(self.e6(400, paid=None), "Can't say.", "neither side clearly paid")
        self.says(self.e6(400, side="starboard", paid="left"), "Yes.", "right edge")
        self.says(self.e6(100), "No.", "not at the edge until 10%")            # layline reached late
        self.says(self.e6(249), "No.")
        self.says(self.e6(250), "Yes.")
        self.silent(self.e6(400, status="unknown"), "not clear enough")
        # Sailing past the layline earlier counts as reaching the edge there.
        self.says(self.e6(100, tacks=("overstood", "inside")), "No.", "the right paid")

    def test_overstand_limit_on_a_sailed_track(self):
        """Short and long holds past the line, through the real layline rule. None may be claimed while the line is uncertain."""
        for late in (9, 10, 11, 60):
            made = layline_race(overstander(late))[0]
            row = next(r for r in debrief.build(dict(cohorts=cohorts(), laylines=made), subject="USA 1")["rows"] if r["id"] == "E8")
            status = next(b for b in made["boat_legs"] if b["sail"] == "USA 1")["tacks"][0]["status"]
            self.assertEqual(row["answer"].startswith("Yes, 1 time"), status == "overstood", row["answer"])
            self.assertEqual(status == "overstood", late == 60)
        # The same clear overstand is left out once the limit is longer than it.
        for limit, counted in ((20, True), (60, False)):
            made = laylines.analyse(*fleet(overstander(60)), {**laylines.read_config()[0], "short_overstand_lengths": limit})
            row = next(r for r in debrief.build(dict(cohorts=cohorts(), laylines=made), subject="USA 1")["rows"] if r["id"] == "E8")
            self.assertEqual(row["answer"].startswith("Yes, 1 time"), counted)
            self.assertIn(f"A loss under {limit} BL is left out", row["how_we_know"])

    def test_overstands(self):
        lay = lambda **k: ask("E8", laylines=dict(config=dict(short_overstand_lengths=6), boat_legs=[dict(dict(
            sail=ME, leg=1, judged=3, overstood=0, possible=0, unknown=0, overstood_s=0, extra_m=0), **k)]))
        self.says(lay(overstood=1, overstood_s=11, extra_m=50.5), "Yes, 1 time: 10.0 BL extra")
        self.says(lay(possible=1, unknown=1), "No clear overstand in the 2 tacks", "2 more were too close")
        self.assertIn("A loss under 6 BL is left out", lay()["how_we_know"])
        self.silent(lay(judged=0, unknown=2), "could be judged")

    def test_overstands_say_what_the_leaders_did(self):
        make = lambda s, n: dict(sail=s, leg=1, judged=3, overstood=int(n > 0), possible=0, unknown=0, overstood_s=n, extra_m=5.05 * n)
        row = ask("E8", laylines=dict(config=dict(short_overstand_lengths=6), boat_legs=[make(ME, 20)] + three(20, 0, make)))
        self.says(row, "Yes, 1 time: 20.0 BL extra", "Theirs, usual boat: 20.0 BL extra (race top 4, 3 of 3 overstood) and 0.0 BL extra (overall top 4, 0 of 3 overstood).")

    def test_cone(self):
        make = lambda s, n: dict(sail=s, leg=1, radius_m=300, status="measured", tacks=n, seconds=60)
        e9 = lambda mine, race=1, overall=1: ask("E9", topcone=dict(approaches=[mine] + three(race, overall, make)))
        self.says(e9(make(ME, 2)), "Yes.", "2 tacks, theirs 1 (race top 4) and 1 (overall top 4)")
        self.says(e9(make(ME, 1)), "About the same.")
        self.says(e9(make(ME, 2), 1, 2), "The groups disagree.")
        self.assertIn("300 m (proposed distance)", e9(make(ME, 1))["how_we_know"])
        self.silent(e9(dict(make(ME, None), status="unknown")), "not fully tracked")


def side(angle=0., progress=0., speed=0., error=.01, blocks=6):
    return dict(blocks=blocks, tacks=3, seconds=360., boats=list(RACE), angle_deg=angle, angle_error=error and .5, progress_mps=progress,
                progress_error=error, speed_mps=speed, speed_error=error, progress_metres=360 * progress)


class AngleTest(Case):
    def angle(self, id, race, overall=None):
        kind = "beat" if id == "E7" else "run"
        return ask(id, straightline=dict(boat_legs=[], comparisons=[
            dict(sail=ME, kind=kind, cohort=g, port=p, starboard=side()) for g, p in (("race", race), ("overall", overall or race))]))

    def test_angle_is_a_fault_only_with_lost_progress(self):
        for id, high in (("E7", "pinching"), ("E12", "too high")):
            self.says(self.angle(id, side(-4, -.202, -.3)), f"Yes, {high} on port.", "4° higher and slower", "lost 14 BL in 6 min")
            self.says(self.angle(id, side(4, -.202, .3)), f"Yes, too {'low' if id == 'E7' else 'deep'} on port.", f"4° {'lower' if id == 'E7' else 'deeper'} and faster")
            self.says(self.angle(id, side(-4, .202, .3)), "No clear cost from our angle", "gained 14 BL")
            self.says(self.angle(id, side(4, 0, .3)), "No clear cost from our angle", "no clear gain or loss")
            self.says(self.angle(id, side(1)), "No, our angle was about the same.")
            self.says(self.angle(id, side(0, -.202, -.3)), "No, our angle was about the same, but we made slower progress on port.")
            self.says(self.angle(id, side(-4, -.202), side()), f"Yes, {high} on port against the race top 4 only.")

    def test_uncertain_or_missing_angle(self):
        wide = dict(side(5, -.202), angle_error=4)
        self.says(self.angle("E7", wide), "No clear fault in our angle, but", "angle too variable to call")
        self.says(self.angle("E12", side(-4, -.2, blocks=2)), "No, our angle", "Too little to compare on port")
        none = ask("E7", straightline=dict(boat_legs=[], comparisons=[dict(sail=ME, kind="beat", cohort="race", port=dict(blocks=0),
                                                                          starboard=dict(blocks=0))]))
        self.silent(none, "Too little upwind sailing")
        self.silent(ask("E12"), "Too little downwind sailing")

    def test_first_minute_after_the_leeward_mark_is_kept_apart(self):
        def block(sail, slot, angle):
            return dict(sail=sail, leg=4, tack=1 + slot // 3, side="port", slot=slot, start_us=slot * MIN, end_us=(slot + 1) * MIN, seconds=60.,
                        speed_mps=3., angle_deg=angle, progress_mps=2.)
        low_first = [block(ME, n, 60 if n == 0 else 45) for n in range(8)]
        data = dict(straightline=dict(boat_legs=[dict(sail=ME, leg=4, kind="beat")],
                                      comparisons=[dict(sail=ME, kind="beat", cohort=g, port=side(9), starboard=side()) for g in ("race", "overall")],
                                      blocks=low_first + [block(s, n, 45) for s in RACE + OVERALL for n in range(8)]),
                    roundings=dict(roundings=[dict(sail=ME, controls=[3], marks=["Gate"], end_us=0)]))
        row = ask("E7", **data)
        self.says(row, "No, our angle was about the same.", "First minute after the leeward mark: 15° lower than the race top 4")


class MarkTest(Case):
    def e10(self, wide=10., out=5., wide_out=5., lost=5., group_wide=10., overall_wide=None):
        make = lambda s, w: dict(sail=s, controls=[1], marks=["Mark 1"], width_in_m=w, width_out_m=5., speed_out_mps=5., lost_out_s=5.)
        mine = dict(make(ME, wide), speed_out_mps=out, width_out_m=wide_out, lost_out_s=lost)
        return ask("E10", roundings=dict(roundings=[mine] + three(group_wide, overall_wide or group_wide, make)))

    def test_width_and_speed_are_judged_apart(self):
        self.says(self.e10(wide=30.3, out=6), "Yes, at 1 of 1", "Wide in, 6.0 BL, theirs 2.0 BL", "Speed out was not slow")
        self.says(self.e10(wide=30.3, out=6, lost=12), "Yes", "Speed out was not slow. Lost 7 s more getting away")
        slow = self.e10(wide=5, out=4, lost=9)
        self.says(slow, "Yes, at 1 of 1", "Slow out, 7.8 kn", "Lost 4 s more getting away")
        self.assertNotIn("Wide", slow["answer"])
        self.says(self.e10(out=4, lost=6), "Yes", "too close to call")          # under the 2 s it is good to
        self.says(self.e10(wide_out=20), "Yes", "Wide out")
        self.says(self.e10(), "No, at none of 1 roundings.")
        self.says(self.e10(wide=15.2, group_wide=10), "Yes", "Wide in, 3.0 BL")
        self.says(self.e10(wide=15.2, group_wide=30), "No")                    # wide, but they were wider
        self.says(self.e10(wide=15.1), "No")
        self.says(self.e10(out=None), "No", "Not everything measured at Mark 1")
        self.silent(self.e10(wide=None, out=None, wide_out=None), "No rounding of ours")

    def e11(self, up=None, better=None, mine="right", outcome="clear", status="measured"):
        return ask("E11", gatechoice=dict(gates=[dict(leg=3, name="Gate", status=status, marks=[
            dict(name="Gate P", looking_downwind="left"), dict(name="Gate S", looking_downwind="right")],
            upwind=dict(status="likely" if up else "not_clear", side=up, metres=10.1 if up else None),
            outcome=dict(status=outcome if better or outcome != "clear" else "not_clear", better=better))],
            boat_legs=[dict(sail=ME, leg=3, side=mine, mark=mine and f"Gate {'S' if mine == 'right' else 'P'}", reason=None if mine else "GPS gap")]))

    def test_gate(self):
        self.says(self.e11("left", "left"), "Yes.", "Gate P was about 2.0 BL further upwind", "did better")
        self.says(self.e11("left"), "Maybe.", "no clear gain")
        self.says(self.e11("left", outcome="unknown"), "Maybe.", "too few boats split there")
        self.says(self.e11("right"), "No.", "our mark was about 2.0 BL further upwind")
        self.says(self.e11(), "About the same.")
        self.says(self.e11("left", "right"), "Can't say.", "point to different marks")
        self.silent(self.e11("left", mine=None), "GPS gap")
        self.silent(self.e11(status="no_choice"), "No leeward gate")

    def e14(self, offset, good, equal="clear", supported=True):
        return ask("E14", gybes=dict(config=dict(middle_m=50), legs=[dict(leg=3, paid=dict(status="clear" if good else "not_clear", side=good),
                                                                         paid_equal_gybes=dict(status=equal))],
                                     boat_legs=[dict(sail=ME, leg=3, supported=supported, mean_offset_m=offset)]))

    def test_side_of_the_run(self):
        self.says(self.e14(-200, "right"), "Yes.", "mostly left; the right paid")
        self.says(self.e14(200, "right"), "No.")
        self.says(self.e14(200, None), "Can't say.", "neither side clearly paid")
        self.says(self.e14(10, "right"), "No.", "near the middle")
        self.says(self.e14(-200, "right", "not_clear"), "Yes.", "fewer gybes may explain it")
        self.silent(self.e14(-200, "right", supported=False), "full enough track")

    def e15(self, kind, *lost, noise=None):
        return ask("E15", turncost=dict(noise={kind: dict(spread_m=noise)}, turns=[
            dict(sail=ME, leg=1, kind=kind, status="unknown" if v is None else "measured", lost_m=v) for v in lost]))

    def test_slow_turn_must_beat_what_one_turn_is_good_to(self):
        self.says(self.e15("tack", 5, 5, 5, 13), "Yes, 1: tack 4 on leg 1 cost 2.6 BL; our others usually cost 1.0")
        self.says(self.e15("tack", 5, 5, 5, 11), "No, none of 4 tacks")
        self.says(self.e15("gybe", 5, 5, 5, 20), "No, none of 4 gybes")        # slow for a tack, not for a gybe
        self.says(self.e15("gybe", 5, 5, 5, 25), "Yes, 1: gybe 4")
        self.says(self.e15("tack", 5, 5, 5, 13, noise=6), "No")                 # a noisier race asks for more
        self.says(self.e15("tack", 5, None, 5, 5, 13), "Yes, 1: tack 5")        # unmeasured turns still count in the number
        self.says(self.e15("tack", -9, -9, -9, 4), "No")                        # a usual gain is only noise
        self.silent(self.e15("tack", 5, 5, 40), "Too few measured turns")


class WholeTest(Case):
    def test_no_input_is_silent_with_a_reason(self):
        for r in debrief.build(dict(cohorts=cohorts()))["rows"]:
            if r["id"][0] == "E":
                self.assertEqual(r["how_sure"], "Not enough data")
                self.assertNotIn("Required evidence", r["how_we_know"])

    def test_limits_file_is_checked(self):
        cfg = errors.read_config()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"late_behind_pin_lengths": 0}, {"errors": "2"}, {"wide_in_lengths": True}, {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**cfg, **change}))
                with self.assertRaises(ValueError):
                    errors.read_config(p)


if __name__ == "__main__":
    unittest.main()
