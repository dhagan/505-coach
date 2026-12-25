"""T16b: change one setting on a made-up race and watch what follows, for real.

Copies the program into a temporary folder, runs the real pipeline runner there, and
writes a page from what happened. Changes no project file and needs no race tracks.
"""
import argparse
from contextlib import contextmanager
import csv
import difflib
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from datetime import datetime

from . import dashboard, pipeline
from .gate import SEC
from .pipeline import CURRENT, RACE1, ROOT, STALE, Input, Stage

SETTINGS, SETTING, NEW_VALUE = "config/tacks-defaults.json", "header_threshold_deg", 4
BOAT = "USA 1"
RACE = Input("inputs", "race.json")
STAGES = (
    Stage("cohorts", "Results and comparison boats", "T06", "coach.cohorts",
          ("@results", "@inventory", "--subject", BOAT, "--race-size", "5", "--overall-size", "5",
           "--results-source", "made up for the tutorial", "--results-as-of", "made up",
           "--results-status", "provisional"),
          "cohorts.json", {"results": Input("inputs", "results.csv"), "inventory": Input("inputs", "inventory.json")},
          configs=("config/analysis-defaults.json",)),
    Stage("maneuvers", "Tacks, gybes, roundings", "T10b", "coach.tutorial_stage",
          ("maneuvers", "@race", "@out"), "maneuvers.json", {"race": RACE},
          configs=("config/maneuvers-defaults.json",)),
    Stage("tacks", "Headers and lifts", "T21", "coach.tutorial_stage",
          ("tacks", "@race", "@maneuvers", "@out"), "tacks.json", {"race": RACE}, ("maneuvers",), (SETTINGS,)),
    Stage("shifts", "Answering the wind shifts", "T27", "coach.shifts",
          ("@tacks", "@cohorts", "@out"), "shifts.json", {}, ("tacks", "cohorts"), ("config/shifts-defaults.json",)),
    Stage("turncost", "Cost of each tack and gybe", "T23", "coach.tutorial_stage",
          ("turncost", "@race", "@maneuvers", "@cohorts", "@out"), "turncost.json", {"race": RACE},
          ("maneuvers", "cohorts"), ("config/turncost-defaults.json", SETTINGS)),
)
# The tests of the analyses used here. test_laylines supplies made-up boats to test_turncost.
TESTS = ("test_cohorts.py", "test_laylines.py", "test_maneuvers.py", "test_shifts.py", "test_tacks.py", "test_turncost.py")
WORDS = {"current": "Up to date", "stale": "Out of date", "failed": "Failed", "not_run": "Not run"}
STYLE = """:root{color-scheme:light dark;--line:#8886;--soft:light-dark(#f1f5f9,#1e293b)}
*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;max-width:56rem;margin:auto;padding:1.25rem;
background:light-dark(#fff,#0f172a);color:light-dark(#0f172a,#e2e8f0)}h1,h2{line-height:1.25}h2{margin-top:2.25rem}
code,pre{font:.875em/1.5 ui-monospace,Consolas,monospace;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:var(--soft);border-radius:6px;padding:.8rem;margin:.75rem 0}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;margin:.75rem 0;font-variant-numeric:tabular-nums}
td,th{border-bottom:1px solid var(--line);padding:.45rem .5rem;text-align:left;vertical-align:top}
.lead{font-size:1.1rem}.stale{font-weight:700;color:light-dark(#9a3412,#fdba74)}
.note{border-left:4px solid light-dark(#0369a1,#7dd3fc);padding:.1rem 1rem;background:var(--soft)}
@media(max-width:480px){td,th{padding:.4rem .3rem;font-size:.875rem}}"""


