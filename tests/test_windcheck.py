import json
import tempfile
import unittest
from pathlib import Path

from coach import windcheck
from coach.gate import SEC

T0 = 1783339200                                   # 2026-07-06 12:00 UTC


def rows(*directions):
    return [dict(utc=f"2026-07-06T12:{5 * i:02d}:00Z", direction_from_deg=d, null_reason=None if d is not None else "x")
            for i, d in enumerate(directions)]


def tacks(*offsets, status="supported"):
    points = [dict(utc_us=(T0 + 300 * i) * SEC, axis_offset_deg=d) for i, d in enumerate(offsets)]
    return dict(schema_version=windcheck.TACKS_SCHEMA, race="R", legs=[
        dict(leg=1, kind="beat", shift=dict(status=status, points=points)),
        dict(leg=2, kind="run", shift=dict(status="unsupported", points=[]))])


class WindCheckTest(unittest.TestCase):
    def setUp(self):
        self.cfg = windcheck.read_config()[0]
        self.left = tacks(4, 2, 0, -2, -4)

    def verdict(self, fleet, **stations):
        legs = windcheck.analyse(fleet, stations, self.cfg)["legs"]
        return legs[0]["verdict"], legs[0]["same_way"]

    def test_turn_crosses_north(self):
        self.assertEqual(windcheck.unwrapped([358, 1, 359, 4]), [358, 361, 359, 364])

    def test_backed_only_when_stations_turn_the_same_way_enough(self):
        left, steady, right = rows(3, 1, 359, 357, 355), rows(200, 201, 200, 199, 200), rows(200, 202, 204, 206, 208)
        self.assertEqual(self.verdict(self.left, A=left, B=left, C=steady), ("backed", ["A", "B"]))
        self.assertEqual(self.verdict(self.left, A=left, B=right, C=steady), ("not_backed", ["A"]))
        self.assertEqual(self.verdict(self.left, A=right, B=right, C=right), ("not_backed", []))

    def test_abstains_with_few_stations_missing_reports_or_a_small_change(self):
        left, thin = rows(3, 1, 359, 357, 355), rows(3, None, None, 357, 355)
        self.assertEqual(self.verdict(self.left, A=left, B=left, C=thin)[0], "unknown")
        self.assertEqual(self.verdict(tacks(1, .5, 0, -.5, -1), A=left, B=left, C=left)[0], "too_small")

    def test_unsupported_beats_are_left_out(self):
        self.assertEqual(windcheck.analyse(tacks(4, 0, status="unsupported"), {}, self.cfg)["legs"], [])

    def test_check_reads_race_day_files(self):
        with tempfile.TemporaryDirectory() as d:
            files = []
            for name in "ABC":
                p = Path(d) / f"{name}.json"
                p.write_text("{}")
                files.append((p, dict(station=name, rows=rows(3, 1, 359, 357, 355))))
            made = windcheck.check(self.left, files)
            self.assertEqual(made["legs"][0]["verdict"], "backed")
            self.assertEqual(sorted(made["provenance"]["station_files_sha256"]), ["A.json", "B.json", "C.json"])
            self.assertIsNone(windcheck.check(self.left, [(p, dict(rows=[]))]))

    def test_config_is_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"agreeing_share": 1.5}, {"minimum_reports": 2}, {"minimum_stations": 0}, {"extra": 1}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    windcheck.read_config(p)


if __name__ == "__main__":
    unittest.main()
