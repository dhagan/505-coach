"""S2 L: what did the leaders do?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
    c=self.data.get("cohorts",{})
    starts=own("start","starts")
    if starts:
        i,r=starts[0]
        if r.get("after_opening_s") is not None:
            peers,e=self.groups("start","starts",lambda x:x.get("after_opening_s"),label=lambda v:fmt(v,0)+"s after opening")
            if peers:
                self.put("L1",peers+"; ours "+fmt(r["after_opening_s"],0)+"s","Median per boat; GPS gate estimates.",e+ev("start","starts",starts))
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
    cone=[(i,r) for i,r in own("topcone","approaches") if r.get("radius_m")==300 and r.get("status")=="measured"]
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
