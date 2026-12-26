"""S6: empirical targets from the leaders' steady sailing, and our sailing beside theirs.

Every boat in every race is compared only with itself to find how speed changes with
angle, so a faster boat joining a wider angle cannot bend the curve. Speed is over the
ground, angles are from the estimated wind direction of each leg, and wind strength is a
named station off the course. The target angle is the one the leaders sailed. A best
angle is named only when the data has room on both sides of it.

Run: python -m coach.targets ENVIRONMENT OUTPUT.json RACE_FOLDER... --station Chimet
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from math import atan2, cos, degrees, hypot, isfinite, radians, sin
from pathlib import Path
from statistics import mean, median

from .results import write_private
from .straightline import mean_and_error

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "targets-defaults.json"
CFG = json.loads(DEFAULTS.read_text())
SCHEMA = "empirical-targets-2"
METHOD = "within-boat-race-quadratic-1"
KNOT = 1.94384449
BL = 5.05
GROUPS = ("race", "overall")
KINDS = ("beat", "run")
SIDES = ("port", "starboard")
DELTAS = (-3, -2, -1, 1, 2, 3)
MAX_CURRENT_DT_S = 900


# ---- inputs -------------------------------------------------------------------------

def stamp(text):
    return round(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp() * 1e6)


def all_reports(folder):
    """Usable reports of every named station, oldest first."""
    out = defaultdict(list)
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text())
        if d.get("kind") != "measured_station_wind":
            continue
        for row in d["rows"]:
            if row.get("null_reason") is None and row.get("speed_kn") is not None:
                out[d["station"]].append(dict(
                    utc_us=stamp(row["utc"]), speed_kn=row["speed_kn"], direction_from_deg=row.get("direction_from_deg"),
                    file=p.name, row=row["row_number"], station=d["station"]))
    return {k: sorted(v, key=lambda r: r["utc_us"]) for k, v in sorted(out.items())}


def wind_reports(folder, station):
    return all_reports(folder).get(station, [])


def current_rows(folder, provider="Copernicus Marine Service"):
    """Modeled tide rows from one named provider."""
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text())
        if d.get("kind") == "modeled_surface_current" and d["source_metadata"]["provider"] == provider:
            return [dict(r, utc_us=stamp(r["utc"]), file=p.name) for r in d["rows"] if r.get("null_reason") is None]
    return []


def nearest(reports, t):
    if not reports:
        return None
    i = bisect_left(reports, t, key=lambda r: r["utc_us"])
    return min(reports[max(0, i - 1):i + 1], key=lambda r: (abs(r["utc_us"] - t), r["utc_us"]))


def block_wind(b, reports, cfg=CFG):
    """The station report for a block and its wind band; the whole block must be near that report."""
    w = nearest(reports, (b["start_us"] + b["end_us"]) // 2)
    if w is None or max(abs(w["utc_us"] - b["start_us"]),
                        abs(w["utc_us"] - b["end_us"])) > cfg["maximum_station_gap_s"] * 1e6:
        return None, None
    band = min(cfg["wind_bands_kn"], key=lambda n: (abs(n - w["speed_kn"]), n))
    return w, band if abs(band - w["speed_kn"]) <= cfg["wind_band_half_width_kn"] else None


def angle_helps(held, cfg=CFG):
    """On races left out, did the curve beat guessing that angle makes no difference?"""
    a, b = held["angle_change_mae_kn"], held["no_change_mae_kn"]
    return a is not None and b > 0 and a <= b * (1 - cfg["minimum_angle_skill"])


def leg_kinds(straightline):
    if straightline.get("schema_version") != "straightline-1":
        raise ValueError("unsupported straightline schema")
    return {(r["sail"], r["leg"]): r["kind"] for r in straightline["boat_legs"]}


def usable(b, kinds):
    return (b.get("ordinals") and b.get("seconds", 0) > 0 and b.get("side") in SIDES
            and kinds.get((b["sail"], b["leg"])) in KINDS and isfinite(b["angle_deg"])
            and isfinite(b["speed_mps"]) and b["speed_mps"] > 0)


def leaders(cohorts, group):
    """Sails in one leader group with a track, never our own boat."""
    subject = cohorts.get("subject", "USA 9252")
    return {m["tracker_sail"] for m in cohorts.get(group, [])
            if m.get("tracker_sail") and not m.get("is_subject") and m["tracker_sail"] != subject}


def membership(cohorts, group):
    """Where a group's membership came from. GPS order is kept, and says so."""
    members = cohorts.get(group, [])
    if members and all(m.get(f"{group}_rank") is not None for m in members):
        source, provisional = "published results", False
    elif group == "race" and members and any(m.get("gps_finish") is not None for m in members):
        source, provisional = "GPS finish order, no published result", True
    else:
        source, provisional = "membership not established", True
    return dict(source=source, provisional=provisional, members=len(members), leaders_with_tracks=len(leaders(cohorts, group)))


