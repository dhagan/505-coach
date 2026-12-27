"""T15a: turn one race's files into its results page, with one command.

    python -m coach.race <folder of boat tracks> [<course file>]

Everything it writes stays private, in .private/races/<race>/. The tracks are only read.
What could not be worked out is listed at the end instead of being guessed.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import gzip
import hashlib
from html import unescape
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import time
import webbrowser
import zlib

from . import cohorts, conditions, debrief, habits, overlay, races, settings, target_card, targets, windcheck
from .config import resolve
from .course_context import name_start_marks
from .environment import race_day
from .fleet_inventory import MANIFEST_FIELDS, SAIL, make_manifest, sail_of
from .gate import digest
from .pipeline import CURRENT, ROOT, document, execute, inspect, output_path, race_stages, run, text

SCHEMA = "race-build-1"
TITLE = re.compile(r"Event: (.+), Race: (.+)")
# The debrief does these itself from the race-day wind and tide files, see debrief_extras.
LEFT_OUT = ("environment", "windcheck")
# Private wind and tide files, made by coach.weather. Used when no other folder is given.
WEATHER = Path(".private") / "environment"
# Written beside the stages for the debrief. Always made again, so an old one is never read.
EXTRAS = ("conditions", "windcheck", "targets", "habits")
PLAIN = {
    "viewer signal outside tracking interval":
        "The course file's start time is outside the time the boats were tracked, so the start cannot be found.",
    "a single primary start scenario is required":
        "The opening of the start gate could not be found from the guard boat's track.",
    "guard track lacks observations in signal window":
        "There is no guard boat track around the course file's start time.",
}


class Stop(Exception):
    """A problem the person running the command has to fix; its text is shown as it is."""


def track_title(path):
    """The event and race name written at the top of a track, or None."""
    try:
        with gzip.open(path) as f:
            head = f.read(4096).decode("utf-8", "replace")
    except (OSError, EOFError, zlib.error):
        return None
    name = re.search(r"<name>(.*?)</name>", head, re.S)
    return unescape(name[1]).strip() if name else None


def find_course(tracks):
    """The course file that clearly belongs to a track folder, or None."""
    tracks = Path(tracks)
    beside = tracks.name.replace("fleet", "course")
    found = [tracks / "course.json"]
    if beside != tracks.name:
        found += sorted(tracks.parent.glob(f"{beside}*/course.json"))
    found = [p for p in found if p.is_file()]
    return found[0] if len(found) == 1 else None


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def track_files(tracks):
    tracks = Path(tracks)
    if not tracks.is_dir():
        raise Stop(f"There is no folder at {tracks}")
    files = sorted(tracks.glob("*.kml.gz"))
    if not files:
        raise Stop(f"No boat tracks in {tracks}\nEach boat needs a file such as USA-9252.kml.gz")
    return files


def one_title(files):
    """The race that every one of these tracks says it is from."""
    titles = Counter(filter(None, map(track_title, files)))
    if not titles:
        raise Stop("None of the tracks could be read. They may be damaged or not fully downloaded.")
    if len(titles) > 1:
        raise Stop("The folder mixes tracks from different races:\n" +
                   "\n".join(f"  {n} tracks: {t}" for t, n in titles.most_common()))
    return next(iter(titles))


def read_course(path):
    path = Path(path)
    path = path / "course.json" if path.is_dir() else path
    if not path.is_file():
        raise Stop(f"There is no course file at {path}")
    try:
        raw = path.read_bytes()
        meta = json.loads(raw)["metadata"]
        meta["raceId"], meta["raceName"], meta["eventName"]
    except (ValueError, KeyError, TypeError):
        raise Stop(f"This is not a course file from the race viewer: {path}") from None
    try:
        return path, races.canonical(raw), meta
    except ValueError as exc:
        raise Stop(f"The {exc}. Use the original file.") from None


def good_track(tracks, row):
    """Can the whole track be read, and is it the one that was downloaded?"""
    try:
        content = gzip.decompress((Path(tracks) / row["source_kml_gz"]).read_bytes())
    except (OSError, EOFError, zlib.error):
        return False
    return hashlib.sha256(content).hexdigest() == row["source_sha256"].lower()


def read_manifest(tracks, files):
    """(rows, file bytes if unchanged, plain notes, sails with no file, sails with a damaged one).

    The rows are only the boats with a good track. The others are left out by name, and nothing of a damaged file is used.
    """
    path, notes = Path(tracks) / "manifest.csv", []
    if not path.is_file():
        rows, skipped = make_manifest(tracks)
        notes.append("There is no manifest.csv, so changes to the tracks since the download cannot be detected.")
        if skipped:
            notes.append("Left out, not a readable boat track: " + ", ".join(skipped))
        if not rows:
            raise Stop("None of the tracks could be read.")
        return rows, None, notes, [], [s for s in map(sail_of, skipped) if SAIL.fullmatch(s)]
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not MANIFEST_FIELDS.issubset(reader.fieldnames or ()):
            raise Stop(f"{path} is not a list of tracks from the race viewer.")
        rows = list(reader)
    here = {p.name for p in files}
    listed = {r["source_kml_gz"] for r in rows}
    if listed - here:
        notes.append("Left out, listed but the file is missing: " + ", ".join(sorted(listed - here)))
    if here - listed:
        notes.append("Left out, not listed in manifest.csv: " + ", ".join(sorted(here - listed)))
    absent = [r["sail"] for r in rows if r["source_kml_gz"] not in here]
    bad = [r for r in rows if r["source_kml_gz"] in here and not good_track(tracks, r)]
    if bad:
        notes.append("Left out, damaged or not the file that was downloaded: " + ", ".join(sorted(r["source_kml_gz"] for r in bad)))
    # Copied as it is when complete, so its hash still identifies the original list.
    whole = None if absent or bad else path.read_bytes().replace(b"\r\n", b"\n")
    return [r for r in rows if r["source_kml_gz"] in here and r not in bad], whole, notes, absent, [r["sail"] for r in bad]


def check_damaged(bad, good, needed):
    """Stop when a damaged track is one the race cannot do without, or when too many are damaged to compare fairly.

    Any damaged boat may have been a leader. Even if all of them were, enough real leaders must be left to compare with,
    by the two limits in config/coach.conf. The same number of boats other than ours must be left in a small fleet.
    """
    again = "Get this race's tracks again."
    for sail, who in needed.items():
        if sail in bad:
            raise Stop(f"The track of {who}, {sail}, is damaged or not the file that was downloaded. {again}")
    limits = settings.read()
    most = min(limits["LEADERS"] - limits["FEWEST_LEADERS"], len(bad) + good - 1 - limits["FEWEST_LEADERS"])
    if len(bad) > max(most, 0):
        raise Stop(f"Too many tracks are damaged for a fair comparison: {len(bad)} of {len(bad) + good} ({', '.join(sorted(bad))}). {again}")


def read_standings(path):
    """The owner's list of overall places, or what is wrong with it."""
    try:
        cohorts.read_results(path, None)
        return Path(path).read_bytes()
    except (OSError, ValueError) as exc:
        raise Stop(f"The standings cannot be used: {exc}\n{path} needs the columns overall_rank and sail, every place from 1 once, "
                   "and sails written as USA 9252.") from None


