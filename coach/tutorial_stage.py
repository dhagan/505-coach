"""T16b: run one analysis on the tutorial's made-up race.

The real stage commands accept only the real course file, checked by its hash, so the
tutorial cannot use them for these analyses. This reads made-up tracks and leg times
instead and calls the same analysis functions. Used only by coach.tutorial.
"""
import json
from pathlib import Path
import sys

from .gate import PathTrack
from .maneuvers import analyse as find_maneuvers
from .maneuvers import read_config as maneuvers_config
from .tacks import analyse as judge_tacks
from .tacks import read_config as tacks_config
from .turncost import analyse as cost_turns
from .turncost import read_config as turncost_config


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_race(path, race, paths, graph):
    boats = {sail: dict(source_id=p.source_id, support=p.support, rows=p.rows) for sail, p in paths.items()}
    Path(path).write_text(json.dumps(dict(schema_version="tutorial-race-1", race=race, graph=graph, boats=boats)),
                          encoding="utf-8")


def load_race(path):
    made = read(path)
    if made["schema_version"] != "tutorial-race-1":
        raise ValueError("not a made-up tutorial race")
    return made["graph"], {sail: PathTrack([(t, tuple(at), n, ok) for t, at, n, ok in b["rows"]],
                                           b["support"], b["source_id"]) for sail, b in made["boats"].items()}


def main():
    kind, race, *made, output = sys.argv[1:]
    graph, boats = load_race(race)
    made = [read(p) for p in made]
    if kind == "maneuvers":
        result = find_maneuvers(graph, boats, maneuvers_config()[0])
    elif kind == "tacks":
        result = judge_tacks(graph, *made, boats, tacks_config()[0])
    elif kind == "turncost":
        result = cost_turns(graph, *made, boats, {}, tacks_config()[0], turncost_config()[0])
    else:
        raise ValueError(f"unknown tutorial analysis {kind}")
    Path(output).write_text(json.dumps(result, indent=1, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
