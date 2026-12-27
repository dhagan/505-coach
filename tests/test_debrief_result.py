"""R1 to R9: the acceptance cases in the T39.R1 and T38.R2 to T38.R9 tickets, on made-up data."""
import copy
import unittest
from coach import debrief
from coach.debrief_rules import result

US = "USA 9252"
RACE = ["AAA 1", "AAA 2", "AAA 3", "AAA 4"]
OVERALL = ["BBB 1", "BBB 2", "BBB 3"]
S = 1_000_000


def member(sail, rank=None, **more):
    return dict(tracker_sail=sail, sail=sail, race_rank=rank, scoring_code=None, track_state="verified_nonempty",
                supported_edges=9, **more)


def cohorts(own=5, **more):
    results = [member(s, i) for i, s in enumerate(RACE, 1)] + [member(US, own, **more)] + [member(s, i) for i, s in enumerate(OVERALL, 6)]
    return dict(subject=US, race=results[:5], overall=results[5:], results=results)


def places(times, names=("Mark 1", "Gate 2", "Finish"), legs=()):
    """times: {sail: [seconds or None at each mark]}"""
    marks = []
    for k in range(1, len(names)+1):
        seen = sorted(t[k-1] for t in times.values() if t[k-1] is not None)
        marks += [dict(sail=s, control=k, place=1+seen.index(t[k-1]), boats=len(seen), utc_us=t[k-1]*S)
                  for s, t in times.items() if t[k-1] is not None]
    return dict(controls=[dict(control=k, name=n) for k, n in enumerate(names, 1)], mark_places=marks,
                legs=[dict(leg=1, ladder="wind"), dict(leg=3, ladder="wind")], boat_legs=list(legs))


def ladder(sail, last, leg=1, total=1000, place=1):
    return dict(sail=sail, leg=leg, ladder_us=[0]+[round((total-last)*S*k/9) for k in range(1, 10)]+[total*S],
                step_places=[1]*9+[place], step_boats=8)


def fleet(ours, race, overall):
    return {US: ours, **{s: race for s in RACE}, **{s: overall for s in OVERALL}}


def answered(data):
    """This section alone, so a fixture need not suit the other sections."""
    report = debrief.Report(data, US)
    result.answer(report)
    return list(report.result.values())


class Case(unittest.TestCase):
    def rows(self, **data):
        data.setdefault("cohorts", cohorts())
        before = copy.deepcopy(data)
        out = answered(data)
        self.assertEqual(out, answered(data))
        self.assertEqual(before, data)
        for row in out:
            for e in row["evidence"]:
                _, key, i = e["pointer"].split("/")
                self.assertTrue(data[e["artifact"].removesuffix(".json")][key][int(i)])
        return {r["id"]: r for r in out}

    def unknown(self, row, text):
        self.assertEqual((row["answer"], row["how_sure"]), ("Not enough data", "Not enough data"))
        self.assertIn(text, row["how_we_know"])


