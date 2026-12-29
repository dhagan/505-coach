"""Where the winners went, for planning the next day. Phone-size pages, newest race first.

    python -m coach.winners OUT.html RACE_FOLDER TRACKS [RACE_FOLDER TRACKS ...]

The winners are each race's top ten. The first page sets every race side by side in order of wind direction, so a
day like tomorrow's is easy to find. Where they went and which side paid are kept apart: good boats can win from the
wrong side. Everything is what happened, not a forecast. The page holds other boats' tracks, so it is private.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from statistics import median

from . import index
from .cohorts import left_out_names
from .gate import SEC
from .legs import iso
from .results import write_private
from .lengths import BL
from .overlay import segments
from .summary import PEERS, SHOW, Race, frame, side_of

EARLY = 1 / 3           # their first side is where they were a third of the way through the leg
POINTS = "north north-east east south-east south south-west west north-west".split()


def first_sides(race, leg, boats, begin, end):
    """How many of the winners were left, in the middle and right a third of the way through the leg."""
    out = Counter()
    for s in race.leaders:
        a, b = race.at(s, leg - 1), race.at(s, leg)
        if a is not None and b is not None:
            t = round(a + (b - a) * EARLY)
            here = segments(boats[s], t, t + SEC, begin, end)
            if here:
                out[side_of(here[0][0][0])] += 1
    return out


def said(count, words=("left", "middle", "right")):
    """ "8 of 10 left", or "Split: 5 left, 4 right"."""
    total = sum(count.values())
    if not total:
        return "Not known"
    best = max(words, key=lambda w: count[w])
    if count[best] * 3 >= total * 2:
        return f"All {total} {best}" if count[best] == total else f"{count[best]} of {total} {best}"
    return "Split: " + ", ".join(f"{count[w]} {w}" for w in words if count[w])


def went(count):
    """The side two in three of them took first, or None."""
    total = sum(count.values())
    return next((side for side, n in count.items() if n * 3 >= total * 2), None)


def last_tack(race, leg):
    """Where the winners made their last tack: how far from the mark, and which tack they came in on."""
    out, side = [], Counter()
    for s in race.leaders:
        mine = [p for p in race.d["pieces"]["pieces"] if p["sail"] == s and p["leg"] == leg]
        turns = [i for i, p in enumerate(mine) if p["kind"] == "tack"]
        if turns and mine[turns[-1]]["left_m"] is not None:
            out.append(mine[turns[-1]]["left_m"] / BL)
            side[next((p["side"] for p in mine[turns[-1]:] if p["side"]), "not known")] += 1
    if len(out) < PEERS:
        return None
    came = " and ".join(f"{side[w]} on {w}" for w in ("port", "starboard") if side[w])
    return f"Last tack {median(out):.0f} BL from the mark, coming in: {came or 'not known'}"


def gate(race, leg):
    info = next((g for g in race.d["gatechoice"]["gates"] if g["leg"] == leg and g["status"] == "measured"), None)
    count = Counter(r["side"] for r in race.d["gatechoice"]["boat_legs"] if r["leg"] == leg and r["sail"] in race.leaders and r.get("side"))
    if not info or not count:
        return None
    up = info.get("upwind") or {}
    nearer = f". The {up['side']} was further upwind*" if up.get("status") == "likely" and up.get("side") else ""
    return f"Gate: {said(count, ('left', 'right')).lower()}{nearer}"


def tide(race, leg):
    """The tide model's line for one leg, in words. It is a model, so it carries an asterisk."""
    text = next((r["answer"] for r in race.d["debrief"]["rows"] if r["id"] == "C4"), "")
    found = re.search(rf"leg {leg}, ([\d.]+ kn towards the [a-z-]+, [a-z ]+)", text)
    return f"{found[1]}*" if found else None


def wind(race):
    """Speed from the station, direction from the fleet's first beat, or the station's where that is missing."""
    seen, made = race.d["pieces"]["wind"], race.data.get("conditions") or {}
    fleet = next((b["fleet_from_deg"] for b in made.get("beats", []) if b.get("fleet_from_deg") is not None), None)
    if not made:                     # no station files, but the fleet still shows the direction
        fleet = next((l["axis_deg"] for l in race.data["tacks"]["legs"] if l["kind"] == "beat"), None)
    end = ((made.get("end") or {}).get("row") or {}).get("speed_kn")
    utc = seen["utc"] or datetime.fromtimestamp(race.d["legs"]["signal_utc_us"] / 1e6, timezone.utc).isoformat()     # without wind, the start says when it was
    return dict(kn=seen["speed_kn"], end=end, deg=fleet if fleet is not None else seen["from_deg"], station=seen["station"], utc=utc)


