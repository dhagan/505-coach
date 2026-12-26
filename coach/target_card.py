"""S6: the printable target card, after the owner's Hayling v1.1 cards.

One page for the event and one for each race: a block for each wind, upwind and downwind.
Everything else (polar, both tacks, held-out errors, our own sailing) is folded away behind
the pages and prints only if opened. All numbers come from the targets file.

Give it targets made with --tide for the tide-corrected card, which is kept apart from the debrief.

Run: python -m coach.target_card targets-water.json card.html [--race hayling-2026-race-1]
"""
import argparse
from html import escape
import json
from math import cos, radians, sin
from pathlib import Path
import re

from .polar_curve import KINDS, SIDES, read
from .results import write_private
from .targets import CFG, SCHEMA, TURN, WORDS, vmg

COLOURS = {6: "#c0392b", 9: "#e67e22", 12: "#27ae60", 15: "#2e86c1", 18: "#8e44ad"}
# Darker steps of the same colours, so small text stays readable.
INKS = {6: "#a93226", 9: "#a8550a", 12: "#1a7a41", 15: "#21618c", 18: "#76358f"}
DASH = "–"
ANGLES = (45, 47, 49, 50, 51, 53, 56)
CSS = """
@page{size:A4 portrait;margin:12mm}
*{box-sizing:border-box}body{font:15px/1.4 "Segoe UI",Helvetica,Arial,system-ui,sans-serif;color:#172539;background:#fff;margin:0 auto;max-width:620px;padding:12px}
h1{font-size:25px;line-height:1.2;margin:4px 0}h3{font-size:14px;margin:16px 0 4px}p{margin:3px 0}.sub,.foot{color:#4d5c6b;font-size:12.5px}
.page{margin-bottom:28px}.band{display:grid;grid-template-columns:92px 1fr;gap:4px 12px;border:1px solid;border-left-width:7px;border-radius:10px;padding:9px 12px;margin:9px 0;break-inside:avoid}
.wind{font-size:23px;font-weight:700;line-height:1.1}.small{font-size:12px;color:#4d5c6b}.flag{color:#b03a2e;font-size:11.5px;font-weight:700;margin-top:6px}
.kind+.kind{margin-top:9px}.label{font-size:11.5px;font-weight:700;color:#4d5c6b;letter-spacing:.03em}
.main{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 14px}.angle{font-size:28px;font-weight:700;line-height:1.15}.angle sup{font-size:12px;margin-left:1px}
.speed{font-size:24px;font-weight:700}.vmg{font-size:16px}.turn{margin-left:auto;font-size:14px;color:#4d5c6b}.trade{font-size:13px}.pays{font-size:12.5px;color:#4d5c6b}
details{margin:10px 0;border-top:1px solid #ccc;padding-top:8px}summary{font-weight:600;cursor:pointer;padding:6px 0}
.wide{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:12.5px;font-variant-numeric:tabular-nums}
th,td{padding:4px 6px;border-bottom:1px solid #d5d9dd;text-align:right;white-space:nowrap}th{vertical-align:bottom}th.l,td.l{text-align:left}
.polar{display:block;width:100%}
@media print{body{max-width:none;padding:0;font-size:10.5pt;line-height:1.3}p{margin:1.5px 0}.band{margin:6px 0;padding:7px 12px}.kind+.kind{margin-top:6px}.page{margin:0}.page+.page{break-before:page}details:not([open]){display:none}details{break-before:page;border:0}
.wide{overflow:visible}table{font-size:8.5pt}tr{break-inside:avoid}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def race_title(name):
    found = re.search(r"race-(\d+)$", name)
    return f"race {found[1]}" if found else name


def number(name):
    found = re.search(r"race-(\d+)$", name)
    return found[1] if found else name


def num(n, digits=1, sign=False):
    if n is None:
        return DASH
    text = f"{n:{'+' if sign else ''}.{digits}f}"
    return ("±" if sign else "") + text.lstrip("+-") if float(text) == 0 else text.replace("-", "−")


def deg(n):
    return DASH if n is None else f"{n:.0f}°"


def table(head, rows, left=1):
    def cell(tag, i, value):
        return f"<{tag}{' class=l' if i < left else ''}>{escape(str(value))}</{tag}>"
    return ("<div class=wide><table><thead><tr>" + "".join(cell("th", i, h) for i, h in enumerate(head)) + "</tr></thead><tbody>" +
            "".join("<tr>" + "".join(cell("td", i, c) for i, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>")


# ---- the front ----------------------------------------------------------------------

def trades(both, kind):
    return " · ".join(f"{word} {deg(both['abs_angle_deg'] + d)}: " + (
        f"{num(both[word]['speed_change_kn'], 1, True)} kn, VMG {num(both[word]['vmg_change_kn'], 2, True)}" if both[word] else "not searched")
        for word, d in zip(WORDS[kind], (-2, 2)))


def pays(sides):
    out = []
    for side, letter in zip(SIDES, "SP"):
        t = sides[side]
        if t:
            p = t["pays"]
            out.append(f"{letter} hold {deg(t['abs_angle_deg'])}" if p["change"] == "hold" else
                       f"{letter} {p['change']} to {deg(p['abs_angle_deg'])} (VMG {num(p['vmg_change_kn'], 2, True)})")
    return "pays: " + " · ".join(out)


def half(row, kind):
    both, ink = row[kind]["both"], INKS[row["wind_band_kn"]]
    if not both:
        return f"<div class=kind><div class=label>{kind.upper()}</div><p class=small>no target in this wind</p></div>"
    lead = f'<sup style="color:{ink}">L</sup>' if both["lead_boat_angle"] else ""
    turn = f"<span class=turn>{TURN[kind]} {deg(both['turn_angle_deg'])}</span>" if both["turn_angle_deg"] is not None else ""
    return (f"<div class=kind><div class=label>{kind.upper()}</div><div class=main><span class=angle>{deg(both['abs_angle_deg'])}{lead}</span>"
            f'<span class=speed style="color:{ink}">{num(both["speed_kn"])} kn</span><span class=vmg>VMG {num(both["vmg_kn"])} kn</span>{turn}</div>'
            f"<div class=trade>{escape(trades(both, kind))}</div><div class=pays>{escape(pays(row[kind]['sides']))}</div></div>")


def block(row):
    colour, ink = COLOURS[row["wind_band_kn"]], INKS[row["wind_band_kn"]]
    lo, hi = row["wind_range_kn"]
    flag = f"<div class=flag>PROVISIONAL<br>{len(row['races'])} race{'s' * (len(row['races']) != 1)} only</div>" if row["provisional"] else ""
    return (f'<div class=band style="border-color:{colour}66;border-left-color:{colour};background:{colour}10"><div><div class=wind style="color:{ink}">'
            f"{row['wind_band_kn']} kn</div><div class=small>{lo:g}–{hi:g} kn</div><div class=small>{row['boats']} boats</div>{flag}</div>"
            f"<div>{''.join(half(row, k) for k in KINDS)}</div></div>")


def page(title, under, bands, basis, station, missing=False):
    water = basis == "water"
    notes = [f"{b['wind_band_kn']} kn: {c['text']}" for b in bands for c in b["caveats"] if c["code"] in ("few_races", "side_gap")]
    if any(c["code"] == "flat_curve" for b in bands for c in b["caveats"]):
        notes.append("The upwind curve is too flat to trust the trade-offs.")
    notes += ["L: the lead boats' average angle. The speed curve alone prefers a narrower one.",
              "foot/pinch: 2° wider/narrower upwind. deeper/hotter: 2° wider/narrower downwind.",
              "not searched: outside the range the angle was looked for in.",
              ("Speeds are through the water, tide model removed." if water else
               ("NO TIDE FILE: s" if missing else "S") + "peeds are over the ground, tide included.") + " VMG = speed × cos(angle).",
              f"Wind strength is from {station}, off the course. A boat counts once in each race it sailed."]
    wind = "wind from the fleet's own tacks" + (", tide removed" if water else "")
    return (f"<section class=page><h1>Fleet targets · {escape(title)}</h1><p class=sub>{escape(under)} · top {CFG['leaders']} finishers' best tenth of speed "
            f"{'through the water, tide model removed' if water else 'over the ground, tide included'} · {wind}</p>"
            f"<p class=sub>angle · speed · VMG, both tacks averaged · trade-offs 2° either side</p>" +
            ("".join(map(block, bands)) or "<p>Not enough data for a target in any wind.</p>") +
            "<div class=foot>" + "".join(f"<p>{escape(n)}</p>" for n in notes) + "</div></section>")


# ---- behind it ----------------------------------------------------------------------

def place(angle, speed, side, view):
    """Wind from the top, starboard tack on the right. view: centre x, centre y, pixels per knot."""
    cx, cy, scale = view
    x = speed * scale * sin(radians(angle))
    return cx + (x if side == "starboard" else -x), cy - speed * scale * cos(radians(angle))


def polar(bands):
    """The curves the targets are read from: dashed where provisional, a ring at each target."""
    top = max((v for b in bands for k in KINDS for t in b[k]["sides"].values() if t for _, v in t["curve"]), default=0)
    if not top:
        return "<p>Not enough data to draw a polar.</p>"
    outer = int(top // 2 + 1) * 2
    view = cx, cy, scale = 320, 320, 290 / outer
    out = ['<svg class=polar viewBox="0 0 640 640" role="img" aria-label="Target speed by angle to the wind">',
           '<g font-size="11" fill="#5d6d7e">']
    for speed in range(2, outer + 1, 2):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{speed * scale:.1f}" fill="none" stroke="#d8dee4"/>'
                   f'<text x="{cx + 3}" y="{cy - speed * scale - 2:.1f}">{speed} kn</text>')
    for angle in range(30, 180, 30):
        for side in SIDES:
            x, y = place(angle, outer, side, view)
            tx, ty = place(angle, outer * 1.03, side, view)
            out.append(f'<path d="M{cx} {cy}L{x:.1f} {y:.1f}" stroke="#e8ecef"/><text x="{tx:.1f}" y="{ty + 4:.1f}" '
                       f'text-anchor="{"start" if side == "starboard" else "end"}">{angle}°</text>')
    out.append(f'<text x="{cx - 8}" y="14" text-anchor="end">wind ↓</text><text x="60" y="24" font-size="14">Port tack</text>'
               f'<text x="580" y="24" font-size="14" text-anchor="end">Starboard tack</text>')
    for i, b in enumerate(bands):
        colour = COLOURS[b["wind_band_kn"]]
        out.append(f'<circle cx="24" cy="{560 + 18 * i}" r="5" fill="{colour}"/><text x="35" y="{564 + 18 * i}" font-size="12">{b["wind_band_kn"]} kn</text>')
    out.append("</g>")
    for b in bands:
        colour, dash = COLOURS[b["wind_band_kn"]], ' stroke-dasharray="5 4"' if b["provisional"] else ""
        for kind in KINDS:
            for side, t in b[kind]["sides"].items():
                if t:
                    line = " ".join("{:.1f},{:.1f}".format(*place(a, v, side, view)) for a, v in t["curve"])
                    x, y = place(t["abs_angle_deg"], t["speed_kn"], side, view)
                    out.append(f'<polyline points="{line}" fill="none" stroke="{colour}" stroke-width="2.2"{dash}/>'
                               f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#fff" stroke="{colour}" stroke-width="2.2"/>')
    return "".join(out) + "</svg>"


def tacks(bands):
    rows = []
    for b in bands:
        for kind in KINDS:
            for side in ("port", "starboard"):
                t = b[kind]["sides"][side]
                if t:
                    by = {x["offset_deg"]: x for x in t["trade_offs"]}
                    rows.append((f"{b['wind_band_kn']} kn", f"{kind} {side}", f"{deg(t['abs_angle_deg'])} {num(t['speed_kn'])} / {num(t['vmg_kn'], 2)}",
                                 *(f"{num(by[d]['speed_kn'])} / {num(by[d]['vmg_kn'], 2)}" + ("*" if by[d]["outside_search"] else "") if d in by else DASH
                                   for d in (-3, -2, -1, 1, 2, 3))))
    return table(("Wind", "Tack", "Target speed / VMG", "−3°", "−2°", "−1°", "+1°", "+2°", "+3°"), rows, 2) + (
        "<p class=foot>* outside the range searched. A dash means no curve there; nothing is filled in.</p>")


def by_angle(bands):
    rows = []
    for b in bands:
        points = {s: dict(map(tuple, t["curve"])) for s, t in b["upwind"]["sides"].items() if t}
        for a in ANGLES:
            cells = [read(points[s], a) if s in points else None for s in ("port", "starboard")]
            if any(v is not None for v in cells):
                rows.append((f"{b['wind_band_kn']} kn", deg(a), *(x for v in cells for x in ((num(v), num(vmg(a, v), 2)) if v is not None else (DASH, DASH)))))
    return table(("Wind", "Angle", "Port speed", "VMG", "Starboard speed", "VMG"), rows, 2)


def support(bands):
    rows = []
    for b in bands:
        for kind in KINDS:
            for side in ("port", "starboard"):
                t = b[kind]["sides"][side]
                if t:
                    h = t.get("held_out", {})
                    r, o = h.get("race", {}), h.get("boat", {})
                    rows.append((f"{b['wind_band_kn']} kn", f"{kind} {side}", t["boat_races"], len(b["races"]), num(r.get("speed_error_kn")), num(o.get("speed_error_kn")),
                                 num(r.get("usual_speed_error_kn")), num(r.get("angle_error_deg")), num(r.get("change_error_kn"), 2), num(r.get("no_change_error_kn"), 2)))
    return table(("Wind", "Tack", "Boats in races", "Races", "Race out kn", "Boat out kn", "No angle kn", "Lead angle °", "Change kn", "No change kn"), rows, 2) + (
        "<p class=foot>Each target was made again without one race, or one boat, then compared with the speeds left out. “No angle” guesses the usual "
        "speed whatever the angle. “Change” is how well the curve gives the change in one boat's speed with angle; “no change” guesses there is none.</p>")


def ours(part, basis_text):
    names, rows = dict(race="race top 15", overall="overall top 15"), []
    for g, c in part["compared"].items():
        for m in c["summary"]:
            rows.append((f"{m['kind']} {m['side']}", names[g], num(m["seconds"] / 60, 0), m["tacks"], num(m["angle_delta_deg"], 1, True), num(m["speed_delta_kn"], 1, True),
                         num(m["vmg_delta_kn"], 2, True), num(m["gained_bl"], 0, True), num(m["error_bl"], 0), "clear" if m["clear"] else "not clear" if m["enough_tacks"] else "too few"))
    out = ["<h3>Us against the leaders, same minute, leg and tack</h3>",
           table(("Tack", "Leaders", "Min", "Tacks", "Angle °", "Speed kn", "VMG kn", "Lengths", "± error", ""), rows, 2) if rows else "<p>Not enough data.</p>",
           f"<p class=foot>{escape(basis_text)}. Plus is a gain. The two groups are separate and do not add up.</p>"]
    rows = [(f"{a['wind_band_kn']} kn", f"{a['kind']} {a['side']}", num(a["own"]["seconds"] / 60, 0), deg(a["own"]["angle_deg"]), num(a["own"]["speed_kn"]),
             num(a["own"]["vmg_kn"]), num(a["own"]["short_bl_per_minute"]), num(a["finishers"] and a["finishers"]["short_bl_per_minute"])) for a in part["against_target"]]
    if rows:
        out += ["<h3>Us against the target</h3>", table(("Wind", "Tack", "Min", "Our angle", "Speed", "VMG", "Short, lengths a min", f"Top {CFG['leaders']} short"), rows, 2),
                f"<p class=foot>The target is the top {CFG['leaders']}'s best tenth, so they fall short of it too. Compare the last two columns.</p>"]
    return "".join(out)


def winds(parts):
    rows = []
    for race, p in parts.items():
        w, total = p["wind"], sum(p["wind"]["steps"].values())
        rows.append((number(race), f"{w['windows_with_fleet_wind']}/{w['windows']}", f"{100 * w['steps']['station+offset'] / total:.0f}%" if total else DASH,
                     num(w["offset_deg"], 1, True) + "°", f"{num(w['low_kn'])}–{num(w['high_kn'])}", "tide removed" if p["basis"] == "water" else "NO TIDE FILE" if p["tide_file_missing"] else "over the ground"))
    return table(("Race", "Windows with fleet wind", "Station used", "Fleet minus station", "Station kn", "Basis"), rows) + (
        "<p class=foot>Fleet wind is halfway between the fleet's two tacks in each two-minute window. Where too few boats were beating, the station's direction is shifted by the usual difference.</p>")


def groups(result):
    rows = []
    own = {b["wind_band_kn"]: {k: b[k]["both"] for k in KINDS} for b in result["bands"]}
    for band in own:
        for kind in KINDS:
            cells = [own[band][kind]] + [next((b[kind] for b in result["top15"][g] if b["wind_band_kn"] == band), None) for g in ("race", "overall")]
            rows.append((f"{band} kn", kind, *(f"{deg(c['abs_angle_deg'])} {num(c['speed_kn'])} / {num(c['vmg_kn'])}" if c else DASH for c in cells)))
    return table(("Wind", "", f"Top {CFG['leaders']} finishers (the card)", "Race top 15", "Overall top 15"), rows, 2)


def render(result, races=None):
    if result.get("schema_version") != SCHEMA:
        raise ValueError("unsupported targets schema")
    parts = result["race_parts"]
    chosen = list(parts) if races is None else list(races)
    if set(chosen) - set(parts):
        raise ValueError("race not in this targets file")
    pooled = len(result["races"]) > 1
    out = ["<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\">",
           f"<title>Fleet targets</title><style>{CSS}</style>"]
    if pooled:
        out.append(page("event", "Races " + ", ".join(map(number, result["races"])), result["bands"], result["basis"], result["station"],
                        any(p["tide_file_missing"] for p in parts.values()) and result["basis"] == "ground"))
    for race in chosen:
        out.append(page(race_title(race), "one race", parts[race]["bands"], parts[race]["basis"], parts[race]["wind"]["station"], parts[race]["tide_file_missing"]))
    first = result["bands"]
    out += ["<details><summary>Polar and each tack</summary>", polar(first), tacks(first), "<h3>Upwind speed and VMG by angle</h3>", by_angle(first), "</details>",
            "<details><summary>How far to trust it</summary>", support(first), f"<h3>Top {CFG['leaders']} finishers, us included, against the two top-15 groups: angle, speed / VMG</h3>", groups(result),
            "<h3>Wind and tide</h3>", winds(parts), "<ul class=foot>", *(f"<li>{escape(t)}</li>" for t in result["limitations"]), "</ul></details>"]
    for race in chosen:
        out += [f"<details><summary>{escape(race_title(race).capitalize())}: our sailing</summary>",
                ours(parts[race], "Both " + ("through the water, tide model removed" if parts[race]["basis"] == "water" else "over the ground, tide included")), "</details>"]
    return "".join(out) + "</html>\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("targets")
    p.add_argument("output", help="new HTML file; print it from a browser for a PDF")
    p.add_argument("--race", action="append", help="only this race's page after the event page; repeatable")
    a = p.parse_args()
    write_private(a.output, render(json.loads(Path(a.targets).read_text(encoding="utf-8")), a.race))


if __name__ == "__main__":
    main()
