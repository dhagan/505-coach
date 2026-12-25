"""T31: whether a boat held its straight-line speed through a leg, and its best speed held for 10 to 60 s.

Each boat is compared with rivals on the same tack, in the same half minute and the
same third of the leg. The same rivals are used early and late, so neither a wind
change shared by those boats nor a change of company looks like fading.
"""
from bisect import bisect_right
from collections import defaultdict
import json
from math import cos, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median, variance

from .gate import SEC, digest, dot, norm, sub
from .race_inputs import run
from .tacks import sailing

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "heldspeed-defaults.json"
SCHEMA = "heldspeed-1"
METHOD = "same-rivals-early-late-1"
COHORTS = ("race", "overall")
KINDS = {"tack": "beat", "gybe": "run"}
STAGES = ("early", "middle", "late")
MEASURES = ("speed_mps", "progress_mps")
HELD = (10, 20, 30, 60)


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "heldspeed-config-1":
        raise ValueError("invalid held-speed configuration schema")
    for key, val in cfg.items():
        if key != "schema_version" and (type(val) not in (int, float) or not isfinite(val) or val <= 0):
            raise ValueError("held-speed thresholds must be positive numbers")
    if (cfg["block_minimum_support_s"] > cfg["block_s"] or cfg["minimum_blocks"] < 2 or
            any(type(cfg[k]) is not int for k in ("minimum_peers", "minimum_blocks", "minimum_edges", "minimum_group"))):
        raise ValueError("held-speed threshold out of range")
    return cfg, digest(path or DEFAULTS)


def held(path, a, b, seconds, edges, pick=max):
    """Fastest (or slowest, with pick=min) mean speed over exactly `seconds` inside [a, b].

    Every fix interval touched must be supported and no longer than seconds / edges,
    so a figure never rests on fewer than about `edges` intervals. Distance is linear
    between fixes, so the extreme always has one end on a fix.
    """
    need, longest = round(seconds * SEC), seconds * SEC / edges
    out = dict(speed_mps=None, start_us=None, ordinals=None, reason=None)
    if b - a < need:
        return dict(out, reason="the leg is shorter than this")
    knots = [a, *path.knots(a, b), b]
    runs = [[knots[0]]]
    for x, y in zip(knots, knots[1:]):
        k = bisect_right(path.times, x)
        good = path.covers(x, y) and path.times[k] - path.times[k - 1] <= longest
        if good:
            runs[-1].append(y)
        else:
            runs.append([y])
    found = []
    for t in runs:
        if t[-1] - t[0] < need:
            continue
        far, points = [0.0], [path.at(x)[0] for x in t]
        for p, q in zip(points, points[1:]):
            far.append(far[-1] + norm(sub(q, p)))

        def gone(x):
            k = min(bisect_right(t, x), len(t) - 1)
            return far[k - 1] + (far[k] - far[k - 1]) * (x - t[k - 1]) / (t[k] - t[k - 1])

        starts = {x for x in t if x + need <= t[-1]} | {x - need for x in t if x - need >= t[0]}
        found += [((gone(x + need) - gone(x)) / seconds, x) for x in sorted(starts)]
    if not found:
        return dict(out, reason="GPS fixes are missing or too far apart")
    best = pick(v for v, _ in found)
    start = next(x for v, x in found if v == best)
    return dict(out, speed_mps=best, start_us=start,
                ordinals=[path.at(start)[1][0], path.at(start + need)[1][-1]])