def look(race, tracks):
    """Everything the pages say about one race."""
    boats, marks = index.paths_of(race.folder, tracks, race.folder / "inputs/course.json")
    legs = []
    for l in race.legs:
        if l["kind"] == "reach" or not l["side"]:
            continue
        seen = frame(race, l, boats, marks)
        if seen:
            begin, end, lead = seen
            legs.append(dict(l, first=first_sides(race, l["leg"], boats, begin, end), lead=lead, begin=begin, end=end,
                             close=last_tack(race, l["leg"]) if l["kind"] == "beat" else gate(race, l["leg"]), tide=tide(race, l["leg"])))
    return dict(race=race, wind=wind(race), legs=legs)


def mark_of(leg):
    """(their first side as a letter, did it pay) for the first page."""
    side, paid = went(leg["first"]), leg["side"]["paid"]
    letter = {"left": "L", "right": "R", "middle": "M", None: "Split"}[side]
    return letter, None if not paid or side is None else paid == side


def chip(leg):
    letter, paid = mark_of(leg)
    word = "" if paid is None else "yes" if paid else "no"
    return f'<span class="chip {word}">{letter}{ {"yes": " ✓", "no": " ✗"}.get(word, "") }</span>'


def drawing(leg):
    """The winners' tracks on one leg, the race's winner in dark. The next mark is at the top."""
    W, H, pad = 170, 150, 8
    end = leg["end"][0] - leg["begin"][0], leg["end"][1] - leg["begin"][1]
    long = (end[0] ** 2 + end[1] ** 2) ** .5
    points = [p for *_, piece in leg["lead"] for p in piece] + [(0, 0), (0, long)]
    wide, low, high = max(abs(x) for x, _ in points), min(y for _, y in points), max(y for _, y in points)
    scale = max(2 * wide / (W - 2 * pad), (high - low) / (H - 2 * pad))
    at = lambda p: f"{W / 2 + p[0] / scale:.1f},{H - pad - (p[1] - low) / scale:.1f}"
    first = leg["winner"]
    g = [f'<line x1="{W / 2}" x2="{W / 2}" y1="{pad}" y2="{H - pad}" class="mid"/>']
    for dark in (False, True):
        g += [f'<polyline points="{" ".join(map(at, piece))}" class="{"one" if dark else "ten"}"/>' for _, s, piece in leg["lead"] if (s == first) == dark]
    x, y = at((0, long)).split(",")
    g.append(f'<circle cx="{x}" cy="{y}" r="4" class="mark"/>')
    return f'<figure><figcaption>{leg["title"]} {chip(leg)}</figcaption><svg viewBox="0 0 {W} {H}" role="img" aria-label="{leg["title"]}: the winners\' tracks">{"".join(g)}</svg></figure>'


def wind_words(w):
    if w["kn"] is None:
        return "Wind speed not known" + (f", from {w['deg']:.0f}\u00b0" if w["deg"] is not None else "")
    speed = f"{w['kn']:.0f} kn" if w["end"] is None or round(w["end"]) == round(w["kn"]) else f"{w['kn']:.0f} to {w['end']:.0f} kn"
    return speed + (f" from {w['deg']:.0f}\u00b0" if w["deg"] is not None else "")


def day(w):
    t = datetime.fromisoformat(w["utc"].replace("Z", "+00:00"))
    return f"{t:%a} {t.day} {t:%b, %H:%M} UTC"


def race_page(r):
    rows, gone = [], left_out_names(r["race"].data["cohorts"])
    for l in r["legs"]:
        s = l["side"]
        paid = f"{s['paid'].capitalize()} paid" + (f", {s['worth_100']:.0f} BL for each 100 BL further over" if s["worth_100"] is not None else "") if s["paid"] else "No side clearly paid" if s["judged"] else "Which side paid is not known"
        more = [paid, l["close"], l["tide"] and f"Tide {l['tide']}", None if s["why"] == "Can't tell." else s["why"].rstrip(".")]
        rows.append(f'<tr><th>{l["title"]}</th><td><b>{said(l["first"])}</b><small>{". ".join(escape(m) for m in more if m)}.</small></td></tr>')
    return (f'<section><div class="top"><h1>{escape(r["race"].name)}</h1><b>{escape(day(r["wind"]))}</b></div><p>{escape(wind_words(r["wind"]))}</p>{f"<p>{escape(gone)}</p>" if gone else ""}'
            f'<div class="maps">{"".join(drawing(l) for l in r["legs"])}</div><table>{"".join(rows)}</table></section>')


