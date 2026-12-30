"""The map of a run: each step in order, what it does, and the Python behind it.

    python -m coach.runmap          the map as a table, for the tutorial

The dashboard draws it with how the last run went. The tutorial explains it. Both take it from here, and a test
fails if a Python file is on the map twice or not at all, so nothing can go unused without being noticed.
"""
from pathlib import Path

LOG = "last-run.txt"            # in the logs folder: step|ok or failed|seconds|when it ended (UTC)
# (step in run.sh, what happens, what it is for, the files behind it)
MAP = (
    ("fetch", "Get the tracks", "New races from TracTrac: the course file and every boat's track", ("fetch",)),
    ("weather", "Get the wind and tide ready", "Station readings and tide models, checked against a list. A new day's file is checked and added by itself", ("weather", "environment", "environment_batch", "tide")),
    ("build", "Read the tracks", "Every GPS point, checked and put in order", ("kml", "ingest", "inspect_track", "fleet_inventory", "observations")),
    ("build", "Find the race", "Results, start gate, marks and legs", ("race", "due", "races", "config", "cohorts", "course_context", "gate", "legs", "split_check", "race_inputs")),
    ("build", "Find the turns", "Tacks, gybes, roundings, port and starboard", ("maneuvers", "tacks", "chain")),
    ("build", "Measure", "One file for each thing we measure", (
        "lengths", "start", "straightline", "heldspeed", "turncost", "roundings", "places", "timesplit", "courseside", "gybes", "gatechoice", "laylines", "topcone",
        "conditions", "windcheck", "fleet_wind", "shifts", "polar_curve", "targets", "inversion", "habits", "ledger")),
    ("build", "Answer the questions", "The full debrief. Fixed rules pick the words", ("debrief", "debrief_rules", "target_card", "overlay", "results", "replay")),
    ("check", "Follow every answer back", "From each answer to the GPS points under it", ("evidence",)),
    ("report", "Work out what each piece was worth", "Against the top ten and the boats near you, the wind shifts*, and which side had more pressure", ("index", "gains", "shiftcost", "pressure")),
    ("report", "Make the pages", "Short report, tracks, where the winners went, questions, and the dashboard", ("summary", "agree", "route", "trackview", "winners", "questions", "runmap", "status")),
    ("all", "Behind every step", "Settings, keeping steps up to date, and the older pages for looking inside", ("settings", "pipeline", "dashboard", "viewer", "tutorial", "tutorial_stage")),
)


def last_run(logs):
    """{step: (went well, seconds, when it ended)} from the last time each step ran."""
    path, out = Path(logs) / LOG, {}
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else ():
        step, state, seconds, when = line.split("|")
        out[step] = state == "ok", int(seconds), when
    return out


def table():
    """The map in Markdown."""
    rows = [f"| {i} | {step if step != 'all' else ''} | **{name}.** {what} | {', '.join(f'`{f}`' for f in files)} |" for i, (step, name, what, files) in enumerate(MAP, 1)]
    return "\n".join(["| | Step in `run.sh` | What happens | Python in `coach/` |", "|---|---|---|---|", *rows])


if __name__ == "__main__":
    print(table())
