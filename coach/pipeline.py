"""T16a: run pipeline stages and judge, from recorded hashes, which are still current.

Each run writes one manifest per stage. Status is always derived by re-hashing what
the manifest names; nothing here records or assumes that a stage is correct.
"""
import argparse
import ast
from collections import namedtuple
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time

from . import races

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "stage-manifest-1"
TESTS = "tests"
CURRENT, STALE, FAILED, NOT_RUN = "current", "stale", "failed", "not_run"

# base: "repo", "inputs", "fleet" or "environment"; glob selects files in a directory.
Input = namedtuple("Input", "base path glob", defaults=(None,))
# args: "@out", "@<input>" and "@<upstream>" become paths, "@<input>*" its matched files.
# output is a file, or a directory when it ends in "/". Without "@out", stdout is the output.
Stage = namedtuple("Stage", "name title task module args output inputs upstream configs assets docs",
                   defaults=((), (), (), ()))

FLEET = Input("fleet", "", "*.kml.gz")
COURSE = Input("inputs", "course.json")
# The same stages for every race. race_stages() fills in what differs between races.
STAGES = (
    Stage("fleet_inventory", "Fleet inventory", "T06", "coach.fleet_inventory",
          ("@manifest", "@fleet", "--expected-document", "{document}"),
          "fleet_inventory.json", {"manifest": Input("inputs", "manifest.csv"), "fleet": FLEET},
          docs=("plan/validation/race1-fleet.md",)),
    Stage("cohorts", "Results and cohorts", "T06", "coach.cohorts",
          (), "cohorts.json", {}, ("fleet_inventory",), ("config/analysis-defaults.json",),
          docs=("plan/validation/race1-fleet.md",)),
    Stage("replay", "Track replay", "T08", "coach.replay",
          ("@fleet_inventory", "@fleet", "@cohorts", "@out"), "replay.html", {"fleet": FLEET},
          ("fleet_inventory", "cohorts"),
          assets=("coach/web/replay.html", "coach/web/replay-model.js", "coach/web/replay-ui.js"),
          docs=("plan/validation/replay.md",)),
    Stage("course_window", "Course window", "T09", "coach.course_context",
          ("@course", "@out"), "course-window.json", {"course": COURSE},
          docs=("plan/validation/gate-regression.md",)),
    Stage("gate", "Gate geometry", "T09", "coach.gate",
          ("@fleet_inventory", "@fleet", "@course_window", "@out"), "gate-analysis.json",
          {"fleet": FLEET}, ("fleet_inventory", "course_window"), ("config/gate-defaults.json",),
          docs=("plan/validation/gate-regression.md",)),
    Stage("legs", "Leg event graph", "T10a", "coach.legs",
          ("@fleet_inventory", "@fleet", "@course", "@out"), "legs.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory",),
          ("config/legs-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-legs.md",)),
    Stage("split_check", "Split cross-check", "T10a", "coach.split_check",
          ("@legs", "@splits*"), "split-check.json",
          {"splits": Input("inputs", "splits", "[0-9][0-9].csv")}, ("legs",),
          docs=("plan/validation/race1-legs.md",)),
    Stage("maneuvers", "Tacks, gybes, roundings", "T10b", "coach.maneuvers",
          ("@legs", "@fleet_inventory", "@fleet", "@course", "@out"), "maneuvers.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "legs"),
          ("config/maneuvers-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-maneuvers.md",)),
    Stage("tacks", "Tacks, headers and lifts", "T21, T27", "coach.tacks",
          ("@legs", "@maneuvers", "@fleet_inventory", "@fleet", "@course", "@out"), "tacks.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "legs", "maneuvers"),
          ("config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-tacks.md",)),
    Stage("straightline", "Straight-line speed by tack", "T22", "coach.straightline",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "straightline.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/straightline-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-straightline.md",)),
    Stage("laylines", "Laylines and overstanding", "T28", "coach.laylines",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "laylines.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/laylines-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-laylines.md",)),
    Stage("topcone", "Top of the beat", "T34", "coach.topcone",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "topcone.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/topcone-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-topcone.md",)),
    Stage("turncost", "Cost of each tack and gybe", "T23", "coach.turncost",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "turncost.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/turncost-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-turncost.md",)),
    Stage("start", "Gate start", "T26", "coach.start",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "start.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/start-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-start.md",)),
    Stage("courseside", "Side of the beat", "T29", "coach.courseside",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "courseside.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/courseside-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-courseside.md",)),
    Stage("places", "Places gained and lost", "T25", "coach.places",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "places.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/places-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-places.md",)),
    Stage("shifts", "Answering the wind shifts", "T27", "coach.shifts",
          ("@tacks", "@cohorts", "@out"), "shifts.json", {}, ("tacks", "cohorts"),
          ("config/shifts-defaults.json",),
          docs=("plan/validation/race1-shifts.md",)),
    Stage("timesplit", "Where the time went", "T24", "coach.timesplit",
          ("@legs", "@turncost", "@cohorts", "@out"), "timesplit.json", {}, ("legs", "turncost", "cohorts"),
          ("config/timesplit-defaults.json",),
          docs=("plan/validation/race1-timesplit.md",)),
    Stage("heldspeed", "Speed early to late", "T31", "coach.heldspeed",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "heldspeed.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/heldspeed-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-heldspeed.md",)),
    Stage("roundings", "Mark roundings, in and out", "T23, T34", "coach.roundings",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "roundings.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/roundings-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-roundings.md",)),
    Stage("gybes", "Gybes and side of the run", "T29", "coach.gybes",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "gybes.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/gybes-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-gybes.md",)),
    Stage("gatechoice", "Which gate mark", "T34", "coach.gatechoice",
          ("@legs", "@maneuvers", "@cohorts", "@fleet_inventory", "@fleet", "@course", "@out"), "gatechoice.json",
          {"fleet": FLEET, "course": COURSE}, ("fleet_inventory", "cohorts", "legs", "maneuvers"),
          ("config/gatechoice-defaults.json", "config/tacks-defaults.json", "config/gate-defaults.json"),
          docs=("plan/validation/race1-gatechoice.md",)),
    Stage("environment", "Wind and tide", "T11b", "coach.environment_batch",
          ("@sources", "@files", "@out"), "environment/",
          {"sources": Input("repo", "config/hayling-environment-sources.json"),
           "files": Input("environment", "", "*")},
          docs=("plan/validation/environment-source-inventory.md",)),
    Stage("windcheck", "Do the wind stations agree?", "T11c", "coach.windcheck",
          ("@tacks", "@environment", "@out"), "windcheck.json", {}, ("tacks", "environment"),
          ("config/windcheck-defaults.json",),
          docs=("plan/validation/race1-windcheck.md",)),
)


