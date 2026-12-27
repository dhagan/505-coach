"""The weather step: get every wind and tide file ready, and take in a new day's file by itself.

    python -m coach.weather LIST OWN_LIST OUT FOLDER... [--download "Chimet Cambermet"] [--courses COURSE_FILE...]

LIST is the checked list in config/. A file that is not on it is taken in if its name says which station and day it
is (Chi11Jul2026.csv), every reading in it is from that day, and the readings are possible. What was taken in goes on
OWN_LIST with its hash. From then on that station and day is known. A fuller file for it takes its place only when every
reading we already have is unchanged in it, such as when the first was saved at lunch. Any other file for it is refused.
The last folder is the drop-in folder. Downloads go there too.
Nothing is guessed: a day without a file has no wind, and the debrief says so.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import urllib.request

from . import races
from .environment_batch import normalize

SCHEMA = "own-weather-list-1"
OURS = "added on this computer"
STATION_FILE = re.compile(r"([A-Z][a-z]{2})(\d\d[A-Z][a-z]{2}\d{4})(?: ?\(\d+\))?\.csv")     # a browser adds (1) to a second copy
TIDE_FILE = re.compile(r"current-.+\.json")
ARCHIVE = "https://www.{site}.co.uk/archive/{day:%Y/%B}/CSV/{name}"
FIRST_CHOICE = "Chimet"         # the station nearest the course, which targets.py also takes first
FEWEST_READINGS = 12            # an hour of them
STRONGEST_KN = 120
BIGGEST_FILE = 5_000_000
PROBLEMS = 3                    # exit code: the files are ready, but something was refused, missing or not downloaded


def summer_time(day):
    """Is this day in British Summer Time? The stations write local time, checked only for summer."""
    last_sunday = lambda month: date(day.year, month, 31) - timedelta(days=(date(day.year, month, 31).weekday() + 1) % 7)
    return last_sunday(3) < day < last_sunday(10)


def key_of(entry):
    """What a file is, whatever it is called: a station's day, or a tide model file."""
    return (entry["station"], entry["date_local"]) if entry["kind"] == "wind" else ("tide", entry["local_name"])


def file_name(station, day):
    return f"{station[:3]}{day:%d%b%Y}.csv"


def recognise(name, listing):
    """A new file's entry for the list, from its name, or an error that says why not."""
    if TIDE_FILE.fullmatch(name):
        return dict(kind="current", local_name=name, path=name)
    code, day = STATION_FILE.fullmatch(name).groups()
    stations = {s["station"] for s in listing["sources"] if s["kind"] == "wind"} | set(listing["station_positions"])
    station = next((s for s in sorted(stations) if s.startswith(code)), None)
    if station is None:
        raise ValueError(f"no known station starts with {code}")
    day = datetime.strptime(day, "%d%b%Y").date()
    if not summer_time(day):
        raise ValueError("it is not from British Summer Time, so its clock is not known")
    return dict(kind="wind", local_name=file_name(station, day), path=name, station=station, date_local=day.isoformat(), offset_minutes=60)


def check_station(made):
    """A new station file must look like a day of working instrument readings."""
    good = [r for r in made["rows"] if r["null_reason"] is None]
    if len(good) < FEWEST_READINGS:
        raise ValueError(f"it has {len(good)} usable readings, fewer than {FEWEST_READINGS}")
    if max(r["speed_kn"] for r in good) > STRONGEST_KN:
        raise ValueError(f"it has wind over {STRONGEST_KN} kn")
    if len({(r["speed_kn"], r["direction_from_deg"]) for r in good}) == 1:
        raise ValueError("every reading is the same, so the instrument was stuck")


def git_hash(raw):
    return races.blob(raw)


def files_in(folders):
    return [p for f in folders for p in sorted(Path(f).rglob("*")) if p.is_file() and (STATION_FILE.fullmatch(p.name) or TIDE_FILE.fullmatch(p.name))]


def extends(new, old):
    """Does the new file have every reading of the old one, unchanged, and more besides? A blank in the old one may be filled in."""
    here = {r["utc"]: r for r in new["rows"]}
    same = lambda a, b: all(a[k] is None or a[k] == b[k] for k in ("speed_kn", "direction_from_deg", "gust_kn"))
    return len(new["rows"]) > len(old["rows"]) and all(r["utc"] in here and same(r, here[r["utc"]]) for r in old["rows"])


def take(path, listing, known, today, had):
    """(what the file is, its normalized readings). Puts a new file in `known`. An error says why it is refused.

    `had(key)` gives the readings we already have for a listed file, or None.
    """
    raw = path.read_bytes()
    entry = recognise(path.name, listing)
    key, sha = key_of(entry), git_hash(raw)
    listed = known.get(key)
    if listed and listed["git_blob_sha1"] == sha:
        return key, normalize(listed, raw, listing)
    if listed and entry["kind"] != "wind":
        raise ValueError("it has changed since it was listed")
    if any(e["git_blob_sha1"] == sha for e in known.values()):
        raise ValueError("it is a copy of a file listed under another name")
    entry.update(git_blob_sha1=sha, repo=OURS, commit=None, added=today)
    made = normalize(entry, raw, listing)
    if listed:
        old = had(key)
        if old and extends(old, made):
            return key, old                         # the lunchtime copy, still in the folder beside the fuller one
        if listed.get("repo") != OURS or not old or not extends(made, old):
            raise ValueError("it is not the same as the copy already listed for that day")
    if entry["kind"] == "wind":
        check_station(made)
    elif not any(r["null_reason"] is None for r in made["rows"]):
        raise ValueError("it has no usable values")
    known[key] = entry
    return key, made


