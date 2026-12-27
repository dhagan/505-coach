"""Which race a course file belongs to, and what is known about that race in advance.

`config/races.json` pins the exact course file of each known race and names its published
results. A race that is not listed still works: its course file is marked as not pinned.
"""
import hashlib
import json
from pathlib import Path
import re

REGISTRY = Path(__file__).resolve().parents[1] / "config" / "races.json"
UNPINNED = dict(repo=None, commit=None, path=None)


def number(name):
    """The race's number as text: "Race 3 (Worlds)" is 3. A race without a number keeps its name."""
    found = re.findall(r"race (\d+)", name, re.I) or re.findall(r"\d+", name)
    return found[-1] if found else name


def by_number(value):
    """Sorting key: numbered races in order, then the rest by name."""
    return (0, int(value), "") if value.isdecimal() else (1, 0, value)


def read_registry(path=None):
    data = json.loads(Path(path or REGISTRY).read_text(encoding="utf-8"))
    if data["schema_version"] != "races-1":
        raise ValueError("unsupported races configuration schema")
    races = [r for e in data["events"] for r in e["races"]]
    for key in ("id", "race_id", "course_blob"):
        if len({r[key] for r in races}) != len(races):
            raise ValueError(f"duplicate {key} in races configuration")
    return data["events"]


def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def find(race_id, events=None):
    """(event, race) for a viewer race ID or a configured ID; (None, None) when it is not listed."""
    for event in read_registry() if events is None else events:
        for race in event["races"]:
            if race_id in (race["race_id"], race["id"]):
                return event, race
    return None, None


def start_time(meta, events=None):
    """(start time as written, whether it is our estimate).

    The course file's own time, except for a race whose file is known to be wrong and whose
    start the owner lets us take from the gate boat's track. The file itself is never changed.
    """
    _, race = find(meta.get("raceId"), events)
    ours = (race or {}).get("estimated_start_utc")
    return (ours, True) if ours else (meta["raceStartTime"], False)


def canonical(raw, events=None):
    """Course bytes as pinned. Git on Windows may have changed only the line endings."""
    _, race = find(json.loads(raw)["metadata"]["raceId"], events)
    if race is None:
        return raw
    for candidate in (raw, raw.replace(b"\r\n", b"\n")):
        if blob(candidate) == race["course_blob"]:
            return candidate
    raise ValueError(f"course file for {race['race']} differs from the pinned original")


def source_of(raw, events=None):
    """Identity to record and check for a course file. A known race must match its pinned file."""
    event, race = find(json.loads(raw)["metadata"]["raceId"], events)
    if race is None:
        return dict(UNPINNED, expected_blob=blob(raw))
    return dict(repo=event["course_repository"], commit=event["course_commit"], path=race["course_path"],
                expected_blob=race["course_blob"])
