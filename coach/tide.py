"""Take a modeled tide off GPS track steps, giving course and speed through the water.

Ground speed is water speed plus tide, so the tide's east and north parts are subtracted.
The tide is read linearly in time between model times, and between places by weighting
each model cell by one over distance squared, as in the owner's Hayling v1.1 targets.
Never read before the first or after the last model time. A model, not a measurement;
leeway is not removed.
"""
from bisect import bisect_right
from datetime import datetime
from math import atan2, cos, degrees, hypot, radians, sin

EARTH_M = 6371000.0
SNAP_M = 50.0


def stamp(text):
    return round(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp() * 1e6)


def parts(speed, to_deg):
    a = radians(to_deg)
    return speed * sin(a), speed * cos(a)


def through_water(course_deg, speed_kn, east, north):
    e, n = parts(speed_kn, course_deg)
    return degrees(atan2(e - east, n - north)) % 360, hypot(e - east, n - north)


class Tide:
    """One tide model file made by coach.environment_batch."""
    def __init__(self, document, name=None):
        cells = {}
        for r in document["rows"]:
            if r.get("null_reason") is None:
                cells.setdefault((r["latitude_deg"], r["longitude_deg"]), {})[stamp(r["utc"])] = parts(
                    r["speed_kn"], r["direction_to_deg"] % 360)
        self.name, self.source = name, document.get("source_metadata", {})
        self.times = sorted(set.intersection(*(set(c) for c in cells.values()))) if cells else []
        self.cells = [(lat, lon, [series[t] for t in self.times]) for (lat, lon), series in cells.items()]
        self.when, self.now = None, None

    def covers(self, a, b):
        return bool(self.times) and self.times[0] <= a and b <= self.times[-1]

    def at(self, t, lat, lon):
        """(east, north) in knots, or None outside the model's times."""
        if not self.times or not self.times[0] <= t <= self.times[-1]:
            return None
        if t != self.when:                      # steps of many boats share a time
            i = min(bisect_right(self.times, t) - 1, len(self.times) - 2) if len(self.times) > 1 else 0
            f = (t - self.times[i]) / (self.times[i + 1] - self.times[i]) if len(self.times) > 1 else 0
            j = i + (len(self.times) > 1)
            self.now = [(la, lo, v[i][0] + f * (v[j][0] - v[i][0]), v[i][1] + f * (v[j][1] - v[i][1])) for la, lo, v in self.cells]
            self.when = t
        total = east = north = 0.0
        per_degree = EARTH_M * radians(1)
        for la, lo, e, n in self.now:
            d2 = (((lon - lo) * cos(radians((la + lat) / 2))) ** 2 + (lat - la) ** 2) * per_degree * per_degree
            if d2 <= SNAP_M * SNAP_M:
                return e, n
            total, east, north = total + 1 / d2, east + e / d2, north + n / d2
        return east / total, north / total


def newest(files, a, b):
    """The most recently fetched model that covers the whole race, from (path, document) pairs."""
    found = [(d.get("source_metadata", {}).get("fetched_at_utc") or "", p.name, d) for p, d in files if d.get("kind") == "modeled_surface_current"]
    for _, name, d in sorted(found, key=lambda f: f[:2], reverse=True):
        tide = Tide(d, name)
        if tide.covers(a, b):
            return tide
    return None
