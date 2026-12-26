"""S6: the owner's Hayling v1.1 targets, and our own sailing beside them.

Speed over the ground against the fleet's own wind (coach.fleet_wind). Wind strength is a
named shore station. The headline is the race's top 15 finishers' 90th-percentile speed on one
fitted curve per tack (coach.polar_curve).

One switch, `tide`, takes a modeled tide off every track first. It is off for the debrief
(targets.json) and on only for the separate printable card (targets-water.json). A race with
no tide file then stays over the ground and says so. The two are never mixed: an event uses
only races on one basis.

Run: python -m coach.targets ENVIRONMENT EVENT.json RACE_FOLDER... --tracks FOLDER...
     (one tracks folder for each race folder, in the same order; --tide for the card's version)
"""
import argparse
from bisect import bisect_right
from collections import defaultdict
import hashlib
import json
from math import atan2, cos, degrees, fsum, radians, sin
from pathlib import Path
import re
from statistics import mean, median

from . import fleet_wind, polar_curve
from .polar_curve import KINDS, SIDES
from .results import write_private
from .storage_benchmark import load_observations
from .straightline import mean_and_error
from .tide import newest, stamp, through_water

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "targets-defaults.json"
CFG = json.loads(DEFAULTS.read_text())
SCHEMA = "empirical-targets-4"
METHOD = "hayling-v1.1-top15-p90-fleet-wind"
KNOT = 1.94384449
BL = 5.05
GROUPS = ("race", "overall")
BASIS = dict(water="through the water, tide model removed", ground="over the ground, tide included")
NAME = {False: "targets.json", True: "targets-water.json"}
WORDS = dict(upwind=("pinch", "foot"), downwind=("hotter", "deeper"))
TURN = dict(upwind="tack", downwind="gybe")
KIND = dict(beat="upwind", run="downwind")
FILES = ("straightline", "cohorts", "legs", "maneuvers", "tacks", "fleet_inventory")
NEEDED = ("cohorts", "legs", "maneuvers", "tacks", "fleet_inventory")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---- track steps --------------------------------------------------------------------

def course(a, b):
    p, q, d = radians(a["lat_deg"]), radians(b["lat_deg"]), radians(b["lon_deg"] - a["lon_deg"])
    return degrees(atan2(sin(d) * cos(q), cos(p) * sin(q) - sin(p) * cos(q) * cos(d))) % 360


def track_steps(observations):
    """Every supported step between two neighbouring GPS points, over the ground."""
    fixes = {(f["sail"], f["ordinal"]): f for f in observations["fixes"]}
    source = {t["sail"]: t["source_id"] for t in observations["tracks"]}
    out = []
    for e in observations["edges"]:
        if e["gap"] or not e["metres"] or e["metres"] <= 1e-6:
            continue
        a, b = fixes[e["sail"], e["from_ordinal"]], fixes[e["sail"], e["to_ordinal"]]
        out.append(dict(sail=e["sail"], source_id=source[e["sail"]], ordinals=[e["from_ordinal"], e["to_ordinal"]],
                        start_us=e["start_us"], end_us=e["end_us"], seconds=e["seconds"], course_deg=course(a, b),
                        speed_kn=e["speed_mps"] * KNOT, at=((a["lat_deg"] + b["lat_deg"]) / 2, (a["lon_deg"] + b["lon_deg"]) / 2)))
    return out


