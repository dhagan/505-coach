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
from .cohorts import left_out_line
from .results import write_private

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "config/debrief-questions.json"
SCHEMA = "debrief-1"
BL = 5.05
KNOT = 1.94384449
GROUPS = ("race", "overall")
TITLES = dict(R="Result", L="Leaders", C="Conditions", E="Errors", H="Habits", V="VMG", P="Polars and targets")
ASKS = dict(R="How did we do?", L="What did the leaders do?", C="What were the wind and tide doing?",
            E="Where were our mistakes?", H="What do we keep getting wrong?", V="How well did we make ground to the mark?", P="How fast should we sail, at what angle?")
LONG = 160  # characters; a longer answer is drawn lighter so it stays readable
COLUMNS = ("Question", "Answer", "How we know", "How sure")
FILES = {k: k+".json" for k in (
    "cohorts", "legs", "places", "start", "topcone", "roundings", "straightline",
    "turncost", "tacks", "laylines", "courseside", "gybes", "gatechoice", "windcheck",
    "habits", "targets", "conditions", "timesplit")}

def questions():
    return json.loads(QUESTIONS.read_text())["questions"]

def load(folder, ready=None, habits=None):
    """The race's artifacts and their hashes.

    The comparison across races lives outside the race folder. It is read only from the
    `habits` path given, which must exist, so an old one is never picked up.
    """
    out, hashes = {}, {}
    for name, file in FILES.items():
        path = Path(folder)/file
        if name=="habits":
            if habits is None: continue
            path = Path(habits)
        if name=="habits" or (ready is None or name in ready) and path.is_file():
            raw = path.read_bytes()
            out[name] = json.loads(raw)
            hashes[name] = hashlib.sha256(raw).hexdigest()
    return out, hashes

def rows(data, key, subject=None):
    return [(i,r) for i,r in enumerate(data.get(key, []))
            if subject is None or r.get("sail")==subject]

def fmt(n, decimals=1):
    text = f"{n:.{decimals}f}"
    return text if float(text) else text.lstrip("-")

def bl(n):
    """Signed boat lengths. Nothing gained or lost has no sign."""
    text = f"{n/BL:+.1f}"
    return (text if float(text) else text[1:])+" BL"

def how_sure(clear=False, direct=False, whole=False):
    """The owner's rule, 25 December 2026.

    High: counted or measured straight from full tracks, and well past the measuring error.
    Medium: just as clear, but it leans on an estimated wind or some boats are missing. Low: everything else.
    """
    return "Low" if not clear else "High" if direct and whole else "Medium"

def ref(source, key, i):
    return dict(artifact=FILES[source], pointer=f"/{key}/{i}")

class Report:
    def __init__(self, data, subject):
        self.data, self.subject, self.mistakes, self.moments = data, subject, {}, {}
        self.result = {q["id"]:dict(**q, answer="Not enough data",
                         how_we_know="Required evidence or an agreed rule is missing.",
                         how_sure="Not enough data", evidence=[]) for q in questions()}

    def put(self, id, answer, how, evidence, sure=None):
        """`sure` holds what `how_sure` needs. A rule that does not say is Low."""
        if evidence:
            once = {(e["artifact"], e["pointer"]): e for e in evidence}
            self.result[id].update(answer=answer, how_we_know=how, how_sure=how_sure(**(sure or {})), evidence=list(once.values()))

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
                size=self.data["cohorts"].get(group+"_size") or len(members)
                out.append(f"{group} top {size}: {label(v)} ({len(each)} peers)")
                evidence+=self.evidence(name,key,found)
        return "; ".join(out),evidence

    def build(self):
        from .debrief_rules import SECTIONS
        for section in SECTIONS:
            section.answer(self)
        return list(self.result.values())

def has_track(member):
    return member.get("track_state")=="verified_nonempty" and member.get("supported_edges",0)>0

def is_boat(member, subject):
    """A boat can be published under one sail and tracked under another."""
    return subject in (member.get("sail"), member.get("tracker_sail"))