def document(event, race):
    """The title every track of one race carries."""
    return f"Event: {event}, Race: {race}"


def cohort_inputs(results, score_column, finish_order=True, subject=None, left_out=()):
    """Arguments, inputs and upstream stages for the boat groups.

    `results` is the published-results entry of config/races.json, or None. Without this
    race's own scores the race group comes from the GPS finish order, if there are legs.
    """
    args = ["@results" if results else "-", "@fleet_inventory", *(["--subject", subject] if subject else []),
            *(x for sail in left_out for x in ("--left-out", sail))]
    if results and results["aliases"]:
        args += ["--aliases", "@aliases"]
    args += ["--results-source", results["source"] if results else "none",
             "--results-as-of", results["as_of"] if results else "none",
             "--results-status", results["status"] if results and score_column else "unpublished"]
    inputs = {role: Input("repo", results[key]) for role, key in (("results", "file"), ("aliases", "aliases"))
              if results and results[key]}
    if results and score_column:
        return (*args, *(["--score-column", score_column] if score_column != "r1_score" else [])), inputs, (
            "fleet_inventory",)
    if finish_order:
        return (*args, "--finish-order", "@legs"), inputs, ("fleet_inventory", "legs")
    return tuple(args), inputs, ("fleet_inventory",)


def race_stages(title, results=None, score_column=None, finish_order=True, course="course.json", docs=False, subject=None, left_out=()):
    """The stage list for one race. Evidence notes are linked only for the race they describe."""
    out = []
    for s in STAGES:
        inputs = {k: i._replace(path=course) if i == COURSE else i for k, i in s.inputs.items()}
        s = s._replace(args=tuple(title if a == "{document}" else a for a in s.args), inputs=inputs,
                       docs=s.docs if docs else ())
        if "course" in inputs:
            s = s._replace(configs=(*s.configs, "config/races.json"))
        if s.name == "cohorts":
            args, inputs, upstream = cohort_inputs(results, score_column, finish_order, subject, left_out)
            s = s._replace(args=args, inputs=inputs, upstream=upstream)
        out.append(s)
    return tuple(out)


