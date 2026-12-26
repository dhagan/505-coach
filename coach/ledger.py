"""T41.01, T41.E16: where each leg's time went against the leaders, with no second counted twice.

The total for a leg is the one `timesplit` measured: our time less the average of the leaders'.
Tacks, gybes, mark roundings and overstanding each own a stretch of our track. A second already
owned is not given to anything else, and the loss is cut in proportion. Each cost is set against
what the same leaders lose at the same thing. Whatever is left is written down as unexplained,
so the parts always add up to the total.

A tack is priced in two parts that cannot overlap: how many more we did than they did, at their
usual cost, and how much slower each of ours was than their usual one.
"""
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import mean, stdev

from .lengths import BL, rate
from .gate import digest

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "ledger-defaults.json"
SCHEMA = "ledger-1"
METHOD = "owned-windows-with-remainder-1"
GROUPS = ("race", "overall")
# Fixed order. It settles exact ties, so the same race always reads the same.
KINDS = ("roundings", "overstood", "extra_tacks", "slow_tacks", "extra_gybes", "slow_gybes")
NEEDS = ("timesplit", "cohorts", "tacks")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "ledger-config-1":
        raise ValueError("invalid ledger configuration schema")
    if type(cfg["minimum_group"]) is not int or cfg["minimum_group"] < 2:
        raise ValueError("a ledger group needs at least two boats")
    if type(cfg["clear_errors"]) not in (int, float) or not isfinite(cfg["clear_errors"]) or cfg["clear_errors"] <= 0:
        raise ValueError("ledger thresholds must be positive numbers")
    return cfg, digest(path or DEFAULTS)


def free(window, owned):
    """The parts of `window` nobody owns yet."""
    left = [tuple(window)]
    for a, b in owned:
        left = [p for x, y in left for p in ((x, min(y, a)), (max(x, b), y)) if p[0] < p[1]]
    return left


def allocate(claims):
    """Give each second of our track to one claim. Earlier claims come first.

    A claim is a dict with `window_us`. Returned claims have `owned_us`, stretches that never overlap,
    and `share`, the part of the window kept.
    """
    owned, out = [], []
    for c in claims:
        a, b = c["window_us"]
        if a >= b:
            raise ValueError("a window must end after it starts")
        mine = free((a, b), owned)
        owned += mine
        out.append(dict(c, owned_us=[list(p) for p in mine], share=sum(y - x for x, y in mine) / (b - a)))
    return out


def average(values):
    """(mean, its standard error)."""
    return mean(values), stdev(values) / sqrt(len(values))


def rounding_pieces(row, passed):
    """A rounding cut at the marks, one piece for each leg it touches, or None where it cannot be cut."""
    first, last = row["controls"][0], row["controls"][-1]
    if passed.get(first) is None or passed.get(last) is None or last - first > 1:
        return None
    (a, b), t1, t2 = row["window_us"], passed[first], passed[last]
    into, away = row["lost_in_s"], row["lost_out_s"]
    metres = into * row["before_mps"], away * row["after_mps"]
    pieces = [(first, a, t1, into, metres[0]), (last + 1, t2, b, away, metres[1])]
    if last > first:
        pieces.insert(1, (last, t1, t2, row["lost_between_s"], row["lost_m"] - sum(metres)))
    return [p for p in pieces if p[1] < p[2]]


