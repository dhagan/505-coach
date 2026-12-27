import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from coach import observations


def fixture():
    tracks = [
        dict(sail="USA 1", source_id="hash-a", state="verified_nonempty"),
        dict(sail="GBR 2", source_id="hash-b", state="verified_nonempty"),
        dict(sail="GER 3", source_id="hash-c", state="verified_empty"),
    ]
    fixes = []
    for sail, stamps in (("USA 1", [0, 3, 70]), ("GBR 2", [0, 4])):
        for n, t in enumerate(stamps):
            fixes.append(dict(sail=sail, ordinal=n, utc_us=t*1_000_000,
                              lat_deg=0.1+n/1000, lon_deg=0.2, quality="valid"))
    edges = []
    for sail, a, b, start, end, gap in (("USA 1",0,1,0,3,False),
                                        ("USA 1",1,2,3,70,True),
                                        ("GBR 2",0,1,0,4,False)):
        edges.append(dict(sail=sail, from_ordinal=a, to_ordinal=b,
                          start_us=start*1_000_000, end_us=end*1_000_000,
                          seconds=float(end-start), gap=gap, gap_reason="time threshold" if gap else None,
                          metres=None if gap else 5.0, speed_mps=None if gap else 5.0/(end-start)))
    return {"tracks":tracks, "fixes":fixes, "edges":edges}


class SavedTracksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.race, self.raw = Path(self.tmp.name) / "race", Path(self.tmp.name) / "raw"
        (self.race / "manifests").mkdir(parents=True)
        self.raw.mkdir()
        (self.raw / "USA-1.kml.gz").write_bytes(b"made up")
        self.inventory = self.race / "fleet_inventory.json"
        self.inventory.write_text(json.dumps(dict(tracks=[dict(
            sail="USA 1", source_file="USA-1.kml.gz", file_sha256=hashlib.sha256(b"made up").hexdigest())])))

    def load(self):
        """(what came back, how many times the original files were read)"""
        with mock.patch.object(observations, "read_tracks", side_effect=lambda *_: fixture()) as read:
            return observations.load_observations(self.inventory, self.raw), read.call_count

    def test_read_once_and_the_copy_is_exact(self):
        self.assertEqual(self.load(), (fixture(), 1))
        again, reads = self.load()
        self.assertEqual((repr(again), reads), (repr(fixture()), 0))

    def test_a_damaged_copy_or_a_new_inventory_is_read_again(self):
        self.load()
        saved, = (self.race / "tracks").iterdir()
        saved.write_text(saved.read_text().replace("0.101", "0.901"))
        self.assertEqual(self.load(), (fixture(), 1))
        self.inventory.write_text(self.inventory.read_text() + " ")
        self.assertEqual(self.load()[1], 1)
        self.assertEqual(len(list((self.race / "tracks").iterdir())), 1)      # the old copy is gone

    def test_a_changed_original_is_never_hidden_by_the_copy(self):
        self.load()
        (self.raw / "USA-1.kml.gz").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            self.load()

    def test_nothing_is_saved_outside_a_race_build(self):
        (self.race / "manifests").rmdir()
        self.assertEqual((self.load()[1], self.load()[1]), (1, 1))
        self.assertFalse((self.race / "tracks").exists())
