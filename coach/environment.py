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


def race_day(folder, start_us, end_us, slack_us):
    """The wind and tide files with readings during the race. Returns (files, what was left out).

    Files are chosen by the times inside them, never by their names. Each is (path, contents).
    """
    found, left_out, stations = [], [], set()
    for path in sorted(Path(folder).glob("*.json")):
        try:
            made = json.loads(path.read_text(encoding="utf-8"))
            if made.get("schema_version") != SCHEMA_VERSION:
                raise ValueError
            during = any(start_us - slack_us <= utc_us(r["utc"]) <= end_us + slack_us for r in made["rows"])
            station = made.get("station")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            left_out.append(f"{path.name} is not a wind or tide file made by coach.environment_batch")
            continue
        if not during:
            continue
        if station and station in stations:
            left_out.append(f"{path.name} is a second {station} file for the same race")
            continue
        stations.add(station)
        found.append((path, made))
    return found, left_out


def utc_us(value):
    return round(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1e6)


def metres(origin, point):
    """East and north of `origin`, both (latitude, longitude). Good to a few metres over a race course."""
    return ((point[1] - origin[1]) * 111195 * math.cos(math.radians(origin[0])), (point[0] - origin[0]) * 111195)


def side_wind_reason(stations, beats):
    """Why wind on the two sides of the course cannot be compared, or None when both sides were measured.

    `stations` maps a name to its (latitude, longitude) or None. A side counts as measured only by
    an instrument alongside the beat and no further out than half its length.
    """
    if not beats:
        return "The position of the beats is not known."
    located, sides = {}, set()
    for name, at in stations.items():
        if at is None:
            continue
        for beat in beats:
            east, north = metres(beat["start"], at)
            length = beat["length_m"]
            up = tuple(x / length for x in metres(beat["start"], beat["mark"]))
            along, right = east * up[0] + north * up[1], east * up[1] - north * up[0]
            off = math.hypot(along - length / 2, right)
            located[name] = min(off, located.get(name, math.inf))
            if 0 <= along <= length and abs(right) <= length / 2 and right:
                sides.add((beat["leg"], "right" if right > 0 else "left"))
    if any({(b["leg"], "left"), (b["leg"], "right")} <= sides for b in beats):
        return None
    need = "This needs wind measured on both sides of the course at the same time."
    if not located:
        return need + " No wind station with a known position covered this race."
    near = min(located, key=lambda n: (located[n], n))
    return f"{need} The nearest station, {near}, is one point {located[near] / 1000:.1f} km from the middle of the beat."


def grid(made):
    """A tide model's cells, each with its vectors by time, and the diagonal of one grid square."""
    cells = {}
    for i, r in enumerate(made["rows"]):
        if r["null_reason"] is None:
            cells.setdefault((r["latitude_deg"], r["longitude_deg"]), []).append((utc_us(r["utc"]), r["east_mps"], r["north_mps"], i))
    lats, lons = (sorted({c[k] for c in cells}) for k in (0, 1))
    if len(lats) < 2 or len(lons) < 2:
        return cells, None
    step = lambda xs: min(b - a for a, b in zip(xs, xs[1:]))
    return cells, math.hypot(*metres((lats[0], lons[0]), (lats[0] + step(lats), lons[0] + step(lons))))


def tide_at(cells, diagonal, interval_us, point, start_us, end_us, reach):
    """Mean model vector in the nearest cell over a time span, or None when the model does not cover it."""
    if not cells or diagonal is None:
        return None
    cell = min(cells, key=lambda c: (math.hypot(*metres(point, c)), c))
    away = math.hypot(*metres(point, cell))
    used = [v for v in cells[cell] if start_us - interval_us / 2 <= v[0] <= end_us + interval_us / 2]
    # Without a sample near both ends, part of the beat would be guessed.
    if away > reach * diagonal or not used or used[0][0] > start_us + interval_us / 2 or used[-1][0] < end_us - interval_us / 2 or any(
            b[0] - a[0] > interval_us for a, b in zip(used, used[1:])):
        return None
    return dict(cell=list(cell), away_m=away, samples=[v[3] for v in used],
                east_kn=sum(v[1] for v in used) / len(used) / KNOT_MPS, north_kn=sum(v[2] for v in used) / len(used) / KNOT_MPS)


def beat_tide(models, beat, cfg):
    """What each tide model says over one beat, and whether it favoured a side.

    `up_kn` is the tide straight upwind: plus helps a boat sailing the beat. A side is called only
    when its gain is bigger than the models' own disagreement in the middle of the course.
    """
    up = tuple(f(math.radians(beat["fleet_from_deg"])) for f in (math.sin, math.cos))
    line = tuple(x / beat["length_m"] for x in metres(beat["start"], beat["mark"]))
    lat, lon = ((beat["start"][k] + beat["mark"][k]) / 2 for k in (0, 1))
    out, off = [], cfg["side_offset_share"] * beat["length_m"]
    for name, made in models:
        cells, diagonal = grid(made)
        interval = made["source_metadata"]["interval_minutes"] * 60 * 10 ** 6
        places = {}
        for side, right in (("left", -off), ("middle", 0), ("right", off)):
            point = (lat - line[0] * right / 111195, lon + line[1] * right / (111195 * math.cos(math.radians(lat))))
            v = tide_at(cells, diagonal, interval, point, beat["start_us"], beat["end_us"], cfg["grid_reach_diagonals"])
            if v is None:
                break
            places[side] = dict(v, speed_kn=math.hypot(v["east_kn"], v["north_kn"]),
                                to_deg=math.degrees(math.atan2(v["east_kn"], v["north_kn"])) % 360,
                                up_kn=v["east_kn"] * up[0] + v["north_kn"] * up[1])
        if len(places) == 3:
            out.append(dict(file=name, model=made["source_metadata"]["model"], grid_diagonal_m=diagonal, **places,
                            right_gain_kn=places["right"]["up_kn"] - places["left"]["up_kn"]))
    if not out:
        return dict(status="unknown", side=None, reason="no tide model covers this beat's place and time", models=[])
    out.sort(key=lambda m: (m["grid_diagonal_m"], m["file"]))
    best, others = out[0], out[1:]
    gain, limit = best["right_gain_kn"], cfg["side_gap_kn"]
    apart = max((abs(m["middle"]["up_kn"] - best["middle"]["up_kn"]) for m in others), default=None)
    if best["left"]["cell"] == best["right"]["cell"]:
        side, reason = None, "the model has one value for both sides"
    elif abs(gain) < limit:
        side, reason = None, "much the same on both sides"
    elif apart is None:
        side, reason = None, "only one model covers it, so the difference between the sides cannot be checked"
    elif abs(gain) <= apart:
        side, reason = None, "the models differ from each other by more than the sides do"
    elif any(m["right_gain_kn"] * gain < 0 and abs(m["right_gain_kn"]) >= limit for m in others):
        side, reason = None, "the models favour opposite sides"
    else:
        side, reason = "right" if gain > 0 else "left", None
    return dict(status="modelled", side=side, reason=reason, models_apart_kn=apart, models=out)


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
