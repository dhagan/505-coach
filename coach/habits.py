"""T33, T14a: what one boat does the same way race after race, against the same rivals.

One number per race and measure, against the middle of the overall top 15. Those boats are
the same in every race and were not chosen by that race's result. A direction that repeats
is a pattern in the tracks. It is not a cause, and says nothing about what a crew intended.
"""
import argparse
from html import escape
import json
from datetime import datetime, timezone
from math import comb, isfinite
import os
from pathlib import Path
import re
from statistics import mean, median

from . import inversion, ledger
from .gate import digest
from .lengths import BL
from .races import read_registry

DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "habits-defaults.json"
SCHEMA = "habits-1"
METHOD = "same-rivals-sign-count-1"
FILES = ("legs", "cohorts", "tacks", "start", "timesplit", "places", "straightline", "turncost", "laylines", "topcone", "courseside",
         "roundings", "heldspeed")

# key, name, unit, decimals, side that costs ("more", "less" or None where neither is better), group shown on the page.
# Fixed before any result was seen: adding measures until something repeats would find patterns by luck.
MEASURES = (
    ("start_time", "Start, after the gate opened", "s", 0, None, "Start"),
    ("crossing_speed", "Speed crossing the gate, of your own settled speed", "%", 0, "less", "Start"),
    ("after_two_minutes", "Gained on the boats that started near you, after 2 minutes", "m", 0, "less", "Start"),
    ("first_tack", "First tack, after starting", "s", 0, None, "Start"),
    ("beat_distance", "Beats: time lost to extra distance", "s", 0, "more", "Beats"),
    ("beat_speed", "Beats: time lost to speed", "s", 0, "more", "Beats"),
    ("beat_sailing", "Beats: distance and speed together", "s", 0, "more", "Beats"),
    ("beat_turns", "Beats: time lost to tacks", "s", 0, "more", "Beats"),
    ("beat_angle", "Beats: angle to the wind, more is lower", "deg", 1, None, "Beats"),
    ("beat_progress", "Progress upwind, in a straight line", "m/s", 2, "less", "Beats"),
    ("tacks", "Tacks on each beat", "", 1, None, "Beats"),
    ("tack_cost", "Cost of a tack", "m", 1, "more", "Beats"),
    ("side", "Average place across the beat, right is plus", "m", 0, None, "Beats"),
    ("overstood", "Time spent past the layline", "s", 0, "more", "Beats"),
    ("last_300", "Places gained in the last 300 m of a beat", "", 1, "less", "Beats"),
    ("run_distance", "Runs: time lost to extra distance", "s", 0, "more", "Runs"),
    ("run_speed", "Runs: time lost to speed", "s", 0, "more", "Runs"),
    ("run_sailing", "Runs: distance and speed together", "s", 0, "more", "Runs"),
    ("run_turns", "Runs: time lost to gybes", "s", 0, "more", "Runs"),
    ("run_angle", "Runs: angle to the wind, less is higher", "deg", 1, None, "Runs"),
    ("run_progress", "Progress downwind, in a straight line", "m/s", 2, "less", "Runs"),
    ("gybe_cost", "Cost of a gybe", "m", 1, "more", "Runs"),
    ("rounding", "Time lost at a mark rounding", "s", 1, "more", "Marks and stamina"),
    ("fade", "Progress late in a leg against early", "m/s", 2, "less", "Marks and stamina"),
)
# What to practise, for costs measured in seconds. Distance and speed trade against each other, so
# either counts only where the two together also cost time in race after race.
PRACTICE = dict(beat_distance=("sailing less extra distance on the beats", "beat_sailing"),
                beat_speed=("speed on the beats", "beat_sailing"), beat_turns=("losing less in tacks", None),
                run_distance=("sailing less extra distance on the runs", "run_sailing"),
                run_speed=("speed on the runs", "run_sailing"), run_turns=("losing less in gybes", None),
                rounding=("mark roundings", None))

