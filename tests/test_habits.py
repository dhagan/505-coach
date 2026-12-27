import copy
import json
import tempfile
import unittest
from pathlib import Path

from coach import debrief, habits, inversion, ledger, race
from coach.debrief_rules import habits as rules

RIVALS = [f"R {i}" for i in range(6)]


def made_race(name, angle=2.0, distance=40.0, speed=5.0, start=30.0):
    """One race's outputs, cut down to what the comparison reads."""
    side = dict(seconds=100.0, angle_deg=angle, progress_mps=-.1, speed_mps=0.0)
    parts = {k: dict(seconds=v) for k, v in dict(distance=distance, speed=speed, turns=0.0).items()}
    starts = [dict(sail=s, status="measured", after_opening_s=v, crossing_share=.9, first_tack_s=60.0,
                   after=[dict(seconds=120, gained_m=0.0)])
              for s, v in [("USA 1", start)] + [(r, 10.0 + i) for i, r in enumerate(RIVALS)]]
    return name, dict(
        legs=dict(race=name), places=dict(legs=[dict(leg=n, length_m=505.0) for n in (1, 2)], boat_legs=[
            dict(sail="USA 1", leg=n, ladder_us=[0, 100_000_000]) for n in (1, 2)]), cohorts=dict(subject="USA 1", overall=[dict(tracker_sail=r) for r in RIVALS]),
        tacks=dict(legs=[dict(leg=1, kind="beat"), dict(leg=2, kind=None)]), start=dict(starts=starts),
        timesplit=dict(boat_legs=[dict(sail="USA 1", leg=n, group="overall", parts=parts) for n in (1, 2)]),
        straightline=dict(boat_legs=[dict(sail=s, leg=1, turns=t) for s, t in [("USA 1", 5)] + [(r, 3) for r in RIVALS]],
                          comparisons=[dict(sail="USA 1", kind="beat", cohort="overall", port=side, starboard=None)]))


class HabitsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = habits.read_config()[0]

    def run_races(self, *races):
        return habits.analyse(list(races), "USA 1", self.cfg)

    def measure(self, result, key):
        return next(m for m in result["measures"] if m["key"] == key)

    def test_chance_is_two_sided_and_exact(self):
        self.assertEqual(habits.chance(6, 6), 2 / 64)
        self.assertEqual(habits.chance(8, 9), habits.chance(1, 9))
        self.assertAlmostEqual(habits.chance(8, 9), 20 / 512)
        self.assertEqual(habits.chance(2, 4), 1)

    def test_a_pattern_needs_enough_races_the_same_way(self):
        few = self.run_races(*(made_race(f"Race {i}") for i in range(5)))
        self.assertIsNone(self.measure(few, "beat_distance")["direction"])
        six = self.run_races(*(made_race(f"Race {i}") for i in range(6)))
        found = self.measure(six, "beat_distance")
        self.assertEqual((found["direction"], found["effect"], found["middle"]), ("more", "worse", 40.0))  # leg 2 is no beat
        self.assertIsNone(self.measure(six, "start_time")["effect"])       # later is neither better nor worse
        self.assertEqual(self.measure(six, "start_time")["races"][0]["difference"], 17.5)
        self.assertEqual(self.measure(six, "tacks")["middle"], 2)
        mixed = self.run_races(*(made_race(f"Race {i}", distance=40 if i % 2 else -40) for i in range(6)))
        self.assertIsNone(self.measure(mixed, "beat_distance")["direction"])

    def test_practise_ranks_costs_and_never_rewards_a_trade(self):
        six = self.run_races(*(made_race(f"Race {i}") for i in range(6)))
        self.assertEqual([p["key"] for p in six["practise"]], ["beat_distance", "beat_speed"])
        self.assertIn("extra distance on the beats (6 of 6 races, 40 s", habits.answer(six)[0])
        # Extra distance fully paid back in speed is a way of sailing, not a loss.
        traded = self.run_races(*(made_race(f"Race {i}", speed=-60) for i in range(6)))
        self.assertEqual(traded["practise"], [])
        said, missing = habits.answer(traded)
        self.assertIn("No single cost", said)
        self.assertIn("In 6 of 6 races you sailed lower on the beats", said)
        self.assertIn("could be luck", missing)
        self.assertIn(habits.ELSEWHERE, missing)
        self.assertNotIn(habits.ELSEWHERE, habits.render(traded))

    def test_missing_measures_and_races_stay_unknown(self):
        name, short = made_race("Race 6")
        del short["start"], short["straightline"]
        result = self.run_races(*(made_race(f"Race {i}") for i in range(5)), (name, short))
        self.assertIsNone(self.measure(result, "start_time")["races"][5]["difference"])
        self.assertEqual(self.measure(result, "start_time")["known"], 5)
        self.assertEqual(self.measure(result, "rounding")["known"], 0)
        page = habits.render(result)
        self.assertIn('<td class="none">', page)
        self.assertEqual(page.count("<tr data-measure="), len(habits.MEASURES))

    def test_rivals_must_be_the_same_every_time(self):
        name, other = made_race("Race 2")
        other["cohorts"]["overall"].pop()
        with self.assertRaisesRegex(ValueError, "not the same"):
            self.run_races(made_race("Race 1"), (name, other))
        with self.assertRaisesRegex(ValueError, "no finished races"):
            self.run_races()

    def test_a_rival_without_a_tracker_in_one_race_is_still_a_rival(self):
        name, other = made_race("Race 2")
        for m in other["cohorts"]["overall"]:
            m["sail"] = m["tracker_sail"]
        gone = other["cohorts"]["overall"][-1]
        gone["tracker_sail"] = None
        self.assertIn(gone["sail"], self.run_races(made_race("Race 1"), (name, other))["rivals"])

    def write(self, folder, name, event="Cup", finished=True):
        title, made = made_race(name)
        place = Path(folder) / name.lower().replace(" ", "-")
        place.mkdir()
        for f, content in made.items():
            (place / f"{f}.json").write_text(json.dumps(content))
        if finished:
            (place / "race.json").write_text(json.dumps(dict(race=name, event=event)))
        return place

    def test_files_are_read_in_order_and_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            for n in (10, 9, 2):
                self.write(folder, f"Race {n}")
            self.write(folder, "Race 1", event="Other")
            now = self.write(folder, "Race 11", finished=False)
            (Path(folder) / "race-9" / "legs.json").unlink()
            result = habits.update(folder, "Cup", (now.name, "Race 11"))
            self.assertEqual((result["races"], result["left_out"]), (["Race 2", "Race 10", "Race 11"], ["Race 9"]))
            self.assertIn("Race 9", (Path(folder) / "habits.html").read_text(encoding="utf-8"))
            stale = json.loads((now / "tacks.json").read_text())
            (now / "tacks.json").write_text(json.dumps(dict(stale, provenance=dict(event_graph_sha256="x"))))
            with self.assertRaisesRegex(ValueError, "different legs"):
                habits.update(folder, "Cup", (now.name, "Race 11"))
            made = dict(folder=now, event="Cup", race="Race 11")
            self.assertIn("different legs", race.compare_races(made)[1])     # reported, and the page still builds

    def test_text_is_escaped(self):
        result = self.run_races(made_race("Race <1>"))
        self.assertNotIn("<1>", habits.render(copy.deepcopy(result)))