def configured_stages(race_id, **options):
    event, race = races.find(race_id)
    return race_stages(document(event["event"], race["race"]), event["results"], race["score_column"], **options)


RACE1 = configured_stages("hayling-2026-race-1", course="course-r1-original.json", docs=True)


# --- hashing -----------------------------------------------------------------

def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def members(path, glob=None):
    path = Path(path)
    if path.is_dir():
        return sorted(p for p in path.glob(glob or "*") if p.is_file())
    return [path] if path.is_file() else []


def describe(path, glob=None, cache=None):
    """Hash a file or a directory's matching files; sha256 is None when nothing is there."""
    key = (str(path), glob)
    if cache is not None and key in cache:
        return cache[key]
    files = members(path, glob)
    if Path(path).is_file():
        sha = file_hash(path)
    else:
        sha = fingerprint([[p.name, file_hash(p)] for p in files]) if files else None
    out = dict(path=str(path), glob=glob, sha256=sha, files=len(files),
               bytes=sum(p.stat().st_size for p in files))
    if cache is not None:
        cache[key] = out
    return out


@lru_cache(maxsize=None)
def imports_in(source):
    """[(dots, module, names)] of every import in a file's source. Kept, as every stage asks about the same files."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [(0, a.name, ()) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            found.append((node.level, node.module or "", tuple(a.name for a in node.names)))
    return found


def code_files(root, module, assets=()):
    """Source of a module and everything it imports from its own package, any depth."""
    root, package = Path(root), module.split(".")[0]
    found, queue = set(), [module]
    while queue:
        name = queue.pop()
        path = root.joinpath(*name.split(".")).with_suffix(".py")
        if not path.is_file():
            path = root.joinpath(*name.split("."), "__init__.py")
        rel = path.relative_to(root).as_posix()
        if rel in found or not path.is_file():
            continue
        found.add(rel)
        parent = name.split(".") if path.name == "__init__.py" else name.split(".")[:-1]
        for dots, name, names in imports_in(path.read_bytes()):
            base = parent[:len(parent) - dots + 1] if dots else []
            target = ".".join(base + (name.split(".") if name else []))
            if target.split(".")[0] == package:
                queue += [target] + [f"{target}.{n}" for n in names]
    return hash_files(root, found | set(assets))


def hash_files(root, names):
    return {n: file_hash(Path(root) / n) if (Path(root) / n).is_file() else None for n in sorted(names)}


def test_files(root):
    """Everything the suite can read from the repository, so any edit makes its result stale."""
    root = Path(root)
    return hash_files(root, [p.relative_to(root).as_posix()
                             for top in ("coach", "tests", "config", "data")
                             for p in (root / top).rglob("*")
                             if p.is_file() and "__pycache__" not in p.parts])


def definition(stage):
    d = stage._asdict()
    return fingerprint({k: d[k] for k in ("module", "args", "output", "inputs", "upstream", "configs", "assets")})


def revision(root):
    def git(*args):
        try:
            p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        except OSError:
            return None
        return p.stdout if p.returncode == 0 else None
    commit, changes = git("rev-parse", "HEAD"), git("status", "--porcelain")
    return dict(commit=commit.strip() if commit else None,
                branch=(git("rev-parse", "--abbrev-ref", "HEAD") or "").strip() or None,
                dirty=None if changes is None else bool(changes.strip()),
                uncommitted=[] if changes is None else [line[3:] for line in changes.splitlines()])


# --- manifests ---------------------------------------------------------------

def manifest_path(out, name):
    return Path(out) / "manifests" / f"{name}.json"


def write_manifest(out, manifest):
    path = manifest_path(out, manifest["stage"])
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".partial")
    partial.write_text(json.dumps(manifest, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(partial, path)


def read_manifest(out, name):
    """(manifest, problem). A missing manifest is neither."""
    path = manifest_path(out, name)
    if not path.is_file():
        return None, None
    try:
        m = json.loads(path.read_text(encoding="utf-8"))
        if m["schema_version"] != SCHEMA or m["stage"] != name or m["outcome"] not in ("succeeded", "failed"):
            raise ValueError
        m["inputs"], m["outputs"], m["code"], m["config"], m["upstream"], m["definition_sha256"]
        return m, None
    except (OSError, ValueError, KeyError, TypeError):
        return None, f"manifest is unreadable or not {SCHEMA}"


def schema_versions(path):
    found = set()
    for p in members(path):
        try:
            value = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(value, dict) and value.get("schema_version"):
            found.add(str(value["schema_version"]))
    return sorted(found)


# --- running -----------------------------------------------------------------

def ordered(stages):
    """Upstream first; rejects unknown names and cycles."""
    by_name, done, out = {s.name: s for s in stages}, set(), []

    def visit(name, trail=()):
        if name in trail:
            raise ValueError("cyclic stage dependency: " + " -> ".join((*trail, name)))
        if name not in done:
            for up in by_name[name].upstream:
                if up not in by_name:
                    raise ValueError(f"unknown upstream stage {up}")
                visit(up, (*trail, name))
            done.add(name)
            out.append(by_name[name])
    for s in stages:
        visit(s.name)
    return out


def output_path(out, stage):
    return Path(out).resolve() / stage.output.rstrip("/")


def locate(stage, stages, bases, out):
    """Resolve every input of a stage to a path, including upstream outputs."""
    by_name, found = {s.name: s for s in stages}, {}
    for role, i in stage.inputs.items():
        base = bases.get(i.base)
        found[role] = (None if base is None else (Path(base) / i.path).resolve(), i.glob)
    for up in stage.upstream:
        found[up] = (output_path(out, by_name[up]), None)
    return found


def command(stage, located, target):
    args = []
    for a in stage.args:
        if not a.startswith("@"):
            args.append(a)
        elif a == "@out":
            args.append(str(target))
        elif a.endswith("*"):
            args += map(str, members(*located[a[1:-1]]))
        else:
            args.append(str(located[a[1:]][0]))
    return args


def remove(path):
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def execute(root, args):
    started, clock = datetime.now(timezone.utc), time.perf_counter()
    p = subprocess.run([sys.executable, *args], cwd=root, capture_output=True,
                       env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"})
    timing = dict(started_utc=started.isoformat(timespec="seconds").replace("+00:00", "Z"),
                  duration_s=round(time.perf_counter() - clock, 3))
    return p, timing


def text(raw, limit=4000):
    value = raw.decode("utf-8", "replace").replace("\r\n", "\n").strip()
    return value if len(value) <= limit else "[start omitted]\n" + value[-limit:]


def run_stage(stage, stages, bases, out, root=ROOT):
    """Execute one stage and write its manifest. Raises FileNotFoundError before running
    if an input is absent, so a stage that never started never gets a manifest."""
    out = Path(out).resolve()
    if "docs" in out.parts:
        raise ValueError("private output required")
    located = locate(stage, stages, bases, out)

    def snapshot():
        return ({r: describe(p, g) if p else dict(path=None, sha256=None) for r, (p, g) in located.items()},
                code_files(root, stage.module, stage.assets), hash_files(root, stage.configs))
    before = snapshot()
    inputs, code, config = before
    missing = [r for r, i in inputs.items() if i["sha256"] is None] + [c for c, h in config.items() if h is None]
    if missing:
        raise FileNotFoundError("missing input: " + ", ".join(missing))
    out.mkdir(parents=True, exist_ok=True)
    final = output_path(out, stage)
    partial = final.with_name(final.name + ".partial")
    remove(partial)
    git = revision(root)
    args = ["-m", stage.module, *command(stage, located, partial)]
    p, timing = execute(root, args)
    to_stdout = "@out" not in stage.args
    if to_stdout:
        partial.write_bytes(p.stdout.replace(b"\r\n", b"\n"))
    problems = []
    if p.returncode:
        problems.append(f"exit code {p.returncode}")
    if not members(partial) or not describe(partial)["bytes"]:
        problems.append("no output written")
    if snapshot() != before:
        problems.append("inputs, code or configuration changed while the stage ran")
    outputs = {}
    if not problems:
        remove(final)
        os.replace(partial, final)
        schemas = schema_versions(final)
        if not schemas and not to_stdout:
            try:
                schemas = [json.loads(p.stdout)["schema_version"]]
            except (ValueError, KeyError, TypeError):
                pass
        outputs[stage.output] = dict(describe(final), schema_versions=schemas)
    else:
        remove(partial)
    manifest = dict(
        schema_version=SCHEMA, stage=stage.name, outcome="failed" if problems else "succeeded",
        problems=problems, exit_code=p.returncode, command=["python", *args],
        definition_sha256=definition(stage), inputs=inputs, outputs=outputs,
        config={c: dict(sha256=h, schema_version=(schema_versions(Path(root) / c) or [None])[0])
                for c, h in config.items()},
        code=code, revision=git, python=platform.python_version(), **timing,
        upstream={u: inputs[u]["sha256"] for u in stage.upstream},
        log=text(p.stderr if problems or to_stdout else p.stdout))
    write_manifest(out, manifest)
    return manifest


def parse_unittest(log, exit_code):
    """Counts from unittest's own closing summary; None when it never printed one."""
    ran = re.findall(r"^Ran (\d+) tests? in ([\d.]+)s", log, re.M)
    verdict = re.findall(r"^(OK|FAILED|NO TESTS RAN)(?: \((.*)\))?\s*$", log, re.M)
    if not ran or not verdict:
        return None
    counts = {k.strip(): int(v) for k, v in
              (part.split("=") for part in verdict[-1][1].split(",") if "=" in part)}
    ok = exit_code == 0 and verdict[-1][0] == "OK" and int(ran[-1][0]) > 0
    r = dict(ran=int(ran[-1][0]), seconds=float(ran[-1][1]), ok=ok,
             failures=counts.get("failures", 0), errors=counts.get("errors", 0),
             skipped=counts.get("skipped", 0), expected_failures=counts.get("expected failures", 0),
             unexpected_successes=counts.get("unexpected successes", 0),
             problems=re.findall(r"^((?:FAIL|ERROR): .+?)\s*$", log, re.M),
             skips=[s[1] or s[0] for s in re.findall(r"""\.\.\. skipped (?:'(.*)'|"(.*)")\s*$""", log, re.M)])
    # A subtest failure counts more than once, so passes are only derivable from a clean run.
    r["passed"] = r["ran"] - r["skipped"] - r["expected_failures"] if ok else None
    return r


