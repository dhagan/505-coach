"""T22: straight-line speed, angle and progress on port and starboard, clear of maneuvers.

A boat is compared only with cohort boats on the same leg and the same tack in the
same minute, so wind and current shared by those boats largely cancel. A weaker tack
is named only when the difference is larger than its own uncertainty.
"""
import argparse
from collections import defaultdict
import json
from math import atan2, cos, degrees, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median

from .gate import SEC, build_paths, digest
from .gate import read_config as read_gate_config
from .legs import full_course, sailed, write_private
from .storage_benchmark import load_observations
from .tacks import read_config as read_tacks_config
from .tacks import sailing, split_tacks

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "straightline-defaults.json"
SCHEMA = "straightline-1"
METHOD = "same-minute-same-tack-1"
KINDS = {"tack": "beat", "gybe": "run"}
SIDES = ("port", "starboard")
COHORTS = ("race", "overall")
MEASURES = ("speed_mps", "angle_deg", "progress_mps")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if (set(cfg) != set(json.loads(DEFAULTS.read_text())) or
            cfg["schema_version"] != "straightline-config-1"):
        raise ValueError("invalid straight-line configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("straight-line thresholds must be positive numbers")
    if cfg["block_minimum_support_s"] > cfg["block_s"] or cfg["minimum_tacks_per_side"] < 2:
        raise ValueError("straight-line threshold out of range")
    return cfg, digest(path or DEFAULTS)


def measure(parts, kind, to_mark):
    """Totals for pieces of one side. `to_mark` is the leg line's angle from the leg axis."""
    seconds = sum(p[1] - p[0] for p in parts) / SEC
    metres = sum(p[4] for p in parts)
    ahead = sum(p[4] * cos(radians(p[3])) for p in parts)
    across = sum(p[4] * sin(radians(p[3])) for p in parts)
    off = abs(degrees(atan2(across, ahead)))
    return dict(seconds=seconds, metres=metres, speed_mps=metres / seconds,
                angle_deg=off if kind == "beat" else 180 - off, progress_mps=ahead / seconds,
                toward_mark_mps=sum(p[4] * cos(radians(p[3] - to_mark)) for p in parts) / seconds)


def blocks(path, leg, kind, to_mark, parts, clear, tacks_cfg, cfg):
    """Clear sailing on one leg cut at fixed UTC minutes, one record per tack and minute."""
    size, found = cfg["block_s"] * SEC, defaultdict(list)
    for number, tack in enumerate(split_tacks(parts, tacks_cfg), 1):
        for p in tack:
            if p[:2] in clear:
                found[number, p[2], (p[0] + p[1]) // 2 // size].append(p)
    out = []
    for (number, side, slot), mine in sorted(found.items()):
        if sum(p[1] - p[0] for p in mine) < cfg["block_minimum_support_s"] * SEC:
            continue
        a, b = mine[0][0], mine[-1][1]
        out.append(dict(leg=leg, tack=number, side=side, slot=slot, start_us=a, end_us=b,
                        ordinals=[path.at(a)[1][0], path.at(b)[1][-1]],
                        supported_fraction=sailed(path, a, b)[1], **measure(mine, kind, to_mark)))
    return out


def mean_and_error(rows, key):
    """Time-weighted mean, and its standard error with whole tacks as the independent units.

    Minutes within one tack resemble each other, so counting them separately would
    make the result look more certain than it is.
    """
    total = sum(r["seconds"] for r in rows)
    mean = sum(r["seconds"] * r[key] for r in rows) / total
    groups = defaultdict(float)
    for r in rows:
        groups[r["leg"], r["tack"]] += r["seconds"] * (r[key] - mean)
    n = len(groups)
    return mean, sqrt(sum(g * g for g in groups.values()) * n / (n - 1)) / total if n > 1 else None


def compare(mine, peers, cfg):
    """This boat's blocks minus the median of peers in the same minute, leg and side."""
    out = []
    for b in mine:
        rivals = peers.get((b["leg"], b["side"], b["slot"]), [])
        if len(rivals) < cfg["minimum_peers"]:
            continue
        out.append(dict(leg=b["leg"], tack=b["tack"], side=b["side"], slot=b["slot"], seconds=b["seconds"],
                        block=b.get("block"), boats=[sail for sail, _ in rivals],
                        **{k: b[k] - median(r[k] for _, r in rivals) for k in MEASURES}))
    return out


def side_summary(rows):
    if not rows:
        return dict(blocks=0, tacks=0, seconds=0.0, boats=[])
    out = dict(blocks=len(rows), tacks=len({(r["leg"], r["tack"]) for r in rows}),
               seconds=sum(r["seconds"] for r in rows), boats=sorted({s for r in rows for s in r["boats"]}),
               progress_metres=sum(r["seconds"] * r["progress_mps"] for r in rows))
    for k in MEASURES:
        out[k], out[k.rsplit("_", 1)[0] + "_error"] = mean_and_error(rows, k)
    return out


def verdict(port, starboard, cfg):
    """Which tack loses more against the same boats, if the difference is clear."""
    out = dict(weaker=None, gap_mps=None, gap_error_mps=None)
    for name, s in (("port", port), ("starboard", starboard)):
        if s["blocks"] < cfg["minimum_blocks_per_side"] or s["tacks"] < cfg["minimum_tacks_per_side"]:
            return dict(out, status="unknown", reason=f"too little matched sailing on {name}")
    gap = port["progress_mps"] - starboard["progress_mps"]
    error = sqrt(port["progress_error"] ** 2 + starboard["progress_error"] ** 2)
    out.update(gap_mps=gap, gap_error_mps=error)
    if abs(gap) < cfg["minimum_gap_mps"] or abs(gap) < cfg["minimum_gap_in_errors"] * error:
        return dict(out, status="no_clear_difference", reason="the difference is small or no larger than its uncertainty")
    return dict(out, status="clear_difference", weaker="port" if gap < 0 else "starboard", reason=None)


def analyse(event_graph, maneuvers, cohorts, boats, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    kinds = {leg: KINDS.get(r["turn_label"]) for leg, r in refs.items()}
    by_boat, rows, turns = defaultdict(list), [], defaultdict(int)
    for m in maneuvers["maneuvers"]:
        if m.get("type") in KINDS and m["leg"]:
            turns[m["sail"], m["leg"]] += 1
    for leg in sorted(refs):
        if kinds[leg] is None:
            continue
        to_mark = (refs[leg]["leg_bearing_deg"] - refs[leg]["axis_deg"] + 180) % 360 - 180
        for boat, node, parts, clear in work[leg]:
            sail = boat["sail"]
            by_boat[sail] += blocks(boats[sail], leg, kinds[leg], to_mark, parts, clear, tacks_cfg, cfg)
            own = {side: [p for p in parts if p[2] == side and p[:2] in clear] for side in SIDES}
            rows.append(dict(sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"], kind=kinds[leg],
                             turns=turns[sail, leg],
                             **{side: measure(own[side], kinds[leg], to_mark) if own[side] else None for side in SIDES}))
    sources = {r["sail"]: r["source_id"] for r in rows}
    for number, b in enumerate(b for s in sorted(by_boat) for b in by_boat[s]):
        b["block"] = number                               # its place in `blocks`, so a comparison can name it
    members = {name: [m["tracker_sail"] for m in cohorts[name]] for name in COHORTS}
    index = {name: defaultdict(list) for name in COHORTS}
    for name in COHORTS:
        for sail in members[name]:
            for b in by_boat.get(sail, []):
                index[name][b["leg"], b["side"], b["slot"]].append((sail, b))
    typical = []
    for leg in sorted(n for n in kinds if kinds[n]):
        for name in COHORTS:
            for side in SIDES:
                seen = [r[side] for r in rows if r["leg"] == leg and r["sail"] in members[name] and r[side]]
                typical.append(dict(leg=leg, kind=kinds[leg], cohort=name, side=side, boats=len(seen),
                                    **{k: median(s[k] for s in seen) if seen else None
                                       for k in (*MEASURES, "toward_mark_mps")}))
    summaries = []
    for sail in sorted(by_boat):
        for kind in ("beat", "run"):
            mine = [b for b in by_boat[sail] if kinds[b["leg"]] == kind]
            if not mine:
                continue
            for name in COHORTS:
                peers = {k: [x for x in v if x[0] != sail] for k, v in index[name].items()}
                matched = compare(mine, peers, cfg)
                port, starboard = (side_summary([r for r in matched if r["side"] == s]) for s in SIDES)
                summaries.append(dict(sail=sail, source_id=sources[sail], blocks=[r["block"] for r in matched],
                                      kind=kind, cohort=name, port=port, starboard=starboard,
                                      own_seconds=sum(b["seconds"] for b in mine),
                                      result=verdict(port, starboard, cfg)))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Speeds and angles are over the ground. Wind differences across the course, and current that "
                    "differs between boats, remain in the comparison.",
                    "Angles are measured from one estimated wind direction per leg, so a shift changes the plain "
                    "figures; the same-minute comparison is less affected.",
                    "Progress is straight upwind or downwind on that estimate. It is not progress to the mark.",
                    "In Race 1, shuffling the tack labels still named a weaker tack for about 1 boat in 25, close to "
                    "how often a real one was named. Treat a named tack as a question, not a finding.",
                    "A difference between tacks is an observation. It does not say why."],
                config=cfg, cohorts=members, boat_legs=rows, typical=typical, comparisons=summaries,
                blocks=[dict(sail=s, source_id=sources[s], **{k: v for k, v in b.items() if k != "block"})
                        for s in sorted(by_boat) for b in by_boat[s]])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("event_graph", help="output of coach.legs")
    p.add_argument("maneuvers", help="output of coach.maneuvers for the same event graph")
    p.add_argument("cohorts", help="output of coach.cohorts for the same inventory")
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json", help="original course bytes, checked if the race is in config/races.json")
    p.add_argument("output")
    p.add_argument("--config")
    p.add_argument("--tacks-config")
    p.add_argument("--gate-config")
    a = p.parse_args()
    cfg, cfg_hash = read_config(a.config)
    tacks_cfg, tacks_hash = read_tacks_config(a.tacks_config)
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    event_graph, maneuvers, cohorts = (json.loads(Path(f).read_text(encoding="utf-8"))
                                       for f in (a.event_graph, a.maneuvers, a.cohorts))
    made, inventory = maneuvers["provenance"], digest(a.inventory)
    if ((made["event_graph_sha256"], made["inventory_sha256"], made["gate_config_sha256"]) !=
            (digest(a.event_graph), inventory, gate_hash)):
        raise ValueError("maneuvers were built from different inputs")
    if cohorts["provenance"]["inventory_sha256"] != inventory:
        raise ValueError("cohorts were built from a different inventory")
    course, _ = full_course(Path(a.course_json).read_bytes())
    boats, _ = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    result = analyse(event_graph, maneuvers, cohorts, boats, tacks_cfg, cfg)
    result["provenance"] = dict(event_graph_sha256=digest(a.event_graph), maneuvers_sha256=digest(a.maneuvers),
                                cohorts_sha256=digest(a.cohorts), inventory_sha256=inventory, config_sha256=cfg_hash,
                                tacks_config_sha256=tacks_hash, gate_config_sha256=gate_hash)
    write_private(a.output, result)


if __name__ == "__main__":
    main()
