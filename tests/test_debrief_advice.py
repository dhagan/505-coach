"""E17: the owner's fixed lines, only for mistakes found."""
import unittest

from coach import debrief
from coach.debrief_rules import advice


class AdviceTest(unittest.TestCase):
    def report(self, mistakes, answered=("E1", "E5")):
        r = debrief.Report({}, "USA 9252")
        for id in answered:
            r.put(id, "Made up.", "Made up.", [dict(artifact="a.json", pointer=f"/{id}")])
        r.mistakes.update(mistakes)
        advice.answer(r)
        return r.result["E17"]

    def test_one_line_for_each_mistake_with_where(self):
        row = self.report({"E5": ["leg 4", "leg 4"], "late": []})
        self.assertEqual(row["answer"].split("\n"), [advice.LINES["late"], advice.LINES["E5"] + " Where: leg 4."])
        self.assertEqual([e["pointer"] for e in row["evidence"]], ["/E1", "/E5"])

    def test_nothing_found_and_nothing_looked_for(self):
        self.assertTrue(self.report({})["answer"].startswith("Nothing to fix"))
        self.assertEqual(self.report({}, answered=())["how_sure"], "Not enough data")

    def test_every_line_belongs_to_a_question(self):
        ids = {q["id"] for q in debrief.questions()}
        self.assertEqual(len(advice.LINES), 19)
        self.assertLessEqual({advice.FROM.get(k, k.split()[0]) for k in advice.LINES}, ids)

    def test_how_sure(self):
        self.assertEqual([debrief.how_sure(), debrief.how_sure(clear=True), debrief.how_sure(clear=True, direct=True),
                          debrief.how_sure(clear=True, direct=True, whole=True), debrief.how_sure(direct=True, whole=True)],
                         ["Low", "Medium", "Medium", "High", "Low"])


if __name__ == "__main__":
    unittest.main()
