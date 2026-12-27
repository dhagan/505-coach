"""run.sh, without running an analysis."""
import os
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
                f.write('RACES="1 2 3"\nREGATTA="no-such-regatta"\n')
            code, text = self.run_it("-N", "-n", "-c", conf)
            self.assertEqual(code, 0, text)
            self.assertIn("Races:    1 2\n", text)
            self.assertIn("New:      1 2\n", text)

    def test_missing_tracks_stop_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, text = self.run_it("-n", "-c", self.settings(Path(tmp)), "-r", "3")
            self.assertEqual(code, 1)
            self.assertIn("No tracks for race 3", text)


# Stands in for Python: writes down what it was asked, and breaks where the test says so
FAKE = """#!/bin/sh
echo "$*" >>asked.txt
for bad in $(cat breaks.txt 2>/dev/null); do case "$2 $*" in $bad) echo "made-up reason" >&2; exit 1 ;; esac; done
case $2 in
    coach.race) echo "Took 1 s."; echo "  - Left out, listed but the file is missing: X" ;;
    coach.settings) echo LATE_START=3 ;;
    coach.weather) echo "2 files ready" ;;
    coach.due) cat due.txt 2>/dev/null ;;
    coach.evidence) echo PASS ;;
    coach.index|coach.status) ;;
    *) echo page >"$3" ;;
esac
exit 0
"""


@unittest.skipUnless(shutil.which("sh"), "needs sh")
class NightTest(unittest.TestCase):
    """A whole night in a made-up project, with a stand-in for Python."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(ROOT / "config", self.root / "config")
        shutil.copy(ROOT / "run.sh", self.root)
        (self.root / "python").write_text(FAKE)
        (self.root / "python").chmod(0o755)
        for n in (1, 2, 11):
            self.race(n)
        (self.root / ".private").mkdir()
        (self.root / ".private" / "run.conf").write_text('TRACKS_ROOT="tracks"\nRACES="1 2"\nREGATTA="r"\nPYTHON="./python"\nPDF=no\nWEATHER_DIRS=""\n')

    def race(self, n, course=True):
        (self.root / f"tracks/race{n}-fleet").mkdir(parents=True)
        if course:
            (self.root / f"tracks/race{n}-course").mkdir()
            (self.root / f"tracks/race{n}-course/course.json").write_text("{}")

    def breaks(self, *patterns):
        (self.root / "breaks.txt").write_text("\n".join(patterns))

    def night(self, *args):
        (self.root / "asked.txt").write_text("")
        done = subprocess.run(["sh", "run.sh", *(args or ["-N"])], capture_output=True, text=True, cwd=self.root)
        asked = (self.root / "asked.txt").read_text().splitlines()
        self.assertFalse((self.root / ".private/run.lock").exists())
        return done.returncode, done.stdout + done.stderr, [a.split("--folder .private/races/")[1].split()[0].replace("-race", "") for a in asked if "coach.race " in a]

    def test_builds_what_is_new_once_and_all_but_the_last_again(self):
        code, text, built = self.night()
        self.assertEqual((code, built), (0, ["r-1", "r-2", "r-11", "r-1", "r-2"]), text)      # race 11 is not in the settings
        self.assertIn("Race 1:   PART MISSING, left out, listed but the file is missing: X", text)
        code, text, built = self.night()
        self.assertEqual((code, built), (0, []), text)
        self.assertIn("New:      none", text)
        self.race(12)
        self.assertEqual(self.night()[2], ["r-12"])

    def test_a_race_whose_wind_arrived_is_built_again(self):
        self.night()
        (self.root / "due.txt").write_text("r-race-2: its wind is new\n")
        code, text, built = self.night()
        self.assertIn("Race 2:   its wind is new, so it is built again", text)
        self.assertEqual((code, built), (0, ["r-2"]), text)

    def test_a_race_that_does_not_build(self):
        self.breaks("coach.race*r-race-2?--env*")
        self.race(3, course=False)
        code, text, built = self.night()
        self.assertEqual((code, built), (1, ["r-1", "r-2", "r-11", "r-1"]), text)
        for part in ("Race 2:   FAILED: made-up reason", "Race 3:   LEFT OUT, it has tracks but no course file", "Race 2:   LEFT OUT of the report, it is not built",
                     "Report:   .private/reports/summary.html", "Finished with problems: race-3 race-2\n"):
            self.assertIn(part, text)
        self.breaks()
        self.assertEqual(self.night()[2], ["r-2"])               # the next run tries it again, and only it

    def test_a_race_that_breaks_the_report(self):
        self.breaks("coach.summary*r-race-2*")
        code, text, _ = self.night()
        self.assertEqual(code, 1)
        self.assertIn("Race 2:   LEFT OUT of the report: made-up reason", text)
        self.assertTrue((self.root / ".private/reports/summary.html").is_file())
        self.assertIn("Finished with problems: race-2\n", text)

    def test_only_one_run_at_a_time(self):
        lock = self.root / ".private/run.lock"
        lock.mkdir()
        (lock / "pid").write_text(str(os.getpid()))
        done = subprocess.run(["sh", "run.sh", "-N"], capture_output=True, text=True, cwd=self.root)
        self.assertEqual(done.returncode, 1)
        self.assertIn("Another run is still going", done.stdout)
        self.assertFalse((self.root / "asked.txt").exists())
        over = subprocess.Popen(["true"])
        over.wait()
        (lock / "pid").write_text(str(over.pid))                 # one that was cut off
        code, text, _ = self.night()
        self.assertEqual(code, 0, text)
        self.assertIn("was cut off", text)


if __name__ == "__main__":
    unittest.main()