def run_tests(out, root=ROOT):
    before, git = test_files(root), revision(root)
    args = ["-m", "unittest", "discover", "-s", "tests", "-v"]
    p, timing = execute(root, args)
    log = p.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
    results, problems = parse_unittest(log, p.returncode), []
    if results is None:
        problems.append("no unittest summary found")
    elif not results["ok"]:
        problems.append("the test run did not pass")
    if p.returncode:
        problems.append(f"exit code {p.returncode}")
    if test_files(root) != before:
        problems.append("repository files changed while the tests ran")
    manifest = dict(schema_version=SCHEMA, stage=TESTS, outcome="failed" if problems else "succeeded",
                    problems=problems, exit_code=p.returncode, command=["python", *args],
                    definition_sha256=None, inputs={}, outputs={}, config={}, code=before, revision=git,
                    python=platform.python_version(), **timing, upstream={}, results=results,
                    log=text(p.stderr))
    write_manifest(out, manifest)
    return manifest


# --- judging -----------------------------------------------------------------

def differences(kind, recorded, now):
    out, label = [], f"{kind} " if kind in ("input", "output") else ""
    for name in sorted(set(recorded) | set(now)):
        a, b = recorded.get(name), now.get(name)
        if a != b:
            how = "is missing" if b is None else "was added" if a is None else "changed"
            out.append(dict(kind=kind, name=name, was=a, now=b, text=f"{label}{name} {how}"))
    return out


