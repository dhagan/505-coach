"""Follow every debrief evidence pointer to its row, and on to the original track points.

Run: python -m coach.evidence .private/races/RACE TRACKS_FOLDER
Reads only. Prints no coordinates. Exits 1 if any pointer is broken or cannot be followed.

Each pointer ends in one state:
  traced      the row, its track hash and its points or times are all in the original track
  fleet       one row for the whole fleet on a leg: its files are unchanged and the leg exists, but it names no boat
  published   a line of the published results, which has no track points
  across      rests on more than one race: a line of the comparison across races, or a target speed. Every race
              file it was made from is unchanged; points in other races are checked race by race
  station     a named weather or model record, or a figure from a weather or tide file named in its artifact
  incomplete  the row lacks the fields needed to follow it; the missing fields are listed
  broken      the row does not exist, or it disagrees with the original track
"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from . import debrief
from .ingest import normalize
from .kml import read_kml
from .results import write_private
from .observations import micros

SCHEMA = "evidence-check-1"
STATES = ("traced", "fleet", "published", "across", "station", "incomplete", "broken")
# Lists with one row for the whole fleet on a leg. They name no boat, so they rest on the files they were made from.
FLEET = re.compile(r"/(?:legs|gates|beats)/\d+(?:/|$)")
SPANS = (("start_us", "end_us"), ("entry_us", "mark_us"), ("window_us", None))
POINTS = ("utc_us", "crossed_us", "return_us", "approach_us")
MADE_FROM = {"event_graph": "legs", "inventory": "fleet_inventory"}
UNITS = {"us": "microseconds UTC", "s": "seconds", "m": "metres", "mps": "metres per second",
         "deg": "degrees", "kn": "knots"}
# A leg's stated support and ours may differ by rounding only.
SUPPORT_TOLERANCE = 0.005


class Broken(ValueError):
    """The pointer contradicts its source."""


class Incomplete(ValueError):
    """The row does not carry enough to be followed."""


def registry_problems(registry, requirements, specification):
    """What stops the questions being each documented question exactly once, in order."""
    wanted = re.findall(r"^\*\*([RLCEHVP]\d+)\*\* (.+?)\s*$", requirements, re.M)
    listed = [(q["id"], q["question"]) for q in registry]
    out = [f"{i} appears {n} times" for i, n in Counter(i for i, _ in listed).items() if n > 1]
    ids, need = [i for i, _ in listed], [i for i, _ in wanted]
    out += [f"{i} is in the requirements but not the registry" for i in need if i not in ids]
    out += [f"{i} is in the registry but not the requirements" for i in ids if i not in need]
    if not out and ids != need:
        out.append("the questions are not in the order of the requirements")
    words = dict(wanted)
    out += [f"{i} is worded differently in the requirements" for i, q in listed if i in words and words[i] != q]
    rows = re.findall(r"^\| ([RLCEHVP]\d+) \| (.+?) \|", specification, re.M)
    count = Counter(i for i, _ in rows)
    out += [f"{i} has {count[i]} rows in the specification" for i in dict.fromkeys(ids) if count[i] != 1]
    # The specification's S7 table states measurements, not the question text.
    out += [f"{i} is worded differently in the specification" for i, q in rows
            if not i.startswith("P") and i in dict(listed) and dict(listed)[i] != q]
    return out


def follow(document, pointer):
    """(value, context) for a JSON pointer. Context holds the fields of the row and what encloses it."""
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise Broken("not a JSON pointer")
    value, context = document, {}
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list) and re.fullmatch(r"0|[1-9]\d*", part) and int(part) < len(value):
            value = value[int(part)]
        elif isinstance(value, dict) and part in value:
            value = value[part]
        else:
            raise Broken("row does not exist")
        if isinstance(value, dict):
            context = {**context, **value}
    return value, context


class Track:
    """One original track: which points exist, and where the gaps are."""
    def __init__(self, path):
        source = read_kml(path)
        self.source_id = source["file_sha256"]
        fixes, edges, _ = normalize(source["rows"], self.source_id)
        self.at = {f["ordinal"]: micros(f["utc"]) for f in fixes}
        self.times = [micros(f["utc"]) for f in fixes]
        self.gaps = [(self.at[e["from_ordinal"]], self.at[e["to_ordinal"]]) for e in edges if e["gap"]]

    def crossed(self, a, b):
        return [(x, y) for x, y in self.gaps if x < b and y > a]

    def inside(self, a, b):
        if not self.times or a < self.times[0] or b > self.times[-1]:
            raise Broken("time is outside the original track")

    def point(self, t):
        self.inside(t, t)
        i = bisect_right(self.times, t) - 1
        if self.times[i] != t and any(x < t < y for x, y in self.gaps):
            raise Broken("time falls inside a GPS gap")

    def support(self, a, b):
        self.inside(a, b)
        lost = sum(min(b, y) - max(a, x) for x, y in self.crossed(a, b))
        return 1 - lost / (b - a) if b > a else 1.0

    def ordinals(self, wanted):
        if any(o not in self.at for o in wanted):
            raise Broken("point ordinal is not in the original track")
        times = [self.at[o] for o in wanted]
        return min(times), max(times)


class Tracer:
    def __init__(self, data, hashes, inventory, inventory_hash, folder, habits=None):
        self.data, self.folder = data, Path(folder)
        self.habits, self.races = habits and Path(habits), None
        self.hashes = {**hashes, "fleet_inventory": inventory_hash}
        self.names = {file: name for name, file in debrief.FILES.items()}
        self.inventory = {t["sail"]: t for t in inventory["tracks"]}
        self.tracks, self.chain, self.siblings = {}, {}, {}
        self.nodes = {n["id"]: n for n in data.get("legs", {}).get("nodes", [])}
        self.last = max((n["index"] for n in self.nodes.values() if n["type"] == "control_point"), default=None)

    def lineage(self, name):
        """Check that an artifact was made from the files beside it."""
        if name not in self.chain:
            made = self.data[name].get("provenance") or {}
            stale = [k for k, v in made.items() if k.endswith("_sha256") and v is not None
                     and self.hashes.get(MADE_FROM.get(k[:-7], k[:-7]), v) != v]
            self.chain[name] = stale, any(k.endswith("_sha256") for k in made)
        stale, stated = self.chain[name]
        if stale:
            raise Broken("made from a different file: " + ", ".join(stale))
        return [] if stated else ["artifact source hashes"]

    def across(self):
        """Every race the comparison names must still be beside it, made of the same files."""
        if self.races is None:
            made = (self.data["habits"].get("provenance") or {}).get("races")
            if not made:
                raise Incomplete("the race files it was made from")
            beside = {}
            for legs in sorted(self.habits.parent.glob("*/legs.json")) if self.habits else ():
                beside[hashlib.sha256(legs.read_bytes()).hexdigest()] = legs.parent
            for race, files in sorted(made.items()):
                folder = beside.get(files.get("legs"))
                if folder is None:
                    raise Broken(f"{race} is not beside it, or its legs have changed")
                for name, digest in sorted(files.items()):
                    path = folder / f"{name}.json"
                    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                        raise Broken(f"{race} {name} has changed since")
            if self.hashes.get("legs") not in {f.get("legs") for f in made.values()}:
                raise Broken("this race is not in the comparison")
            self.races = sorted(made)
        return dict(races=self.races)

    def track(self, sail, source_id):
        entry = self.inventory.get(sail)
        if entry is None:
            raise Broken("boat is not in the track inventory")
        if entry.get("file_sha256") != source_id:
            raise Broken("source_id is not this boat's track in the inventory")
        if sail not in self.tracks:
            path = self.folder / entry["source_file"]
            if not path.is_file():
                raise Broken("original track file is missing")
            self.tracks[sail] = Track(path)
        if self.tracks[sail].source_id != source_id:
            raise Broken("original track file has changed since the inventory")
        return self.tracks[sail]

    def leg(self, row, track):
        """A whole-leg figure rests on the leg's two boundaries, and may leave out stated gaps."""
        node = self.nodes.get(row["leg_id"])
        boat = row["leg_id"].split("/leg/")[0]
        if node is None or self.nodes.get(boat, {}).get("source_id") != row["source_id"]:
            raise Broken("leg_id is not this boat's leg in the event graph")
        ends = [self.nodes.get(f"{boat}/event/{n}", {}) for n in (node["leg"] - 1, node["leg"])]
        if any(e.get("utc_us") is None or not e.get("boat_ordinals") for e in ends):
            raise Broken("leg has no supported start and end")
        for e in ends:
            self.event(e, track)
        a, b = ends[0]["utc_us"], ends[1]["utc_us"]
        support = track.support(a, b)
        if node.get("supported_fraction") is None or abs(node["supported_fraction"] - support) > SUPPORT_TOLERANCE:
            raise Broken("leg does not state the GPS gaps inside it")
        return dict(ordinals=sorted({o for e in ends for o in e["boat_ordinals"]}), interval_us=[a, b],
                    coverage=round(support, 4), gaps_left_out=len(track.crossed(a, b)))

    @staticmethod
    def event(event, track):
        lo, hi = track.ordinals(event["boat_ordinals"])
        track.point(event["utc_us"])
        if not lo <= event["utc_us"] <= hi:
            raise Broken("event time does not match its points")

    def row(self, row, missing):
        missing = missing + [k for k in ("sail", "source_id") if not row.get(k)]
        ordinals = row.get("ordinals") or row.get("boat_ordinals") or []
        spans = [row[a] if b is None else [row[a], row[b]] for a, b in SPANS
                 if row.get(a) is not None and (b is None or row.get(b) is not None)]
        points = [row[k] for k in POINTS if row.get(k) is not None] + [t for t in row.get("ladder_us") or [] if t is not None]
        if row.get("start_us") is not None and row.get("end_us") is None:
            points.append(row["start_us"])
        if not (ordinals or spans or points or row.get("leg_id")):
            missing.append("point ordinals or times")
        if missing:
            raise Incomplete(", ".join(missing))
        track = self.track(row["sail"], row["source_id"])
        if not (ordinals or spans or points):
            return self.leg(row, track)
        if ordinals:
            seen = track.ordinals(ordinals)
            if any(b < seen[0] or a > seen[1] for a, b in spans) or (
                    not spans and points and not any(seen[0] <= t <= seen[1] for t in points)):
                raise Broken("point ordinals and times do not match")
            spans.append(list(seen))
        for t in points:
            track.point(t)
        crossed, stated = 0, row.get("supported_fraction")
        for a, b in spans:
            if a > b:
                raise Broken("interval ends before it starts")
            track.inside(a, b)
            crossed = max(crossed, len(track.crossed(a, b)))
            if stated is not None and abs(stated - track.support(a, b)) > SUPPORT_TOLERANCE:
                raise Broken("states the wrong share of supported track")
        # A row may sit on a gap only if it says so: why it was not measured, or the share that was.
        if crossed and stated is None and not (row.get("reason") and row.get("status") != "measured"):
            raise Broken("measured across a GPS gap that the row does not state")
        every = [t for s in spans for t in s] + points
        a, b = min(every), max(every)
        return dict(ordinals=ordinals, interval_us=[a, b], coverage=round(track.support(a, b), 4), gaps_left_out=crossed)

    def pieces(self, row, missing):
        """A comparison rests on the boat's own blocks, so each of those is followed."""
        if not row["blocks"] and (row.get("result") or {}).get("reason"):          # it says there was nothing to compare, and why
            self.track(row["sail"], row["source_id"])
            return dict(blocks=0, gaps_left_out=0)
        if not row["blocks"]:
            raise Incomplete("any matched sailing")
        blocks = self.data["straightline"]["blocks"]
        if any(not 0 <= n < len(blocks) or blocks[n]["sail"] != row["sail"] for n in row["blocks"]):
            raise Broken("names a block that is not this boat's")
        found = [self.row(blocks[n], list(missing)) for n in row["blocks"]]
        return dict(blocks=len(found), interval_us=[min(f["interval_us"][0] for f in found), max(f["interval_us"][1] for f in found)],
                    coverage=min(f["coverage"] for f in found), gaps_left_out=0)

    def target(self, indexes, missing):
        """A target rests on samples: ours are followed to the tracks, other races' to their unchanged files."""
        if not indexes:
            raise Incomplete("any sailing behind it")
        samples = self.data["targets"].get("samples", [])
        if any(not 0 <= n < len(samples) for n in indexes):
            raise Broken("names a sample that does not exist")
        made = (self.data["targets"].get("provenance") or {}).get("races") or {}
        here = {race for race, files in made.items() if files.get("legs_sha256") == self.hashes.get("legs", "")}
        rows = [samples[n] for n in indexes]
        found = [self.row(r, list(missing)) for r in rows if r["race"] in here]
        others = sorted({r["race"] for r in rows} - here)
        for race in others:
            self.sibling(race, made.get(race))
        out = dict(samples=len(rows), gaps_left_out=0)
        if found:
            out.update(interval_us=[min(f["interval_us"][0] for f in found), max(f["interval_us"][1] for f in found)],
                       coverage=min(f["coverage"] for f in found))
        return ("across", dict(out, races=others)) if others else ("traced", out)

    def sibling(self, race, files):
        """Another race's files must still be the ones the target was made from."""
        if not files:
            raise Incomplete(f"the files {race} was made from")
        if self.habits is None:
            raise Incomplete("the other races' folders (give --habits)")
        if race not in self.siblings:
            folder = self.habits.parent / race
            self.siblings[race] = next((k[:-7] for k, v in sorted(files.items()) if k.endswith("_sha256") and isinstance(v, str) and (
                not (folder / f"{k[:-7]}.json").is_file() or
                hashlib.sha256((folder / f"{k[:-7]}.json").read_bytes()).hexdigest() != v)), None)
        if self.siblings[race]:
            raise Broken(f"{race} {self.siblings[race]} is missing or has changed since")

    def member(self, row):
        """A results line: published, or a GPS finish that must be in the event graph."""
        made = self.data["cohorts"].get("provenance", {})
        if row.get("race_rank") is None and row.get("gps_finish") is not None:
            boat = next((n for n in self.nodes.values() if n["type"] == "boat" and n["sail"] == row["tracker_sail"]), None)
            finish = self.nodes.get(f"{boat['id']}/event/{self.last}") if boat else None
            if not finish or finish.get("utc_us") is None:
                raise Broken("GPS finish is not in the event graph")
            self.event(finish, self.track(boat["sail"], boat["source_id"]))
            return "traced", dict(source_id=boat["source_id"], ordinals=finish["boat_ordinals"],
                                  interval_us=[finish["utc_us"]] * 2, coverage=1.0, gaps_left_out=0)
        if made.get("results_source") == "none" and made.get("legs_sha256"):      # no list was published: the group is the GPS finish order
            return "fleet", dict(source_id=made["legs_sha256"])
        missing = [k for k in ("results_source", "results_sha256") if not made.get(k)]
        if missing:
            raise Incomplete(", ".join(missing))
        return "published", dict(source_id=made["results_sha256"])

    def trace(self, item):
        name = self.names.get(item.get("artifact"))
        out = dict(artifact=item.get("artifact"), pointer=item.get("pointer"))
        try:
            if name not in self.data:
                raise Broken("artifact does not exist")
            value, row = follow(self.data[name], item.get("pointer"))
            found = value if isinstance(value, dict) else row
            out["units"] = sorted({UNITS[s] for k in found if (s := k.rsplit("_", 1)[-1]) in UNITS and "_" in k})
            if row.get("sail"):
                out["sail"] = row["sail"]
            if row.get("source") and row.get("file") and row.get("row") is not None and not row.get("sail"):
                return dict(out, state="station", file=row["file"])
            if row.get("file") and not row.get("sail") and row["file"] in ((self.data[name].get("provenance") or {}).get("files_sha256") or {}):
                self.lineage(name)
                return dict(out, state="station", file=row["file"])
            if name == "habits":
                return dict(out, state="across", **self.across())
            missing = self.lineage(name)
            if name == "cohorts" and missing:
                raise Incomplete(", ".join(missing))
            if name == "cohorts":
                state, more = self.member(row)
                return dict(out, state=state, **more)
            if name == "legs" and row.get("type") in ("boundary_event", "leg"):
                boat = self.nodes[re.split(r"/(?:event|leg)/", row["id"])[0]]
                row = dict(row, sail=boat["sail"], source_id=boat["source_id"],
                           **({"leg_id": row["id"]} if row["type"] == "leg" else {}))
            if name != "legs" and not row.get("sail") and FLEET.match(item["pointer"]):
                if missing:
                    raise Incomplete(", ".join(missing))
                if not any(n["type"] == "leg" and n["leg"] == row.get("leg") for n in self.nodes.values()):
                    raise Broken("names a leg that is not in the event graph")
                return dict(out, state="fleet", leg=row["leg"])
            if name == "targets" and "sample_indexes" in row:
                state, more = self.target(row["sample_indexes"], missing)
                return dict(out, state=state, **more)
            if name == "straightline" and "blocks" in row:
                return dict(out, state="traced", source_id=row["source_id"], **self.pieces(row, missing))
            return dict(out, state="traced", source_id=row.get("source_id"), **self.row(row, missing))
        except Incomplete as problem:
            return dict(out, state="incomplete", reason=str(problem))
        except Broken as problem:
            return dict(out, state="broken", reason=str(problem))


