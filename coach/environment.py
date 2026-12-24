"""Independent environmental input normalization; no interpolation or current correction."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import math
import os
from pathlib import Path

SCHEMA_VERSION = "environment-observations-1"
KNOT_MPS = 1852 / 3600


def source_identity(raw, *, repo, commit, path, expected_blob):
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != expected_blob:
        raise ValueError("environmental source Git blob mismatch")
    return {"repo": repo, "commit": commit, "path": path, "git_blob_sha1": blob,
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def number(value, low, high):
    try:
        if isinstance(value, bool):
            return None
        n = float(value)
        return n if math.isfinite(n) and low <= n <= high else None
    except (ValueError, TypeError):
        return None


def utc(value):
    if not isinstance(value, str):
        raise ValueError("missing timestamp")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise ValueError("current timestamp is not explicitly UTC")
    return dt


def stamp(dt):
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def vector(speed_kn, direction_deg, *, direction_from):
    if speed_kn is None or direction_deg is None:
        return None, None
    angle = math.radians(direction_deg % 360)
    sign = -1 if direction_from else 1
    return sign * speed_kn * KNOT_MPS * math.sin(angle), sign * speed_kn * KNOT_MPS * math.cos(angle)


def position(lat, lon):
    a, b = number(lat, -90, 90), number(lon, -180, 180)
    if a is None or b is None:
        raise ValueError("invalid environmental position")
    return a, b


def model_current(raw, *, source):
    """Import a saved, source-linked model grid (knots and true direction TO)."""
    identity = source_identity(raw, **source)
    data = json.loads(raw)
    if data.get("schema", {}).get("name") != "tidal-current":
        raise ValueError("not a tidal-current source")
    units = data.get("units", {})
    if units.get("speed") not in ("kn (converted from m/s)", "kn (converted from km/h)") or units.get("direction") != "degrees true, direction the water flows to":
        raise ValueError("unsupported current units or direction convention")
    metadata = data["source"]
    interval = metadata.get("interval_minutes")
    if type(interval) is not int or interval <= 0:
        raise ValueError("invalid declared model cadence")
    if not metadata.get("provider") or not metadata.get("model"):
        raise ValueError("missing model provenance")
    rows, positions, seen = [], set(), set()
    for ci, cell in enumerate(data["cells"]):
        lat, lon = position(cell["latitude"], cell["longitude"])
        if (lat, lon) in positions:
            raise ValueError("duplicate grid cell")
        positions.add((lat, lon))
        last = None
        for si, sample in enumerate(cell["samples"]):
            dt = utc(sample["time_utc"])
            if last is not None and dt <= last:
                raise ValueError("nonmonotonic current timestamps")
            if dt.second or dt.microsecond or (dt.hour * 60 + dt.minute) % interval:
                raise ValueError("sample outside declared model cadence")
            last = dt
            key = lat, lon, dt
            if key in seen:
                raise ValueError("duplicate current sample")
            seen.add(key)
            speed = number(sample.get("speed_kn"), 0, math.inf)
            direction = number(sample.get("direction_to_deg"), 0, 360)
            east, north = vector(speed, direction, direction_from=False)
            rows.append({"cell_ordinal": ci, "sample_ordinal": si, "utc": stamp(dt),
                         "latitude_deg": lat, "longitude_deg": lon,
                         "speed_kn": speed, "direction_to_deg": direction % 360 if direction is not None else None,
                         "east_mps": east, "north_mps": north,
                         "null_reason": None if east is not None else "missing_or_invalid_model_vector"})
    return {"schema_version": SCHEMA_VERSION, "kind": "modeled_surface_current",
            "source": identity, "source_metadata": metadata, "original_units": units,
            "uncertainty": "model_prediction_not_measured_current",
            "sampling": "original_grid_and_times_only_no_interpolation", "rows": rows}


def station_wind(raw, *, source, station, date_local, offset_minutes, station_position=None):
    """Normalize time-stamped station observations; preserve incomplete reports and provenance."""
    identity = source_identity(raw, **source)
    if type(offset_minutes) is not int or not -720 <= offset_minutes <= 840:
        raise ValueError("explicit source UTC offset required")
    offset = timezone(timedelta(minutes=offset_minutes))
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not {"DATE", "TIME", "WSPD", "WD", "GST"} <= set(reader.fieldnames or []):
        raise ValueError("missing station columns")
    if station_position is not None:
        lat, lon = position(station_position["latitude_deg"], station_position["longitude_deg"])
        if not station_position.get("source_url"):
            raise ValueError("station position requires provenance")
    else:
        lat = lon = None
    rows, seen = [], set()
    for ordinal, row in enumerate(reader, 2):
        local = datetime.strptime(row["DATE"] + " " + row["TIME"], "%d/%m/%Y %H:%M")
        if local.date().isoformat() != date_local:
            raise ValueError("station report date mismatch")
        t = stamp(local.replace(tzinfo=offset))
        if t in seen:
            raise ValueError("duplicate station timestamp")
        seen.add(t)
        speed = number(row.get("WSPD"), 0, math.inf)
        direction = number(row.get("WD"), 0, 360)
        gust = number(row.get("GST"), 0, math.inf)
        east, north = vector(speed, direction, direction_from=True)
        rows.append({"row_number": ordinal, "utc": t, "speed_kn": speed,
                     "direction_from_deg": direction % 360 if direction is not None else None,
                     "gust_kn": gust, "east_mps": east, "north_mps": north,
                     "null_reason": None if east is not None else "missing_or_invalid_station_vector"})
    rows.sort(key=lambda r: r["utc"])
    return {"schema_version": SCHEMA_VERSION, "kind": "measured_station_wind",
            "source": identity, "station": station, "latitude_deg": lat, "longitude_deg": lon,
            "station_position": station_position, "position_null_reason": None if station_position else "station_position_unverified",
            "source_offset_minutes": offset_minutes, "original_units": {"speed": "kn", "direction": "true degrees FROM"},
            "uncertainty": "station_measurement_not_on_course_wind",
            "sampling": "original_station_report_times_only_no_interpolation", "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("current", "wind"))
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--source", required=True, help="JSON with repo, commit, path, expected_blob")
    parser.add_argument("--station")
    parser.add_argument("--date-local")
    parser.add_argument("--offset-minutes", type=int)
    parser.add_argument("--station-position", help="JSON position with source_url")
    a = parser.parse_args()
    raw = Path(a.input).read_bytes()
    source = json.loads(a.source)
    if a.kind == "current":
        artifact = model_current(raw, source=source)
    else:
        if not a.station or not a.date_local or a.offset_minutes is None:
            parser.error("wind requires --station, --date-local and --offset-minutes")
        artifact = station_wind(raw, source=source, station=a.station, date_local=a.date_local,
                                offset_minutes=a.offset_minutes,
                                station_position=json.loads(a.station_position) if a.station_position else None)
    out = Path(a.output).resolve()
    if "docs" in out.parts:
        raise ValueError("private output required")
    with os.fdopen(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        json.dump(artifact, f, allow_nan=False, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
