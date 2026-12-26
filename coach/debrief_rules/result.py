"""S1 R: how did we do?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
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
            gains=[x for x in r.get("after",[]) if x.get("gained_m") is not None and x["seconds"] in (60,120)]
            if gains:
                self.put("R3","; ".join(f"{x['seconds']}s: {bl(x['gained_m'])} vs {len(x['neighbours'])} near starters" for x in gains),
                         "Median upwind gain from overlapping supported neighbour intervals; estimated wind.",ev("start","starts",starts))
    first=[(i,r) for i,r in marks if r["control"]==1]
    if first:
        r=first[0][1]; self.put("R4",f"{r['place']} of {r['boats']} at Mark 1.","First mark GPS place; gate starts are staggered.",ev("places","mark_places",first))
    cone=[(i,r) for i,r in own("topcone","approaches") if r.get("radius_m")==300 and r.get("status")=="measured"]
    if cone:
        self.put("R5","; ".join(f"Leg {r['leg']}: {r['seconds']:.0f}s, {r.get('places_gained','?')} places gained" for _,r in cone),
                 "Last 300m to mark (proposed); equal straight-upwind tenth still required.",ev("topcone","approaches",cone))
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