def own_claims(made, subject):
    """Every stretch of our track that a measured loss, or a turn that could not be measured, belongs to."""
    nodes = made.get("legs", {}).get("nodes", [])
    boat = next((n["id"] for n in nodes if n["type"] == "boat" and n["sail"] == subject), None)
    passed = {n["control"]: n["utc_us"] for n in nodes
              if n["type"] == "boundary_event" and n["id"].rsplit("/event/", 1)[0] == boat}
    claims, skipped = [], []
    for i, r in enumerate(made.get("roundings", {}).get("roundings", [])):
        if r["sail"] != subject:
            continue
        name = " and ".join(r["marks"])
        pieces = rounding_pieces(r, passed) if r["status"] == "measured" else None
        if pieces is None:
            skipped.append(dict(kind="roundings", label=name, legs=[r["controls"][0], r["controls"][-1] + 1],
                                reason=r.get("reason") or "the time at each mark is not known"))
            continue
        claims += [dict(kind="roundings", event=("roundings", i), label=name, leg=leg, window_us=[a, b], seconds=s, metres=m)
                   for leg, a, b, s, m in pieces]
    number = {}
    turns = [(i, t) for i, t in enumerate(made.get("turncost", {}).get("turns", [])) if t["sail"] == subject]
    for i, t in sorted(turns, key=lambda x: (x[1]["start_us"], x[0])):
        number[t["leg"], t["kind"]] = n = number.get((t["leg"], t["kind"]), 0) + 1
        known = t["status"] == "measured"
        claims.append(dict(kind=t["kind"], event=("turncost", i), label=f"{t['kind']} {n} on Leg {t['leg']}", leg=t["leg"],
                           window_us=list(t["window_us"]) if known else [t["start_us"], t["end_us"]],
                           seconds=t["lost_s"] if known else None, metres=t["lost_m"] if known else None))
        if not known:
            skipped.append(dict(kind=f"slow_{t['kind']}s", label=claims[-1]["label"], legs=[t["leg"]], reason=t["reason"]))
    for i, r in enumerate(made.get("laylines", {}).get("boat_legs", [])):
        if r["sail"] != subject:
            continue
        for t in r["tacks"]:
            if t["status"] == "overstood" and r["extra_m"] and r["extra_s"] is not None:
                claims.append(dict(kind="overstood", event=("laylines", i), label=f"tack {t['tack']} on Leg {r['leg']}",
                                   leg=r["leg"], window_us=[t["layline_us"], t["end_us"]],
                                   seconds=r["extra_s"] * t["extra_m"] / r["extra_m"], metres=t["extra_m"]))
    return allocate(claims), skipped


def baselines(made, peers, legs, cfg):
    """What the same leaders lose at each thing, or None where too few of them were measured."""
    enough = lambda v: average(v) if len(v) >= cfg["minimum_group"] else None
    out = dict(turn={}, count={}, rounding={}, overstood={})
    turns = [t for t in made.get("turncost", {}).get("turns", []) if t["sail"] in peers]
    for kind in ("tack", "gybe"):
        each = {}
        for t in turns:
            if t["kind"] == kind and t["status"] == "measured" and t["leg"] in legs:
                each.setdefault(t["sail"], []).append(t)
        seconds = enough([mean(t["lost_s"] for t in v) for v in each.values()])
        out["turn"][kind] = seconds and dict(seconds=seconds[0], error=seconds[1], boats=len(each),
                                             metres=mean(mean(t["lost_m"] for t in v) for v in each.values()))
        for leg, row in legs.items():
            counts = [sum(t["sail"] == s and t["leg"] == leg and t["kind"] == kind for t in turns) for s in row["boats"]]
            out["count"][leg, kind] = enough(counts)
    by_mark = {}
    for r in made.get("roundings", {}).get("roundings", []):
        if r["sail"] in peers and r["status"] == "measured":
            by_mark.setdefault(tuple(r["controls"]), []).append(r)
    for key, rows in by_mark.items():
        seconds = enough([r["lost_s"] for r in rows])
        out["rounding"][key] = seconds and dict(
            seconds=seconds[0], error=seconds[1], boats=len(rows), metres=mean(r["lost_m"] for r in rows),
            into=(mean(r["lost_in_s"] for r in rows), mean(r["lost_in_s"] * r["before_mps"] for r in rows)),
            away=(mean(r["lost_out_s"] for r in rows), mean(r["lost_out_s"] * r["after_mps"] for r in rows)))
    by_leg = {}
    for r in made.get("laylines", {}).get("boat_legs", []):
        if r["sail"] in peers and r["judged"] and r["extra_s"] is not None:
            by_leg.setdefault(r["leg"], []).append(r)
    for leg, rows in by_leg.items():
        seconds = enough([r["extra_s"] for r in rows])
        out["overstood"][leg] = seconds and dict(seconds=seconds[0], error=seconds[1], boats=len(rows),
                                                 metres=mean(r["extra_m"] for r in rows))
    return out


def rounding_noise(made, controls):
    """How far one rounding can be out, in seconds. Where one side was not measured, the worse known side stands in."""
    data = made["roundings"]
    own = next((m["noise_s"] for m in data["marks"] if m["controls"] == controls), None)
    if own is not None:
        return own
    known = [v["spread_s"] for v in data["noise"].values() if v["spread_s"] is not None]
    return sqrt(2) * max(known) if known else None


