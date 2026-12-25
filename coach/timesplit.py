"""T24: was it turns, extra distance or speed that cost time on each leg, against the top boats?

A leg's time is the time lost in turns plus distance divided by speed. Set beside one other
boat, those three differences add up exactly to the difference in leg time.
"""
import argparse
from collections import defaultdict
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import mean, stdev

from .gate import digest
from .legs import SCHEMA as LEGS_SCHEMA, write_private
from .turncost import SCHEMA as TURNCOST_SCHEMA

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "timesplit-defaults.json"
SCHEMA = "timesplit-1"
METHOD = "pairwise-exact-split-1"
COHORTS = ("race", "overall")
PARTS = ("turns", "distance", "speed")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "timesplit-config-1":
        raise ValueError("invalid time-split configuration schema")
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("time-split thresholds must be positive numbers")
    if cfg["minimum_coverage"] > 1 or type(cfg["minimum_group"]) is not int or cfg["minimum_group"] < 2:
        raise ValueError("time-split threshold out of range")
    return cfg, digest(path or DEFAULTS)


def split(me, other):
    """Seconds `me` took longer than `other`, by cause. The order of the two only changes the sign."""
    a, b = ((x["elapsed_s"] - x["turns_s"]) / x["metres"] for x in (me, other))      # seconds per metre between turns
    return dict(turns=me["turns_s"] - other["turns_s"],
                distance=(me["metres"] - other["metres"]) * (a + b) / 2,
                speed=(a - b) * (me["metres"] + other["metres"]) / 2)


def average(values, cfg):
    error = stdev(values) / sqrt(len(values))
    return dict(seconds=mean(values), error=error, clear=abs(mean(values)) >= cfg["clear_errors"] * error > 0)


def analyse(event_graph, turncost, cohorts, cfg):
    if event_graph["schema_version"] != LEGS_SCHEMA or turncost["schema_version"] != TURNCOST_SCHEMA:
        raise ValueError("unexpected input schema")
    boats = {n["id"]: n for n in event_graph["nodes"] if n["type"] == "boat"}
    turns = defaultdict(list)
    for t in turncost["turns"]:
        turns[t["leg_id"]].append(t["lost_s"] if t["status"] == "measured" else None)
    legs = defaultdict(dict)
    for n in event_graph["nodes"]:
        if n["type"] != "leg":
            continue
        boat, found = boats[n["id"].rsplit("/leg/", 1)[0]], turns[n["id"]]
        known = [t for t in found if t is not None]
        ok = n["elapsed_s"] is not None and (n["supported_fraction"] or 0) >= cfg["minimum_coverage"]
        ok = ok and n["supported_distance_m"] > 0 and n["elapsed_s"] > sum(known)
        legs[n["leg"]][boat["sail"]] = dict(
            source_id=boat["source_id"], leg_id=n["id"], elapsed_s=n["elapsed_s"], metres=n["supported_distance_m"],
            turns_s=sum(known), turns=len(found), unmeasured_turns=len(found) - len(known), supported=ok)
    members, rows = {n: {m["tracker_sail"] for m in cohorts[n]} for n in COHORTS}, []
    for leg in sorted(legs):
        for sail, me in sorted(legs[leg].items()):
            if not me["supported"]:
                continue
            for name in COHORTS:
                others = {s: x for s, x in sorted(legs[leg].items()) if s in members[name] and s != sail and x["supported"]}
                if len(others) < cfg["minimum_group"]:
                    continue
                pairs = [split(me, x) for x in others.values()]
                gap = mean(me["elapsed_s"] - x["elapsed_s"] for x in others.values())
                rows.append(dict(
                    sail=sail, source_id=me["source_id"], leg=leg, leg_id=me["leg_id"], group=name, boats=list(others),
                    gap_s=gap, further_m=mean(me["metres"] - x["metres"] for x in others.values()),
                    parts={p: average([x[p] for x in pairs], cfg) for p in PARTS},
                    turns=me["turns"], unmeasured_turns=me["unmeasured_turns"],
                    others_unmeasured=sum(x["unmeasured_turns"] for x in others.values())))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Sailing low and fast shows up as extra distance and better speed. The two belong together: "
                    "look at their sum before changing either.",
                    "Boats sailed each leg at different times, so some of the difference is wind and tide, not sailing.",
                    "Turns that could not be measured, and turns inside a mark rounding, are counted under speed and distance."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS}, boat_legs=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("event_graph", "turncost", "cohorts", "output"):
        p.add_argument(name)
    p.add_argument("--config")
    a = p.parse_args()
    cfg, config_sha = read_config(a.config)
    graph, turncost, cohorts = (json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.event_graph, a.turncost, a.cohorts))
    hashes = dict(event_graph_sha256=digest(a.event_graph), cohorts_sha256=digest(a.cohorts))
    if any(turncost["provenance"][k] != v for k, v in hashes.items()):
        raise ValueError("turn costs were built from a different event graph or cohorts")
    result = analyse(graph, turncost, cohorts, cfg)
    result["provenance"] = dict(hashes, turncost_sha256=digest(a.turncost), config_sha256=config_sha)
    write_private(a.output, result)


if __name__ == "__main__":
    main()
