"""Browse generated pages and evidence documents locally, from one home page.

Read-only, and reachable from this computer only. Pages are looked up in this
checkout and in its Git worktrees, so unmerged work is visible and labelled.
"""
import argparse
from datetime import datetime
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, unquote, urlsplit
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
TYPES = {".html": "text/html", ".md": "text/html", ".json": "text/plain", ".csv": "text/plain"}
FOLDERS = (".private", "plan", "docs")
PAGES = [
    ("Where we are", "Races, answers, lineage and tasks on one page", ("races/status.html",)),
    ("Across your races", "What you do the same way race after race", ("races/habits.html",)),
    ("Results", "Your race: legs, track and speed", ("results.html",)),
    ("Developer dashboard", "What has run, what is out of date, and test results", ("pipeline/dashboard.html", "dashboard.html")),
    ("Track replay", "Boats side by side on one clock", ("replay.html", "pipeline/replay.html")),
    ("Tutorial", "Change one setting and see what follows, on a made-up race", ("tutorial.html",)),
]
PLANNED = []
OWN = dict(card="target-card.html", tracks="tracks.html")      # pages the build record does not name
STYLE = """:root{color-scheme:light dark}body{font:16px/1.55 system-ui,sans-serif;max-width:60rem;margin:auto;padding:1.5rem}
a{color:light-dark(#075985,#7dd3fc)}h1{line-height:1.2}code,pre{font:.9em ui-monospace,Consolas,monospace}
pre{overflow:auto;padding:.8rem;border:1px solid #8886;border-radius:6px}.scroll{overflow-x:auto}
table{border-collapse:collapse}td,th{border:1px solid #8886;padding:.35rem .6rem;text-align:left;vertical-align:top}
.pages{list-style:none;padding:0;display:grid;gap:.75rem}.pages li{border:1px solid #8886;border-radius:8px;padding:.9rem 1rem}
.pages a{font-size:1.2rem;font-weight:600}small{opacity:.75}li.n{list-style:none}nav{margin-bottom:1rem}"""


def checkouts(root=ROOT):
    """This checkout first, then its worktrees: [(path, branch)]."""
    found = []
    try:
        text = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=root, text=True,
                              encoding="utf-8", capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        text = ""
    for block in text.split("\n\n"):
        info = dict(line.partition(" ")[::2] for line in block.splitlines())
        path = Path(info.get("worktree", ""))
        if "worktree" in info and path.is_dir():
            found.append((path.resolve(), info.get("branch", "detached").removeprefix("refs/heads/")))
    root = Path(root).resolve()
    mine = [f for f in found if f[0] == root] or [(root, "this folder")]
    return mine + [f for f in found if f[0] != root]


def allowed(root, relative):
    """Resolve a readable file inside the permitted folders, or None."""
    parts = Path(relative).parts
    if not parts or (parts[0] not in FOLDERS and relative != "README.md"):
        return None
    path = (root / relative).resolve()
    base = root / parts[0] if parts[0] in FOLDERS else root
    if not path.is_relative_to(base.resolve()) or path.suffix.lower() not in TYPES or not path.is_file():
        return None
    return path


def inline(text):
    codes = []

    def keep(m):
        codes.append(f"<code>{escape(m[1])}</code>")
        return f"\0{len(codes) - 1}\0"

    def link(m):
        target = m[2]
        if not re.match(r"(https?://|#|[^:]*$)", target, re.I):
            return m[1]
        return f'<a href="{target}">{m[1]}</a>'

    text = escape(re.sub(r"`([^`]+)`", keep, text.replace("\0", "")))
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"\0(\d+)\0", lambda m: codes[int(m[1])], text)


def markdown(source):
    """The small Markdown subset used by the project's documents."""
    out, para, items, lines = [], [], [], source.splitlines()

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(
                f"<li{' class=n' if re.match(r'[0-9]+[.] ', i) else ''}>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()

    cells = lambda row: [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", row.strip().strip("|"))]
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if line.lstrip().startswith("```"):
            flush()
            block = []
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre>{escape(chr(10).join(block))}</pre>")
        elif line.lstrip().startswith("|") and i < len(lines) and re.fullmatch(r"[\s|:-]*-[\s|:-]*", lines[i]):
            flush()
            rows = ["<tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells(line)) + "</tr>"]
            i += 1
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(lines[i])) + "</tr>")
                i += 1
            out.append('<div class="scroll"><table>' + "".join(rows) + "</table></div>")
        elif m := re.match(r"(#{1,6})\s+(.*)", line):
            flush()
            out.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
        elif m := re.match(r"\s*(?:[-*]|(\d+\.))\s+(?:\[([ xX])\]\s+)?(.*)", line):
            if para:
                flush()
            mark = {None: "", " ": "☐ "}.get(m[2], "☑ ")
            items.append(mark + (m[1] + " " if m[1] else "") + m[3])
        elif not line.strip():
            flush()
        elif items:
            items[-1] += " " + line.strip()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out)


def shell(title, body, home=True):
    nav = '<nav><a href="/">Home</a></nav>' if home else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><link rel=icon href="data:,"><title>{escape(title)}</title>'
            f"<style>{STYLE}</style></head><body>{nav}{body}</body></html>")


def url(index, relative):
    return f"/{index}/{quote(relative)}"


def newest(roots, names):
    hits = [(p.stat().st_mtime, i, f".private/{n}") for i, (root, _) in enumerate(roots)
            for n in names if (p := allowed(root, f".private/{n}"))]
    return max(hits, default=None)


