"""The dashboard: the map of a run with how the last one went, then races, answers, lineage and tasks.

    python -m coach.status [RACES_FOLDER]

Everything on it is read from files: the map in runmap.py, the last run's log, each race's debrief.json, race.json and evidence.json, the
question list, the specification table and plan/tasks.md. Nothing is typed in by hand, so a wrong
claim here means a wrong file. It is private, and written beside the races.
"""
import argparse
from html import escape
import json
import os
from pathlib import Path
import re

from . import runmap
from .debrief import QUESTIONS, TITLES
from .results import write_private

ROOT = Path(__file__).resolve().parents[1]
TICKET = re.compile(r"^\| (T\d+\.[A-Z]?\d+) \|")
STYLE = """:root{color-scheme:light dark;--ink:light-dark(#172539,#e5ebf2);--soft:light-dark(#52606f,#a5b1be);--line:light-dark(#d5dde4,#37434f);
--yes:light-dark(#1d6f8f,#57b1d3);--no:light-dark(#fff,#141b22);--warn:light-dark(#9a4a10,#f0b27a);--page:light-dark(#fff,#141b22);--band:light-dark(#eef3f6,#1e2831)}
*{box-sizing:border-box}body{font:16px/1.5 system-ui,sans-serif;margin:0;background:var(--page);color:var(--ink)}main{max-width:72rem;margin:auto;padding:1.25rem 1rem 3rem}
h1{margin:0 0 .25rem;font-size:1.7rem;line-height:1.2}h2{margin:2.25rem 0 .5rem;font-size:1.25rem}p{max-width:46rem;margin:.4rem 0}a{color:var(--yes)}small,.soft{color:var(--soft)}
.scroll{overflow-x:auto}table{border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{padding:.45rem .7rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:600;background:var(--band)}.grid td,.grid th{padding:.2rem .15rem;text-align:center;border:0;background:none;font-size:.72rem}.grid th:first-child{text-align:left;padding-right:.8rem;white-space:nowrap;font-size:.95rem}
.c{display:inline-block;width:1.15rem;height:1.15rem;border-radius:3px;border:1.5px solid var(--yes);background:var(--yes)}.c.n{background:var(--no);border-color:var(--warn)}.gap{padding-left:.7rem!important}
.warn{color:var(--warn);font-weight:600}.ok{color:var(--yes)}.files{font:.8rem/1.5 ui-monospace,Consolas,monospace;color:var(--soft);min-width:14rem}code{font:.9rem ui-monospace,Consolas,monospace}
summary{cursor:pointer;padding:.6rem 0;font-weight:600}@media(max-width:40rem){th,td{padding:.4rem .45rem;font-size:.92rem}}"""


def natural(path):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", path.name)]


def races(folder):
    out = []
    for f in sorted((p for p in Path(folder).glob("*") if (p / "race.json").is_file()), key=natural):
        record = json.loads((f / "race.json").read_text(encoding="utf-8"))
        rows, traced = None, None
        if (f / "debrief.json").is_file():
            made = json.loads((f / "debrief.json").read_text(encoding="utf-8"))
            rows = {r["id"]: r["how_sure"] for r in made["rows"]}
            if (f / "evidence.json").is_file():
                check = json.loads((f / "evidence.json").read_text(encoding="utf-8"))
                # A check of an older debrief says nothing about this one.
                traced = check if check.get("debrief") == made.get("artifact_hashes") else None
        out.append(dict(folder=f.name, name=record["race"], rows=rows, traced=traced, seconds=record.get("total_s"),
                        problems=record.get("missing") or []))
    return out