class Report:
    """Prints each step as it happens and keeps the same content for the page."""

    def __init__(self, say=print):
        self.say, self.steps = say, []

    def step(self, title):
        self.steps.append((title, []))
        self.say(f"\nSTEP {len(self.steps)}. {title}")

    def text(self, value):
        self.steps[-1][1].append(("text", value))
        self.say(value)

    def output(self, value):
        self.steps[-1][1].append(("output", value))
        self.say("\n".join("    " + line for line in value.splitlines()))

    def table(self, head, rows):
        rows = [[str(c) for c in r] for r in rows]
        self.steps[-1][1].append(("table", head, rows))
        wide = [max(map(len, c)) for c in zip(head, *rows)]
        for r in (head, *rows):
            self.say("    " + "  ".join(c.ljust(w) for c, w in zip(r, wide)).rstrip())


def expect(ok, problem):
    if not ok:
        raise RuntimeError(f"The tutorial stopped, and wrote no page: {problem}")


def project_files(root=ROOT):
    """Hashes of the project files, by the same rule that dates test results, plus the documents."""
    documents = [p.relative_to(root).as_posix() for d in ("plan", "docs") for p in (Path(root) / d).rglob("*") if p.is_file()]
    return {**pipeline.test_files(root), **pipeline.hash_files(root, documents)}


def affected(stages, settings=SETTINGS):
    """Stages that read a settings file, and everything built on them, in running order."""
    first = [s.name for s in stages if settings in s.configs]
    hit = set(first).union(*(dashboard.downstream(stages, n) for n in first))
    return [s.name for s in pipeline.ordered(stages) if s.name in hit]


def build(folder):
    """A practice copy of the program, with a made-up race from the project's own test fixtures."""
    for name in ("coach", "config"):
        shutil.copytree(ROOT / name, folder / name, ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("tests", "inputs"):
        (folder / name).mkdir()
    for name in TESTS:
        shutil.copy(ROOT / "tests" / name, folder / "tests")
    if str(ROOT / "tests") not in sys.path:
        sys.path.append(str(ROOT / "tests"))
    import test_maneuvers
    import test_tacks
    from .tutorial_stage import save_race
    paths = {f"USA {n}": test_tacks.boat(n * 25, test_tacks.swing, test_tacks.swing) for n in range(1, 13)}
    legs = [0, test_tacks.BEAT_S + 1.5, test_tacks.BEAT_S + 3 + test_tacks.RUN_S]
    save_race(folder / "inputs/race.json", "Made-up race", paths, test_maneuvers.event_graph(paths, dict.fromkeys(paths, legs)))
    with (folder / "inputs/results.csv").open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("overall_rank", "sail", "r1_score"), *((n, s, n) for n, s in enumerate(paths, 1))])
    tracks = [dict(sail=s, state="verified_nonempty", quality=dict(supported_edges=sum(p.support))) for s, p in paths.items()]
    (folder / "inputs/inventory.json").write_text(json.dumps(dict(schema_version="fleet-inventory-1", tracks=tracks)), encoding="utf-8")


def change_setting(path):
    """Edit one number in the practice copy; returns (old value, the changed lines)."""
    raw = path.read_bytes().decode("utf-8")
    old = json.loads(raw)[SETTING]
    expect(old != NEW_VALUE, f"{SETTING} is already {NEW_VALUE}, so there is nothing to change")
    new, count = re.subn(rf'("{SETTING}"\s*:\s*)[-\d.]+', rf"\g<1>{NEW_VALUE}", raw)
    expect(count == 1, f"{SETTING} was not found once in {SETTINGS}")
    path.write_bytes(new.encode("utf-8"))
    lines = [d for d in difflib.ndiff(raw.splitlines(), new.splitlines()) if d[:2] in ("- ", "+ ")]
    return old, "\n".join(re.sub(r"^(.)\s+", r"\1 ", d) for d in lines)