DAY = 86400 * 1_000_000


class RecurringTest(unittest.TestCase):
    """S5 with inverted races left out."""
    def setUp(self):
        self.cfg, self.rules = habits.read_config()[0], habits.read_recurring()[0]

    def build(self, count=7, inverted=(), days=2, missing=(), **values):
        races = []
        for i in range(count):
            pick = {k: v[i] if isinstance(v, list) else v for k, v in values.items()}
            name, made = made_race(f"Race {i}", **pick)
            made["legs"]["signal_utc_us"] = (20000 + i % days) * DAY
            made["cohorts"]["race"] = made["cohorts"]["overall"]
            for n, m in enumerate(made["cohorts"]["overall"]):
                m.update(sail=m["tracker_sail"], supported_edges=9, gps_finish=None if (i, n) in missing else 60 if i in inverted and n < 5 else 3)
            made["straightline"]["comparisons"][0]["port"]["progress_mps"] = 0.0      # so only time is judged here
            for r in made["timesplit"]["boat_legs"]:
                r.update(boats=RIVALS, gap_s=sum(p["seconds"] for p in r["parts"].values()))
            races.append((name, made))
        return races

    def look(self, races, **changed):
        result = habits.analyse(races, "USA 1", self.cfg)
        before = json.dumps(result)
        result.update(habits.recurring(races, "USA 1", self.cfg, dict(self.rules, **changed), inversion.read_config()[0],
                                       ledger.read_config()[0], "Cup"))
        self.assertEqual(before, json.dumps({k: result[k] for k in json.loads(before)}))   # only added to
        return result

    def rows(self, result):
        report = debrief.Report(dict(habits=result), "USA 1")
        rules.answer(report)
        for id in ("H1", "H2", "H4", "H5"):
            for e in report.result[id]["evidence"]:
                at = result
                for k in e["pointer"].split("/")[1:]:
                    at = at[int(k)] if isinstance(at, list) else at[k]
        return report.result

    def test_an_inverted_race_is_left_out_but_stays_on_the_page(self):
        # Six races repeat. The seventh, inverted one went the other way and would have spoiled it.
        result = self.look(self.build(inverted=(6,), distance=[40] * 6 + [-40]))
        self.assertEqual(result["recurring"]["left_out"], ["Race 6"])
        self.assertIsNone(next(m for m in result["measures"] if m["key"] == "beat_distance")["direction"])
        self.assertIn("beat_distance", result["recurring"]["mistakes"])
        page = habits.render(result)
        self.assertIn("R6 (inverted)", page)
        self.assertIn("Race 6 left out: inverted", page)
        rows = self.rows(result)
        self.assertIn("Extra distance on the beats, 6 of 6 races", rows["H1"]["answer"])
        self.assertIn("Race 6 left out: inverted, 5 of the 6", rows["H1"]["how_we_know"])

    def test_an_inverted_race_cannot_make_a_mistake_repeat(self):
        result = self.look(self.build(count=6, inverted=(5,)))
        self.assertEqual(next(m for m in result["measures"] if m["key"] == "beat_distance")["direction"], "more")
        self.assertEqual(result["recurring"]["mistakes"], [])
        rows = self.rows(result)
        self.assertTrue(rows["H1"]["answer"].startswith("Nothing repeats yet"))
        self.assertIn("nothing to rank", rows["H2"]["answer"])
        self.assertEqual(rows["H5"]["answer"], "Nothing to pick: no mistake repeats.")

    def test_an_unresolved_race_is_counted_and_reported(self):
        races = self.build(inverted=(6,), missing={(6, 4)})
        result = self.look(races)
        self.assertEqual((result["recurring"]["left_out"], result["recurring"]["unresolved"]), ([], ["Race 6"]))
        self.assertTrue(result["recurring"]["without_unresolved"]["same"])
        self.assertIn("R 4 had no finish", self.rows(result)["H1"]["how_we_know"])

    def test_one_day_is_not_a_habit(self):
        result = self.look(self.build(days=1))
        self.assertEqual((result["recurring"]["mistakes"], result["recurring"]["practise"]), ([], []))

    def test_cost_comes_once_from_the_ledger(self):
        result = self.look(self.build())
        self.assertEqual(result["recurring"]["mistakes"], ["beat_distance", "beat_speed"])
        self.assertEqual([(r["topic"], r["seconds"]) for r in result["recurring"]["ranked"]], [("sailing between tacks on the beats", 45)])
        rows = self.rows(result)
        self.assertEqual(rows["H2"]["answer"], "Sailing between tacks on the beats: 45 BL in the middle race.")
        self.assertEqual(rows["H5"]["answer"], "Sailing between tacks on the beats.")

    def test_a_trade_is_neither_mistake_nor_strength(self):
        r = self.look(self.build(distance=40, speed=-40))["recurring"]
        self.assertEqual((r["mistakes"], r["strengths"]), ([], []))

    def test_strengths_are_kept_apart(self):
        result = self.look(self.build(distance=-40, speed=-5))
        self.assertEqual((result["recurring"]["mistakes"], result["recurring"]["strengths"]), ([], ["beat_distance", "beat_speed"]))
        self.assertIn("Sailing less distance on the beats, 7 of 7 races", self.rows(result)["H4"]["answer"])
        inverted = self.look(self.build(count=6, inverted=(5,), distance=-40, speed=-5))
        self.assertEqual(inverted["recurring"]["strengths"], [])

    def costs(self, **seconds):
        return [dict(bucket=b, topic=habits.BUCKETS[b][0], seconds=seconds.get(b), metres=seconds.get(b)) for b in habits.BUCKETS]

    def test_missing_and_negative_costs_come_last_without_a_price(self):
        ranked = habits.priced(["rounding", "tack_cost", "gybe_cost", "fade"], self.costs(tacks=9.0, gybes=-2.0))
        self.assertEqual([(r["topic"], r["seconds"]) for r in ranked],
                         [("tacks", 9.0), ("mark roundings", None), ("gybes", None), ("fading late in the leg", None)])

    def test_at_most_two_to_practise_with_ties_and_refusals(self):
        races = self.build(distance=40, speed=5)
        original = habits.priced
        three = [dict(topic=t, seconds=1.0, metres=m, bucket=None, measures=["rounding"]) for t, m in (("a", 90.0), ("b", 52.0), ("c", 50.0))]
        try:
            habits.priced = lambda *_: three
            r = self.look(races)["recurring"]
            self.assertEqual(([x["topic"] for x in r["practise"]], r["tied_with_last"]), (["a", "b"], ["c"]))
            r = self.look(races, rejected_topics=["a"])["recurring"]
            self.assertEqual([x["topic"] for x in r["practise"]], ["b", "c"])
        finally:
            habits.priced = original

    def test_no_trend_from_one_event_however_many_races(self):
        result = self.look(self.build())
        self.assertEqual({t["status"] for t in result["recurring"]["trends"]}, {"unknown"})
        row = self.rows(result)["H3"]
        self.assertEqual(row["how_sure"], "Not enough data")
        self.assertIn("1 event, 7 races", row["how_we_know"])
        points = [("A", "2025-01-01", 10.0), ("C", "2027-01-01", 4.0), ("B", "2026-01-01", 7.0)]
        self.assertEqual(habits.trend(points, self.rules)["slope"], -3)
        self.assertEqual(habits.trend(points[:2] + [("B", "2026-01-01", None)], self.rules)["status"], "unknown")

    def test_no_comparison_says_what_is_missing(self):
        report = debrief.Report({}, "USA 1")
        rules.answer(report)
        self.assertIn("habits.json", report.result["H1"]["how_we_know"])


if __name__ == "__main__":
    unittest.main()
