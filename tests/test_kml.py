import gzip
import hashlib
import tempfile
import unittest
from pathlib import Path
from coach.kml import read_kml
from coach.ingest import normalize

XML = b'''<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
<Placemark><TimeStamp><when>2026-07-01T12:00:00Z</when></TimeStamp><Point><coordinates>-1,50,0</coordinates></Point></Placemark>
<Placemark><TimeStamp><when>2026-07-01T12:00:10Z</when></TimeStamp><Point><coordinates>-1.0001,50,0</coordinates></Point></Placemark>
<Placemark><Point><coordinates>bad</coordinates></Point></Placemark>
</Document></kml>'''

class KmlTests(unittest.TestCase):
    def test_gzip_and_lineage(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "track.kml.gz"
            raw = gzip.compress(XML)
            p.write_bytes(raw)
            result = read_kml(p)
            self.assertEqual(result["file_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual(result["content_sha256"], hashlib.sha256(XML).hexdigest())
            self.assertEqual(result["point_count"], 3)
            fixes, edges, rejected = normalize(result["rows"], result["file_sha256"])
            self.assertEqual([f["ordinal"] for f in fixes], [0,1])
            self.assertEqual(rejected[0]["ordinal"], 2)
            self.assertGreater(edges[0]["speed_mps"], 0)
    def test_plain_kml(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "track.kml"
            p.write_bytes(XML)
            self.assertEqual(read_kml(p)["point_count"], 3)
