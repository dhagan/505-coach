"""Private page for L2: the leaders' tracks drawn over ours, one leg and one leader group at a time.

    python -m coach.overlay .private/races/RACE <folder of boat tracks> .private/overlay.html

Every leg is turned so the next mark is at the top, so left and right read as in the debrief.
A track is broken wherever GPS is missing. Hotspots are the tenths of the leg where we gained or lost
most on that group, in boat lengths. The page holds real tracks and is never committed.
"""
import argparse
from html import escape
import json
from math import sqrt
from pathlib import Path
from statistics import median

from .cohorts import left_out_line
from .courseside import right_of
from .debrief import BL
from .gate import build_paths, digest, dot, norm, sub
from .gate import read_config as read_gate_config
from .gybes import middle
from .legs import StaticMark, full_course
from .lengths import rate
from .results import private_output, write_private
from .observations import load_observations

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ("race", "overall")
HOT_LENGTHS, HOT_MOST, HOT_BOATS = 2, 3, 3      # a hotspot is 2 BL or more, the 3 biggest on a leg, against 3 leaders or more (proposed)
SOURCES = (("courseside", "beat"), ("gybes", "run"))


def segments(path, a, b, start, mark):
    """The track from a to b as unbroken pieces of (metres right of the middle line, metres toward the mark)."""
    line = sub(mark, start)
    here = lambda t: (right_of(path.at(t)[0], start, mark), dot(sub(path.at(t)[0], start), line) / norm(line))
    out, joined = [], False
    knots = [a, *path.knots(a, b), b]
    for x, y in zip(knots, knots[1:]):
        if not path.covers(x, y):
            joined = False
            continue
        if not joined:
            out.append([here(x)])
        out[-1].append(here(y))
        joined = True
    return out


