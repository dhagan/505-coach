import json
import tempfile
import unittest
from pathlib import Path

from coach import status

QUESTIONS = [dict(id="R1", question="Result"), dict(id="E1", question="Late?")]
TASKS = """| Ticket | Code | Work | Cases | Status |
|---|---|---|---|---|
| T39.R1 | `places.py` | Finish | Tie | Built, owner review |
| T41.E17 | `debrief.py` | Advice <b> | None | Open: owner gate, advice wording |
"""
SPEC = "| R1 | Result | Place | `places.py` | Partly | none |"


class StatusTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def race(self, n, sure=None, checked=None):
        f = self.folder / f"race-{n}"
        f.mkdir()
        (f / "race.json").write_text(json.dumps(dict(race=f"Race {n}", total_s=61.2, missing=["No legs"])))
        if sure:
            rows = [dict(id=i, how_sure=s) for i, s in sure.items()]
            (f / "debrief.json").write_text(json.dumps(dict(rows=rows, artifact_hashes=dict(legs="new"))))
        if checked:
            (f / "evidence.json").write_text(json.dumps(dict(debrief=dict(legs=checked), pointers=9, states=dict(traced=8), passed=True)))

    def page(self):
        return status.render(status.races(self.folder), QUESTIONS, status.tickets(TASKS), status.code_of(SPEC))

    def test_counts_come_from_the_files_in_race_order(self):
        self.race(10, dict(R1="Low", E1="Low"), "new")
        self.race(2, dict(R1="Low", E1="Not enough data"), "new")
        self.race(3)
        page = self.page()
        self.assertLess(page.index("Race 2"), page.index("Race 10"))
        for part in ("2 of 3 races", "2 of 2 pass", "1 of 2", "Pass, 9 links, 8 to track points", "No debrief", "No legs",
                     "Race 2 E1: not enough data", "2 tickets", "Advice &lt;b&gt;"):
            self.assertIn(part, page)

    def test_a_check_of_an_older_debrief_does_not_count(self):
        self.race(1, dict(R1="Low", E1="Low"), "old")
        self.assertIn("Not checked", self.page())
        self.assertIn("0 of 1 pass", self.page())

    def test_the_real_task_list_is_read_in_full(self):
        found = status.tickets((status.ROOT / "plan/tasks.md").read_text(encoding="utf-8"))
        self.assertEqual(len(found), 77)
        self.assertTrue(all(s for *_, s in found))
        self.assertEqual(len(status.code_of((status.ROOT / "plan/specification.md").read_text(encoding="utf-8"))), 42)
