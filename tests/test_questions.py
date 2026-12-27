"""Saved questions and filters: the sums, the settings file, and the page doing the same sums."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from coach import questions


def row(race, side, top, near=0.0, leg="run", doubt=False, sail="US"):
    return dict(sail=sail, race=race, leg=leg, number="1", piece="straight", side=side, part="left", wind="light", top=top, near=near, doubt=doubt)


ROWS = [row("1", "port", -10.0, 2.0), row("1", "port", 4.0), row("2", "port", 3.0, doubt=True), row("10", "starboard", -5.0), row("2", "port", -99.0, leg="beat"),
        row("2", "port", -99.0, sail="THEM"), row("2", None, -99.0), row("2", "port", None)]
ASKS = [(dict(leg="run"), "side"), (dict(leg="run", against="near"), "side"), (dict(races=["1", "10"]), "race"), (dict(wind="strong"), "side"), ({}, "race")]


class QuestionsTest(unittest.TestCase):
    def test_it_adds_up_only_what_was_picked(self):
        self.assertEqual(questions.answer(ROWS, "US", dict(leg="run"), "side"), [("port", -3.0, 2, 1, 3, True), ("starboard", -5.0, 1, 1, 1, False)])
        self.assertEqual([r[0] for r in questions.answer(ROWS, "US", {}, "race")], ["1", "2", "10"])
        self.assertEqual(questions.answer(ROWS, "US", dict(wind="strong"), "side"), [])

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_page_adds_up_the_same_way(self):
        code = f"const {{answer}}=require({json.dumps(str(questions.WEB / 'questions.js'))});const [r,a,c]={json.dumps([ROWS, ASKS, questions.CHOICES])};console.log(JSON.stringify(a.map(([p,s])=>answer(r,'US',p,s,c))))"
        got = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [[list(x) for x in questions.answer(ROWS, "US", p, s)] for p, s in ASKS])

    def test_the_settings_file(self):
        self.assertGreaterEqual(len(questions.saved()), 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "q.conf"
            path.write_text("# note\nPort? | leg=run races=1,2 against=near | side\n")
            self.assertEqual(questions.saved(path), [("Port?", dict(leg="run", races=["1", "2"], against="near"), "side")])
            for bad in ("Port? | leg=run", "Port? | leg=up | side", "Port? | leg=run | tide", "Port? | races=one | side"):
                path.write_text(bad)
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "line 1"):
                    questions.saved(path)


if __name__ == "__main__":
    unittest.main()