def check(report, tracer):
    """Every answer's evidence, followed. Nothing is dropped: problems are counted and listed."""
    questions, places, faults = [], {}, []
    for name, digest in sorted(report.get("artifact_hashes", {}).items()):
        if tracer.hashes.get(name) != digest:
            faults.append(f"{name} is not the file the debrief was made from")
    for row in report["rows"]:
        answered = row["how_sure"] != "Not enough data"
        if answered and not row["evidence"]:
            faults.append(f"{row['id']} has an answer but no evidence")
        if not answered and not row["how_we_know"].strip():
            faults.append(f"{row['id']} does not say what is missing")
        found = []
        for item in row["evidence"]:
            key = item.get("artifact"), item.get("pointer")
            if key not in places:
                places[key] = tracer.trace(item)
            found.append(places[key])
        questions.append(dict(id=row["id"], answered=answered, evidence=len(found),
                              states=dict(Counter(f["state"] for f in found))))
    problems = defaultdict(lambda: dict(count=0, example=None, questions=[]))
    for row in report["rows"]:
        for item in row["evidence"]:
            p = places[item.get("artifact"), item.get("pointer")]
            if p["state"] in ("incomplete", "broken"):
                where = re.sub(r"/\d+", "/*", str(p["pointer"]))
                q = problems[p["state"], str(p["artifact"]), where, p["reason"]]["questions"]
                if row["id"] not in q:
                    q.append(row["id"])
    for p in places.values():
        if p["state"] in ("incomplete", "broken"):
            entry = problems[p["state"], str(p["artifact"]), re.sub(r"/\d+", "/*", str(p["pointer"])), p["reason"]]
            entry["count"] += 1
            entry["example"] = entry["example"] or p["pointer"]
    total = Counter(p["state"] for p in places.values())
    return dict(schema_version=SCHEMA, pointers=len(places), states={s: total[s] for s in STATES}, faults=faults,
                problems=[dict(state=s, artifact=a, rows=w, reason=r, **problems[s, a, w, r]) for s, a, w, r in sorted(problems)],
                questions=questions, evidence=[places[k] for k in sorted(places, key=str)],
                passed=not (faults or total["incomplete"] or total["broken"]))


