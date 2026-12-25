import json
import tempfile
import unittest
from pathlib import Path

from coach.gate import SEC, PathTrack
from coach.legs import (NO_APPROACH, StaticMark, boat_events, close_windows, course_route, explain,
                        gate_passages, line_passages, mark_passages, order_passages, possible, read_config, sailed,
                        usual_times)
from coach.split_check import compare, read_split, seconds, summarize


def path(points, support=None, source="boat"):
    rows = [(int(t * SEC), p, i, True) for i, (t, p) in enumerate(points)]
    return PathTrack(rows, [True] * (len(rows) - 1) if support is None else support, source)


def fixed(x, y, source="mark"):
    return StaticMark(path([(0, (x, y))], source=source))


def line_track(waypoints, speed=5, step=2, start=0):
    """Fixes every `step` seconds along straight lines between waypoints."""
    out, t = [(start, waypoints[0])], start
    for a, b in zip(waypoints, waypoints[1:]):
        n = max(1, round(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** .5 / speed / step))
        for k in range(1, n + 1):
            t += step
            out.append((t, (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)))
    return out


CONTROLS = [dict(index=0, name="Start", marks=["A", "B"], kind="line"),
            dict(index=1, name="Top", marks=["T"], kind="mark"),
            dict(index=2, name="Gate", marks=["P", "S"], kind="line"),
            dict(index=3, name="Top 2", marks=["T2"], kind="mark"),
            dict(index=4, name="Finish", marks=["F", "G"], kind="line")]
MARKS = dict(A=fixed(-30, 0), B=fixed(30, 0), T=fixed(0, 1000), P=fixed(-30, 100), S=fixed(30, 100),
             T2=fixed(300, 1000), F=fixed(270, 0), G=fixed(330, 0))
COURSE = [(0, 0), (-5, 1000), (0, 90), (300, 1005), (300, -50)]


class LegsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = read_config()[0]

    def events(self, track, start=True, end=2000):
        first = dict(utc_us=0, bracket_us=[0, SEC], boat_ordinals=[0], guard_source_id="g",
                     guard_ordinals=[0], limit_source_id="l", limit_ordinals=[0])
        begin = dict(status="candidate", candidates=[first]) if start else dict(
            status="no_supported_candidate", candidates=[])
        return boat_events("USA 1", track, begin, CONTROLS, MARKS, 0, end * SEC, self.cfg)

    def test_whole_course_in_order(self):
        e = self.events(path(line_track(COURSE)))
        self.assertEqual([x["status"] for x in e], ["provisional_start_proxy"] + ["candidate"] * 4)
        times = [x["utc_us"] for x in e]
        self.assertEqual(times, sorted(times))
        self.assertAlmostEqual(e[1]["distance_m"], 5, places=1)
        self.assertEqual(e[2]["basis"], "line_crossing")

    def test_closest_point_is_analytic_and_keeps_lineage(self):
        found = mark_passages(path([(0, (-40, 10)), (10, (40, 10))]), fixed(0, 0), 0, 10 * SEC, self.cfg)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["utc_us"], 5 * SEC)
        self.assertAlmostEqual(found[0]["distance_m"], 10)
        self.assertEqual(found[0]["boat_ordinals"], [0, 1])

    def test_moving_mark(self):
        mark = path([(0, (0, 0)), (10, (0, 20))], source="m")
        found = mark_passages(path([(0, (-40, 10)), (10, (40, 10))]), mark, 0, 10 * SEC, self.cfg)
        self.assertAlmostEqual(found[0]["distance_m"], 0, places=6)

    def test_truncated_approach_is_not_a_passage(self):
        # Boat is still closing when its track becomes unsupported.
        track = path([(0, (-50, 0)), (5, (-20, 0)), (10, (20, 0)), (15, (50, 0))], [True, False, True])
        self.assertEqual(mark_passages(track, fixed(0, 0), 0, 15 * SEC, self.cfg), [])

    def test_gap_at_mark_reported_and_not_bridged(self):
        pts = line_track(COURSE)
        top = min(range(len(pts)), key=lambda i: abs(pts[i][1][1] - 1000) + abs(pts[i][1][0] + 5))
        support = [not top - 2 <= i <= top + 1 for i in range(len(pts) - 1)]
        e = self.events(path(pts, support))
        self.assertIsNone(e[1]["utc_us"])
        self.assertIn("unsupported", e[1]["reason"])
        self.assertEqual(e[2]["status"], "candidate")

    def test_missed_mark_does_not_take_a_later_lap(self):
        one, two, three = ({"utc_us": t} for t in (10, 20, 30))
        # First control only seen late; keeping it would discard both later controls.
        self.assertEqual(order_passages([[three], [one], [two]], 0), [None, one, two])
        self.assertEqual(order_passages([[one, three], [two]], 0), [one, two])
        self.assertEqual(order_passages([[one]], 10), [None])
        self.assertEqual(order_passages([[], []], 0), [None, None])

    def test_retired_boat_keeps_the_first_lap(self):
        top, gate = {"utc_us": 10}, {"utc_us": 20}
        # The same two marks are rounded again on the second lap, which this boat never sailed.
        self.assertEqual(order_passages([[top], [gate], [top], [gate]], 0), [top, gate, None, None])

    def test_first_of_two_close_marks_is_kept_when_the_boat_comes_back_past_it(self):
        # Passes the first mark, rounds the second 60 m on, then passes nearer the first again.
        track = path(line_track([(0, -200), (12, 0), (12, 60), (0, 60), (0, -200)], step=1))
        first, second = fixed(0, 0), fixed(6, 60)
        one = mark_passages(track, first, 0, track.times[-1], self.cfg, returns=True)
        two = mark_passages(track, second, 0, track.times[-1], self.cfg, returns=True)
        self.assertEqual(len(mark_passages(track, first, 0, track.times[-1], self.cfg)), 1)
        chosen = order_passages([one, two], 0)
        self.assertTrue(chosen[0]["returned"])
        self.assertLess(chosen[0]["utc_us"], chosen[1]["utc_us"])
        # With nothing after it, the closest pass is the one used.
        self.assertNotIn("returned", order_passages([one], 0)[0])

    def test_passes_far_from_the_fleets_time_are_dropped(self):
        events = [[dict(status="provisional_start_proxy", utc_us=0), dict(status="candidate", utc_us=t * SEC)]
                  for t in range(95, 106)]
        usual = usual_times(events, CONTROLS[:2], 0, self.cfg)
        self.assertEqual(usual, [None, 100])
        at = lambda *t: [[{"utc_us": x * SEC} for x in t]]
        self.assertEqual(possible(at(5, 59, 60, 175, 176, 600), usual, 0, self.cfg), at(60, 175))
        # Too few boats to know what is usual, so nothing is dropped.
        usual = usual_times(events[:9], CONTROLS[:2], 0, self.cfg)
        self.assertEqual(possible(at(5, 600), usual, 0, self.cfg), at(5, 600))

    def test_close_rounding_that_never_reaches_line(self):
        gate = [MARKS["P"], MARKS["S"]]
        # Rounds S two metres outside and three metres short of the line.
        track = path(line_track([(60, 400), (32, 103), (90, 400)]))
        found = gate_passages(track, CONTROLS[2], gate, [MARKS["T"]], 0, 500 * SEC, self.cfg)
        self.assertEqual([(f["basis"], f["nearest_mark"]) for f in found], [("close_mark_approach", "S")])
        far = path(line_track([(0, 400), (0, 130), (90, 400)]))
        self.assertEqual(gate_passages(far, CONTROLS[2], gate, [MARKS["T"]], 0, 500 * SEC, self.cfg), [])

    def test_line_direction_and_extent(self):
        line, origin = [MARKS["F"], MARKS["G"]], [MARKS["T2"]]
        run = lambda a, b: line_passages(path(line_track([a, b])), line, origin, 0, 500 * SEC, self.cfg)
        self.assertEqual(len(run((300, 100), (300, -100))), 1)
        self.assertEqual(run((300, -100), (300, 100)), [])
        self.assertEqual(run((400, 100), (400, -100)), [])

    def test_retired_boat_crossing_finish_is_isolated(self):
        e = self.events(path(line_track([(0, 0), (200, 50), (300, 300), (300, -50)])))
        self.assertEqual([x["status"] for x in e[1:]], ["unresolved"] * 3 + ["isolated"])
        self.assertEqual(e[1]["reason"], NO_APPROACH)

    def test_unresolved_start_keeps_later_events(self):
        e = self.events(path(line_track(COURSE)), start=False)
        self.assertEqual((e[0]["status"], e[0]["utc_us"]), ("unresolved", None))
        self.assertEqual(e[1]["status"], "candidate")

    def test_sail_home_does_not_make_finish_ambiguous(self):
        e = self.events(path(line_track(COURSE + [(500, 100), (300, 60), (300, -60)])))
        self.assertEqual((e[4]["status"], e[4]["candidate_count"]), ("candidate", 2))
        self.assertLess(e[4]["utc_us"], 800 * SEC)

    def test_window_filter_never_drops_a_near_edge(self):
        track = path(line_track([(-500, 30), (500, 30)], speed=40, step=3))
        mark = fixed(0, 0)
        kept = set(close_windows(track, [mark], 0, track.times[-1], 60))
        for a, b in zip(track.times, track.times[1:]):
            if min(abs(track.at(a)[0][0]), abs(track.at(b)[0][0])) <= 60:
                self.assertIn((a, b), kept)
        self.assertLess(len(kept), len(track.times) - 1)

    def test_sailed_excludes_gaps(self):
        track = path([(0, (0, 0)), (10, (50, 0)), (20, (100, 0)), (30, (150, 0))], [True, False, True])
        metres, support = sailed(track, 0, 30 * SEC)
        self.assertAlmostEqual(metres, 100)
        self.assertAlmostEqual(support, 2 / 3)

    def test_static_mark_needs_one_position(self):
        with self.assertRaises(ValueError):
            StaticMark(path([(0, (0, 0)), (1, (1, 1))]))

    def test_config_rejects_bad_values(self):
        with tempfile.TemporaryDirectory() as d:
            for bad in (0, -1, True, "60"):
                p = Path(d) / "c.json"
                p.write_text(json.dumps({**self.cfg, "mark_passage_radius_m": bad}))
                with self.assertRaises(ValueError):
                    read_config(p)

    def test_route_order_and_shape(self):
        item = lambda u, *m: dict(uuid=u, name=u + " ", hasTwoPoints=len(m) == 2,
                                  positionedItems=[dict(name=n + " ") for n in m])
        meta = dict(mapItems=[item("f", "F", "G"), item("s", "A", "B"), item("t", "T")],
                    raceDefaultRouteUUID="r", routes=dict(r=dict(control_points=["s", "t", "f"])))
        route = course_route(json.dumps(dict(metadata=meta)))
        self.assertEqual([(c["name"], c["marks"]) for c in route],
                         [("s", ["A", "B"]), ("t", ["T"]), ("f", ["F", "G"])])
        meta["routes"]["r"]["control_points"] = ["t", "f"]
        with self.assertRaises(ValueError):
            course_route(json.dumps(dict(metadata=meta)))


