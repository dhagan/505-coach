"""S6: a printable target card, drawn only from the targets file.

The diagram, the target rows, the trade-off rows and the angle tables all read the same
supported curve, so they cannot disagree. A cell with too little data shows a dash.

Run: python -m coach.target_card targets.json card.html [--race hayling-2026-race-1]
"""
import argparse
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path
import re

from .results import write_private
from .targets import DELTAS, KINDS, SCHEMA, SIDES, interpolate

GROUPS = (("overall", "Overall leaders"), ("race", "Race leaders"))
POINT = dict(beat="upwind", run="downwind")
COLOURS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2")
SHAPES = ("circle", "square", "triangle", "diamond")
DASH = "–"
CSS = """
@page{size:A4 portrait;margin:11mm}
*{box-sizing:border-box}body{font:14px/1.4 system-ui,sans-serif;color:#191919;margin:0 auto;padding:16px;max-width:820px;background:#fff}
section{margin:0 0 36px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:0 0 4px}h3{font-size:14px;margin:14px 0 4px}
p{margin:4px 0}.note{color:#555;font-size:12px}ul{margin:4px 0;padding-left:18px}
.wide{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:12.5px}
th,td{padding:4px 6px;border-bottom:1px solid #ccc;text-align:right;white-space:nowrap}
th{font-weight:600;vertical-align:bottom}thead th{border-bottom:1.5px solid #555}
th:first-child,td:first-child,.l{text-align:left}.wrap{white-space:normal}
.key{display:flex;flex-wrap:wrap;gap:4px 18px;margin:4px 0;font-size:12.5px}.key svg{vertical-align:-3px;margin-right:4px}
.polar{display:block;width:100%;max-width:600px;margin:0 auto}.polar.close{max-width:none}.pair{display:grid;grid-template-columns:1fr 1fr;gap:4px 24px}
.block{break-inside:avoid}
@media(max-width:600px){.pair{grid-template-columns:1fr}}
@media print{body{padding:0;max-width:none;font-size:10pt}section{break-before:page;margin:0}section:first-of-type{break-before:auto}
table{font-size:8.6pt}th,td{padding:2.2px 5px}.note{font-size:8.4pt}.wide{overflow:visible}h2,h3{break-after:avoid}tr{break-inside:avoid}.polar{max-width:128mm}.polar.close{max-width:none}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def race_title(name):
    found = re.search(r"race-(\d+)$", name)
    return f"Race {found[1]}" if found else name


def num(n, digits=1, sign=False):
    if n is None:
        return DASH
    text = f"{n:{'+' if sign else ''}.{digits}f}"
    return text.lstrip("+-") if float(text) == 0 else text.replace("-", "−")


def deg(n):
    return DASH if n is None else f"{n:.0f}°"


def table(head, rows, left=1):
    def cell(tag, i, value):
        return f"<{tag}{' class=l' if i < left else ''}>{escape(str(value))}</{tag}>"
    return ("<div class=wide><table><thead><tr>" + "".join(cell("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>" +
            "".join("<tr>" + "".join(cell("td", i, c) for i, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


# ---- the diagram --------------------------------------------------------------------

def place(angle, speed, side, view):
    """Wind from the top, starboard tack on the right. view: centre x, centre y, pixels per knot."""
    cx, cy, scale = view
    x = speed * scale * sin(radians(angle))
    return cx + (x if side == "starboard" else -x), cy - speed * scale * cos(radians(angle))


def marker(x, y, i):
    shape, look = SHAPES[i % 4], f'fill="{COLOURS[i % 7]}" stroke="#fff" stroke-width="1.5"'
    if shape == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" {look}/>'
    points = dict(square=((-5, -5), (5, -5), (5, 5), (-5, 5)), triangle=((0, -7), (6.5, 5), (-6.5, 5)),
                  diamond=((0, -7.5), (7.5, 0), (0, 7.5), (-7.5, 0)))[shape]
    return f'<polygon points="{" ".join(f"{x + a:.1f},{y + b:.1f}" for a, b in points)}" {look}/>'


def polar(bands, centres, close=False):
    """The whole polar, or the same upwind curves drawn larger."""
    bands = [b for b in bands if b["kind"] == "beat" or not close]
    top = max((p["speed_kn"] for b in bands for run in b["curves"] for p in run), default=0)
    if not top:
        return "<p>Not enough data to draw a polar.</p>"
    outer = max(2, int(top // 2 + 1) * 2)
    size, widest = (440, 75) if close else (300, 180)
    view = cx, cy, scale = (450, 470, size / outer) if close else (340, 330, size / outer)
    out = [f'<svg class="polar{" close" if close else ""}" viewBox="{"0 0 900 400" if close else "0 0 680 640"}" role="img" '
           f'aria-label="Speed over the ground by angle to the estimated wind{", upwind only" if close else ""}">',
           '<g font-family="system-ui,sans-serif" font-size="11" fill="#666">']
    for speed in range(2, outer + 1, 2):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{speed * scale:.1f}" fill="none" stroke="#ddd"/>')
        if speed * scale > 80 or not close:
            out.append(f'<text x="{cx + 3}" y="{cy - speed * scale - 2:.1f}">{speed} kn</text>')
    for angle in range(0, widest + 1, 10 if close else 30):
        for side in SIDES if angle % 180 else SIDES[:1]:
            x, y = place(angle, outer, side, view)
            out.append(f'<path d="M{cx} {cy}L{x:.1f} {y:.1f}" stroke="#e6e6e6"/>')
            if angle % 180:
                x, y = place(angle, outer * 1.03, side, view)
                out.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="{"start" if side == "starboard" else "end"}">{angle}°</text>')
    out.append(f'<path d="M{cx} 2v16m-4 -6l4 6l4 -6" fill="none" stroke="#191919" stroke-width="1.5"/>'
               f'<text x="{cx - 10}" y="12" text-anchor="end" fill="#191919">wind</text>'
               f'<text x="{cx - 270}" y="20" font-size="14" fill="#191919">Port tack</text>'
               f'<text x="{cx + 270}" y="20" font-size="14" text-anchor="end" fill="#191919">Starboard tack</text></g>')
    marks = []
    for b in bands:
        i = centres.index(b["wind_band_kn"])
        dash = ' stroke-dasharray="5 4"' if b["target_status"] != "provisional" else ""
        for run in b["curves"]:
            points = " ".join("{:.1f},{:.1f}".format(*place(p["angle_deg"], p["speed_kn"], b["side"], view)) for p in run)
            out.append(f'<polyline points="{points}" fill="none" stroke="{COLOURS[i % 7]}" stroke-width="2.2"{dash}/>')
        if b["reference"]:
            marks.append(marker(*place(b["reference"]["angle_deg"], b["reference"]["speed_kn"], b["side"], view), i))
    return "".join(out + marks) + "</svg>"


def key(centres):
    return "<div class=key>" + "".join(f'<span><svg width="16" height="16">{marker(8, 8, i)}</svg>{c} kn</span>'
                                       for i, c in enumerate(centres)) + "<span>Marker = target. Dashed = too few races or no target.</span></div>"


# ---- tables -------------------------------------------------------------------------

def targets(summary):
    rows = []
    for s in summary:
        row = [f"{s['wind_band_kn']} kn"]
        for kind in KINDS:
            b = s[kind]["both"]
            row += [deg(b["angle_deg"]), num(b["speed_kn"]), num(b["vmg_kn"]), deg(b["turn_angle_deg"])] if b else [DASH] * 4
        rows.append(row)
    return table(("Wind", "Upwind angle", "Speed", "VMG", "Tack through", "Downwind angle", "Speed", "VMG", "Gybe through"), rows)


def name(b):
    return f"{b['wind_band_kn']} kn", f"{POINT[b['kind']]} {b['side']}"


def side_targets(bands, own):
    mine, rows = {o["band"]: o for o in own}, []
    for i, b in enumerate(bands):
        t, o = b["reference"], mine.get(i)
        rows.append((*name(b), *((deg(t["angle_deg"]), num(t["speed_kn"]), num(t["vmg_kn"])) if t else [DASH] * 3),
                     *((deg(o["angle_deg"]), num(o["speed_kn"]), num(o["vmg_kn"])) if o else [DASH] * 3),
                     b["boats"], b["races"], b["blocks"], b["reason"] or ""))
    return table(("Wind", "Tack", "Target angle", "Speed", "VMG", "Ours: angle", "Speed", "VMG", "Boats", "Races", "Blocks", "Note"), rows, 2)


def trade(bands):
    rows = []
    for b in bands:
        if not b["reference"]:
            continue
        t = b["reference"]
        rows.append((*name(b), f"{deg(t['angle_deg'])} {num(t['speed_kn'])} / {num(t['vmg_kn'], 2)}",
                     *(f"{num(x['point']['speed_kn'])} / {num(x['point']['vmg_kn'], 2)}" if x["point"] else DASH for x in b["tradeoffs"]),
                     "held up" if b["angle_helps"] else "not proven"))
    return table(("Wind", "Tack", "Target", *(f"{'+' if d > 0 else '−'}{abs(d)}°" for d in DELTAS), ""), rows, 2)


def angles(bands):
    out, empty = [], []
    for kind, step in (("beat", 2), ("run", 4)):
        for band in sorted({b["wind_band_kn"] for b in bands if b["kind"] == kind}):
            curves = {b["side"]: b["curves"] for b in bands if (b["kind"], b["wind_band_kn"]) == (kind, band)}
            ends = [a for c in curves.values() for run in c for a in (run[0]["angle_deg"], run[-1]["angle_deg"])]
            if not ends:
                empty.append(f"{band} kn {POINT[kind]}")
                continue
            rows, last = [], {}

            def cells(a):
                for side in SIDES:
                    run = next((n for n, run in enumerate(curves.get(side, [])) if run[0]["angle_deg"] <= a <= run[-1]["angle_deg"]), None)
                    p = interpolate(curves.get(side, []), a) if run is not None else None
                    fresh = "*" if p and last.get(side, run) != run else ""
                    if p:
                        last[side] = run
                    yield from (fresh + num(p["speed_kn"]), num(p["vmg_kn"], 2)) if p else (DASH, DASH)
            for a in range(min(ends), max(ends) + 1, step):
                rows.append((deg(a), *cells(a)))
            out.append(f"<div class=block><h3>{band} kn {POINT[kind]}</h3>" +
                       table(("Angle", "Port speed", "VMG", "Stbd speed", "VMG"), rows) + "</div>")
    return "<div class=pair>" + "".join(out) + "</div>" + (note(f"Not enough data: {', '.join(empty)}.") if empty else "")


def errors(bands):
    def mae(b, k):
        return num(b["holdouts"].get(k, {}).get("mae_kn"))
    rows = [(*name(b), b["boats"], b["boat_races"], b["races"], b["days"], num(b["minutes"], 0),
             *(mae(b, k) for k in ("race", "boat", "race_and_boat", "day")),
             num(b["holdouts"].get("race", {}).get("no_angle_mae_kn")), b["holdout_blocks"]) for b in bands]
    return table(("Wind", "Tack", "Boats", "Boat-races", "Races", "Days", "Min", "Race out", "Boat out", "Both out", "Day out",
                  "No-angle guess", "Tested"), rows, 2)


def ours(races):
    rows = []
    for race, r in races.items():
        for m in r["match_summary"]:
            rows.append((race_title(race), f"{POINT[m['kind']]} {m['side']}", num(m["seconds"] / 60, 0), m["tacks"], len(m["boats"]),
                         num(m["angle_delta_deg"], 1, True), num(m["speed_delta_kn"], 1, True), num(m["vmg_delta_kn"], 2, True),
                         num(m["gained_bl"], 0, True), num(m["error_bl"], 0),
                         "clear" if m["clear"] else "not clear" if m["enough_tacks"] else "too few"))
    return table(("Race", "Tack", "Min", "Tacks", "Leaders", "Angle °", "Speed kn", "VMG kn", "Lengths", "± error", ""), rows, 2)


def wind(result):
    rows = []
    for race, w in result["race_wind"].items():
        if not w:
            rows.append((race_title(race), *[DASH] * 6))
            continue
        others = [o["share_in_another_band"] for o in w["other_stations"]]
        rows.append((race_title(race), f"{num(w['low_kn'])} to {num(w['high_kn'])}", num(w["median_kn"]), deg(w["direction_from_deg"]),
                     num(w["leg_axis_offset_deg"], 0, True), w["reports"],
                     f"{100 * min(others):.0f} to {100 * max(others):.0f}%" if others else DASH))
    return table(("Race", "Station kn", "Middle", "From", "Leg wind minus station °", "Reports", "Other stations: band changes"), rows)


def tide(rows):
    by = {(r["wind_band_kn"], r["kind"], r["side"]): r for r in rows}
    out = []
    for band, kind in sorted({k[:2] for k in by}):
        p, s = (by.get((band, kind, side)) for side in SIDES)
        gap = [num(p[k] - s[k], 1, True) if p and s else DASH for k in ("ground_speed_kn", "tide_removed_speed_kn")]
        out.append((f"{band} kn {POINT[kind]}", *(num(x[k]) if x else DASH for x in (p, s)
                                               for k in ("ground_speed_kn", "tide_removed_speed_kn")), *gap))
    return table(("Wind", "Port ground", "Port, tide off", "Stbd ground", "Stbd, tide off", "Port minus stbd ground", "tide off"), out)


# ---- pages --------------------------------------------------------------------------

def group_note(g, title):
    members = (g.get("membership") or {r: v["membership"] for r, v in g["races"].items()}).values()
    gps = sum(m["provisional"] for m in members)
    text = f"{title}: top {max(m['members'] for m in members)} of each race" if title.startswith("Race") else f"{title}: top {max(m['members'] for m in members)} of the final results"
    return text + (f". Provisional: {gps} of {len(members)} races have no published result here, so GPS finish order is used." if gps else ".")


STAR = "* A new run of angles, sailed by other boats or in other races. Do not compare speeds across it. A dash means too few boats."


def section(title, *parts):
    return f"<section><h2>{escape(title)}</h2>" + "".join(parts) + "</section>"


def note(text):
    return f"<p class=note>{escape(text)}</p>"


def render(result, races=None):
    if result.get("schema_version") != SCHEMA:
        raise ValueError("unsupported targets schema")
    groups = result["groups"]
    held = list(groups["race"]["races"])
    chosen = held if races is None else list(races)
    if set(chosen) - set(held):
        raise ValueError("race not in this targets file")
    centres = sorted({b["wind_band_kn"] for g in groups.values() for b in g["bands"]} |
                     {b["wind_band_kn"] for g in groups.values() for r in chosen for b in g["races"][r]["bands"]})
    count, cfg = len(result["races"]), result["config"]
    out = ["<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">",
           f"<title>505 target card</title><style>{CSS}</style>",
           "<section><h1>505 target card</h1>",
           f"<p>What the leaders sailed over {count} race{'s' * (count != 1)}. Provisional: these are not shown to be the best angles.</p>"]
    for n, (group, title) in enumerate(GROUPS):
        g = groups[group]
        if n:
            out.append("<section>")
        out += [f"<h2>{title}</h2>", note(group_note(g, title)), polar(g["bands"], centres), key(centres), targets(g["summary"]),
                "<h3>The same upwind curves, larger</h3>", polar(g["bands"], centres, True),
                note(f"Port and starboard averaged. Speed and VMG in knots over the ground. Wind bands are ±{cfg['wind_band_half_width_kn']:g} kn "
                     f"at {result['station']}, off the course. A dash means not enough data."), "</section>"]
    for group, title in GROUPS:
        g = groups[group]
        out.append(section(
            f"{title}: each tack, and 1° to 3° either side", side_targets(g["bands"], g["own"]),
            note("Ours is our own usual steady sailing in the same wind band. It is not matched minute for minute; the race pages are."),
            "<h3>Speed / VMG if you sail a wider (+) or narrower (−) angle</h3>", trade(g["bands"]),
            note("Upwind, wider is lower. Downwind, wider is lower too. VMG changes partly by geometry. “Not proven” means angle did "
                 "not predict speed on races left out, so do not read a best angle from the row.")))
        out.append(section(f"{title}: speed by angle", note(STAR), angles(g["bands"])))
    seen = [b["optimum"] for g in groups.values() for b in g["bands"]]
    found = [f"{b['wind_band_kn']} kn {POINT[b['kind']]} {b['side']} {b['optimum']['peak']['angle_deg']}°" for g in groups.values()
             for b in g["bands"] if b["optimum"]["status"] == "provisional"]
    why = {}
    for o in seen:
        if o["reason"]:
            text = re.sub(r"when \S+ is", "when one race is", o["reason"])
            why[text] = why.get(text, 0) + 1
    out.append(section(
        "How far to trust it", "<p>Average miss in speed (kn) on sailing the curve never saw.</p>",
        *(f"<h3>{t}</h3>" + errors(groups[g]["bands"]) for g, t in GROUPS),
        note("“No-angle guess” is the usual speed in that wind, whatever the angle, on the same tested blocks. Where it is as good as “Race out”, the curve adds little on a new day."),
        "<h3>Best angle</h3>", f"<p>{'Provisional: ' + escape('; '.join(found)) if found else 'None can be named.'}</p><ul>",
        *(f"<li>{n} of {len(seen)} curves: {escape(text)}</li>" for text, n in sorted(why.items(), key=lambda x: (-x[1], x[0]))), "</ul>"))
    checks = [f"<h3>{t}</h3>" + tide(groups[g]["tide_check"]) for g, t in GROUPS if groups[g]["tide_check"]]
    out.append(section(
        "Wind and tide", "<h3>Wind evidence</h3>", wind(result),
        note("Leg wind is estimated from the fleet's two tacks. “Band changes” is how much of our sailing would move to another wind band if a different station were used."),
        *(["<h3>Tide check: a sensitivity, not a target</h3>",
           note("Ground speed of the leaders, then the same minutes with a modeled tide taken off (Copernicus, nearest grid cell to the course). A model, not a measurement."),
           *checks] if checks else []),
        "<h3>Read this first</h3><ul>", *(f"<li>{escape(t)}</li>" for t in result["limitations"]),
        "<li>No targets for reaching.</li></ul>"))
    for race in chosen:
        parts = []
        for group, title in GROUPS:
            r = groups[group]["races"][race]
            m = r["membership"]
            parts += [f"<h3>{title}</h3>", note(f"{m['leaders_with_tracks']} other leaders with tracks. Membership: {m['source']}" + (" (provisional)." if m["provisional"] else ".")),
                      targets(r["summary"]) if r["summary"] else "<p>Not enough data.</p>", trade(r["bands"]) if any(b["reference"] for b in r["bands"]) else ""]
            lacking = [f"{' '.join(name(b))}: {b['reason']}" for b in r["bands"] if not b["reference"]]
            parts += [note("No target: " + "; ".join(lacking) + ".")] if lacking else []
        out.append(section(f"{race_title(race)}: what its leaders sailed", *parts,
                           note("One race only, so there is no other race to test it on.")))
        parts = []
        for group, title in GROUPS:
            r = groups[group]["races"][race]
            parts += [f"<h3>Us against {title.lower()}, same minute, leg and tack</h3>",
                      ours({race: r}) if r["match_summary"] else "<p>Not enough data.</p>"]
            off = r["off_angle"]
            parts += [note(f"Left out, sailing off normal angles: {num(off['seconds'] / 60, 0)} min, {num(off['gained_bl'], 0, True)} lengths.")] if off["blocks"] else []
        parts += [note("Lengths are progress up or down the wind line; plus is a gain. Each minute counts once. The two groups are separate and do not add up.")]
        parts += [note(STAR)]
        parts += [f"<h3>{t}: speed by angle</h3>" + angles(groups[g]["races"][race]["bands"]) for g, t in GROUPS]
        out.append(section(f"{race_title(race)}: our sailing and the angle tables", *parts))
    return "".join(out) + "</html>\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("targets")
    p.add_argument("output", help="new HTML file; print it from a browser for a PDF")
    p.add_argument("--race", action="append", help="only this race's pages after the event pages; repeatable")
    a = p.parse_args()
    write_private(a.output, render(json.loads(Path(a.targets).read_text()), a.race))


if __name__ == "__main__":
    main()