def on_water(steps, tide):
    out = []
    for s in steps:
        flow = tide.at((s["start_us"] + s["end_us"]) // 2, *s["at"])
        if flow is not None:
            to, speed = through_water(s["course_deg"], s["speed_kn"], *flow)
            out.append(dict(s, course_deg=to, speed_kn=speed))
    return out


def step_report(reports, times, s, cfg):
    """The latest station report, if one report holds for the whole step."""
    i = bisect_right(times, s["start_us"]) - 1
    if i < 0 or i + 1 >= len(reports) or s["end_us"] > times[i + 1] or s["end_us"] - times[i] > cfg["maximum_station_age_s"] * 1e6:
        return None
    return reports[i]


def legs_of(graph, maneuvers, tacks):
    """{sail: [(leg, kind, start, end, turns)]}. Leg 1 starts at the signal; Mark 1 to 1A is one rounding, not a leg."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    kinds, busy, out = {r["leg"]: KIND.get(r["kind"]) for r in tacks["legs"]}, defaultdict(list), defaultdict(list)
    for m in maneuvers["maneuvers"]:
        busy[m["sail"]].append((m["start_us"], m["end_us"]))
    for boat in (n for n in graph["nodes"] if n["type"] == "boat"):
        n = 1
        while (leg := nodes.get(f"{boat['id']}/leg/{n}")):
            a, b = (nodes.get(f"{boat['id']}/event/{k}", {}).get("utc_us") for k in (n - 1, n))
            a = graph["signal_utc_us"] if n == 1 else a
            names = [x.strip().lower() for x in leg["name"].split("->")]
            if a is not None and b is not None and a < b and names != ["mark 1", "mark 1a"]:
                out[boat["sail"]].append((n, kinds.get(n), a, b, sorted(t for t in busy[boat["sail"]] if t[0] < b and t[1] > a)))
            n += 1
    return out


def sailing(steps, legs, cfg):
    """Steps clear of every turn, each with its leg and the stretch between two turns it belongs to.

    `opening` marks leg 1 before the first turn, when boats are still getting up to speed.
    """
    mine, out = defaultdict(list), []
    for s in steps:
        mine[s["sail"]].append(s)
    for sail, rows in mine.items():
        rows.sort(key=lambda s: s["start_us"])
        for leg, kind, a, b, turns in legs.get(sail, ()):
            for s in rows:
                if s["start_us"] < a or s["end_us"] > b or s["seconds"] > cfg["maximum_step_s"]:
                    continue
                if any(x < s["end_us"] and s["start_us"] < y for x, y in turns):
                    continue
                n = sum(y <= s["start_us"] for _, y in turns)
                out.append(dict(s, leg=leg, kind=kind, stretch=n, opening=leg == 1 and n == 0))
    return out


def place(steps, wind, reports, cfg):
    """Add wind strength, wind direction and the angle to it. Starboard tack is positive."""
    times, out = [r["utc_us"] for r in reports], []
    for s in steps:
        r = step_report(reports, times, s, cfg)
        if r is None:
            continue
        direction, basis = wind.at((s["start_us"] + s["end_us"]) // 2, r["direction_from_deg"])
        if basis:
            out.append(dict(s, wind_kn=r["speed_kn"], report=r, wind_from_deg=direction, wind_basis=basis,
                            twa_deg=-fleet_wind.relative(s["course_deg"], direction)))
    return out


def band_of(wind_kn, cfg):
    half = cfg["wind_band_half_width_kn"]
    return next((c for c in cfg["wind_bands_kn"] if c - half <= wind_kn < c + half), None)


# ---- who ----------------------------------------------------------------------------

def finish(member):
    return member.get("race_rank") if member.get("race_rank") is not None else member.get("gps_finish")


def groups_of(cohorts, cfg):
    """{sail: groups}. The top finishers, us included when we are among them, make the headline target."""
    subject, out = cohorts.get("subject", "USA 9252"), defaultdict(list)
    for m in cohorts["race"]:
        if finish(m) is not None and finish(m) <= cfg["leaders"] and m.get("tracker_sail"):
            out[m["tracker_sail"]].append("finishers")
    for g in GROUPS:
        for m in cohorts[g]:
            if m.get("tracker_sail") and m["tracker_sail"] != subject:
                out[m["tracker_sail"]].append(g)
    out[subject].append("own")
    return dict(out)


def membership(cohorts, group):
    """Where a group's membership came from. GPS order is kept, and says so."""
    members = cohorts.get(group, [])
    if members and all(m.get(f"{group}_rank") is not None for m in members):
        source, provisional = "published results", False
    elif group == "race" and members and any(m.get("gps_finish") is not None for m in members):
        source, provisional = "GPS finish order, no published result", True
    else:
        source, provisional = "membership not established", True
    return dict(source=source, provisional=provisional, members=len(members))


# ---- samples ------------------------------------------------------------------------

def samples_of(steps, race, who, cfg):
    """Unbroken pieces of one boat's sailing in one wind reading, with every step's angle, speed and seconds.

    These rows hold all that the targets are made from, so a target can be made again from them.
    """
    out, last = [], None
    for s in steps:
        if s["opening"] or s["sail"] not in who:
            continue
        key = s["sail"], s["leg"], s["stretch"], s["report"]["utc_us"], s["wind_from_deg"]
        if last is None or key != last[0] or s["ordinals"][0] != last[1]:
            out.append(dict(race=race, sail=s["sail"], source_id=s["source_id"], groups=who[s["sail"]], leg=s["leg"],
                            stretch=s["stretch"], start_us=s["start_us"], end_us=s["end_us"], ordinals=list(s["ordinals"]),
                            wind_kn=s["wind_kn"], wind_band_kn=band_of(s["wind_kn"], cfg), wind_from_deg=round(s["wind_from_deg"], 3),
                            wind_basis=s["wind_basis"], station=dict(file=s["report"]["file"], row=s["report"]["row"]),
                            twa_deg=[], speed_kn=[], seconds=[]))
        row = out[-1]
        row["end_us"], row["ordinals"][1] = s["end_us"], s["ordinals"][1]
        row["twa_deg"].append(round(s["twa_deg"], 2))
        row["speed_kn"].append(round(s["speed_kn"], 3))
        row["seconds"].append(int(s["seconds"]) if s["seconds"] == int(s["seconds"]) else s["seconds"])
        last = key, s["ordinals"][1]
    return out


def unpack(samples, group, cfg):
    """{(band, side): (steps, long upwind stretches, sample indexes)}; a step is (angle, speed, seconds, unit)."""
    limit = cfg["coarse_half_width_deg"]
    lo, hi = cfg["angle_range_deg"][0] - limit, cfg["angle_range_deg"][1] + limit
    out = defaultdict(lambda: ([], defaultdict(list), defaultdict(set)))
    for i, r in enumerate(samples):
        if group not in r["groups"] or r["wind_band_kn"] is None:
            continue
        unit = r["race"], r["sail"]
        for angle, speed, seconds in zip(r["twa_deg"], r["speed_kn"], r["seconds"]):
            if lo <= abs(angle) <= hi:
                steps, stretches, used = out[r["wind_band_kn"], "starboard" if angle > 0 else "port"]
                steps.append((abs(angle), speed, seconds, unit))
                stretches[unit, r["leg"], r["stretch"]].append((abs(angle), seconds))
                for kind in KINDS:
                    if cfg[f"{kind}_fit_deg"][0] - limit <= abs(angle) <= cfg[f"{kind}_fit_deg"][1] + limit:
                        used[kind].add(i)
    return out


def long_stretches(stretches, cfg):
    out = []
    for (unit, *_), rows in stretches.items():
        seconds = fsum(s for _, s in rows)
        angle = fsum(a * s for a, s in rows) / seconds if seconds else None
        if seconds >= cfg["lead_minimum_stretch_s"] and cfg["lead_angle_deg"][0] <= angle <= cfg["lead_angle_deg"][1]:
            out.append((unit, angle, seconds))
    return out


# ---- the card's numbers -------------------------------------------------------------

def vmg(angle, speed):
    return abs(speed * cos(radians(angle)))


def side_target(solved, kind, cfg):
    """One tack's target, what 1 to 3 degrees either side does, and which way pays."""
    t, points = solved["target"], solved["points"]
    if not t:
        return None
    angle = t["abs_angle_deg"]
    speed = polar_curve.read(points, angle)
    speed = t["speed_kn"] if speed is None else speed
    base, search = vmg(angle, speed), cfg["upwind_search_deg"] if t["source"] != "tangent" else t["search_deg"]
    trades = []
    for d in (-3, -2, -1, 1, 2, 3):
        v = polar_curve.read(points, angle + d)
        if v is not None:
            trades.append(dict(offset_deg=d, change=WORDS[kind][d > 0], abs_angle_deg=angle + d, speed_kn=v, vmg_kn=vmg(angle + d, v),
                               speed_change_kn=v - speed, vmg_change_kn=vmg(angle + d, v) - base,
                               outside_search=not search[0] <= angle + d <= search[1]))
    best = max((x for x in trades if not x["outside_search"]), key=lambda x: x["vmg_change_kn"], default=None)
    if best is None or best["vmg_change_kn"] < cfg["pays_minimum_vmg_kn"]:
        pays = dict(change="hold", abs_angle_deg=angle, vmg_kn=base, vmg_change_kn=0.0)
    else:
        pays = {k: best[k] for k in ("change", "abs_angle_deg", "vmg_kn", "vmg_change_kn")}
    beyond = max((x for x in trades if x["outside_search"]), key=lambda x: x["vmg_change_kn"], default=None)
    if beyond and beyond["vmg_change_kn"] >= cfg["pays_minimum_vmg_kn"] and beyond["vmg_change_kn"] > pays["vmg_change_kn"]:
        pays["beyond_search"] = {k: beyond[k] for k in ("change", "abs_angle_deg", "vmg_kn")}
    return dict(abs_angle_deg=angle, speed_kn=speed, vmg_kn=base, source=t["source"], search_deg=list(search),
                lead_boat_abs_angle_deg=t["exact_abs_angle_deg"] if t["source"] != "tangent" else None,
                curve_best_deg=(t.get("curve_best") or t)["exact_abs_angle_deg"], at_edge=(t.get("curve_best") or t)["at_edge"],
                trade_offs=trades, pays=pays)


def both_tacks(sides, kind):
    found = [t for t in sides.values() if t]
    if not found:
        return None
    out = {k: mean(t[k] for t in found) for k in ("abs_angle_deg", "speed_kn", "vmg_kn")}
    total = sum(t["abs_angle_deg"] for t in found) if len(found) == 2 else None
    out.update(lead_boat_angle=any(t["source"] != "tangent" for t in found), sides=len(found),
               turn_angle_deg=total if kind == "upwind" or total is None else 360 - total)
    for word, d in zip(WORDS[kind], (-2, 2)):
        rows = [x for t in found for x in t["trade_offs"] if x["offset_deg"] == d and not x["outside_search"]]
        out[word] = dict(speed_change_kn=mean(x["speed_change_kn"] for x in rows), vmg_change_kn=mean(x["vmg_change_kn"] for x in rows),
                         sides=len(rows)) if rows else None
    return out


def caveats(solved, races, basis, pooled, cfg):
    out = []
    if pooled and len(races) < cfg["minimum_event_races"]:
        out.append(dict(code="few_races", text=f"provisional, {len(races)} race{'s' * (len(races) != 1)} only (" + ", ".join(short(r) for r in races) + ")"))
    points = {s: {a: v for k in KINDS for a, v in solved[s][k]["points"].items()} for s in SIDES if s in solved}
    gaps = sorted(abs(v - points["port"][a]) for a, v in points.get("starboard", {}).items() if a in points.get("port", {}))
    if gaps and gaps[len(gaps) // 2] > cfg["side_gap_kn"]:
        middle, top = gaps[len(gaps) // 2], gaps[-1]
        out.append(dict(code="side_gap", median_kn=middle, max_kn=top, text=f"port/starboard gap {middle:.1f}–{top:.1f} kn " + (
            "after the tide was removed" if basis == "water" else "= tide")))
    flat = {}
    for s in solved:
        found = polar_curve.slope(solved[s]["upwind"]["points"], solved[s]["upwind"]["target"], cfg["upwind_search_deg"])
        if found and found[0] < found[1]:
            flat[s] = dict(measured_kn_per_deg=found[0], needed_kn_per_deg=found[1])
    if flat:
        out.append(dict(code="flat_curve", sides=flat, text="upwind speed curve too flat to place the angle"))
    return out


def short(race):
    found = re.search(r"race-(\d+)$", race)
    return f"R{found[1]}" if found else race


def card(samples, group, basis, cfg=CFG, pooled=False, test=False):
    """Every wind band with a target. `pooled` marks an event; `test` adds the held-out errors."""
    split, rows = unpack(samples, group, cfg), []
    for band in cfg["wind_bands_kn"]:
        solved, prepared, used = {}, {}, {}
        for side in SIDES:
            if (band, side) in split:
                steps, stretches, used[side] = split[band, side]
                prepared[side] = polar_curve.unit_speeds(steps, cfg), long_stretches(stretches, cfg)
                solved[side] = polar_curve.solve(*prepared[side], cfg)
        if not any(solved[s][k]["target"] for s in solved for k in KINDS):
            continue
        steps = [x for s in SIDES if (band, s) in split for x in split[band, s][0]]
        races = sorted({x[3][0] for x in steps}, key=race_order)
        minutes = fsum(x[2] for x in steps) / 60
        notes = caveats(solved, races, basis, pooled, cfg)
        row = dict(wind_band_kn=band, wind_range_kn=[band - cfg["wind_band_half_width_kn"], band + cfg["wind_band_half_width_kn"]],
                   boats=len({x[3] for x in steps}), boat_names=len({x[3][1] for x in steps}), steps=len(steps), minutes=minutes, races=races,
                   provisional=any(c["code"] == "few_races" for c in notes), caveats=notes,
                   sample_indexes=sorted(set().union(*(v for u in used.values() for v in u.values()))))
        for kind in KINDS:
            sides = {s: side_target(solved[s][kind], kind, cfg) if s in solved else None for s in SIDES}
            for s, t in sides.items():
                if t:
                    t.update(curve=[[a, v] for a, v in solved[s][kind]["points"].items()], model=solved[s][kind]["curve"].model,
                             observed=[[a, v] for a, v in solved[s][kind]["observed"].items()], boat_races=len(solved[s][kind]["units"]),
                             sample_indexes=sorted(used[s][kind]))
                    if test:
                        t["held_out"] = {name: held_out(*prepared[s], kind, name, cfg) for name in ("race", "boat")}
            row[kind] = dict(sides=sides, both=both_tacks(sides, kind))
        rows.append(row)
    return rows


def race_order(name):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", name)]


def held_out(speeds, stretches, kind, name, cfg):
    """Make the target again without one race, or one boat, and see how far it misses the speeds left out."""
    part, units = (0 if name == "race" else 1), sorted({u for _, u in speeds} | {u for u, *_ in stretches})
    lo, hi = cfg[f"{kind}_fit_deg"]
    errors, usual, change, still, angles, folds = [], [], [], [], [], 0
    for left in sorted({u[part] for u in units}):
        train = {k: v for k, v in speeds.items() if k[1][part] != left}
        solved = polar_curve.solve(train, [x for x in stretches if x[0][part] != left], cfg)[kind]
        curve = solved["curve"]
        if not curve:
            continue
        inside = [v for (a, _), v in train.items() if lo <= a <= hi]
        level = fsum(v * w for v, w in inside) / fsum(w for _, w in inside)
        mine = defaultdict(list)
        for (a, unit), (v, _) in sorted(speeds.items()):
            if unit[part] == left and curve.lo <= a <= curve.hi:
                mine[unit].append((v, curve(a)))
        for rows in mine.values():
            errors.append(mean(abs(p - v) for v, p in rows))
            usual.append(mean(abs(level - v) for v, _ in rows))
            if len(rows) > 1:
                v0, p0 = mean(v for v, _ in rows), mean(p for _, p in rows)
                change.append(mean(abs((v - v0) - (p - p0)) for v, p in rows))
                still.append(mean(abs(v - v0) for v, _ in rows))
        lead = polar_curve.lead_angle([x for x in stretches if x[0][part] == left]) if kind == "upwind" else None
        if lead and solved["target"]:
            angles.append(abs(lead["abs_angle_deg"] - solved["target"]["exact_abs_angle_deg"]))
        folds += bool(mine)
    out = dict(folds=folds, boat_races=len(errors), speed_error_kn=mean(errors) if errors else None,
               usual_speed_error_kn=mean(usual) if usual else None, change_error_kn=mean(change) if change else None,
               no_change_error_kn=mean(still) if still else None, angle_error_deg=mean(angles) if angles else None)
    out["angle_helps"] = folds > 1 and bool(change) and out["change_error_kn"] <= out["no_change_error_kn"] * (1 - cfg["minimum_angle_skill"])
    return out


# ---- our boat -----------------------------------------------------------------------

def minutes_of(steps, cfg):
    """Each boat's clear sailing cut at fixed minutes, one row for each tack. Never across a gap."""
    found, run, last = defaultdict(list), 0, None
    for s in steps:
        if last and (s["sail"], s["leg"], s["stretch"]) == last[:3] and s["ordinals"][0] != last[3]:
            run += 1
        last = s["sail"], s["leg"], s["stretch"], s["ordinals"][1]
        if s["kind"]:
            side = "starboard" if s["twa_deg"] > 0 else "port"
            found[s["sail"], s["leg"], s["stretch"], run, side, (s["start_us"] + s["end_us"]) // 2 // (cfg["block_s"] * 10 ** 6)].append(s)
    out = []
    for (sail, leg, stretch, _, side, slot), rows in sorted(found.items()):
        seconds = fsum(r["seconds"] for r in rows)
        if seconds < cfg["block_minimum_s"]:
            continue
        kind = rows[0]["kind"]
        along = fsum(r["speed_kn"] * r["seconds"] * cos(radians(r["twa_deg"])) for r in rows) / seconds
        across = fsum(r["speed_kn"] * r["seconds"] * sin(radians(r["twa_deg"])) for r in rows) / seconds
        angle = abs(degrees(atan2(across, along)))
        out.append(dict(sail=sail, source_id=rows[0]["source_id"], leg=leg, kind=kind, side=side, tack=stretch, slot=slot,
                        start_us=rows[0]["start_us"], end_us=rows[-1]["end_us"], ordinals=[rows[0]["ordinals"][0], rows[-1]["ordinals"][1]],
                        seconds=seconds, speed_kn=fsum(r["speed_kn"] * r["seconds"] for r in rows) / seconds, angle_deg=angle,
                        vmg_kn=along if kind == "upwind" else -along, wind_band_kn=band_of(rows[0]["wind_kn"], cfg)))
    return out


def matches(minutes, cohorts, race, group, cfg=CFG):
    """Our clear minutes against leaders on the same leg and tack in the same minute, on one basis.

    Each of our minutes counts once. A gain is VMG over our own supported seconds, so gaps
    and turns are never counted. The wind is the same for both, so a wrong direction mostly cancels.
    """
    subject = cohorts.get("subject", "USA 9252")
    names = {m["tracker_sail"] for m in cohorts[group] if m.get("tracker_sail")} - {subject}
    peers, out, last = defaultdict(lambda: defaultdict(list)), [], None
    for b in minutes:
        if b["sail"] in names:
            peers[b["leg"], b["side"], b["slot"]][b["sail"]].append(b)
    mine = sorted((b for b in minutes if b["sail"] == subject), key=lambda b: b["start_us"])
    for b in mine:
        if last is not None and b["start_us"] < last:
            continue
        last, rivals = b["end_us"], peers.get((b["leg"], b["side"], b["slot"]), {})
        if len(rivals) < cfg["minimum_peers"]:
            continue

        def usual(key):
            return median(fsum(x["seconds"] * x[key] for x in v) / fsum(x["seconds"] for x in v) for v in rivals.values())
        lo, hi = cfg[f"{b['kind']}_sailing_deg"]
        gain = b["vmg_kn"] - usual("vmg_kn")
        out.append(dict({k: b[k] for k in ("sail", "source_id", "start_us", "end_us", "ordinals", "leg", "kind", "side", "tack", "slot",
                                           "seconds", "wind_band_kn", "vmg_kn", "speed_kn", "angle_deg")}, race=race, steady=lo <= b["angle_deg"] <= hi,
                        leaders=[{k: x[k] for k in ("sail", "source_id", "start_us", "end_us", "ordinals")}
                                 for v in rivals.values() for x in v],
                        speed_delta_kn=b["speed_kn"] - usual("speed_kn"), angle_delta_deg=b["angle_deg"] - usual("angle_deg"),
                        vmg_delta_kn=gain, gained_bl=gain / KNOT * b["seconds"] / BL))
    return out, fsum(b["seconds"] for b in mine)


def match_summary(found, cfg=CFG):
    out = []
    for kind in KINDS:
        for side in ("port", "starboard"):
            rows = [m for m in found if m["kind"] == kind and m["side"] == side and m["steady"]]
            if not rows:
                continue
            seconds = fsum(m["seconds"] for m in rows)
            row = dict(kind=kind, side=side, blocks=len(rows), tacks=len({(m["leg"], m["tack"]) for m in rows}), seconds=seconds,
                       boats=sorted({x["sail"] for m in rows for x in m["leaders"]}))
            for key in ("speed_delta_kn", "angle_delta_deg", "vmg_delta_kn"):
                row[key], error = mean_and_error(rows, key)
            row["error_bl"] = None if error is None else error / KNOT * seconds / BL
            row["gained_bl"] = fsum(m["gained_bl"] for m in rows)
            row["enough_tacks"] = row["tacks"] >= cfg["minimum_tacks"]
            row["clear"] = row["enough_tacks"] and abs(row["gained_bl"]) > cfg["minimum_gap_in_errors"] * row["error_bl"]
            out.append(row)
    return out


def off_angle(found):
    rows = [m for m in found if not m["steady"]]
    return dict(blocks=len(rows), seconds=fsum(m["seconds"] for m in rows), gained_bl=fsum(m["gained_bl"] for m in rows))


def against_target(samples, race, bands, cfg):
    """Average steady VMG short of the target, in lengths a minute, for us and for those finishers themselves.

    The target is the leaders' best tenth, so the leaders are under it too. Only the difference is about us.
    """
    out = []
    for i, b in enumerate(bands):
        for kind in KINDS:
            lo, hi = cfg[f"{kind}_sailing_deg"]
            for side, t in b[kind]["sides"].items():
                if not t:
                    continue
                row = dict(band=i, wind_band_kn=b["wind_band_kn"], kind=kind, side=side)
                for who in ("own", "finishers"):
                    steps = [(abs(a), v, s) for r in samples if r["race"] == race and who in r["groups"] and r["wind_band_kn"] == b["wind_band_kn"]
                             for a, v, s in zip(r["twa_deg"], r["speed_kn"], r["seconds"]) if (a > 0) == (side == "starboard") and lo <= abs(a) <= hi]
                    seconds = fsum(s for *_, s in steps)
                    usual = (lambda f: fsum(f(a, v) * s for a, v, s in steps) / seconds) if seconds else None
                    row[who] = dict(seconds=seconds, angle_deg=usual(lambda a, v: a), speed_kn=usual(lambda a, v: v), vmg_kn=usual(vmg),
                                    short_bl_per_minute=(t["vmg_kn"] - usual(vmg)) / KNOT * 60 / BL) if seconds else None
                if row["own"]:
                    out.append(row)
    return out


# ---- one race -----------------------------------------------------------------------

def read_environment(folder, a, b, tide):
    """Named station reports by station and, only if asked for, the newest tide model that covers the race."""
    stations, tides, hashes = defaultdict(list), [], {}
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("kind") == "measured_station_wind":
            rows = [dict(utc_us=stamp(r["utc"]), speed_kn=r["speed_kn"], direction_from_deg=r["direction_from_deg"], file=p.name, row=r["row_number"])
                    for r in d["rows"] if r.get("null_reason") is None and None not in (r.get("speed_kn"), r.get("direction_from_deg"))]
            if any(a <= r["utc_us"] <= b for r in rows):
                stations[d["station"]] += rows
                hashes[p.name] = digest(p)
        elif tide and d.get("kind") == "modeled_surface_current":
            tides.append((p, d))
    model = newest(tides, a, b)
    if model:
        hashes[model.name] = digest(Path(folder) / model.name)
    return {k: sorted(v, key=lambda r: r["utc_us"]) for k, v in stations.items()}, model, hashes


def race_wind(samples, wind, station, stations, cfg):
    """Station strength, the bands we sailed in, how the fleet wind compares, and what other stations read."""
    own = [r for r in samples if "own" in r["groups"]]
    a, b = min(r["start_us"] for r in samples), max(r["end_us"] for r in samples)
    during = [r["speed_kn"] for r in stations[station] if a <= r["utc_us"] <= b]
    bands = {}
    for kind in KINDS:
        seconds, (lo, hi) = defaultdict(float), cfg[f"{kind}_sailing_deg"]
        for r in own or samples:
            if r["wind_band_kn"] is not None:
                seconds[r["wind_band_kn"]] += fsum(s for angle, s in zip(r["twa_deg"], r["seconds"]) if lo <= abs(angle) <= hi)
        bands[kind] = [dict(wind_band_kn=k, minutes=v / 60) for k, v in sorted(seconds.items(), key=lambda x: (-x[1], x[0])) if v]
    others = []
    for name, rows in sorted(stations.items()):
        if name != station and own:
            reports = [(r, min(rows, key=lambda q: (abs(q["utc_us"] - r["start_us"]), q["utc_us"]))) for r in own]
            others.append(dict(station=name, share_in_another_band=mean(band_of(q["speed_kn"], cfg) != r["wind_band_kn"] for r, q in reports)))
    counts = {k: sum(len(r["seconds"]) for r in samples if r["wind_basis"] == k and "finishers" in r["groups"]) for k in ("fleet", "station+offset")}
    return dict(wind.summary(), station=station, low_kn=min(during, default=None), high_kn=max(during, default=None),
                median_kn=median(during) if during else None, bands=bands, other_stations=others, steps=counts)


def used_files(hashes, tide, rows):
    """Only the weather files this race's numbers rest on."""
    names = {r["station"]["file"] for r in rows} | ({tide.name} if tide else set())
    return {k: v for k, v in sorted(hashes.items()) if k in names}


def read_race(folder, tracks, environment, station=None, tide=False, cfg=CFG):
    """One built race: its samples, wind and our matched minutes. `tide` takes the tide model off every track first."""
    folder = Path(folder)
    lost = [n for n in NEEDED if not (folder / f"{n}.json").is_file()]
    if lost:
        raise ValueError(f"{folder.name} has no " + ", ".join(lost))
    read = {n: json.loads((folder / f"{n}.json").read_text(encoding="utf-8")) for n in NEEDED}
    steps = track_steps(load_observations(folder / "fleet_inventory.json", tracks))
    legs, signal = legs_of(read["legs"], read["maneuvers"], read["tacks"]), read["legs"]["signal_utc_us"]
    end = max((b for rows in legs.values() for _, _, _, b, _ in rows), default=signal)
    stations, model, hashes = read_environment(environment, signal, end, tide)
    station = station or ("Chimet" if "Chimet" in stations else next(iter(sorted(stations)), None))
    if station not in stations:
        raise ValueError(f"no wind station reports for {folder.name}")
    # The tide file must cover the whole race, or it is not used at all.
    basis = "water" if tide and model else "ground"
    steps = [s for s in steps if signal <= s["start_us"]]
    steps = on_water(steps, model) if basis == "water" else steps
    wind = fleet_wind.FleetWind(steps, stations[station], signal)
    who = groups_of(read["cohorts"], cfg)
    placed = place(sailing([s for s in steps if s["sail"] in who], legs, cfg), wind, stations[station], cfg)
    rows = samples_of(placed, folder.name, who, cfg)
    if not rows:
        raise ValueError(f"no clear sailing with wind in {folder.name}")
    minutes, compared = minutes_of(placed, cfg), {}
    for group in GROUPS:
        found, own = matches(minutes, read["cohorts"], folder.name, group, cfg)
        compared[group] = dict(membership=membership(read["cohorts"], group), own_seconds=own, matches=found,
                               summary=match_summary(found, cfg), off_angle=off_angle(found))
    return dict(race=folder.name, basis=basis, tide=model.name if basis == "water" else None, tide_file_missing=tide and not model, samples=rows,
                wind=race_wind(rows, wind, station, stations, cfg), compared=compared,
                provenance=dict({f"{n}_sha256": digest(folder / f"{n}.json") for n in FILES if (folder / f"{n}.json").is_file()},
                                environment_sha256=used_files(hashes, model if basis == "water" else None, rows)))


def kept_race(folder, tide=False):
    """A race already worked out in its own targets.json, if every file it was made from is unchanged."""
    folder = Path(folder)
    path = folder / NAME[tide]
    if not path.is_file():
        return None
    old = json.loads(path.read_text(encoding="utf-8"))
    part = (old.get("race_parts") or {}).get(folder.name) if (old.get("schema_version"), old.get("tide")) == (SCHEMA, tide) else None
    made = part and part["provenance"]
    if not made or old["provenance"]["config_sha256"] != digest(DEFAULTS) or old["provenance"]["fleet_wind_config_sha256"] != digest(
            fleet_wind.DEFAULTS) or any(not (folder / f"{n}.json").is_file() or made.get(f"{n}_sha256") != digest(folder / f"{n}.json") for n in NEEDED):
        return None
    return dict(part, race=folder.name, samples=[s for s in old["samples"] if s["race"] == folder.name])


# ---- the document -------------------------------------------------------------------

def assemble(races, race=None, tide=False, cfg=CFG):
    """The finished document from read races. With `race`, that race's own view: its card, its detail and the event's targets."""
    races = sorted(races, key=lambda r: race_order(r["race"]))
    own = next((r for r in races if r["race"] == race), None)
    if race and own is None:
        raise ValueError(f"{race} is not among these races")
    basis = own["basis"] if own else "water" if any(r["basis"] == "water" for r in races) else "ground"
    pooled = [r for r in races if r["basis"] == basis]
    shown = [own] if own else races
    # A race on the other basis is kept for its own page only, never pooled.
    samples = [s for r in (pooled if own else races) for s in r["samples"]]
    allowed = {r["race"] for r in pooled}
    event_rows = [s if s["race"] in allowed else dict(s, groups=[]) for s in samples]
    bands = card(event_rows, "finishers", basis, cfg, pooled=len(pooled) > 1, test=True)
    parts = {}
    for r in shown:
        mine = [s if s["race"] == r["race"] else dict(s, groups=[]) for s in samples]
        parts[r["race"]] = dict({k: r[k] for k in ("basis", "tide", "tide_file_missing", "wind", "compared", "provenance")}, bands=card(mine, "finishers", r["basis"], cfg),
                                against_target=against_target(samples, r["race"], bands, cfg) if r["race"] in allowed else [])
    top15 = {g: [dict(wind_band_kn=b["wind_band_kn"], **{k: b[k]["both"] and {x: b[k]["both"][x] for x in ("abs_angle_deg", "speed_kn", "vmg_kn", "turn_angle_deg")}
                                                         for k in KINDS}) for b in card(event_rows, g, basis, cfg)] for g in GROUPS}
    made = dict(config_sha256=digest(DEFAULTS), fleet_wind_config_sha256=digest(fleet_wind.DEFAULTS),
                races={r["race"]: r["provenance"] for r in races})
    if own:
        made.update({k: v for k, v in own["provenance"].items() if k.endswith("_sha256") and k != "environment_sha256"})
    return dict(schema_version=SCHEMA, method=METHOD, tide=tide, basis=basis, basis_text=BASIS[basis], race=race, races=[r["race"] for r in pooled],
                left_out=[r["race"] for r in races if r["basis"] != basis], station=shown[0]["wind"]["station"], bands=bands, top15=top15,
                race_parts=parts, samples=samples, config=cfg, provenance=made,
                limitations=["The tide is a model. Its errors go straight into speed and angle. Leeway is not removed."
                             if basis == "water" else "Speed is over the ground, so tide is in every figure.",
                             "Wind direction is halfway between the fleet's two tacks, or the station's shifted to match.",
                             "Wind strength is a station off the course and may differ by a few knots.",
                             f"The target is the best tenth of what the top {cfg['leaders']} sailed. It is not proved to be the fastest way.",
                             "The upwind curve is too flat to trust the trade-offs.", "There is little or nothing on reaching."])


def make(folders, environment, tracks, race=None, station=None, tide=False, cfg=CFG):
    """Built race folders and the environment folder in, the finished document with provenance out.

    tracks: {race folder name: folder of its original tracks}. A folder not named there is taken
    from its own targets.json when nothing it was made from has changed, and left out otherwise.
    One folder gives a single race; several give an event; `race` asks for one race's view of the event.
    `tide` is the one switch between the debrief's targets (off) and the tide-corrected card's (on).
    """
    out = []
    for f in map(Path, folders):
        part = read_race(f, tracks[f.name], environment, station, tide, cfg) if f.name in tracks else kept_race(f, tide)
        if part and station in (None, part["wind"]["station"]):       # one station's wind bands, never a mix
            out.append(part)
    if not out:
        raise ValueError("no race could be read")
    return assemble(out, race, tide, cfg)


def text(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("environment", help="folder of normalized station and tide files")
    p.add_argument("output", help="new file: targets for the whole event")
    p.add_argument("race_folders", nargs="+", help="built races")
    p.add_argument("--tracks", nargs="+", required=True, help="the original tracks of each race, in the same order")
    p.add_argument("--station")
    p.add_argument("--tide", action="store_true", help="take the tide model off: for the separate target card, never the debrief")
    p.add_argument("--per-race", metavar="FOLDER",
                   help="also write a new targets.json (targets-water.json with --tide) in the existing FOLDER/<race folder name> of each race")
    a = p.parse_args()
    if len(a.tracks) != len(a.race_folders):
        p.error("give one tracks folder for each race folder")
    races = [read_race(f, t, a.environment, a.station, a.tide) for f, t in zip(a.race_folders, a.tracks)]
    write_private(a.output, text(assemble(races, tide=a.tide)))
    if a.per_race:
        for r in races:
            write_private(Path(a.per_race) / r["race"] / NAME[a.tide], text(assemble(races, r["race"], a.tide)))


if __name__ == "__main__":
    main()