class ResultTest(Case):
    def times(self):
        t = {s: [100+10*i, 200+10*i, 300+10*i] for i, s in enumerate(RACE)}
        t[US] = [150, 275, 395]
        return t

    def test_published_place_gap_and_every_mark(self):
        r = self.rows(places=places(self.times()))["R1"]
        self.assertEqual(r["answer"], "5th (published), 1:35 behind the winner. Behind the first boat when we got there: Mark 1 5th +50s, Gate 2 5th +1:15.")
        self.assertIn("Winner AAA 1", r["how_we_know"])

    def test_published_place_is_kept_apart_from_gps_place(self):
        r = self.rows(cohorts=cohorts(own=7), places=places(self.times()))["R1"]
        self.assertIn("7th (published)", r["answer"])
        self.assertIn("GPS has us 5th of 5 across the line", r["how_we_know"])

    def test_tie_at_a_mark_and_in_the_result(self):
        t = self.times(); t[US][0] = 130
        c = cohorts(own=4)
        r = self.rows(cohorts=c, places=places(t))["R1"]
        self.assertIn("Tied 4th (published)", r["answer"])
        self.assertIn("Mark 1 tied 4th +30s", r["answer"])

    def test_missing_mark_and_missing_finish_say_why(self):
        t = self.times(); t[US] = [150, None, None]
        node = lambda k, status, reason: dict(id=f"R1/USA-9252/event/{k}", type="boundary_event", control=k, status=status, reason=reason)
        legs = dict(nodes=[node(2, "unresolved", "no supported approach"), node(3, "isolated", None)])
        r = self.rows(places=places(t), legs=legs)["R1"]
        self.assertIn("5th (published), no GPS finish time for us", r["answer"])
        self.assertIn("Gate 2 no GPS time", r["answer"])
        self.assertIn("Gate 2: no supported approach", r["how_we_know"])
        self.assertIn("cut off from the rest of our track", r["how_we_know"])

    def test_winner_without_gps_gives_no_gap(self):
        t = self.times(); t["AAA 1"][2] = None
        self.assertIn("the winner has no GPS finish time", self.rows(places=places(t))["R1"]["answer"])

    def test_unmatched_result_is_called_gps(self):
        c = cohorts()
        c["results"] = [m for m in c["results"] if m["tracker_sail"] != US]
        r = self.rows(cohorts=c, places=places(self.times()))["R1"]
        self.assertIn("5th by GPS, no published place", r["answer"])

    def test_unpublished_race_uses_gps_finish(self):
        c = cohorts()
        for i, m in enumerate(c["results"], 1): m.update(race_rank=None, gps_finish=i)
        r = self.rows(cohorts=c, places=places(self.times()))["R1"]
        self.assertIn("5th by GPS, no published place, 1:35 behind the winner", r["answer"])

    def test_scoring_code_is_not_a_place(self):
        r = self.rows(cohorts=cohorts(own=90) | {"results": [member("AAA 1", 1), dict(member(US, 90), scoring_code="DNF")]},
                      places=places(self.times()))["R1"]
        self.assertIn("Published DNF, scored 90th", r["answer"])

    def test_boat_that_cut_the_course_does_not_set_the_gap(self):
        t = self.times(); t["ZZZ 1"] = [None, 20, None]
        r = self.rows(places=places(t))["R1"]
        self.assertIn("Gate 2 6th +1:15", r["answer"])
        self.assertIn("ZZZ 1 was first at Gate 2", r["how_we_know"])

    def test_same_mark_twice_and_nothing_at_all(self):
        r = self.rows(places=places(self.times(), ("Mark 1", "Mark 1", "Finish")))["R1"]
        self.assertIn("Mark 1 again 5th", r["answer"])
        self.unknown(self.rows(cohorts={})["R1"], "No published result")


class StartTest(Case):
    def start(self, **more):
        row = dict(sail=US, after_opening_s=40.2, order=13, boats_started=83, crossing_share=.9, after=[]) | more
        return dict(config=dict(minimum_neighbours=3, neighbour_window_s=15), starts=[row])

    def test_late_and_early_crossing(self):
        self.assertIn("40s after the gate opened, 13th of 83 through, at 90%", self.rows(start=self.start())["R2"]["answer"])
        self.assertIn("5s before the gate opened", self.rows(start=self.start(after_opening_s=-5))["R2"]["answer"])

    def test_missing_crossing_gives_the_reason(self):
        for code, text in (("no_supported_candidate", "no clear crossing"), ("ambiguous_multiple", "more than one possible"),
                           ("pathfinder_candidate_excluded", "looks like the pathfinder's")):
            r = self.rows(start=self.start(after_opening_s=None, reason=code))
            self.unknown(r["R2"], text); self.unknown(r["R3"], text)
        self.unknown(self.rows()["R2"], "No start track")

    def test_no_settled_speed(self):
        r = self.rows(start=self.start(crossing_share=None))["R2"]
        self.assertIn("Crossing speed can't be compared", r["answer"])
        self.assertIn("no settled speed", r["how_we_know"])

    def test_gain_loss_and_gap_at_a_checkpoint(self):
        x = lambda s, m, n=4: dict(seconds=s, gained_m=m, neighbours=["n"]*n, beaten=None if m is None else 1)
        r = self.rows(start=self.start(after=[x(60, 10.1), x(120, -10.1)]))["R3"]
        self.assertEqual(r["answer"], "60s: +2.0 BL, gained on 1 of 4. 120s: -2.0 BL, gained on 1 of 4.")
        self.assertIn("from our own crossing", r["how_we_know"])
        r = self.rows(start=self.start(after=[x(60, 0.1), x(120, None, 2)]))["R3"]
        self.assertIn("60s: level", r["answer"])
        self.assertIn("120s: not enough data, 2 boats beside us measured, needs 3", r["answer"])
        self.unknown(self.rows(start=self.start(after=[x(60, None, 1), x(120, None, 1)]))["R3"], "needs 3")


