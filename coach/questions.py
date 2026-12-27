"""Answer a new question by picking filters. No AI: it only adds up what each piece of a race was worth.

    python -m coach.questions OUT.html RACE_FOLDER [RACE_FOLDER ...] [--boat "USA 1"]

The page has a list for each filter. The questions saved in config/questions.conf are printed in the report. Both
read pieces.json, and web/questions.js adds up the same way as `answer` here; a test holds them to that.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from .index import read
from .races import by_number, number
from .results import write_private

ROOT = Path(__file__).resolve().parents[1]
FILE, WEB = ROOT / "config" / "questions.conf", Path(__file__).resolve().parent / "web"
CHOICES = dict(leg=("beat", "run", "reach"), number=("1", "2", "3"), piece=("straight", "tack", "gybe", "rounding"), side=("port", "starboard"),
               part=("left", "middle", "right"), wind=("light", "medium", "strong"))
SPLITS = (*CHOICES, "race")
AGAINST = ("top", "near")
LIGHT, STRONG = 10, 15                  # knots


def saved(path=FILE):
    """[(words, filters, split)] from the settings file. A mistake says which line."""
    out = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = line.partition("#")[0].strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3 or not parts[0] or parts[2] not in SPLITS:
            raise ValueError(f"questions.conf line {n}: write it as: your words | filters | one of {', '.join(SPLITS)}")
        picked = {}
        for word in parts[1].split():
            name, _, value = word.partition("=")
            if name == "races" and all(v.isdigit() for v in value.split(",")):
                picked["races"] = value.split(",")
            elif value in CHOICES.get(name, ()) or name == "against" and value in AGAINST:
                picked[name] = value
            else:
                raise ValueError(f"questions.conf line {n}: I don't know {word}")
        out.append((parts[0], picked, parts[2]))
    return out


def rows_of(race):
    """Every piece of one race with the words the filters use."""
    legs, kn = {l["leg"]: l for l in race["legs"]}, race["wind"]["speed_kn"]
    wind = None if kn is None else "light" if kn < LIGHT else "strong" if kn > STRONG else "medium"
    name = number(race["race"])
    return [dict(sail=p["sail"], race=name, leg=legs[p["leg"]]["kind"], number=legs[p["leg"]]["name"].split()[-1], piece=p["kind"], side=p["side"],
                 part=p["part"], wind=wind, top=p["bl"], near=p["near_bl"], doubt=bool(p["doubts"])) for p in race["pieces"]]


def answer(rows, sail, picked, split):
    """[(value of the split, lengths, races it was in, races it lost, pieces, a doubtful piece in it)]"""
    worth, found = picked.get("against", "top"), defaultdict(list)
    for r in rows:
        if (r["sail"] == sail and r[worth] is not None and r[split] is not None and ("races" not in picked or r["race"] in picked["races"])
                and all(r[k] == picked[k] for k in CHOICES if k in picked)):
            found[r[split]].append(r)
    order = CHOICES.get(split) or sorted(found, key=by_number)
    out = []
    for value in order:
        if value in found:
            races = defaultdict(float)
            for r in found[value]:
                races[r["race"]] += r[worth]
            out.append((value, sum(races.values()), len(races), sum(v < 0 for v in races.values()), len(found[value]), any(r["doubt"] for r in found[value])))
    return out


def page(folders, boat=None):
    races = [read(f, "pieces") for f in folders]
    rows = [r for race in races for r in rows_of(race)]
    sails = sorted({r["sail"] for r in rows})
    fields = ("race", "leg", "number", "piece", "side", "part", "wind")
    packed = [[sails.index(r["sail"]), *(r[f] for f in fields), *(None if r[k] is None else round(r[k], 2) for k in AGAINST), int(r["doubt"])] for r in rows]
    data = dict(sails=sails, me=boat or read(folders[0], "cohorts")["subject"], fields=["sail", *fields, *AGAINST, "doubt"], rows=packed, choices=CHOICES,
                races=sorted({r["race"] for r in rows}, key=by_number), saved=[dict(words=w, picked=p, split=s) for w, p, s in saved()])
    text = (WEB / "questions.html").read_text(encoding="utf-8").replace("{{CODE}}", (WEB / "questions.js").read_text(encoding="utf-8"))
    return text.replace("{{DATA}}", json.dumps(data, separators=(",", ":"), allow_nan=False).replace("</", "<\\/"))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("output")
    p.add_argument("races", nargs="+")
    p.add_argument("--boat")
    a = p.parse_args()
    out = Path(a.output)
    out.unlink(missing_ok=True)
    write_private(str(out), page(a.races, a.boat))


if __name__ == "__main__":
    main()
