import importlib.util
import tempfile
import unittest
from pathlib import Path

from coach.storage_benchmark import (JsonStore, SqliteStore, ParquetStore, choose_params,
                                     write_json, write_sqlite, write_parquet, QUERIES)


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


class StorageParityTests(unittest.TestCase):
    def compare(self, first, second):
        data = fixture()
        params = choose_params(data, "USA 1")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            stores = []
            try:
                for i, (writer, cls) in enumerate((first, second)):
                    p = root / str(i)
                    p.mkdir()
                    writer(data, p)
                    stores.append(cls(p))
                for name, n in (("fix",1),("window",2),("gaps",1),("trace",1)):
                    a, b = (getattr(s, name)(params) for s in stores)
                    self.assertEqual(a, b, name)
                    self.assertEqual(len(a), n)
                self.assertEqual(stores[0].fix(params)[0][-1], "hash-a")
                self.assertEqual(stores[0].gaps(params)[0][-1], "time threshold")
            finally:
                for s in stores:
                    s.close()

    def test_json_and_sqlite_exact_observation_parity(self):
        self.compare((write_json, JsonStore), (write_sqlite, SqliteStore))

    @unittest.skipUnless(importlib.util.find_spec("pyarrow"), "optional PyArrow benchmark dependency not installed")
    def test_json_and_parquet_exact_observation_parity(self):
        self.compare((write_json, JsonStore), (write_parquet, ParquetStore))
