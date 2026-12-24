import gzip
import tempfile
import unittest
from pathlib import Path

from coach.inspect_track import inspect


def kml(rows):
    points = []
    for stamp, lon, lat in rows:
        points.append(
            f'<Placemark><TimeStamp><when>{stamp}</when></TimeStamp>'
            f'<Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>'
        )
    return ('<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Folder>'
            + ''.join(points) + '</Folder></Document></kml>').encode()


class InspectionTests(unittest.TestCase):
    def inspect_rows(self, rows, summary_only=False):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "synthetic.kml.gz"
            p.write_bytes(gzip.compress(kml(rows)))
            return inspect(p, summary_only=summary_only)

    def test_repeated_out_of_order_block(self):
        a = ("2026-01-01T00:00:00Z", 0, 0)
        b = ("2026-01-01T00:00:03Z", .0001, 0)
        c = ("2026-01-01T00:00:06Z", .0002, 0)
        output = self.inspect_rows([a,b,a,b,a,b,c], summary_only=True)
        self.assertEqual(output["accepted"], 3)
        self.assertEqual(output["rejected_count"], 4)
        self.assertEqual(output["timestamp_diagnostics"]["source_timestamp_reversals"], 2)
        self.assertEqual(output["timestamp_diagnostics"]["duplicate_timestamp_groups"], 2)
        self.assertEqual(output["timestamp_diagnostics"]["conflicting_coordinate_groups"], 0)
        self.assertEqual(output["gap_reasons"], {"nonadjacent source records": 1})
        self.assertEqual(output["supported_edges"], 1)
        self.assertEqual(output["supported_reverse_ordinal_edges"], 0)
        for key in ("sample_fixes", "sample_edges", "first_utc", "last_utc", "rejected"):
            self.assertNotIn(key, output)

    def test_conflicting_duplicate_and_bad_timestamp_reported(self):
        output = self.inspect_rows([
            ("2026-01-01T00:00:00Z", 0, 0),
            ("2026-01-01T01:00:00+01:00", 1, 0),
            ("invalid", 0, 0),
        ])
        self.assertEqual(output["timestamp_diagnostics"]["conflicting_coordinate_groups"], 1)
        self.assertEqual(output["timestamp_diagnostics"]["invalid_timestamps"], 1)
        self.assertEqual(output["rejected_count"], 2)
        self.assertEqual(output["accepted"], 1)
        self.assertEqual(output["supported_edges"], 0)
        self.assertIsNone(output["median_ground_speed_mps"])
        self.assertEqual(output["sample_fixes"][0]["ordinal"], 0)