def group_summary(c, name, subject):
    """Who is in one leader group, where that order comes from, and who can be compared."""
    members=c.get(name,[])
    rank="race_rank" if name=="race" else "overall_rank"
    if members and all(m.get(rank) is not None for m in members): source="published results" if name=="race" else "published standings"
    elif name=="race" and members and all(m.get("gps_finish") is not None for m in members): source="GPS provisional"
    else: source="membership not established"
    sail=lambda m: m.get("sail") or m.get("tracker_sail") or "unknown boat"
    return dict(size=c.get(name+"_size") or len(members), members=len(members),
                with_tracks=sum(map(has_track,members)), source=source,
                includes_us=any(is_boat(m,subject) for m in members),
                compared_with=sum(has_track(m) and not is_boat(m,subject) for m in members),
                without_tracks=[sail(m) for m in members if not has_track(m)],
                without_finish=[sail(m) for m in members if "race_rank" in m and m["race_rank"] is None and m.get("gps_finish") is None],
                aliases=[dict(sail=m["sail"],tracked_as=m["tracker_sail"]) for m in members
                         if m.get("sail") and m.get("tracker_sail") and m["sail"]!=m["tracker_sail"]])

def finish_summary(c, subject):
    """Our finish and every boat without one. A missing finish is never filled in."""
    results=c.get("results",[])
    ours=next((m for m in results if is_boat(m,subject)),None)
    missing=lambda m: m.get("race_rank") is None and m.get("gps_finish") is None
    return dict(published=c.get("provenance",{}).get("results_status") not in (None,"unpublished"),
                ours=dict(race_rank=ours.get("race_rank"),gps_finish=ours.get("gps_finish"),scoring_code=ours.get("scoring_code")) if ours else None,
                without_finish=[dict(sail=m.get("sail"),scoring_code=m.get("scoring_code")) for m in results if missing(m)])

def build(data, hashes=None, subject=None):
    c=data.get("cohorts",{})
    subject=subject or c.get("subject") or "USA 9252"
    ours=next((m for m in c.get("results",[])+c.get("race",[])+c.get("overall",[]) if is_boat(m,subject)),{})
    # Track rows use the tracker's sail; the page shows the published one.
    tracked=ours.get("tracker_sail") or subject
    subject=ours.get("sail") or subject
    gone=left_out_line(c)
    return dict(schema_version=SCHEMA, subject=subject, **({"left_out":gone} if gone else {}),
                race=next((data[k]["race"] for k in FILES if k!="cohorts" and isinstance(data.get(k,{}).get("race"),str)),None),
                cohorts={name:group_summary(c,name,subject) for name in GROUPS}, finishes=finish_summary(c,subject),
                artifact_hashes=hashes or {}, target_card={g:data.get("targets",{}).get("groups",{}).get(g,{}).get("bands",[]) for g in GROUPS}, rows=Report(data,tracked).build())

