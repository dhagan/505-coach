import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from coach.results import VIEWS, build_payload, render_html, write_private

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "artifacts/2026-12-30/old-plans"
SEC = 1_000_000
NO_APPROACH = "no supported approach in course order"
CONTROLS = [("Start", "line"), ("Mark 1", "mark"), ("Finish", "line")]


def boat_nodes(tracker, source, times, statuses, reasons=()):
    key = "R1/" + tracker.replace(" ", "-")
    nodes = [dict(id=key, type="boat", sail=tracker, source_id=source, fixes=19)]
    for i, (t, status) in enumerate(zip(times, statuses)):
        e = dict(id=f"{key}/event/{i}", type="boundary_event", control=i, name=CONTROLS[i][0],
                 status=status, utc_us=None if t is None else t * SEC)
        if t is None:
            e["reason"] = dict(reasons).get(i, NO_APPROACH)
        else:
            e.update(boat_ordinals=[t // 10], bracket_us=[t * SEC, t * SEC], marks=[], alternatives_us=[])
        nodes.append(e)
    for i in (1, 2):
        a, b = times[i - 1], times[i]
        leg = dict(id=f"{key}/leg/{i}", type="leg", leg=i, name=f"{CONTROLS[i-1][0]} -> {CONTROLS[i][0]}")
        if a is None or b is None:
            leg.update(status="unresolved", reason="unresolved boundary", elapsed_s=None)
        else:
            leg.update(status="ambiguous" if "ambiguous" in (statuses[i-1], statuses[i]) else "candidate",
                       elapsed_s=float(b - a), supported_distance_m=100.0, supported_fraction=1.0)
        nodes.append(leg)
    return nodes


def fixture():
    """Five published boats: resolved, ambiguous (via alias), unresolved, empty and unmatched."""
    published = [("USA 1", "USA 1", "verified_nonempty"), ("GER 2", "GER 22", "verified_nonempty"),
                 ("GBR 3", "GBR 3", "verified_nonempty"), ("GBR 4", "GBR 4", "verified_empty"),
                 ("GBR 5", None, "no_matching_track")]
    members = [dict(sail=s, tracker_sail=t, track_state=state, identity_match="exact" if t == s else "reviewed_alias",
                    candidate_for_comparison=False, overall_rank=i + 1, race_rank=i + 1 if i < 4 else None,
                    score_raw=str(i + 1) if i < 4 else "91 DNF")
               for i, (s, t, state) in enumerate(published)]
    fixes, edges = [], []
    for sail in ("USA 1", "GER 22", "GBR 3"):
        mine = [dict(sail=sail, ordinal=i, utc_us=i * 10 * SEC, lat_deg=50 + i * .0001, lon_deg=-1.0,
                     quality="valid") for i in range(19)]
        fixes += mine
        for a, b in zip(mine, mine[1:]):
            gap = sail == "USA 1" and a["ordinal"] == 12
            edges.append(dict(sail=sail, from_ordinal=a["ordinal"], to_ordinal=b["ordinal"], start_us=a["utc_us"],
                              end_us=b["utc_us"], seconds=10, gap=gap, gap_reason="time threshold" if gap else None,
                              metres=None if gap else 11.1, speed_mps=None if gap else 1.11))
    observations = dict(fixes=fixes, edges=edges, tracks=[
        dict(sail=t, source_id="src-" + t, state=state) for _, t, state in published if t])
    cohorts = dict(subject="USA 1", results=members, race=members[:4], overall=members, individual=None,
                   race_size=4, overall_size=5, configuration={}, provenance=dict(results_status="provisional"))
    nodes = [dict(id=f"R1/course/{i}", type="control_point", index=i, name=n, kind=k, marks=[])
             for i, (n, k) in enumerate(CONTROLS)]
    nodes += boat_nodes("USA 1", "src-USA 1", [40, 100, 160], ["provisional_start_proxy", "candidate", "candidate"])
    nodes += boat_nodes("GER 22", "src-GER 22", [50, 110, 170], ["provisional_start_proxy", "ambiguous", "candidate"])
    nodes += boat_nodes("GBR 3", "src-GBR 3", [None, None, 150], ["unresolved", "unresolved", "isolated"],
                        {0: "ambiguous_multiple"}.items())
    nodes.append(dict(id="R1/GBR-4", type="boat", sail="GBR 4", source_id="src-GBR 4", fixes=0))
    graph = dict(schema_version="leg-event-graph-1", method="m", race="Race 1", review_status="unreviewed",
                 limitations=[], nodes=nodes)
    return observations, cohorts, graph


def tacks_fixture(graph):
    """Leg 1 a beat with a supported shift, leg 2 a run; for every timed leg."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    rows = []
    for boat in (n for n in graph["nodes"] if n["type"] == "boat"):
        for leg in (1, 2):
            node = nodes.get(f"{boat['id']}/leg/{leg}")
            if not node or node["elapsed_s"] is None:
                continue
            a, b = (nodes[f"{boat['id']}/event/{i}"]["utc_us"] for i in (leg - 1, leg))
            half, state = (a + b) // 2, "header" if leg == 1 else "unknown"
            tack = lambda n, side, x, y, state: dict(
                tack=n, side=side, start_us=x, end_us=y, seconds=(y - x) / SEC, metres=30.0, state=state,
                state_seconds={**dict.fromkeys(("header", "lift", "average", "unknown"), 0.0), state: (y - x) / SEC},
                mean_lift_deg=None, own_course_lift_deg=None, own_course_agrees=None, segments=[[x, y, state]])
            rows.append(dict(sail=boat["sail"], source_id=boat["source_id"], leg=leg,
                             seconds=dict(port=(half - a) / SEC, starboard=(b - half) / SEC, maneuver=0.0, unknown=0.0),
                             metres=dict(port=30.0, starboard=30.0, maneuver=0.0, unknown=0.0),
                             tacks=[tack(1, "port", a, half, state),
                                    tack(2, "starboard", half, b, "lift" if leg == 1 else state)]))
    point = lambda t, d: dict(utc_us=t * SEC, axis_offset_deg=d)
    legs = [dict(leg=1, kind="beat", axis_deg=358.0, side_reason=None,
                 shift=dict(status="supported", reason=None, points=[point(0, -4.0), point(60, 0.0), point(120, 4.0)])),
            dict(leg=2, kind="run", axis_deg=178.0, side_reason=None,
                 shift=dict(status="unsupported", reason="headers and lifts are estimated on beats only", points=[]))]
    return dict(schema_version="tack-analysis-1", method="m", review_status="unreviewed", limitations=["Estimate."],
                config=dict(header_threshold_deg=2, shift_step_s=60), legs=legs, boat_legs=rows)


def straightline_fixture(graph, cohorts):
    """One clear and one unknown comparison for every tracked boat."""
    side = lambda v: dict(blocks=6, tacks=3, seconds=300.0, boats=["A", "B", "C"], progress_metres=300 * v,
                          speed_mps=v, speed_error=.02, angle_deg=-v, angle_error=.5, progress_mps=v, progress_error=.02)
    none = dict(blocks=0, tacks=0, seconds=0.0, boats=[])
    clear = dict(status="clear_difference", weaker="port", gap_mps=-.3, gap_error_mps=.03, reason=None)
    unknown = dict(status="unknown", weaker=None, gap_mps=None, gap_error_mps=None,
                   reason="too little matched sailing on port")
    boats = [n for n in graph["nodes"] if n["type"] == "boat" and n["fixes"]]
    typical = [dict(leg=1, kind="beat", cohort=c, side=s, boats=2, speed_mps=3.0, angle_deg=45.0, progress_mps=2.0)
               for c in ("race", "overall") for s in ("port", "starboard")]
    return dict(schema_version="straightline-1", method="m", limitations=["Over the ground."], typical=typical,
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                boat_legs=[dict(sail=b["sail"], source_id=b["source_id"], leg=1, kind="beat", turns=3, starboard=None,
                                port=dict(speed_mps=2.8, angle_deg=46.0, progress_mps=1.9)) for b in boats],
                comparisons=[dict(sail=b["sail"], cohort=c, own_seconds=600.0, **x) for b in boats
                             for c in ("race", "overall")
                             for x in (dict(kind="beat", port=side(-.2), starboard=side(.1), result=clear),
                                       dict(kind="run", port=none, starboard=side(.1), result=unknown))])


def laylines_fixture(graph, cohorts):
    """One clear overstand on leg 1 for every tracked boat."""
    tack = dict(tack=1, side="port", status="overstood", layline_us=20 * SEC, end_us=50 * SEC, overstood_s=30.0,
                past_m=90.0, extra_m=100.0, cause=None)
    return dict(schema_version="laylines-1", method="m", limitations=["Not a wind instrument."],
                config=dict(short_overstand_lengths=6),
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                typical=[dict(leg=1, cohort=c, boats=["A", "B"], boats_overstood=1) for c in ("race", "overall")],
                boat_legs=[dict(sail=b["sail"], source_id=b["source_id"], leg=1, judged=2, overstood=1, short=0,
                                possible=0, unknown=1, overstood_s=30.0, extra_m=100.0, extra_s=33.0,
                                tacks=[tack, dict(tack, tack=2, status="inside")])
                           for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]])


def topcone_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    value = dict(seconds=90.0, metres=310.0, needed_m=300.0, extra_m=10.0, tacks=1, places_gained=1)
    return dict(schema_version="topcone-1", method="m", limitations=["Different wind."], config=dict(distances_m=[300]),
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                typical=[dict(value, leg=1, radius_m=300, group=g, side=s, boats=["A", "B", "C"])
                         for g in ("fleet", "race", "overall") for s in (None, "left", "middle", "right")],
                approaches=[dict(value, sail=b["sail"], source_id=b["source_id"], leg=1, radius_m=300, side="left",
                                 status="measured", reason=None, entry_us=30 * SEC, place_at_entry=2, place_at_mark=1)
                            for b in boats])


def turncost_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    turn = dict(leg=1, kind="tack", onto="port", start_us=60 * SEC, end_us=66 * SEC, status="measured", reason=None,
                lost_m=11.0, lost_s=4.0, entry_mps=3.0, slowest_mps=1.0, exit_mps=2.5, turn_seconds=6.0, turn_deg=95.0,
                turn_rate_deg_s=15.8)
    return dict(schema_version="turncost-1", method="m", limitations=["Not whether it paid."],
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                noise={k: dict(samples=9, middle_m=0.0, spread_m=4.0) for k in ("tack", "gybe")},
                typical=[dict(kind=k, group=g, onto=o, boats=["A", "B", "C"], turns=6, lost_m=10.0, lost_s=4.0)
                         for k in ("tack", "gybe") for g in ("fleet", "race", "overall")
                         for o in (None, "port", "starboard")],
                turns=[dict(t, sail=b["sail"], source_id=b["source_id"]) for b in boats for t in (
                    turn, dict(turn, onto="starboard", status="unknown", reason="GPS is missing near the turn",
                               lost_m=None, lost_s=None))])


def start_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    value = dict(after_opening_s=40.0, behind_gate_boat_m=5.0, crossing_mps=3.2, crossing_share=.9, first_tack_s=None)
    after = dict(seconds=60, gained_m=15.0, behind_leader_m=25.0)
    return dict(schema_version="start-1", method="m", limitations=["Not official."], last_start_s=270.0,
                config=dict(neighbour_window_s=15),
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                typical=[dict(value, group=g, boats=["A", "B", "C"], after=[after]) for g in ("fleet", "race", "overall")],
                starts=[dict(value, sail=b["sail"], source_id=b["source_id"], status="measured", reason=None, start_us=0,
                             order=1, boats_started=3, after=[dict(after, neighbours=["A", "B", "C"], beaten=2)])
                        for b in boats])


def courseside_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    return dict(schema_version="courseside-1", method="m", limitations=["One line."],
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                legs=[dict(leg=1, long_tack=dict(side="port", share=.6),
                           paid=dict(status="not_clear", side=None, reason="neither side"))],
                typical=[dict(leg=1, group=g, boats=["A", "B", "C"], right_share=.3, left_share=.6, mean_offset_m=-90.0,
                              long_first=.7, long_second=None) for g in ("fleet", "race", "overall")],
                boat_legs=[dict(sail=b["sail"], source_id=b["source_id"], leg=1, unknown_s=0.0, supported=True,
                                seconds=dict(left=60.0, middle=0.0, right=0.0), mean_offset_m=-200.0, furthest_m=-300.0,
                                long_first=.9, long_second=.2) for b in boats])


def places_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    row = lambda b, leg, before, ladder: dict(
        sail=b["sail"], source_id=b["source_id"], leg=leg, compared=3, place_before=before, place_after=ladder[-1],
        gained=None if before is None else before - ladder[-1], ladder_places=ladder,
        ladder_us=[(60 * leg + 20 * k) * SEC for k in range(3)], step_places=[1, 2], step_boats=3)
    return dict(schema_version="places-1", method="m", limitations=["Not official."], config=dict(steps=2),
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                typical=[dict(leg=2, group=g, boats=["A", "B", "C"], gained=0) for g in ("race", "overall")],
                mark_places=[dict(sail=b["sail"], source_id=b["source_id"], control=c, place=c, boats=3)
                             for b in boats for c in (1, 2)],
                boat_legs=[x for b in boats for x in (row(b, 1, None, [None, 2, 1]), row(b, 2, 1, [1, 2, 2]))])


def shifts_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    onto = dict(lift=1, average=2, header=0, unknown=0)
    return dict(schema_version="shifts-1", method="m", limitations=["Estimated wind."],
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                legs=[dict(leg=1, status="supported", reason=None, wind=dict(kind="drift", drift_deg=-8.0))],
                typical=[dict(leg=1, group=g, boats=["A", "B", "C"], tacked=2, onto=onto) for g in ("race", "overall")],
                boat_legs=[dict(sail=b["sail"], source_id=b["source_id"], leg=1,
                                spells=[dict(tack=1, wait_s=60.0, ended="tacked")], turns=[dict(tack=1, onto="lift")])
                           for b in boats])


def timesplit_fixture(graph, cohorts):
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    part = lambda s, clear=True: dict(seconds=s, error=1.0, clear=clear)
    return dict(schema_version="timesplit-1", method="m", limitations=["Read distance and speed together."],
                cohorts={k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")},
                boat_legs=[dict(sail=b["sail"], source_id=b["source_id"], leg=1, leg_id="l", group="race", boats=["A", "B", "C"],
                                gap_s=20.0, further_m=100.0, parts=dict(turns=part(2.0, False), distance=part(30.0), speed=part(-12.0)),
                                turns=3, unmeasured_turns=1, others_unmeasured=0) for b in boats])


def extra_fixtures(graph, cohorts):
    """Held speed, roundings, gybes and gate choice, by argument name."""
    boats = [b for b in graph["nodes"] if b["type"] == "boat" and b["fixes"]]
    groups = {k: [m["tracker_sail"] for m in cohorts[k]] for k in ("race", "overall")}
    rows = lambda **k: [dict(k, sail=b["sail"], source_id=b["source_id"]) for b in boats]
    made = lambda name, **k: dict(k, schema_version=f"{name}-1", method="m", limitations=[f"Note on {name}."], cohorts=copy.deepcopy(groups))
    held = dict(status="compared", boats=["A", "B", "C"], fade=dict(speed_mps=.1, progress_mps=-.2),
                error=dict(speed_mps=.1, progress_mps=.1), result=dict(speed_mps="no_clear_change", progress_mps="no_clear_change"))
    usual = dict(controls=[1], group="race", lost_s=9.0, speed_in_mps=4.0, speed_out_mps=5.0, counts=dict(lost_s=3))
    clear = dict(status="clear", side="right")
    return dict(
        heldspeed=made("heldspeed", boat_legs=rows(leg=1, against=dict(fleet=held, race=held))),
        roundings=made("roundings", marks=[dict(controls=[1], measured=3)], typical=[dict(usual, turns=None), dict(usual, turns="none", lost_s=99.0)],
                       roundings=rows(controls=[1], marks=["Mark 1"], start_us=0, end_us=1, status="measured", reason=None, speed_in_mps=4.0,
                                      slowest_mps=2.0, speed_out_mps=5.0, lost_s=14.0, lost_in_s=1.0, lost_out_s=13.0, place=2)),
        gybes=made("gybes", legs=[dict(leg=2, paid=clear, paid_equal_gybes=dict(status="not_clear", side=None))],
                   typical=[dict(leg=2, group="race", boats=["A", "B", "C"], gybe_count=1.0, first_gybe_s=200.0, mean_offset_m=458.0)],
                   boat_legs=rows(leg=2, supported=True, mean_offset_m=99.0, gybe_count=3, first_gybe_s=100.0)),
        gatechoice=made("gatechoice", gates=[dict(leg=2, name="Gate 3", status="measured", reason=None, rounded=dict(left=2, right=1),
                                                  upwind=dict(status="likely", side="left"), outcome=dict(status="not_clear", better=None)),
                                             dict(leg=3, name="Mark 4", status="no_choice", reason="one mark")],
                        boat_legs=rows(leg=2, status="measured", side="right", reason=None, tacked_in_rounding=True)))


def windcheck_fixture():
    return dict(schema_version="windcheck-1", method="m", limitations=["Away from the course."],
                legs=[dict(leg=1, verdict="not_backed", same_way=["A"], stations=[dict(station=s) for s in "ABCDE"])])


class ResultsTest(unittest.TestCase):
    def setUp(self):
        self.obs, self.cohorts, self.graph = fixture()

    def build(self, **kw):
        return build_payload(self.obs, self.cohorts, self.graph, **kw)

    def test_boats_join_by_reviewed_identity_and_missing_are_kept(self):
        boats = {b["sail"]: b for b in self.build()["boats"]}
        self.assertEqual(set(boats), {"USA 1", "GER 2", "GBR 3", "GBR 4", "GBR 5"})
        self.assertEqual(boats["GER 2"]["events"][1]["status"], "ambiguous")
        self.assertEqual(boats["GBR 3"]["events"][2]["status"], "isolated")
        self.assertEqual(boats["GBR 3"]["events"][0]["reason"], "ambiguous_multiple")
        self.assertNotIn("elapsed_s", boats["GBR 3"]["legs"][1])
        for sail in ("GBR 4", "GBR 5"):
            self.assertEqual((boats[sail]["events"], boats[sail]["legs"], boats[sail]["track"]["ordinal"]), ([], [], []))
        self.assertEqual(boats["GBR 5"]["score_raw"], "91 DNF")

    def test_rejects_graph_that_does_not_match_the_tracks(self):
        node = lambda g, i: next(n for n in g["nodes"] if n["id"] == i)
        def drop(g, i): g["nodes"].remove(node(g, i))
        changes = {
            "schema": lambda g: g.update(schema_version="other"),
            "different source track": lambda g: node(g, "R1/USA-1").update(source_id="x"),
            "missing a tracked boat": lambda g: drop(g, "R1/USA-1"),
            "cover the course once": lambda g: drop(g, "R1/USA-1/event/1"),
            "source fixes": lambda g: node(g, "R1/USA-1/event/1").update(utc_us=101 * SEC),
            "without a reason": lambda g: node(g, "R1/GBR-3/event/1").update(reason=None),
            "agree with its boundaries": lambda g: node(g, "R1/USA-1/leg/1").update(elapsed_s=None)}
        original = self.graph
        for message, change in changes.items():
            self.graph = copy.deepcopy(original)
            change(self.graph)
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.build()

    def test_tacks_join_checked_and_summarise_cohorts(self):
        tacks = tacks_fixture(self.graph)
        made = self.build(tacks=tacks)
        boats = {b["sail"]: b for b in made["boats"]}
        self.assertEqual([x["leg"] for x in boats["GER 2"]["tacks"]], [1, 2])   # joined through its alias
        self.assertEqual(boats["GBR 3"]["tacks"], [])
        beat, run = made["tacks"]["legs"]
        self.assertEqual((beat["wind_from_deg"], run["wind_from_deg"]), (358.0, 358.0))
        self.assertEqual(beat["cohorts"]["race"], dict(boats=2, starboard_share=.5))
        self.assertEqual(run["shift"], [])
        self.assertIsNone(self.build()["tacks"])
        for message, change in {
                "schema": lambda d: d.update(schema_version="x"),
                "different source track": lambda d: d["boat_legs"][0].update(source_id="x"),
                "different legs": lambda d: d["boat_legs"].pop(0),
                "add up": lambda d: d["boat_legs"][0]["seconds"].update(port=1.0)}.items():
            bad = copy.deepcopy(tacks)
            change(bad)
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.build(tacks=bad)

    def test_straight_line_joins_and_is_checked(self):
        made = straightline_fixture(self.graph, self.cohorts)
        boats = {b["sail"]: b for b in self.build(straightline=made)["boats"]}
        beat = boats["GER 2"]["straightline"][0]
        self.assertEqual((beat["result"]["weaker"], beat["port"]["boats"]), ("port", 3))
        self.assertEqual((boats["GBR 4"]["straightline"], boats["GBR 4"]["straight_legs"]), ([], []))
        self.assertIsNone(boats["GER 2"]["straight_legs"][0]["starboard"])
        self.assertIsNone(self.build()["straightline"])
        for message, change in {
                "schema": lambda d: d.update(schema_version="x"),
                "different source track": lambda d: d["boat_legs"][0].update(source_id="x"),
                "different cohorts": lambda d: d["cohorts"]["race"].pop()}.items():
            bad = copy.deepcopy(made)
            change(bad)
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.build(straightline=bad)

    def test_laylines_join_and_are_checked(self):
        made = laylines_fixture(self.graph, self.cohorts)
        boats = {b["sail"]: b for b in self.build(laylines=made)["boats"]}
        self.assertEqual([t["tack"] for t in boats["GER 2"]["laylines"][0]["tacks"]], [1])
        self.assertEqual(boats["GBR 4"]["laylines"], [])
        self.assertIsNone(self.build()["laylines"])
        for message, change in {
                "schema": lambda d: d.update(schema_version="x"),
                "different source track": lambda d: d["boat_legs"][0].update(source_id="x"),
                "different cohorts": lambda d: d["cohorts"]["race"].pop()}.items():
            bad = copy.deepcopy(made)
            change(bad)
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.build(laylines=bad)

    def test_top_of_beat_and_turn_cost_join_and_are_checked(self):
        for name, fixture_of, field, rows in (("topcone", topcone_fixture, "topcone", "approaches"),
                                              ("turncost", turncost_fixture, "turns", "turns"),
                                              ("start", start_fixture, "start", "starts"),
                                              ("courseside", courseside_fixture, "courseside", "boat_legs"),
                                              ("places", places_fixture, "places", "boat_legs"),
                                              ("shifts", shifts_fixture, "shifts", "boat_legs")):
            made = fixture_of(self.graph, self.cohorts)
            built = self.build(**{name: made})
            boats = {b["sail"]: b for b in built["boats"]}
            self.assertTrue(boats["GER 2"][field])
            self.assertFalse(boats["GBR 4"][field] if name != "places" else boats["GBR 4"][field]["legs"])
            self.assertEqual(built[name]["typical"][0]["boats"], 3)
            self.assertIsNone(self.build()[name])
            for message, change in {
                    "schema": lambda d: d.update(schema_version="x"),
                    "different source track": lambda d: d[rows][0].update(source_id="x"),
                    "different cohorts": lambda d: d["cohorts"]["race"].pop()}.items():
                bad = copy.deepcopy(made)
                change(bad)
                with self.subTest(name + message), self.assertRaisesRegex(ValueError, message):
                    self.build(**{name: bad})

    def test_speed_rounding_and_downwind_answers_join_and_are_checked(self):
        for name, made in extra_fixtures(self.graph, self.cohorts).items():
            built = self.build(**{name: made})
            boats = {b["sail"]: b for b in built["boats"]}
            self.assertEqual((len(boats["GER 2"][name]), boats["GBR 4"][name]), (1, []))
            self.assertIsNone(self.build()[name])
            for message, change in {"schema": lambda d: d.update(schema_version="x"),
                                    "different source track": lambda d: d["roundings" if name == "roundings" else "boat_legs"][0].update(source_id="x"),
                                    "different cohorts": lambda d: d["cohorts"]["race"].pop()}.items():
                bad = copy.deepcopy(made)
                change(bad)
                with self.subTest(name + message), self.assertRaisesRegex(ValueError, message):
                    self.build(**{name: bad})

    def test_answer_from_several_races_needs_the_same_rivals(self):
        rivals = [m["tracker_sail"] for m in self.cohorts["overall"]]
        made = dict(schema_version="habits-1", subject="USA 1", rivals=rivals, races=["Race 1"], answer=dict(text="t", missing="m"))
        self.assertEqual(self.build(habits=made)["habits"], dict(text="t", missing="m", subject="USA 1", races=["Race 1"]))
        self.assertIsNone(self.build()["habits"])
        # One rival here has no track, so the other races may name one boat more. Not two, and none may be missing.
        self.assertEqual(rivals.count(None), 1)
        self.build(habits=dict(made, rivals=[r for r in rivals if r] + ["ITA 9"]))
        for bad in (dict(made, schema_version="x"), dict(made, rivals=rivals + ["ITA 8", "ITA 9"]), dict(made, rivals=[r for r in rivals if r][1:])):
            with self.assertRaises(ValueError):
                self.build(habits=bad)

    def test_wind_check_joins(self):
        self.assertEqual(self.build(windcheck=windcheck_fixture())["windcheck"]["legs"][0]["verdict"], "not_backed")
        self.assertIsNone(self.build()["windcheck"])
        with self.assertRaisesRegex(ValueError, "schema"):
            self.build(windcheck=dict(windcheck_fixture(), schema_version="x"))

    def test_time_split_joins_and_is_checked(self):
        made = timesplit_fixture(self.graph, self.cohorts)
        built = self.build(timesplit=made)
        row = {b["sail"]: b for b in built["boats"]}["GER 2"]["timesplit"][0]
        self.assertEqual((row["boats"], row["parts"]["distance"]["seconds"]), (3, 30.0))
        self.assertIsNone(self.build()["timesplit"])
        for message, change in {"schema": lambda d: d.update(schema_version="x"),
                                "different source track": lambda d: d["boat_legs"][0].update(source_id="x"),
                                "different cohorts": lambda d: d["cohorts"]["race"].pop()}.items():
            bad = copy.deepcopy(made)
            change(bad)
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                self.build(timesplit=bad)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_page_scripts_parse(self):
        for script in sorted((ROOT / "coach/web").glob("*.js")):
            r = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_every_question_has_a_real_task_view_and_place_in_the_plan(self):
        backlog, plan = (f.read_text(encoding="utf-8") for f in (ROOT / "plan/tasks.md", OLD / "coaching-questions.md"))
        # The older results workspace still references its archived engineering task IDs.
        backlog += (OLD / "tasks-pre-debrief-reconciliation.md").read_text(encoding="utf-8")
        asked = [q for g in self.build()["questions"] for q in g["questions"]]
        self.assertEqual((len(asked), len({q["id"] for q in asked})), (25, 25))
        shown = {v["id"] for v in VIEWS if v["available"]} | {None}
        for q in asked:
            self.assertIn(q["text"], plan)
            self.assertIn(q["view"], shown)
            self.assertTrue(q["tasks"])
            for t in q["tasks"]:
                self.assertIn(f"| {t} ", backlog)

    def test_unavailable_views_name_a_real_task_and_carry_no_numbers(self):
        backlog = (ROOT / "plan/tasks.md").read_text(encoding="utf-8")
        backlog += (OLD / "tasks-pre-debrief-reconciliation.md").read_text(encoding="utf-8")
        missing = [v for v in VIEWS if not v["available"]]
        self.assertEqual([v["id"] for v in missing], ["gaps", "wind", "polar", "debrief"])
        for v in missing:
            self.assertTrue(v["tasks"])
            for t in v["tasks"]:
                self.assertRegex(backlog, rf"\| {t['id']} {re.escape(t['title'])}")
            self.assertNotRegex(v["will_show"] + v["meanwhile"], r"\d")

    def test_page_is_self_contained_and_escapes_data(self):
        self.graph["limitations"] = ["</script><script>alert(1)</script>/*RESULTS_UI*/&"]
        payload = self.build()
        page = render_html(payload)
        data = page.split('id="payload">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(data), json.loads(json.dumps(payload)))
        self.assertNotRegex(data, "[<>&]")
        page = page.replace('"http://www.w3.org/2000/svg"', "")  # a name, never fetched
        self.assertNotRegex(page, r"https?://|<link rel=.stylesheet|<script src|@import")
        self.assertIn("default-src 'none'", page)

    def test_private_output_only(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("docs", "Docs"):
                (Path(folder) / name / "sub").mkdir(parents=True, exist_ok=True)
                for target in (Path(folder, name, "r.html"), Path(folder, name, "sub", "r.html")):
                    with self.assertRaisesRegex(ValueError, "outside docs"):
                        write_private(target, "x")
                    self.assertFalse(target.exists())
            with self.assertRaises(ValueError):
                write_private(Path(folder, "absent", "r.html"), "x")
            out = Path(folder, "r.html")
            write_private(out, "é")
            self.assertEqual(out.read_text(encoding="utf-8"), "é")
            with self.assertRaises(FileExistsError):
                write_private(out, "y")

    @unittest.skipUnless(shutil.which("node"), "Node.js required for the selection model")
    def test_javascript_selection_model(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "fixture.json"
            data.write_text(json.dumps(self.build(tacks=tacks_fixture(self.graph))), encoding="utf-8")
            r = subprocess.run(["node", "--test", str(ROOT / "tests/test_results_model.js")], text=True,
                               encoding="utf-8", capture_output=True, env={**os.environ, "RESULTS_FIXTURE": str(data)})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
