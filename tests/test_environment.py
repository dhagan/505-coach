import hashlib
import json
import unittest
from coach.environment import model_current, station_wind, KNOT_MPS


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
