"""Compare leg boundaries with the viewer's split tables, which legs.py never reads.

Agreement supports the geometry. The splits are UNOFFICIAL viewer output derived
from the same trackers, so this is a cross-check and not ground truth.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from statistics import median

from .gate import SEC


def seconds(text):
    parts = text.strip().split(":")
    if not all(p.isdigit() for p in parts) or not 2 <= len(parts) <= 3:
        return None
    total = 0
    for p in parts:
        total = total * 60 + int(p)
    return total


def read_split(path):
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    rows = {}
    for r in csv.DictReader(lines[2:]):
        if r["Short"] in rows:
            raise ValueError("duplicate boat in split table")
        rows[r["Short"]] = seconds(r["Leg time"] or "")
    return rows


def course_tables(graph, paths):
    """Split tables for the marks after the start, in course order, checked against the course."""
    names = [n["name"] for n in graph["nodes"] if n["type"] == "control_point"]
    kept = []
    for path in paths:
        title = re.match(r"MapItem: (.*?)\s*\((\d+)/(\d+)\)", Path(path).read_text(encoding="utf-8-sig"))
        if title:
            at, last = int(title[2]), int(title[3])
            if last != len(names) - 1 or title[1] != names[at]:
                raise ValueError("split tables are for a different course")
            if at == 0:
                continue
            if at != len(kept) + 1:
                raise ValueError("split tables are missing a mark or out of order")
        kept.append(path)
    return kept


def compare(graph, split_paths):
    tables = [read_split(p) for p in split_paths]
    events = {(n["id"].split("/")[1], n["control"]): n
              for n in graph["nodes"] if n["type"] == "boundary_event"}
    rows = []
    for boat in sorted({k[0] for k in events}):
        total = 0
        for control, table in enumerate(tables, 1):
            leg = table.get(boat.replace("-", " "))
            total = None if leg is None or total is None else total + leg
            e = events[boat, control]
            found = (e["utc_us"] - graph["signal_utc_us"]) / SEC if e["utc_us"] else None
            rows.append(dict(sail=boat.replace("-", " "), control=control, name=e["name"],
                             status=e["status"], split_s=total, detected_s=found,
                             difference_s=None if None in (total, found) else found - total))
    return rows


def summarize(rows, tolerance_s):
    out = []
    for control in sorted({r["control"] for r in rows}):
        here = [r for r in rows if r["control"] == control]
        d = [r["difference_s"] for r in here if r["difference_s"] is not None]
        size = sorted(abs(x) for x in d)
        out.append(dict(control=control, name=here[0]["name"], compared=len(d),
                        median_difference_s=median(d) if d else None,
                        p95_absolute_s=size[min(len(size) - 1, int(.95 * len(size)))] if d else None,
                        max_absolute_s=size[-1] if d else None,
                        beyond_tolerance=[r["sail"] for r in here if r["difference_s"] is not None
                                          and abs(r["difference_s"]) > tolerance_s],
                        split_only=[r["sail"] for r in here if r["split_s"] is not None and r["detected_s"] is None],
                        detected_only=[r["sail"] for r in here if r["split_s"] is None and r["detected_s"] is not None],
                        neither=[r["sail"] for r in here if r["split_s"] is None and r["detected_s"] is None],
                        ambiguous=[r["sail"] for r in here if r["status"] == "ambiguous"]))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("event_graph")
    p.add_argument("splits", nargs="+", help="split tables in course order; the start table 00 is ignored")
    p.add_argument("--tolerance", type=float, default=10)
    p.add_argument("--rows", action="store_true")
    a = p.parse_args()
    g = json.loads(Path(a.event_graph).read_text())
    splits = course_tables(g, a.splits)
    rows = compare(g, splits)
    result = dict(schema_version="split-check-1", tolerance_s=a.tolerance,
                  event_graph_sha256=hashlib.sha256(Path(a.event_graph).read_bytes()).hexdigest(),
                  split_sha256=[hashlib.sha256(Path(s).read_bytes()).hexdigest() for s in splits],
                  controls=summarize(rows, a.tolerance))
    if a.rows:
        result["rows"] = rows
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
