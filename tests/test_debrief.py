import json
import tempfile
import unittest
from pathlib import Path
from coach import debrief

class DebriefTest(unittest.TestCase):
    def test_every_question_has_deterministic_explicit_empty_answer(self):
        a=debrief.build({})
        self.assertEqual(a,debrief.build({}))
        self.assertEqual(len(a["rows"]),46)
        self.assertEqual(len({r["id"] for r in a["rows"]}),46)
        for r in a["rows"]:
            self.assertEqual(r["how_sure"],"Not enough data")
            self.assertTrue(r["how_we_know"])
        self.assertEqual(debrief.render(a),debrief.render(debrief.build({})))

    def test_start_and_neighbor_gain_are_low_confidence_with_evidence(self):
        start=dict(sail="USA 9252",after_opening_s=40,order=13,boats_started=83,
            crossing_share=.9,first_tack_s=100,after=[dict(seconds=60,gained_m=10.1,neighbours=["p"])])
        data={"start":{"starts":[start]}}
        by={r["id"]:r for r in debrief.build(data)["rows"]}
        self.assertIn("40s",by["R2"]["answer"])
        self.assertIn("+2.0 BL",by["R3"]["answer"])
        self.assertEqual(by["R3"]["how_sure"],"Low")
        self.assertEqual(by["R3"]["evidence"][0]["pointer"],"/starts/0")
        self.assertEqual(by["E2"]["how_sure"],"Not enough data")

    def test_load_only_current_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"start.json"; p.write_text("{}")
            self.assertEqual(debrief.load(tmp,set()),({},{}))
            d,h=debrief.load(tmp,{"start"})
            self.assertIn("start",d); self.assertEqual(len(h["start"]),64)

    def test_published_members_kept_and_own_excluded(self):
        members=[dict(tracker_sail="USA 9252",track_state="verified_nonempty",supported_edges=1),
                 dict(tracker_sail="OTHER",track_state="verified_nonempty",supported_edges=1),
                 dict(tracker_sail=None,track_state="no_matching_track")]
        data={"cohorts":{"race":members,"overall":members},
              "start":{"starts":[dict(sail="USA 9252",after_opening_s=40,order=1,boats_started=2,
                                      crossing_share=1,first_tack_s=None,after=[]),
                                  dict(sail="OTHER",after_opening_s=70)]}}
        report=debrief.build(data)
        self.assertEqual(report["cohorts"]["race"]["members"],3)
        self.assertEqual(report["cohorts"]["race"]["with_tracks"],2)
        l1=next(r for r in report["rows"] if r["id"]=="L1")
        self.assertIn("70s",l1["answer"]); self.assertIn("1 peers",l1["answer"])

    def test_render_escapes_text(self):
        self.assertIn("&lt;script&gt;",debrief.render(debrief.build({},subject="<script>")))
