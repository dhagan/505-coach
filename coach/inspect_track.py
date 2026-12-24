"""Inspect timestamped GPS data locally. Use --summary-only to omit raw samples."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from math import isfinite
from statistics import median

from .kml import read_kml
from .ingest import normalize


def timestamp_diagnostics(rows):
    groups = Counter()
    positions = defaultdict(set)
    invalid_timestamps = reversals = 0
    previous = None
    for row in rows:
        try:
            t = datetime.fromisoformat(row["utc"].replace("Z", "+00:00"))
            if t.tzinfo is None:
                raise ValueError("timezone required")
            t = t.astimezone(timezone.utc)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            invalid_timestamps += 1
            previous = None
            continue
        reversals += int(previous is not None and t < previous)
        previous = t
        groups[t] += 1
        try:
            lat, lon = float(row["lat_deg"]), float(row["lon_deg"])
            if isfinite(lat) and isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
                positions[t].add((lat, lon))
        except (ValueError, TypeError, KeyError, OverflowError):
            pass
    return dict(
        invalid_timestamps=invalid_timestamps,
        source_timestamp_reversals=reversals,
        duplicate_timestamp_groups=sum(n > 1 for n in groups.values()),
        extra_duplicate_timestamp_rows=sum(n - 1 for n in groups.values()),
        conflicting_coordinate_groups=sum(len(coords) > 1 for coords in positions.values()),
    )


def inspect(path, *, summary_only=False):
    source = read_kml(path)
    rows = source.pop("rows")
    fixes, edges, rejected = normalize(rows, source["file_sha256"])
    speeds = [e["speed_mps"] for e in edges if e["speed_mps"] is not None]
    intervals = [e["seconds"] for e in edges]
    result = dict(
        schema_version="inspection-1",
        source=source,
        accepted=len(fixes),
        rejected_count=len(rejected),
        edges=len(edges),
        gaps=sum(e["gap"] for e in edges),
        gap_reasons=dict(Counter(e["gap_reason"] for e in edges if e["gap"])),
        supported_edges=len(speeds),
        supported_reverse_ordinal_edges=sum(
            not e["gap"] and e["to_ordinal"] < e["from_ordinal"] for e in edges
        ),
        timestamp_diagnostics=timestamp_diagnostics(rows),
        min_interval_seconds=min(intervals, default=None),
        median_interval_seconds=median(intervals) if intervals else None,
        max_interval_seconds=max(intervals, default=None),
        median_ground_speed_mps=median(speeds) if speeds else None,
        max_ground_speed_mps=max(speeds, default=None),
    )
    if not summary_only:
        result.update(
            rejected=rejected,
            first_utc=fixes[0]["utc"].isoformat() if fixes else None,
            last_utc=fixes[-1]["utc"].isoformat() if fixes else None,
            sample_fixes=fixes[:3],
            sample_edges=edges[:3],
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--summary-only", action="store_true",
                        help="Omit per-record coordinates, timestamps, and rejections; still private metadata.")
    args = parser.parse_args()
    print(json.dumps(inspect(args.path, summary_only=args.summary_only), indent=2, default=str))