def price(made, claims, skipped, base, legs):
    """Every cost against the leaders' own, one row for each event, cut by leg."""
    events, skipped = [], list(skipped)
    leave = lambda kind, label, on, reason: skipped.append(dict(kind=kind, label=label, legs=on, reason=reason))
    grouped = {}
    for c in claims:
        if c["kind"] == "roundings":
            grouped.setdefault(c["event"], []).append(c)
    for (source, i), pieces in grouped.items():
        row = made["roundings"]["roundings"][i]
        usual, noise = base["rounding"].get(tuple(row["controls"])), rounding_noise(made, row["controls"])
        on = [p["leg"] for p in pieces]
        if usual is None or noise is None:
            leave("roundings", pieces[0]["label"], on, "too few leaders were measured at this mark" if usual is None else
                  "how far a rounding can be out is not known")
            continue
        parts = []
        for p in pieces:
            theirs = (usual["into"] if p["leg"] == row["controls"][0] else usual["away"] if p["leg"] == row["controls"][-1] + 1
                      else (usual["seconds"] - usual["into"][0] - usual["away"][0],
                            usual["metres"] - usual["into"][1] - usual["away"][1]))
            if p["leg"] in legs:
                parts.append(dict(leg=p["leg"], owned_us=p["owned_us"], seconds=p["share"] * (p["seconds"] - theirs[0]),
                                  metres=p["share"] * (p["metres"] - theirs[1])))
        if parts:
            events.append(dict(kind="roundings", label=pieces[0]["label"], source=[source, i], pieces=parts,
                               own_error=noise, base_error=usual["error"], whole=len(parts) == len(pieces)))
    for kind in ("tack", "gybe"):
        usual, mine = base["turn"][kind], [c for c in claims if c["kind"] == kind]
        spread = made.get("turncost", {}).get("noise", {}).get(kind, {}).get("spread_m")
        if usual is None:
            if mine:
                leave(f"slow_{kind}s", f"{kind}s", sorted({c["leg"] for c in mine}), "too few leaders were measured")
            continue
        for leg in legs:
            count = base["count"][leg, kind]
            here = [c for c in mine if c["leg"] == leg]
            if count and (here or count[0]):
                extra = sum(c["share"] for c in here) - count[0]
                events.append(dict(kind=f"extra_{kind}s", label=f"Leg {leg}", source=None, whole=True, ours=len(here), theirs=count[0],
                                   pieces=[dict(leg=leg, owned_us=[], seconds=extra * usual["seconds"], metres=extra * usual["metres"])],
                                   own_error=0.0, base_error=sqrt((count[1] * usual["seconds"]) ** 2 + (extra * usual["error"]) ** 2)))
            for c in here:
                if c["seconds"] is None:
                    continue
                row = made["turncost"]["turns"][c["event"][1]]
                pace = (row["before_mps"] + row["after_mps"]) / 2
                if spread is None:
                    leave(f"slow_{kind}s", c["label"], [leg], f"how far one {kind} can be out is not known")
                    continue
                events.append(dict(kind=f"slow_{kind}s", label=c["label"], source=list(c["event"]), whole=True,
                                   pieces=[dict(leg=leg, owned_us=c["owned_us"], seconds=c["share"] * (c["seconds"] - usual["seconds"]),
                                                metres=c["share"] * (c["metres"] - usual["metres"]))],
                                   own_error=spread / pace, base_error=usual["error"]))
    for i, r in enumerate(made.get("laylines", {}).get("boat_legs", [])):
        here = [c for c in claims if c["event"] == ("laylines", i)]
        if r["sail"] != made["subject"] or r["leg"] not in legs or not r["judged"]:
            continue
        usual = base["overstood"].get(r["leg"])
        if usual is None:
            if here:
                leave("overstood", f"Leg {r['leg']}", [r["leg"]], "too few leaders were measured")
            continue
        if here or usual["seconds"]:
            events.append(dict(kind="overstood", label=f"Leg {r['leg']}", source=["laylines", i], whole=True, own_error=0.0,
                               pieces=[dict(leg=r["leg"], owned_us=[w for c in here for w in c["owned_us"]],
                                            seconds=sum(c["share"] * c["seconds"] for c in here) - usual["seconds"],
                                            metres=sum(c["share"] * c["metres"] for c in here) - usual["metres"])],
                               base_error=usual["error"]))
    for e in events:
        e.update(seconds=sum(p["seconds"] for p in e["pieces"]), metres=sum(p["metres"] for p in e["pieces"]))
    return events, skipped