def inspect(out, stages=RACE1, root=ROOT):
    """Re-hash what each manifest names and derive every stage's status."""
    cache, code_cache, result = {}, {}, {}
    for stage in ordered(stages):
        m, problem = read_manifest(out, stage.name)
        reasons = []
        if problem:
            status, reasons = FAILED, [dict(kind="manifest", text=problem)]
        elif m is None:
            status, reasons = NOT_RUN, [dict(kind="manifest", text="no manifest recorded")]
        else:
            if m["definition_sha256"] != definition(stage):
                reasons.append(dict(kind="command", text="stage command or declared inputs changed"))
            key = (stage.module, stage.assets)
            if key not in code_cache:
                code_cache[key] = code_files(root, *key)
            reasons += differences("code", m["code"], code_cache[key])
            reasons += differences("config", {k: v["sha256"] for k, v in m["config"].items()},
                                   hash_files(root, m["config"]))
            for kind, group in (("input", m["inputs"]), ("output", m["outputs"])):
                reasons += differences(kind, {k: v["sha256"] for k, v in group.items()},
                                       {k: describe(v["path"], v["glob"], cache)["sha256"] for k, v in group.items()})
            for up in stage.upstream:
                if result[up]["status"] != CURRENT:
                    reasons.append(dict(kind="upstream", name=up,
                                        text=f"upstream {up} is {result[up]['status'].replace('_', ' ')}"))
            status = FAILED if m["outcome"] == "failed" else STALE if reasons else CURRENT
            reasons = [dict(kind="run", text=t) for t in m["problems"]] + reasons
        result[stage.name] = dict(status=status, reasons=reasons, manifest=m)
    return result