def samples(straightline, cohorts, reports, race, group, subject_only=False, cfg=CFG):
    kinds = leg_kinds(straightline)
    sails = {cohorts.get("subject", "USA 9252")} if subject_only else leaders(cohorts, group)
    step, out = cfg["angle_step_deg"], []
    for i, b in enumerate(straightline["blocks"]):
        if b["sail"] not in sails or not usable(b, kinds):
            continue
        kind = kinds[b["sail"], b["leg"]]
        lo, hi = cfg[f"{kind}_angle_deg"]
        wind, band = block_wind(b, reports, cfg)
        if band is None or not lo <= b["angle_deg"] <= hi:
            continue
        out.append(dict(race=race, sail=b["sail"], source_id=b.get("source_id"), leg=b["leg"], tack=b["tack"], side=b["side"], kind=kind,
                        wind_band_kn=band, angle_deg=b["angle_deg"], bin_deg=round(b["angle_deg"] / step) * step,
                        speed_kn=b["speed_mps"] * KNOT, seconds=b["seconds"], block=i, ordinals=b["ordinals"],
                        start_us=b["start_us"], end_us=b["end_us"],
                        day=datetime.fromtimestamp(b["start_us"] / 1e6, timezone.utc).date().isoformat(),
                        wind=dict(station=wind["station"], file=wind["file"], row=wind["row"], speed_kn=wind["speed_kn"])))
    return out


# ---- the curve ----------------------------------------------------------------------

def cells_of(samples, cfg=CFG):
    """{angle: {(race, sail): (mean angle, mean speed)}}; repeated minutes do not multiply a boat."""
    raw, cells = defaultdict(list), defaultdict(dict)
    for s in samples:
        raw[s["bin_deg"], (s["race"], s["sail"])].append(s)
    for (angle, unit), v in sorted(raw.items()):
        cells[angle][unit] = mean(x["angle_deg"] for x in v), mean(x["speed_kn"] for x in v)
    return {a: v for a, v in cells.items() if len({u[1] for u in v}) >= cfg["minimum_boats"]}


def linked_angles(cells, cfg=CFG):
    """Runs of neighbouring angles, each pair sailed by enough of the same boats in the same race."""
    out = []
    for a in sorted(cells):
        if (out and a - out[-1][-1] == cfg["angle_step_deg"] and
                len({u[1] for u in set(cells[a]) & set(cells[out[-1][-1]])}) >= cfg["minimum_boats"]):
            out[-1].append(a)
        else:
            out.append([a])
    return [run for run in out if len(run) >= cfg["minimum_linked_angles"]]


def fit(cells):
    """speed = level of that boat in that race + b*x + c*x*x, by least squares inside each boat-race."""
    mid = mean(cells)
    units = defaultdict(list)
    for angle in sorted(cells):
        for u, (a, v) in sorted(cells[angle].items()):
            units[u].append((a - mid, (a - mid) ** 2, v))
    centre = {u: [mean(c) for c in zip(*rows)] for u, rows in units.items()}
    xx = xq = qq = xv = qv = 0.0
    for u, rows in units.items():
        for x, q, v in rows:
            x, q, v = (n - m for n, m in zip((x, q, v), centre[u]))
            xx, xq, qq, xv, qv = xx + x * x, xq + x * q, qq + q * q, xv + x * v, qv + q * v
    det = xx * qq - xq * xq
    if xx <= 1e-9:
        return None
    b, c = ((xv * qq - qv * xq) / det, (qv * xx - xv * xq) / det) if det > 1e-6 * xx * qq else (xv / xx, 0.0)
    level = mean(v - b * x - c * q for x, q, v in centre.values())
    return lambda angle: level + b * (angle - mid) + c * (angle - mid) ** 2


