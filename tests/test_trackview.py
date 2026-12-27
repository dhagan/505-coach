"""The phone tracks: the leaders' side is the short report's, and the sums on paper add up."""
import json
from math import cos, radians
import re
import shutil
import subprocess
import unittest
from unittest import mock

from coach import gains, summary, trackview
from coach.gate import SEC, PathTrack


class TrackviewTest(unittest.TestCase):
    def test_leaders_sides_are_measured_from_the_line_between_the_marks(self):
        offsets = {(1, "A"): -400.0, (1, "B"): -300.0, (1, "C"): 10.0, (2, "A"): 500.0}
        self.assertEqual(trackview.lanes(offsets, 1, ["A", "B", "C", "D"]), "2 of 3 left")
        self.assertEqual(trackview.lanes(offsets, 2, ["A", "B"]), "All 1 right")
        self.assertIsNone(trackview.lanes(offsets, 3, ["A"]))

    def test_a_race_the_boat_missed_has_no_legs_and_does_not_stop_the_rest(self):
        files = dict(pieces=dict(race="Race 9", pieces=[], leaders=["A"], boat_legs=[], legs=[dict(leg=1, kind="beat", name="Beat 1")]),
                     maneuvers=dict(leg_references=[]), legs=dict(nodes=[]), courseside=dict(boat_legs=[]), gybes=dict(boat_legs=[]),
                     cohorts=dict(subject="US", results=[], race=[]), straightline=dict(blocks=[]))
        with mock.patch.object(trackview.index, "read", lambda folder, name: files[name]), mock.patch.object(trackview.index, "paths_of", lambda *a: ({}, {})):
            self.assertEqual(trackview.build("x", "y", "z", "US"), dict(boat="US", race="Race 9", legs=[]))

    def test_the_tracks_and_the_short_report_give_a_piece_the_same_speed_and_angle(self):
        block = lambda sail, minute, speed, angle, side="port": dict(sail=sail, leg=1, slot=minute, side=side, start_us=(minute * 60 + 5) * SEC, end_us=(minute * 60 + 55) * SEC,
                                                                      seconds=50.0, speed_mps=speed, angle_deg=angle, progress_mps=speed * cos(radians(angle)))
        blocks = [block("US", 0, 2.6, 50.0), block("US", 1, 2.8, 48.0), block("US", 2, 3.5, 40.0), *(block(s, m, 3.0, 45.0) for s in "ABC" for m in (0, 1)),
                  *(block(s, 2, 3.0, 45.0) for s in "AB"), block("C", 2, 3.0, 45.0, "starboard")]           # two on our tack in the last minute is too few
        pieces = [dict(id=str(n), sail="US", leg=1, kind="straight", side="port", title=f"Port {n}", turned=None, start_us=a * SEC, end_us=b * SEC, bl=-20.0, near_bl=0.0,
                       agree=[3, 3], left_m=0.0, doubts=[]) for n, (a, b) in enumerate(((0, 120), (120, 180)))]
        fleet = "US", "A", "B", "C"
        cohorts = dict(subject="US", results=[], race=[dict(tracker_sail=s, race_rank=n) for s, n in zip(fleet, (20, 1, 2, 3))])
        for kind, turn, said in (("beat", "tack", "4\u00b0 lower, 0.6 kn slower"), ("run", "gybe", "4\u00b0 deeper, 0.6 kn slower")):
            files = dict(pieces=dict(race="Race 9", pieces=pieces, leaders=["A", "B", "C"], legs=[dict(leg=1, kind=kind, name=f"{kind.capitalize()} 1")],
                                     boat_legs=[dict(leg=1, sail=s, begin_us=0, end_us=180 * SEC, total_bl=-40.0, start_bl=None) for s in fleet]),
                         maneuvers=dict(leg_references=[dict(leg=1, turn_label=turn, axis_deg=0.0)]), legs=dict(nodes=[dict(index=n, marks=[], type="control_point") for n in (0, 1)]),
                         courseside=dict(boat_legs=[]), gybes=dict(boat_legs=[]), cohorts=cohorts, straightline=dict(blocks=blocks))
            path = PathTrack([(t * SEC, (0.0, 3.0 * t), t, True) for t in range(0, 181, 5)], [True] * 36, "x")
            with mock.patch.object(trackview.index, "read", lambda folder, name: files[name]), mock.patch.object(trackview.index, "paths_of", lambda *a: (dict.fromkeys(fleet, path), {})):
                tracks = [p["like"] for p in trackview.build("x", "y", "z")["legs"][0]["pieces"]]
            report = summary.Race.__new__(summary.Race)
            report.me, report.kinds, report.leaders, report.legs = "US", {1: kind}, gains.others_in_top(cohorts, "US", 10), [dict(leg=1, side=None)]
            report.d = dict(straightline=dict(blocks=blocks), turncost=dict(turns=[]), laylines=dict(boat_legs=[]), roundings=dict(roundings=[]))
            words = [report.cause(dict(p, way=-1)) for p in pieces]
            self.assertEqual(tracks, [said, None])
            self.assertTrue(words[0].startswith(said + " ("), words[0])
            self.assertIn("Not your speed", words[1])

    def test_the_page_lists_the_start_and_names_the_winner_only_if_drawn(self):
        page = trackview.PAGE.read_text(encoding="utf-8")
        self.assertIn("<td>The start</td>", page)
        self.assertIn("l.others.some(o=>o.place===1)", page)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_page_rounds_like_the_short_report(self):
        num = re.search(r"num=v=>.*?;", trackview.PAGE.read_text(encoding="utf-8"))[0]
        got = subprocess.run(["node", "-e", f"const {num}console.log(JSON.stringify([-20.504,-8.502,2.48,-0.3].map(num)))"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(got), ["\u221221", "\u22129", "+2", "0"])


if __name__ == "__main__":
    unittest.main()
