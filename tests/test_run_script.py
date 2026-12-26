"""run.sh, without running an analysis."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("sh"), "needs sh")
class RunScriptTest(unittest.TestCase):
    def run_it(self, *args):
        done = subprocess.run(["sh", str(ROOT / "run.sh"), *args], capture_output=True, text=True, cwd=tempfile.gettempdir())
        return done.returncode, done.stdout + done.stderr

    def settings(self, folder):
        for n in (1, 2):
            (folder / f"race{n}-fleet").mkdir()
            (folder / f"race{n}-course").mkdir()
            (folder / f"race{n}-course" / "course.json").write_text("{}")
        conf = folder / "my.conf"
        conf.write_text(f'TRACKS_ROOT="{folder}"\nRACES="1 2"\n')
        return str(conf)

    def test_help_and_wrong_words(self):
        code, text = self.run_it("-h")
        self.assertEqual(code, 0)
        for step in ("weather", "build", "check", "report", "test"):
            self.assertIn(step, text)
        self.assertEqual(self.run_it("nonsense")[0], 2)

    def test_settings_then_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = self.settings(Path(tmp))
            code, text = self.run_it("-n", "-c", conf)
            self.assertEqual(code, 0, text)
            self.assertIn("Races:    1 2\n", text)
            self.assertIn("Passes:   2", text)
            code, text = self.run_it("-n", "-c", conf, "-r", "2", "-1", "build")
            self.assertEqual(code, 0, text)
            self.assertIn("Races:    2\n", text)
            self.assertIn("Passes:   1", text)
            self.assertIn("Steps:    build", text)

    def test_another_boat_is_kept_apart(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, text = self.run_it("-n", "-c", self.settings(Path(tmp)), "-b", "USA 1")
            self.assertEqual(code, 0, text)
            self.assertIn("Boat:     USA 1\n", text)
            self.assertIn(".private/reports/usa-1.html", text)

    def test_nightly_uses_only_races_that_have_tracks(self):
        with tempfile.TemporaryDirectory() as tmp:
            conf = self.settings(Path(tmp))
            with open(conf, "a") as f:
                f.write('RACES="1 2 3"\nRACE_NAME="no-such-race-{n}"\n')
            code, text = self.run_it("-N", "-n", "-c", conf)
            self.assertEqual(code, 0, text)
            self.assertIn("Races:    1 2\n", text)
            self.assertIn("New:      1 2\n", text)

    def test_missing_tracks_stop_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, text = self.run_it("-n", "-c", self.settings(Path(tmp)), "-r", "3")
            self.assertEqual(code, 1)
            self.assertIn("No tracks for race 3", text)


if __name__ == "__main__":
    unittest.main()