class FirstBeatTest(Case):
    def test_place_leads_even_when_leg_time_says_otherwise(self):
        t = {s: [100+i, None, None] for i, s in enumerate([US, *RACE, *OVERALL])}
        legs = [ladder(US, 100, total=1100)] + [ladder(s, 100, total=1000) for s in RACE+OVERALL]
        r = self.rows(places=places(t, legs=legs))["R4"]
        self.assertTrue(r["answer"].startswith("1st of 8 at Mark 1, ahead of both leader groups."))
        self.assertIn("Leg 1 took 18:20 (leaders: race 16:40, overall 16:40)", r["answer"])
        self.assertIn("boats start at different times", r["how_we_know"])
        self.assertIn("race top 5 4 of 4, overall top 3 3 of 3", r["how_we_know"])

    def test_groups_disagree_and_missing_split(self):
        t = {s: [100+i, None, None] for i, s in enumerate([*RACE, US, *OVERALL])}
        r = self.rows(places=places(t))["R4"]
        self.assertIn("behind race leaders, ahead of overall leaders; the groups disagree", r["answer"])
        self.assertIn("No leg 1 time", r["answer"])

    def test_missing_mark(self):
        self.unknown(self.rows(places=places({"AAA 1": [100, None, None]}))["R4"], "No GPS time for us at Mark 1")


class ConeTest(Case):
    def cone(self, gained=2, status="measured", reason=None):
        row = lambda s: dict(sail=s, leg=1, radius_m=300, status=status, reason=reason,
                             seconds=100 if status == "measured" else None, places_gained=gained if status == "measured" else None)
        return dict(legs=[dict(leg=1)], approaches=[row(s) for s in [US, *RACE, *OVERALL]])

    def test_last_tenth_decides_when_the_two_disagree(self):
        """We gained places inside 300 m but were slower up the last tenth."""
        legs = [ladder(s, last, place=6) for s, last in fleet(120, 100, 110).items()]
        r = self.rows(places=places({}, legs=legs), topcone=self.cone())["R5"]
        self.assertEqual(r["answer"], "Leg 1: bad. Last tenth 120s (leaders: race 100s, overall 110s), 6th of 8. Last 300 m gained 2 places.")
        self.assertIn("proposed", r["how_we_know"])

    def test_good_and_mixed(self):
        for ours, word in ((90, "good"), (105, "mixed"), (100, "mixed")):
            legs = [ladder(s, last) for s, last in fleet(ours, 100, 110).items()]
            self.assertIn(f"Leg 1: {word}.", self.rows(places=places({}, legs=legs), topcone=self.cone())["R5"]["answer"])

    def test_incomplete_cone_or_tenth(self):
        legs = [ladder(s, last) for s, last in fleet(90, 100, 110).items()]
        r = self.rows(places=places({}, legs=legs), topcone=self.cone(status="unknown", reason="GPS is missing"))["R5"]
        self.assertIn("Leg 1: good.", r["answer"]); self.assertIn("Last 300 m not measured", r["answer"])
        self.assertIn("GPS is missing", r["how_we_know"])
        self.assertIn("can't call it, last tenth not measured", self.rows(topcone=self.cone())["R5"]["answer"])
        self.unknown(self.rows(topcone=self.cone(status="unknown", reason="GPS is missing"))["R5"], "GPS is missing")

    def test_tenth_not_measured_upwind_is_not_used(self):
        p = places({}, legs=[ladder(s, last) for s, last in fleet(90, 100, 110).items()])
        p["legs"][0]["ladder"] = "leg"
        self.assertIn("can't call it", self.rows(places=p, topcone=self.cone())["R5"]["answer"])


