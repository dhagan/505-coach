"""T34: the last few hundred metres of each beat - which side, how long, and places gained or lost."""
from bisect import bisect_left
from collections import defaultdict
import json
from math import atan2, cos, degrees, radians
from pathlib import Path
from statistics import median

from .gate import SEC, digest, norm, sub
from .legs import sailed
from .maneuvers import wrap
from .race_inputs import run
from .tacks import fleet_shift, sailing, shift_at

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "topcone-defaults.json"
SCHEMA = "topcone-1"
METHOD = "circle-to-mark-1"
COHORTS = ("race", "overall")
SIDES = ("left", "middle", "right")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "topcone-config-1":
        raise ValueError("invalid top-of-cone configuration schema")
    d, positive = cfg["distances_m"], lambda v: type(v) in (int, float) and 0 < v < 1e6
    if not isinstance(d, list) or not d or not all(map(positive, d)) or sorted(set(d)) != d:
        raise ValueError("distances must be increasing positive numbers")
    if not all(positive(cfg[k]) for k in ("middle_deg", "minimum_support", "minimum_group")) or cfg["minimum_support"] > 1:
        raise ValueError("top-of-cone threshold out of range")
    return cfg, digest(path or DEFAULTS)


def entry(path, mark, start, end, radius):
    """Last time before `end` that the boat came inside `radius`, or None if GPS does not show it."""
    times = [start, *path.knots(start, end), end]
    apart = [norm(sub(p[0], m[0])) if (p := path.at(t)) and (m := mark.at(t)) else None for t in times]
    for i in range(len(times) - 1, 0, -1):
        a, b = apart[i - 1], apart[i]
        if a is None or b is None or b > radius:
            return None
        if a > radius:
            return round(times[i - 1] + (times[i] - times[i - 1]) * (a - radius) / (a - b))
    return None


def side_of_course(offset, middle):
    """Looking upwind from below the mark; `offset` is degrees clockwise from the upwind line."""
    return "middle" if abs(offset) < middle else "right" if offset > 0 else "left"


def needed(radius, offset, half):
    """Shortest route left on the fleet's two courses, `half` degrees either side of the wind."""
    return radius if abs(offset) >= half else radius * cos(radians(offset)) / cos(radians(half))


def approach(path, mark, start, end, radius, wind, half, tacks, cfg):
    out = dict(radius_m=radius, status="unknown", reason=None, entry_us=None, side=None, off_middle_deg=None,
               seconds=None, metres=None, needed_m=None, extra_m=None, tacks=None,
               supported_fraction=None)
    t = entry(path, mark, start, end, radius)
    if t is None:
        return dict(out, reason="GPS does not show the boat coming inside this distance and staying there")
    here, there = path.at(t), mark.at(t)
    if here is None or there is None:
        return dict(out, reason="GPS is missing where the boat came inside this distance")
    metres, support = sailed(path, t, end)
    if support < cfg["minimum_support"]:
        return dict(out, reason="GPS is missing during the approach")
    upwind = wind(t)
    # From the mark, a boat straight downwind lies at upwind + 180. Clockwise from there is the left side.
    offset = -wrap(degrees(atan2(*sub(here[0], there[0]))) - upwind - 180)
    left = needed(radius, offset, half)
    return dict(out, status="measured", entry_us=t, side=side_of_course(offset, cfg["middle_deg"]),
                off_middle_deg=offset, seconds=(end - t) / SEC, metres=metres,
                needed_m=left, extra_m=metres - left, supported_fraction=support, tacks=sum(t <= x < end for x in tacks))


def places(rows):
    """Order at the circle and at the mark, among the same boats."""
    at = [sorted(r[k] for r in rows) for k in ("entry_us", "mark_us")]
    for r in rows:
        r["place_at_entry"], r["place_at_mark"] = (1 + bisect_left(x, r[k]) for x, k in zip(at, ("entry_us", "mark_us")))
        r["places_gained"] = r["place_at_entry"] - r["place_at_mark"]
        r["boats_ranked"] = len(rows)


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    tacked = defaultdict(list)
    for m in maneuvers["maneuvers"]:
        if m.get("type") == "tack" and m["phases"]:
            tacked[m["sail"], m["leg"]].append(m["phases"]["execution"]["start_us"])
    legs, rows, typical = [], [], []
    for leg in sorted(refs):
        if refs[leg]["turn_label"] != "tack" or len(controls[leg]["marks"]) != 1:
            continue
        mark, axis = controls[leg]["marks"][0], refs[leg]["axis_deg"]
        shift = fleet_shift([[p for p in parts if p[:2] in clear] for _, _, parts, clear in work[leg]],
                            refs[leg], tacks_cfg)
        half = abs(wrap(refs[leg]["modes_deg"][1] - refs[leg]["modes_deg"][0])) / 2
        moving, step = shift["status"] == "supported", tacks_cfg["shift_step_s"] * SEC
        wind = lambda t: axis + ((shift_at(shift, t, step) or 0.0) if moving else 0.0)
        legs.append(dict(leg=leg, mark=mark, axis_deg=axis, moving_wind=moving))
        for radius in cfg["distances_m"]:
            found = []
            for boat, node, parts, _ in work[leg]:
                sail = boat["sail"]
                start, end = (nodes[f"{boat['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg))
                found.append(dict(sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"], mark_us=end,
                                  place_at_entry=None, place_at_mark=None, places_gained=None, boats_ranked=None,
                                  **approach(boats[sail], marks[mark], start, end, radius, wind, half,
                                             tacked[sail, leg], cfg)))
            places([r for r in found if r["status"] == "measured"])
            rows += found
            for name in ("fleet", *COHORTS):
                names = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
                for side in (None, *SIDES):
                    seen = [r for r in found if r["status"] == "measured" and (names is None or r["sail"] in names)
                            and side in (None, r["side"])]
                    enough = len(seen) >= cfg["minimum_group"]
                    typical.append(dict(leg=leg, radius_m=radius, group=name, side=side,
                                        boats=sorted(r["sail"] for r in seen),
                                        **{k: median(r[k] for r in seen) if enough else None
                                           for k in ("seconds", "metres", "needed_m", "extra_m", "tacks", "places_gained")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Left and right are judged looking upwind, from the wind estimated from the fleet's courses.",
                    "Places are the order boats reached the circle and then the mark. A boat about to tack for the mark "
                    "and one laying it can reach the circle together and still not be level.",
                    "Boats came through at different times, so the wind was not the same for all of them."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                legs=legs, typical=typical, approaches=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
