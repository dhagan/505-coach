"""The one settings file a person edits, config/coach.conf, and where each number goes.

    python -m coach.settings            copy the numbers into the technical files in config/
    python -m coach.settings --check    only say what would change
    python -m coach.settings --built    the settings a race build depends on, one per line

The stages read their own files in config/, so their hashes and checks work as before. run.sh does the copy
at the start of every run, so coach.conf always wins.
"""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import re

CONFIG = Path(__file__).resolve().parents[1] / "config"
FILE = CONFIG / "coach.conf"
GROUPS = ("courseside", "debrief-errors", "gatechoice", "gybes", "heldspeed", "places", "roundings", "shifts", "start", "topcone", "turncost")
# Where each number goes: (technical file, its key). An empty list is read by the short report alone.
WHERE = {
    "LEADERS": [], "START_NEIGHBORS": [],
    "FEWEST_LEADERS": [(g, "minimum_group") for g in GROUPS] + [("straightline", "minimum_peers"), ("heldspeed", "minimum_peers")],
    "LATE_START": [("debrief-errors", "late_behind_pin_lengths")],
    "ROLLED_WINDWARD": [("start", "shadow_lengths")], "ROLLED_LEEWARD": [("start", "backwind_lengths")],
    "ROLLED_TACKED_WITHIN": [("start", "tack_away_lengths")],
    "OVERSTOOD": [("laylines", "short_overstand_lengths")], "TACKED_EARLY": [("debrief-errors", "early_tack_lengths")],
    "EXTRA_TACKS": [("debrief-errors", "extra_tacks")], "EXTRA_GYBES": [("debrief-errors", "extra_gybes")],
    "SLOW_TACK": [("debrief-errors", "slow_tack_lengths")], "SLOW_GYBE": [("debrief-errors", "slow_gybe_lengths")],
    "WIDE_IN": [("debrief-errors", "wide_in_lengths")], "WIDE_OUT": [("debrief-errors", "wide_out_lengths")],
    "ANGLE": [("debrief-errors", "angle_deg")], "CORNER": [("debrief-errors", "corner_share")],
    "TOP_OF_CONE": [("topcone", "distances_m")], "MIDDLE": [("courseside", "middle_m"), ("gybes", "middle_m")],
    "LIGHT_GYBE_HOLD": [("maneuvers", "narrow_hold_lengths")],
    "CHANCE": [("courseside", "clear_probability"), ("gybes", "clear_probability"), ("gatechoice", "clear_probability")],
    "SPEED_DIFFERENCE": [("straightline", "minimum_gap_mps"), ("debrief-errors", "progress_mps"), ("heldspeed", "minimum_fade_mps")],
    "WIND_SHIFT": [("shifts", "minimum_drift_deg"), ("windcheck", "minimum_change_deg")],
    "TURN_BEFORE": [("turncost", "before_turn_s")], "TURN_AFTER": [("turncost", "after_turn_s")],
    "MARK_BEFORE": [("roundings", "before_turn_s")], "MARK_AFTER": [("roundings", "after_turn_s")],
    "HABIT_RACES": [("recurring", "minimum_events")], "HABIT_DAYS": [("recurring", "minimum_days")],
    "UPSIDE_DOWN_BOATS": [("inversion", "leaders_needed")], "UPSIDE_DOWN_PLACES": [("inversion", "places_below_average")],
    "SMALLEST_HOTSPOT": [], "SMALLEST_LOSS": [], "PRESSURE": [], "LOSSES_SHOWN": [], "GAINS_SHOWN": [],
}
WHOLE = {"LEADERS", "START_NEIGHBORS", "FEWEST_LEADERS", "EXTRA_TACKS", "EXTRA_GYBES", "HABIT_RACES", "HABIT_DAYS",
         "UPSIDE_DOWN_BOATS", "UPSIDE_DOWN_PLACES", "LOSSES_SHOWN", "GAINS_SHOWN"}
PERCENT = {"CHANCE", "CORNER"}


@lru_cache(maxsize=None)
def read(path=FILE):
    """Every setting as a number. Anything unknown, missing, repeated or not a positive number stops the run."""
    out = {}
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        name, equals, text = (x.strip() for x in line.partition("="))
        if not equals or name not in WHERE:
            raise ValueError(f"coach.conf line {n}: I don't know the setting {name}")
        if name in out:
            raise ValueError(f"coach.conf line {n}: {name} is there twice")
        try:
            value = float(text)
        except ValueError:
            value = math.nan
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"coach.conf line {n}: {name} must be a number above zero")
        if name in WHOLE and value != int(value):
            raise ValueError(f"coach.conf line {n}: {name} must be a whole number")
        if name in PERCENT and value >= 100:
            raise ValueError(f"coach.conf line {n}: {name} must be below 100 percent")
        out[name] = int(value) if value == int(value) else value
    if missing := [n for n in WHERE if n not in out]:
        raise ValueError(f"coach.conf is missing {', '.join(missing)}")
    return out


def apply(path=FILE, config=CONFIG, write=True):
    """Put each number where the stages read it. Returns [(setting, old, new)] for what changed."""
    texts, changed = {}, {}
    for name, value in read(path).items():
        for stem, key in WHERE[name]:
            file = Path(config) / f"{stem}-defaults.json"
            text = texts.setdefault(file, file.read_text(encoding="utf-8"))
            old = json.loads(text)[key]
            first = old[0] if isinstance(old, list) else old
            new = round(value / 100, 6) if name in PERCENT else value
            if first == new:
                continue
            texts[file], n = re.subn(rf'("{key}"\s*:\s*\[?\s*)[-\d.eE+]+', lambda m: m[1] + json.dumps(new), text, count=1)
            if n != 1:
                raise ValueError(f"cannot find {key} in {file.name}")
            changed.setdefault(name, (name, round(first * 100, 4) if name in PERCENT else first, value))
    if write and changed:
        for file, text in texts.items():
            if text != file.read_text(encoding="utf-8"):
                file.write_text(text, encoding="utf-8", newline="\n")
    return list(changed.values())


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--check", action="store_true")
    p.add_argument("--built", action="store_true")
    a = p.parse_args()
    try:
        if a.built:
            print("\n".join(f"{k}={v}" for k, v in read().items() if WHERE[k]))
            return
        for name, old, new in apply(write=not a.check):
            print(f"Changed:  {name} from {old:g} to {new:g}")
    except ValueError as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    main()
