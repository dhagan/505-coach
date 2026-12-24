import csv
import io
import tempfile
import unittest
from pathlib import Path

from coach.cohorts import parse_score, read_results, reconcile, export_csv


class CohortTests(unittest.TestCase):
    def fixture(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        path = Path(d.name) / "scores.csv"
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["overall_rank", "sail", "r1_score"])
            for r in range(1, 18):
                sail = "SUI 1004" if r == 4 else f"USA {1000+r}"
                score = "(18.0 DNC)" if r == 17 else (f"({r}.0)" if r == 5 else f"{r}.0")
                w.writerow([r, sail, score])
        result = read_results(path)
        tracks = []
        for row in result:
            if row["overall_rank"] == 3:
                continue
            sail = "CHE 1004" if row["overall_rank"] == 4 else row["sail"]
            tracks.append(dict(sail=sail, state="verified_nonempty",
                               quality={"supported_edges": 10}))
        tracks.append(dict(sail="GBR 9999", state="verified_nonempty",
                           quality={"supported_edges": 10}))
        return result, {"tracks": tracks}

    def test_numeric_discard_is_finish_penalty_code_is_not(self):
        self.assertEqual(parse_score("(16.0)")["race_rank"], 16)
        self.assertTrue(parse_score("(16.0)")["discarded"])
        self.assertIsNone(parse_score("(91.0 DNF)")["race_rank"])
        self.assertEqual(parse_score("(91.0 DNF)")["scoring_code"], "DNF")
        with self.assertRaises(ValueError):
            parse_score("unknown")

    def test_preserve_missing_members_and_exclude_subject(self):
        scores, tracks = self.fixture()
        result = reconcile(scores, tracks, {"SUI 1004": "CHE 1004"},
                           subject="USA 1002", race_size=10)
        self.assertEqual(len(result["overall"]), 15)
        self.assertEqual(len(result["race"]), 10)
        self.assertEqual(sum(r["candidate_for_comparison"] for r in result["overall"]), 13)
        self.assertEqual(sum(r["candidate_for_comparison"] for r in result["race"]), 8)
        self.assertEqual(result["race"][2]["track_state"], "no_matching_track")
        self.assertEqual(result["race"][3]["identity_match"], "reviewed_alias")
        self.assertFalse(result["race"][1]["candidate_for_comparison"])
        self.assertEqual(result["tracker_only"], ["GBR 9999"])
        self.assertNotIn("USA 1017", [r["sail"] for r in result["race"]])

    def test_alias_cannot_override_exact_or_use_missing_track(self):
        scores, tracks = self.fixture()
        for aliases in ({"USA 1001": "CHE 1004"}, {"SUI 1004": "USA 9999"}):
            with self.assertRaises(ValueError):
                reconcile(scores, tracks, aliases, subject="USA 1002", race_size=10)

    def test_unsupported_ranks_and_cohort_size(self):
        scores, tracks = self.fixture()
        with self.assertRaises(ValueError):
            reconcile(scores, tracks, {}, subject="USA 1002", race_size=17)
        with self.assertRaises(ValueError):
            reconcile(scores, tracks, {}, subject="USA 1002", race_size=0)

    def test_csv_preserves_official_membership_and_subject_exclusion(self):
        scores, tracks = self.fixture()
        result = reconcile(scores, tracks, {"SUI 1004": "CHE 1004"},
                           subject="USA 1002", race_size=10)
        out = io.StringIO()
        export_csv(result, out)
        rows = list(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(len(rows), 17)
        self.assertEqual(rows[1]["race_member"], "True")
        self.assertEqual(rows[1]["candidate_for_comparison"], "False")
        self.assertEqual(rows[2]["track_state"], "no_matching_track")

    def test_independently_configurable_memberships_and_reference(self):
        scores, tracks = self.fixture()
        result = reconcile(scores, tracks, {"SUI 1004": "CHE 1004"},
                           subject="USA 1002", race_size=12, overall_size=8,
                           individual="USA 1005")
        self.assertEqual(len(result["overall"]), 8)
        self.assertEqual(len(result["race"]), 12)
        self.assertEqual(result["individual"]["sail"], "USA 1005")
        self.assertTrue(result["individual"]["candidate_for_comparison"])
        with self.assertRaises(ValueError):
            reconcile(scores, tracks, {}, subject="USA 1002", race_size=10, overall_size=18)
        with self.assertRaises(ValueError):
            reconcile(scores, tracks, {}, subject="USA 1002", race_size=10, individual="USA 1002")