def inspect_tests(out, root=ROOT):
    m, problem = read_manifest(out, TESTS)
    if problem:
        return dict(status=FAILED, reasons=[dict(kind="manifest", text=problem)], manifest=None)
    if m is None:
        return dict(status=NOT_RUN, reasons=[dict(kind="manifest", text="no test run recorded")], manifest=None)
    reasons = differences("file", m["code"], test_files(root))
    status = FAILED if m["outcome"] == "failed" else STALE if reasons else CURRENT
    return dict(status=status, reasons=[dict(kind="run", text=t) for t in m["problems"]] + reasons, manifest=m)


def run(out, bases, stages=RACE1, root=ROOT, only=(), force=False, say=print):
    """Run what is not current, upstream first. Returns True if everything asked for is current."""
    unknown = set(only) - {s.name for s in stages}
    if unknown:
        raise ValueError("unknown stage: " + ", ".join(sorted(unknown)))
    complete = True
    for stage in ordered(stages):
        if only and stage.name not in only:
            continue
        state = inspect(out, stages, root)
        if state[stage.name]["status"] == CURRENT and not force:
            say(f"{stage.name}: current, not rerun")
            continue
        blocked = [u for u in stage.upstream if state[u]["status"] != CURRENT]
        if blocked:
            say(f"{stage.name}: skipped, upstream not current: {', '.join(blocked)}")
            complete = False
            continue
        try:
            m = run_stage(stage, stages, bases, out, root)
        except FileNotFoundError as exc:
            say(f"{stage.name}: skipped, {exc}")
            complete = False
            continue
        say(f"{stage.name}: {m['outcome']} in {m['duration_s']:.1f} s" + "".join(f"; {p}" for p in m["problems"]))
        complete &= m["outcome"] == "succeeded"
    return complete


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default=str(ROOT / ".private" / "pipeline"), help="private output directory")
    sub = p.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run", help="run stages that are not current")
    r.add_argument("stage", nargs="*", help="only these stages; default all")
    r.add_argument("--inputs", required=True, help="directory with manifest.csv, course-r1-original.json, splits/")
    r.add_argument("--fleet", required=True, help="directory of original .kml.gz tracks")
    r.add_argument("--environment", help="directory of the pinned wind and current files")
    r.add_argument("--force", action="store_true", help="rerun even when current")
    sub.add_parser("test", help="run the unit suite and record its result")
    sub.add_parser("status", help="re-hash and print status; runs nothing")
    a = p.parse_args()
    if a.action == "run":
        bases = dict(repo=ROOT, inputs=a.inputs, fleet=a.fleet, environment=a.environment)
        raise SystemExit(int(not run(a.out, bases, only=a.stage, force=a.force)))
    if a.action == "test":
        m = run_tests(a.out)
        print(f"tests: {m['outcome']}; {json.dumps(m['results'])}")
        raise SystemExit(int(m["outcome"] != "succeeded"))
    for name, s in {**inspect(a.out), TESTS: inspect_tests(a.out)}.items():
        print(f"{name}: {s['status']}" + "".join(f"\n    {r['text']}" for r in s["reasons"]))


if __name__ == "__main__":
    main()
