"""The owner's Hayling v1.1 target curves: fitted, one per tack, upwind and downwind.

Each boat in each race gives its 90th-percentile speed at every angle it sailed. A boat's
own level is taken out before angles are compared, so who sailed an angle cannot bend the
curve. One smooth curve is fitted through what is left: never slower bearing away upwind,
never faster going deeper downwind. Upwind the target angle is the lead boats' average,
because the speed curve is too flat to place it. Downwind it is the curve's best VMG.
"""
from bisect import bisect_left, bisect_right
from collections import defaultdict
from math import ceil, cos, fsum, radians, tan, pi

KINDS = ("upwind", "downwind")
SIDES = ("starboard", "port")


def quantile(pairs, q):
    """Weighted quantile of (value, weight) pairs, always one of the values."""
    pairs = sorted(p for p in pairs if p[1] > 0)
    if not pairs:
        return None
    wanted, total = fsum(w for _, w in pairs) * q, 0.0
    for value, weight in pairs:
        total += weight
        if total >= wanted - 1e-12:
            return value
    return pairs[-1][0]


def windows(cfg):
    """(centre, half width): every degree 40 to 60, every second downwind, every fifth elsewhere."""
    (lo, hi), zones, out = cfg["angle_range_deg"], cfg["angle_zones"], []
    c = lo
    while c <= hi:
        zone = next((z for z in zones if z[0] <= c <= z[1]), None)
        out.append((c, zone[3] if zone else cfg["coarse_half_width_deg"]))
        after = c + (zone[2] if zone and c + zone[2] <= zone[1] else cfg["coarse_step_deg"])
        c = next((z[0] for z in zones if c < z[0] < after), after)
    return out


def unit_speeds(steps, cfg):
    """{(centre, unit): (speed, seconds)} for steps (angle, speed, seconds, unit) on one tack."""
    ordered = sorted(steps, key=lambda s: s[0])
    keys, out = [s[0] for s in ordered], {}
    for centre, half in windows(cfg):
        by = defaultdict(list)
        for angle, speed, seconds, unit in ordered[bisect_left(keys, centre - half):bisect_right(keys, centre + half)]:
            by[unit].append((speed, seconds * max(0.0, 1 - abs(angle - centre) / (half + 0.5))))
        for unit, pairs in by.items():
            weight = fsum(w for _, w in pairs)
            if len(pairs) >= cfg["minimum_steps"] and weight >= cfg["minimum_seconds"]:
                out[centre, unit] = quantile(pairs, cfg["quantile"]), weight
    return out


def shape(cells):
    """Speed by angle with each unit's own level taken out: ({angle: speed}, {unit: level})."""
    units = defaultdict(list)
    for angle, by in cells.items():
        for unit, (v, w) in by.items():
            units[unit].append((angle, v, w))
    level = {u: fsum(v * w for _, v, w in rows) / fsum(w for *_, w in rows) for u, rows in units.items()}
    change = {}
    for _ in range(200):
        change = {a: fsum(w * (v - level[u]) for u, (v, w) in by.items()) / fsum(w for _, w in by.values())
                  for a, by in cells.items()}
        new = {u: fsum(w * (v - change[a]) for a, v, w in rows) / fsum(w for *_, w in rows) for u, rows in units.items()}
        moved = max(abs(new[u] - level[u]) for u in level)
        level = new
        if moved < 1e-6:
            break
    base = fsum(level.values()) / len(level)
    return {a: v + base for a, v in change.items()}, level


