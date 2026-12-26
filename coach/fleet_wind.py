"""Wind direction from how the whole fleet sails upwind: halfway between its two tacks.

In each two-minute window the fleet's upwind track steps are sorted onto port and
starboard, first with the wind station's direction and then once more with the wind that
gave. The wind is halfway between the two middle courses. A window with too few steps or
boats on either tack uses the station's direction plus the race's middle difference
between fleet and station. The station only sorts boats onto a tack, so a station that
reads left or right of the course does not move the answer.

Give it steps over the ground, as GPS records them; that is what the debrief uses. Only the
separate tide-corrected target card gives it steps with the tide taken off (coach.tide).
The method is the owner's Hayling v1.1 fleet wind, kept as it was.

    wind = FleetWind(steps, reports, signal_us)
    direction, basis = wind.at(utc_us)     # (degrees from, "fleet" or "station+offset"), or (None, None)

A step is a dict with sail, start_us, end_us, course_deg, speed_kn. A station report is a
dict with utc_us, direction_from_deg.
"""
from bisect import bisect_right
import json
from pathlib import Path
from statistics import median

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "fleet-wind-defaults.json"
CFG = json.loads(DEFAULTS.read_text())


def relative(course, wind_from):
    """Course minus the wind's direction, -180 to 180. Port tack is positive."""
    return (course - wind_from + 180) % 360 - 180


def tack_of(course, wind_from, cfg=CFG):
    angle = relative(course, wind_from)
    if not cfg["side_clearance_deg"] <= abs(angle) <= cfg["maximum_upwind_deg"]:
        return None
    return "port" if angle > 0 else "starboard"


def bisect_tacks(courses, wind_from, cfg=CFG):
    """Wind and tacking angle from (sail, course) pairs, sorted onto a tack by `wind_from`."""
    angles, boats = dict(port=[], starboard=[]), dict(port=set(), starboard=set())
    for sail, course in courses:
        tack = tack_of(course, wind_from, cfg)
        if tack:
            angles[tack].append(relative(course, wind_from))
            boats[tack].add(sail)
    out = dict(steps={t: len(a) for t, a in angles.items()}, boats={t: len(b) for t, b in boats.items()})
    thin = [t for t in angles if len(angles[t]) < cfg["minimum_steps_per_tack"] or len(boats[t]) < cfg["minimum_boats_per_tack"]]
    if thin:
        return dict(out, wind_from_deg=None, tacking_angle_deg=None, reason="too few steps or boats on " + " and ".join(thin))
    port, starboard = median(angles["port"]), median(angles["starboard"])
    return dict(out, wind_from_deg=(wind_from + (port + starboard) / 2) % 360, tacking_angle_deg=port - starboard, reason=None)


class Station:
    """The latest report at or before a time, if it is recent enough."""
    def __init__(self, reports, maximum_age_s):
        self.reports = sorted((r for r in reports if r.get("direction_from_deg") is not None), key=lambda r: r["utc_us"])
        self.times, self.age = [r["utc_us"] for r in self.reports], maximum_age_s * 1_000_000

    def at(self, t):
        i = bisect_right(self.times, t) - 1
        return self.reports[i]["direction_from_deg"] if i >= 0 and t - self.times[i] <= self.age else None


class FleetWind:
    def __init__(self, steps, reports, signal_us, cfg=CFG):
        self.cfg, self.station = cfg, Station(reports, cfg["maximum_station_age_s"])
        self.windows = self._windows(steps, signal_us)
        self.known = [w for w in self.windows if w["wind_from_deg"] is not None]
        offsets = sorted(w["offset_deg"] for w in self.known)
        self.offset_deg = offsets[len(offsets) // 2] if offsets else 0.0
        self.starts = [w["start_us"] for w in self.known]

    def _windows(self, steps, signal_us):
        sailed = sorted((s for s in steps if s["speed_kn"] >= self.cfg["minimum_speed_kn"]), key=lambda s: s["start_us"])
        if not sailed:
            return []
        starts, end = [s["start_us"] for s in sailed], max(s["end_us"] for s in sailed)
        out, t, size = [], signal_us, self.cfg["window_s"] * 1_000_000
        while t < end:
            u = t + size
            inside = [(s["sail"], s["course_deg"]) for s in sailed[bisect_right(starts, t - 1):bisect_right(starts, u)]
                      if s["end_us"] <= u]
            reference = self.station.at(t + size // 2)
            row = dict(start_us=t, end_us=u, station_from_deg=reference, wind_from_deg=None, tacking_angle_deg=None,
                       offset_deg=None, reason="no recent station report to sort boats onto a tack")
            if reference is not None:
                wind = reference
                for _ in range(self.cfg["passes"]):
                    found = bisect_tacks(inside, wind, self.cfg)
                    if found["wind_from_deg"] is None:
                        break
                    wind = found["wind_from_deg"]
                row.update(found)
                if found["wind_from_deg"] is not None:
                    row["offset_deg"] = relative(found["wind_from_deg"], reference)
            out.append(row)
            t = u
        return out

    def at(self, t, station_from=None):
        """Direction the wind is from, and what it rests on. Pass station_from to use a report already chosen."""
        i = bisect_right(self.starts, t) - 1
        if i >= 0 and t < self.known[i]["end_us"]:
            return self.known[i]["wind_from_deg"], "fleet"
        station_from = self.station.at(t) if station_from is None else station_from
        return (None, None) if station_from is None else ((station_from + self.offset_deg) % 360, "station+offset")

    def summary(self):
        turns = sorted(w["tacking_angle_deg"] for w in self.known)
        return dict(windows=len(self.windows), windows_with_fleet_wind=len(self.known), offset_deg=self.offset_deg,
                    tacking_angle_deg=turns[len(turns) // 2] if turns else None)
