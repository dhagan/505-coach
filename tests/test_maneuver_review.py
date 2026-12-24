import json
import unittest

from coach.gate import SEC, PathTrack
from coach.maneuver_review import build_payload, choose, extra_window, render, upwind_estimate
from coach.maneuvers import SCHEMA, analyse, read_config
from tests.test_maneuvers import event_graph, track, voyage

CONTROLS = [dict(name=n, marks=[n]) for n in ("Start", "Top", "Finish")]


class ReviewTest(unittest.TestCase):
    def setUp(self):
        steps, times = voyage()
        self.boats = {f"GBR {n}": track(steps) for n in range(1, 7)}
        self.boats["USA 1"] = track(steps, drop=(40,))
        self.result = analyse(event_graph(self.boats, {s: times for s in self.boats}), self.boats, read_config()[0])
        self.marks = {n: PathTrack([(0, (5.0, 700.0), 0, True)], [], n) for n in ("Start", "Top", "Finish")}

    def payload(self, sail="GBR 1", extra=()):
        return build_payload(self.result, self.boats, self.marks, CONTROLS, sail, 2, extra)

    def test_subject_is_complete_and_doubtful_cases_are_sampled(self):
        p = self.payload()
        mine = [m["id"] for m in self.result["maneuvers"] if m["sail"] == "GBR 1"]
        self.assertEqual([i["id"] for i in p["items"] if i["group"] == "subject"], mine)
        self.assertEqual([(i["sail"], i["type"]) for i in p["items"] if i["group"] == "sample"],
                         [("USA 1", "unresolved_turn")])
        with self.assertRaises(ValueError):
            choose(self.result["maneuvers"], "NED 1", 2)

    def test_phases_line_up_with_fixes_and_gaps_stay_open(self):
        for item in self.payload()["items"]:
            at = {f["ordinal"]: f["t"] for f in item["fixes"]}
            for p in item["phases"] or []:
                self.assertEqual((at[p["first"]], at[p["last"]]), (p["a"], p["b"]))
            self.assertEqual(None in item["edges"], item["sail"] == "USA 1")

    def test_only_relative_positions_and_no_verdicts(self):
        for item in self.payload()["items"]:
            self.assertEqual((item["fixes"][0]["x"], item["fixes"][0]["y"]), (0, 0))
            self.assertNotIn("verdict", item)
        self.assertEqual(self.payload()["items"][1]["marks"][0]["name"], "Top")

    def test_map_direction_comes_from_tacking_legs_only(self):
        ref = lambda axis, label: dict(axis_deg=axis, turn_label=label)
        self.assertAlmostEqual(upwind_estimate([ref(350, "tack"), ref(20, "tack"), ref(180, "gybe")]), 5)
        self.assertIsNone(upwind_estimate([ref(180, "gybe"), ref(None, None)]))
        self.assertAlmostEqual((self.payload()["upwind_deg"] + 180) % 360, 180, places=3)

    def test_extra_moment(self):
        self.assertEqual(extra_window("GBR 2@00:02:00", "1970-01-01"), ("GBR 2", 120 * SEC))
        item = self.payload(extra=[("GBR 2", 120 * SEC)])["items"][-1]
        self.assertEqual((item["group"], item["phases"]), ("not detected", None))
        with self.assertRaises(ValueError):
            self.payload(extra=[("NED 1", 0)])

    def test_inputs_checked_and_page_escaped(self):
        p = self.payload()
        p["race"] = "</script>&"
        page = render(p)
        self.assertNotIn("</script>&", page)
        raw = page.split('id="data">')[1].split("</script>")[0]
        self.assertEqual(json.loads(raw)["race"], "</script>&")
        self.boats["GBR 1"].source_id = "other"
        with self.assertRaises(ValueError):
            self.payload()
        with self.assertRaises(ValueError):
            build_payload({**self.result, "schema_version": SCHEMA + "x"}, self.boats, self.marks, CONTROLS, "GBR 1")


if __name__ == "__main__":
    unittest.main()