def answers(out):
    """The figures the tutorial compares, read from the result files."""
    made = {n: json.loads((Path(out) / f"{n}.json").read_text(encoding="utf-8")) for n in ("tacks", "shifts", "turncost")}
    beats = {x["leg"] for x in made["tacks"]["legs"] if x["kind"] == "beat"}

    def minutes(state, sail=None):
        return sum(t["state_seconds"][state] for b in made["tacks"]["boat_legs"] if b["leg"] in beats and sail in (None, b["sail"])
                   for t in b["tacks"]) / 60
    fleet = {n: next(x for x in made[n]["typical"] if x["group"] == "fleet") for n in ("shifts", "turncost")}
    return {"Fleet: minutes sailed on a header": f"{minutes('header'):.1f}",
            "Fleet: minutes sailed on a lift": f"{minutes('lift'):.1f}",
            "Fleet: minutes near the average wind": f"{minutes('average'):.1f}",
            f"{BOAT}: minutes sailed on a header": f"{minutes('header', BOAT):.1f}",
            "Fleet: times a boat met a header": str(fleet["shifts"]["spells"]),
            "Fleet: tacks measured for cost": str(fleet["turncost"]["turns"])}


def hashes(out):
    return {s.name: pipeline.file_hash(Path(out) / s.output) for s in STAGES}


def test_run(report, out, folder):
    m = pipeline.run_tests(out, folder)
    expect(m["outcome"] == "succeeded", "the tests did not pass: " + "; ".join(m["problems"]) + "\n" + m["log"])
    r = m["results"]
    report.output(f"Ran {r['ran']} tests in {r['seconds']:.1f} s: {r['passed']} passed, {r['failures']} failed, "
                  f"{r['errors']} errors, {r['skipped']} skipped")
    return r