class RoundingTest(Case):
    def rounding(self, sail, seconds, speed=5.05, reason=None):
        lost = None if seconds is None else seconds*speed
        return dict(sail=sail, leg=1, controls=[1], marks=["Mark 1"], lost_s=seconds, lost_m=lost, reason=reason,
                    lost_in_s=None if seconds is None else seconds/2, lost_out_s=None if seconds is None else seconds/2,
                    before_mps=speed, after_mps=speed)

    def answer(self, ours, race=8, overall=8):
        return self.rows(roundings=dict(roundings=[self.rounding(s, x) for s, x in fleet(ours, race, overall).items()]))["R6"]

    def test_clean_slow_and_below_resolution(self):
        self.assertIn("lost 12 BL (6 in, 6 out), slower than both leader groups (theirs: race 8, overall 8)", self.answer(12)["answer"])
        self.assertIn("lost 4 BL (2 in, 2 out), cleaner than both leader groups", self.answer(4)["answer"])
        self.assertIn("no clear difference (theirs: race 8, overall 8)", self.answer(9.9)["answer"])
        self.assertIn("no clear difference", self.answer(10)["answer"])
        self.assertIn("loss too small to measure", self.answer(1.9)["answer"])
        self.assertIn("about 2s", self.answer(12)["how_we_know"])

    def test_groups_disagree(self):
        self.assertIn("slower than race leaders, no clear difference from overall leaders; the groups disagree", self.answer(12, 8, 12)["answer"])

    def test_time_and_distance_pointing_opposite_ways_is_not_called(self):
        rs = [self.rounding(US, 12, speed=2)] + [self.rounding(s, 8) for s in RACE+OVERALL]
        self.assertIn("no clear difference", self.rows(roundings=dict(roundings=rs))["R6"]["answer"])

    def test_gap_and_too_few_leaders(self):
        gap = dict(roundings=[self.rounding(US, None, reason="GPS is missing near the mark")])
        self.unknown(self.rows(roundings=gap)["R6"], "GPS is missing near the mark")
        few = dict(roundings=[self.rounding(US, 12), self.rounding("AAA 1", 8)])
        self.assertIn("too few leaders measured", self.rows(roundings=few)["R6"]["answer"])


