import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from coach import pipeline, tutorial
from coach.pipeline import CURRENT, ROOT, STALE


class TutorialTest(unittest.TestCase):
    """One real run, kept so its files can be checked independently of what the tutorial says."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name).resolve()
        cls.files, cls.said = tutorial.project_files(), []
        cls.facts = tutorial.teach(cls.base / "tutorial.html", cls.base / "kept", say=cls.said.append)
        cls.kept = cls.base / "kept"
        cls.html = (cls.base / "tutorial.html").read_text(encoding="utf-8")

    def result(self, folder, name):
        return json.loads((self.kept / folder / f"{name}.json").read_text(encoding="utf-8"))

    def test_the_right_stages_go_out_of_date(self):
        self.assertEqual(set(self.facts["first"].values()), {CURRENT})
        self.assertEqual(self.facts["changed"], dict(cohorts=CURRENT, maneuvers=CURRENT, tacks=STALE, shifts=STALE, turncost=STALE))
        self.assertEqual(set(self.facts["last"].values()), {CURRENT})

    def test_only_those_run_again(self):
        self.assertEqual(self.facts["rerun"], ["tacks", "shifts", "turncost"])
        self.assertEqual([x for x in self.facts["lines"] if "not rerun" in x],
                         ["cohorts: current, not rerun", "maneuvers: current, not rerun"])

    def test_results_change_as_claimed(self):
        old, new = self.result("before", "tacks"), self.result("results", "tacks")
        self.assertEqual((old["config"]["header_threshold_deg"], new["config"]["header_threshold_deg"]), (2, 4))
        seconds = lambda r, state: sum(t["state_seconds"][state] for b in r["boat_legs"] if b["leg"] == 1 for t in b["tacks"])
        for state, sign in (("header", -1), ("lift", -1), ("average", 1)):
            self.assertGreater(sign * (seconds(new, state) - seconds(old, state)), 0)
        total = lambda r: sum(seconds(r, s) for s in ("header", "lift", "average", "unknown"))
        self.assertAlmostEqual(total(old), total(new))
        shown = "Fleet: minutes sailed on a header"
        self.assertEqual((self.facts["before"][shown], self.facts["after"][shown]),
                         (f"{seconds(old, 'header') / 60:.1f}", f"{seconds(new, 'header') / 60:.1f}"))
        self.assertEqual((self.facts["moved"], self.facts["same"]), (["tacks", "shifts"], ["turncost"]))
        for name in ("cohorts", "maneuvers", "turncost"):
            self.assertEqual(self.result("before", name), self.result("results", name))

    def test_tests_really_ran_and_evidence_matches(self):
        for r in (self.facts["tests_before"], self.facts["tests_after"]):
            self.assertTrue(r["ok"] and r["ran"] > 40)
        out = self.kept / "results"
        self.assertEqual(pipeline.inspect_tests(out, self.kept)["status"], CURRENT)
        manifest, _ = pipeline.read_manifest(out, "tacks")
        self.assertEqual(manifest["outputs"]["tacks.json"]["sha256"], pipeline.file_hash(out / "tacks.json"))
        for name in ("results/dashboard.html", "results/manifests/tests.json", "before/tacks.json"):
            self.assertTrue((self.kept / name).is_file())
            self.assertIn(name, self.html.replace("<wbr>", ""))

    def test_no_project_file_changes(self):
        self.assertEqual(tutorial.project_files(), self.files)
        self.assertIn(tutorial.SETTINGS, self.files)
        self.assertIn("plan/tasks.md", self.files)
        self.assertNotEqual((self.kept / tutorial.SETTINGS).read_bytes(), (ROOT / tutorial.SETTINGS).read_bytes())

    def test_page_shows_the_run_and_stands_alone(self):
        self.assertEqual(self.html.count("<section data-step="), 8)
        self.assertNotRegex(self.html, r"""(?:src|href)=["'](?!data:)""")
        self.assertNotIn("<script", self.html)
        self.assertNotIn(str(self.base), self.html)
        self.assertIn("T13a", self.html)
        for value in (*self.facts["before"].values(), *self.facts["after"].values()):
            self.assertIn(f"<td>{value}</td>", self.html)
            self.assertTrue(any(re.search(rf"\s{re.escape(value)}\b", s) for s in self.said))

    def test_no_page_when_a_step_or_the_project_goes_wrong(self):
        page = self.base / "bad.html"
        quiet = lambda s: None
        with mock.patch.object(tutorial, "walk", side_effect=RuntimeError("stopped")), self.assertRaises(RuntimeError):
            tutorial.teach(page, say=quiet)
        with mock.patch.object(tutorial, "walk"), mock.patch.object(tutorial, "project_files", side_effect=[{}, {"a": "b"}]):
            with self.assertRaisesRegex(RuntimeError, "project file changed"):
                tutorial.teach(page, say=quiet)
        self.assertFalse(page.exists())

    def test_refuses_to_write_among_project_files(self):
        with self.assertRaises(ValueError):
            tutorial.teach(ROOT / "docs/tutorial.html")
        for bad in (ROOT / "config/practice", self.kept):  # inside the project, and not empty
            with self.assertRaises(SystemExit), tutorial.practice_folder(bad):
                pass
        self.assertFalse((ROOT / "config/practice").exists())


if __name__ == "__main__":
    unittest.main()
