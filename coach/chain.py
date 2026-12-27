"""What each boat did, end to end: straight parts on port or starboard, tacks, gybes and roundings.

The one record of a boat's race. It holds no comparison and no opinion, so everything that compares boats
is made from it. In every leg the pieces cover the time from one mark to the next exactly once.

A piece is named by race, boat and start time, so finding a missed turn never renames the pieces after it.
"""
from collections import defaultdict
import json
from math import isfinite
from pathlib import Path

from .gate import digest
from .tacks import sailing

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "chain-defaults.json"
SCHEMA, METHOD = "chain-1", "boat-chain-1"
TURN_MISSED = ("same side after a turn", "changed side without a turn", "a turn the GPS does not settle")
KINDS = {"tack": "tack", "gybe": "gybe", "mark_rounding": "rounding"}


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "chain-config-1":
        raise ValueError("invalid chain configuration schema")
    share = cfg["minimum_known_share"]
    if type(share) not in (int, float) or not isfinite(share) or not .5 < share <= 1:
        raise ValueError("the share of a piece on one side must be above a half")
    return cfg, digest(path or DEFAULTS)


def side_of(parts, a, b):
    """(the side sailed most in [a, b], how much of the time it was known to be that side)."""
    held = dict(port=0, starboard=0)
    for start, end, part, *_ in parts:
        over = min(end, b) - max(start, a)
        if over > 0 and part in held:
            held[part] += over
    side = max(held, key=lambda k: (held[k], k))
    return (side, held[side] / (b - a)) if held[side] else (None, 0.0)


def link(parts, turns, sided, cfg):
    """One leg as pieces from its first moment to its last. `turns` are (start, end, kind, id)."""
    begin, end = parts[0][0], parts[-1][1]
    out, at = [], begin

    def straight(a, b):
        side, share = side_of(parts, a, b) if sided else (None, None)
        out.append(dict(kind="straight", side=side, start_us=a, end_us=b, known_share=share, maneuver_id=None))

    for a, b, kind, name in sorted(turns):
        a, b = max(a, at), min(b, end)
        if b <= a:
            continue
        if a > at:
            straight(at, a)
        out.append(dict(kind=kind, side=None, start_us=a, end_us=b, known_share=None, maneuver_id=name))
        at = b
    if at < end:
        straight(at, end)
    last = turned = None
    for p in out:                                    # port and starboard must alternate; a break is a doubt
        doubts = []
        if p["kind"] in ("tack", "gybe"):
            turned = p
        elif p["kind"] == "straight" and sided:
            if p["side"] is None:
                doubts.append("side not known")
            elif p["known_share"] < cfg["minimum_known_share"]:
                doubts.append("side not clear")
            if last and p["side"] and last["side"] and (p["side"] == last["side"]) == (turned is not None):
                doubts.append(TURN_MISSED[0 if turned else 1])
            last, turned = p, None
        p["doubts"] = doubts
    return out


def check(pieces, begin, end):
    """The promise every reader relies on."""
    if (not pieces or pieces[0]["start_us"] != begin or pieces[-1]["end_us"] != end
            or any(p["end_us"] <= p["start_us"] for p in pieces)
            or any(p["end_us"] != q["start_us"] for p, q in zip(pieces, pieces[1:]))):
        raise ValueError("pieces do not cover the leg exactly once")


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    turns, unsettled = defaultdict(list), defaultdict(list)
    for m in maneuvers["maneuvers"]:
        if m["type"] in KINDS and m["phases"]:
            x = m["phases"]["execution"]
            turns[m["sail"]].append((x["start_us"], x["end_us"], KINDS[m["type"]], m["id"]))
        elif m["type"] == "unresolved_turn":
            unsettled[m["sail"]].append((m["start_us"], m["end_us"]))
    rows = []
    for leg in sorted(work):
        label = refs[leg]["turn_label"]
        for boat, node, parts, _ in work[leg]:
            begin, end = parts[0][0], parts[-1][1]
            here = [t for t in turns[boat["sail"]] if t[0] < end and t[1] > begin]
            pieces = link(parts, here, bool(label), cfg)
            check(pieces, begin, end)
            number = 0
            for p in pieces:
                number += p["kind"] in ("tack", "gybe")
                if label and p["kind"] == "straight" and any(a < p["end_us"] and b > p["start_us"] for a, b in unsettled[boat["sail"]]):
                    p["doubts"].append(TURN_MISSED[2])
                rows.append(dict(id=f"{boat['id']}/piece/{p['start_us']}", sail=boat["sail"], source_id=boat["source_id"], leg=leg,
                                 leg_id=node["id"], sailing={"tack": "beat", "gybe": "run"}.get(label, "reach"),
                                 turn=number if p["kind"] in ("tack", "gybe") else None, after_turn=number, **p))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=["Port and starboard come from the fleet's two courses over ground, not measured wind.",
                             "A turn is the time the boat was swinging. Slowing before it and speeding up after it are in the straight parts."],
                config=cfg, pieces=rows)
