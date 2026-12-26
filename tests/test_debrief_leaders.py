"""S2 leaders and the track overlay. Every boat, time and position here is made up."""
import re
import tempfile
import unittest
from pathlib import Path

from coach import debrief, overlay
from coach.debrief_rules import leaders
from coach.gate import PathTrack
from coach.legs import StaticMark

US = "USA 9252"
S = 1_000_000


def cohorts(race=("A", "B", "C"), overall=("C", "D"), gps=False):
    row = lambda s: dict(sail=s, tracker_sail=s, gps_finish=1 if gps else None)
    return dict(subject=US, race=[row(s) for s in race], overall=[row(s) for s in overall], results=[])


def answers(data, **groups):
    data = {"cohorts": cohorts(**groups), **data}
    out = []
    for _ in range(2):                             # only this section, so other sections' needs stay out of the data
        report = debrief.Report(data, US)
        leaders.answer(report)
        out.append(list(report.result.values()))
    assert out[0] == out[1]
    files = {v: k for k, v in debrief.FILES.items()}
    for row in out[0]:                     # every pointer must resolve
        for e in row["evidence"]:
            at = data[files[e["artifact"]]]
            for key in e["pointer"].split("/")[1:]:
                at = at[int(key)] if isinstance(at, list) else at[key]
    return {r["id"]: r for r in out[0]}


def side(sail, leg, offset, supported=True, unknown=0.0, **more):
    return dict(sail=sail, leg=leg, supported=supported, unknown_s=unknown,
                mean_offset_m=offset if supported else None, **more)


def sided(rows, legs=(1, 4)):
    return dict(config=dict(middle_m=50), legs=[dict(leg=k) for k in legs], boat_legs=rows)


class StartTest(unittest.TestCase):                                                     # L1
    def starts(self, **at):
        return {"start": {"starts": [dict(sail=s.replace("_", " "), after_opening_s=t) for s, t in at.items()]}}

    def test_groups_are_apart_with_counts_beside_the_fleet_and_us(self):
        row = answers(self.starts(A=20, B=30, C=None, D=90, E=100, USA_9252=40))["L1"]
        self.assertIn("Race top 3: 25s after the gate opened, 15s earlier than the fleet (2 peers of 3 had data)", row["answer"])
        self.assertIn("Overall top 2: 90s after the gate opened, 50s later than the fleet (1 peers of 2 had data)", row["answer"])
        self.assertIn("Us: 40s, earlier than 50% of the fleet", row["answer"])
        self.assertIn("1 boat in both groups", row["how_we_know"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))

    def test_same_boats_no_shared_boats_and_a_group_without_starts(self):
        same = answers(self.starts(A=20, B=30), race=("A", "B"), overall=("B", "A"))["L1"]
        self.assertIn("Both groups are the same boats", same["how_we_know"])
        self.assertIn("Us: no start time", same["answer"])
        apart = answers(self.starts(A=20), race=("A",), overall=("D",))["L1"]
        self.assertIn("No boat is in both groups", apart["how_we_know"])
        self.assertIn("Overall top 1: not enough data (0 of 1)", apart["answer"])

    def test_no_leader_start_says_what_is_missing(self):
        row = answers(self.starts(USA_9252=40, A=None))["L1"]
        self.assertEqual(row["how_sure"], "Not enough data")
        self.assertIn("gate start time", row["how_we_know"])

    def test_gps_ranked_group_is_not_called_published(self):
        self.assertIn("race top 3 is by GPS finish", answers(self.starts(A=20), gps=True)["L1"]["how_we_know"])

    def test_we_are_not_one_of_our_own_leaders(self):
        row = answers(self.starts(A=20, USA_9252=500), race=("A", US), overall=("A",))["L1"]
        self.assertIn("Race top 2: 20s", row["answer"])
        self.assertIn("(1 peers of 1 had data)", row["answer"])
        self.assertIn("We are in the race top 2, so it is the other 1", row["how_we_know"])