def tickets(text):
    """(ticket, work, status) for every ticket row: the status is the last column."""
    found = []
    for line in text.splitlines():
        if m := TICKET.match(line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            found.append((m[1], cells[2], cells[-1]))
    return found


def code_of(text):
    """{question: code named in the locked specification table}."""
    return {m[1]: m[2].replace("`", "") for m in re.finditer(r"^\| ([RLCEH]\d+) \| [^|]+ \| [^|]+ \| ([^|]+?) \|", text, re.M)}


def lineage(race):
    if race["traced"] is None:
        return '<span class="warn">Not checked</span>'
    t = race["traced"]
    states = t["states"]
    return (f"{'Pass' if t['passed'] else '<span class=warn>Fail</span>'}, {t['pointers']} links, "
            f"{states.get('traced', 0)} to track points")


def run_map(logs):
    """Each step of a run, how it went last time, and the files behind it."""
    last, rows = runmap.last_run(logs), []
    for i, (step, name, what, files) in enumerate(runmap.MAP, 1):
        went = "" if step == "all" else '<span class="soft">Not run yet</span>'
        if step in last:
            ok, seconds, when = last[step]
            took = f"{seconds // 60} min {seconds % 60} s" if seconds >= 60 else f"{seconds} s"
            went = f"{'<b class=ok>Worked</b>' if ok else '<span class=warn>Problem</span>'}<br><small>{escape(when)}, {took}</small>"
        rows.append(f"<tr><td>{i}</td><td><b>{escape(name)}</b><br><small>{escape(what)}</small></td><td>{'' if step == 'all' else f'<code>{step}</code>'}</td><td>{went}</td><td class=files>{', '.join(files)}</td></tr>")
    return ('<div class="scroll"><table><thead><tr><th></th><th>What happens</th><th>Step</th><th>Last run</th><th>Python behind it</th></tr></thead><tbody>'
            + "".join(rows) + "</tbody></table></div>")


def render(found, questions, tasks, code, logs="", docs="../../docs"):
    e, ids = escape, [q["id"] for q in questions]
    groups = [(k, [i for i in ids if i[0] == k]) for k in TITLES]
    first = {g[0] for _, g in groups if g}
    built = [r for r in found if r["rows"]]
    head = "".join(f'<th scope="col"{" class=gap" if i in first else ""}>{i}</th>' for i in ids)
    grid = []
    for r in built:
        cells = "".join(f'<td{" class=gap" if i in first else ""}><span class="c{"" if (yes := r["rows"].get(i) not in (None, "Not enough data")) else " n"}" '
                        f'title="{e(r["name"])} {i}: {"answered" if yes else "not enough data"}"></span></td>' for i in ids)
        grid.append(f'<tr><th scope="row">{e(r["name"])}</th>{cells}</tr>')
    count = lambda r: sum(v != "Not enough data" for v in r["rows"].values())
    levels = sorted({v for r in built for v in r["rows"].values()} - {"Not enough data"})
    lines = "".join(
        f'<tr><th scope="row">{e(r["name"])}</th><td>{f"{count(r)} of {len(ids)}" if r["rows"] else "<span class=warn>No debrief</span>"}</td>'
        f'<td>{lineage(r) if r["rows"] else "-"}</td><td>{"-" if r["seconds"] is None else f"{r["seconds"]:.0f} s"}</td><td>'
        + (f'<a href="{e(r["folder"])}/debrief.html">Debrief</a>' if r["rows"] else e("; ".join(r["problems"])) or "-") + "</td></tr>" for r in found)
    kinds = {}
    for t in tasks:
        kinds.setdefault(re.split(r"[:,.]| \u2014 ", t[2])[0], []).append(t)
    task_rows = "".join(f"<tr><td>{e(k)}</td><td>{len(v)}</td></tr>" for k, v in sorted(kinds.items(), key=lambda x: -len(x[1])))
    waiting = "".join(f"<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in tasks if not c.startswith(("Built, owner review", "Done")))
    lookup = "".join(f"<tr><td>{i}</td><td>{e(q['question'])}</td><td>{e(code.get(i, 'targets.py'))}</td><td>"
                     f"{sum(r['rows'].get(i) not in (None, 'Not enough data') for r in built)} of {len(built)}</td></tr>"
                     for q in questions for i in (q["id"],))
    passed = sum(bool(r["traced"] and r["traced"]["passed"]) for r in built)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,">
<title>505 Coach: dashboard</title><style>{STYLE}</style></head><body><main><h1>The run, step by step</h1>
<p>What each step does and how it went the last time it ran. How it works is in the <a href="{e(docs)}/debrief-tutorial.md">tutorial</a>, on the same map.</p>
{run_map(logs)}
<h2>Races</h2><p>{len(built)} of {len(found)} races on this computer have a debrief. {passed} of {len(built)} pass the lineage check. Every answer so far is marked {e(" or ".join(levels) or "nothing")}.</p>
<div class="scroll"><table><thead><tr><th>Race</th><th>Questions answered</th><th>Lineage</th><th>Last build</th><th></th></tr></thead><tbody>{lines}</tbody></table></div>
<h2>Which questions get an answer</h2><p>Filled: answered. Outlined: not enough data. {e(", ".join(f"{k} {v}" for k, v in TITLES.items()))}.</p>
<div class="scroll"><table class="grid"><thead><tr><th></th>{head}</tr></thead><tbody>{"".join(grid)}</tbody></table></div>
<h2>Tasks</h2><p>{len(tasks)} tickets. "Built, owner review" means the code and tests exist and the owner has not accepted the answer yet.</p>
<div class="scroll"><table><thead><tr><th>Status</th><th>Tickets</th></tr></thead><tbody>{task_rows}</tbody></table></div>
<details><summary>Tickets that need more than a review</summary><div class="scroll"><table><thead><tr><th>Ticket</th><th>Work</th><th>Status</th></tr></thead><tbody>{waiting}</tbody></table></div></details>
<details><summary>Every question and the code behind it</summary><div class="scroll"><table><thead><tr><th></th><th>Question</th><th>Measured by</th><th>Races answered</th></tr></thead><tbody>{lookup}</tbody></table></div></details>
</main></body></html>
"""


def build(folder, root=ROOT, logs=None):
    read = lambda name: (Path(root) / name).read_text(encoding="utf-8")
    return render(races(folder), json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"], tickets(read("plan/tasks.md")),
                  code_of(read("plan/specification.md")), logs or Path(folder).parent / "logs",
                  Path(os.path.relpath(Path(root) / "docs", Path(folder).resolve())).as_posix())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("races", nargs="?", default=str(ROOT / ".private" / "races"), help="folder of races built by coach.race")
    a = p.parse_args()
    page = Path(a.races) / "status.html"
    if not page.parent.is_dir():
        raise SystemExit("No races have been built yet. Run sh run.sh first.")
    text = build(a.races)
    page.unlink(missing_ok=True)
    write_private(page, text)
    print(f"Page: {page.resolve()}")


if __name__ == "__main__":
    main()
