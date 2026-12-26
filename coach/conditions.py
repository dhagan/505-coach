"""Wind station readings and tide model values that go with one race.

The stations are off the course and the tide is a model. Nothing here is wind or tide
measured on the course.
"""
import json
import math
from pathlib import Path
from statistics import median

from .environment import beat_tide, metres, race_day, side_wind_reason, utc_us
from .gate import SEC, digest
from .legs import full_course
from .maneuvers import wrap
from .windcheck import read_config as windcheck_config

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "conditions-defaults.json"
SCHEMA = "debrief-conditions-2"


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_bytes())) or cfg["schema_version"] != "conditions-config-1":
        raise ValueError("invalid conditions configuration schema")
    if not all(type(v) in (int, float) and math.isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("conditions limits must be positive numbers")
    if cfg["side_offset_share"] > 0.5:
        raise ValueError("conditions limit out of range")
    return cfg, digest(path or DEFAULTS)


def mean_direction(degrees):
    x, y = (sum(f(math.radians(d)) for d in degrees) for f in (math.sin, math.cos))
    return math.degrees(math.atan2(x, y)) % 360 if math.hypot(x, y) > 1e-9 else None


def race_times(start, places, graph, subject):
    """Our start (the gate opening when ours is not known) and our finish, in microseconds."""
    own = next((s["start_us"] for s in start.get("starts", []) if s["sail"] == subject), None)
    last = max((n["index"] for n in graph["nodes"] if n["type"] == "control_point"), default=None)
    finish = next((p["utc_us"] for p in places.get("mark_places", []) if p["sail"] == subject and p["control"] == last), None)
    return own or start.get("opening_us"), finish, "our start" if own else "the gate opening"


def mark_finder(raw, cfg):
    """A function giving the middle of a control point's marks at a time, or None when not seen near then."""
    course, controls = full_course(raw)
    samples = {m["name"]: (m["is_static"], m["samples"]) for m in course["marks"]}

    def where(control, t):
        found = []
        for name in controls[control]["marks"]:
            static, rows = samples[name]
            row = min(rows, key=lambda r: (abs(r[0] - t), r[0]), default=None)
            if row is None or not static and abs(row[0] - t) > cfg["maximum_mark_gap_s"] * SEC:
                return None
            found.append(row[1:3])
        return [sum(x) / len(found) for x in zip(*found)]
    return where


def course_beats(graph, tacks, where):
    """Each beat's ends, the fleet's usual time on it and the wind direction its tacking angles point to."""
    passed = {}
    for n in graph["nodes"]:
        if n["type"] == "boundary_event" and n["utc_us"] is not None and n["status"] != "isolated":
            passed.setdefault(n["control"], []).append(n["utc_us"])
    out = []
    for i, leg in enumerate(tacks["legs"]):
        n = leg["leg"]
        if leg["kind"] != "beat" or n - 1 not in passed or n not in passed:
            continue
        a, b = (round(median(passed[k])) for k in (n - 1, n))
        start, mark = where(n - 1, a), where(n, b)
        if a >= b or not start or not mark or not math.hypot(*metres(start, mark)):
            continue
        out.append(dict(leg=n, tacks_index=i, start_us=a, end_us=b, start=start, mark=mark,
                        length_m=math.hypot(*metres(start, mark)), fleet_from_deg=leg["axis_deg"]))
    return out


def between_beats(beats, minimum):
    """Did station and fleet turn alike from the first beat to the last? As in coach.windcheck, alike means
    the same way and at least half as far."""
    known = [b for b in beats if b["station_from_deg"] is not None]
    if len(known) < 2:
        return None
    fleet, station = (wrap(known[-1][k] - known[0][k]) for k in ("fleet_from_deg", "station_from_deg"))
    small, large = sorted((abs(fleet), abs(station)))
    return dict(legs=[known[0]["leg"], known[-1]["leg"]], fleet_turned_deg=fleet, station_turned_deg=station,
                verdict="too_small" if large < minimum else "agree" if fleet * station > 0 and small >= large / 2 else "disagree")


def build(folder, start_us, finish_us, station=None, *, beats=(), start_line=None, start_basis="our start", files=None, config=None):
    """Match stations and tide models to the race. Without `station`, the nearest one with a known position is used."""
    cfg, config_sha = read_config(config)
    slack = cfg["maximum_report_gap_s"] * SEC
    known = [t for t in (start_us, finish_us, *(b[k] for b in beats for k in ("start_us", "end_us"))) if t is not None]
    out = dict(schema_version=SCHEMA, station=None, begin=None, end=None, reason=None, start_basis=start_basis,
               stations=[], beats=[dict(b) for b in beats], between_beats=None, side_wind_reason=None, config=cfg,
               limitations=["The wind stations are off the course.", "The tide is from computer models, not measured."])
    if not known:
        return dict(out, reason="supported start and finish times missing")
    if files is None:
        files, _ = race_day(folder, min(known), max(known), slack)
    out["provenance"] = dict(config_sha256=config_sha, files_sha256={p.name: digest(p) for p, _ in files})
    origin = start_line or (beats[0]["start"] if beats else None)
    readings = {}
    for path, made in files:
        if made["kind"] != "measured_station_wind":
            continue
        rows = [dict(file=path.name, source=made["source"], row=r, time_us=utc_us(r["utc"])) for r in made["rows"]
                if r.get("null_reason") is None and r.get("speed_kn") is not None and r.get("direction_from_deg") is not None]

        def nearest(t):
            row = min(rows, key=lambda r: (abs(r["time_us"] - t), r["time_us"]), default=None) if t is not None else None
            return dict(row, age_s=(row["time_us"] - t) / SEC) if row and abs(row["time_us"] - t) <= slack else None
        at = None if made["latitude_deg"] is None else [made["latitude_deg"], made["longitude_deg"]]
        readings[made["station"]] = rows
        out["stations"].append(dict(station=made["station"], position=at, begin=nearest(start_us), end=nearest(finish_us),
                                    from_start_m=math.hypot(*metres(origin, at)) if origin and at else None))
    out["side_wind_reason"] = side_wind_reason({s["station"]: s["position"] for s in out["stations"]}, beats)
    models = [(p.name, m) for p, m in files if m["kind"] == "modeled_surface_current"]
    for b in out["beats"]:
        b["tide"] = beat_tide(models, b, cfg)
    placed = [s for s in out["stations"] if s["from_start_m"] is not None]
    chosen = next((s for s in out["stations"] if s["station"] == station), None) if station else min(
        placed, key=lambda s: (s["from_start_m"], s["station"]), default=None)
    if chosen is None:
        for b in out["beats"]:
            b["station_from_deg"], b["reports"] = None, 0
        return dict(out, reason=f"no reports from {station} during this race" if station else
                    "no wind station with a known position has reports during this race")
    for b in out["beats"]:
        seen = [r["row"]["direction_from_deg"] for r in readings[chosen["station"]] if b["start_us"] <= r["time_us"] <= b["end_us"]]
        b["station_from_deg"], b["reports"] = mean_direction(seen) if seen else None, len(seen)
    out["minimum_turn_deg"] = windcheck_config()[0]["minimum_change_deg"]
    out["between_beats"] = between_beats(out["beats"], out["minimum_turn_deg"])
    lost = [w for w, t in (("start", start_us), ("finish", finish_us)) if t is None]
    stale = [w for w, t, r in (("start", start_us, chosen["begin"]), ("finish", finish_us, chosen["end"])) if t is not None and r is None]
    reason = f"our {' and '.join(lost)} time is not known" if lost else (
        f"{chosen['station']} has no report within {cfg['maximum_report_gap_s']} s of the {' or the '.join(stale)}" if stale else
        "supported start and finish times missing" if start_us >= finish_us else None)
    return dict(out, station=chosen["station"], from_start_m=chosen["from_start_m"], begin=chosen["begin"], end=chosen["end"], reason=reason)