def observed(cells):
    """Each angle's speed with boat-race levels taken out: the dots the curve is drawn through."""
    units = defaultdict(list)
    for angle, by in sorted(cells.items()):
        for u, (_, v) in sorted(by.items()):
            units[u].append((angle, v))
    level = {u: mean(v for _, v in vals) for u, vals in units.items()}
    for _ in range(300):
        offset = {a: mean(v - level[u] for u, (_, v) in by.items()) for a, by in cells.items()}
        new = {u: mean(v - offset[a] for a, v in vals) for u, vals in units.items()}
        moved = max(abs(new[u] - level[u]) for u in level)
        level = new
        if moved < 1e-7:
            break
    base = mean(level.values())
    return {a: base + offset[a] for a in cells}


def vmg(speed, angle):
    return abs(speed * cos(radians(angle)))


def curve(samples, cfg=CFG, dots=True):
    cells, out = cells_of(samples, cfg), []
    for angles in linked_angles(cells, cfg):
        part = {a: cells[a] for a in angles}
        speed_at = fit(part)
        if speed_at is None:
            continue
        seen = observed(part) if dots else {}
        out.append([dict(angle_deg=a, speed_kn=speed_at(a), vmg_kn=vmg(speed_at(a), a), observed_kn=seen.get(a),
                         boat_races=len(part[a]), boats=len({u[1] for u in part[a]})) for a in angles])
    return out


def interpolate(curves, angle):
    """Read the curve between supported angles; None anywhere else."""
    for part in curves:
        for a, b in zip(part, part[1:]):
            if a["angle_deg"] <= angle <= b["angle_deg"]:
                x = (angle - a["angle_deg"]) / (b["angle_deg"] - a["angle_deg"])
                v = a["speed_kn"] + x * (b["speed_kn"] - a["speed_kn"])
                return dict(angle_deg=angle, speed_kn=v, vmg_kn=vmg(v, angle))
    return None


# ---- how good is it -----------------------------------------------------------------

def unit(s):
    return s["race"], s["sail"]


HOLDOUTS = dict(race=lambda s: (s["race"],), boat=lambda s: (s["sail"],), race_and_boat=unit, day=lambda s: (s["day"],))


def holdout(ss, name, cfg=CFG):
    """Build without one race, boat, day, or both a race and a boat; predict the sailing left out."""
    key, errors, flat, shape, level = HOLDOUTS[name], [], [], [], []
    folds = []
    for left in sorted({key(s) for s in ss}):
        test = [s for s in ss if key(s) == left]
        train = ([s for s in ss if s["race"] != left[0] and s["sail"] != left[1]] if name == "race_and_boat"
                 else [s for s in ss if key(s) != left])
        fitted = curve(train, cfg, dots=False)
        found = [(s, p["speed_kn"]) for s in test if (p := interpolate(fitted, s["angle_deg"]))]
        if not found:
            continue
        by_unit = defaultdict(list)
        for s in train:
            by_unit[unit(s)].append(s["speed_kn"])
        usual = mean(mean(v) for v in by_unit.values())
        errors += [p - s["speed_kn"] for s, p in found]
        flat += [usual - s["speed_kn"] for s, _ in found]
        folds.append(dict(left_out=" / ".join(left), blocks=len(found),
                          mae_kn=mean(abs(p - s["speed_kn"]) for s, p in found),
                          bias_kn=mean(p - s["speed_kn"] for s, p in found)))
        mine = defaultdict(list)
        for s, p in found:
            mine[unit(s)].append((s["speed_kn"], p))
        for rows in mine.values():
            if len(rows) > 1:
                v0, p0 = mean(v for v, _ in rows), mean(p for _, p in rows)
                shape += [abs((v - v0) - (p - p0)) for v, p in rows]
                level += [abs(v - v0) for v, _ in rows]
    return dict(folds=folds, blocks=len(errors), share_predicted=len(errors) / len(ss),
                mae_kn=mean(map(abs, errors)) if errors else None, bias_kn=mean(errors) if errors else None,
                no_angle_mae_kn=mean(map(abs, flat)) if flat else None,
                angle_change_mae_kn=mean(shape) if shape else None,
                no_change_mae_kn=mean(level) if level else None)


