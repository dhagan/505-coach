"""T11c: did nearby wind stations turn the same way as the wind estimated from the fleet?

Stations are away from the course and local wind differs, so this can cast doubt or lend
support. It never corrects the fleet's estimate.
"""
import argparse
from datetime import datetime
import json
from math import isfinite
from pathlib import Path

from .gate import SEC, digest
from .legs import write_private
from .tacks import SCHEMA as TACKS_SCHEMA

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "windcheck-defaults.json"
SCHEMA = "windcheck-1"
METHOD = "station-trend-1"


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "windcheck-config-1":
        raise ValueError("invalid wind-check configuration schema")
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("wind-check thresholds must be positive numbers")
    if cfg["agreeing_share"] > 1 or cfg["minimum_reports"] < 3:
        raise ValueError("wind-check threshold out of range")
    return cfg, digest(path or DEFAULTS)


def turned(points):
    """Degrees the wind turned over `points` of (seconds, value), along the best straight line. Plus is to the right."""
    mt, my = (sum(x) / len(points) for x in zip(*points))
    slope = sum((t - mt) * (y - my) for t, y in points) / sum((t - mt) ** 2 for t, _ in points)
    return slope * (points[-1][0] - points[0][0])


def unwrapped(directions):
    out = []
    for d in directions:
        out.append(d if not out else out[-1] + (d - out[-1] + 180) % 360 - 180)
    return out


def analyse(tacks, stations, cfg):
    """`stations` maps a name to its wind reports."""
    if tacks["schema_version"] != TACKS_SCHEMA:
        raise ValueError("unexpected tacks schema")
    legs = []
    for leg in tacks["legs"]:
        if leg["kind"] != "beat" or leg["shift"]["status"] != "supported":
            continue
        points = [(p["utc_us"] / SEC, p["axis_offset_deg"]) for p in leg["shift"]["points"]]
        fleet, seen = turned(points), []
        for name, rows in sorted(stations.items()):
            found = [(t, r["direction_from_deg"]) for r in rows if r["null_reason"] is None
                     and points[0][0] <= (t := datetime.fromisoformat(r["utc"]).timestamp()) <= points[-1][0]]
            found.sort()
            if len(found) >= cfg["minimum_reports"]:
                seen.append(dict(station=name, reports=len(found),
                                 turned_deg=turned(list(zip([t for t, _ in found], unwrapped([d for _, d in found]))))))
        same = [s["station"] for s in seen if s["turned_deg"] * fleet > 0 and abs(s["turned_deg"]) >= abs(fleet) / 2]
        verdict = ("too_small" if abs(fleet) < cfg["minimum_change_deg"] else
                   "unknown" if len(seen) < cfg["minimum_stations"] else
                   "backed" if len(same) >= cfg["agreeing_share"] * len(seen) else "not_backed")
        legs.append(dict(leg=leg["leg"], start_us=leg["shift"]["points"][0]["utc_us"], end_us=leg["shift"]["points"][-1]["utc_us"],
                         fleet_turned_deg=fleet, stations=seen, same_way=same, verdict=verdict))
    return dict(schema_version=SCHEMA, method=METHOD, race=tacks["race"], review_status="unreviewed", config=cfg, legs=legs,
                limitations=["The wind stations are away from the race course. Wind there can turn differently from wind on the course."])


def check(tacks, files, config=None):
    """Compare against race-day wind files, each (path, contents). None when no station has reports."""
    cfg, config_sha = read_config(config)
    stations, used = {}, {}
    for path, made in files:
        if made.get("station"):
            stations.setdefault(made["station"], []).extend(made["rows"])
            used[Path(path).name] = digest(path)
    if not stations:
        return None
    return dict(analyse(tacks, stations, cfg), provenance=dict(config_sha256=config_sha, station_files_sha256=used))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("tacks", "environment", "output"):
        p.add_argument(name)
    p.add_argument("--config")
    a = p.parse_args()
    cfg, config_sha = read_config(a.config)
    tacks, stations, used = json.loads(Path(a.tacks).read_text(encoding="utf-8")), {}, {}
    for f in sorted(Path(a.environment).glob("*.normalized.json")):
        made = json.loads(f.read_text(encoding="utf-8"))
        if made.get("station"):
            stations.setdefault(made["station"], []).extend(made["rows"])
            used[f.name] = digest(f)
    result = analyse(tacks, stations, cfg)
    result["provenance"] = dict(tacks_sha256=digest(a.tacks), config_sha256=config_sha, station_files_sha256=used)
    write_private(a.output, result)


if __name__ == "__main__":
    main()
