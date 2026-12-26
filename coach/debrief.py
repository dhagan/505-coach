"""Deterministic debrief over existing, read-only JSON artifacts.

Run: python -m coach.debrief .private/races/RACE output.html
Only report supported observations; no inferred intent or owner-approved confidence.
"""
import argparse
import hashlib
import json
from html import escape
from pathlib import Path
from statistics import median
from .results import write_private

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "config/debrief-questions.json"
SCHEMA = "debrief-1"
BL = 5.05
KNOT = 1.94384449
GROUPS = ("race", "overall")
TITLES = dict(R="Result", L="Leaders", C="Conditions", E="Errors", H="Habits", P="Polars and targets")
FILES = {k: k+".json" for k in (
    "cohorts", "legs", "places", "start", "topcone", "roundings", "straightline",
    "turncost", "tacks", "laylines", "courseside", "gybes", "gatechoice", "windcheck",
    "habits", "targets", "conditions")}

def questions():
    return json.loads(QUESTIONS.read_text())["questions"]

def load(folder, ready=None):
    out, hashes = {}, {}
    for name, file in FILES.items():
        path = Path(folder)/file
        if (ready is None or name in ready) and path.is_file():
            raw = path.read_bytes()
            out[name] = json.loads(raw)
            hashes[name] = hashlib.sha256(raw).hexdigest()
    return out, hashes

def rows(data, key, subject=None):
    return [(i,r) for i,r in enumerate(data.get(key, []))
            if subject is None or r.get("sail")==subject]

def fmt(n, decimals=1):
    return f"{n:.{decimals}f}"

def bl(n):
    return f"{n/BL:+.1f} BL"

def ref(source, key, i):
    return dict(artifact=FILES[source], pointer=f"/{key}/{i}")

class Report:
    def __init__(self, data, subject):
        self.data, self.subject = data, subject
        self.result = {q["id"]:dict(**q, answer="Not enough data",
                         how_we_know="Required evidence or an agreed rule is missing.",
                         how_sure="Not enough data", evidence=[]) for q in questions()}

    def put(self, id, answer, how, evidence):
        if evidence:
            self.result[id].update(answer=answer, how_we_know=how, how_sure="Low", evidence=evidence)

    def missing(self, id, reason):
        self.result[id]["how_we_know"] = reason

    def own(self, name, key):
        return rows(self.data.get(name,{}), key, self.subject)

    def evidence(self, name,key, found):
        return [ref(name,key,i) for i,_ in found]

    def cohorts(self):
        c=self.data.get("cohorts",{})
        return {g:[m for m in c.get(g,[]) if m.get("tracker_sail") != self.subject] for g in GROUPS}

    def groups(self, name, key, value, predicate=lambda r:True, label=lambda r:"", groups=GROUPS):
        """One median per boat first; comparison membership never silently replaced."""
        out, evidence=[],[]
        allrows=rows(self.data.get(name,{}),key)
        for group in groups:
            members=self.data.get("cohorts",{}).get(group,[])
            names={m.get("tracker_sail") for m in members if m.get("tracker_sail")!=self.subject}
            found=[(i,r) for i,r in allrows if r.get("sail") in names and predicate(r) and value(r) is not None]
            each={}
            for _,r in found:
                each.setdefault(r["sail"],[]).append(value(r))
            if each:
                v=median(median(x) for x in each.values())
                out.append(f"{group} top {len(members)}: {label(v)} ({len(each)} peers)")
                evidence+=self.evidence(name,key,found)
        return "; ".join(out),evidence

    def build(self):
        from .debrief_rules import SECTIONS
        for section in SECTIONS:
            section.answer(self)
        return list(self.result.values())

def build(data, hashes=None, subject=None):
    c=data.get("cohorts",{})
    subject=subject or c.get("subject") or "USA 9252"
    groups={}
    for name in GROUPS:
        members=c.get(name,[])
        groups[name]=dict(members=len(members), with_tracks=sum(m.get("track_state")=="verified_nonempty" and m.get("supported_edges",0)>0 for m in members),
                          source=("GPS provisional" if any(m.get("gps_finish") is not None for m in members) else "published results" if members and all(m.get("race_rank" if name=="race" else "overall_rank") is not None for m in members) else "membership not established"))
    return dict(schema_version=SCHEMA, subject=subject, cohorts=groups, artifact_hashes=hashes or {}, target_card={g:data.get("targets",{}).get("groups",{}).get(g,{}).get("bands",[]) for g in GROUPS}, rows=Report(data,subject).build())

def render(report):
    out=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>505 race debrief</title><style>body{font:16px system-ui;margin:20px;max-width:1100px}table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{padding:8px;vertical-align:top;border-bottom:1px solid #bbb;overflow-wrap:anywhere}th{text-align:left;background:#eee}th:nth-child(2){width:40%}th:nth-child(4){width:15%}@media(max-width:600px){body{margin:8px;font-size:13px}th,td{padding:4px}}@media print{details{display:none}h2{break-after:avoid}}</style>',f"<h1>505 debrief — {escape(report['subject'])}</h1>"]
    for k,v in report["cohorts"].items():
        out.append(f"<p>{escape(k.title())} top {v['members']}: {v['with_tracks']} with tracks ({escape(v['source'])})</p>")
    for key,title in TITLES.items():
        out.append(f"<h2>{escape(title)}</h2><table><thead><tr><th>Question</th><th>Answer</th><th>How we know</th><th>How sure</th></tr></thead><tbody>")
        for row in report["rows"]:
            if not row["id"].startswith(key): continue
            evidence="".join(f"<li>{escape(e['artifact']+'#'+e['pointer'])}</li>" for e in row["evidence"])
            out.append(f"<tr><td>{escape(row['id']+' '+row['question'])}</td><td>{escape(row['answer'])}</td><td>{escape(row['how_we_know'])}"+(f"<details><summary>Evidence</summary><ul>{evidence}</ul></details>" if evidence else "")+f"</td><td>{escape(row['how_sure'])}</td></tr>")
        out.append("</tbody></table>")
    for group,bands in report.get("target_card",{}).items():
        if not bands: continue
        out.append(f"<h2>{escape(group.title())} leaders — provisional target card</h2><table><thead><tr><th>Wind / point / side</th><th>Observed leader angle, speed, VMG</th><th>Support</th></tr></thead><tbody>")
        for b in bands:
            ref=b.get("reference")
            line=f"{ref['angle_deg']}° / {ref['speed_kn']:.2f} kn / {ref['vmg_kn']:.2f} kn" if ref else "Not enough data"
            out.append(f"<tr><td>{b['wind_band_kn']} kn / {escape(b['kind'])} / {escape(b['side'])}</td><td>{line}</td><td>{b['boats']} boats, {b['boat_races']} boat-races, {b['blocks']} blocks</td></tr>")
        out.append("</tbody></table><p>Ground speed, estimated wind angle. Unsupported points and optimum are not invented.</p>")
    return "".join(out)+"</html>\n"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder"); p.add_argument("output"); p.add_argument("--subject")
    a=p.parse_args()
    data, hashes=load(a.folder); report=build(data,hashes,a.subject)
    write_private(a.output,render(report) if a.output.endswith(".html") else json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main()