def peak(curves, cfg=CFG):
    """Best VMG on the supported curve and every angle within the flat allowance of it."""
    if len(curves) != 1:
        return None
    lo, hi = curves[0][0]["angle_deg"], curves[0][-1]["angle_deg"]
    grid = [interpolate(curves, a) for a in range(lo, hi + 1)]
    best = max(grid, key=lambda p: (p["vmg_kn"], -p["angle_deg"]))
    near = [p["angle_deg"] for p in grid if p["vmg_kn"] >= best["vmg_kn"] - cfg["optimum_flat_kn"]]
    return dict(best, near_deg=[min(near), max(near)], data_deg=[lo, hi])


def optimum(ss, curves, held, cfg=CFG):
    """A best angle only if it is inside the data, holds up race by race, and angle predicts speed."""
    p = peak(curves, cfg)
    if p is None:
        return dict(status="not_established", reason="no single linked run of angles", peak=None)
    lo, hi = p["data_deg"]
    reason = None
    if p["near_deg"][0] <= lo or p["near_deg"][1] >= hi:
        reason = "the best reading runs to the edge of the angles sailed"
    elif len(held["folds"]) < cfg["minimum_holdout_races"]:
        reason = "fewer than two races could be left out and tested"
    elif not angle_helps(held, cfg):
        reason = "angle did not predict speed on races left out"
    else:
        for race in sorted({s["race"] for s in ss}):
            q = peak(curve([s for s in ss if s["race"] != race], cfg, dots=False), cfg)
            if q is None or abs(q["angle_deg"] - p["angle_deg"]) > cfg["optimum_drift_deg"]:
                reason = f"the best angle moves or goes when {race} is left out"
                break
    # The reading stays for checking, never as a target.
    return dict(status="not_established" if reason else "provisional", reason=reason, peak=p)


def evaluate(samples, cfg=CFG, scope="event", first=0):
    """first: where these samples start in the group's sample list, so each band can point into it."""
    bins, indexes = defaultdict(list), defaultdict(list)
    for i, s in enumerate(samples, first):
        bins[s["wind_band_kn"], s["kind"], s["side"]].append(s)
        indexes[s["wind_band_kn"], s["kind"], s["side"]].append(i)
    out = []
    for (band, kind, side), ss in sorted(bins.items()):
        curves = curve(ss, cfg)
        units = defaultdict(list)
        for s in ss:
            units[unit(s)].append(s["angle_deg"])
        angle = round(median(median(v) for v in units.values()), 1)
        lead = interpolate(curves, angle)
        boats, races = len({s["sail"] for s in ss}), sorted({s["race"] for s in ss})
        held = {name: holdout(ss, name, cfg) for name in HOLDOUTS
                if (scope == "event" or name == "boat") and (name != "day" or all("day" in s for s in ss))}
        by_race = held.get("race", dict(folds=[], blocks=0, mae_kn=None, angle_change_mae_kn=None, no_change_mae_kn=None))
        if lead:
            reason, status = None, "provisional"
            if scope == "event" and len(races) < cfg["minimum_event_races"]:
                status, reason = "thin", f"only {len(races)} race{'s' * (len(races) > 1)}"
        else:
            status = "unsupported"
            reason = (f"only {boats} boat{'s' * (boats > 1)}" if boats < cfg["minimum_boats"] else
                      "too few boats sailed neighbouring angles" if not curves else
                      "leaders' usual angle falls outside the linked angles")
        trade = []
        for d in DELTAS if lead else ():
            p = interpolate(curves, angle + d)
            trade.append(dict(delta_deg=d, point=p, speed_change_kn=p["speed_kn"] - lead["speed_kn"] if p else None,
                              vmg_change_kn=p["vmg_kn"] - lead["vmg_kn"] if p else None))
        best = optimum(ss, curves, by_race, cfg)
        out.append(dict(
            wind_band_kn=band, kind=kind, side=side, curves=curves, observed_leader_angle_deg=angle, reference=lead,
            tradeoffs=trade, boats=boats, boat_races=len(units), races=len(races), race_names=races,
            days=len({s["day"] for s in ss if "day" in s}), blocks=len(ss),
            minutes=sum(s.get("seconds", 0) for s in ss) / 60, holdouts=held, holdout_blocks=by_race["blocks"],
            holdout_mae_kn=by_race["mae_kn"], target_status=status, reason=reason, optimum=best,
            optimum_status=best["status"], sample_indexes=indexes[band, kind, side], angle_helps=angle_helps(by_race, cfg)))
    return out


