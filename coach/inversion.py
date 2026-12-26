"""T44.H1, T44.01: which races were inverted, with the overall leaders far down the fleet.

A race is inverted when five or more of the overall leaders finished more than ten places
below their own average over the event (specification, line 17). Exactly ten does not count.
The published place is used where there is one, and the GPS finish order where there is not.
A leader with no finish is never given a place: it is reported, and where enough are missing
to change the answer the race is left unresolved.
"""
import json
from pathlib import Path

from .gate import digest

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "inversion-defaults.json"
SCHEMA = "inversion-1"
INVERTED, NORMAL, UNRESOLVED = "inverted", "not_inverted", "unresolved"


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "inversion-config-1":
        raise ValueError("invalid inversion configuration schema")
    if any(type(cfg[k]) is not int or cfg[k] < 1 for k in ("leaders_needed", "places_below_average")):
        raise ValueError("inversion limits must be positive whole numbers")
    return cfg, digest(path or DEFAULTS)


def finish(member):
    """(place or None, where it came from) for one boat in one race."""
    if member.get("race_rank") is not None:
        return member["race_rank"], "published"
    if member.get("gps_finish") is not None:
        return member["gps_finish"], "gps"
    return None, None


def far_below(place, total, count, limit):
    """More than `limit` places worse than total / count, in whole numbers so that exactly ten stays out."""
    return place * count - total > limit * count


def classify(races, cfg):
    """`races` is [(name, cohorts output)]. One row for each race, in the same order."""
    places, sources, fleet = {}, {}, {}
    for name, cohorts in races:
        fleet[name] = max(len(cohorts.get("results", [])), len(cohorts["overall"]))
        for m in cohorts["overall"]:
            sail = m.get("sail") or m["tracker_sail"]
            places.setdefault(sail, {})[name], sources[sail, name] = finish(m)
    limit, needed, rows = cfg["places_below_average"], cfg["leaders_needed"], []
    for name, _ in races:
        below, missing, shaky, sums = [], [], [], {}
        for sail, by in places.items():
            known = [p for p in by.values() if p is not None]
            if by.get(name) is None:
                missing.append(sail)
                continue
            total, count = sum(known), len(known)
            if far_below(by[name], total, count, limit):
                below.append(dict(sail=sail, place=by[name], source=sources[sail, name], average=total / count,
                                  races_in_average=count))
                # Would it still count if every race it has no finish in had been last place?
                gone = [r for r, _ in races if by.get(r) is None]
                if gone and not far_below(by[name], total + sum(fleet[r] for r in gone), count + len(gone), limit):
                    shaky.append(sail)
        with_finish = len(places) - len(missing)
        status = (INVERTED if len(below) >= needed else
                  UNRESOLVED if len(below) + len(missing) >= needed else NORMAL)
        rows.append(dict(race=name, status=status, leaders=len(places), with_finish=with_finish, below=below,
                         below_count=len(below), missing=missing, short_by=max(0, needed - len(below)),
                         rests_on_missing_finishes_of=shaky if status == INVERTED and len(below) - len(shaky) < needed else []))
    return dict(schema_version=SCHEMA, config=cfg, races=rows)


def names(result, status):
    return [r["race"] for r in result["races"] if r["status"] == status]
