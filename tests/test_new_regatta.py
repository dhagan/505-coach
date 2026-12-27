"""Another regatta, from its tracks to every page, by the same run.sh the owner uses. It takes about a minute."""
from contextlib import chdir
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

import made_up_regatta as made_up
from coach import race, races
from coach.course_context import course_route, name_start_marks

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("sh"), "needs sh")
class NewRegattaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app, self.tracks = Path(tmp.name).resolve() / "app", Path(tmp.name).resolve() / "tracks"
        for d in ("coach", "config", "plan"):
            shutil.copytree(ROOT / d, self.app / d, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "run.sh", self.app)
        self.out = self.app / ".private" / "nowhere-2031"

    def settings(self, **more):
        """The owner's copy of config/new-regatta.conf, with a few lines changed."""
        text = (ROOT / "config" / "new-regatta.conf").read_text(encoding="utf-8")
        for name, value in dict(REGATTA="nowhere-2031", TRACKS_ROOT=self.tracks, **more).items():
            text, n = re.subn(rf"(?m)^{name}=.*$", f'{name}="{value}"', text)
            self.assertEqual(n, 1, name)
        (self.app / "my.conf").write_text(text + "PDF=no\n", encoding="utf-8")

    def night(self):
        # Without the weather step, which is about files this regatta does not have.
        done = subprocess.run(["sh", "run.sh", "-N", "-c", "my.conf", "build", "check", "report"], cwd=self.app, capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def page(self, name=""):
        return (self.out / "reports" / f"summary{name}.html").read_text(encoding="utf-8")

    def log(self, name):
        return (self.out / "logs" / f"{name}.log").read_text(encoding="utf-8")

    def test_first_night_then_second_night(self):
        self.settings()
        self.assertIn("No race has tracks", self.night()[1])

        # The first night: one race, no standings. The start marks have other names, so the build asks which is the gate boat.
        made_up.write(self.tracks, (1,))
        code, said = self.night()
        self.assertEqual(code, 1, said)
        self.assertIn("nothing to report on yet", said)
        self.assertRegex(self.log("race-1"), r'"Start - 1" \(it moved 0 m .*"Start - 2" \(it moved 270 m .*Set GATE_BOAT')
        self.settings(GATE_BOAT="Start - 2")
        code, said = self.night()
        self.assertEqual(code, 0, said + self.log("race-1"))
        self.assertIn("every answer traces back", said)
        page = self.page()
        self.assertIn("USA 9252, Race 1 (Open): 1st", page)
        self.assertIn("Beat 3</b> to Finish - 1 / Finish - 2", page)          # a beat to the finish is not a reach
        self.assertIn("Side that paid not known", page)
        self.assertIn("Wind from 120\u00b0, speed not known", self.page("-winners"))
        self.assertIn('"races":["1"]', self.page("-questions"))

        # The second night: one more race, and standings with a leader who had no tracker.
        made_up.write(self.tracks, (2,))
        order = ["AUS 11", "NED 999", *made_up.BOATS[2:], made_up.OURS]
        with (self.tracks / "standings.csv").open("w", newline="") as f:
            csv.writer(f).writerows([("overall_rank", "sail"), *enumerate(order, 1)])
        self.settings(GATE_BOAT="Start - 2", STANDINGS=self.tracks / "standings.csv")
        code, said = self.night()
        self.assertEqual(code, 0, said + self.log("race-1"))
        self.assertIn("New:      1 2\n", said)                                  # race 1 again, for the standings
        self.assertIn("no track under that sail: NED 999", self.log("race-2"))
        page = self.page()
        self.assertIn("USA 9252: 2 races in boat lengths", page)
        self.assertIn("Finish is by GPS. Race 2 (Open) had a reach to the gate and one run.", page)
        self.assertIn("What keeps coming back", page)
        self.assertIn("Lost in 0 of 2 races", page)                             # two races, not one called "(Open)"
        self.assertEqual(self.page("-tracks").count('"race":"Race '), 2)
        self.assertLess(self.page("-winners").index("<h1>Race 2"), self.page("-winners").index("<h1>Race 1"))
        for name in ("", "-tracks", "-winners", "-questions"):
            self.assertNotRegex(self.page(name), r"(?i)hayling|chimet")
        self.assertEqual([p.name for p in (self.app / ".private").iterdir()], ["nowhere-2031"])      # nothing beside another regatta's

        # Nothing new the next time.
        with chdir(self.app):
            said = subprocess.run(["sh", "run.sh", "-N", "-n", "-c", "my.conf"], capture_output=True, text=True).stdout
        self.assertIn("New:      none", said)


class PartsTest(unittest.TestCase):
    def test_race_numbers_as_tractrac_has_written_them(self):
        names = {"Race 10": "10", "Race 3 (Worlds)": "3", "Worlds Race 9": "9", "Day 2 Race 5": "5", "Medal": "Medal"}
        self.assertEqual({n: races.number(n) for n in names}, names)
        self.assertEqual(sorted(["Medal", "10", "9"], key=races.by_number), ["9", "10", "Medal"])

    def test_start_marks_are_named_once(self):
        raw = json.dumps(made_up.course(1)).encode()
        self.assertEqual(course_route(name_start_marks(raw, "Start - 2"))[0]["marks"], ["Committee Vessel", "PIN"])
        with self.assertRaises(ValueError):
            name_start_marks(raw, "Start - 3")
        usual = json.dumps(made_up.course(1, line=[("Committee Vessel", (0, 0)), ("PIN ", None)])).encode()
        self.assertIs(name_start_marks(usual), usual)

    def test_bad_standings_and_another_regattas_folder_stop_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            made_up.write(tmp, (3,))
            fleet, course, built = Path(tmp) / "race3-fleet", Path(tmp) / "race3-course", Path(tmp) / "built"
            tied = Path(tmp) / "tied.csv"
            tied.write_text("overall_rank,sail\n1,AUS 11\n1,AUS 12\n")
            with self.assertRaisesRegex(race.Stop, "standings cannot be used"):
                race.prepare(fleet, course, folder=built, gate_boat="Start - 2", standings=tied)
            built.mkdir()
            (built / "race.json").write_text(json.dumps(dict(event="Another", race="Race 3")))
            with self.assertRaisesRegex(race.Stop, "already holds Another"):
                race.prepare(fleet, course, folder=built, gate_boat="Start - 2")


if __name__ == "__main__":
    unittest.main()
