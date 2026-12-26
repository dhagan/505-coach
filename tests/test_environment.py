import hashlib
import json
import unittest
import tempfile
from pathlib import Path
from coach import conditions
from coach.environment import beat_tide, model_current, race_day, side_wind_reason, station_wind, utc_us, KNOT_MPS

NOON = utc_us("2030-05-04T12:00:00Z")
MINUTE = 60 * 10 ** 6


def tide_model(up, name="fine", times=("12:00", "12:15", "12:30"), step=.01, only=None):
    """A made-up grid around 40 N, 70 W. `up(east index)` is knots flowing north in that column."""
    rows = []
    for i in range(-3, 4):
        for j in range(-3, 4):
            for t in times:
                v = up(j)
                rows.append(dict(utc=f"2030-05-04T{t}:00Z", latitude_deg=40 + i * step, longitude_deg=-70 + j * step,
                                 speed_kn=abs(v), direction_to_deg=0 if v >= 0 else 180, east_mps=0.0,
                                 north_mps=v * KNOT_MPS, null_reason=None))
    return name, dict(rows=rows, source_metadata=dict(model=name, interval_minutes=15))


def beat(**changes):
    """A 2.2 km beat due north, sailed 12:02 to 12:28."""
    return dict(dict(leg=1, start_us=NOON + 2 * MINUTE, end_us=NOON + 28 * MINUTE, start=[39.99, -70.0], mark=[40.01, -70.0],
                     length_m=2223.9, fleet_from_deg=0.0), **changes)


class TideOverBeatTest(unittest.TestCase):
    def setUp(self):
        self.cfg = conditions.read_config()[0]

    def look(self, *models, **changes):
        return beat_tide(models, beat(**changes), self.cfg)

    def test_uniform_flow_favours_no_side(self):
        made = self.look(tide_model(lambda j: .5), tide_model(lambda j: .5, "other"))
        self.assertEqual((made["status"], made["side"]), ("modelled", None))
        self.assertIn("same on both sides", made["reason"])
        self.assertAlmostEqual(made["models"][0]["middle"]["up_kn"], .5)
        self.assertAlmostEqual(made["models"][0]["middle"]["to_deg"], 0)

    def test_side_follows_the_gradient_and_flips_with_the_beat(self):
        east_better = lambda j: .3 * j
        two = tide_model(east_better), tide_model(east_better, "other")
        self.assertEqual(self.look(*two)["side"], "right")
        self.assertEqual(self.look(tide_model(lambda j: -.3 * j), tide_model(lambda j: -.3 * j, "other"))["side"], "left")
        # Sailing south, the east is on the left, and tide running north is against the boat.
        south = self.look(*two, start=[40.01, -70.0], mark=[39.99, -70.0], fleet_from_deg=180.0)
        self.assertEqual(south["side"], "right")
        self.assertLess(south["models"][0]["left"]["up_kn"], 0)

    def test_models_that_disagree_call_no_side(self):
        mine = tide_model(lambda j: .3 * j)
        self.assertIn("opposite", self.look(mine, tide_model(lambda j: -.3 * j, "other"))["reason"])
        apart = self.look(mine, tide_model(lambda j: 2 + .3 * j, "other"))
        self.assertIsNone(apart["side"])
        self.assertIn("differ from each other", apart["reason"])
        self.assertIn("only one model", self.look(mine)["reason"])

    def test_missing_grid_or_time_is_unknown(self):
        flow = lambda j: .5
        self.assertEqual(self.look()["status"], "unknown")
        self.assertEqual(self.look(tide_model(flow), start=[45.0, -70.0], mark=[45.02, -70.0])["status"], "unknown")
        self.assertEqual(self.look(tide_model(flow, times=("12:00",)))["status"], "unknown")
        self.assertEqual(self.look(tide_model(flow, times=("12:00", "12:30")))["status"], "unknown")


class RaceDayTest(unittest.TestCase):
    def test_files_are_found_by_the_times_inside_them(self):
        with tempfile.TemporaryDirectory() as d:
            def put(name, station, *utcs, schema="environment-observations-1"):
                (Path(d) / name).write_text(json.dumps(dict(schema_version=schema, kind="measured_station_wind", station=station,
                                                            rows=[dict(utc=t) for t in utcs])))
            put("a-04May.json", "A", "2030-05-03T12:00:00Z")            # misleading name
            put("b.json", "B", "2030-05-04T12:00:00Z")
            put("c.json", "B", "2030-05-04T12:05:00Z")
            put("d.json", "D", "2030-05-04T12:00:00Z", schema="other")
            (Path(d) / "e.json").write_text("{")
            files, left_out = race_day(d, NOON, NOON + 10 * MINUTE, 0)
            self.assertEqual([p.name for p, _ in files], ["b.json"])
            self.assertEqual(len(left_out), 3)
            self.assertIn("second B file", left_out[0])


