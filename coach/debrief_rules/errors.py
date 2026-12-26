"""S4 E: where were our mistakes?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
    starts=own("start","starts")
    if starts:
        i,r=starts[0]
        if r.get("after_opening_s") is not None:
            text=f"{r['after_opening_s']:.0f}s after opening, {r['order']}/{r['boats_started']} through"
            if r.get("crossing_share") is not None: text+=f", {r['crossing_share']:.0%} of settled speed"
            peers,e=self.groups("start","starts",lambda x:x.get("after_opening_s"),label=lambda v:fmt(v,0)+"s after opening")
            if peers and r.get("crossing_share") is not None:
                self.put("E1",text+"; "+peers,"Observed timing and speed; late does not itself mean wrong.",e+ev("start","starts",starts))
            if r.get("first_tack_s") is not None:
                peers,e=self.groups("start","starts",lambda x:x.get("first_tack_s"),label=lambda v:fmt(v,0)+"s")
                if peers:
                    self.put("E3",f"First tack after {r['first_tack_s']:.0f}s; {peers}. Cannot tell if forced.",
                             "GPS time to first tack, not intent; cost not isolated.",e+ev("start","starts",starts))
    cone=[(i,r) for i,r in own("topcone","approaches") if r.get("radius_m")==300 and r.get("status")=="measured"]
    if cone:
        self.put("E9","; ".join(f"Leg {r['leg']}: {r['tacks']} tacks left" for _,r in cone),
                 "Tacks after 300m entry; extra relative to peers not decided.",ev("topcone","approaches",cone))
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
    self.missing("E2","Relative gains exist, but supported ahead/behind-at-120s evidence is not yet available.")