def walk(folder, report):
    """Every step, on a practice copy in an empty folder. Returns the facts the page and tests rely on."""
    folder = Path(folder).resolve()
    out, bases = folder / "results", dict(repo=folder, inputs=folder / "inputs")
    titles = {s.name: s.title for s in STAGES}
    status = lambda: {k: v["status"] for k, v in pipeline.inspect(out, STAGES, folder).items()}

    def run():
        lines = []
        done = pipeline.run(out, bases, STAGES, folder, say=lines.append)
        report.output("\n".join(lines))
        expect(done, "a stage did not finish")
        return lines

    report.step("Make a practice copy")
    build(folder)
    report.text("The program was copied into a new folder, with a made-up race: 12 boats, one beat, one run, and wind that "
                "swings 8 degrees each way. Everything below happens in that copy.")

    report.step("Run every stage once")
    report.text("A stage is one part of the calculation. Each one keeps a record of the files, settings and code it used.")
    report.table(["Name", "What it works out"], [[s.name, s.title] for s in STAGES])
    run()
    first, before, old_hash = status(), answers(out), hashes(out)
    records = {s.name: pipeline.manifest_path(out, s.name).read_bytes() for s in STAGES}
    expect(set(first.values()) == {CURRENT}, "not every stage is up to date after the first run")
    keep = folder / "before"
    keep.mkdir()
    for s in STAGES:
        shutil.copy(out / s.output, keep)
    report.text("Then the tests for these stages were run, so there is a result to go back to. The full project has more tests.")
    tests_before = test_run(report, out, folder)

    report.step("Change one setting")
    old_config = pipeline.file_hash(folder / SETTINGS)
    old, diff = change_setting(folder / SETTINGS)
    report.text(f"The setting says how far the wind must swing before we call it a header or a lift. It was {old} degrees. "
                f"It is now {NEW_VALUE}. This is the only edit, in the file {SETTINGS}.")
    report.output(diff)

    report.step("See what went out of date")
    state = pipeline.inspect(out, STAGES, folder)
    changed, stale = status(), affected(STAGES)
    expect([k for k, v in changed.items() if v == STALE] == stale, "the wrong stages went out of date")
    expect(all(changed[n] == CURRENT for n in changed if n not in stale), "a stage is neither up to date nor out of date")
    report.text("Nothing has been recalculated yet. The program compared each stage's record with the files as they are now.")
    why = lambda r: f"it uses {r['name']}, which is out of date" if r["kind"] == "upstream" else r["text"]
    report.table(["Stage", "Now", "Why"],
                 [[n, WORDS[s["status"]], "; ".join(map(why, s["reasons"])) or "nothing it uses changed"]
                  for n, s in state.items()])
    tests_state = pipeline.inspect_tests(out, folder)["status"]
    expect(tests_state == STALE, "the test result did not go out of date")
    report.text("The earlier test result is out of date too, because it was recorded with the old setting.")

    report.step("Recalculate only those stages")
    lines = run()
    rerun = [s.name for s in STAGES if pipeline.manifest_path(out, s.name).read_bytes() != records[s.name]]
    expect(rerun == stale, "the stages recalculated are not the ones that were out of date")
    last = status()
    expect(set(last.values()) == {CURRENT}, "not every stage is up to date after recalculating")
    report.text(f"{len(rerun)} of {len(STAGES)} stages ran again. The other {len(STAGES) - len(rerun)} kept their first results.")

    report.step("Compare before and after")
    after, new_hash = answers(out), hashes(out)
    report.table(["Result", f"At {old} degrees", f"At {NEW_VALUE} degrees"], [[k, v, after[k]] for k, v in before.items()])
    moved = [n for n in stale if old_hash[n] != new_hash[n]]
    same = [n for n in stale if n not in moved]
    expect("tacks" in moved and before != after, "the results did not change")
    report.text("With a larger swing needed, less of the beat counts as a header or a lift, and more counts as average. "
                "The boats sailed exactly the same tracks. Only our definition changed.")
    if same:
        report.text(f"{' and '.join(titles[n] for n in same)} ran again but gave exactly the same file. It reads the edited "
                    "settings file, so the program had to check. Out of date means \"may have changed\", not \"wrong\". "
                    "On a real race the file also stores the settings fingerprint, so the file differs even when its figures do not.")

    report.step("Run the tests again")
    tests_after = test_run(report, out, folder)
    expect(pipeline.inspect_tests(out, folder)["status"] == CURRENT, "the test result is not up to date")
    report.text("The tests check that the calculations still behave as designed. They do not say which setting is better for "
                "sailing. That needs real races and your judgement.")

    report.step("Find the evidence")
    m = json.loads(pipeline.manifest_path(out, "tacks").read_text(encoding="utf-8"))
    expect(m["outputs"]["tacks.json"]["sha256"] == new_hash["tacks"] and
           m["config"][SETTINGS]["sha256"] == pipeline.file_hash(folder / SETTINGS), "the record does not match the files")
    report.text("Every figure above can be followed back. A fingerprint is a short code worked out from a file's contents. "
                "If the file changes, so does its fingerprint. These are the first 8 characters.")
    report.table(["What", "Before", "After"],
                 [["Settings file", old_config[:8], m["config"][SETTINGS]["sha256"][:8]],
                  *([f"{titles[n]} result", old_hash[n][:8], new_hash[n][:8]] for n in old_hash)])
    report.text("Where each piece is kept, inside the practice folder:")
    report.table(["File", "What it holds"], [
        ["results/tacks.json", "Headers and lifts for every boat, after the change"],
        ["before/tacks.json", "The same, before the change"],
        ["results/manifests/tacks.json", f"The record of that run: command, inputs, settings, code and time ({m['duration_s']:.1f} s)"],
        ["results/manifests/tests.json", "The record of the last test run"],
        ["results/dashboard.html", "The developer dashboard for this practice copy"]])
    dashboard.write(out, out / "dashboard.html", STAGES, folder)
    return dict(first=first, changed=changed, last=last, stale=stale, rerun=rerun, lines=lines, moved=moved, same=same,
                before=before, after=after, old=old, tests_before=tests_before, tests_after=tests_after)


@contextmanager
def practice_folder(keep=None):
    if keep is None:
        with tempfile.TemporaryDirectory(prefix="505-tutorial-") as folder:
            yield Path(folder)
        return
    keep = Path(keep).resolve()
    if keep.is_relative_to(ROOT) and not keep.is_relative_to(ROOT / ".private"):
        raise SystemExit("Choose a folder outside the project, or inside .private.")
    if keep.exists() and (not keep.is_dir() or any(keep.iterdir())):
        raise SystemExit(f"{keep} already has something in it. Choose a new folder.")
    keep.mkdir(parents=True, exist_ok=True)
    yield keep


