"""The run map names every Python file once, and the tutorial shows the same map."""
from pathlib import Path
import tempfile
import unittest

from coach import runmap, status

ROOT = Path(__file__).resolve().parents[1]


class RunMapTest(unittest.TestCase):
    def test_every_file_is_on_it_once(self):
        files = [f for *_, files in runmap.MAP for f in files]
        self.assertEqual(sorted(files), sorted({p.stem for p in (ROOT / "coach").glob("*.py")} - {"__init__"} | {"debrief_rules"}))

    def test_the_steps_are_the_ones_run_sh_has(self):
        script = (ROOT / "run.sh").read_text(encoding="utf-8")
        for step in {s for s, *_ in runmap.MAP} - {"all"}:
            self.assertIn(f"\n{step}() {{", script)

    def test_the_tutorial_shows_the_same_map(self):
        self.assertIn(runmap.table(), (ROOT / "docs/debrief-tutorial.md").read_text(encoding="utf-8"))

    def test_the_dashboard_says_how_each_step_went(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / runmap.LOG).write_text("build|ok|125|2026-01-01 10:00 UTC\ncheck|failed|3|2026-01-01 10:01 UTC\n")
            page = status.run_map(tmp)
        for part in ("Worked", "2 min 5 s", "Problem", "Not run yet"):
            self.assertIn(part, page)


if __name__ == "__main__":
    unittest.main()