class SailingTest(Case):
    def side(self, seconds=600, speed=3.6, angle=50, progress=2.3):
        return dict(seconds=seconds, speed_mps=speed, angle_deg=angle, progress_mps=progress)

    def versus(self, metres, error=.01, seconds=600):
        return dict(blocks=10, tacks=3, seconds=seconds, boats=RACE[:3], progress_metres=metres, speed_mps=.1, angle_deg=2,
                    progress_mps=metres/seconds, progress_error=error)

    def data(self, kind, port, starboard, race=None, overall=None, turns=2):
        legs = [dict(sail=US, leg=1, kind=kind, turns=turns, port=port, starboard=starboard)]
        both = [dict(sail=US, kind=kind, cohort=c, port=p or dict(blocks=0), starboard=s or dict(blocks=0)) for c, (p, s) in (("race", race), ("overall", overall)) if p or s] \
            if race and overall else []
        return dict(boat_legs=legs, comparisons=both)

    def test_opposite_tacks_units_and_groups(self):
        d = self.data("beat", self.side(), self.side(speed=3.0, angle=45), (self.versus(-101), self.versus(50.5)), (self.versus(50.5), self.versus(50.5)))
        r = self.rows(straightline=d)["R7"]
        self.assertIn("Against race top 5 -10 BL; against overall top 3 +20 BL. The groups disagree", r["answer"])
        self.assertIn("Port 7.0 kn at 50°, 4.5 kn upwind (race -20 BL, overall +10 BL)", r["answer"])
        self.assertIn("Starboard 5.8 kn at 45°", r["answer"])
        self.assertIn("over the ground", r["how_we_know"]); self.assertIn("race top 5, 3 of 4 boats".capitalize(), r["how_we_know"])

    def test_difference_inside_its_error_is_not_called(self):
        d = self.data("beat", self.side(), None, (self.versus(-50, error=.1), None), (self.versus(-50, error=None), None))
        r = self.rows(straightline=d)["R7"]
        self.assertIn("against race top 5 too close to call".capitalize(), r["answer"])
        self.assertIn("-10 BL (rough)", r["answer"]); self.assertIn("Starboard: no clear sailing", r["answer"])

    def test_missing_wind_gap_and_no_match(self):
        self.unknown(self.rows()["R7"], "estimated wind")
        self.unknown(self.rows(straightline=self.data("beat", None, None))["R7"], "estimated wind")
        d = self.data("beat", self.side(), self.side())
        d["boat_legs"].append(dict(sail="AAA 1", leg=4, kind="beat", port=None, starboard=None))
        r = self.rows(straightline=d)["R7"]
        self.assertIn("No leaders on the same tack in the same minutes", r["answer"])
        self.assertIn("No data for us on leg 4", r["how_we_know"])

    def test_downwind_single_gybe_and_sides_kept_apart(self):
        d = self.data("run", self.side(speed=7, angle=137, progress=5.1), self.side(speed=6, angle=145, progress=4.9), turns=1)
        r = self.rows(straightline=d)
        self.assertIn("Port 13.6 kn at 137°, 9.9 kn downwind", r["R8"]["answer"])
        self.assertIn("Starboard 11.7 kn at 145°", r["R8"]["answer"])
        self.assertIn("Rests on 1 gybe,", r["R8"]["how_we_know"])
        self.unknown(r["R7"], "No clear upwind")


class TurnTest(Case):
    def turn(self, sail, kind, metres, reason=None):
        return dict(sail=sail, leg=1, kind=kind, lost_m=metres, reason=reason, status="unknown" if metres is None else "measured")

    def test_counts_and_costs_apart_with_unmeasured_turns(self):
        t = [self.turn(US, "tack", 10.1), self.turn(US, "tack", 10.1), self.turn(US, "tack", None, "too close to another turn"),
             self.turn(US, "tack", None, "GPS is missing near the turn"), self.turn(US, "gybe", 20.2)]
        t += [self.turn(s, "tack", 5.05) for s in RACE+OVERALL]
        r = self.rows(turncost=dict(turns=t))["R9"]
        self.assertEqual(r["answer"], "4 tacks, usually 2.0 BL lost (leaders: race 1.0, overall 1.0). 1 gybe, usually 4 BL lost.")
        self.assertIn("2 of 4 tacks measured", r["how_we_know"])
        self.assertIn("GPS is missing near the turn; too close to another turn", r["how_we_know"])

    def test_one_boat_one_vote(self):
        t = [self.turn(US, "tack", 10.1)] + [self.turn("AAA 1", "tack", 50.5)]*9 + [self.turn(s, "tack", 5.05) for s in RACE[1:]]
        self.assertIn("race 1.0", self.rows(turncost=dict(turns=t))["R9"]["answer"])

    def test_zero_is_not_the_same_as_unknown(self):
        legs = lambda n: dict(boat_legs=[dict(sail=US, leg=2, kind="run", turns=n, port=None, starboard=None)])
        self.assertIn("No gybes", self.rows(straightline=legs(0))["R9"]["answer"])
        self.unknown(self.rows(straightline=legs(2))["R9"], "No supported beat or run")
        r = self.rows(turncost=dict(turns=[self.turn(US, "tack", None, "incomplete")]))["R9"]
        self.assertIn("1 tack, cost not measured. Gybes: not enough data", r["answer"])


if __name__ == "__main__":
    unittest.main()