def rank(events, cfg, pace=None):
    """One row for each kind of mistake, most boat lengths first. Ties go by the fixed order of KINDS."""
    out = []

    def far(pieces, measured):
        m = made_good(((p["leg"], p["seconds"]) for p in pieces), pace or {})
        return measured if m is None else m
    for kind in KINDS:
        mine = [e for e in events if e["kind"] == kind]
        if not mine:
            continue
        # Our own readings scatter separately. An error in the leaders' usual cost is the same in every one.
        error = sqrt(sum(e["own_error"] ** 2 for e in mine) + sum(e["base_error"] for e in mine) ** 2)
        seconds, worst = sum(e["seconds"] for e in mine), max(mine, key=lambda e: far(e["pieces"], e["metres"]))
        out.append(dict(kind=kind, seconds=seconds, made_good_m=made_good(((p["leg"], p["seconds"]) for e in mine for p in e["pieces"]), pace or {}),
                        metres=sum(e["metres"] for e in mine), error=error, events=len(mine),
                        worst=dict(label=worst["label"], seconds=worst["seconds"]),
                        clear=seconds > 0 and seconds >= cfg["clear_errors"] * error))
    return sorted(out, key=lambda r: -lost(r))


def lost(row):
    """Metres lost: ground made good at our own rate, or as measured where a leg gave no rate."""
    return row["metres"] if row.get("made_good_m") is None else row["made_good_m"]


def made_good(pieces, pace):
    """(leg, seconds) pairs as metres made good at our own rate on each leg; None when a leg has no rate."""
    pieces = list(pieces)
    return None if any(pace.get(leg) is None for leg, _ in pieces) else sum(s * pace[leg] for leg, s in pieces)


def against(made, name, claims, skipped, cfg):
    """The ledger against one group of leaders."""
    subject = made["subject"]
    legs = {r["leg"]: r for r in made["timesplit"]["boat_legs"]
            if r["sail"] == subject and r["group"] == name and len(r.get("boats", [])) >= cfg["minimum_group"]}
    kinds = {x["leg"]: x["kind"] for x in made["tacks"]["legs"]}
    members = [m["tracker_sail"] for m in made["cohorts"].get(name, [])]
    base = baselines(made, set(members) - {subject, None}, legs, cfg)
    events, left = price(made, claims, skipped, base, legs)
    pace = {leg: rate(made.get("places"), subject, leg) for leg in legs}
    rows = []
    for leg in sorted(legs):
        gap = legs[leg]["gap_s"]
        explained = sum(p["seconds"] for e in events for p in e["pieces"] if p["leg"] == leg)
        rows.append(dict(leg=leg, kind=kinds.get(leg), boats=len(legs[leg]["boats"]), gap_s=gap, explained_s=explained,
                         unexplained_s=gap - explained, made_good_mps=pace[leg]))
    total = lambda key, only=None: sum(r[key] for r in rows if only in (None, r["kind"]))
    far = lambda key, only=None: made_good(((r["leg"], r[key]) for r in rows if only in (None, r["kind"])), pace)
    return dict(group=name, members=len(members), legs=rows, legs_without_total=sorted(set(kinds) - set(legs)),
                gap_s=total("gap_s"), explained_s=total("explained_s"), unexplained_s=total("unexplained_s"),
                unexplained_by_kind={k: total("unexplained_s", k) if any(r["kind"] == k for r in rows) else None
                                     for k in ("beat", "run")},
                gap_m=far("gap_s"), explained_m=far("explained_s"), unexplained_m=far("unexplained_s"),
                unexplained_m_by_kind={k: far("unexplained_s", k) if any(r["kind"] == k for r in rows) else None
                                       for k in ("beat", "run")},
                ranked=rank(events, cfg, pace), events=events, not_compared=left)


def analyse(made, subject, cfg):
    """`made` is {analysis: output} for one race. Nothing is read or changed on disk."""
    lacking = [k for k in NEEDS if k not in made]
    if lacking:
        return dict(schema_version=SCHEMA, subject=subject, groups={}, missing=lacking)
    made = dict(made, subject=subject)
    claims, skipped = own_claims(made, subject)
    clipped = [dict(label=c["label"], kind=c["kind"], seconds=(1 - c["share"]) * c["seconds"])
               for c in claims if c["share"] < 1 and c["seconds"] is not None]
    groups = {g: against(made, g, claims, skipped, cfg) for g in GROUPS}
    return dict(schema_version=SCHEMA, method=METHOD, subject=subject, config=cfg, missing=[], clipped=clipped,
                groups={g: r for g, r in groups.items() if r["legs"]})


def mistakes(group):
    """The clear mistakes that share the top cost, to the nearest boat length. Usually one, or none."""
    clear = [r for r in group["ranked"] if r["clear"] and lost(r) > 0]
    return [r for r in clear if round(lost(r) / BL) == round(lost(clear[0]) / BL)] if clear else []