# How a repeated direction reads, and the measure that says whether it came with less progress.
SAID = {("beat_angle", "more"): "you sailed lower on the beats", ("beat_angle", "less"): "you sailed higher on the beats",
        ("run_angle", "more"): "you sailed lower on the runs", ("run_angle", "less"): "you sailed higher on the runs",
        ("tacks", "more"): "you tacked more often", ("tacks", "less"): "you tacked less often",
        ("first_tack", "more"): "you tacked for the first time later", ("first_tack", "less"): "you tacked for the first time sooner",
        ("start_time", "more"): "you started later", ("start_time", "less"): "you started sooner"}
BESIDE = dict(beat_angle=("beat_progress", "upwind"), run_angle=("run_progress", "downwind"))
UNITS = dict(deg=" degrees", s=" s", m=" m", **{"m/s": " m/s", "%": " points", "": ""})


def read_config(path=None):
    cfg = json.loads(Path(path or DEFAULTS).read_bytes())
    if set(cfg) != set(json.loads(DEFAULTS.read_text())) or cfg["schema_version"] != "habits-config-1":
        raise ValueError("invalid habits configuration schema")
    if not all(type(v) in (int, float) and isfinite(v) and v > 0 for k, v in cfg.items() if k != "schema_version"):
        raise ValueError("habit thresholds must be positive numbers")
    return cfg, digest(path or DEFAULTS)


def chance(same, races):
    """How often a fair coin gives a split at least this uneven, either way."""
    return min(1, 2 * sum(comb(races, k) for k in range(max(same, races - same), races + 1)) / 2 ** races)


def grouped(rows, value):
    """{sail: [values]} without the ones that are not known."""
    out = {}
    for r in rows:
        v = value(r)
        if v is not None:
            out.setdefault(r["sail"], []).append(v)
    return out


def boat_values(made, cfg):
    """{measure: {sail: value}} for everything measured the same way on every boat."""
    kinds = {x["leg"]: x["kind"] for x in made["tacks"]["legs"]} if "tacks" in made else {}
    out, beats = {}, {n for n, k in kinds.items() if k == "beat"}
    # A boat counts only if it was measured on every beat, so all boats are judged on the same legs.
    whole = lambda rows, value, join: {s: join(v) for s, v in grouped(
        [r for r in rows if r["leg"] in beats], value).items() if len(v) == len(beats)}
    if "start" in made:
        rows = [r for r in made["start"]["starts"] if r["status"] == "measured"]
        one = lambda value: {s: v[0] for s, v in grouped(rows, value).items()}
        out["start_time"] = one(lambda r: r["after_opening_s"])
        out["crossing_speed"] = one(lambda r: None if r["crossing_share"] is None else 100 * r["crossing_share"])
        out["after_two_minutes"] = one(lambda r: next((x["gained_m"] for x in r["after"] if x["seconds"] == 120), None))
        out["first_tack"] = one(lambda r: r["first_tack_s"])
    if "straightline" in made:
        out["tacks"] = whole(made["straightline"]["boat_legs"], lambda r: r["turns"], mean)
    if "courseside" in made:
        out["side"] = whole(made["courseside"]["boat_legs"], lambda r: r["mean_offset_m"], mean)
    if "laylines" in made:
        out["overstood"] = whole(made["laylines"]["boat_legs"], lambda r: r["overstood_s"], sum)
    if "topcone" in made:
        out["last_300"] = whole([r for r in made["topcone"]["approaches"] if r["radius_m"] == 300],
                                lambda r: r["places_gained"], mean)
    if "turncost" in made:
        for kind in ("tack", "gybe"):
            found = grouped([t for t in made["turncost"]["turns"] if t["kind"] == kind and t["status"] == "measured"],
                            lambda t: t["lost_m"])
            out[f"{kind}_cost"] = {s: median(v) for s, v in found.items() if len(v) >= cfg["minimum_turns"]}
    if "roundings" in made:
        rows = [r for r in made["roundings"]["roundings"] if r["status"] == "measured"]
        usual = {}
        for r in rows:
            usual.setdefault(tuple(r["controls"]), []).append(r["lost_s"])
        found = grouped(rows, lambda r: r["lost_s"] - median(usual[tuple(r["controls"])]))
        out["rounding"] = {s: mean(v) for s, v in found.items() if len(v) >= cfg["minimum_roundings"]}
    return out