def read_own(path):
    path = Path(path)
    if not path.is_file():
        return []
    own = json.loads(path.read_text(encoding="utf-8"))
    if own.get("schema_version") != SCHEMA:
        raise ValueError(f"{path} is not a list of weather files")
    return own["sources"]


def replace(path, text):
    """Write a private file whole or not at all, and only when it is different."""
    path = Path(path)
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return
    part = path.with_name(path.name + ".part")
    part.unlink(missing_ok=True)
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(part, path)


def readings(path, entry):
    """The readings we already have, if they were made from the listed file."""
    try:
        made = json.loads(path.read_text(encoding="utf-8"))
        return made if made["source"]["git_blob_sha1"] == entry["git_blob_sha1"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def prepare(listing, own_path, out, folders, today=None):
    """Fill `out` with every known file's readings. Returns (known files, [new], [problems])."""
    today, out = today or datetime.now(timezone.utc).date().isoformat(), Path(out)
    known = {key_of(e): e for e in (*listing["sources"], *read_own(own_path))}
    listed, new, problems, made = {key_of(e) for e in listing["sources"]}, [], [], {}
    problems += [f"no folder at {f}" for f in folders if not Path(f).is_dir()]
    kept = lambda key: out / (known[key]["local_name"] + ".normalized.json")
    had = lambda key: made.get(key) or readings(kept(key), known[key])
    hashes = {e["git_blob_sha1"] for e in known.values()}
    # The files we know come first, so a fuller one can be compared with them whatever it is called.
    for path in sorted(files_in(folders), key=lambda p: git_hash(p.read_bytes()) not in hashes):
        before = dict(known)
        try:
            key, made_now = take(path, listing, known, today, had)
        except (ValueError, KeyError, TypeError) as exc:
            problems.append(f"{path.name} refused: {exc}")
            continue
        made[key] = made_now
        if known[key] is not before.get(key):
            new.append(known[key]["local_name"] + (" (fuller than before)" if key in before else ""))
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    keep, missing = set(), []
    for key, entry in known.items():
        target = kept(key)
        if key in made:
            replace(target, json.dumps(made[key], separators=(",", ":"), allow_nan=False) + "\n")
        elif not readings(target, entry):
            missing.append(entry["local_name"])
            continue
        keep.add(target.name)
    if missing:
        problems.append(f"{len(missing)} listed files not found: {', '.join(missing[:3])}{' and more' if len(missing) > 3 else ''}")
    for path in out.glob("*.json"):
        if path.name not in keep:
            path.unlink()                           # readings with no listed file behind them must not reach a race
    own = [e for k, e in known.items() if k not in listed]
    if own:
        replace(own_path, json.dumps(dict(schema_version=SCHEMA, sources=own), indent=1) + "\n")
    return {k: known[k] for k in known if known[k]["local_name"] + ".normalized.json" in keep}, new, problems


def race_days(courses):
    """The local days we raced, from the course files."""
    days = set()
    for path in courses:
        try:
            start = races.start_time(json.loads(Path(path).read_text(encoding="utf-8"))["metadata"])[0]
            start = datetime.fromisoformat(start.replace("Z", "+00:00"))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue                                # the build names a bad course file
        days.add((start + timedelta(hours=1)).date())
    return sorted(days)


def download(stations, days, known, folder, get=urllib.request.urlopen):
    """Get each station's file for each race day that is not here yet. Returns the problems. Nothing is trusted until `take` has checked it."""
    problems = []
    for day in days:
        for station in stations:
            if (station, day.isoformat()) in known:
                continue
            name = file_name(station, day)
            try:
                with get(ARCHIVE.format(site=station.lower(), day=day, name=name), timeout=30) as answer:
                    raw = answer.read(BIGGEST_FILE)
                if not raw.lstrip(b"\xef\xbb\xbf").startswith(b"DATE,TIME,"):
                    raise ValueError("the site sent something else")
            except (OSError, ValueError) as exc:
                problems.append(f"{name} could not be downloaded: {exc}")
                continue
            (Path(folder) / name).write_bytes(raw)
    return problems


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("list", help="the files we know are right, or empty for a regatta with no list")
    p.add_argument("own_list")
    p.add_argument("out")
    p.add_argument("folders", nargs="+")
    p.add_argument("--download", default="", help="stations to get race days from, by name")
    p.add_argument("--courses", nargs="*", default=[], help="the races' course files, for the days")
    a = p.parse_args()
    listing = json.loads(Path(a.list).read_text(encoding="utf-8")) if a.list else dict(sources=[], station_positions={})
    drop_in, days = a.folders[-1], race_days(a.courses)
    Path(drop_in).mkdir(parents=True, exist_ok=True)
    known, new, problems = prepare(listing, a.own_list, a.out, a.folders)
    if a.download:
        failed = download(a.download.split(), days, known, drop_in)
        known, more, problems = prepare(listing, a.own_list, a.out, a.folders)
        new, problems = new + more, problems + failed
    if new:
        print("new: " + ", ".join(new))
    for line in problems:
        print("PROBLEM: " + line)
    for day in days:
        if not any(kind != "tide" and when == day.isoformat() for kind, when in known):
            print(f"no wind file for {day.day} {day:%B}, so wind speed is not known" + (f". Put {file_name(FIRST_CHOICE, day)} in {drop_in} and run again" if a.list else ""))
    print(f"{len(known)} files ready")
    raise SystemExit(PROBLEMS if problems else 0)


if __name__ == "__main__":
    main()