STYLE = """
:root{color-scheme:light dark;--soft:light-dark(#526879,#a3b4c0);--line:light-dark(#d0dae1,#34424d);--fill:light-dark(#eef3f6,#1c262e);--link:light-dark(#075985,#7dd3fc)}
*{box-sizing:border-box}
body{font:16px/1.45 system-ui,sans-serif;max-width:76rem;margin:auto;padding:1.25rem;background:light-dark(#fff,#11181d);color:light-dark(#14242f,#e6edf2)}
h1{font-size:1.7rem;line-height:1.2;margin:0}h2{font-size:1.3rem;margin:2.2rem 0 .6rem;scroll-margin-top:1rem}h2 small{font-weight:400;font-size:1rem;color:var(--soft);margin-left:.4rem}
a{color:var(--link)}.soft{color:var(--soft)}header p,header ul{margin:.4rem 0;max-width:46rem}header ul{padding-left:1.2rem}
nav{display:flex;flex-wrap:wrap;gap:.4rem;margin-top:1rem}nav a{padding:.45rem .75rem;border:1px solid var(--line);border-radius:.4rem;text-decoration:none}
table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.6rem .7rem;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
thead th{font-size:.85rem;color:var(--soft);background:var(--fill)}
.debrief{table-layout:fixed}.debrief th:nth-child(1){width:24%}.debrief th:nth-child(3){width:30%}.debrief th:nth-child(4){width:7.5rem}
.debrief tbody th{font-weight:400}.id{color:var(--soft);font-size:.8rem;margin-right:.45rem}
.answer{font-weight:600;white-space:pre-line}.why{font-size:.9rem}.why p{margin:0;white-space:pre-line}.long .answer{font-weight:400}.none .answer{font-weight:400;color:var(--soft)}
details{margin-top:.35rem;font-size:.85rem}summary{cursor:pointer;color:var(--link)}details ul{margin:.3rem 0;padding-left:1rem}
.card{font-variant-numeric:tabular-nums;max-width:46rem}.card th,.card td{overflow-wrap:normal}.card td:not(:last-child):not([colspan]){white-space:nowrap}
@media screen and (max-width:44rem){
body{padding:.9rem}nav a{padding:.6rem .75rem}
.debrief,.debrief tbody,.debrief tr,.debrief tbody th,.debrief td{display:block;width:auto!important}
.debrief thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.debrief tr{padding:.85rem 0;border-bottom:1px solid var(--line)}.debrief tbody th,.debrief td{padding:0;border:0}
.debrief .answer{font-size:1.1rem;margin:.15rem 0 .4rem}.debrief .long .answer{font-size:1rem}
.debrief .why:before,.debrief .sure:before{content:attr(data-label) ": ";color:var(--soft)}.why p{display:inline}.sure{font-size:.9rem;margin-top:.2rem}
.card th,.card td{padding:.45rem .3rem;font-size:.85rem}}
@media print{:root{color-scheme:light}body{font-size:10pt;padding:0;max-width:none}nav,details{display:none}h2{break-after:avoid;margin-top:1.2rem}tr{break-inside:avoid}thead{display:table-header-group}th,td{padding:.3rem .4rem}.debrief th:nth-child(1){width:21%}.debrief th:nth-child(3){width:27%}.debrief th:nth-child(4){width:4.6rem}.why{font-size:.85rem}}
"""

def some(names, limit=3):
    return ", ".join(names[:limit])+(f" and {len(names)-limit} more" if len(names)>limit else "")

def group_line(name, g):
    """One leader group in a few short sentences."""
    title=f"{name.title()} top {g['size']}"
    if g["source"]=="membership not established": return f"{title}: not enough data to say who is in it."
    said=[{"GPS provisional":f"{title}: order from GPS, provisional, not the official result.",
           "published results":f"{title}: from the published result.",
           "published standings":f"{title}: from the published standings."}[g["source"]]]
    if g["members"]<g["size"]: said.append(f"Only {g['members']} found.")
    said.append(f"{g['with_tracks']} of {g['members']} had tracks"+(f" (none for {some(g['without_tracks'])})." if g["without_tracks"] else "."))
    if g["includes_us"]: said.append(f"We are in it, so we are compared with the other {g['compared_with']}.")
    if g["without_finish"]: said.append(f"No finish in this race: {some(g['without_finish'])}.")
    said += [f"{a['sail']} was tracked as {a['tracked_as']}." for a in g["aliases"]]
    return " ".join(said)

def finish_line(f):
    ours, missing=f["ours"], f["without_finish"]
    said=[]
    if ours and ours["race_rank"] is None and ours["gps_finish"] is None:
        said.append("We have no finish in this race"+(f" ({ours['scoring_code']})." if ours["scoring_code"] else "."))
    if missing:
        codes=sorted({m["scoring_code"] for m in missing if m["scoring_code"]})
        many=len(missing)!=1
        said.append(f"{len(missing)} boat{'s' if many else ''} in the fleet {'have' if many else 'has'} no {'published' if f['published'] else 'GPS'} finish"+(f" ({', '.join(codes)})." if codes else "."))
    return " ".join(said)

def evidence_html(evidence):
    files={}
    for e in evidence: files.setdefault(e["artifact"],[]).append(e["pointer"])
    lines="".join(f'<li><a href="{escape(f)}">{escape(f)}</a> {escape(", ".join(p))}</li>' for f,p in files.items())
    return f"<details><summary>Evidence ({len(evidence)})</summary><ul>{lines}</ul></details>" if evidence else ""