def direct_values(made, subject):
    """Measures whose own analysis already compared the boat with the overall top 15."""
    out = {}
    kinds = {x["leg"]: x["kind"] for x in made["tacks"]["legs"]} if "tacks" in made else {}
    for r in made.get("timesplit", {}).get("boat_legs", []):
        kind = kinds.get(r["leg"])
        if r["sail"] == subject and r["group"] == "overall" and kind and r["parts"]:
            parts = {p: r["parts"][p]["seconds"] for p in ("distance", "speed", "turns")}
            for name, v in dict(parts, sailing=parts["distance"] + parts["speed"]).items():
                out[f"{kind}_{name}"] = out.get(f"{kind}_{name}", 0) + v
    for r in made.get("straightline", {}).get("comparisons", []):
        if r["sail"] == subject and r["cohort"] == "overall":
            sides = [r[s] for s in ("port", "starboard") if r[s] and r[s]["seconds"]]
            for name in ("angle_deg", "progress_mps"):
                known = [(s[name], s["seconds"]) for s in sides if s[name] is not None]
                if known:
                    out[f"{r['kind']}_{name.split('_')[0]}"] = sum(v * w for v, w in known) / sum(w for _, w in known)
    late = [r["against"]["overall"]["fade"]["progress_mps"] for r in made.get("heldspeed", {}).get("boat_legs", [])
            if r["sail"] == subject and r["against"] and r["against"]["overall"]["status"] == "compared"]
    if late:
        out["fade"] = mean(late)
    return out


def compare_race(made, subject, cfg):
    """{measure: (own value or None, the rivals' middle or None, difference)} for one race."""
    rivals = {m["tracker_sail"] for m in made["cohorts"]["overall"]} - {subject}
    out = {k: (None, None, d) for k, d in direct_values(made, subject).items()}
    for key, values in boat_values(made, cfg).items():
        theirs = [v for s, v in values.items() if s in rivals]
        if subject in values and len(theirs) >= cfg["group_size_minimum"]:
            out[key] = (values[subject], median(theirs), values[subject] - median(theirs))
    return out


def measure_rows(found, cfg):
    """One row for each measure over `found`, [(race, compare_race output)]."""
    out = []
    for key, name, unit, places, costs, group in MEASURES:
        rows = [dict(race=race, own=v[0], rivals=v[1], difference=v[2]) if (v := values.get(key)) else
                dict(race=race, own=None, rivals=None, difference=None) for race, values in found]
        known = [r["difference"] for r in rows if r["difference"] is not None]
        more, less = sum(d > 0 for d in known), sum(d < 0 for d in known)
        same, counted = max(more, less), more + less
        luck = chance(same, counted) if counted else None
        repeats = counted > 0 and luck <= cfg["chance_limit"]
        way = None if not repeats else "more" if more > less else "less"
        out.append(dict(key=key, name=name, unit=unit, decimals=places, costs=costs, group=group, races=rows, known=len(known),
                        same_way=same, counted=counted, chance=luck, middle=median(known) if known else None,
                        direction=way, effect=None if way is None or costs is None else "worse" if way == costs else "better"))
    return out


def analyse(races, subject, cfg):
    """`races` is [(name, {analysis: output})] in the order sailed."""
    if not races:
        raise ValueError("no finished races to compare")
    # The same official boats in every race. One of them may have had no tracker in some races.
    leaders = [made["cohorts"]["overall"] for _, made in races]
    if len({tuple(sorted(m.get("sail") or m["tracker_sail"] for m in group)) for group in leaders}) != 1:
        raise ValueError("the overall top boats are not the same in every race")
    rivals = sorted({m["tracker_sail"] for group in leaders for m in group if m["tracker_sail"]})
    out = measure_rows([(name, compare_race(made, subject, cfg)) for name, made in races], cfg)
    by = {m["key"]: m for m in out}
    ranked = sorted((by[k] for k, (_, also) in PRACTICE.items() if by[k]["effect"] == "worse"
                     and (also is None or by[also]["effect"] == "worse")), key=lambda m: -m["middle"])
    practise = [dict(key=m["key"], topic=PRACTICE[m["key"]][0], seconds=m["middle"], same_way=m["same_way"],
                     counted=m["counted"]) for m in ranked[:2]]
    return dict(schema_version=SCHEMA, method=METHOD, review_status="unreviewed", subject=subject, config=cfg,
                rivals=rivals, races=[name for name, _ in races], measures=out, practise=practise,
                limitations=["Each race counts once, however many legs it had.",
                             f"A pattern is called repeated when a fair coin would do as well at most {cfg['chance_limit']:.0%} "
                             f"of the time. With {len(MEASURES)} measures, about one could pass by luck alone.",
                             "Races on the same day share wind and tide, so they are not fully separate evidence.",
                             "The overall top 15 are better boats on average, so being behind them on a measure is expected. "
                             "What repeats, and what costs most, is the useful part.",
                             "Extra distance and speed trade against each other: sailing low and fast shows as both.",
                             "This is GPS only. It cannot say why, or what the crew meant to do."])