def render(report, facts, files, seconds, revision, when):
    def block(kind, *value):
        if kind == "text":
            return f"<p>{escape(value[0])}</p>"
        if kind == "output":
            return f"<pre>{escape(value[0])}</pre>"
        # Long file names may break after a slash, so tables fit a phone.
        cell = lambda c: f"<td{' class=stale' * (c == WORDS[STALE])}>{escape(c).replace('/', '/<wbr>')}</td>"
        return ('<div class="scroll"><table><thead><tr>' + "".join(f'<th scope="col">{escape(h)}</th>' for h in value[0])
                + "</tr></thead><tbody>" + "".join("<tr>" + "".join(map(cell, r)) + "</tr>" for r in value[1]) + "</tbody></table></div>")
    steps = "".join(f'<section data-step="{i}"><h2>{i}. {escape(title)}</h2>' + "".join(block(*b) for b in blocks) + "</section>"
                    for i, (title, blocks) in enumerate(report.steps, 1))
    real = [s.title for s in RACE1 if s.name in affected(RACE1)]
    commit = (revision["commit"] or "unknown")[:7] + (" with uncommitted edits" if revision["dirty"] else "")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<title>505 Coach tutorial</title><style>{STYLE}</style></head><body><main>
<h1>Change one setting and see what follows</h1>
<p class="lead">We raised the wind swing needed to call a header from {facts['old']} to {NEW_VALUE} degrees.
{len(facts['stale'])} of {len(STAGES)} stages went out of date, and only those {len(facts['rerun'])} ran again.</p>
<div class="note"><p>This page was written by a real run on {escape(when)}, which took {seconds:.0f} seconds.
It used a made-up race in a separate practice folder. The {files} project files had the same contents before and after.</p></div>
{steps}
<section><h2>On your real race</h2>
<p>Race 1 has {len(RACE1)} stages. The same edit there would put {len(real)} of them out of date:</p>
<ul>{''.join(f'<li>{escape(t)}</li>' for t in real)}</ul>
<p>That list comes from what each stage says it uses. The tutorial did not look at or change your race.</p></section>
<section><h2>What this does not show</h2><ul>
<li>Where time was lost on each leg. That part (task T13a) is still being built.</li>
<li>Whether {NEW_VALUE} degrees is a better setting than {facts['old']}.</li>
<li>The GPS file, leg and course stages, which need real race files.</li></ul></section>
<section><h2>Run it yourself</h2><pre>python -m coach.tutorial</pre>
<p>The practice folder is normally deleted at the end. To keep it and open the files from step 8, name a new folder:</p>
<pre>python -m coach.tutorial --keep .private/tutorial-practice</pre>
<p><small>Built from revision {escape(commit)}.</small></p></section>
</main></body></html>
"""


def teach(page=None, keep=None, say=print):
    """Run the whole tutorial, then write the page. Nothing is written if a step does not go as described."""
    page = Path(page or ROOT / ".private" / "tutorial.html").resolve()
    if page.is_relative_to(ROOT) and not page.is_relative_to(ROOT / ".private"):
        raise ValueError("the page belongs in .private/ or outside the project")
    files, started, report = project_files(), datetime.now().astimezone(), Report(say)
    say("505 Coach tutorial. It uses a made-up race in a separate practice folder and changes nothing in the project.")
    with practice_folder(keep) as folder:
        facts = walk(folder, report)
    expect(project_files() == files, "a project file changed while it ran. If you or another program edited one, run it again")
    say(f"\nChecked: all {len(files)} project files have the same contents as before.")
    seconds = (datetime.now().astimezone() - started).total_seconds()
    html = render(report, facts, len(files), seconds, pipeline.revision(ROOT), started.strftime("%d %B %Y at %H:%M"))
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(html, encoding="utf-8")
    say(f"Page written: {page}" + (f"\nPractice folder kept: {Path(keep).resolve()}" if keep else ""))
    return facts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--page", help="where to write the page; default .private/tutorial.html")
    p.add_argument("--keep", metavar="FOLDER", help="keep the practice copy in this new folder")
    a = p.parse_args()
    try:
        teach(a.page, a.keep)
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(str(exc))


if __name__ == "__main__":
    main()
