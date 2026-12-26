"""Private observation-only storage experiment; no derived event claims."""
import argparse
import gc
import hashlib
import json
import os
import sqlite3
from contextlib import closing
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from .fleet_inventory import SAIL
from .ingest import normalize
from .kml import read_kml

FIX = ("sail", "ordinal", "utc_us", "lat_deg", "lon_deg", "quality")
EDGE = ("sail", "from_ordinal", "to_ordinal", "start_us", "end_us",
        "seconds", "gap", "gap_reason", "metres", "speed_mps")
OBS = ("sail", "from_ordinal", "to_ordinal", "start_us", "end_us",
       "seconds", "metres", "speed_mps")
GAP = ("sail", "from_ordinal", "to_ordinal", "seconds", "gap_reason")
TRACK = ("sail", "source_id", "state")


def micros(t):
    d = t - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (d.days * 86400 + d.seconds) * 1000000 + d.microseconds


def rows_tuple(rows, fields):
    return sorted(tuple(r[k] for k in fields) for r in rows)


def read_tracks(inventory, source_dir):
    """Every fix and edge from the original track files, each checked against the inventory."""
    tracks, fixes, edges = [], [], []
    for t in inventory["tracks"]:
        if t["state"] not in ("verified_empty", "verified_nonempty"):
            raise ValueError("benchmark requires integrity-verified inventory")
        if not SAIL.fullmatch(t["sail"]) or t["source_file"] != t["sail"].replace(" ", "-") + ".kml.gz":
            raise ValueError("unexpected benchmark source filename")
        path = Path(source_dir) / t["source_file"]
        # No unverified empty or nonempty input silently included.
        if hashlib.sha256(path.read_bytes()).hexdigest() != t["file_sha256"]:
            raise ValueError("benchmark source hash mismatch")
        sail, source = t["sail"], t["file_sha256"]
        tracks.append(dict(sail=sail, source_id=source, state=t["state"]))
        if t["state"] == "verified_empty":
            continue
        kml = read_kml(path)
        if kml["file_sha256"] != source or kml["content_sha256"] != t["content_sha256"]:
            raise ValueError("benchmark source changed during read")
        fs, es, rejected = normalize(kml["rows"], source)
        q = t["quality"]
        if (len(fs), len(rejected), sum(e["gap"] for e in es)) != (
                q["accepted"], q["rejected_count"], q["gaps"]):
            raise ValueError("benchmark normalization differs from inventory")
        by = {f["ordinal"]: micros(f["utc"]) for f in fs}
        fixes.extend(dict(sail=sail, ordinal=f["ordinal"], utc_us=by[f["ordinal"]],
                          lat_deg=f["lat_deg"], lon_deg=f["lon_deg"], quality=f["quality"]) for f in fs)
        edges.extend(dict(sail=sail, from_ordinal=e["from_ordinal"], to_ordinal=e["to_ordinal"],
                          start_us=by[e["from_ordinal"]], end_us=by[e["to_ordinal"]],
                          seconds=e["seconds"], gap=e["gap"], gap_reason=e["gap_reason"],
                          metres=e["metres"], speed_mps=e["speed_mps"]) for e in es)
    return {"tracks": tracks, "fixes": fixes, "edges": edges}


def saved_name(inventory_path):
    """The saved copy for this inventory and this reading code, or None outside a race build.

    A change to either gives another name, so an old copy is never picked up.
    """
    folder = Path(inventory_path).parent
    if not (folder / "manifests").is_dir():
        return None
    here = Path(__file__).resolve().parent
    made = hashlib.sha256(Path(inventory_path).read_bytes())
    for name in ("storage_benchmark.py", "ingest.py", "kml.py", "fleet_inventory.py"):
        made.update(hashlib.sha256((here / name).read_bytes()).digest())
    return folder / "tracks" / f"{made.hexdigest()}.json"


def pack(data):
    """Columns, not rows: smaller, and quicker to read back."""
    return json.dumps({kind: dict(fields=(f := list(rows[0]) if rows else []), columns=[[r[k] for r in rows] for k in f])
                       for kind, rows in data.items()}, separators=(",", ":"), allow_nan=False)


def unpack(text):
    return {kind: [dict(zip(t["fields"], row)) for row in zip(*t["columns"])] for kind, t in json.loads(text).items()}