class SplitCheckTest(unittest.TestCase):
    def graph(self):
        ev = lambda c, t: dict(id=f"R1/USA-1/event/{c}", type="boundary_event", control=c, name=f"M{c}",
                               status="candidate" if t else "unresolved", utc_us=t and t * SEC)
        return dict(race="Race 1", review_status="unreviewed", signal_utc_us=100 * SEC,
                    nodes=[ev(1, 161), ev(2, 230), ev(3, None)])

    def test_cumulative_comparison(self):
        head = "MapItem: x\n505\nPos,Name,Short,Country,After,Leg pos,Leg time\n"
        with tempfile.TemporaryDirectory() as d:
            files = []
            for i, leg in enumerate(("01:00", "00:50", "-")):
                files.append(Path(d) / f"{i}.csv")
                files[-1].write_text(head + f"1,N,USA 1,,+00:00,1,{leg}\n")
            self.assertEqual(read_split(files[0]), {"USA 1": 60})
            rows = compare(self.graph(), files)
        self.assertEqual([r["difference_s"] for r in rows], [1, 20, None])
        s = summarize(rows, 10)
        self.assertEqual((s[0]["beyond_tolerance"], s[1]["beyond_tolerance"], s[2]["neither"]),
                         ([], ["USA 1"], ["USA 1"]))

    def test_split_time_format(self):
        self.assertEqual([seconds(x) for x in ("18:20", "1:02:03", "-", "")], [1100, 3723, None, None])

    def test_explain_requires_known_boat(self):
        with self.assertRaises(ValueError):
            explain(self.graph(), "USA 2")


if __name__ == "__main__":
    unittest.main()