def glance(found):
    """Every race on one page, in order of wind direction."""
    judged = [l for r in found for l in r["legs"] if went(l["first"]) and l["side"]["paid"]]
    right = sum(went(l["first"]) == l["side"]["paid"] for l in judged)
    laps = max([2, *(int(l["title"].split()[-1]) for r in found for l in r["legs"])])
    seen = {l["title"] for r in found for l in r["legs"]}
    slots, rows = [n for i in range(1, laps + 1) for n in (f"Beat {i}", f"Run {i}") if i < 3 or n in seen], []
    for r in sorted(found, key=lambda r: (r["wind"]["deg"] is None, r["wind"]["deg"] or 0)):
        by = {l["title"]: l for l in r["legs"]}
        w, first = r["wind"], next((l["tide"] for l in r["legs"] if l["tide"]), None)
        rows.append(f'<tr><td><b>{escape(r["race"].name.replace("Race ", "R"))}</b></td><td>{"n/a" if w["deg"] is None else f"{w['deg']:.0f}\u00b0"}<small>{"" if w["kn"] is None else f"{w['kn']:.0f} kn"}</small></td>'
                    + "".join(f"<td>{chip(by[n]) if n in by else ''}</td>" for n in slots) + f'<td><small>{escape(short_tide(first))}</small></td></tr>')
    station = next((r["wind"]["station"] for r in found if r["wind"]["station"]), None)
    return ('<section><div class="top"><h1>Where the winners went</h1></div>'
            f"<p>Find the wind closest to tomorrow's. Where most of the top ten took one side first and a side clearly paid, they were on it {right} of {len(judged)} times. This is what happened, not a forecast.</p>"
            f'<table class="all"><tr><th></th><th>Wind</th>{"".join(f"<th>{n}</th>" for n in slots)}<th>Tide*</th></tr>{"".join(rows)}</table>'
            '<p><span class="chip yes">L ✓</span> most went left first, and left paid. <span class="chip no">R ✗</span> most went right, and it didn\'t pay. <span class="chip">L</span> no side clearly paid.</p>'
            f'<p>Left and right are the way they were looking: upwind on beats, downwind on runs. First means a third of the way through the leg. {f"Wind speed is from {escape(station)}, not on the course" if station else "There are no station files, so no wind speed"}. Direction is from the fleet. On the maps the dark line is the race\'s winner, where the GPS has it. '
            '* A model, or a best guess.</p></section>')


def short_tide(text):
    if not text:
        return "n/a"
    speed, way, along = re.match(r"([\d.]+) kn towards the ([a-z-]+), (.+?)\*?$", text).groups()
    return f"{speed} kn {''.join(x[0].upper() for x in way.split('-'))}, {along.replace(' you', '')}"


CSS = """@page{size:98mm 200mm;margin:0}*{box-sizing:border-box}:root{--ink:#14202b;--soft:#4f5d6a;--line:#d5dce3;--yes:#0a6b4f;--no:#b3321f}
body{margin:0 auto;max-width:98mm;font:10.5pt/1.3 "Liberation Sans",Arial,sans-serif;color:var(--ink);background:#fff}section{padding:4.5mm 5mm 3mm;break-after:page}section:last-child{break-after:auto}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:3mm}h1{font-size:18pt;line-height:1.1;margin:0}.top b{font-size:9.5pt;color:var(--soft);text-align:right}p{margin:1.5mm 0}
.maps{display:grid;grid-template-columns:1fr 1fr;gap:1.5mm 3mm;margin:1.5mm 0}figure{margin:0}figcaption{font-weight:700;font-size:10pt;margin-bottom:.7mm}svg{width:100%;display:block;border:.25mm solid var(--line)}
polyline{fill:none;stroke-linejoin:round}.ten{stroke:#93a3b1;stroke-width:1}.one{stroke:#14202b;stroke-width:2}.mid{stroke:var(--line);stroke-dasharray:3 3}.mark{fill:#e8a100;stroke:#14202b}
table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:1.3mm 1.5mm 1.3mm 0;border-top:.25mm solid var(--line)}th{font-size:9.5pt;white-space:nowrap}small{display:block;font-size:9pt;color:var(--soft)}
.chip{display:inline-block;padding:0 1.3mm;border-radius:1mm;border:.3mm solid var(--soft);font-weight:700;font-size:9.5pt;white-space:nowrap}.chip.yes{background:var(--yes);border-color:var(--yes);color:#fff}.chip.no{border-color:var(--no);color:var(--no)}
.all th{font-size:8.5pt;white-space:normal}.all td{padding:.9mm 1mm .9mm 0}.all small{font-size:8.5pt}"""


def render(found):
    for r in found:
        first = next((s for s in r["race"].leaders if r["race"].finish.get(s) == 1), None)
        for l in r["legs"]:
            l["winner"] = first
    newest = sorted(found, key=lambda r: r["wind"]["utc"], reverse=True)
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Where the winners went</title>'
            f"<style>{CSS}</style>{glance(found)}{''.join(race_page(r) for r in newest)}</html>")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("output")
    p.add_argument("pairs", nargs="+", help="a built race folder and its tracks folder, for each race")
    a = p.parse_args()
    out = Path(a.output)
    out.unlink(missing_ok=True)
    write_private(str(out), render([look(Race(f, t), t) for f, t in zip(a.pairs[::2], a.pairs[1::2])]))


if __name__ == "__main__":
    main()
