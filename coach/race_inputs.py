"""Shared command line for analyses built on legs, maneuvers and cohorts, with every input checked."""
import argparse
import json
from pathlib import Path

from .course_context import SOURCE_BLOB, SOURCE_COMMIT, SOURCE_PATH, SOURCE_REPO
from .gate import build_paths, digest
from .gate import read_config as read_gate_config
from .legs import StaticMark, full_course, write_private
from .storage_benchmark import load_observations
from .tacks import read_config as read_tacks_config


def run(description, read_config, analyse):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("event_graph", help="output of coach.legs")
    p.add_argument("maneuvers", help="output of coach.maneuvers for the same event graph")
    p.add_argument("cohorts", help="output of coach.cohorts for the same inventory")
    p.add_argument("inventory")
    p.add_argument("source_dir")
    p.add_argument("course_json", help="original course bytes, checked against the pinned Git blob")
    p.add_argument("output")
    p.add_argument("--config")
    p.add_argument("--tacks-config")
    p.add_argument("--gate-config")
    a = p.parse_args()
    cfg, cfg_hash = read_config(a.config)
    tacks_cfg, tacks_hash = read_tacks_config(a.tacks_config)
    gate_cfg, gate_hash = read_gate_config(a.gate_config)
    event_graph, maneuvers, cohorts = (json.loads(Path(f).read_text(encoding="utf-8"))
                                       for f in (a.event_graph, a.maneuvers, a.cohorts))
    made, inventory, graph_hash = maneuvers["provenance"], digest(a.inventory), digest(a.event_graph)
    if ([made[k] for k in ("event_graph_sha256", "inventory_sha256", "gate_config_sha256")] !=
            [graph_hash, inventory, gate_hash]):
        raise ValueError("maneuvers were built from different inputs")
    if cohorts["provenance"]["inventory_sha256"] != inventory:
        raise ValueError("cohorts were built from a different inventory")
    course, _ = full_course(Path(a.course_json).read_bytes(), repo=SOURCE_REPO, commit=SOURCE_COMMIT,
                            path=SOURCE_PATH, expected_blob=SOURCE_BLOB)
    boats, paths = build_paths(load_observations(a.inventory, a.source_dir), course, gate_cfg)
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    marks = {n: StaticMark(x) if n in static else x for n, x in paths.items()}
    result = analyse(event_graph, maneuvers, cohorts, boats, marks, tacks_cfg, cfg)
    result["provenance"] = dict(event_graph_sha256=graph_hash, maneuvers_sha256=digest(a.maneuvers),
                                cohorts_sha256=digest(a.cohorts), inventory_sha256=inventory, config_sha256=cfg_hash,
                                tacks_config_sha256=tacks_hash, gate_config_sha256=gate_hash)
    write_private(a.output, result)
