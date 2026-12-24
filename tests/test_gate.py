import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from coach.gate import (PathTrack, SEC, crossings, guard_matches, moving_segment_crossings,
                        prior_race_nomination, read_config, sustained_motion)
from coach.course_context import extract


def path(points,support=None,source="fixture"):
    rows=[(int(t*SEC),p,i,True) for i,(t,p) in enumerate(points)]
    return PathTrack(rows,[True]*(len(rows)-1) if support is None else support,source)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.config=read_config()[0]

    def test_first_race_no_prior_rank_and_repeat_exclusion(self):
        self.assertEqual(prior_race_nomination(1,[{"rank":10,"sail":"A"}])["status"],"appointment_unknown")
        self.assertEqual(prior_race_nomination(1,[],official_nominee="B")["candidate"],"B")
        rows=[{"rank":i,"sail":s} for i,s in [(9,"A"),(10,"B"),(11,"C"),(12,"D")]]
        self.assertEqual(prior_race_nomination(2,rows,already_used=["B"],unavailable=["C"])["candidate"],"D")
        self.assertEqual(prior_race_nomination(2,rows,rank=8)["candidate"],"A")
        with self.assertRaises(ValueError):prior_race_nomination(2,rows+[{"rank":10,"sail":"E"}])

    def test_moving_finite_segment_root(self):
        # At half time the boat crosses y=0 at x=5; moving endpoint length 15.
        found=moving_segment_crossings((0,0),(10,0),(20,0),(6,-5),(4,5),(0,1),3,0)
        self.assertEqual(len(found),1)
        self.assertAlmostEqual(found[0]["fraction"],.5)
        self.assertAlmostEqual(found[0]["distance_along_gate_m"],5)
        self.assertAlmostEqual(found[0]["gate_length_m"],15)
        self.assertEqual(moving_segment_crossings((0,0),(10,0),(20,0),(26,-5),(24,5),(0,1),3,0),[])
        self.assertEqual(moving_segment_crossings((0,0),(10,0),(20,0),(6,5),(4,-5),(0,1),3,0),[])

    def test_rotating_gate_nonlinear_root(self):
        # The moving gate rotates; cross(g(t), b(t)) is genuinely quadratic.
        found=moving_segment_crossings((0,0),(20,-5),(30,8),(12,-9),(8,12),(0,1),3,0)
        self.assertEqual(len(found),1)
        q=found[0]["fraction"]
        self.assertGreater(q,0);self.assertLess(q,1)
        gx,gy=20+10*q,-5+13*q;bx,by=12-4*q,-9+21*q
        self.assertAlmostEqual(gx*by-gy*bx,0,places=8)

    def test_gap_no_bridge_and_source_lineage(self):
        guard=path([(0,(20,0)),(10,(30,0))],source="guard")
        boat=path([(0,(10,-5)),(10,(8,5))],source="boat")
        c=crossings(boat,guard,(0,0),(0,1),0,10*SEC,self.config)
        self.assertEqual(c["status"],"candidate")
        self.assertAlmostEqual(c["candidates"][0]["utc_us"]/SEC,5)
        self.assertEqual(c["candidates"][0]["boat_ordinals"],[0,1])
        self.assertEqual(c["candidates"][0]["guard_source_id"],"guard")
        missing=path([(0,(10,-5)),(10,(8,5))],[False])
        c=crossings(missing,guard,(0,0),(0,1),0,10*SEC,self.config)
        self.assertEqual(c["status"],"no_supported_candidate")
        self.assertEqual(c["unsupported_seconds"],10)

    def test_exact_knot_and_touch_not_crossing(self):
        guard=path([(0,(20,0)),(5,(25,0)),(10,(30,0))])
        through=path([(0,(10,-5)),(5,(9,0)),(10,(8,5))])
        touch=path([(0,(10,-5)),(5,(9,0)),(10,(8,-5))])
        self.assertEqual(len(crossings(through,guard,(0,0),(0,1),0,10*SEC,self.config)["candidates"]),1)
        self.assertEqual(len(crossings(touch,guard,(0,0),(0,1),0,10*SEC,self.config)["candidates"]),0)

    def test_no_wrong_side_ground_proxy(self):
        guard=path([(0,(20,0)),(10,(30,0))])
        port=path([(0,(8,-5)),(10,(10,5))])
        self.assertEqual(crossings(port,guard,(0,0),(0,1),0,10*SEC,self.config)["candidates"],[])

    def test_unique_guard_match_and_coverage(self):
        cfg={**self.config,"guard_match_window_s":9,"guard_match_sample_s":3}
        g=path([(0,(0,0)),(3,(9,0)),(6,(18,0)),(9,(27,0))])
        a=path([(0,(2,2)),(3,(11,2)),(6,(20,2)),(9,(29,2))])
        b=path([(0,(100,0)),(3,(109,0)),(6,(118,0)),(9,(127,0))])
        short=path([(0,(0,0)),(3,(9,0))])
        matches=guard_matches({"A":a,"B":b,"C":short},g,0,cfg)
        self.assertEqual([v["tracker_sail"] for v in matches if v["qualifies"]],["A"])

    def test_slow_phase_does_not_bridge_gap(self):
        g=path([(0,(0,0)),(10,(30,0)),(20,(31,0)),(30,(32,0)),(40,(1,0))])
        s=sustained_motion(g,0,10,1,0)
        self.assertEqual(s["utc_us"],10*SEC)
        r=sustained_motion(g,0,10,2,20,fast=True,direction=(1,0))
        self.assertEqual(r["utc_us"],30*SEC)
        blocked=path([(0,(0,0)),(10,(1,0))],[False])
        self.assertIsNone(sustained_motion(blocked,0,10,1,0))

    def test_course_extract_hash_and_original_ordinals(self):
        m={"name":"PIN ","map_uuid":"map","item_uuid":"item","is_static":False,
           "positions":[{"timestamp":t,"latitude":0,"longitude":0} for t in (1000,2000,3000)]}
        course={"captured_at_utc":"x","viewer_url":"x","source":"viewer",
                "metadata":{"raceName":"Race 1","raceStartTime":"1970-01-01T00:00:02Z",
                    "raceId":"r","status":"UNOFFICIAL","raceDefaultRouteUUID":"route"},
                "viewer_mark_positions":[m]}
        raw=json.dumps(course).encode();blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        x=extract(raw,repo="x",commit="x",path="x",expected_blob=blob,before_s=0,after_s=0,names=("PIN",))
        self.assertEqual(x["marks"][0]["samples"],[[2000000,0,0,1]])
        with self.assertRaises(ValueError):extract(raw,repo="x",commit="x",path="x",expected_blob="bad")

    def test_config_requires_explicit_primary_scenario(self):
        cfg=dict(self.config);cfg["analysis_opening_offset_s"]=234
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError):read_config(p)

    def test_tracked_limit_passage_not_viewer_signal(self):
        from coach.gate import limit_passage
        cfg={**self.config,"passage_search_start_s":-10,"passage_search_end_s":3,
             "passage_departure_window_s":5,"passage_min_departure_m":2}
        g=path([(-10,(-6,2)),(0,(4,2)),(10,(14,2))])
        limit=path([(-10,(0,0)),(0,(0,0)),(10,(0,0))],source="limit")
        result=limit_passage(g,limit,0,cfg)
        self.assertEqual(result["status"],"estimated_tracked_limit_passage")
        self.assertAlmostEqual(result["utc_us"]/SEC,-4)
        self.assertAlmostEqual(result["separation_m"],2)
        self.assertEqual(result["limit_source_id"],"limit")

    def test_dynamic_limit_relative_crossing(self):
        guard=path([(0,(20,0)),(10,(30,2))])
        limit=path([(0,(0,0)),(10,(0,2))],source="limit")
        boat=path([(0,(10,-5)),(10,(8,7))])
        c=crossings(boat,guard,limit,(0,1),0,10*SEC,self.config)
        self.assertEqual(c["status"],"candidate")
        self.assertAlmostEqual(c["candidates"][0]["utc_us"]/SEC,5)
        self.assertEqual(c["candidates"][0]["limit_source_id"],"limit")
        self.assertEqual(c["candidates"][0]["limit_ordinals"],[0,1])

    def test_conflicting_signal_date_abstains(self):
        from coach.gate import course_passage
        c={"signal_utc":"2026-07-10T12:23:00Z","tracking_start_utc":"2026-07-08T14:17:37Z",
           "tracking_end_utc":"2026-07-08T16:16:35Z"}
        self.assertEqual(course_passage(c,self.config)["status"],"signal_outside_tracking_interval")
