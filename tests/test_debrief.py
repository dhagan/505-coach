import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from coach import cohorts, debrief

def track(sail, edges=5):
    return dict(sail=sail,state="verified_nonempty",quality=dict(supported_edges=edges))

def start(sail, after):
    return dict(sail=sail,after_opening_s=after,order=1,boats_started=3,crossing_share=1,first_tack_s=None,after=[])

def published(*scores):
    """Published lines in overall order: (sail, race rank or code)."""
    return [dict(sail=s,overall_rank=i,score_raw=str(r),score_points=9,discarded=False,
                 scoring_code=r if isinstance(r,str) else None,race_rank=None if isinstance(r,str) else r)
            for i,(s,r) in enumerate(scores,1)]

def made_up():
    """A small race: our boat is published as USA 9252 and tracked as USA 1."""
    c=cohorts.reconcile(published(("GER 1",2),("USA 9252",1),("GBR 2",3),("FRA 3","DNF")),
                        dict(tracks=[track("GER 1"),track("USA 1"),track("FRA 3")]),{"USA 9252":"USA 1"},
                        subject="USA 9252",race_size=3,overall_size=4)
    return {"cohorts":dict(c,provenance=dict(results_status="provisional")),
            "start":dict(race="Race 7",starts=[start("GER 1",70),start("USA 1",40),start("FRA 3",90)])}

