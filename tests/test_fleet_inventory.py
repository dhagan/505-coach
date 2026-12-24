import csv
import gzip
import hashlib
import io
import tempfile
import unittest
from pathlib import Path

from coach.fleet_inventory import inventory, read_manifest, export_csv

DOC = "Synthetic Race 1"


def kml(sail, points, event=DOC):
    p = ''.join(f'<Placemark><TimeStamp><when>2026-01-01T12:00:0{i}Z</when>'
                f'</TimeStamp><Point><coordinates>{i / 10000},0,0</coordinates></Point>'
                f'</Placemark>' for i in range(points))
    return (f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>{event}</name>'
            f'<Folder><name>{sail} - Synthetic Helm / Crew</name>{p}</Folder>'
            '</Document></kml>').encode()


class FleetInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)

    def row(self, sail, points, *, write=True, kml_sail=None, event=DOC):
        data = kml(kml_sail or sail, points, event)
        fname = sail.replace(" ", "-") + ".kml.gz"
        if write:
            (self.d / fname).write_bytes(gzip.compress(data))
        return dict(sail=sail, source_kml_gz=fname, source_sha256=hashlib.sha256(data).hexdigest(),
                    points=points, status="ok" if points else "no_points")

    def manifest(self, rows):
        path = self.d / "manifest.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        return path

    def test_verified_empty_missing_and_valid(self):
        rows = [self.row("USA 1001", 2), self.row("GBR 1002", 0),
                self.row("GER 1003", 1, write=False)]
        result = inventory(self.manifest(rows), self.d, DOC)["tracks"]
        self.assertEqual([t["state"] for t in result],
                         ["verified_nonempty", "verified_empty", "missing"])
        self.assertEqual(result[0]["quality"]["supported_edges"], 1)
        self.assertNotIn("quality", result[1])
        self.assertNotIn("quality", result[2])
        self.assertNotIn("sample_fixes", result[0]["quality"])
        self.assertNotIn("first_utc", result[0]["quality"])

    def test_integrity_errors_fail_closed(self):
        rows = [self.row("USA 1001", 2, kml_sail="USA 9999"),
                self.row("GBR 1002", 2, event="Wrong race"),
                self.row("GER 1003", 2)]
        rows[2]["source_sha256"] = "0" * 64
        rows[2]["points"] = 3
        result = inventory(self.manifest(rows), self.d, DOC)["tracks"]
        self.assertEqual([t["state"] for t in result], ["integrity_error"] * 3)
        self.assertEqual(result[0]["errors"], ["sail/folder identity mismatch"])
        self.assertEqual(result[1]["errors"], ["race/document mismatch"])
        self.assertEqual(result[2]["errors"], ["content hash mismatch", "point count mismatch"])
        self.assertTrue(all("quality" not in t for t in result))

    def test_manifest_rejects_path_escape_and_duplicate(self):
        row = self.row("USA 1001", 2)
        bad = dict(row, source_kml_gz="../track.kml.gz")
        with self.assertRaises(ValueError):
            read_manifest(self.manifest([bad]))
        with self.assertRaises(ValueError):
            read_manifest(self.manifest([row, row]))

    def test_csv_preserves_empty_state_and_no_invented_quality(self):
        result = inventory(self.manifest([self.row("USA 1001", 0)]), self.d, DOC)
        out = io.StringIO()
        export_csv(result, out)
        row = next(csv.DictReader(io.StringIO(out.getvalue())))
        self.assertEqual(row["state"], "verified_empty")
        self.assertEqual(row["observed_points"], "0")
        self.assertEqual(row["supported_edges"], "")
