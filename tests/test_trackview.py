"""The phone tracks: the leaders' side is the short report's, and the sums on paper add up."""
import json
import re
import shutil
import subprocess
import unittest
from unittest import mock

from coach import trackview


class TrackviewTest(unittest.TestCase):
    def test_leaders_sides_are_measured_from_the_line_between_the_marks(self):
        offsets = {(1, "A"): -400.0, (1, "B"): -300.0, (1, "C"): 10.0, (2, "A"): 500.0}
        self.assertEqual(trackview.lanes(offsets, 1, ["A", "B", "C", "D"]), "2 of 3 left")
        self.assertEqual(trackview.lanes(offsets, 2, ["A", "B"]), "All 1 right")
        self.assertIsNone(trackview.lanes(offsets, 3, ["A"]))

    def test_a_race_the_boat_missed_has_no_legs_and_does_not_stop_the_rest(self):
        files = dict(pieces=dict(race="Race 9", pieces=[], leaders=["A"], boat_legs=[], legs=[dict(leg=1, kind="beat", name="Beat 1")]),
                     maneuvers=dict(leg_references=[]), legs=dict(nodes=[]), courseside=dict(boat_legs=[]), gybes=dict(boat_legs=[]), cohorts=dict(subject="US"))
        with mock.patch.object(trackview.index, "read", lambda folder, name: files[name]), mock.patch.object(trackview.index, "paths_of", lambda *a: ({}, {})):
            self.assertEqual(trackview.build("x", "y", "z", "US"), dict(boat="US", race="Race 9", legs=[]))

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