def hotspots(places, subject, sails, leg, where):
    """The tenths of a leg where our gain or loss on a group was biggest, dearest first.

    Our time over each tenth against the group's middle boat, turned into lengths at our own rate on the leg.
    `where` gives our place on the page at a time, or None where GPS is missing. The first tenth of leg 1 is
    left out: in a gate start boats join the leg at different places, so time over it is not a gain or a loss.
    """
    rows = {r["sail"]: (i, r["ladder_us"]) for i, r in enumerate((places or {}).get("boat_legs", [])) if r["leg"] == leg and r.get("ladder_us")}
    pace = rate(places, subject, leg)
    if subject not in rows or not pace:
        return []
    i, ours = rows[subject]
    theirs, out = [rows[s][1] for s in sorted(sails) if s in rows], []
    if len(theirs) < HOT_BOATS:
        return []
    for k in range(1 if leg == 1 else 0, len(ours) - 1):
        took = (ours[k + 1] - ours[k]) / 1e6
        gained = (median((t[k + 1] - t[k]) / 1e6 for t in theirs) - took) * pace / BL
        at = where((ours[k] + ours[k + 1]) // 2)
        if abs(gained) >= HOT_LENGTHS and at:
            out.append(dict(step=k + 1, steps=len(ours) - 1, lengths=gained, at=at, boats=len(theirs), evidence=f"places.json#/boat_legs/{i}"))
    return sorted(out, key=lambda h: (-abs(h["lengths"]), h["step"]))[:HOT_MOST]


def build(graph, cohorts, sides, boats, marks, places=None):
    """Everything the page draws. `sides` is {"courseside": ..., "gybes": ...}; no latitude or longitude is kept."""
    nodes = {n["id"]: n for n in graph["nodes"]}
    fleet = {n["sail"]: n["id"] for n in nodes.values() if n["type"] == "boat"}
    controls = {n["index"]: n for n in nodes.values() if n["type"] == "control_point"}
    subject = cohorts["subject"]
    members = {g: {m["tracker_sail"] for m in cohorts[g] if m["tracker_sail"] and m["tracker_sail"] != subject} for g in GROUPS}
    others = {g: sum(m["tracker_sail"] != subject for m in cohorts[g]) for g in GROUPS}
    legs = []
    for source, kind in SOURCES:
        for info in sides[source]["legs"]:
            leg = info["leg"]
            found = {r["sail"]: (i, r) for i, r in enumerate(sides[source]["boat_legs"]) if r["leg"] == leg}
            spans = {s: tuple(nodes[f"{fleet[s]}/event/{k}"]["utc_us"] for k in (leg - 1, leg)) for s in found}
            ends = [marks[m] for m in controls[leg]["marks"]]
            begin = [p[0] for s, (a, _) in spans.items() if (p := boats[s].at(a))]
            finish = [p for _, b in spans.values() if (p := middle(ends, b))]
            if not begin or not finish:
                continue
            # The same middle line the side was measured from, checked against it.
            start, top = (tuple(median(p[i] for p in x) for i in (0, 1)) for x in (begin, finish))
            if abs(norm(sub(top, start)) - info["line_m"]) > 1:
                raise ValueError(f"leg {leg}: the tracks do not match the side of the course measured for this race")
            when = sorted(b for _, b in spans.values())[len(spans) // 2]
            place = lambda p: (right_of(p, start, top), dot(sub(p, start), sub(top, start)) / norm(sub(top, start)))
            tracks = []
            for sail in sorted(set(found) & (members["race"] | members["overall"] | {subject})):
                i, row = found[sail]
                pieces = segments(boats[sail], *spans[sail], start, top)
                tracks.append(dict(sail=sail, us=sail == subject, groups=[g for g in GROUPS if sail in members[g]],
                                   pieces=pieces, unknown_s=row["unknown_s"], mean_offset_m=row["mean_offset_m"],
                                   source_id=row["source_id"], start_us=spans[sail][0], end_us=spans[sail][1],
                                   evidence=f"{source}.json#/boat_legs/{i}"))
            seat = lambda t: (p := boats[subject].at(t)) and place(p[0])
            hot = {g: hotspots(places, subject, members[g], leg, seat) for g in GROUPS} if subject in boats else {g: [] for g in GROUPS}
            legs.append(dict(leg=leg, kind=kind, hotspots=hot, length_m=info["line_m"], middle_m=sides[source]["config"]["middle_m"],
                             marks=[dict(name=n, at=place(p[0])) for n in controls[leg]["marks"] if (p := marks[n].at(when))],
                             tracks=tracks))
    legs.sort(key=lambda x: x["leg"])
    seen = {}
    for x in legs:
        seen[x["kind"]] = seen.get(x["kind"], 0) + 1
        x["name"] = f"{x['kind'].capitalize()} {seen[x['kind']]} (leg {x['leg']})"
    return dict(race=graph["race"], subject=subject, left_out=left_out_line(cohorts), others=others, sizes={g: len(cohorts[g]) for g in GROUPS}, legs=legs)


def drawing(leg):
    xy = [p for t in leg["tracks"] for piece in t["pieces"] for p in piece] + [m["at"] for m in leg["marks"]] + [
        (0, 0), (0, leg["length_m"])]
    pad = leg["length_m"] * .04
    left, right = min(p[0] for p in xy) - pad, max(p[0] for p in xy) + pad
    low, high = min(p[1] for p in xy) - pad, max(p[1] for p in xy) + pad
    size = sqrt((right - left) * (high - low))
    band = leg["middle_m"]
    out = [f'<svg viewBox="{left:.1f} {-high:.1f} {right - left:.1f} {high - low:.1f}" role="img" '
           f'aria-label="{escape(leg["name"])}, next mark at the top">',
           f'<rect class="band" x="{-band:g}" y="{-leg["length_m"]:.1f}" width="{2 * band:g}" height="{leg["length_m"]:.1f}"/>',
           f'<path class="middle" d="M0 0V{-leg["length_m"]:.1f}"/>']
    # Ours last, so it is on top.
    for t in sorted(leg["tracks"], key=lambda t: t["us"]):
        d = "".join("M" + "L".join(f"{x:.1f} {-y:.1f}" for x, y in piece) for piece in t["pieces"])
        if d:
            who = "us" if t["us"] else "leader " + " ".join(t["groups"])
            out.append(f'<path class="{who}" d="{d}"><title>{escape(t["sail"])}</title></path>')
    for g, found in leg["hotspots"].items():
        for h in found:
            (x, y), way = h["at"], "gain" if h["lengths"] > 0 else "loss"
            out.append(f'<g class="leader {g} spot {way}"><circle cx="{x:.1f}" cy="{-y:.1f}" r="{size * .012:.1f}"/>'
                       f'<text x="{x + size * .02:.1f}" y="{-y + size * .01:.1f}" font-size="{size * .032:.1f}">{signed(h["lengths"])}</text></g>')
    for m in leg["marks"]:
        x, y = m["at"]
        out.append(f'<circle class="mark" cx="{x:.1f}" cy="{-y:.1f}" r="{size * .008:.1f}"><title>{escape(m["name"])}</title></circle>')
    return "".join(out) + "</svg>"


def signed(n):
    return f"{'+' if n > 0 else chr(0x2212)}{abs(n):.0f} BL"


def side_text(offset, band):
    if offset is None:
        return "not enough GPS"
    return "middle" if abs(offset) < band else f"{abs(offset) / BL:.0f} BL {'right' if offset > 0 else 'left'}"


STYLE = """:root{color-scheme:light dark;--ink:#1c2430;--paper:#fff;--soft:#667080;--band:#eef1f5;--leader:#3f7fc1;--us:#d1460f;--gain:#1a7f37;--loss:#b3261e}
@media(prefers-color-scheme:dark){:root{--ink:#e8ecf2;--paper:#14181f;--soft:#9aa5b4;--band:#222934;--leader:#7fb2e8;--us:#ff8a4c;--gain:#5fd07a;--loss:#ff8a80}}
body{font:16px system-ui;margin:16px;max-width:900px;color:var(--ink);background:var(--paper)}
select{font:inherit;padding:8px;margin:0 12px 8px 4px}svg{width:100%;max-height:75vh;display:block}
path{fill:none;vector-effect:non-scaling-stroke;stroke-linejoin:round}.leader{stroke:var(--leader);stroke-width:1.5;opacity:.7}
.us{stroke:var(--us);stroke-width:3.5}.middle{stroke:var(--soft);stroke-width:1;stroke-dasharray:5 5}.band{fill:var(--band)}
.mark{fill:var(--ink)}.spot{opacity:1;stroke:none}.gain{fill:var(--gain)}.loss{fill:var(--loss)}.spot text{font-weight:700;stroke:var(--paper);stroke-width:3;paint-order:stroke;vector-effect:non-scaling-stroke}.key b{color:var(--leader)}.key b+b{color:var(--us)}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:6px;border-bottom:1px solid var(--band)}
[data-group=race] .leader:not(.race),[data-group=overall] .leader:not(.overall),section[hidden]{display:none}"""
SCRIPT = """const leg=document.getElementById("leg"),group=document.getElementById("group");
function show(){document.body.dataset.group=group.value;
document.querySelectorAll("section").forEach(s=>{s.hidden=s.dataset.leg!==leg.value})}
leg.onchange=group.onchange=show;show()"""


def render(page, hashes=None):
    legs = page["legs"]
    if not legs:
        raise ValueError("no beat or run with a measured side to draw")
    options = "".join(f'<option value="{x["leg"]}">{escape(x["name"])}</option>' for x in legs)
    groups = "".join(f'<option value="{g}">{g.capitalize()} top {page["sizes"][g]}</option>' for g in GROUPS)
    out = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>{escape(page["race"])}: their tracks over ours</title><style>{STYLE}</style><body data-group="race">'
           f'<h1>{escape(page["race"])}: their tracks over ours</h1>'
           f'<label>Leg<select id="leg">{options}</select></label><label>Leaders<select id="group">{groups}</select></label>'
           f'<p class="key"><b>Leaders</b>, <b>{escape(page["subject"])}</b>. Next mark at the top. The shaded strip is the middle. '
           'A break in a line is missing GPS. The dots are hotspots: where we gained (+) or lost (\u2212) most on their middle boat.</p>']
    if page["left_out"]:
        out.append(f'<p>{escape(page["left_out"])}</p>')
    for n, x in enumerate(legs):
        out.append(f'<section data-leg="{x["leg"]}"{" hidden" if n else ""}><h2>{escape(x["name"])}</h2>')
        for g in GROUPS:
            drawn = sum(g in t["groups"] and bool(t["pieces"]) for t in x["tracks"])
            out.append(f'<p class="leader {g}">{g.capitalize()} top {page["sizes"][g]}: {drawn} of '
                       f'{page["others"][g]}{" others" if page["others"][g] < page["sizes"][g] else ""} drawn.</p>')
        for g in GROUPS:
            said = "; ".join(f"{100 * (h['step'] - 1) // h['steps']} to {100 * h['step'] // h['steps']}% in, {'gained' if h['lengths'] > 0 else 'lost'} {abs(h['lengths']):.0f} BL"
                             for h in x["hotspots"][g])
            out.append(f'<p class="leader {g}">Hotspots: {said or f"none of {HOT_LENGTHS} BL or more"}.</p>')
        if not any(t["us"] and t["pieces"] for t in x["tracks"]):
            out.append("<p>No track for us on this leg.</p>")
        out.append(drawing(x))
        out.append("<details><summary>How we know</summary><div class=\"wrap\"><table><tr><th>Boat</th><th>Average side</th>"
                   "<th>GPS missing</th><th>Evidence</th></tr>")
        for t in sorted(x["tracks"], key=lambda t: not t["us"]):
            row = "us-row" if t["us"] else "leader " + " ".join(t["groups"])
            out.append(f'<tr class="{row}"><td>{escape(t["sail"])}</td><td>{side_text(t["mean_offset_m"], x["middle_m"])}</td>'
                       f'<td>{t["unknown_s"]:.0f}s</td><td>{escape(t["evidence"])}, track {escape(t["source_id"][:12])}, '
                       f'{t["start_us"]} to {t["end_us"]} UTC µs</td></tr>')
        out.append("</table></div></details></section>")
    files = "".join(f"<li>{escape(k)} {escape(v)}</li>" for k, v in sorted((hashes or {}).items()))
    out.append(f"<p>Private: real tracks. Do not share or commit.</p>"
               f"<details><summary>Files used</summary><ul>{files}</ul></details><script>{SCRIPT}</script></body></html>\n")
    return "".join(out)


def safe_output(path):
    """Inside the repository only .private is allowed, because everything else could be committed."""
    out = private_output(path)
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT / ".private"):
        raise ValueError("inside the repository the overlay may only be written under .private/")
    return out


