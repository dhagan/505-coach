"""Getting new races, with made-up download scripts."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from coach import fetch


class FetchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root, self.ran = Path(tmp.name) / "tracks", []

    def course(self, n):
        f = self.root / f"race{n}-course" / "course.json"
        f.parent.mkdir(parents=True)
        f.write_text(json.dumps(dict(viewer_url=f"https://viewer/{n}")))

    def script(self, broken=()):
        def go(command):
            name = Path(command[1]).name
            self.ran.append((name, command[2]))
            if name == "export_course.py":
                for n in (1, 2, 3):
                    if not (self.root / f"race{n}-course").exists():
                        self.course(n)
                return SimpleNamespace(returncode=0)
            folder = Path(command[3])
            folder.mkdir(exist_ok=True)
            (folder / "USA-1.kml.gz").write_bytes(b"x")
            if command[2] in broken:
                return SimpleNamespace(returncode=1)
            (folder / "manifest.csv").write_text("sail")
            return SimpleNamespace(returncode=0)
        return go

    def test_only_new_races_and_nothing_half_done(self):
        self.course(1)
        (self.root / "race1-fleet").mkdir()
        (self.root / "race1-fleet" / "USA-1.kml.gz").write_bytes(b"x")
        arrived, wrong = fetch.fetch("https://event", self.root, "tools", run=self.script(broken=["https://viewer/3"]))
        self.assertEqual(arrived, [2])
        self.assertEqual(len(wrong), 1)
        self.assertFalse((self.root / "race3-fleet").exists())
        self.assertNotIn(("export_fleet.py", "https://viewer/1"), self.ran)
        self.assertEqual(fetch.fetch("https://event", self.root, "tools", run=self.script()), ([3], []))      # carries on
        self.assertFalse((self.root / "race3-fleet.part").exists())


if __name__ == "__main__":
    unittest.main()