def least_squares(rows, ys, ws):
    n = len(rows[0])
    m = [[fsum(w * r[i] * r[j] for r, w in zip(rows, ws)) for j in range(n)] +
         [fsum(w * r[i] * y for r, y, w in zip(rows, ys, ws))] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            return None
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(n):
            if r != col:
                f = m[r][col] / m[col][col]
                m[r] = [x - f * y for x, y in zip(m[r], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]


class Curve:
    """speed(angle) between the first and last angle sailed."""
    def __init__(self, points, upwind):
        self.lo, self.hi = min(p[0] for p in points), max(p[0] for p in points)
        ys, ws = [p[1] for p in points], [p[2] for p in points]
        mid, edge = (self.lo + self.hi) / 2, self.hi if upwind else self.lo
        c = least_squares([(1.0, a - mid, (a - mid) ** 2) for a, *_ in points], ys, ws)
        if c and c[2] < 0:                       # a bend the right way that peaks inside the data is not physical
            top = mid - c[1] / (2 * c[2])
            c = c if (top >= self.hi if upwind else top <= self.lo) else None
        elif c and c[2] > 0:
            c = None
        if c:
            self.model, self.terms = "quadratic", (mid, *c)
            return
        c = least_squares([(1.0, (a - edge) ** 2) for a, *_ in points], ys, ws)
        if c and c[1] <= 0:
            self.model, self.terms = "quadratic, flat at its " + ("wide" if upwind else "narrow") + " end", (edge, c[0], 0.0, c[1])
            return
        c = least_squares([(1.0, a - mid) for a, *_ in points], ys, ws)
        self.model, self.terms = "straight line", (mid, c[0], c[1], 0.0)

    def __call__(self, angle):
        x0, a, b, c = self.terms
        return a + b * (angle - x0) + c * (angle - x0) ** 2


def fit(points, upwind):
    return Curve(points, upwind) if len(points) >= 3 and max(p[0] for p in points) - min(p[0] for p in points) >= 4 else None


def best_vmg(curve, upwind):
    if not curve:
        return None
    sign, n = 1 if upwind else -1, int(round((curve.hi - curve.lo) / 0.1))
    grid = [curve.lo + i * (curve.hi - curve.lo) / n for i in range(n + 1)]
    angle, value = max(((a, sign * curve(a) * cos(radians(a))) for a in grid), key=lambda p: p[1])
    return dict(abs_angle_deg=int(round(angle)), exact_abs_angle_deg=round(angle, 1), speed_kn=curve(angle), vmg_kn=value,
                at_edge=angle - curve.lo < 0.5 or curve.hi - angle < 0.5, search_deg=[curve.lo, curve.hi])


def lead_angle(stretches):
    """Lead boats' average upwind angle from (unit, mean angle, seconds) of each long steady stretch."""
    total = fsum(s for *_, s in stretches)
    return dict(abs_angle_deg=fsum(a * s for _, a, s in stretches) / total, stretches=len(stretches)) if stretches else None


def solve(speeds, stretches, cfg):
    """One tack of one wind band: {kind: dict(curve, target, points)}. Units are race and boat."""
    centres = defaultdict(dict)
    for (centre, unit), v in speeds.items():
        centres[centre][unit] = v
    out = {}
    for kind in KINDS:
        lo, hi = cfg[f"{kind}_fit_deg"]
        zone = {a: by for a, by in sorted(centres.items()) if lo <= a <= hi and len(by) >= cfg["minimum_boats"]}
        placed, level = shape(zone) if zone else ({}, {})
        curve = fit([(a, placed[a], len(zone[a])) for a in zone], kind == "upwind")
        target = best_vmg(curve, kind == "upwind")
        if target:
            target["source"] = "tangent"
        lead = lead_angle(stretches) if kind == "upwind" else None
        if lead and curve and curve.lo <= lead["abs_angle_deg"] <= curve.hi:
            a = lead["abs_angle_deg"]
            target = dict(abs_angle_deg=int(round(a)), exact_abs_angle_deg=round(a, 1), speed_kn=curve(a), source="lead-boat average",
                          vmg_kn=curve(a) * cos(radians(a)), lead_stretches=lead["stretches"], at_edge=False, curve_best=target)
        points = {}
        if curve:
            step = 1 if kind == "upwind" else 2
            points = {a: curve(a) for a in sorted(set(zone) | set(range(ceil(curve.lo), int(curve.hi) + 1, step)))}
        out[kind] = dict(curve=curve, target=target, points=points, observed=placed, units=sorted(level))
    return out


def read(points, angle, gap=5.0):
    """The curve at an angle, never beyond the data or across a hole."""
    if angle in points:
        return points[angle]
    below, above = [a for a in points if a < angle], [a for a in points if a > angle]
    if not below or not above or min(above) - max(below) > gap:
        return None
    lo, hi = max(below), min(above)
    return points[lo] + (points[hi] - points[lo]) * (angle - lo) / (hi - lo)


def slope(points, target, search):
    """(measured, needed) knots a degree over the searched range: whether footing pays enough to place the angle."""
    inside = [(a, v) for a, v in points.items() if search[0] <= a <= search[1]]
    if len(inside) < 3 or not target:
        return None
    ma, mv = fsum(a for a, _ in inside) / len(inside), fsum(v for _, v in inside) / len(inside)
    return (fsum((a - ma) * (v - mv) for a, v in inside) / fsum((a - ma) ** 2 for a, _ in inside),
            target["speed_kn"] * tan(radians(target["abs_angle_deg"])) * pi / 180)
