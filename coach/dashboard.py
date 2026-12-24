"""T16a: write a self-contained developer dashboard from recorded stage manifests."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from .pipeline import (CURRENT, FAILED, NOT_RUN, RACE1, ROOT, STALE, TESTS, inspect, inspect_tests,
                       manifest_path, ordered, revision)

SCHEMA = "dashboard-1"
TEMPLATE = Path(__file__).resolve().parent / "web" / "dashboard.html"


def link(path, page):
    """Relative link when the file exists; otherwise only its name, so nothing dead is offered."""
    path = Path(path)
    if not path.exists():
        return dict(name=path.name, href=None)
    try:
        href = Path(os.path.relpath(path, page.parent)).as_posix()
    except ValueError:  # another Windows drive
        href = path.as_uri()
    return dict(name=path.name, href=href)


def downstream(stages, name):
    hit = {name}
    for s in ordered(stages):
        if hit & set(s.upstream):
            hit.add(s.name)
    return [s.name for s in ordered(stages) if s.name in hit - {name}]


def payload(out, page, stages=RACE1, root=ROOT, now=None):
    page, states, rows = Path(page).resolve(), inspect(out, stages, root), []
    for s in ordered(stages):
        state = states[s.name]
        m = state["manifest"]
        evidence = [link(v["path"], page) for v in (m["outputs"].values() if m else ())]
        evidence += [link(manifest_path(out, s.name), page)] if m else []
        rows.append(dict(name=s.name, title=s.title, task=s.task, module=s.module, upstream=list(s.upstream),
                         downstream=downstream(stages, s.name), **state,
                         evidence=evidence, docs=[link(Path(root) / d, page) for d in s.docs]))
    tests = inspect_tests(out, root)
    tests["evidence"] = [link(manifest_path(out, TESTS), page)] if tests["manifest"] else []
    counts = {k: sum(r["status"] == k for r in rows) for k in (CURRENT, STALE, FAILED, NOT_RUN)}
    now = now or datetime.now(timezone.utc)
    return dict(schema_version=SCHEMA, generated_utc=now.isoformat(timespec="seconds").replace("+00:00", "Z"),
                revision=revision(root), counts=counts, stages=rows, tests=tests)


def render(data):
    text = json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    for c in "<>&":
        text = text.replace(c, f"\\u{ord(c):04x}")
    return TEMPLATE.read_text(encoding="utf-8").replace("/*DASHBOARD_DATA*/", text, 1)


def write(out, page, stages=RACE1, root=ROOT):
    page = Path(page).resolve()
    if "docs" in page.parts or not page.parent.is_dir():
        raise ValueError("use an existing private output directory, outside docs/")
    data = payload(out, page, stages, root)
    page.write_text(render(data), encoding="utf-8")
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default=str(ROOT / ".private" / "pipeline"), help="directory the pipeline wrote to")
    p.add_argument("--page", help="HTML path; default dashboard.html inside --out")
    a = p.parse_args()
    data = write(a.out, a.page or Path(a.out) / "dashboard.html")
    print(json.dumps(dict(stages=data["counts"], tests=data["tests"]["status"])))


if __name__ == "__main__":
    main()
