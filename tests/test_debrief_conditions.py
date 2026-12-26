"""S3 C rows, from made-up stations, beats and tide models."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from coach import conditions, debrief
from coach.environment import utc_us

SECOND = 10 ** 6
START, FINISH = (utc_us(f"2030-05-04T{t}Z") for t in ("12:00:00", "13:00:00"))


def reports(*values, minutes=5, first=0):
    """(speed, direction) every five minutes from 12:00."""
    return [dict(row_number=i + 2, utc=f"2030-05-04T{12 + (first + i * minutes) // 60:02d}:{(first + i * minutes) % 60:02d}:00Z",
                 speed_kn=v[0], direction_from_deg=v[1], null_reason=None) for i, v in enumerate(values)]


def ramp(a, b, turn=0, start=355):
    return reports(*[(a + (b - a) * i / 12, (start + turn * i / 12) % 360) for i in range(13)])


def leg(n, a, b, axis):
    at = [40 - .01, -70.0], [40 + .01, -70.0]
    return dict(leg=n, tacks_index=n - 1, start_us=START + a * 60 * SECOND, end_us=START + b * 60 * SECOND, start=at[0],
                mark=at[1], length_m=2223.9, fleet_from_deg=axis)


class ConditionsCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def station(self, name, rows, east=.02):
        (self.folder / f"{name}.json").write_text(json.dumps(dict(
            schema_version="environment-observations-1", kind="measured_station_wind", station=name, source=dict(path=name),
            latitude_deg=None if east is None else 40.0, longitude_deg=None if east is None else -70 + east, rows=rows)))

    def made(self, beats=(), start=START, finish=FINISH, **more):
        return conditions.build(self.folder, start, finish, beats=beats, **more)

    def rows(self, made, **data):
        found = debrief.build(dict(conditions=made, **data))["rows"]
        for row in found:
            for e in row["evidence"]:
                if e["artifact"] == "conditions.json":
                    value = made
                    for key in e["pointer"].strip("/").split("/"):
                        value = value[int(key)] if isinstance(value, list) else value[key]
                    self.assertIsNotNone(value)
        return {r["id"]: r for r in found if r["id"][0] == "C"}


class SpeedTest(ConditionsCase):
    def test_nearest_known_station_is_named_with_age_place_and_source(self):
        self.station("Far", ramp(9, 9), .2)
        self.station("Near", ramp(10, 14))
        self.station("Nowhere", ramp(10, 14), None)
        made = self.made([leg(1, 0, 20, 0)], START + 30 * SECOND, FINISH - 40 * SECOND)
        self.assertEqual((made["station"], made["begin"]["age_s"], made["end"]["age_s"]), ("Near", -30, 40))
        self.assertEqual(made["begin"]["source"], dict(path="Near"))
        row = self.rows(made)["C1"]
        self.assertTrue(row["answer"].startswith("Built: 10.0 kn at the start, 14.0 kn at the finish (+4.0) at Near."))
        self.assertIn("km from the start", row["how_we_know"])
        self.assertIn("30 s before our start and 40 s after our finish", row["how_we_know"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))

    def test_trend_words_at_the_limit(self):
        for end, word in ((12, "Built"), (11.9, "Held steady"), (8.1, "Held steady"), (8, "Dropped")):
            self.station("Near", ramp(10, end))
            self.assertTrue(self.rows(self.made([leg(1, 0, 20, 0)]))["C1"]["answer"].startswith(word), end)

    def test_stations_that_disagree_are_shown(self):
        self.station("Near", ramp(10, 14))
        self.station("Same", ramp(8, 13), .1)
        self.station("Other", ramp(14, 10), .1)
        row = self.rows(self.made([leg(1, 0, 20, 0)]))["C1"]
        self.assertIn("Stations disagree: it dropped at Other.", row["answer"])
        self.assertNotIn("Same", row["answer"])

    def test_stale_reports_and_missing_ends_are_not_used(self):
        self.station("Near", ramp(10, 14)[:12])                                    # last report five minutes early
        row = self.rows(self.made([leg(1, 0, 20, 0)]))["C1"]
        self.assertEqual(row["answer"], "Not enough data")
        self.assertIn("Near has no report within 180 s of the finish", row["how_we_know"])
        row = self.rows(self.made([leg(1, 0, 20, 0)], finish=None))["C1"]
        self.assertIn("Our finish time is not known", row["how_we_know"])
        self.assertEqual(row["how_sure"], "Not enough data")

    def test_nothing_at_all_says_what_is_missing(self):
        found = {r["id"]: r for r in debrief.build({})["rows"]}
        for id in ("C1", "C2", "C3", "C4"):
            self.assertEqual(found[id]["answer"], "Not enough data")
        self.assertIn("station files", found["C1"]["how_we_know"])
        self.assertIn("tide model files", found["C4"]["how_we_know"])
        self.assertIn("known position", self.rows(self.made([leg(1, 0, 20, 0)]))["C1"]["how_we_know"])


class DirectionTest(ConditionsCase):
    def check(self, verdict, fleet=10, turned=10):
        stations = [dict(station=n, reports=5, turned_deg=turned) for n in ("Near", "B", "C")]
        return dict(legs=[dict(leg=1, verdict=verdict, fleet_turned_deg=fleet, stations=stations,
                               same_way=["Near"] if verdict == "not_backed" else ["Near", "B"])])

    def test_shift_across_north_is_small_not_358(self):
        self.station("Near", ramp(10, 10, 2, 359))
        made = self.made([leg(1, 0, 20, 358), leg(2, 40, 60, 1)])
        self.assertAlmostEqual(made["between_beats"]["fleet_turned_deg"], 3)
        row = self.rows(made)["C2"]
        self.assertIn("From 359° at the start and 1° at the finish at Near: no clear shift.", row["answer"])
        self.assertIn("358° on leg 1, 1° on leg 2", row["answer"])

    def test_shift_that_fleet_and_station_share(self):
        self.station("Near", ramp(10, 10, 12, 355))
        row = self.rows(self.made([leg(1, 0, 20, 356), leg(2, 40, 60, 4)]), windcheck=self.check("backed"))["C2"]
        self.assertIn("355° at the start and 7° at the finish at Near: 12° right", row["answer"])
        self.assertIn("backed the fleet's shift on leg 1", row["how_we_know"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))

    def test_missing_fleet_is_said(self):
        self.station("Near", ramp(10, 10, 12))
        row = self.rows(self.made())["C2"]
        self.assertEqual(row["answer"], "Not enough data")                          # nowhere to place the station
        row = self.rows(self.made(start_line=[39.99, -70.0]))["C2"]
        self.assertIn("12° right", row["answer"])
        self.assertIn("fleet's own shifts were not available", row["how_we_know"])

    def test_disagreement_is_not_enough_data(self):
        self.station("Near", ramp(10, 10, 12))
        beats = [leg(1, 0, 20, 356), leg(2, 40, 60, 4)]
        row = self.rows(self.made(beats), windcheck=self.check("not_backed", -8))["C2"]
        self.assertEqual((row["answer"], row["how_sure"], row["evidence"]), ("Not enough data", "Not enough data", []))
        self.assertIn("on leg 1 the fleet's angles turned 8° left, Near 10° right, and 1 of 3 stations", row["how_we_know"])
        turned_back = self.rows(self.made([leg(1, 0, 20, 4), leg(2, 40, 60, 356)]))["C2"]
        self.assertIn("from leg 1 to leg 2 the fleet's angles turned 8° left and Near 8° right", turned_back["how_we_know"])
        far_off = self.rows(self.made([leg(1, 0, 20, 40)]))["C2"]
        self.assertIn("more than 30° apart (proposed limit)", far_off["how_we_know"])
        steady_fleet = self.rows(self.made([leg(1, 0, 20, 0), leg(2, 40, 60, 0)]))["C2"]
        self.assertEqual(steady_fleet["answer"], "Not enough data")


class SidesTest(ConditionsCase):
    def test_which_side_had_more_wind_is_never_answered_from_stations(self):
        self.station("Near", ramp(10, 14))
        self.station("Other", ramp(18, 10), -.1)
        row = self.rows(self.made([leg(1, 0, 20, 0)]))["C3"]
        self.assertEqual(row["answer"], "Not enough data")
        self.assertIn("both sides of the course at the same time", row["how_we_know"])
        self.station("Near", ramp(10, 14), .005)
        self.station("Other", ramp(18, 10), -.005)
        row = self.rows(self.made([leg(1, 0, 20, 0)]))["C3"]
        self.assertEqual(row["answer"], "Not enough data")
        self.assertIn("no agreed way", row["how_we_know"])


class TideTest(ConditionsCase):
    def model(self, name, up):
        rows = [dict(utc=f"2030-05-04T{h}:{m:02d}:00Z", latitude_deg=40 + i * .01, longitude_deg=-70 + j * .01, east_mps=0.0,
                     north_mps=up(j) * 1852 / 3600, null_reason=None)
                for i in range(-3, 4) for j in range(-3, 4) for h in (12, 13) for m in (0, 15, 30, 45)]
        (self.folder / f"{name}.json").write_text(json.dumps(dict(
            schema_version="environment-observations-1", kind="modeled_surface_current", source=dict(path=name),
            source_metadata=dict(model=name, interval_minutes=15), rows=rows)))

    def test_always_called_a_model_with_and_without_a_side(self):
        beats = [leg(1, 0, 20, 0), leg(2, 40, 60, 0)]
        for up, text in ((lambda j: .5, "No side clearly helped."), (lambda j: -.5 + .3 * j, "helped the right by")):
            self.model("m1", up)
            self.model("m2", up)
            made = self.made(beats)
            row = self.rows(made)["C4"]
            self.assertTrue(row["answer"].startswith("Model, not measured: leg 1, 0.5 kn towards the "), row["answer"])
            self.assertIn(text, row["answer"])
            self.assertIn("proposed", row["how_we_know"])
            self.assertEqual(json.dumps(made), json.dumps(self.made(copy.deepcopy(beats))))
        self.assertIn("against you", row["answer"])

    def test_no_model_for_the_time_or_no_beats(self):
        self.model("m1", lambda j: .5)
        late = leg(1, 0, 20, 0)
        late.update(start_us=late["start_us"] + 5 * 3600 * SECOND, end_us=late["end_us"] + 5 * 3600 * SECOND)
        self.assertIn("No tide model file covers", self.rows(self.made([late]))["C4"]["how_we_know"])
        self.assertIn("beats are not known", self.rows(self.made())["C4"]["how_we_know"])


class BeatsTest(unittest.TestCase):
    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in (dict(side_offset_share=.6), dict(steady_change_kn=0), dict(extra=1)):
                p.write_text(json.dumps({**conditions.read_config()[0], **change}))
                with self.assertRaises(ValueError):
                    conditions.read_config(p)

    def test_race_times_need_our_own_finish(self):
        graph = dict(nodes=[dict(type="control_point", index=i) for i in range(3)])
        places = dict(mark_places=[dict(sail="A 1", control=1, utc_us=5), dict(sail="B 2", control=2, utc_us=9)])
        start = dict(opening_us=1, starts=[dict(sail="A 1", start_us=None), dict(sail="B 2", start_us=2)])
        self.assertEqual(conditions.race_times(start, places, graph, "A 1"), (1, None, "the gate opening"))
        self.assertEqual(conditions.race_times(start, places, graph, "B 2"), (2, 9, "our start"))


if __name__ == "__main__":
    unittest.main()