def prepare(tracks, course, root=ROOT, folder=None, gate_boat=None, standings=None, boat=None):
    """Check the files belong together and copy the small ones. Returns the race's description.

    `folder` is where the race is built; the last four are for a regatta that config/races.json does not list.
    """
    files = track_files(tracks)
    rows, whole, notes, absent, bad = read_manifest(tracks, files)
    title = one_title([p for p in files if sail_of(p.name) not in bad])
    match = TITLE.fullmatch(title)
    event_name, race_name = match.groups() if match else (title, title)
    raw = race = event = None
    if course:
        course, raw, meta = read_course(course)
        if (meta["eventName"].strip(), meta["raceName"].strip()) != (event_name, race_name):
            raise Stop(f"The tracks and the course file are from different races.\n  Tracks: {title}\n"
                       f"  Course: {document(meta['eventName'], meta['raceName'])}")
        event, race = races.find(meta["raceId"])
        if race is None:
            try:
                raw = name_start_marks(raw, gate_boat)
            except (ValueError, KeyError) as exc:
                raise Stop(f"The course file cannot be used: {exc}.") from None
    if event is None:                           # same event, so its standings still apply
        event = next((e for e in races.read_registry() if e["event"] == event_name), None)
        race = next((r for r in event["races"] if r["race"] == race_name), None) if event else None
    results = event["results"] if event else None
    if bad:
        ours = boat or resolve()[0]["subject_sail"]
        tracked_as = cohorts.read_aliases(Path(root) / results["aliases"]).get(ours, ours) if results and results["aliases"] else ours
        check_damaged(bad, len(rows), {gate_boat: "the gate boat", ours: "our own boat", tracked_as: "our own boat"})
    race_id = Path(folder).name if folder else race["id"] if race else slug(f"{event_name} {race_name}")
    if not race_id:
        raise Stop("The tracks do not name their race.")
    folder = Path(folder or Path(root) / ".private" / "races" / race_id).resolve()
    if (folder / "race.json").is_file():
        there = json.loads((folder / "race.json").read_text(encoding="utf-8"))
        if (there["event"], there["race"]) != (event_name, race_name):
            raise Stop(f"{folder} already holds {there['event']}, {there['race']}. Give this regatta its own REGATTA and OUT in its settings.")
    listed = read_standings(standings) if standings else None
    inputs = folder / "inputs"
    if inputs.exists():
        shutil.rmtree(inputs)                   # only ever holds copies made here
    (inputs / "splits").mkdir(parents=True)
    with (inputs / "manifest.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, sorted(MANIFEST_FIELDS), extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if whole:
        (inputs / "manifest.csv").write_bytes(whole)
    if listed:
        (inputs / "standings.csv").write_bytes(listed)
        results = dict(file=str(inputs / "standings.csv"), aliases=None, source="the standings file", as_of="not stated", status="provisional")
    if raw:
        (inputs / "course.json").write_bytes(raw)
        for p in sorted((course.parent / "splits").glob("[0-9][0-9].csv")):
            (inputs / "splits" / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
        if not any((inputs / "splits").iterdir()):
            notes.append("There are no split times from the viewer, so our mark times were not cross-checked.")
    else:
        notes.append("There is no course file, so there are no legs, start, tacks or results page: only the track replay.")
    if raw and races.start_time(meta)[1]:
        notes.append("The course file's start time is wrong. The start used here is our estimate from the gate boat's track, not official.")
    return dict(id=race_id, event=event_name, race=race_name, title=title, folder=folder, tracks=Path(tracks).resolve(),
                results=results, score_column=race["score_column"] if race and not listed else None,
                has_course=bool(raw), pinned=bool(raw and races.find(meta["raceId"])[1]), notes=notes,
                boats=len(rows), left_out=sorted(absent + bad), track_bytes=sum(p.stat().st_size for p in files))


def explain(stage):
    """Why a stage did not work, from its recorded log."""
    m = stage["manifest"]
    if m is None:
        return None
    if m["outcome"] == "succeeded":
        return "out of date, run the command again (" + "; ".join(r["text"] for r in stage["reasons"]) + ")"
    last = (m["log"].splitlines() or [""])[-1]
    message = last.partition("Error: ")[2] or last or "; ".join(m["problems"])
    return PLAIN.get(message, message)


def unanswered(tacks):
    """What the analyses ran on but could not tell, which a finished stage does not show."""
    names = lambda legs: ("leg " if len(legs) == 1 else "legs ") + ", ".join(str(x["leg"]) for x in legs)
    sides = [x for x in tacks["legs"] if x["kind"]]
    if not sides:
        return ["No leg could be told apart as upwind or downwind, so there is nothing on tacks, gybes, laylines, "
                "sides of the course or wind shifts."]
    beats = [x for x in sides if x["kind"] == "beat"]
    unclear = [x for x in beats if x["shift"]["status"] != "supported"]
    out = [] if beats else ["No upwind leg could be recognised, so there is nothing on tacks, laylines or wind shifts."]
    return out + ([f"Headers and lifts are not known on {names(unclear)}: port and starboard boats did not show "
                   "the same wind shift."] if unclear else [])


def assumed_beat(maneuvers):
    """Says so when speed alone could not show which legs were upwind."""
    return ["The boats sailed upwind and downwind at much the same speed, so we took leg 1 as upwind, as it always is "
            "after a gate start."] if any(r.get("label_basis") == "gate start" for r in maneuvers["leg_references"]) else []


def disagreements(check, limit_s=60):
    """Marks where at least one boat's time is far from the viewer's, so one of the two is wrong."""
    marks = [c["name"] for c in check["controls"] if c["max_absolute_s"] is not None and c["max_absolute_s"] > limit_s]
    return [f"At least one boat's time is more than {limit_s} s from the race viewer's at: {', '.join(dict.fromkeys(marks))}. "
            "Check a boat's legs before relying on them."] if marks else []


def page_flags(root=ROOT):
    """Analyses the results page accepts, from its own command line."""
    p, _ = execute(root, ["-m", "coach.results", "--help"])
    return set(re.findall(r"--(\w+)", p.stdout.decode("utf-8", "replace")))


def compare_races(race):
    """Refresh the comparison across this event's races. Returns (habits.json or None, problem)."""
    try:
        habits.update(race["folder"].parent, race["event"], (race["folder"].name, race["race"]))
        return race["folder"].parent / "habits.json", None
    except (OSError, ValueError, KeyError) as exc:
        return None, f"Across your races: {exc}"


def build_page(race, stages, ready, root=ROOT, across=None):
    """Write results.html from every current analysis. Returns (path or None, problem)."""
    folder = race["folder"]
    page, partial = folder / "results.html", folder / "results.partial.html"
    partial.unlink(missing_ok=True)
    if not {"fleet_inventory", "cohorts", "legs"} <= ready:
        return None, None
    made = {s.name: str(output_path(folder, s)) for s in stages}
    args = ["-m", "coach.results", made["fleet_inventory"], str(race["tracks"]), made["cohorts"], made["legs"], str(partial)]
    for name in sorted(page_flags(root) & ready - {"legs", "cohorts", "fleet_inventory"}):
        args += [f"--{name}", made[name]]
    if across:
        args += ["--habits", str(across)]
    p, _ = execute(root, args)
    if p.returncode or not partial.is_file():
        partial.unlink(missing_ok=True)
        return None, (text(p.stderr).splitlines() or ["no page was written"])[-1]
    os.replace(partial, page)
    return page, None


def build_targets(race, weather, station, tide=False):
    """This race's targets, with the event's from every built race whose files have not changed.

    Over the ground for the debrief. `tide` is only for the separate card.
    """
    folder, others = race["folder"], []
    for made in sorted(folder.parent.glob("*/race.json")):
        if made.parent != folder and json.loads(made.read_text(encoding="utf-8")).get("event") == race["event"]:
            others.append(made.parent)
    return targets.make([folder, *others], weather, {folder.name: race["tracks"]}, folder.name, station, tide)


def build_card(race, weather, station):
    """The printable tide-corrected target card. It stays out of the debrief, which uses speeds over the ground."""
    made, page = race["folder"] / targets.NAME[True], race["folder"] / "target-card.html"
    document = build_targets(race, weather, station, tide=True)
    debrief.write_private(made, targets.text(document))
    debrief.write_private(page, target_card.render(document))


def race_weather(folder, read, weather):
    """(what the conditions need to know of the race, the wind and tide files with readings during it, what was left out)."""
    cfg, _ = conditions.read_config()
    begin, end, basis = conditions.race_times(read["start"], read["places"], read["legs"], read["cohorts"]["subject"])
    where = conditions.mark_finder((folder / "inputs" / "course.json").read_bytes(), cfg)
    beats = conditions.course_beats(read["legs"], read["tacks"], where) if "tacks" in read else []
    times = [t for t in (begin, end, *(b[k] for b in beats for k in ("start_us", "end_us"))) if t is not None]
    files, left_out = race_day(weather, min(times), max(times), cfg["maximum_report_gap_s"] * 10 ** 6) if times else ([], [])
    return dict(start_us=begin, finish_us=end, beats=beats, start_basis=basis,
                start_line=where(0, begin) if begin is not None else None), files, left_out


def weather_changed(folder, weather):
    """Was this race built before its wind or tide arrived, or from other copies of the files?"""
    folder = Path(folder)
    read = {n: json.loads((folder / f"{n}.json").read_text(encoding="utf-8"))
            for n in ("start", "places", "legs", "cohorts", "tacks") if (folder / f"{n}.json").is_file()}
    if not {"start", "places", "legs", "cohorts"} <= set(read):
        return False                    # without these no wind can be used, see debrief_extras
    used = folder / debrief.FILES["conditions"]
    used = json.loads(used.read_text(encoding="utf-8")).get("provenance", {}).get("files_sha256", {}) if used.is_file() else {}
    return {p.name: digest(p) for p, _ in race_weather(folder, read, weather)[1]} != used


def debrief_extras(race, ready, weather, across=None):
    """Make the debrief's wind, tide, target and habit files from this run's stages.

    Returns (names made, what to know, what failed). Missing or bad weather files never stop a build.
    """
    folder, made, notes, problems = race["folder"], set(), [], []
    for name in EXTRAS:
        (folder / debrief.FILES[name]).unlink(missing_ok=True)
    for name in (targets.NAME[True], "target-card.html"):
        (folder / name).unlink(missing_ok=True)

    def attempt(title, name, work):
        try:
            value = work()
            if value is not None:
                debrief.write_private(folder / debrief.FILES[name], targets.text(value) if name == "targets" else
                                      json.dumps(value, indent=1, allow_nan=False) + "\n")
                made.add(name)
            return value
        except (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration, ArithmeticError) as exc:
            problems.append(f"{title}: {type(exc).__name__}: {exc}")
            return None

    if across:
        attempt("Habits in the debrief", "habits", lambda: json.loads(Path(across).read_text(encoding="utf-8")))
    else:
        notes.append("The debrief has nothing on habits: the comparison across races was not made.")
    lost = "so the debrief has nothing on wind, tide or target speeds."
    needed = {"start", "places", "legs", "cohorts"}
    weather = Path(weather)
    if not weather.is_dir() or not any(weather.glob("*.json")):
        notes.append(f"There are no wind or tide files in {weather}, {lost} Make them with: sh run.sh weather")
        return made, notes, problems
    if not needed <= ready:
        notes.append(f"The start, marks or legs of this race were not worked out, {lost}")
        return made, notes, problems
    read = {n: json.loads((folder / f"{n}.json").read_text(encoding="utf-8"))
            for n in (*needed, "tacks", "straightline") if n in ready}
    try:
        seen, files, left_out = race_weather(folder, read, weather)
    except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError) as exc:
        problems.append(f"Wind and tide: {type(exc).__name__}: {exc}")
        return made, notes, problems
    notes += [f"Wind and tide: left out, {line}." for line in left_out]
    if not files:
        notes.append(f"None of the wind or tide files in {weather} cover this race, {lost}")
        return made, notes, problems
    if not any(m["kind"] == "modeled_surface_current" for _, m in files):
        notes.append("There is no tide model file for this race, so the debrief has nothing on tide.")
    if not any(m["kind"] == "measured_station_wind" for _, m in files):
        notes.append("There is no wind station file for this race, so the debrief has nothing on wind or target speeds.")
    found = attempt("Wind and tide", "conditions", lambda: conditions.build(weather, files=files, **seen))
    if "tacks" in read:
        attempt("Do the wind stations agree?", "windcheck", lambda: windcheck.check(read["tacks"], files))
    if found and found["station"] and set(targets.NEEDED) <= ready:
        attempt("Target speeds", "targets", lambda: build_targets(race, weather, found["station"]))
        attempt("Target card", None, lambda: build_card(race, weather, found["station"]))
    elif found and found["station"]:
        notes.append("There are no target speeds: the turns or the upwind legs were not worked out.")
    return made, notes, problems


def build(tracks, course=None, root=ROOT, say=print, environment=None, boat=None, **regatta):
    """Run everything that is possible for one race and record what happened. `boat` is ours, when not the usual one."""
    clock, started = time.perf_counter(), datetime.now(timezone.utc)
    race = prepare(tracks, course, root, boat=boat, **regatta)
    folder = race["folder"]
    prepared = time.perf_counter() - clock
    for name in ("results.html", "race.json", "debrief.html", "debrief.json", "evidence.json"):  # an older page must not pass for this run's
        (folder / name).unlink(missing_ok=True)
    say(f"{race['event']}, {race['race']}: {race['boats']} boats")
    bases = dict(repo=root, inputs=folder / "inputs", fleet=race["tracks"])

    def attempt(finish_order, only=None):
        stages = race_stages(race["title"], race["results"], race["score_column"], finish_order, subject=boat, left_out=race["left_out"])
        names = [s.name for s in stages if s.name not in LEFT_OUT and
                 (race["has_course"] or s.name in ("fleet_inventory", "cohorts", "replay"))]
        titles = {s.name: s.title for s in stages}

        def tell(line):
            name, _, rest = line.partition(": ")
            say(f"  {titles[name]}: " + (rest if rest.startswith("current") or rest.startswith("succeeded")
                                         else "did not work" if rest.startswith("failed") else "not possible"))
        run(folder, bases, stages, root, only=only or names, say=tell)
        return stages, {n: s for n, s in inspect(folder, stages, root).items() if n in names}

    stages, states = attempt(race["has_course"])
    ready = {n for n, s in states.items() if s["status"] == CURRENT}
    if race["has_course"] and "cohorts" not in ready and "legs" not in ready:
        say("  The legs could not be found, so building the track replay without them.")
        stages, states = attempt(False, ("cohorts", "replay"))
        ready = {n for n, s in states.items() if s["status"] == CURRENT}
    page_clock = time.perf_counter()
    across, unmatched = compare_races(race) if {"cohorts", "legs"} <= ready else (None, None)
    page, problem = build_page(race, stages, ready, root, across)
    weather = Path(environment).resolve() if environment else Path(root).resolve() / WEATHER
    made, extra_notes, extra_problems = debrief_extras(race, ready, weather, across)
    tracks_page = folder / "tracks.html"
    tracks_page.unlink(missing_ok=True)
    if {"legs", "cohorts", "courseside", "gybes", "places", "fleet_inventory"} <= ready:
        try:
            if drawn := overlay.make(folder, race["tracks"]):
                debrief.write_private(tracks_page, drawn)
        except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError) as exc:
            extra_problems.append(f"Tracks and hotspots: {type(exc).__name__}: {exc}")
    # Read only current artifacts; stale files cannot feed a new debrief.
    data, hashes = debrief.load(folder, ready | made, folder / "habits.json" if "habits" in made else None)
    summary = debrief.build(data, hashes)
    debrief.write_private(folder / "debrief.json", json.dumps(summary, indent=2, allow_nan=False)+"\n")
    debrief.write_private(folder / "debrief.html", debrief.render(summary, "target-card.html" if (folder / "target-card.html").is_file() else None,
                                                                   "tracks.html" if tracks_page.is_file() else None))
    replay = output_path(folder, next(s for s in stages if s.name == "replay")) if "replay" in ready else None
    missing = [f"{s.title}: {explain(states[s.name])}" for s in stages
               if s.name in states and states[s.name]["manifest"] and s.name not in ready]
    load = lambda name: json.loads(output_path(folder, next(s for s in stages if s.name == name)).read_text(encoding="utf-8"))
    unknown = (assumed_beat(load("maneuvers")) if "maneuvers" in ready else []) + (
        unanswered(load("tacks")) if "tacks" in ready else []) + (
        disagreements(load("split_check")) if "split_check" in ready else [])
    if problem:
        missing.append(f"Results page: {problem}")
    if unmatched:
        missing.append(unmatched)
    missing += extra_problems
    cohorts = load("cohorts") if "cohorts" in ready else {}
    if regatta.get("standings") and (lost := [m["sail"] for m in cohorts.get("results", []) if m["identity_match"] == "unmatched"]):
        extra_notes.append(f"In the standings, but no track under that sail: {', '.join(lost)}.")
    record = dict(
        schema_version=SCHEMA, id=race["id"], event=race["event"], race=race["race"],
        started_utc=started.isoformat(timespec="seconds").replace("+00:00", "Z"),
        total_s=round(time.perf_counter() - clock, 1), prepare_s=round(prepared, 1),
        page_s=round(time.perf_counter() - page_clock, 1),
        stages=[dict(name=s.name, status=states[s.name]["status"],
                     seconds=(states[s.name]["manifest"] or {}).get("duration_s"), reason=None if s.name in ready else
                     explain(states[s.name]) or "an earlier step or an input is missing")
                for s in stages if s.name in states],
        debrief="debrief.html", debrief_inputs=sorted(data), page=page.name if page else None, replay=replay.name if replay else None, course_pinned=race["pinned"],
        boats=race["boats"], track_bytes=race["track_bytes"], notes=race["notes"] + cohorts.get("notes", []) + unknown + extra_notes,
        missing=missing, computer=dict(system=platform.platform(), processor=platform.processor(),
                                       cores=os.cpu_count(), python=platform.python_version()))
    (folder / "race.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return record, page or replay


def report(record, shown, say=print):
    if record["missing"]:
        say("\nDid not work:")
        for line in record["missing"]:
            say(f"  - {line}")
    if record["notes"]:
        say("\nGood to know:")
        for line in record["notes"]:
            say(f"  - {line}")
    minutes, seconds = divmod(round(record["total_s"]), 60)
    say(f"\nTook {minutes} min {seconds} s.")
    if record.get("debrief"):
        say(f"Debrief: {record['debrief']} (in the race output folder)")
    if record["page"]:
        say(f"Results page: {shown}")
    elif shown:
        say(f"No results page. Track replay: {shown}")
    else:
        say("Nothing could be built for this race.")


def ask(question):
    try:
        return input(question + "\n> ").strip().strip('"').strip()
    except EOFError:
        return ""


def main():
    sys.stdout.reconfigure(line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tracks", nargs="?", help="folder with one .kml.gz file per boat")
    p.add_argument("course", nargs="?", help="course.json from the race viewer; found by itself when it is alongside")
    p.add_argument("--environment", help="private folder of wind and tide files made by coach.weather "
                                         "(default: .private/environment)")
    p.add_argument("--folder", help="where to build it (default: .private/races/<race>)")
    p.add_argument("--boat", help="our sail number at this regatta (default: config/analysis-defaults.json)")
    p.add_argument("--gate-boat", help="the course file's name for the start mark that opens the gate, when it is not PIN")
    p.add_argument("--standings", help="overall places so far: a CSV with the columns overall_rank and sail")
    p.add_argument("--open", action="store_true", help="open the page when it is ready")
    a = p.parse_args()
    try:
        asked = not a.tracks
        tracks = a.tracks or ask("Drag the folder with the boat tracks onto this window, then press Enter.")
        if not tracks:
            raise Stop("No folder was given.")
        course = a.course or find_course(tracks)
        if course and not a.course:
            print(f"Using the course file {course}")
        if not course and asked:
            course = ask("Now drag the course file onto this window and press Enter. "
                         "If you do not have one, just press Enter.") or None
        record, shown = build(tracks, course, environment=a.environment, boat=a.boat, folder=a.folder, gate_boat=a.gate_boat, standings=a.standings)
        report(record, shown)
    except Stop as exc:
        raise SystemExit(f"\n{exc}")
    if a.open and shown:
        webbrowser.open(shown.as_uri())
    raise SystemExit(int(not record["page"]))


if __name__ == "__main__":
    main()