class SideTest(unittest.TestCase):                                                      # L2
    def test_beat_and_run_sides_counts_and_disagreement(self):
        beat = [side("A", 1, -101), side("B", 1, -101), side("C", 1, 10), side("D", 1, 505), side(US, 1, -202)]
        run = [side("A", 3, 101), side("B", 3, 101), side("C", 3, 303, supported=False), side("D", 3, 101)]
        row = answers({"courseside": sided(beat, [1]), "gybes": sided(run, [3])})["L2"]
        self.assertTrue(row["answer"].startswith("First beat the groups differ, first run right."))
        self.assertIn("race top 3 usually 20 BL left (2 left, 1 middle; 3 of 3)", row["answer"])
        self.assertIn("overall top 2 usually 51 BL right (1 middle, 1 right; 2 of 2)", row["answer"])
        self.assertIn("us 40 BL left", row["answer"])
        self.assertIn("race top 3 usually 20 BL right (2 right; 2 of 3)", row["answer"])
        self.assertIn("us not enough data", row["answer"])
        self.assertIn("left on a run is looking downwind", row["how_we_know"])
        self.assertIn("proposed", row["how_we_know"])

    def test_missing_leg_is_said(self):
        row = answers({"courseside": sided([side("A", 1, 90, supported=False), side(US, 1, 90)], [1])})["L2"]
        self.assertEqual(row["how_sure"], "Not enough data")


def ladder(sail, leg, *seconds, start=0):
    at = [start * S]
    for s in seconds:
        at.append(at[-1] + s * S)
    return dict(sail=sail, leg=leg, ladder_us=at)


def places(rows, legs):
    return {"places": dict(legs=[dict(leg=k, status="measured", length_m=m) for k, m in legs], boat_legs=rows)}


class GainTest(unittest.TestCase):                                                      # L3
    def test_gain_within_a_tenth_beats_a_bigger_gap_already_there(self):
        # A is 500 s ahead from before the leg, but gains only in the second step.
        data = places([ladder(US, 2, 20, 20, 20, start=500), ladder("A", 2, 20, 10, 25)], [(2, 303)])
        row = answers(data, race=("A",), overall=("A",))["L3"]
        self.assertIn("Race top 1: most on leg 2, 2nd tenth, 10 BL (1 of 1)", row["answer"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))

    def test_groups_gaining_in_different_tenths_are_said_to_differ(self):
        data = places([ladder(US, 2, 20, 20, 20), ladder("A", 2, 10, 20, 20), ladder("D", 2, 20, 20, 10)], [(2, 303)])
        row = answers(data, race=("A",), overall=("D",))["L3"]
        self.assertIn("leg 2, 1st tenth, 10 BL", row["answer"])
        self.assertIn("leg 2, last tenth, 10 BL", row["answer"])
        self.assertIn("The groups differ", row["answer"])

    def test_missing_passage_drops_the_boat_and_missing_us_drops_the_row(self):
        gone = dict(sail="A", leg=2, ladder_us=None)
        row = answers(places([ladder(US, 2, 20, 20), gone, ladder("B", 2, 10, 20)], [(2, 202)]), race=("A", "B"))["L3"]
        self.assertIn("(1 of 2)", row["answer"])
        row = answers(places([dict(gone, sail=US), ladder("A", 2, 10, 20)], [(2, 202)]))["L3"]
        self.assertEqual(row["how_sure"], "Not enough data")
        self.assertIn("every tenth", row["how_we_know"])

    def test_no_boat_lengths_without_a_measured_length(self):
        row = answers(places([ladder(US, 2, 20, 20), ladder("A", 2, 12, 20)], []), race=("A",), overall=())["L3"]
        self.assertIn("1st tenth, 8s", row["answer"])
        self.assertNotIn("BL", row["answer"])
        self.assertIn("no measured length", row["how_we_know"])

    def test_first_tenth_after_the_gate_and_rungs_already_behind_are_left_out(self):
        data = places([ladder(US, 1, 90, 20, 20), ladder("A", 1, 10, 20, 10), ladder("B", 1, 0, 1, 20)], [(1, 303)])
        row = answers(data, race=("A",), overall=("B",))["L3"]
        self.assertIn("Race top 1: most on leg 1, last tenth, 10 BL", row["answer"])
        self.assertIn("Overall top 1: under 1 BL in any tenth of leg 1", row["answer"])
        self.assertIn("First tenth of the first beat left out", row["how_we_know"])

    def test_losing_everywhere_is_not_a_gain(self):
        row = answers(places([ladder(US, 2, 10, 0), ladder("A", 2, 20, 20)], [(2, 202)]), race=("A",), overall=())["L3"]
        self.assertIn("under 1 BL in any tenth of leg 2", row["answer"])


