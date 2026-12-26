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
        sub=self.subject
        own=self.own
        ev=self.evidence
        c=self.data.get("cohorts",{})
        marks=own("places","mark_places")
        p=self.data.get("places",{})
        if marks:
            names={x["control"]:x["name"] for x in p.get("controls",[])}
            allm=rows(p,"mark_places")
            parts=[]; refs=[]
            for i,r in marks:
                peers=[(j,x) for j,x in allm if x["control"]==r["control"]]
                lead=min(peers,key=lambda z:z[1]["utc_us"])
                gap=(r["utc_us"]-lead[1]["utc_us"])/1e6
                parts.append(f"{names.get(r['control'],r['control'])}: {r['place']}/{r['boats']}, {gap:.0f}s behind GPS leader")
                refs.extend([ref("places","mark_places",i),ref("places","mark_places",lead[0])])
            official=next((m for m in c.get("results",[]) if m.get("tracker_sail")==sub),{})
            prefix=f"Published finish {official['race_rank']}. " if official.get("race_rank") is not None else ""
            if prefix:
                refs += [ref("cohorts","results",i) for i,r in rows(c,"results") if r.get("tracker_sail")==sub]
            self.put("R1",prefix+"; ".join(parts), "Tracked mark passages; GPS places/times are not official scoring.",refs)
        starts=own("start","starts")
        if starts:
            i,r=starts[0]
            if r.get("after_opening_s") is not None:
                text=f"{r['after_opening_s']:.0f}s after opening, {r['order']}/{r['boats_started']} through"
                if r.get("crossing_share") is not None: text+=f", {r['crossing_share']:.0%} of settled speed"
                self.put("R2",text,"Candidate crossing behind guard boat; speed over ground.",ev("start","starts",starts))
                peers,e=self.groups("start","starts",lambda x:x.get("after_opening_s"),label=lambda v:fmt(v,0)+"s after opening")
                if peers:
                    self.put("L1",peers+"; ours "+fmt(r["after_opening_s"],0)+"s","Median per boat; GPS gate estimates.",e+ev("start","starts",starts))
                if peers and r.get("crossing_share") is not None:
                    self.put("E1",text+"; "+peers,"Observed timing and speed; late does not itself mean wrong.",e+ev("start","starts",starts))
                gains=[x for x in r.get("after",[]) if x.get("gained_m") is not None and x["seconds"] in (60,120)]
                if gains:
                    self.put("R3","; ".join(f"{x['seconds']}s: {bl(x['gained_m'])} vs {len(x['neighbours'])} near starters" for x in gains),
                             "Median upwind gain from overlapping supported neighbour intervals; estimated wind.",ev("start","starts",starts))
                if r.get("first_tack_s") is not None:
                    peers,e=self.groups("start","starts",lambda x:x.get("first_tack_s"),label=lambda v:fmt(v,0)+"s")
                    if peers:
                        self.put("E3",f"First tack after {r['first_tack_s']:.0f}s; {peers}. Cannot tell if forced.",
                                 "GPS time to first tack, not intent; cost not isolated.",e+ev("start","starts",starts))
        first=[(i,r) for i,r in marks if r["control"]==1]
        if first:
            r=first[0][1]; self.put("R4",f"{r['place']} of {r['boats']} at Mark 1.","First mark GPS place; gate starts are staggered.",ev("places","mark_places",first))
        cone=[(i,r) for i,r in own("topcone","approaches") if r.get("radius_m")==300 and r.get("status")=="measured"]
        if cone:
            self.put("R5","; ".join(f"Leg {r['leg']}: {r['seconds']:.0f}s, {r.get('places_gained','?')} places gained" for _,r in cone),
                     "Last 300m to mark (proposed); equal straight-upwind tenth still required.",ev("topcone","approaches",cone))
            self.put("E9","; ".join(f"Leg {r['leg']}: {r['tacks']} tacks left" for _,r in cone),
                     "Tacks after 300m entry; extra relative to peers not decided.",ev("topcone","approaches",cone))
        rounded=[(i,r) for i,r in own("roundings","roundings") if r.get("lost_s") is not None]
        if rounded:
            self.put("R6","; ".join(f"{'/'.join(r['marks'])}: {r['lost_s']:+.0f}s lost" for _,r in rounded),
                     "Estimate against own surrounding ground progress; individual error about 2s.",ev("roundings","roundings",rounded))
        for kind,id in (("beat","R7"),("run","R8")):
            found=[(i,r) for i,r in own("straightline","boat_legs") if r.get("kind")==kind]
            parts=[]
            for _,r in found:
                for side in ("port","starboard"):
                    if (x:=r.get(side)):
                        parts.append(f"L{r['leg']} {side}: {x['speed_mps']*KNOT:.1f}kn, {x['angle_deg']:.0f}°, progress {x['progress_mps']*KNOT:.1f}kn")
            if parts:
                self.put(id,"; ".join(parts),"Clear sailing only, ground speed and progress along estimated wind, not measured TWA.",ev("straightline","boat_legs",found))
        turns=own("turncost","turns")
        if turns:
            parts=[]
            for kind in ("tack","gybe"):
                subset=[r for _,r in turns if r.get("kind")==kind]
                valid=[r["lost_m"] for r in subset if r.get("lost_m") is not None]
                if subset: parts.append(f"{len(subset)} {kind}s"+(f", typical loss {median(valid)/BL:.1f} BL ({len(valid)} measured)" if valid else ", loss unavailable"))
            if parts: self.put("R9","; ".join(parts),"Entry through recovery, missed ground progress relative to own surrounding sailing.",ev("turncost","turns",turns))
        lay=[(i,r) for i,r in own("laylines","boat_legs") if r.get("judged",0)>0]
        if lay:
            self.put("E8",f"{sum(r['overstood'] for _,r in lay)} clear overstands; {sum(r['overstood_s'] for _,r in lay):.0f}s, {sum(r['extra_m'] for _,r in lay)/BL:.1f} extra BL.",
                     "Estimated laylines; shorter ones excluded by existing config, threshold proposed.",ev("laylines","boat_legs",lay))
        # Header findings must also be backed by measured station context.
        backed={r["leg"] for r in self.data.get("windcheck",{}).get("legs",[]) if r.get("verdict")=="backed"}
        tack=[(i,r) for i,r in own("tacks","boat_legs") if r["leg"] in backed]
        if tack:
            seconds=sum(t["state_seconds"].get("header",0) for _,r in tack for t in r["tacks"])
            self.put("E4",f"About {seconds:.0f}s on estimated headers on backed legs.",
                     "Fleet course shifts backed by off-course station direction; remaining legs unknown.",
                     ev("tacks","boat_legs",tack)+[ref("windcheck","legs",i) for i,r in rows(self.data["windcheck"],"legs") if r["leg"] in backed])
        for source,id,kind,count_key in (("straightline","E5","beat","turns"),("gybes","E13",None,"gybe_count")):
            mine=[(i,r) for i,r in own(source,"boat_legs") if (kind is None or r.get("kind")==kind) and r.get(count_key) is not None]
            parts=[]; evidence=[]
            for i,r in mine:
                txt,e=self.groups(source,"boat_legs",lambda x:x.get(count_key),lambda x:x.get("leg")==r["leg"],lambda n:fmt(n,1))
                if txt: parts.append(f"L{r['leg']}: ours {r[count_key]}; {txt}"); evidence+=e+[ref(source,"boat_legs",i)]
            if parts: self.put(id,"; ".join(parts),"GPS maneuver counts; whether extra maneuvers were worth it remains unknown.",evidence)
        # L2/L7 compare recorded offsets, not inferred intent or wind benefit.
        for source in ("courseside","gybes"):
            for i,r in own(source,"boat_legs"):
                if not r.get("supported"): continue
                leg=r["leg"]
                txt,e=self.groups(source,"boat_legs",lambda x:x.get("mean_offset_m") if x.get("supported") else None,
                                  lambda x:x.get("leg")==leg,lambda x:f"{abs(x):.0f}m {'right' if x>0 else 'left' if x<0 else 'centre'}")
                if txt:
                    row=self.result["L2"]; prior=row["answer"] if row["evidence"] else ""
                    self.put("L2",(prior+f" L{leg}: {txt}.").strip(),
                             "Ground course offset looking toward next mark; full track overlay pending.",row["evidence"]+e+[ref(source,"boat_legs",i)])
        for group in GROUPS:
            members={m.get("tracker_sail") for m in c.get(group,[]) if m.get("tracker_sail")!=sub}
            beats=sorted({r["leg"] for r in self.data.get("courseside",{}).get("boat_legs",[])})
            if len(beats)>=2:
                by={}
                for i,r in rows(self.data.get("courseside",{}),"boat_legs"):
                    if r.get("sail") in members and r.get("supported") and r.get("mean_offset_m") is not None:
                        by.setdefault(r["sail"],{})[r["leg"]]=(i,r)
                both=[(v[beats[0]],v[beats[1]]) for v in by.values() if beats[0] in v and beats[1] in v]
                if both:
                    same=sum(a[1]["mean_offset_m"]*b[1]["mean_offset_m"]>0 for a,b in both)
                    row=self.result["L7"]; prior=row["answer"] if row["evidence"] else ""
                    self.put("L7",(prior+f" {group}: {same}/{len(both)} leaders had the same signed offset on first and second beats.").strip(),
                             "Same tracked boats, mean course offset, centre not counted as either side.",row["evidence"]+[ref("courseside","boat_legs",x[0]) for ab in both for x in ab])
        for i,r in own("places","boat_legs"):
            if not r.get("ladder_us"): continue
            a=r["ladder_us"]
            for group in GROUPS:
                members={m.get("tracker_sail") for m in c.get(group,[]) if m.get("tracker_sail")!=sub}
                peers=[(j,p) for j,p in rows(self.data["places"],"boat_legs") if p.get("leg")==r["leg"]
                       and p.get("sail") in members and p.get("ladder_us") and len(p["ladder_us"])==len(a)]
                if not peers: continue
                losses=[((a[k+1]-a[k])-median(p["ladder_us"][k+1]-p["ladder_us"][k] for _,p in peers))/1e6 for k in range(len(a)-1)]
                k=max(range(len(losses)),key=losses.__getitem__)
                row=self.result["L3"]; prior=row["answer"] if row["evidence"] else ""
                self.put("L3",(prior+f" L{r['leg']} {group}: tenth {k+1}, {losses[k]:+.0f}s relative ({len(peers)} peers).").strip(),
                         "Same progress ladder, supported crossing intervals. Positive = we took longer; time not distance or cause.",
                         row["evidence"]+[ref("places","boat_legs",i)]+[ref("places","boat_legs",j) for j,_ in peers])
        for leg in sorted({r["leg"] for _,r in cone}):
            for group in GROUPS:
                members={m.get("tracker_sail") for m in c.get(group,[]) if m.get("tracker_sail")!=sub}
                peers=[(i,r) for i,r in rows(self.data.get("topcone",{}),"approaches") if r.get("sail") in members
                       and r.get("leg")==leg and r.get("radius_m")==300 and r.get("status")=="measured"]
                if not peers: continue
                side={k:sum(r.get("side")==k for _,r in peers) for k in ("left","right")}
                row=self.result["L4"]; prior=row["answer"] if row["evidence"] else ""
                self.put("L4",(prior+f" L{leg} {group}: {side['left']} left/{side['right']} right, median {median(r['tacks'] for _,r in peers):.0f} tacks left, {median(r['seconds'] for _,r in peers):.0f}s.").strip(),
                         "Supported 300m approaches; proposed distance. Unknown side stays unknown.",row["evidence"]+ev("topcone","approaches",peers))
        for source,kind,key in (("straightline","tacks","turns"),("gybes","gybes","gybe_count")):
            for leg in sorted({r["leg"] for _,r in own(source,"boat_legs")}):
                desc,e=self.groups(source,"boat_legs",lambda x:x.get(key),lambda x:x.get("leg")==leg and (source!="straightline" or x.get("kind")=="beat"),lambda x:f"{x:.1f} {kind}")
                if desc:
                    row=self.result["L5"]; prior=row["answer"] if row["evidence"] else ""
                    self.put("L5",(prior+f" L{leg}: {desc}.").strip(),"Median counts per leader on each leg, same cohort membership.",row["evidence"]+e)
        for group in GROUPS:
            members={m.get("tracker_sail") for m in c.get(group,[]) if m.get("tracker_sail")!=sub}
            gates=rows(self.data.get("gatechoice",{}),"boat_legs")
            for leg in sorted({r["leg"] for _,r in gates}):
                picked=[(i,r) for i,r in gates if r.get("leg")==leg and r.get("sail") in members and r.get("side") in ("left","right")]
                if picked:
                    left=sum(r["side"]=="left" for _,r in picked)
                    row=self.result["L6"];prior=row["answer"] if row["evidence"] else ""
                    self.put("L6",(prior+f" L{leg} {group}: {left} left, {len(picked)-left} right (looking downwind).").strip(),
                             "Observed downwind gate mark choices, not start timing.",row["evidence"]+ev("gatechoice","boat_legs",picked))
        # E10 and E12 observations without unsupported causal decisions.
        wide=[(i,r) for i,r in own("roundings","roundings") if r.get("width_in_m") is not None and r.get("speed_out_mps") is not None]
        for i,r in wide:
            txt,e=self.groups("roundings","roundings",lambda x:x.get("width_in_m"),lambda x:x.get("controls")==r["controls"],lambda x:f"{x/BL:.1f} BL wide")
            if txt:
                row=self.result["E10"]; prior=row["answer"] if row["evidence"] else ""
                self.put("E10",(prior+f" {'/'.join(r['marks'])}: ours {r['width_in_m']/BL:.1f} BL, out {r['speed_out_mps']*KNOT:.1f}kn; {txt}.").strip(),
                         "GPS rounding width and exit speed, estimated; no approved wide/slow threshold.",row["evidence"]+e+[ref("roundings","roundings",i)])
        for kind,id in (("beat","E7"),("run","E12")):
            for i,r in own("straightline","comparisons"):
                if r.get("kind")!=kind: continue
                parts=[]
                for side in ("port","starboard"):
                    b=r.get(side,{})
                    if b.get("angle_deg") is not None and b.get("progress_mps") is not None:
                        parts.append(f"{side} {b['angle_deg']:+.1f}° and {b['progress_mps']*KNOT:+.2f}kn progress")
                if parts:
                    row=self.result[id]; prior=row["answer"] if row["evidence"] else ""
                    self.put(id,(prior+f" {r['cohort']}: "+", ".join(parts)+".").strip(),
                             "Same minute, side and leg; angle is estimated wind-relative, progress over ground. Does not prove better angle.",
                             row["evidence"]+[ref("straightline","comparisons",i)])
        self.missing("E16","Overlapping candidate losses cannot yet be ranked without double counting.")
        self.missing("E17","Fixed advice list requires owner approval.")
        condition=self.data.get("conditions",{})
        if condition.get("begin") and condition.get("end"):
            a,b=(condition[x]["row"] for x in ("begin","end"))
            self.put("C1",f"{condition['station']}: {a['speed_kn']:.1f}kn near start, {b['speed_kn']:.1f}kn near finish ({b['speed_kn']-a['speed_kn']:+.1f}kn).",
                     "Measured off-course station reports, not measured on the race area.",
                     [dict(artifact="conditions.json",pointer="/begin"),dict(artifact="conditions.json",pointer="/end")])
            check=self.data.get("windcheck",{}).get("legs",[])
            disagree=[r for r in check if r.get("verdict")=="not_backed"]
            if not disagree:
                self.put("C2",f"{condition['station']}: {a['direction_from_deg']:.0f}° near start, {b['direction_from_deg']:.0f}° near finish.",
                         "Measured station direction only; fleet shift evidence is separate.",
                         [dict(artifact="conditions.json",pointer="/begin"),dict(artifact="conditions.json",pointer="/end")])
            else:
                self.missing("C2","Station observations and the fleet's shift estimate disagree; cannot establish course shift.")
        self.missing("C3","No measured wind field across the race course.")
        self.missing("E2","Relative gains exist, but supported ahead/behind-at-120s evidence is not yet available.")
        self.missing("H1","Requires an across-race comparison with inverted races excluded.")
        for id in ("H2","H3","H4","H5"): self.missing(id,"Requires supported across-race comparison and inverted-race filtering.")
        for id in ("P1","P2","P3","P4"): self.missing(id,"Empirical target card requires wind-speed alignment, independent holdout and PDF parity evaluation.")
        target=self.data.get("targets",{})
        if target.get("schema_version")=="empirical-targets-1":
            for group in GROUPS:
                bands=target.get("groups",{}).get(group,{}).get("bands",[])
                for i,b in enumerate(bands):
                    evidence=dict(artifact="targets.json",pointer=f"/groups/{group}/bands/{i}")
                    for q in ("P1","P2","P4"):
                        row=self.result[q]
                        if q=="P1":
                            if not b["reference"]: continue
                            pt=b["reference"]
                            sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: {pt['angle_deg']}° / {pt['speed_kn']:.1f}kn / VMG {pt['vmg_kn']:.1f}kn (observed leader angle)."
                        elif q=="P2":
                            if not b["reference"]: continue
                            sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: "+", ".join(f"{t['delta_deg']:+}°: "+(f"{t['point']['speed_kn']:.1f}kn / VMG {t['point']['vmg_kn']:.1f}" if t['point'] else "unsupported") for t in b['tradeoffs'])+"."
                        else:
                            sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: {b['boats']} boats, {b['boat_races']} boat-races, {b['blocks']} blocks; "+(f"holdout MAE {b['holdout_mae_kn']:.2f}kn" if b['holdout_mae_kn'] is not None else "no independent holdout")+"."
                        prior=row["answer"] if row["evidence"] else ""
                        self.put(q,(prior+" "+sentence).strip(),"Provisional ground polar; angle estimated, named off-course wind-speed station; no validated optimum. Full block and station provenance in target artifact.",row["evidence"]+[evidence])
                comparisons=target.get("groups",{}).get(group,{}).get("comparisons",[])
                for kind in ("beat","run"):
                    for side in ("port","starboard"):
                        selected=[(i,x) for i,x in enumerate(comparisons) if x["sample"]["kind"]==kind and x["sample"]["side"]==side]
                        if not selected: continue
                        sec=sum(x["sample"]["seconds"] for _,x in selected)
                        delta=sum(x["vmg_delta_kn"]*x["sample"]["seconds"] for _,x in selected)/sec
                        speed=sum(x["speed_delta_kn"]*x["sample"]["seconds"] for _,x in selected)/sec
                        row=self.result["P3"]
                        prior=row["answer"] if row["evidence"] else ""
                        self.put("P3",(prior+f" {group} {kind} {side}: speed {speed:+.2f}kn, VMG {delta:+.2f}kn across {len(selected)} matched blocks.").strip(),
                                 "Own clear blocks compared at the same supported estimated angle and station band; subject excluded from fit. Contemporaneous leg matching is not implemented; not a causal time loss.",
                                 row["evidence"]+[dict(artifact="targets.json",pointer=f"/groups/{group}/comparisons/{i}") for i,_ in selected])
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