def built_races(roots):
    """Newest build of each race made by coach.race: [(record, root index, time built)], in name order."""
    found = {}
    for i, (root, _) in enumerate(roots):
        for path in (*(root / ".private").glob("races/*/race.json"), *(root / ".private").glob("*/races/*/race.json")):   # Hayling, then other regattas
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                key = (record["event"], record["race"])
                record["folder"] = path.parent.relative_to(root).as_posix()
                record["id"], record["page"], record["replay"], record["missing"]
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if path.parent.name == record["id"] and (key not in found or path.stat().st_mtime > found[key][2]):
                found[key] = (record, i, path.stat().st_mtime)
    natural = lambda key: [[(int(n), "") if n else (-1, w) for n, w in re.findall(r"(\d+)|(\D+)", part)] for part in key]
    return [found[k] for k in sorted(found, key=natural)]


def race_list(roots):
    items = []
    for record, i, when in built_races(roots):
        links = [f'<a href="{url(i, relative)}">{label}</a>' for name, label in (("debrief", "Debrief"), ("tracks", "Tracks and hotspots"), ("card", "Target card"), ("page", "Results"), ("replay", "Track replay"))
                 if (record.get(name) or name in OWN) and allowed(
                     roots[i][0], relative := f"{record['folder']}/{record.get(name) or OWN[name]}")]
        missing = "".join(f"<br><small>Did not work: {escape(m)}</small>" for m in record["missing"])
        built = datetime.fromtimestamp(when).strftime("%d %b %Y, %H:%M")
        items.append(f"<li><strong>{escape(record['race'])}</strong> <small>{escape(record['event'])}</small><br>"
                     f"{' · '.join(links) or 'Nothing could be built'}{missing}<br>"
                     f"<small>Built {built} on {escape(roots[i][1])}</small></li>")
    if not items:
        return ""
    return f'<h2>Races</h2><ul class="pages races">{"".join(items)}</ul><h2>Other pages</h2>'


def home(roots):
    items = []
    for title, about, names in PAGES:
        hit = newest(roots, names)
        if hit:
            when = datetime.fromtimestamp(hit[0]).strftime("%d %b %Y, %H:%M")
            items.append(f'<li><a href="{url(hit[1], hit[2])}">{title}</a><br>{about}<br>'
                         f"<small>Built {when} on {escape(roots[hit[1]][1])}</small></li>")
        else:
            items.append(f"<li><strong>{title}</strong><br>{about}<br><small>Not built on this computer</small></li>")
    items += [f"<li><strong>{t}</strong><br>{note}</li>" for t, note in PLANNED]
    docs = {}
    for i, (root, branch) in enumerate(roots):
        for p in sorted((root / "plan").rglob("*.md")):
            docs.setdefault(p.relative_to(root).as_posix(), (i, branch))
    rows = "".join(f'<li><a href="{url(i, rel)}">{escape(rel.removeprefix("plan/").removesuffix(".md"))}</a>'
                   + (f" <small>(not merged yet, from {escape(branch)})</small>" if i else "") + "</li>"
                   for rel, (i, branch) in sorted(docs.items()))
    return shell("505 Coach", f'<h1>505 Coach</h1>{race_list(roots)}<ul class="pages">{"".join(items)}</ul>'
                 f"<h2>Plans and evidence</h2><ul>{rows}</ul>"
                 "<p><small>Private: this page is served to this computer only.</small></p>", home=False)


def respond(roots, target):
    """Return (status, content type, body bytes) for a request path."""
    parts = [unquote(p) for p in urlsplit(target).path.split("/") if p]
    if not parts:
        return 200, "text/html", home(roots).encode()
    if parts[0].isdecimal() and int(parts[0]) < len(roots):
        relative = "/".join(parts[1:])
        path = allowed(roots[int(parts[0])][0], relative)
        if path:
            body = path.read_bytes()
            if path.suffix.lower() == ".md":
                body = shell(path.stem, markdown(body.decode("utf-8-sig"))).encode()
            return 200, TYPES[path.suffix.lower()], body
    return 404, "text/html", shell("Not found", "<h1>Not found</h1>").encode()


class Server(ThreadingHTTPServer):
    allow_reuse_address = False       # on Windows, reuse would let two servers share a port
    daemon_threads = True


def make_server(roots, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Reject other host names so a website cannot reach this through DNS tricks.
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
            status, kind, body = (respond(roots, self.path) if host in ("127.0.0.1", "localhost")
                                  else (403, "text/plain", b"local use only"))
            self.send_response(status)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return Server(("127.0.0.1", port), Handler)


def already_running(address):
    try:
        with urlopen(address, timeout=2) as r:
            return b"<title>505 Coach</title>" in r.read()
    except OSError:
        return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=8505)
    p.add_argument("--open", action="store_true", help="open the home page in the default browser")
    a = p.parse_args()
    address = f"http://127.0.0.1:{a.port}/"
    try:
        server = make_server(checkouts(), a.port)
    except OSError:
        if a.open and already_running(address):
            print(f"Already running at {address}")
            webbrowser.open(address)
            return
        raise SystemExit(f"Port {a.port} is in use. Try: python -m coach.viewer --open --port {a.port + 1}")
    print(f"505 Coach is at {address}\nKeep this window open. Press Ctrl+C to stop.", flush=True)
    if a.open:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