RECURRING = Path(__file__).resolve().parents[1] / "config" / "recurring-defaults.json"

# How a measure reads as a mistake and as a strength. Only measures where one side costs are here.
WORDS = dict(
    crossing_speed=("slow through the gate", "quick through the gate"),
    after_two_minutes=("losing ground in the first two minutes", "gaining in the first two minutes"),
    beat_distance=("extra distance on the beats", "sailing less distance on the beats"),
    beat_speed=("slow on the beats", "fast on the beats"),
    beat_sailing=("losing time between tacks", "gaining time between tacks"),
    beat_turns=("losing time in tacks", "losing less in tacks than they do"),
    beat_progress=("slower progress upwind", "better progress upwind"),
    tack_cost=("slow tacks", "good tacks"), overstood=("overstanding", "overstanding less than they do"),
    last_300=("losing places in the last 300 m of the beat", "gaining places in the last 300 m of the beat"),
    run_distance=("extra distance on the runs", "sailing less distance on the runs"),
    run_speed=("slow on the runs", "fast on the runs"),
    run_sailing=("losing time between gybes", "gaining time between gybes"),
    run_turns=("losing time in gybes", "losing less in gybes than they do"),
    run_progress=("slower progress downwind", "better progress downwind"),
    gybe_cost=("slow gybes", "good gybes"), rounding=("slow mark roundings", "quick mark roundings"),
    fade=("fading late in the leg", "holding pace late in the leg"))
# Which part of the ledger prices each mistake. Several measures can share one part, which is then priced once.
BUCKETS = dict(roundings=("mark roundings", ("rounding",)), overstood=("overstanding", ("overstood",)),
               tacks=("tacks", ("beat_turns", "tack_cost")), gybes=("gybes", ("run_turns", "gybe_cost")),
               beats=("sailing between tacks on the beats", ("beat_distance", "beat_speed", "beat_sailing", "beat_progress")),
               runs=("sailing between gybes on the runs", ("run_distance", "run_speed", "run_sailing", "run_progress")))


def read_recurring(path=None):
    cfg = json.loads(Path(path or RECURRING).read_bytes())
    if set(cfg) != set(json.loads(RECURRING.read_text())) or cfg["schema_version"] != "recurring-config-1":
        raise ValueError("invalid recurring configuration schema")
    if any(type(cfg[k]) is not int or cfg[k] < 1 for k in ("minimum_days", "minimum_events", "practice_maximum")):
        raise ValueError("recurring limits must be positive whole numbers")
    if cfg["practice_maximum"] > 2 or cfg["minimum_events"] < 3:
        raise ValueError("at most two things to practise, and a trend needs three events or more")
    if type(cfg["rejected_topics"]) is not list or not all(type(t) is str for t in cfg["rejected_topics"]):
        raise ValueError("rejected topics must be a list of names")
    return cfg, digest(path or RECURRING)


def sailed_on(made):
    """The day of a race, or None."""
    t = made["legs"].get("signal_utc_us") or made["legs"].get("opening_proxy_utc_us")
    return datetime.fromtimestamp(t / 1e6, timezone.utc).date().isoformat() if t else None