def summary(bands):
    """One row per wind band: both sides together, with tacking and gybing angles where both sides have one."""
    out = []
    for band in sorted({b["wind_band_kn"] for b in bands}):
        row = dict(wind_band_kn=band)
        for kind in KINDS:
            found = {b["side"]: b["reference"] for b in bands
                     if b["wind_band_kn"] == band and b["kind"] == kind and b["reference"]}
            both = None
            if len(found) == 2:
                total = sum(p["angle_deg"] for p in found.values())
                both = dict({k: mean(p[k] for p in found.values()) for k in ("angle_deg", "speed_kn", "vmg_kn")},
                            turn_angle_deg=total if kind == "beat" else 360 - total)
            row[kind] = dict(both=both, sides=sorted(found))
        out.append(row)
    return out


# ---- our boat -----------------------------------------------------------------------

def matches(straightline, cohorts, reports, race, group, cfg=CFG):
    """Our clear minutes against leaders on the same leg and side in the same minute.

    Each of our minutes is used once. Gain is progress up or down the leg's wind line
    times our own supported seconds, so gaps and turns are never counted. Minutes when
    our angle was outside normal upwind or downwind sailing are marked, and summed apart.
    """
    kinds, peers, mine = leg_kinds(straightline), defaultdict(lambda: defaultdict(list)), []
    names, subject = leaders(cohorts, group), cohorts.get("subject", "USA 9252")
    for i, b in enumerate(straightline["blocks"]):
        if not usable(b, kinds):
            continue
        if b["sail"] == subject:
            mine.append((i, b))
        elif b["sail"] in names:
            peers[b["leg"], b["side"], b["slot"]][b["sail"]].append((i, b))
    out, overlapping, own_seconds, last = [], 0, 0.0, None
    for i, b in sorted(mine, key=lambda x: (x[1]["start_us"], x[1]["end_us"])):
        if last is not None and b["start_us"] < last:
            overlapping += 1
            continue
        last, own_seconds = b["end_us"], own_seconds + b["seconds"]
        rivals = peers.get((b["leg"], b["side"], b["slot"]), {})
        if len(rivals) < cfg["minimum_peers"]:
            continue

        def usual(key):
            return median(sum(x["seconds"] * x[key] for _, x in v) / sum(x["seconds"] for _, x in v)
                          for v in rivals.values())
        progress, kind = b["progress_mps"] - usual("progress_mps"), kinds[subject, b["leg"]]
        lo, hi = cfg[f"{kind}_angle_deg"]
        out.append(dict(race=race, sail=b["sail"], source_id=b.get("source_id"), leg=b["leg"], kind=kind, side=b["side"], steady=lo <= b["angle_deg"] <= hi, tack=b["tack"],
                        slot=b["slot"], start_us=b["start_us"], end_us=b["end_us"], seconds=b["seconds"], block=i,
                        ordinals=b["ordinals"], wind_band_kn=block_wind(b, reports, cfg)[1], boats=sorted(rivals),
                        leader_blocks=sorted(j for v in rivals.values() for j, _ in v),
                        speed_delta_kn=(b["speed_mps"] - usual("speed_mps")) * KNOT,
                        angle_delta_deg=b["angle_deg"] - usual("angle_deg"),
                        vmg_delta_kn=progress * KNOT, gained_bl=progress * b["seconds"] / BL))
    return out, dict(own_seconds=own_seconds, overlapping_left_out=overlapping)