class ConeTest(unittest.TestCase):                                                      # L4
    def entry(self, sail, side_, tacks, seconds, gained, **more):
        return dict(dict(sail=sail, leg=1, radius_m=300, status="measured", side=side_, tacks=tacks, seconds=seconds,
                         places_gained=gained), **more)

    def test_sides_halves_time_and_places(self):
        data = {"topcone": {"approaches": [
            self.entry("A", "left", 1, 100, 2), self.entry("B", "right", 2, 110, 1),
            self.entry("C", None, None, None, None, status="unknown"), self.entry("D", "right", 0, 90, -1),
            self.entry("D", "left", 9, 999, 9, radius_m=100), self.entry(US, "middle", 2, 130, 0)]}}
        text = answers(data)["L4"]["answer"]
        self.assertIn("race top 3 came from 1 left, 1 right, 1.5 tacks to go, 11 BL quicker than us, gained 1.5 places (2 of 3)", text)
        self.assertIn("overall top 2 came from 1 right, 0 tacks to go, 18 BL quicker than us, lost 1 place (1 of 2)", text)
        self.assertIn("us from middle, 2 tacks to go, no places changed", text)

    def test_missing_cone(self):
        row = answers({"topcone": {"approaches": [self.entry("A", None, None, None, None, status="unknown")]}})["L4"]
        self.assertEqual(row["how_sure"], "Not enough data")
        self.assertIn("300 m", row["how_we_know"])


class TurnTest(unittest.TestCase):                                                      # L5
    def data(self, tacks, runs):
        held = lambda n: [{}] * (n + 1)
        return {"tacks": dict(legs=[dict(leg=1, kind="beat"), dict(leg=3, kind="run")],
                              boat_legs=[dict(sail=s, leg=1, tacks=held(n) if n is not None else []) for s, n, _, _ in tacks]),
                "courseside": sided([side(s, 1, 0, ok, gap) for s, _, ok, gap in tacks], [1]),
                "gybes": sided([side(s, 3, 0, ok, gap, gybe_count=n) for s, n, ok, gap in runs], [3])}

    def test_none_counts_only_with_gps_all_the_way(self):
        data = self.data([("A", 0, True, 0.0), ("B", 4, True, 3.0), ("C", 0, True, 3.0), (US, 3, True, 0.0)],
                         [("A", 0, True, 1e-9), ("B", 1, True, 5.0), ("C", 5, False, 90.0), ("D", 0, True, 5.0)])
        row = answers(data)["L5"]
        self.assertIn("First beat tacks: race top 3 did 2 (2 of 3); overall top 2 not enough data (0 of 2); us 3.", row["answer"])
        self.assertIn("First run gybes: race top 3 did 0.5 (2 of 3)", row["answer"])
        self.assertIn("us not enough data", row["answer"])
        self.assertIn("first beat: race top 3 0 to 4", row["how_we_know"])

    def test_two_quick_tacks_count_as_two(self):
        data = self.data([("A", 3, True, 0.0), (US, 3, True, 0.0)], [])
        data["tacks"]["boat_legs"][1]["turns"] = 5
        self.assertIn("us 5.", answers(data)["L5"]["answer"])

    def test_no_held_course_is_unknown_not_none(self):
        row = answers(self.data([("A", None, True, 0.0)], [("A", None, True, 0.0)]))["L5"]
        self.assertEqual(row["how_sure"], "Not enough data")

    def test_a_gybe_seen_without_its_turn_still_counts(self):
        data = self.data([], [("A", 1, True, 4.0)])
        data["gybes"]["boat_legs"][0]["gybes"] = [dict(maneuver_id=None)]
        self.assertIn("race top 3 did 1 (1 of 3)", answers(data)["L5"]["answer"])