def repeated(rows, days, effect, rules):
    """Measures that repeat one way on enough days. Distance and speed count only where the two together do too."""
    by, out = {m["key"]: m for m in rows}, []
    for m in rows:
        also = PRACTICE.get(m["key"], (None, None))[1]
        if m["effect"] == effect and (also is None or by[also]["effect"] == effect):
            same = [r["race"] for r in m["races"] if r["difference"] and (r["difference"] > 0) == (m["direction"] == "more")]
            if len({days[r] for r in same} - {None}) >= rules["minimum_days"]:
                out.append(m["key"])
    return [k for k in out if not (k.endswith("_sailing") and {k[:-7] + "distance", k[:-7] + "speed"} & set(out))]


def ledger_cost(group, bucket, unit="seconds"):
    """What one race's ledger puts on a bucket, in seconds or in metres made good, or None."""
    if group is None:
        return None
    if bucket in ("beats", "runs"):
        return group["unexplained_by_kind" if unit == "seconds" else "unexplained_m_by_kind"][bucket[:-1]]
    kinds = (bucket,) if bucket in ("roundings", "overstood") else (f"extra_{bucket}", f"slow_{bucket}")
    found = [r[unit] for r in group["ranked"] if r["kind"] in kinds]
    return sum(found) if found and None not in found else None


def size(row):
    """Boat lengths are what ranks a cost. Seconds never stand in for them."""
    return None if row["seconds"] is None else row.get("metres")


def usual_costs(names, ledgers):
    """What each part of the ledger usually costs against the overall leaders, dearest first. Unknown costs come last."""
    out = []
    for bucket, (topic, _) in BUCKETS.items():
        each = [dict(race=n, seconds=ledger_cost(ledgers[n]["groups"].get("overall"), bucket),
                     metres=ledger_cost(ledgers[n]["groups"].get("overall"), bucket, "made_good_m")) for n in names]
        far = [r["metres"] for r in each if r["metres"] is not None]
        known = [r["seconds"] for r in each if r["seconds"] is not None]
        enough = len(known) * 2 > len(names)
        out.append(dict(bucket=bucket, topic=topic, races=each, known=len(known), lost_in=sum(v > 0 for v in far),
                        seconds=median(known) if enough else None, metres=median(far) if len(far) * 2 > len(names) else None))
    return sorted(out, key=lambda r: (size(r) is None, -(size(r) or 0)))


def priced(mistakes, costs):
    """The repeating mistakes, each part of the ledger once, dearest first and those without a price last."""
    out = [dict(topic=c["topic"], seconds=c["seconds"], metres=c.get("metres"), bucket=c["bucket"], measures=mine) for c in costs
           if (mine := [k for k in mistakes if k in BUCKETS[c["bucket"]][1]])]
    covered = {k for r in out for k in r["measures"]}
    # A loss that is not a loss in the usual race does not price the mistake.
    for r in out:
        if size(r) is None or size(r) <= 0:
            r["seconds"] = r["metres"] = None
    out += [dict(topic=WORDS[k][0], seconds=None, metres=None, bucket=None, measures=[k]) for k in mistakes if k not in covered]
    return sorted(out, key=lambda r: (size(r) is None, -(size(r) or 0)))


def trend(history, rules):
    """`history` is [(event, day, usual cost)]. Races of one event share boat, crew and wind, so each event is one point."""
    points = sorted((day, event, v) for event, day, v in history if v is not None and day is not None)
    if len(points) < rules["minimum_events"]:
        return dict(status="unknown", events=len(points), needed=rules["minimum_events"], slope=None)
    x, y = range(len(points)), [v for _, _, v in points]
    mx, my = mean(x), mean(y)
    return dict(status="measured", events=len(points), needed=rules["minimum_events"],
                slope=sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x))


