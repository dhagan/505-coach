"""Get the day's new races from TracTrac: the course file, then every boat's track.

    python -m coach.fetch EVENT_PAGE TRACKS_ROOT TOOLS [--python PYTHON]

TOOLS is the `tractrac` folder of hayling-vpp. Its two scripts do the downloading, through Chrome, because TracTrac has
no download service of its own. This starts them in order, leaves races we already have alone, and only puts a
fleet in place once all of it has arrived, so a broken download never looks like a finished race.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def courses(root):
    """{race number: its course file} for every race that has one."""
    found = {}
    for f in sorted(Path(root).glob("race*-course*/course.json")):
        if m := re.match(r"race(\d+)-course", f.parent.name):
            found.setdefault(int(m[1]), f)
    return found


def missing(root):
    """The races with a course file and no tracks yet: [(number, the race viewer's address)]."""
    return [(n, json.loads(f.read_text(encoding="utf-8"))["viewer_url"]) for n, f in sorted(courses(root).items())
            if not any((Path(root) / f"race{n}-fleet").glob("*.kml.gz"))]


def fetch(event, root, tools, python=sys.executable, run=subprocess.run):
    """Download what is new. Returns (races that arrived, [what went wrong])."""
    root, tools, wrong, arrived = Path(root), Path(tools), [], []
    root.mkdir(parents=True, exist_ok=True)
    if run([python, str(tools / "export_course.py"), event, str(root), "--event"]).returncode:
        wrong.append("the list of races or a course file could not be downloaded")
    for number, viewer in missing(root):
        part, done = root / f"race{number}-fleet.part", root / f"race{number}-fleet"
        # A half-finished try is picked up where it stopped, but its summary files have to be written again.
        for old in ("fleet.csv", "manifest.csv"):
            (part / old).unlink(missing_ok=True)
        if run([python, str(tools / "export_fleet.py"), viewer, str(part)]).returncode or not (part / "manifest.csv").is_file():
            wrong.append(f"race {number}: some tracks did not arrive. Run it again to carry on from there")
            continue
        if done.exists():
            shutil.rmtree(done)
        part.rename(done)
        arrived.append(number)
    return arrived, wrong


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("event", help="the event's page on tractrac.com")
    p.add_argument("root", help="the folder that holds race1-fleet, race1-course and so on")
    p.add_argument("tools", help="the tractrac folder of hayling-vpp")
    p.add_argument("--python", default=sys.executable, help="a Python with playwright installed")
    a = p.parse_args()
    arrived, wrong = fetch(a.event, a.root, a.tools, a.python)
    print(f"New races: {', '.join(map(str, arrived)) or 'none'}")
    if wrong:
        raise SystemExit("\n".join(wrong))


if __name__ == "__main__":
    main()
