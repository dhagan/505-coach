# T07 — Observation storage experiment (partial)

Private one-race measurement; no raw GPS observations, timestamps, coordinates, query parameters, or database files committed. This is **not** a complete event/analytics storage selection.

## Reproducible comparison

Same independently validated Race 1 normalized dataset for all representations: 91 track registrations (including three verified empty), 155,842 fixes, 155,754 chronological edges (210 gaps). Original source and manifest identity are recorded in [T06 evidence](race1-fleet.md). Build code verifies compressed and decompressed hashes and normalization counts again before writing.

- Nested compact JSON: per-boat readable hierarchy; loaded in process; scans fleet edges for common-clock window and gaps. Original source reference stored at boat level.
- Indexed relational SQLite: normalized tracks/fixes/edges; fix and edge primary keys plus indexed time, gap, and boat/time access; SQL joins reconstruct evidence.
- Parquet/PyArrow: normalized tables, ZSTD compression, 16,384-row groups sorted by sail/time or ordinal; projected columns and predicate filters, Python evidence join. PyArrow 25.0.1; **DuckDB was not installed**. This is not a measurement of DuckDB, Polars, or a full hybrid event system.
- Linux x86_64 workspace, CPython 3.12.16, SQLite 3.55.0, PyArrow 25.0.1, 9 visible logical CPUs; resource quotas unknown. Byte sizes include SQLite indexes, exclude ignored intermediate original data; JSON uses compact encoding (pretty indentation would be larger). Build times exclude source normalization and initial PyArrow import. Warm medians of five queries on existing handle; reopened medians of three open/query/close cycles with OS cache uncontrolled. No network or external data transfer. Fresh child process executes all four queries for Linux `/proc/self/status` peak RSS, including runtime and dependency imports. Initial `getrusage` measurement inherited the parent process high-water mark, was invalid, and was corrected; only the second run memory is reported. First run timings had the same broad relative pattern but varied; these are not production latency guarantees.
- Reversed backend order for the corrected repeat (Parquet → SQLite → JSON). All returned exactly equal logical records against the first backend for both runs, checked row by row, not only counts.

## Actual measured second run

[Machine-readable measured results](storage-observation-benchmark.json).

| Measure | Nested JSON | Indexed SQLite | Parquet/PyArrow |
|---|---:|---:|---:|
| Artifact size (decimal MB) | 45.931 | 36.467 | 6.828 |
| Build (s) | 3.868 | 1.424 | 1.071 |
| Query process peak RSS (MiB) | 186.68 | 17.75 | 185.89 |
| Warm lookup of source fix (ms) | 0.851 | 0.007 | 5.949 |
| Warm common-clock fleet window (ms) | 164.942 | 28.226 | 33.118 |
| Warm explicit gap lookup (ms) | 144.301 | 0.644 | 13.760 |
| Warm subject-edge lineage join (ms) | 2.836 | 0.268 | 15.331 |
| Reopened source fix (ms) | 1,703.567 | 0.165 | 6.289 |
| Reopened common-clock window (ms) | 943.423 | 25.047 | 29.427 |
| Reopened gaps (ms) | 1,011.059 | 0.954 | 11.471 |
| Reopened lineage join (ms) | 890.208 | 0.600 | 12.476 |

Q1 original ordinal lookup (1 fix; source hash preserved), Q2 fully supported chronological edges inside a common-clock 120-second window (3,413 rows), Q3 explicit unsupported edges (210 rows), Q4 subject supported-edge original endpoints and source hash in same window (40 rows). The time window is centered on a valid subject sample, **not** a reviewed sailing leg, matched course progress, race start or performance ranking. The evidence join retains source ordinals without joining through unsupported edges.

## Provisional implication

Indexed SQLite is a promising one-race interactive serving store: in this experiment it supports rapid exact source lookups, integrity/gap queries and evidence joins while using far less query-process memory. Parquet is promising for compact immutable columnar observation archives; it is roughly 15% of compact JSON size here. JSON is suitable for human-readable focused manifests/event evidence exports, not necessarily the entire fleet serving artifact. These results do not test Parquet with DuckDB and do not choose the final architecture; the measured SQLite and PyArrow implementations have different caching and join strategies. Keep logical IDs and versioned contracts authoritative, avoid divergent independent copies, and evaluate actual event/metric queries before adopting a hybrid. The architecture experiment remains provisional.

## Reproduce and verify

Install the optional pinned benchmark dependency (`python -m pip install -r requirements-benchmark.txt`); original tracks and inventory JSON must remain private in ignored directories. From repo root:

```sh
python -m coach.storage_benchmark .private/fleet_inventory.json .private/fleet \
  .private/storage-run-2 --subject 'USA 9252' \
  --backend parquet_arrow --backend indexed_sqlite --backend nested_json \
  > .private/storage_run2.json
python -m unittest discover -s tests -v
```

Use a fresh output directory each run. Database/Parquet/JSON and private query parameters contain normalized observations and must never be published. Only aggregate measurement JSON is committed.

Code checkpoint `54d02b6d289e12a8097b968397ef84836251b27b` on `prototype/race1-validation`: local **20 tests in 1.040s, OK**; [GitHub Actions 51488036097](https://github.com/dhagan/505-coach/actions/runs/51488036097) installed pinned PyArrow 25.0.1 and ran both synthetic storage parity fixtures, **20 tests in 0.159s, OK**. Real observation benchmark locally returned exact parity twice. T07 is partial: reviewed event/leg/maneuver/wind and loss-evidence query performance, DuckDB/Parquet and full hybrid comparison remain pending. T05 review/merge, T06 cohort-size choice, T01 specification remain open. Do not merge to main or publish.