class GateTest(unittest.TestCase):                                                      # L6
    def gate(self, leg, left="P", right="S", status="measured"):
        return dict(leg=leg, name=f"Gate {leg}", status=status, marks=[
            dict(name=left, looking_downwind="left"), dict(name=right, looking_downwind="right")])

    def test_each_gate_unknown_mark_and_disagreement(self):
        pick = lambda sail, leg, s, mark=None: dict(sail=sail, leg=leg, side=s, mark=mark)
        data = {"gatechoice": dict(gates=[self.gate(3), self.gate(5), self.gate(6, status="no_choice")], boat_legs=[
            pick("A", 3, "left", "P"), pick("B", 3, "left", "P"), pick("C", 3, None), pick("D", 3, "right", "S"),
            pick(US, 3, "right", "S"), pick("A", 5, "right", "S"), pick("A", 6, "left", "P")])}
        text = answers(data)["L6"]["answer"]
        self.assertIn("Gate 3: race top 3 went 2 left, 0 right (2 of 3); overall top 2 went 0 left, 1 right (1 of 2); "
                      "us right. The groups differ.", text)
        self.assertIn("Gate 5: race top 3 went 0 left, 1 right (1 of 3)", text)
        self.assertNotIn("Gate 6", text)

    def test_a_side_given_looking_upwind_is_not_counted(self):
        data = {"gatechoice": dict(gates=[self.gate(3, left="S", right="P")],
                                   boat_legs=[dict(sail="A", leg=3, side="left", mark="P")])}
        self.assertEqual(answers(data)["L6"]["how_sure"], "Not enough data")


class SecondBeatTest(unittest.TestCase):                                                # L7
    def test_pairs_the_same_boat_and_the_middle_is_neither(self):
        rows = [side("A", 1, -300), side("A", 4, -60), side("B", 1, -300), side("B", 4, 300), side("C", 1, 20),
                side("C", 4, 300), side("D", 1, 300), side("D", 4, 1, supported=False), side(US, 1, -99), side(US, 4, 99)]
        row = answers({"courseside": sided(rows)}, race=("A", "B", "C"), overall=("A", "D"))["L7"]
        self.assertIn("Race top 3: split, 1 same side, 1 switched, 1 too near the middle to say (3 of 3 had both beats)",
                      row["answer"])
        self.assertIn("Overall top 2: mostly yes, 1 same side, 0 switched (1 of 2 had both beats)", row["answer"])
        self.assertIn("Us: left, then right", row["answer"])

    def test_opposite_groups_are_said_to_differ(self):
        rows = [side("A", 1, 90), side("A", 4, 90), side("D", 1, 90), side("D", 4, -90)]
        self.assertIn("The groups differ", answers({"courseside": sided(rows)}, race=("A",), overall=("D",))["L7"]["answer"])

    def test_one_beat_or_no_pair_says_so(self):
        row = answers({"courseside": sided([side("A", 1, 90)], [1])})["L7"]
        self.assertIn("fewer than two beats", row["how_we_know"])
        row = answers({"courseside": sided([side("A", 1, 90), side("B", 4, 90)])})["L7"]
        self.assertEqual(row["how_sure"], "Not enough data")


def path(points, drop=()):
    rows = [(t * S, p, t, True) for t, p in points]
    return PathTrack(rows, [k not in drop for k in range(len(rows) - 1)], "made-up")


