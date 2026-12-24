import json
from pathlib import Path
import shutil
import subprocess
import unittest

from coach.replay import build_payload, render_html


def fixture():
    member = dict(sail="USA 1", tracker_sail="USA 1", track_state="verified_nonempty",
                  identity_match="exact", candidate_for_comparison=False)
    peer = dict(sail="GER 2", tracker_sail="GER 3", track_state="verified_empty",
                identity_match="reviewed_alias", candidate_for_comparison=False)
    missing = dict(sail="GBR 4", tracker_sail=None, track_state="no_matching_track",
                   identity_match="unmatched", candidate_for_comparison=False)
    fs = [dict(sail="USA 1", ordinal=i, utc_us=i*1000000, lat_deg=50,
               lon_deg=-1+i*.00001, quality="valid") for i in (0,1,3)]
    es = [dict(sail="USA 1", from_ordinal=a["ordinal"], to_ordinal=b["ordinal"],
               start_us=a["utc_us"], end_us=b["utc_us"], seconds=(b["utc_us"]-a["utc_us"])/1e6,
               speed_mps=1 if a["ordinal"]==0 else None, metres=1 if a["ordinal"]==0 else None,
               gap=a["ordinal"]!=0, gap_reason=None if a["ordinal"]==0 else "nonadjacent source records")
          for a,b in zip(fs,fs[1:])]
    obs = dict(tracks=[dict(sail="USA 1",source_id="a",state="verified_nonempty"),
                       dict(sail="GER 3",source_id="b",state="verified_empty")], fixes=fs,edges=es)
    cohorts = dict(subject="USA 1",results=[member,peer,missing],overall=[member,peer],
                   race=[member,peer], individual=peer,configuration={},provenance={})
    return obs,cohorts


class ReplayTest(unittest.TestCase):
    def test_sources_and_missing(self):
        obs,c=fixture()
        p=build_payload(obs,c,["GBR 4","GER 2","GER 2"])
        self.assertEqual([t["sail"] for t in p["tracks"]],["USA 1","GBR 4","GER 2"])
        self.assertIsNone(p["tracks"][1]["source_id"])
        self.assertEqual(p["tracks"][2]["tracker_sail"],"GER 3")
        self.assertEqual(p["tracks"][2]["fixes"],[])
        self.assertEqual((p["start_us"],p["end_us"]),(0,3000000))
        self.assertTrue(p["tracks"][0]["edges"][1]["gap"])
        self.assertEqual([t["sail"] for t in build_payload(obs,c)["tracks"]],["USA 1","GER 2"])

    def test_bad_identity_and_lineage(self):
        obs,c=fixture()
        with self.assertRaises(ValueError):
            build_payload(obs,c,["GER 3"])
        obs["edges"][0]["to_ordinal"]=99
        with self.assertRaises(ValueError):
            build_payload(obs,c)

    def test_no_ambiguous_supported_edge(self):
        obs,c=fixture()
        obs["fixes"][0]["quality"]="ambiguous_duplicate"
        with self.assertRaises(ValueError):
            build_payload(obs,c)

    def test_safe_html_embedding(self):
        obs,c=fixture()
        c["configuration"]["test"]="</script><script>alert(1)</script>/*REPLAY_MODEL*/"
        rendered=render_html(build_payload(obs,c))
        data=rendered.split('id="payload">',1)[1].split("</script>",1)[0]
        self.assertEqual(json.loads(data)["configuration"]["test"],c["configuration"]["test"])
        self.assertNotIn("<script>",data)
        self.assertIn("ReplayModel",rendered)

    @unittest.skipUnless(shutil.which("node"), "Node.js required for replay model regression")
    def test_javascript_replay_model(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run(["node","--test",str(root/"tests/test_replay_model.js")],
                              text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=="__main__": unittest.main()