def match_summary(found, cfg=CFG):
    out = []
    for kind in KINDS:
        for side in SIDES:
            rows = [m for m in found if m["kind"] == kind and m["side"] == side and m["steady"]]
            if not rows:
                continue
            seconds = sum(m["seconds"] for m in rows)
            row = dict(kind=kind, side=side, blocks=len(rows), tacks=len({(m["leg"], m["tack"]) for m in rows}),
                       seconds=seconds, boats=sorted({b for m in rows for b in m["boats"]}))
            for key in ("speed_delta_kn", "angle_delta_deg", "vmg_delta_kn"):
                row[key], error = mean_and_error(rows, key)
                if key == "vmg_delta_kn":
                    row["error_bl"] = None if error is None else error / KNOT * seconds / BL
            row["gained_bl"] = sum(m["gained_bl"] for m in rows)
            row["enough_tacks"] = row["tacks"] >= cfg["minimum_tacks"]
            row["clear"] = row["enough_tacks"] and abs(row["gained_bl"]) > cfg["minimum_gap_in_errors"] * row["error_bl"]
            out.append(row)
    return out


def off_angle(found):
    rows = [m for m in found if not m["steady"]]
    return dict(blocks=len(rows), seconds=sum(m["seconds"] for m in rows), gained_bl=sum(m["gained_bl"] for m in rows))


def own_against(own, bands):
    """Our usual sailing in each band beside that band's target."""
    out = []
    for i, b in enumerate(bands):
        rows = [s for s in own if (s["wind_band_kn"], s["kind"], s["side"]) == (b["wind_band_kn"], b["kind"], b["side"])]
        if not rows or not b["reference"]:
            continue
        seconds = sum(s["seconds"] for s in rows)
        def usual(value):
            return sum(value(s) * s["seconds"] for s in rows) / seconds
        same = [(s, p) for s in rows if (p := interpolate(b["curves"], s["angle_deg"]))]
        out.append(dict(band=i, wind_band_kn=b["wind_band_kn"], kind=b["kind"], side=b["side"], blocks=len(rows),
                        races=len({s["race"] for s in rows}), seconds=seconds, angle_deg=usual(lambda s: s["angle_deg"]),
                        speed_kn=usual(lambda s: s["speed_kn"]), vmg_kn=usual(lambda s: vmg(s["speed_kn"], s["angle_deg"])),
                        same_angle_blocks=len(same), same_angle_speed_delta_kn=(
                            sum((s["speed_kn"] - p["speed_kn"]) * s["seconds"] for s, p in same) /
                            sum(s["seconds"] for s, _ in same)) if same else None))
    return out


# ---- wind and tide context ----------------------------------------------------------

def race_wind(straightline, cohorts, reports, stations, extra, cfg=CFG):
    """Station wind while the race was sailed, the bands our own minutes fell in, and what other stations read."""
    kinds, subject = leg_kinds(straightline), cohorts.get("subject", "USA 9252")
    good = [b for b in straightline["blocks"] if usable(b, kinds)]
    if not good:
        return None
    a, z = min(b["start_us"] for b in good), max(b["end_us"] for b in good)
    during = [r for r in reports if a <= r["utc_us"] <= z]
    mine = [b for b in good if b["sail"] == subject] or good
    bands = {}
    for kind in KINDS:
        seconds = defaultdict(float)
        for b in mine:
            band = block_wind(b, reports, cfg)[1]
            if kinds[b["sail"], b["leg"]] == kind and band is not None:
                seconds[band] += b["seconds"]
        bands[kind] = [dict(wind_band_kn=k, minutes=v / 60) for k, v in sorted(seconds.items(), key=lambda x: (-x[1], x[0]))]
    others = []
    for name, rows in sorted(stations.items()):
        pairs = [(block_wind(b, reports, cfg)[1], block_wind(b, rows, cfg)) for b in mine]
        pairs = [(x, w, y) for x, (w, y) in pairs if x is not None and w is not None]
        if name != (reports[0]["station"] if reports else None) and pairs:
            others.append(dict(station=name, median_kn=median(w["speed_kn"] for _, w, _ in pairs),
                               share_in_another_band=mean(x != y for x, _, y in pairs)))
    axis = [v for k, v in sorted((extra or {}).get("axes", {}).items()) if kinds.get((mine[0]["sail"], k)) == "beat"]
    offset = None
    turns = [r["direction_from_deg"] for r in during if r["direction_from_deg"] is not None]
    if axis and turns:
        mid = mean_direction(turns)
        offset = (mean_direction(axis) - mid + 180) % 360 - 180
    return dict(station=reports[0]["station"] if reports else None, start_us=a, end_us=z, reports=len(during),
                low_kn=min((r["speed_kn"] for r in during), default=None),
                median_kn=median(r["speed_kn"] for r in during) if during else None,
                high_kn=max((r["speed_kn"] for r in during), default=None),
                direction_from_deg=mean_direction(turns) if turns else None,
                leg_axis_offset_deg=offset, bands=bands, other_stations=others)