def fields(data):
    """What each artifact offers: its schema, its lists, and the fields of their rows."""
    return {name: dict(schema_version=d.get("schema_version"),
                       rows={k: sorted({f for r in v if isinstance(r, dict) for f in r})
                             for k, v in sorted(d.items()) if isinstance(v, list)})
            for name, d in sorted(data.items())}


def summary(result):
    yield f"{result['pointers']} pointers: " + ", ".join(f"{n} {s}" for s, n in result["states"].items() if n)
    yield from result["faults"]
    for p in result["problems"]:
        what = "is missing " if p["state"] == "incomplete" else ""
        yield (f"{p['state'].upper()} {p['artifact']}#{p['rows']} {what}{p['reason']} "
               f"({p['count']} rows, first {p['example']}; used by {', '.join(p['questions'])})")
    yield "PASS" if result["passed"] else "FAIL"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", help="one race's output folder")
    p.add_argument("tracks", help="the original .kml.gz tracks of that race")
    p.add_argument("--report", help="a debrief.json to check; default is a new debrief of the folder")
    p.add_argument("--habits", help="habits.json, the comparison across races, if the debrief used it")
    p.add_argument("--json", help="new private file for every followed pointer and the artifact fields")
    a = p.parse_args(argv)
    data, hashes = debrief.load(a.folder, habits=a.habits)
    raw = (Path(a.folder) / "fleet_inventory.json").read_bytes()
    report = json.loads(Path(a.report).read_text(encoding="utf-8")) if a.report else debrief.build(data, hashes)
    result = check(report, Tracer(data, hashes, json.loads(raw), hashlib.sha256(raw).hexdigest(), a.tracks, a.habits))
    if a.json:
        write_private(a.json, json.dumps(dict(result, debrief=report.get("artifact_hashes"), fields=fields(data)), indent=2, allow_nan=False) + "\n")
    print("\n".join(summary(result)))
    return int(not result["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