def make(folder, source_dir, course=None, gate_config=None):
    """The finished page for a built race, or None when no beat or run had a side to draw."""
    folder = Path(folder)
    names = ("legs", "cohorts", "courseside", "gybes", "places", "fleet_inventory")
    files = {n: folder / f"{n}.json" for n in names}
    hashes = {n: digest(f) for n, f in files.items()}
    data = {n: json.loads(files[n].read_text(encoding="utf-8")) for n in names[:5]}
    gate_cfg, gate_hash = read_gate_config(gate_config)
    for n in ("courseside", "gybes", "places"):
        made = data[n]["provenance"]
        if [made[k] for k in ("event_graph_sha256", "cohorts_sha256", "inventory_sha256", "gate_config_sha256")] != [
                hashes["legs"], hashes["cohorts"], hashes["fleet_inventory"], gate_hash]:
            raise ValueError(f"{n} was built from different inputs")
    course, _ = full_course(Path(course or folder / "inputs/course.json").read_bytes())
    boats, marks = build_paths(load_observations(files["fleet_inventory"], source_dir), course, gate_cfg)
    static = {m["name"] for m in course["marks"] if m["is_static"]}
    marks = {n: StaticMark(x) if n in static else x for n, x in marks.items()}
    page = build(data["legs"], data["cohorts"], data, boats, marks, data["places"])
    return render(page, hashes) if page["legs"] else None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("race_folder", help="built race, with legs, cohorts, courseside and gybes")
    p.add_argument("source_dir", help="original boat tracks; only read")
    p.add_argument("output", help="new private HTML file")
    p.add_argument("--course", help="course file; default is the race folder's copy")
    p.add_argument("--gate-config")
    a = p.parse_args()
    safe_output(a.output)
    page = make(a.race_folder, a.source_dir, a.course, a.gate_config)
    if page is None:
        raise SystemExit("No beat or run of this race has a measured side to draw.")
    write_private(a.output, page)


if __name__ == "__main__":
    main()