def recurring(races, subject, cfg, rules, inverted_cfg, ledger_cfg, event=None):
    """S5: what repeats once inverted races are left out. The table of every race is not touched."""
    classes = inversion.classify([(name, made["cohorts"]) for name, made in races], inverted_cfg)
    out_names, unsure = (inversion.names(classes, s) for s in (inversion.INVERTED, inversion.UNRESOLVED))
    days = {name: sailed_on(made) for name, made in races}
    ledgers = {name: ledger.analyse(made, subject, ledger_cfg) for name, made in races}
    found = [(name, compare_race(made, subject, cfg)) for name, made in races]

    def look(skip):
        kept = [f for f in found if f[0] not in skip]
        rows = measure_rows(kept, cfg)
        return [n for n, _ in kept], rows, repeated(rows, days, "worse", rules), repeated(rows, days, "better", rules)
    names, rows, mistakes, strengths = look(out_names)
    costs = usual_costs(names, ledgers)
    ranked = priced(mistakes, costs)
    chosen = [r for r in ranked if r["topic"] not in rules["rejected_topics"]]
    top = chosen[:rules["practice_maximum"]]
    tied = [r["topic"] for r in chosen[len(top):] if top and size(r) is not None and size(top[-1]) is not None
            and round(size(r) / BL) == round(size(top[-1]) / BL)]
    sure = look(out_names + unsure)
    tracked = lambda made: sum(m.get("supported_edges", 0) > 0 and m["tracker_sail"] != subject for m in made["cohorts"]["overall"])
    short = lambda g: {k: g[k] for k in ("gap_s", "explained_s", "unexplained_s", "unexplained_by_kind", "legs_without_total", "ranked")}
    first = min((d for d in days.values() if d), default=None)
    return dict(
        inversion=classes,
        ledger=[dict(race=n, groups={g: short(r) for g, r in ledgers[n]["groups"].items()}, missing=ledgers[n]["missing"]) for n in days],
        recurring=dict(config=rules, races=names, left_out=out_names, unresolved=unsure,
                       days={n: days[n] for n in names}, leaders_with_tracks={n: tracked(m) for n, m in races if n in names},
                       measures=rows, mistakes=mistakes, strengths=strengths, usual_costs=costs, ranked=ranked, practise=top, tied_with_last=tied,
                       without_unresolved=dict(races=sure[0], mistakes=sure[2], strengths=sure[3],
                                               same=(sure[2], sure[3]) == (mistakes, strengths)) if unsure else None,
                       trends=[dict(topic=r["topic"], **trend([(event, first, None if size(r) is None else size(r) / BL)], rules)) for r in ranked],
                       events=1, days_sailed=len({d for d in days.values() if d})))


ELSEWHERE = " See Across your races on the home page."      # said only on a race's own page


def answer(result):
    """(answer, what is missing) for the question about what to practise."""
    by, n = {m["key"]: m for m in result["measures"]}, len(result["races"])
    size = lambda m: f"{abs(m['middle']):.{m['decimals']}f}{UNITS[m['unit']]}"
    of = lambda m: f"{m['same_way']} of {m['counted']} races"
    parts, tell = [], [m for m in result["measures"] if m["direction"]]
    if result["practise"]:
        parts.append("What cost you time most often was " + " and ".join(
            f"{p['topic']} ({p['same_way']} of {p['counted']} races, {p['seconds']:.0f} s in the middle one)".replace("sailing less extra", "extra")
            .replace("losing less in ", "") for p in result["practise"]) + ".")
    else:
        parts.append("No single cost in seconds repeated often enough to put first.")
    named = {p["key"] for p in result["practise"]}
    for m in tell:
        if m["key"] in named or m["key"].endswith("_sailing"):
            continue
        said = SAID.get((m["key"], m["direction"]), f"{m['name'][0].lower()}{m['name'][1:]} was {'higher' if m['direction'] == 'more' else 'lower'}")
        text = f"In {of(m)} {said} than the overall top {len(result['rivals'])}, by {size(m)} in the middle race."
        beside = BESIDE.get(m["key"])
        if beside and by[beside[0]]["counted"]:
            slow = sum(r["difference"] is not None and r["difference"] < 0 for r in by[beside[0]]["races"])
            text += f" You made less progress {beside[1]} than they did in {slow} of {by[beside[0]]['known']}."
        parts.append(text)
    costs = [by[k] for k in PRACTICE if by[k]["middle"] and by[k]["middle"] > 0 and k not in named]
    missing = ""
    if costs and not named:
        top = max(costs, key=lambda m: m["middle"])
        lost = sum(r["difference"] is not None and r["difference"] > 0 for r in top["races"])
        missing = f"The largest usual cost was {PRACTICE[top['key']][0].replace('sailing less extra', 'extra')}: " \
                  f"{top['middle']:.0f} s in the middle race, but a loss in only {lost} of {top['known']}, which could be luck. "
    return " ".join(parts), missing + f"From {n} races, by GPS. It cannot say why.{ELSEWHERE}"