def card_html(group, bands):
    out=[f'<h2>{escape(group.title())} leaders: target card <small>provisional</small></h2><table class="card"><thead><tr>'
         +"".join(f'<th scope="col">{h}</th>' for h in ("Wind","Angle","Speed (kn)","VMG (kn)","Based on"))+"</tr></thead><tbody>"]
    for b in bands:
        at=b.get("reference")
        cells=f"<td>{at['angle_deg']}°</td><td>{at['speed_kn']:.2f}</td><td>{at['vmg_kn']:.2f}</td>" if at else '<td colspan="3" class="soft">Not enough data</td>'
        out.append(f'<tr><th scope="row">{b["wind_band_kn"]} kn {escape(b["kind"])}, {escape(b["side"])}</th>{cells}<td>{b["boats"]} boats, {b["boat_races"]} boat-races, {b["blocks"]} blocks</td></tr>')
    return "".join(out)+'</tbody></table><p class="soft">What the leaders did, not a proven best. Speed over the ground, wind angle estimated.</p>'

def render(report, card=None, tracks=None):
    rows_, name=report["rows"], report.get("race") or "505"
    answered=sum(r["how_sure"]!="Not enough data" for r in rows_)
    lines=[report.get("left_out")]+[group_line(k,g) for k,g in report["cohorts"].items()]+[finish_line(report["finishes"])]
    out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         f'<link rel="icon" href="data:,"><title>{escape(name)} debrief</title><style>{STYLE}</style></head><body><header><h1>{escape(name)} debrief</h1>',
         f"<p>{escape(report['subject'])}. {answered} of {len(rows_)} questions answered. The rest say what is missing.</p>",
         "<ul>"+"".join(f"<li>{escape(x)}</li>" for x in lines if x)+"</ul><nav aria-label=\"Sections\">"
         +"".join(f'<a href="#{k}">{escape(t)}</a>' for k,t in TITLES.items())+"</nav></header><main>"]
    why,sure=COLUMNS[2:]
    # Roles are spelled out because the phone layout stops these being drawn as a table.
    for key,title in TITLES.items():
        out.append(f'<h2 id="{key}">{escape(title)} <small>{escape(ASKS[key])}</small></h2><table class="debrief" role="table"><thead role="rowgroup"><tr role="row">'
                   +"".join(f'<th scope="col" role="columnheader">{c}</th>' for c in COLUMNS)+'</tr></thead><tbody role="rowgroup">')
        for row in rows_:
            if not row["id"].startswith(key): continue
            none=' class="none"' if row["how_sure"]=="Not enough data" else ' class="long"' if len(row["answer"])>LONG else ""
            out.append(f'<tr role="row" data-id="{row["id"]}"{none}><th scope="row" role="rowheader"><span class="id">{row["id"]}</span>{escape(row["question"])}</th>'
                       f'<td role="cell" class="answer">{escape(row["answer"])}</td><td role="cell" class="why" data-label="{why}"><p>{escape(row["how_we_know"])}</p>{evidence_html(row["evidence"])}</td>'
                       f'<td role="cell" class="sure" data-label="{sure}">{escape(row["how_sure"])}</td></tr>')
        out.append("</tbody></table>")
    out += [card_html(g,b) for g,b in report.get("target_card",{}).items() if b]
    if tracks:
        out.append(f'<p><a href="{escape(tracks)}">Tracks and hotspots</a>. Their tracks over ours, and where we gained or lost most.</p>')
    if card:
        out.append(f'<p><a href="{escape(card)}">Target card to print</a>. A separate page, and it says what its speeds are measured against.</p>')
    return "".join(out)+"</main></body></html>\n"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder"); p.add_argument("output"); p.add_argument("--subject")
    p.add_argument("--habits", help="habits.json, the comparison across races")
    a=p.parse_args()
    data, hashes=load(a.folder,habits=a.habits); report=build(data,hashes,a.subject)
    write_private(a.output,render(report) if a.output.endswith(".html") else json.dumps(report,indent=2,allow_nan=False)+"\n")

if __name__=="__main__":
    main()
