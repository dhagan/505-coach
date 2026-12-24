"""T27: how each boat answered the wind shifts that coach.tacks could support."""
import argparse
import json
from math import isfinite
from pathlib import Path
from statistics import median

from .gate import SEC, digest
from .tacks import SCHEMA as TACKS_SCHEMA

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "shifts-defaults.json"
SCHEMA = "shifts-1"
METHOD = "header-wait-1"
COHORTS = ("race", "overall")


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "shifts-config-1":
        raise ValueError("invalid shift configuration schema")
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("shift thresholds must be positive numbers")
    if cfg["drift_share"] > 1:
        raise ValueError("drift share cannot be more than 1")
    return cfg, digest(path or DEFAULTS)


def pattern(points, cfg):
    """Was it one slow drift, or swings? From a straight line through the fleet's wind estimate."""
    ts, ys = [p["utc_us"] / SEC for p in points], [p["axis_offset_deg"] for p in points]
    mt, my = sum(ts) / len(ts), sum(ys) / len(ys)
    slope = sum((t - mt) * (y - my) for t, y in zip(ts, ys)) / sum((t - mt) ** 2 for t in ts)
    total = sum((y - my) ** 2 for y in ys)
    left = sum((y - my - slope * (t - mt)) ** 2 for t, y in zip(ts, ys))
    share, drift = 1 - left / total if total else 0.0, slope * (ts[-1] - ts[0])
    return dict(drift_deg=drift, drift_share=share, swing_deg=(left / len(ys)) ** .5, minutes=(ts[-1] - ts[0]) / 60,
                kind="drift" if abs(drift) >= cfg["minimum_drift_deg"] and share >= cfg["drift_share"] else "mixed")


def answers(tacks, cfg):
    """Each tack that met a header, and each change of tack, for one boat's beat.

    The wait runs from the first header on a tack until that tack ended.
    """
    spells, turns = [], []
    for n, t in enumerate(tacks):
        last = n == len(tacks) - 1
        if t["state_seconds"]["header"] >= cfg["minimum_header_s"]:
            onset = next(a for a, _, state in t["segments"] if state == "header")
            ending = t["segments"][-1][2]
            spells.append(dict(tack=t["tack"], side=t["side"], start_us=onset, end_us=t["end_us"],
                               wait_s=(t["end_us"] - onset) / SEC, headed_s=t["state_seconds"]["header"],
                               ended="mark" if last else "tacked" if ending == "header" else "unknown"
                               if ending == "unknown" else "header_ended"))
        if not last:
            turns.append(dict(tack=t["tack"], utc_us=t["end_us"], onto=tacks[n + 1]["segments"][0][2]))
    return spells, turns


def analyse(tacks, cohorts, cfg):
    if tacks["schema_version"] != TACKS_SCHEMA:
        raise ValueError("unexpected tacks schema")
    legs, rows, typical = [], [], []
    for leg in tacks["legs"]:
        if leg["kind"] != "beat":
            continue
        ok = leg["shift"]["status"] == "supported"
        legs.append(dict(leg=leg["leg"], status="supported" if ok else "unsupported",
                         reason=leg["shift"]["reason"], wind=pattern(leg["shift"]["points"], cfg) if ok else None))
        if not ok:
            continue
        found = []
        for b in (b for b in tacks["boat_legs"] if b["leg"] == leg["leg"] and b["tacks"]):
            spells, turns = answers(b["tacks"], cfg)
            states = {s: sum(t["state_seconds"][s] for t in b["tacks"]) for s in ("header", "lift", "average")}
            known = sum(states.values())
            found.append(dict(sail=b["sail"], source_id=b["source_id"], leg=leg["leg"], leg_id=b["leg_id"],
                              header_share=states["header"] / known if known else None,
                              lift_share=states["lift"] / known if known else None, spells=spells, turns=turns))
        rows += found
        for name in ("fleet", *COHORTS):
            names = None if name == "fleet" else {m["tracker_sail"] for m in cohorts[name]}
            seen = [r for r in found if names is None or r["sail"] in names]
            tacked = [s["wait_s"] for r in seen for s in r["spells"] if s["ended"] == "tacked"]
            middle = lambda k: median(x) if len(x := [r[k] for r in seen if r[k] is not None]) >= cfg["minimum_group"] else None
            onto = [t["onto"] for r in seen for t in r["turns"]]
            typical.append(dict(leg=leg["leg"], group=name, boats=sorted(r["sail"] for r in seen),
                                spells=sum(len(r["spells"]) for r in seen), tacked=len(tacked),
                                wait_s=median(tacked) if len(tacked) >= cfg["minimum_spells"] else None,
                                header_share=middle("header_share"), lift_share=middle("lift_share"),
                                onto={s: onto.count(s) for s in ("lift", "average", "header", "unknown")}))
    return dict(schema_version=SCHEMA, method=METHOD, race=tacks["race"], review_status="unreviewed",
                limitations=[
                    "Headers and lifts are judged against each boat's average wind over the whole beat, "
                    "which nobody on the water could have known at the time.",
                    "The wind is estimated from the fleet's courses over the ground, so a change in the tide looks the same.",
                    "A long wait on a header is not proof of a mistake. Other boats, the layline or the tide may explain it."],
                config=cfg, cohorts={n: [m["tracker_sail"] for m in cohorts[n]] for n in COHORTS},
                legs=legs, typical=typical, boat_legs=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tacks")
    p.add_argument("cohorts")
    p.add_argument("output")
    p.add_argument("--config")
    a = p.parse_args()
    cfg, config_sha = read_config(a.config)
    tacks, cohorts = (json.loads(Path(f).read_bytes()) for f in (a.tacks, a.cohorts))
    result = analyse(tacks, cohorts, cfg)
    result["provenance"] = dict(tacks_sha256=digest(a.tacks), cohorts_sha256=digest(a.cohorts), config_sha256=config_sha)
    Path(a.output).write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