class DebriefTest(unittest.TestCase):
    def test_every_question_has_deterministic_explicit_empty_answer(self):
        a=debrief.build({})
        self.assertEqual(a,debrief.build({}))
        self.assertEqual(len(a["rows"]),49)
        self.assertEqual(len({r["id"] for r in a["rows"]}),49)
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

    def test_habits_come_only_from_the_path_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            race=Path(tmp)/"race"; race.mkdir()
            for p in (race/"habits.json",Path(tmp)/"habits.json"): p.write_text(json.dumps(dict(at=p.parent.name)))
            self.assertEqual(debrief.load(race),({},{}))
            self.assertEqual(debrief.load(race,{"habits"}),({},{}))
            for ready in (None,set()):
                d,h=debrief.load(race,ready,habits=Path(tmp)/"habits.json")
                self.assertEqual((d["habits"]["at"],len(h["habits"])),(Path(tmp).name,64))
            with self.assertRaises(FileNotFoundError): debrief.load(race,habits=Path(tmp)/"none.json")

    def test_time_split_is_loaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/"timesplit.json").write_text("{}")
            self.assertIn("timesplit",debrief.load(tmp,{"timesplit"})[0])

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
        self.assertRegex(l1["answer"],r"\b70 ?s"); self.assertRegex(l1["answer"],r"\b1\b(?! ?s)")

    def test_the_card_is_linked_only_when_there_is_one(self):
        report=debrief.build({})
        self.assertNotIn("target-card",debrief.render(report))
        self.assertIn('href="target-card.html"',debrief.render(report,"target-card.html"))

    def test_render_escapes_text(self):
        self.assertIn("&lt;script&gt;",debrief.render(debrief.build({},subject="<script>")))
        self.assertNotIn("<script>",debrief.render(debrief.build({},subject="<script>")))

    def test_groups_stay_separate_and_our_boat_is_left_out(self):
        report=debrief.build(made_up())
        race,overall=report["cohorts"]["race"],report["cohorts"]["overall"]
        self.assertEqual((race["size"],race["with_tracks"],race["compared_with"],race["includes_us"]),(3,2,1,True))
        self.assertEqual((overall["size"],overall["with_tracks"],overall["compared_with"]),(4,3,2))
        self.assertEqual((race["source"],overall["source"]),("published results","published standings"))
        self.assertEqual((race["without_tracks"],overall["without_finish"]),(["GBR 2"],["FRA 3"]))
        l1=next(r for r in report["rows"] if r["id"]=="L1")["answer"]
        self.assertRegex(l1,r"\b70 ?s"); self.assertRegex(l1,r"\b80 ?s")
        text,_=debrief.Report(made_up(),"USA 1").groups("start","starts",lambda r:r["after_opening_s"],label=lambda v:debrief.fmt(v,0))
        self.assertEqual(text,"race top 3: 70 (1 peers); overall top 4: 80 (2 peers)")

    def test_alias_is_followed_and_named(self):
        for asked in (None,"USA 9252","USA 1"):
            report=debrief.build(made_up(),subject=asked)
            self.assertEqual(report["subject"],"USA 9252")
            self.assertIn("40s",next(r for r in report["rows"] if r["id"]=="R2")["answer"])
        self.assertEqual(report["cohorts"]["race"]["aliases"],[dict(sail="USA 9252",tracked_as="USA 1")])
        self.assertIn("USA 9252 was tracked as USA 1.",debrief.render(report))

    def test_published_order_wins_over_gps_and_gps_order_is_provisional(self):
        # The start order (and any GPS finish) disagrees with the published one; membership does not move.
        self.assertEqual([m["sail"] for m in made_up()["cohorts"]["race"]],["USA 9252","GER 1","GBR 2"])
        c=cohorts.unpublished([dict(sail="GER 1",overall_rank=1),dict(sail="USA 9252",overall_rank=2)],
                              dict(tracks=[track("GER 1"),track("USA 9252"),track("GBR 2")]),{},["GBR 2","GER 1"],
                              subject="USA 9252",race_size=15,overall_size=2)
        report=debrief.build({"cohorts":dict(c,provenance=dict(results_status="unpublished"))})
        race,overall=report["cohorts"]["race"],report["cohorts"]["overall"]
        self.assertEqual((race["source"],race["size"],race["members"]),("GPS provisional",15,2))
        self.assertEqual((overall["source"],overall["without_finish"]),("published standings",["USA 9252"]))
        page=debrief.render(report)
        self.assertIn("Race top 15: order from GPS, provisional, not the official result. Only 2 found.",page)
        self.assertIn("We have no finish in this race. 1 boat in the fleet has no GPS finish.",page)

    def test_missing_finish_is_said_not_filled(self):
        finishes=debrief.build(made_up())["finishes"]
        self.assertEqual(finishes["ours"]["race_rank"],1)
        self.assertEqual(finishes["without_finish"],[dict(sail="FRA 3",scoring_code="DNF")])
        self.assertEqual(debrief.finish_line(finishes),"1 boat in the fleet has no published finish (DNF).")
        self.assertIn("not enough data",debrief.render(debrief.build({})))

    def test_boat_lengths_have_a_sign_only_when_there_is_a_difference(self):
        self.assertEqual([debrief.bl(x) for x in (10.1,-10.1,0,-0.01,0.01)],["+2.0 BL","-2.0 BL","0.0 BL","0.0 BL","0.0 BL"])
        self.assertEqual([debrief.fmt(x) for x in (1.25,-1.25,-0.01)],["1.2","-1.2","0.0"])

    def test_build_only_reads_and_repeats_exactly(self):
        data=made_up(); before=copy.deepcopy(data)
        debrief.render(debrief.build(data))
        self.assertEqual(data,before)
        # Fresh processes with different hash seeds, so no answer can depend on set order.
        root=debrief.ROOT
        code=("import json;from tests.test_debrief import made_up;from coach import debrief;"
              "r=debrief.build(made_up());print(json.dumps(r));print(debrief.render(r))")
        made={subprocess.run([sys.executable,"-c",code],cwd=root,env={**os.environ,"PYTHONHASHSEED":seed},
                             check=True,capture_output=True).stdout for seed in "123"}
        self.assertEqual(len(made),1)

    def test_page_has_four_columns_and_every_question_in_order(self):
        report=debrief.build(made_up()); page=debrief.render(report)
        self.assertEqual(re.findall(r'data-id="(\w+)"',page),[q["id"] for q in debrief.questions()])
        self.assertEqual(re.findall(r"<h2 id=.*?>(.*?) <",page),list(debrief.TITLES.values()))
        heads=re.findall(r'columnheader">(.*?)<',page)
        self.assertEqual(heads,list(debrief.COLUMNS)*7)
        self.assertNotIn("<details open",page)
        self.assertIn("<h1>Race 7 debrief</h1>",page)

    def test_repeated_evidence_is_kept_once(self):
        report=debrief.build(made_up())
        for r in report["rows"]:
            self.assertEqual(len(r["evidence"]),len({(e["artifact"],e["pointer"]) for e in r["evidence"]}),r["id"])
