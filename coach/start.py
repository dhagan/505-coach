"""T26: the gate start - when and where each boat crossed, how fast, and how it did against its neighbours."""
import json
from math import cos, isfinite, radians, sin
from pathlib import Path
from statistics import median

from .gate import SEC, digest, dot, norm, sub
from .race_inputs import run
from .tacks import fleet_shift, sailing, shift_at
from .turncost import supported

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "start-defaults.json"
SCHEMA = "start-1"
METHOD = "gate-neighbours-1"
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    good = lambda v: type(v) in (int, float) and isfinite(v) and v > 0
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "start-config-1":
        raise ValueError("invalid start configuration schema")
    if not isinstance(cfg["after_s"], list) or not cfg["after_s"] or not all(map(good, cfg["after_s"])):
        raise ValueError("times after the start must be positive numbers")
    if not isinstance(cfg["guard_track_name"], str) or not all(
            good(v) for k, v in cfg.items() if k not in ("schema_version", "guard_track_name", "after_s")):
        raise ValueError("start thresholds must be positive numbers")
    return cfg, digest(path or DEFAULTS)


def mean_speed(path, a, b):
    if not supported(path, a, b):
        return None
    knots = [a, *path.knots(a, b), b]
    return sum(norm(sub(path.at(y)[0], path.at(x)[0])) for x, y in zip(knots, knots[1:])) / ((b - a) / SEC)


def gain(me, other, began, until, ahead):
    """Metres `me` gained upwind on `other` between two times; None where GPS is missing."""
    if not (supported(me, began, until) and supported(other, began, until)):
        return None
    lead = lambda t: dot(sub(me.at(t)[0], other.at(t)[0]), ahead)
    return lead(until) - lead(began)


def beside_at(me, others, t, until, ahead):
    """Each boat that started beside `me`: how far upwind of us it is at `until`, and what it gained on us since.

    Kept only where both GPS tracks are supported from the later of the two starts to `until`.
    """
    out = []
    for sail, other, began in others:
        ours = gain(me, other, max(t, began), until, ahead)
        if ours is not None:
            out.append(dict(sail=sail, ahead_m=dot(sub(other.at(until)[0], me.at(until)[0]), ahead), gained_on_us_m=-ours))
    return out


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    ref, guard, opening = refs[1], marks[cfg["guard_track_name"]], event_graph["opening_proxy_utc_us"]
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    on_beat = {boat["sail"]: (parts, clear) for boat, _, parts, clear in work[1]}
    shift = fleet_shift([[p for p in parts if p[:2] in clear] for parts, clear in on_beat.values()], ref, tacks_cfg)
    moving, step = shift["status"] == "supported", tacks_cfg["shift_step_s"] * SEC

    def ahead(t):
        deg = ref["axis_deg"] + ((shift_at(shift, t, step) or 0.0) if moving else 0.0)
        return sin(radians(deg)), cos(radians(deg))

    first_tack = {}
    for m in maneuvers["maneuvers"]:
        if m.get("type") == "tack" and m["phases"] and m["leg"] == 1:
            t = m["phases"]["execution"]["start_us"]
            first_tack[m["sail"]] = min(t, first_tack.get(m["sail"], t))
    began, rows = {}, []
    for n in sorted((n for n in nodes.values() if n["type"] == "boat" and n["fixes"]), key=lambda n: n["sail"]):
        event = nodes[f"{n['id']}/event/0"]
        if event["utc_us"] is not None:
            began[n["sail"]] = event["utc_us"]
        rows.append(dict(sail=n["sail"], source_id=n["source_id"], status="unknown" if event["utc_us"] is None else "measured",
                         reason=(event.get("reason") or "no start time") if event["utc_us"] is None else None,
                         start_us=event["utc_us"], ordinals=event.get("boat_ordinals", [])))
    order = sorted(began.values())
    for r in rows:
        r.update(after_opening_s=None, order=None, boats_started=len(order), behind_gate_boat_m=None,
                 crossing_mps=None, crossing_share=None, first_tack_s=None, after=[])
        if r["status"] != "measured":
            continue
        sail, t = r["sail"], began[r["sail"]]
        me, half = boats[sail], round(cfg["speed_window_s"] * SEC / 2)
        r["after_opening_s"], r["order"] = (t - opening) / SEC, 1 + order.index(t)
        here, gate = me.at(t), guard.at(t)
        if here and gate:
            r["behind_gate_boat_m"] = norm(sub(here[0], gate[0]))
        r["crossing_mps"] = mean_speed(me, t - half, t + half)
        parts, clear = on_beat.get(sail, ([], set()))
        # The gate is crossed on one tack, so compare with the boat's own clear sailing on that tack.
        side = next((p[2] for p in parts if p[2] in ("port", "starboard")), None)
        free = [p for p in parts if p[2] == side and p[:2] in clear and p[0] >= t + cfg["settle_s"] * SEC]
        if free and r["crossing_mps"] is not None:
            r["crossing_share"] = r["crossing_mps"] / (sum(p[4] for p in free) / (sum(p[1] - p[0] for p in free) / SEC))
        if sail in first_tack:
            r["first_tack_s"] = (first_tack[sail] - t) / SEC
        near = [s for s, x in began.items() if s != sail and abs(x - t) <= cfg["neighbour_window_s"] * SEC]
        for wait in cfg["after_s"]:
            until = t + round(wait * SEC)
            # Without a wind direction for leg 1, nobody can be said to be ahead of anybody.
            found = [(s, g) for s in near if ref["axis_deg"] is not None
                     if (g := gain(me, boats[s], max(t, began[s]), until, ahead(until))) is not None]
            started = [s for s, x in began.items() if ref["axis_deg"] is not None and x <= until and s != sail and boats[s].at(until)]
            lead = (max(dot(sub(boats[s].at(until)[0], me.at(until)[0]), ahead(until)) for s in started)
                    if started and me.at(until) else None)
            enough = len(found) >= cfg["minimum_neighbours"]
            r["after"].append(dict(seconds=wait, neighbours=sorted(s for s, _ in found),
                                   gained_m=median(g for _, g in found) if enough else None,
                                   beaten=sum(g > 0 for _, g in found) if enough else None,
                                   behind_leader_m=None if lead is None else max(0.0, lead),
                                   started_beside=len(near),
                                   beside=beside_at(me, [(s, boats[s], began[s]) for s in sorted(near)], t, until, ahead(until))
                                   if ref["axis_deg"] is not None else []))
    typical = []
    for name in ("fleet", *COHORTS):
        names = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
        seen = [r for r in rows if r["status"] == "measured" and (names is None or r["sail"] in names)]
        middle = lambda xs: median(xs) if len(xs := [x for x in xs if x is not None]) >= cfg["minimum_group"] else None
        typical.append(dict(group=name, boats=sorted(r["sail"] for r in seen),
                            **{k: middle([r[k] for r in seen]) for k in (
                                "after_opening_s", "behind_gate_boat_m", "crossing_mps", "crossing_share", "first_tack_s")},
                            after=[dict(seconds=w, **{k: middle([r["after"][i][k] for r in seen])
                                                      for k in ("gained_m", "behind_leader_m")})
                                   for i, w in enumerate(cfg["after_s"])]))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Start times are when each boat crossed behind the gate boat's GPS track. They are not official.",
                    "The gate boat's GPS sits somewhere on the boat, so the distance behind it is not the gap to its stern.",
                    "Gains on neighbours are upwind on the estimated wind. A boat that has tacked is counted the same way.",
                    "The boat that led the gate open is not included."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                opening_us=opening, last_start_s=(order[-1] - opening) / SEC if order else None,
                typical=typical, starts=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