class OverlayTest(unittest.TestCase):                                                   # L2 / T45.02
    def made(self):
        """A beat due north then a run back; `A` goes east (right on the beat, left on the run) with a gap on the beat."""
        beat = lambda x: [(0, (0, 0)), (10, (x, 300)), (20, (x, 700)), (30, (0, 1000))]
        run = lambda x: [(40, (x, 700)), (50, (x, 300)), (60, (0, 0))]
        boats = {US: path(beat(-200) + run(-200)), "A": path(beat(200) + run(200), drop=(1,)), "D": path(beat(-100) + run(100))}
        nodes = [dict(id="top", type="control_point", index=1, marks=["Top"]),
                 dict(id="gate", type="control_point", index=2, marks=["P", "S"])]
        for s in boats:
            nodes.append(dict(id=s, type="boat", sail=s))
            nodes += [dict(id=f"{s}/event/{k}", type="boundary_event", utc_us=30 * k * S) for k in range(3)]
        marks = {n: StaticMark(path([(0, p)])) for n, p in dict(Top=(0, 1000), P=(20, 0), S=(-20, 0)).items()}
        table = lambda leg: dict(config=dict(middle_m=50), legs=[dict(leg=leg, line_m=1000)],
                                 boat_legs=[side(s, leg, 0, source_id="made-up") for s in boats])
        return (dict(race="Race X", nodes=nodes), cohorts(race=("A",), overall=("D", US)),
                dict(courseside=table(1), gybes=table(2)), boats, marks)

    def test_gaps_break_the_line_and_the_next_mark_is_up(self):
        page = overlay.build(*self.made())
        beat, run = ({t["sail"]: t for t in x["tracks"]} for x in page["legs"])
        self.assertEqual([len(p) for p in beat["A"]["pieces"]], [2, 2])
        self.assertEqual(len(beat["D"]["pieces"]), 1)
        self.assertGreater(beat["A"]["pieces"][0][1][0], 0)            # east is right going north
        self.assertLess(run["A"]["pieces"][0][1][0], 0)                # and left coming back south
        for x in page["legs"]:
            for t in x["tracks"]:
                self.assertAlmostEqual(t["pieces"][0][0][1], 0)
                self.assertAlmostEqual(t["pieces"][-1][-1][1], 1000)

    def test_leg_and_group_can_be_picked_and_groups_stay_apart(self):
        page = overlay.build(*self.made())
        html = overlay.render(page, {"legs": "abc"})
        self.assertEqual(html, overlay.render(page, {"legs": "abc"}))
        self.assertIn('<option value="1">Beat 1 (leg 1)</option><option value="2">Run 1 (leg 2)</option>', html)
        self.assertIn('<option value="race">Race top 1</option><option value="overall">Overall top 2</option>', html)
        self.assertEqual(re.findall(r'<path class="([^"]+)" d="[^"]*"><title>([^<]+)', html)[:3],
                         [("leader race", "A"), ("leader overall", "D"), ("us", US)])
        self.assertIn("Overall top 2: 1 of 1 others drawn", html)
        self.assertIn("courseside.json#/boat_legs/1", html)

    def test_side_measured_from_another_line_is_refused(self):
        graph, groups, sides, boats, marks = self.made()
        sides["courseside"]["legs"][0]["line_m"] = 900
        with self.assertRaises(ValueError):
            overlay.build(graph, groups, sides, boats, marks)

    def test_hotspots_are_the_biggest_gains_and_losses_in_boat_lengths(self):
        clock = lambda *took: [sum(took[:n]) * S for n in range(len(took) + 1)]
        places = dict(legs=[dict(leg=n, length_m=505.0) for n in (1, 4)], boat_legs=[
            dict(sail=US, leg=n, ladder_us=clock(20, 30, 25, 25)) for n in (1, 4)] + [dict(sail=s, leg=n, ladder_us=clock(25, 25, 25, 20)) for s in "ABC" for n in (1, 4)])
        where = lambda t: None if t == 87_500_000 else (0, t / S)       # a GPS gap in the last part
        got = overlay.hotspots(places, US, {"A", "B", "C"}, 4, where)
        # We made 1 BL a second good on this leg: 5 s quicker in the first part, 5 s slower in the second.
        self.assertEqual([(h["step"], round(h["lengths"], 6), h["boats"]) for h in got], [(1, 5.0, 3), (2, -5.0, 3)])
        self.assertEqual([h["step"] for h in overlay.hotspots(places, US, {"A", "B", "C"}, 1, where)], [2])      # not the gate start
        self.assertEqual(overlay.hotspots(places, US, {"A", "B"}, 4, where), [])          # too few leaders
        self.assertEqual(overlay.hotspots(None, US, {"A", "B", "C"}, 1, where), [])

    def test_hotspots_are_drawn_and_said(self):
        page = overlay.build(*self.made())
        self.assertIn("Hotspots: none of 2 BL or more.", overlay.render(page))
        page["legs"][0]["hotspots"]["race"] = [dict(step=4, steps=10, lengths=-6.2, at=(10, 350), boats=3, evidence="places.json#/boat_legs/0")]
        html = overlay.render(page)
        self.assertIn("Hotspots: 30 to 40% in, lost 6 BL.", html)
        self.assertRegex(html, r'<g class="leader race spot loss"><circle cx="10.0" cy="-350.0"')

    def test_text_is_escaped(self):
        graph, *rest = self.made()
        self.assertNotIn("<b>x", overlay.render(overlay.build(dict(graph, race="<b>x"), *rest)))

    def test_never_written_where_it_could_be_committed(self):
        for bad in (overlay.ROOT / "overlay.html", overlay.ROOT / "tests/overlay.html"):
            with self.assertRaises(ValueError):
                overlay.safe_output(bad)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(overlay.safe_output(Path(tmp) / "x.html").name, "x.html")


if __name__ == "__main__":
    unittest.main()