def load_observations(inventory_path, source_dir):
    """The fleet's fixes and edges. Read from the original files once in a race build, then from a saved copy.

    The original files are hashed against the inventory every time, saved copy or not. The copy carries
    its own hash, and one that does not match is read again from the originals.
    """
    inventory = json.loads(Path(inventory_path).read_text())
    saved = saved_name(inventory_path)
    if saved and saved.is_file():
        for t in inventory["tracks"]:
            if hashlib.sha256((Path(source_dir) / t["source_file"]).read_bytes()).hexdigest() != t["file_sha256"]:
                raise ValueError("benchmark source hash mismatch")
        head, _, text = saved.read_text(encoding="utf-8").partition("\n")
        if head == hashlib.sha256(text.encode()).hexdigest():
            return unpack(text)
    data = read_tracks(inventory, source_dir)
    if saved:
        text = pack(data)
        saved.parent.mkdir(mode=0o700, exist_ok=True)
        for old in saved.parent.glob("*.json"):
            old.unlink(missing_ok=True)
        partial = saved.with_name(f"{saved.stem}.{os.getpid()}.partial")
        with os.fdopen(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.write(hashlib.sha256(text.encode()).hexdigest() + "\n" + text)
        os.replace(partial, saved)
    return data


def write_json(data, root):
    nested = {t["sail"]: {"source_id": t["source_id"], "state": t["state"],
                           "fixes": [], "edges": []} for t in data["tracks"]}
    for kind in ("fixes", "edges"):
        for row in data[kind]:
            nested[row["sail"]][kind].append({k: v for k, v in row.items() if k != "sail"})
    with (root / "race.json").open("w") as f:
        json.dump(nested, f, separators=(",", ":"), allow_nan=False)


def write_sqlite(data, root):
    path = root / "race.sqlite"
    if path.exists():
        raise ValueError("output SQLite file already exists")
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
          CREATE TABLE tracks(sail TEXT PRIMARY KEY, source_id TEXT, state TEXT);
          CREATE TABLE fixes(sail TEXT, ordinal INTEGER, utc_us INTEGER,
              lat_deg REAL, lon_deg REAL, quality TEXT, PRIMARY KEY(sail, ordinal));
          CREATE TABLE edges(sail TEXT, from_ordinal INTEGER, to_ordinal INTEGER,
              start_us INTEGER, end_us INTEGER, seconds REAL, gap INTEGER,
              gap_reason TEXT, metres REAL, speed_mps REAL,
              PRIMARY KEY(sail, from_ordinal, to_ordinal));
          """)
        for key, fields in (("tracks", TRACK), ("fixes", FIX), ("edges", EDGE)):
            db.executemany("INSERT INTO " + key + " VALUES (" + ",".join("?" for _ in fields) + ")",
                           (tuple(r[k] for k in fields) for r in data[key]))
        db.executescript("""
          CREATE INDEX edge_time ON edges(start_us, end_us);
          CREATE INDEX edge_gap ON edges(gap);
          CREATE INDEX edge_sail_time ON edges(sail, start_us, end_us);
          """)


def write_parquet(data, root):
    import pyarrow as pa
    import pyarrow.parquet as pq
    for name, fields in (("tracks", TRACK), ("fixes", FIX), ("edges", EDGE)):
        table = pa.Table.from_pylist(data[name]).select(fields)
        if name == "fixes":
            table = table.sort_by([("sail", "ascending"), ("ordinal", "ascending")])
        elif name == "edges":
            table = table.sort_by([("sail", "ascending"), ("start_us", "ascending")])
        pq.write_table(table, root / (name + ".parquet"), compression="zstd", row_group_size=16384)


def trace_rows(edges, fixes, source):
    by = {f["ordinal"]: f for f in fixes}
    return sorted((e["sail"], source, e["from_ordinal"], e["to_ordinal"],
                   by[e["from_ordinal"]]["utc_us"], by[e["to_ordinal"]]["utc_us"],
                   by[e["from_ordinal"]]["lat_deg"], by[e["from_ordinal"]]["lon_deg"],
                   by[e["to_ordinal"]]["lat_deg"], by[e["to_ordinal"]]["lon_deg"])
                  for e in edges)


class JsonStore:
    def __init__(self, root):
        self.boats = json.loads((root / "race.json").read_text())

    def close(self):
        pass

    def _rows(self, kind, sail=None):
        for boat, b in self.boats.items():
            if sail is None or sail == boat:
                for row in b[kind]:
                    yield dict(sail=boat, **row)

    def fix(self, p):
        rows = [r for r in self._rows("fixes", p["sail"]) if r["ordinal"] == p["ordinal"]]
        return [tuple(r[k] for k in FIX) + (self.boats[p["sail"]]["source_id"],) for r in rows]

    def _window(self, p, sail=None):
        return [e for e in self._rows("edges", sail)
                if not e["gap"] and e["start_us"] >= p["lo"] and e["end_us"] <= p["hi"]]

    def window(self, p):
        return rows_tuple(self._window(p), OBS)

    def gaps(self, p):
        return rows_tuple((e for e in self._rows("edges") if e["gap"]), GAP)

    def trace(self, p):
        return trace_rows(self._window(p, p["sail"]), self._rows("fixes", p["sail"]),
                          self.boats[p["sail"]]["source_id"])


class SqliteStore:
    def __init__(self, root):
        self.db = sqlite3.connect((root / "race.sqlite").resolve().as_uri() + "?mode=ro", uri=True)

    def close(self):
        self.db.close()

    def fix(self, p):
        return self.db.execute("""
          SELECT f.sail, ordinal, utc_us, lat_deg, lon_deg, quality, source_id
          FROM fixes f JOIN tracks t ON f.sail=t.sail WHERE f.sail=? AND ordinal=?
          """, (p["sail"], p["ordinal"])).fetchall()

    def window(self, p):
        return self.db.execute("SELECT " + ",".join(OBS) +
                               " FROM edges WHERE gap=0 AND start_us>=? AND end_us<=?"
                               " ORDER BY sail,from_ordinal,to_ordinal", (p["lo"], p["hi"])).fetchall()

    def gaps(self, p):
        return self.db.execute("SELECT " + ",".join(GAP) +
                               " FROM edges WHERE gap=1 ORDER BY sail,from_ordinal,to_ordinal").fetchall()

    def trace(self, p):
        return self.db.execute("""
          SELECT e.sail,t.source_id,e.from_ordinal,e.to_ordinal,a.utc_us,b.utc_us,
                 a.lat_deg,a.lon_deg,b.lat_deg,b.lon_deg
          FROM edges e JOIN fixes a ON a.sail=e.sail AND a.ordinal=e.from_ordinal
          JOIN fixes b ON b.sail=e.sail AND b.ordinal=e.to_ordinal
          JOIN tracks t ON t.sail=e.sail
          WHERE e.sail=? AND e.gap=0 AND start_us>=? AND end_us<=?
          ORDER BY e.sail,e.from_ordinal,e.to_ordinal
          """, (p["sail"], p["lo"], p["hi"])).fetchall()


class ParquetStore:
    def __init__(self, root):
        import pyarrow.parquet as pq
        self.pq, self.root = pq, root

    def close(self):
        pass

    def _read(self, name, fields, filters=None):
        return self.pq.read_table(self.root / (name + ".parquet"),
                                  columns=list(fields), filters=filters).to_pylist()

    def _source(self, p):
        return self._read("tracks", ("source_id",), [("sail", "=", p["sail"])])[0]["source_id"]

    def fix(self, p):
        rows = self._read("fixes", FIX, [("sail", "=", p["sail"]), ("ordinal", "=", p["ordinal"])])
        return [tuple(r[k] for k in FIX) + (self._source(p),) for r in rows]

    def _window(self, p, sail=None):
        filt = [("gap", "=", False), ("start_us", ">=", p["lo"]), ("end_us", "<=", p["hi"])]
        if sail is not None:
            filt.append(("sail", "=", sail))
        return self._read("edges", OBS, filt)

    def window(self, p):
        return rows_tuple(self._window(p), OBS)

    def gaps(self, p):
        return rows_tuple(self._read("edges", GAP, [("gap", "=", True)]), GAP)

    def trace(self, p):
        fixes = self._read("fixes", FIX, [("sail", "=", p["sail"])])
        return trace_rows(self._window(p, p["sail"]), fixes, self._source(p))


STORES = {"nested_json": JsonStore, "indexed_sqlite": SqliteStore, "parquet_arrow": ParquetStore}
WRITERS = {"nested_json": write_json, "indexed_sqlite": write_sqlite, "parquet_arrow": write_parquet}
QUERIES = ("fix", "window", "gaps", "trace")


def choose_params(data, sail):
    fs = [f for f in data["fixes"] if f["sail"] == sail]
    fs.sort(key=lambda f: f["utc_us"])
    if not fs:
        raise ValueError("subject has no observations")
    mid = fs[len(fs)//2]
    return dict(sail=sail, ordinal=mid["ordinal"], lo=mid["utc_us"]-60_000_000,
                hi=mid["utc_us"]+60_000_000)


def memory_status():
    # Linux /proc reports this exec'd process's own mm high-water mark.
    # getrusage.ru_maxrss may inherit the parent's pre-exec high-water value.
    try:
        lines = Path("/proc/self/status").read_text().splitlines()
        values = {line.split(":",1)[0]: int(line.split()[1])
                  for line in lines if line.startswith(("VmRSS:", "VmHWM:"))}
        return values["VmRSS"], values["VmHWM"]
    except (OSError, KeyError, ValueError):
        return None, None


def worker(backend, root, params):
    baseline, initial_peak = memory_status()
    store = STORES[backend](root)
    try:
        for name in QUERIES:
            getattr(store, name)(params)
        _, peak = memory_status()
    finally:
        store.close()
    return dict(baseline_rss_kib=baseline, baseline_peak_rss_kib=initial_peak,
                query_process_peak_rss_kib=peak)


def evaluate(data, output_dir, subject, backends, repeat=5):
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    p = choose_params(data, subject)
    reference = {}
    result = {}
    params_path = root / "query_parameters.private.json"
    params_path.write_text(json.dumps(p))
    for backend in backends:
        target = root / backend
        target.mkdir()  # refuse to overwrite existing experiment artifacts
        gc.collect()
        t = perf_counter()
        WRITERS[backend](data, target)
        build = perf_counter()-t
        sizes = sum(f.stat().st_size for f in target.iterdir() if f.is_file())
        store = STORES[backend](target)
        query_data = {}
        try:
            for name in QUERIES:
                actual = getattr(store, name)(p)
                if name not in reference:
                    reference[name] = actual
                elif actual != reference[name]:
                    raise AssertionError(f"{backend}.{name} logical output differs")
                warm = []
                for _ in range(repeat):
                    t = perf_counter()
                    got = getattr(store, name)(p)
                    warm.append((perf_counter()-t)*1000)
                    if got != actual:
                        raise AssertionError("nondeterministic query output")
                cold = []
                for _ in range(3):
                    t = perf_counter()
                    other = STORES[backend](target)
                    try:
                        got = getattr(other, name)(p)
                    finally:
                        other.close()
                    cold.append((perf_counter()-t)*1000)
                    if got != actual:
                        raise AssertionError("nondeterministic reopened query")
                query_data[name] = dict(rows=len(actual),
                                        warm_median_ms=statistics.median(warm),
                                        reopen_median_ms=statistics.median(cold))
        finally:
            store.close()
        del store
        gc.collect()
        child = subprocess.run([sys.executable, "-m", "coach.storage_benchmark",
                                "--worker", backend, str(target), str(params_path)],
                               check=True, capture_output=True, text=True)
        result[backend] = dict(build_seconds=build, artifact_bytes=sizes, queries=query_data,
                               memory=json.loads(child.stdout))
    return dict(schema_version="observation-storage-benchmark-1",
                tracks=len(data["tracks"]), fixes=len(data["fixes"]), edges=len(data["edges"]),
                warm_repetitions=repeat, reopen_repetitions=3, parity="exact logical rows match",
                backends=result)


def main():
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        _, _, backend, root, params = sys.argv
        print(json.dumps(worker(backend, Path(root), json.loads(Path(params).read_text()))))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory")
    parser.add_argument("source_dir")
    parser.add_argument("output_dir")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--backend", action="append", choices=STORES)
    args = parser.parse_args()
    backends = args.backend or list(STORES)
    if len(set(backends)) != len(backends):
        raise ValueError("duplicate backend")
    if "parquet_arrow" in backends:
        # Exclude one-time library import from the storage write measurement.
        import pyarrow.parquet
    data = load_observations(args.inventory, args.source_dir)
    print(json.dumps(evaluate(data, args.output_dir, args.subject, backends), indent=2))


if __name__ == "__main__":
    main()