class SideWindTest(unittest.TestCase):
    def test_shore_station_cannot_compare_sides(self):
        said = side_wind_reason({"Pier": (40.0, -69.9), "Hut": None}, [beat()])
        self.assertIn("both sides", said)
        self.assertIn("Pier", said)
        self.assertIn("No wind station", side_wind_reason({"Hut": None}, [beat()]))

    def test_one_side_only_is_still_not_enough(self):
        self.assertIsNotNone(side_wind_reason({"A": (40.0, -69.995), "B": (40.001, -69.995)}, [beat()]))
        self.assertIsNone(side_wind_reason({"A": (40.0, -69.995), "B": (40.0, -70.005)}, [beat()]))
        self.assertIn("not known", side_wind_reason({"A": (40.0, -70.0)}, []))


def source(raw):
    return dict(repo="fixture", commit="fixture", path="fixture",
                expected_blob=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())


def current(samples=None, units=None):
    return json.dumps({"schema":{"name":"tidal-current"},
        "source":{"provider":"fixture","model":"fixture","interval_minutes":15},
        "units":units or {"speed":"kn (converted from m/s)","direction":"degrees true, direction the water flows to"},
        "cells":[{"latitude":50.75,"longitude":-1,"samples":samples or [
            {"time_utc":"2026-07-06T10:00:00Z","speed_kn":2,"direction_to_deg":90}]}]}).encode()


class TestEnvironment(unittest.TestCase):
    def test_current_direction_to_and_original_lineage(self):
        raw = current()
        result = model_current(raw, source=source(raw))
        row = result["rows"][0]
        self.assertAlmostEqual(row["east_mps"],2*KNOT_MPS)
        self.assertAlmostEqual(row["north_mps"],0)
        self.assertEqual(row["cell_ordinal"],0)
        self.assertEqual(row["sample_ordinal"],0)
        self.assertEqual(result["kind"],"modeled_surface_current")

    def test_wind_direction_from_and_local_date(self):
        raw = b"DATE,TIME,WSPD,WD,GST\n06/07/2026,00:00,10,90,14\n06/07/2026,00:05,0,,0\n"
        result = station_wind(raw, source=source(raw), station="Test", date_local="2026-07-06",
                              offset_minutes=60, station_position={"latitude_deg":50.75,"longitude_deg":-1,"source_url":"fixture"})
        self.assertEqual(result["rows"][0]["utc"],"2026-07-05T23:00:00Z")
        self.assertAlmostEqual(result["rows"][0]["east_mps"],-10*KNOT_MPS)
        self.assertIsNone(result["rows"][1]["east_mps"])
        self.assertIsNotNone(result["rows"][1]["null_reason"])
        self.assertEqual(result["rows"][1]["row_number"],3)

    def test_bad_hash_rejected(self):
        raw = current()
        with self.assertRaisesRegex(ValueError,"blob mismatch"):
            model_current(raw, source=source(b"wrong"))

    def test_wrong_convention_rejected(self):
        raw = current(units={"speed":"m/s","direction":"from"})
        with self.assertRaisesRegex(ValueError,"unsupported current units"):
            model_current(raw, source=source(raw))

    def test_no_fill_or_overnight_current_interpolation(self):
        raw = current(samples=[
            {"time_utc":"2026-07-06T17:45:00Z","speed_kn":1,"direction_to_deg":0},
            {"time_utc":"2026-07-07T10:00:00Z","speed_kn":None,"direction_to_deg":90}])
        result = model_current(raw, source=source(raw))
        self.assertEqual(len(result["rows"]),2)
        self.assertIsNone(result["rows"][1]["north_mps"])

    def test_non_utc_current_rejected(self):
        raw = current(samples=[{"time_utc":"2026-07-06T10:00:00","speed_kn":1,"direction_to_deg":0}])
        with self.assertRaisesRegex(ValueError,"explicitly UTC"):
            model_current(raw, source=source(raw))

    def test_duplicate_current_time_rejected(self):
        s={"time_utc":"2026-07-06T10:00:00Z","speed_kn":1,"direction_to_deg":0}
        raw=current(samples=[s,s])
        with self.assertRaisesRegex(ValueError,"nonmonotonic"):
            model_current(raw,source=source(raw))

    def test_station_unverified_location_not_invented(self):
        raw=b"DATE,TIME,WSPD,WD,GST\n06/07/2026,00:00,2,0,3\n"
        r=station_wind(raw,source=source(raw),station="Test",date_local="2026-07-06",offset_minutes=60)
        self.assertIsNone(r["latitude_deg"])
        self.assertEqual(r["position_null_reason"],"station_position_unverified")

    def test_batch_validation_before_output(self):
        import tempfile
        from pathlib import Path
        from coach.environment_batch import run
        raw = current()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"input.json").write_bytes(raw)
            manifest={"repository":"fixture","commit":"fixture","station_positions":{},
                      "sources":[{"kind":"current","local_name":"input.json","path":"fixture",
                                  "git_blob_sha1":source(raw)["expected_blob"]}]}
            result=run(manifest,root,root/"out")
            self.assertEqual(result[0]["supported_vectors"],1)
            with self.assertRaises(FileExistsError):
                run(manifest,root,root/"out")
            manifest["sources"][0]["git_blob_sha1"]="wrong"
            with self.assertRaisesRegex(ValueError,"blob mismatch"):
                run(manifest,root,root/"out2")
            self.assertFalse((root/"out2").exists())