def mean_direction(values):
    return degrees(atan2(mean(sin(radians(v)) for v in values), mean(cos(radians(v)) for v in values))) % 360


def tide_check(found, extras, currents):
    """Sensitivity only: the same minutes with a modeled tide taken off the ground speed."""
    if not currents or not found:
        return []
    cells = {(r["latitude_deg"], r["longitude_deg"]) for r in currents}
    series = defaultdict(list)
    for r in currents:
        series[r["latitude_deg"], r["longitude_deg"]].append(r)
    for rows in series.values():
        rows.sort(key=lambda r: r["utc_us"])
    out = defaultdict(lambda: defaultdict(list))
    for s in found:
        extra = extras.get(s["race"]) or {}
        axis, place = extra.get("axes", {}).get(s["leg"]), extra.get("position")
        if axis is None or place is None:
            continue
        cell = min(cells, key=lambda c: (hypot(c[0] - place[0], (c[1] - place[1]) * cos(radians(place[0]))), c))
        tide = nearest(series[cell], (s["start_us"] + s["end_us"]) // 2)
        if abs(tide["utc_us"] - s["start_us"]) > MAX_CURRENT_DT_S * 1e6:
            continue
        beat = s["kind"] == "beat"
        off = s["angle_deg"] if beat else 180 - s["angle_deg"]
        course = radians(axis + (-off if (s["side"] == "starboard") == beat else off))
        east = s["speed_kn"] * sin(course) - tide["east_mps"] * KNOT
        north = s["speed_kn"] * cos(course) - tide["north_mps"] * KNOT
        line = radians(axis)
        out[s["wind_band_kn"], s["kind"], s["side"]][unit(s)].append(
            (s["speed_kn"], hypot(east, north), vmg(s["speed_kn"], s["angle_deg"]), east * sin(line) + north * cos(line)))
    rows = []
    for (band, kind, side), units in sorted(out.items()):
        ground, water, vg, vw = (mean(mean(r[i] for r in v) for v in units.values()) for i in range(4))
        rows.append(dict(wind_band_kn=band, kind=kind, side=side, boat_races=len(units), ground_speed_kn=ground,
                         tide_removed_speed_kn=water, ground_vmg_kn=vg, tide_removed_vmg_kn=vw))
    return rows


# ---- everything ---------------------------------------------------------------------

def build(events, reports, stations=None, currents=None, cfg=CFG):
    """events: (race, straightline, cohorts[, dict(axes, position)]) for each race."""
    events = [(*e, None)[:4] for e in events]
    extras = {race: extra or {} for race, _, _, extra in events}
    out = {}
    for group in GROUPS:
        by_race = {race: samples(s, c, reports, race, group, cfg=cfg) for race, s, c, _ in events}
        data = [x for race, *_ in events for x in by_race[race]]
        own = {race: samples(s, c, reports, race, group, True, cfg) for race, s, c, _ in events}
        bands, races, every, first = evaluate(data, cfg), {}, [], 0
        for race, s, c, _ in events:
            found, info = matches(s, c, reports, race, group, cfg)
            local = evaluate(by_race[race], cfg, "race", first)
            first += len(by_race[race])
            races[race] = dict(membership=membership(c, group), bands=local, summary=summary(local),
                               own=own_against(own[race], bands), matches=[len(every), len(every) + len(found)],
                               match_summary=match_summary(found, cfg), off_angle=off_angle(found), **info)
            every += found
        out[group] = dict(samples=data, bands=bands, summary=summary(bands),
                          own=own_against([x for r in own.values() for x in r], bands), races=races, matches=every,
                          tide_check=tide_check(data, extras, currents))
    return dict(schema_version=SCHEMA, method=METHOD, config=cfg, races=[e[0] for e in events],
                race=events[0][0] if len(events) == 1 else None,
                station=reports[0]["station"] if reports else None, groups=out,
                race_wind={race: race_wind(s, c, reports, stations or {}, extra, cfg) for race, s, c, extra in events},
                limitations=[
                    "Speed is over the ground, so tide is in every figure and port and starboard differ with it.",
                    "Angles are from one estimated wind direction per leg, not measured wind, so a shift blurs them.",
                    "Wind strength is a named station off the course.",
                    "The target angle is what the leaders sailed. It is not shown to be the best angle.",
                    "Nothing is filled in between or beyond the angles sailed."])


def for_race(result, race):
    """The event's targets with one race's own detail: what a race folder needs.

    Every sample stays, because the event bands point at samples from all the races.
    """
    if race not in result["races"]:
        raise ValueError(f"{race} is not in these targets")
    groups = {}
    for name, g in result["groups"].items():
        one = dict(g["races"][race])
        a, b = one["matches"]
        one["matches"] = [0, b - a]
        groups[name] = dict({k: g[k] for k in ("bands", "summary", "own", "tide_check")}, races={race: one},
                            membership={r: v["membership"] for r, v in g["races"].items()},
                            matches=g["matches"][a:b], samples=g["samples"])
    return dict(result, race=race, groups=groups, race_wind={race: result["race_wind"][race]})


def read_race(folder):
    folder = Path(folder)
    def load(name):
        return json.loads((folder / name).read_text())
    extra = {}
    if (folder / "tacks.json").is_file():
        extra["axes"] = {r["leg"]: r["axis_deg"] for r in load("tacks.json")["legs"] if r.get("axis_deg") is not None}
    if (folder / "course-window.json").is_file():
        fixes = [m["samples"][0] for m in load("course-window.json")["marks"] if m.get("samples")]
        if fixes:
            extra["position"] = [median(f[1] for f in fixes), median(f[2] for f in fixes)]
    return folder.name, load("straightline.json"), load("cohorts.json"), extra


def write(path, value):
    write_private(path, json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("environment", help="folder of normalized station and tide files")
    p.add_argument("output", help="targets for the whole event")
    p.add_argument("race_folders", nargs="+", help="built races to learn from")
    p.add_argument("--station", required=True)
    p.add_argument("--per-race", metavar="FOLDER",
                   help="also write a new targets.json in the existing FOLDER/<race folder name> of each race")
    a = p.parse_args()
    stations = all_reports(a.environment)
    if a.station not in stations:
        p.error(f"no usable reports from {a.station}")
    folders = sorted(map(Path, a.race_folders), key=lambda f: [int(x) if x.isdigit() else x for x in f.name.split("-")])
    result = build([read_race(f) for f in folders], stations[a.station], stations, current_rows(a.environment))
    result["provenance"] = dict(config_sha256=hashlib.sha256(DEFAULTS.read_bytes()).hexdigest(), races={
        f.name: {n: hashlib.sha256((f / n).read_bytes()).hexdigest()
                 for n in ("straightline.json", "cohorts.json", "tacks.json", "course-window.json") if (f / n).is_file()}
        for f in folders})
    write(a.output, result)
    if a.per_race:
        event = hashlib.sha256(Path(a.output).read_bytes()).hexdigest()
        for f in folders:
            own = result["provenance"]["races"][f.name]
            made = dict(result["provenance"], straightline_sha256=own["straightline.json"], cohorts_sha256=own["cohorts.json"])
            write(Path(a.per_race) / f.name / "targets.json",
                  dict(for_race(result, f.name), event_targets_sha256=event, provenance=made))


if __name__ == "__main__":
    main()