def blocks(path, parts, clear, ahead, low, high, cfg):
    """Clear sailing cut at fixed clock times: {(side, slot): totals and third of the leg}."""
    size, found = cfg["block_s"] * SEC, defaultdict(list)
    for p in parts:
        if p[:2] in clear:
            found[p[2], (p[0] + p[1]) // 2 // size].append(p)
    out = {}
    for key, mine in sorted(found.items()):
        seconds = sum(p[1] - p[0] for p in mine) / SEC
        if seconds < cfg["block_minimum_support_s"]:
            continue
        ends = [(path.at(p[0])[0], path.at(p[1])[0]) for p in mine]
        middle = sum((p[1] - p[0]) / SEC * (dot(x, ahead) + dot(y, ahead)) / 2 for p, (x, y) in zip(mine, ends)) / seconds
        out[key] = dict(stage=min(2, max(0, int(3 * (middle - low) / (high - low)))), seconds=seconds,
                        speed_mps=sum(p[4] for p in mine) / seconds,
                        progress_mps=sum(dot(sub(y, x), ahead) for x, y in ends) / seconds)
    return out


def own_stages(mine):
    out = []
    for k, name in enumerate(STAGES):
        rows = [b for b in mine.values() if b["stage"] == k]
        total = sum(b["seconds"] for b in rows)
        out.append(dict(stage=name, seconds=total, **{m: sum(b["seconds"] * b[m] for b in rows) / total if total else None
                                                      for m in MEASURES}))
    return out


def paired(mine, theirs, cfg):
    """{stage: (matched seconds, difference in each measure)} against one rival, where there is enough."""
    out = {}
    for k in range(3):
        rows = [(min(b["seconds"], r["seconds"]), b, r) for key, b in mine.items()
                if b["stage"] == k and (r := theirs.get(key)) and r["stage"] == k]
        total = sum(w for w, _, _ in rows)
        if total >= cfg["minimum_matched_s"]:
            out[k] = total, {m: sum(w * (b[m] - r[m]) for w, b, r in rows) / total for m in MEASURES}
    return out


def fade(mine, rivals, cfg):
    """Change from early to late against the same rivals. Minus means the boat lost ground to them."""
    out = dict(status="unknown", reason=None, boats=[], stages=None, fade=None, error=None, result=None,
               rivals_agreeing=None)
    pairs = {s: p for s, b in sorted(rivals.items()) if {0, 2} <= set(p := paired(mine, b, cfg))}
    out["boats"] = sorted(pairs)
    if len(pairs) < cfg["minimum_peers"]:
        return dict(out, reason="too few of the same boats were on the same tack nearby both early and late")
    # Uncertainty: how much this boat's own half minutes scatter about these rivals.
    scatter = {k: defaultdict(list) for k in (0, 2)}
    for key, b in mine.items():
        near = [r for s in pairs if (r := rivals[s].get(key)) and r["stage"] == b["stage"]]
        if b["stage"] in scatter and near:
            for m in MEASURES:
                scatter[b["stage"]][m].append(b[m] - median(r[m] for r in near))
    if min(len(x[MEASURES[0]]) for x in scatter.values()) < cfg["minimum_blocks"]:
        return dict(out, reason="too little matched straight sailing early or late")
    stages = []
    for k, name in enumerate(STAGES):
        seen = [p[k] for p in pairs.values() if k in p]
        enough = len(seen) >= cfg["minimum_peers"]
        stages.append(dict(stage=name, boats=len(seen), matched_s=median(s for s, _ in seen) if enough else None,
                           **{m: median(d[m] for _, d in seen) if enough else None for m in MEASURES}))
    change = {m: [p[2][1][m] - p[0][1][m] for p in pairs.values()] for m in MEASURES}
    size = {m: median(v) for m, v in change.items()}
    error = {m: sqrt(sum(variance(x[m]) / len(x[m]) for x in scatter.values())) for m in MEASURES}
    result = {m: "no_clear_change" if abs(size[m]) < max(cfg["minimum_fade_mps"], cfg["minimum_fade_in_errors"] * error[m])
              else "faded" if size[m] < 0 else "gained" for m in MEASURES}
    return dict(out, status="compared", stages=stages, fade=size, error=error, result=result,
                rivals_agreeing={m: sum(v * size[m] > 0 for v in change[m]) for m in MEASURES})


def analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg):
    refs, work = sailing(event_graph, maneuvers, boats, tacks_cfg)
    nodes = {n["id"]: n for n in event_graph["nodes"]}
    members = {n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS}
    groups = dict(fleet=sorted(boats), **members)
    rows, typical = [], []
    for leg in sorted(refs):
        kind, cut = KINDS.get(refs[leg]["turn_label"]), {}
        spans = {b["sail"]: tuple(nodes[f"{b['id']}/event/{k}"]["utc_us"] for k in (leg - 1, leg)) for b, *_ in work[leg]}
        ends = [(p[0], q[0]) for s, (a, b) in spans.items() if (p := boats[s].at(a)) and (q := boats[s].at(b))]
        if kind and ends:
            # Thirds are of the distance up or down the wind, the same for every boat.
            angle = radians(refs[leg]["axis_deg"])
            ahead = sin(angle), cos(angle)
            low, high = (median(dot(e[i], ahead) for e in ends) for i in (0, 1))
            if high > low:
                cut = {b["sail"]: blocks(boats[b["sail"]], parts, clear, ahead, low, high, cfg)
                       for b, _, parts, clear in work[leg]}
        found = []
        for boat, node, _, _ in work[leg]:
            sail = boat["sail"]
            a, b = spans[sail]
            row = dict(sail=sail, source_id=boat["source_id"], leg=leg, leg_id=node["id"], kind=kind,
                       best=[dict(seconds=s, **held(boats[sail], a, b, s, cfg["minimum_edges"])) for s in HELD],
                       stages=None, against=None,
                       reason=None if cut else "the leg is too short or one-sided to compare early with late")
            if cut:
                row.update(stages=own_stages(cut[sail]),
                           against={g: fade(cut[sail], {s: cut[s] for s in names if s != sail and s in cut}, cfg)
                                    for g, names in groups.items()})
            found.append(row)
        rows += found
        for g, names in groups.items():
            seen = [r for r in found if r["sail"] in names]
            middle = lambda xs: median(xs) if len(xs := [x for x in xs if x is not None]) >= cfg["minimum_group"] else None
            typical.append(dict(
                leg=leg, kind=kind, group=g, boats=sorted(r["sail"] for r in seen),
                best=[dict(seconds=s, speed_mps=middle([r["best"][i]["speed_mps"] for r in seen]),
                           boats=sum(r["best"][i]["speed_mps"] is not None for r in seen)) for i, s in enumerate(HELD)],
                stages=[dict(stage=name, **{m: middle([r["stages"][k][m] for r in seen]) for m in MEASURES})
                        for k, name in enumerate(STAGES)] if cut else None))
    return dict(schema_version=SCHEMA, method=METHOD, race=event_graph["race"], review_status="unreviewed",
                limitations=[
                    "Speeds are over the ground, so current is included.",
                    "Only straight sailing on the same tack, in the same half minute and the same third of the leg, is "
                    "compared. A gust or a wind change that reached only some of the boats remains.",
                    "The top boats were chosen by their results, so an ordinary boat tends to look as if it faded against "
                    "them. The whole fleet is the fairer test.",
                    "The comparison says whether a boat lost speed against these rivals. It does not say why.",
                    "Best held speeds pick out the most favourable moment, so they show gusts and waves as well as "
                    "sailing, and lean slightly high because of GPS error."],
                config=cfg, cohorts=members, typical=typical, boat_legs=rows)


if __name__ == "__main__":
    run(__doc__, read_config, analyse)