def cell(m, r):
    d = r["difference"]
    if d is None:
        return '<td class="none">–</td>'
    text = f"{d:+.{m['decimals']}f}".replace("-", "−")
    worse = m["costs"] and d and (d > 0) == (m["costs"] == "more")
    return f'<td{" class=worse" if worse else ""}>{text}{" ▾" if worse else ""}</td>'


def page_repeats(result):
    """What repeats once inverted races are left out, as a block for the page."""
    r = result["recurring"]
    words = lambda keys, side: ", ".join(WORDS[k][side] for k in keys) or "nothing yet"
    left = f"{', '.join(r['left_out'])} left out: inverted, so {result['inversion']['config']['leaders_needed']} or more of the overall leaders finished " \
           f"more than {result['inversion']['config']['places_below_average']} places below their average. " if r["left_out"] else ""
    unsure = f"{', '.join(r['unresolved'])} counted, but too many leaders have no finish to be sure it was not inverted." if r["unresolved"] else ""
    return (f'<h2>What repeats, without inverted races</h2><p id="recurring">Mistakes: {escape(words(r["mistakes"], 0))}. '
            f'Strengths: {escape(words(r["strengths"], 1))}.</p><p class="muted">{escape(left + unsure)}</p>')


def render(result):
    """The page: what repeats first, then every measure in every race."""
    said, missing = answer(result)
    e, rows, group = escape, [], None
    for m in result["measures"]:
        if m["group"] != group:
            group = m["group"]
            rows.append(f'<tr class="group"><th scope="rowgroup" colspan="{len(result["races"]) + 3}">{e(group)}</th></tr>')
        unit = f" ({m['unit']})" if m["unit"] else ""
        middle = "–" if m["middle"] is None else f"{m['middle']:+.{m['decimals']}f}".replace("-", "−")
        verdict = "–" if not m["counted"] else f"{m['same_way']} of {m['counted']}" + (" · repeats" if m["direction"] else "")
        rows.append(f'<tr data-measure="{m["key"]}"{" class=repeats" if m["direction"] else ""}><th scope="row">{e(m["name"])}{e(unit)}</th>'
                    f"<td>{verdict}</td><td>{middle}</td>" + "".join(cell(m, r) for r in m["races"]) + "</tr>")
    out = inversion.names(result["inversion"], inversion.INVERTED) if "inversion" in result else []
    heads = "".join(f'<th scope="col">{e(r.replace("Race ", "R"))}{" (inverted)" if r in out else ""}</th>' for r in result["races"])
    again = page_repeats(result) if "recurring" in result else ""
    left = f"<p>Left out, because no results could be built: {e(', '.join(result['left_out']))}.</p>" if result.get("left_out") else ""
    notes = "".join(f"<li>{e(x)}</li>" for x in result["limitations"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,"><title>505 Coach · Across your races</title><style>
:root{{color-scheme:light dark}}body{{font:16px/1.55 system-ui,sans-serif;max-width:76rem;margin:auto;padding:1.5rem}}
h1{{line-height:1.2}}p,ul{{max-width:46rem}}a{{color:light-dark(#075985,#7dd3fc)}}.scroll{{overflow-x:auto}}
table{{border-collapse:collapse;font-size:.92rem;font-variant-numeric:tabular-nums}}th,td{{padding:.4rem .7rem;border-bottom:1px solid #8886;text-align:right;white-space:nowrap}}
th[scope=row],th[scope=rowgroup],thead th:first-child{{text-align:left;white-space:normal;min-width:13rem;font-weight:400}}.group th{{font-weight:700;padding-top:1.2rem}}
.repeats th,.repeats td{{font-weight:700}}.worse{{color:light-dark(#9a3412,#fdba74)}}.none{{opacity:.5}}.muted{{opacity:.8}}</style></head><body>
<nav><a href="/">Home</a></nav><h1>Across your races</h1><p class="muted">{e(result["subject"])}, {len(result["races"])} races</p>
{again}<h2>What repeats{", with every race counted" if again else ""}</h2><p id="answer">{e(said)}</p><p class="muted">{e(missing.removesuffix(ELSEWHERE))}</p>
<h2>Every measure, race by race</h2>
<p>Each number is you minus the middle of the other boats in the overall top 15. ▾ marks a race where it cost you. The time lost on beats and runs is against their average.</p>
<div class="scroll"><table><thead><tr><th scope="col">Measure</th><th scope="col">Same way</th><th scope="col">Middle race</th>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
{left}<h2>Read this with care</h2><ul>{notes}</ul></body></html>
"""


def newest_event(folder):
    records = sorted(Path(folder).glob("*/race.json"), key=lambda p: p.stat().st_mtime)
    return json.loads(records[-1].read_text(encoding="utf-8"))["event"] if records else None


def load_races(folder, event, current=None):
    """Races of one event built by coach.race, in name order, and the ones with nothing to compare.

    `current` is a race still being built, which has no race.json yet.
    """
    natural = lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p.name)]
    races, left_out, used = [], [], {}
    for place in sorted((p for p in Path(folder).iterdir() if p.is_dir()), key=natural):
        name = current[1] if current and place.name == current[0] else None
        if name is None:
            if not (place / "race.json").is_file():
                continue
            record = json.loads((place / "race.json").read_text(encoding="utf-8"))
            if record["event"] != event:
                continue
            name = record["race"]
        files = {f: place / f"{f}.json" for f in FILES}
        if not (files["legs"].is_file() and files["cohorts"].is_file()):
            left_out.append(name)
            continue
        made = {f: json.loads(p.read_text(encoding="utf-8")) for f, p in files.items() if p.is_file()}
        graph = digest(files["legs"])
        for f, m in made.items():
            if m.get("provenance", {}).get("event_graph_sha256", graph) != graph:
                raise ValueError(f"{name}: {f} was built from different legs; build the race again")
        races.append((name, made))
        used[name] = {f: digest(files[f]) for f in made}
    return races, left_out, used


def compare(folder, event=None, current=None, config=None, subject=None):
    """Compare every finished race of an event, for our boat or any other, without writing anything."""
    folder, (cfg, config_sha) = Path(folder), read_config(config)
    event = event or newest_event(folder)
    races, left_out, used = load_races(folder, event, current)
    if not races:
        raise ValueError("no finished races to compare")
    result = analyse(races, subject or races[-1][1]["cohorts"]["subject"], cfg)
    result["left_out"] = left_out
    result["answer"] = dict(zip(("text", "missing"), answer(result)))
    result["provenance"] = dict(config_sha256=config_sha, races=used)
    (rules, rules_sha), (inv_cfg, inv_sha), (led_cfg, led_sha) = read_recurring(), inversion.read_config(), ledger.read_config()
    result.update(recurring(races, result["subject"], cfg, rules, inv_cfg, led_cfg, event))
    known = next((e["races"] for e in read_registry() if e["event"] == event), [])
    result["not_built"] = [r["race"] for r in known if r["race"] not in result["races"] and r["race"] not in left_out]
    result["provenance"].update(recurring_config_sha256=rules_sha, inversion_config_sha256=inv_sha, ledger_config_sha256=led_sha)
    return result


def update(folder, event=None, current=None, config=None):
    """Write habits.json and habits.html beside an event's races."""
    folder = Path(folder)
    if "docs" in folder.resolve().parts:
        raise ValueError("private output required")
    result = compare(folder, event, current, config)
    for name, content in (("habits.json", json.dumps(result, indent=1, allow_nan=False) + "\n"), ("habits.html", render(result))):
        partial = folder / (name + ".partial")
        partial.write_text(content, encoding="utf-8")
        os.replace(partial, folder / name)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("races", nargs="?", default=str(Path(__file__).resolve().parents[1] / ".private" / "races"),
                   help="folder of races built by coach.race")
    p.add_argument("--config")
    a = p.parse_args()
    if not Path(a.races).is_dir():
        raise SystemExit("No races have been built yet. Run race.cmd first.")
    result = update(a.races, config=a.config)
    print(f"{len(result['races'])} races compared. Page: {Path(a.races).resolve() / 'habits.html'}")


if __name__ == "__main__":
    main()
