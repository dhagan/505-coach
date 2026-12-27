"""S1 R: how did we do?

Every row compares us with the race and overall leader groups separately, one median per
boat first, and never counts us among the leaders.
"""
import json
from math import hypot
from pathlib import Path
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, ref, rows
from ..lengths import BASIS, lengths

CONFIG = json.loads((Path(__file__).resolve().parents[2]/"config/result-defaults.json").read_text())
START_REASONS = {
    "pathfinder_candidate_excluded": "our track looks like the pathfinder's, so it has no gate crossing to time",
    "no_supported_candidate": "GPS shows no clear crossing behind the gate boat",
    "ambiguous_multiple": "GPS shows more than one possible gate crossing",
}


def nth(n):
    return f"{n}{'th' if n%100 in (11,12,13) else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"


def clock(seconds):
    s=round(abs(seconds))
    return f"{s//60}:{s%60:02d}" if s>=60 else f"{s}s"


def apart(self, leg, seconds):
    """A time gap in lengths at our own rate on the leg, else as time."""
    n=lengths(self.data.get("places"),self.subject,leg,abs(seconds))
    return clock(seconds) if n is None else f"{n:.0f} BL"


def slower(deltas):
    """Each group's gap in lengths, ours minus theirs: plus is what we lost."""
    return ", ".join(f"{'level with' if not round(abs(n)) else f'{abs(n):.0f} BL lost to' if n>0 else f'{abs(n):.0f} BL gained on'} {g} leaders"
                     for g,n in deltas.items())


def number(x):
    return f"{x:.1f}".removesuffix(".0")


def signed(x, digits=0):
    """A rounded signed number, never -0."""
    x=round(x,digits)
    return f"{x:+.{digits}f}" if x else "0"


def sentence(parts):
    return " ".join(p[0].upper()+p[1:]+"." for p in parts if p)


class Leaders:
    """The two leader groups without us."""
    def __init__(self, report):
        self.data, members = report.data, report.data.get("cohorts",{})
        self.name={g:f"{g} top {len(members.get(g,[]))}" for g in GROUPS}
        others=report.cohorts()
        self.size={g:len(others[g]) for g in GROUPS}
        self.sails={g:{m["tracker_sail"] for m in others[g] if m.get("tracker_sail")} for g in GROUPS}

    def middle(self, source, key, value, match):
        """{group: (median of boat medians or None, boats with data, evidence)}"""
        table=self.data.get(source,{})
        least=table.get("config",{}).get("minimum_group",3)
        out={}
        for g in GROUPS:
            each={}; found=[]
            for i,r in rows(table,key):
                if r.get("sail") in self.sails[g] and match(r) and (v:=value(r)) is not None:
                    each.setdefault(r["sail"],[]).append(v); found.append(ref(source,key,i))
            out[g]=(median(median(v) for v in each.values()) if len(each)>=least else None, len(each), found)
        return out

    def had(self, found):
        return ", ".join(f"{self.name[g]} {found[g][1]} of {self.size[g]}" for g in GROUPS)


def put(self, id, answer, how, evidence, sure=None):
    """A boat in both leader groups is evidence once."""
    self.put(id,answer,how,list({(e["artifact"],e["pointer"]):e for e in evidence}.values()), sure)


def refs(found):
    return [e for g in GROUPS for e in found[g][2]]


def versus(ours, found, smaller="ahead of", larger="behind"):
    """Which side of each group's middle we are on; None when neither group has enough boats."""
    side={g:(ours>found[g][0])-(ours<found[g][0]) for g in GROUPS if found[g][0] is not None}
    if not side: return None
    if len(side)==2 and len(set(side.values()))==1:
        return {-1:f"{smaller} both leader groups",0:"level with both leader groups",1:f"{larger} both leader groups"}[side["race"]]
    words=[{-1:smaller,0:"level with",1:larger}[s]+f" {g} leaders" for g,s in side.items()]
    return ", ".join(words)+("; the groups disagree" if len(side)==2 else "")


def again(places):
    """Say which passage it is when a mark is rounded twice."""
    seen, out = {}, {}
    for c in places.get("controls",[]):
        seen[c["name"]]=seen.get(c["name"],0)+1
        out[c["control"]]=" again" if seen[c["name"]]>1 else ""
    return out


def event_reason(self, control):
    """Why GPS has no time for us at this mark, from the event graph."""
    for i,n in rows(self.data.get("legs",{}),"nodes"):
        if n.get("type")=="boundary_event" and n.get("control")==control and n["id"].split("/event/")[0].endswith("/"+self.subject.replace(" ","-")):
            why=("the time there is cut off from the rest of our track" if n.get("status")=="isolated"
                 else "more than one possible time" if "ambiguous" in str(n.get("status")) else n.get("reason") or "no clear GPS time")
            return why,[ref("legs","nodes",i)]
    return "no clear GPS time",[]


def answer(self):
    lead=Leaders(self)
    result(self)
    start(self)
    first_beat(self,lead)
    cone(self,lead)
    roundings(self,lead)
    sailing(self,"R7","beat","upwind",lead)
    sailing(self,"R8","run","downwind",lead)
    turns(self,lead)


def result(self):
    p=self.data.get("places",{}); allm=rows(p,"mark_places")
    controls=p.get("controls",[]); suffix=again(p)
    results=rows(self.data.get("cohorts",{}),"results")
    own=next(((i,m) for i,m in results if m.get("tracker_sail")==self.subject),None)
    mine={r["control"]:(i,r) for i,r in allm if r["sail"]==self.subject}
    last=controls[-1]["control"] if controls else max(mine,default=None)
    if not mine and not (own and (own[1].get("race_rank") or own[1].get("scoring_code"))):
        return self.missing("R1","No published result and no GPS time for us at any mark.")
    evidence=[]; how=[]; official=own[1] if own else {}
    if own: evidence.append(ref("cohorts","results",own[0]))
    finish=mine.get(last)
    published=official.get("race_rank")
    # A scoring code replaces a place, so never present the scored rank as one.
    key="race_rank" if published is not None else "gps_finish"
    code=official.get("scoring_code")
    rank=published if published is not None else official.get("gps_finish")
    if code:
        head=f"Published {code}"+(f", scored {nth(published)}" if published is not None else "")
    elif rank is not None or finish:
        tied=False
        if rank is not None: tied=sum(m.get(key)==rank for _,m in results)>1
        else:
            rank=finish[1]["place"]
            tied=sum(r["control"]==last and r["place"]==rank for _,r in allm)>1
        head=("tied " if tied else "")+nth(rank)+(" (published)" if published is not None else " by GPS, no published place")
    else: head="no finish place"
    if published is not None: how.append("Published place; times are GPS, not official")
    else: how.append("No published place for us, so places and times are GPS, not official")
    if finish and published is not None and not code and finish[1]["place"]!=published:
        how.append(f"GPS has us {nth(finish[1]['place'])} of {finish[1]['boats']} across the line")
    if finish:
        at={r["sail"]:(i,r) for i,r in allm if r["control"]==last}
        # The winner comes from the same source as our place.
        winners=[(i,m) for i,m in results if m.get(key)==1]
        timed=sorted((at[m["tracker_sail"]][1]["utc_us"],i,m["tracker_sail"]) for i,m in winners if m.get("tracker_sail") in at)
        if winners and not timed: head+=", the winner has no GPS finish time"
        elif not winners and published is not None: head+=", the published winner is not known"
        else:
            if timed: _,i,sail=timed[0]; evidence.append(ref("cohorts","results",i))
            else: sail=min(at,key=lambda s:(at[s][1]["utc_us"],s))
            gap=(finish[1]["utc_us"]-at[sail][1]["utc_us"])/1e6
            if sail==self.subject: head+=", first home"
            else:
                far=apart(self,last,gap)
                head+=f", {far} {'behind' if gap>=0 else 'ahead of'} the winner"+(f" ({clock(gap)})" if far.endswith("BL") else "")
                how.append(f"Winner {sail}")
            evidence.append(ref("places","mark_places",at[sail][0]))
        evidence.append(ref("places","mark_places",finish[0]))
    elif last is not None:
        why,e=event_reason(self,last); evidence+=e
        head+=", no GPS finish time for us"; how.append(f"Finish: {why}")
    # A boat that cut the course short can be first at a mark, so gaps are to boats with a finish place.
    placed={m["tracker_sail"] for _,m in results if m.get(key) is not None and not m.get("scoring_code") and m.get("tracker_sail")}
    marks=[]; cut=[]
    for c in controls or [dict(control=k,name=f"Mark {k}") for k in sorted(mine)]:
        k=c["control"]
        if k==last: continue
        name=c["name"]+suffix.get(k,"")
        if k not in mine:
            why,e=event_reason(self,k); evidence+=e
            marks.append(f"{name} no GPS time"); how.append(f"{name}: {why}"); continue
        i,r=mine[k]
        here=[(j,x) for j,x in allm if x["control"]==k]
        j,first=min(here,key=lambda z:(z[1]["utc_us"],z[1]["sail"]))
        full=[z for z in here if z[1]["sail"] in placed|{self.subject}] if placed else here
        if first["sail"] not in {x["sail"] for _,x in full}:
            cut.append(f"{first['sail']} was first at {name} but has no finish place, so it is not used")
            j,first=min(full,key=lambda z:(z[1]["utc_us"],z[1]["sail"]))
        tied=sum(x["place"]==r["place"] for _,x in here)>1
        gap=(r["utc_us"]-first["utc_us"])/1e6
        marks.append(f"{name} {'tied ' if tied else ''}{nth(r['place'])}"+(f" +{far} ({clock(gap)})" if gap and (far:=apart(self,k,gap)).endswith("BL") else f" +{clock(gap)}" if gap else ""))
        evidence+=[ref("places","mark_places",i)]+([ref("places","mark_places",j)] if j!=i else [])
    how.append(BASIS.rstrip("."))
    if marks: how+=["Mark gaps are the running total behind the first boat there, not what the rounding cost"+(" with a finish place" if placed else "")]+cut
    put(self,"R1",sentence([head,"Behind the first boat when we got there: "+", ".join(marks) if marks else ""]),sentence(how),evidence,
        dict(clear=published is not None and not code and finish is not None, direct=True, whole=all(c["control"] in mine for c in controls)))


def start(self):
    starts=self.own("start","starts")
    if not starts:
        for id in ("R2","R3"): self.missing(id,"No start track for us.")
        return
    i,r=starts[0]; evidence=[ref("start","starts",i)]
    if r.get("after_opening_s") is None:
        why=START_REASONS.get(r.get("reason"),r.get("reason") or "no gate crossing time")
        for id in ("R2","R3"): self.missing(id,sentence([why]))
        return
    t=r["after_opening_s"]
    text=f"{abs(t):.0f}s {'after' if t>=0 else 'before'} the gate opened"
    if r.get("order") is not None: text+=f", {nth(r['order'])} of {r['boats_started']} through"
    share=r.get("crossing_share")
    text+=f", at {share:.0%} of our settled speed" if share is not None else ". Crossing speed can't be compared"
    put(self,"R2",sentence([text]),"The likely GPS crossing behind the gate boat, not official. Speed is over the ground"
             +("." if share is not None else "; no settled speed on that tack to compare with."),evidence,dict(clear=r.get("order") is not None,direct=True,whole=share is not None))
    parts=[]; measured=False
    least=self.data["start"].get("config",{}).get("minimum_neighbours",3)
    for wait in (60,120):
        x=next((x for x in r.get("after",[]) if x["seconds"]==wait),None)
        if x is None: parts.append(f"{wait}s: not measured"); continue
        n=len(x["neighbours"])
        if x.get("gained_m") is None:
            parts.append(f"{wait}s: not enough data, {n} boats beside us measured, needs {least}"); continue
        measured=True
        parts.append(f"{wait}s: {bl(x['gained_m']) if round(x['gained_m']/BL,1) else 'level'}"
                     +(f", gained on {x['beaten']} of {n}" if x.get("beaten") is not None else f" on {n} boats"))
    if measured:
        window=self.data["start"].get("config",{}).get("neighbour_window_s")
        put(self,"R3",sentence(parts),"Timed from our own crossing. Middle gain, straight upwind on the estimated wind, on boats that started "
                 +(f"within {window}s of us" if window else "beside us")+". Plus is a gain.",evidence)
    else: self.missing("R3",sentence(parts))


def first_beat(self, lead):
    marks=[(i,r) for i,r in self.own("places","mark_places") if r["control"]==1]
    name=next((c["name"] for c in self.data.get("places",{}).get("controls",[]) if c["control"]==1),"Mark 1")
    if not marks:
        why,_=event_reason(self,1)
        return self.missing("R4",f"No GPS time for us at {name}: {why}.")
    i,r=marks[0]
    at=lead.middle("places","mark_places",lambda x:x["place"],lambda x:x["control"]==1)
    verdict=versus(r["place"],at)
    evidence=[ref("places","mark_places",i)]+refs(at)
    parts=[f"{nth(r['place'])} of {r['boats']} at {name}"+(f", {verdict}" if verdict else "")]
    typical=[f"{g} {number(at[g][0])}" for g in GROUPS if at[g][0] is not None]
    if typical: parts.append("leaders' middle place: "+", ".join(typical))
    how=["Place leads, because boats start at different times",f"Leaders at {name}: {lead.had(at)}"]
    took=lambda x:(x["ladder_us"][-1]-x["ladder_us"][0])/1e6 if x.get("ladder_us") else None
    legs=[(j,x) for j,x in self.own("places","boat_legs") if x["leg"]==1 and took(x) is not None]
    if legs:
        j,x=legs[0]; times=lead.middle("places","boat_legs",took,lambda y:y["leg"]==1)
        others=[f"{g} {clock(times[g][0])}" for g in GROUPS if times[g][0] is not None]
        off={g:lengths(self.data["places"],self.subject,1,took(x)-times[g][0]) for g in GROUPS if times[g][0] is not None}
        if off and None not in off.values():
            parts.append("over the leg, "+slower(off))
            how+=[f"Leg 1 took us {clock(took(x))}, leaders {', '.join(others)}",BASIS.rstrip(".")]
        else: parts.append(f"leg 1 took {clock(took(x))}"+(f" (leaders: {', '.join(others)})" if others else ""))
        how.append(f"Leg time: {lead.had(times)}")
        evidence+=[ref("places","boat_legs",j)]+refs(times)
    else: parts.append("no leg 1 time"); how.append("Leg 1 needs a start time and GPS with no gap")
    put(self,"R4",sentence(parts),sentence(how),evidence)


def cone(self, lead):
    places=self.data.get("places",{})
    upwind={x["leg"] for x in places.get("legs",[]) if x.get("ladder")=="wind"}
    beats=sorted({x["leg"] for x in self.data.get("topcone",{}).get("legs",[])}|{r["leg"] for _,r in self.own("topcone","approaches")})
    last=lambda x:(x["ladder_us"][-1]-x["ladder_us"][-2])/1e6 if x.get("ladder_us") else None
    parts=[]; how=[]; evidence=[]
    for leg in beats:
        ours=next(((i,x) for i,x in self.own("places","boat_legs") if x["leg"]==leg and leg in upwind and last(x) is not None),None)
        near=next(((i,x) for i,x in self.own("topcone","approaches") if x["leg"]==leg and x.get("radius_m")==300),None)
        measured=near and near[1].get("status")=="measured"
        if not ours and not measured:
            parts.append(f"leg {leg}: not enough data")
            how.append(f"Leg {leg}: "+((near[1].get("reason") if near else None) or "no supported approach for us")); continue
        if ours:
            i,x=ours; t=last(x)
            found=lead.middle("places","boat_legs",last,lambda y:y["leg"]==leg)
            evidence+=[ref("places","boat_legs",i)]+refs(found)
            delta={g:round(t)-round(found[g][0]) for g in GROUPS if found[g][0] is not None}
            signs={(d>0)-(d<0) for d in delta.values()}
            verdict=("can't call it" if not delta else "good" if signs=={-1} else "bad" if signs=={1}
                     else "level" if signs=={0} else "mixed")
            info=next(y for y in places["legs"] if y["leg"]==leg)
            pace=(info["length_m"]/(len(x["ladder_us"])-1)/t/BL) if info.get("length_m") and t>0 else None
            text=f"leg {leg}: {verdict}. Last tenth"
            if delta and pace: text+=" "+slower({g:d*pace for g,d in delta.items()})
            else: text+=f" {t:.0f}s"+(" (leaders: "+", ".join(f"{g} {found[g][0]:.0f}s" for g in delta)+")" if delta else "")
            text+=f", {nth(x['step_places'][-1])} of {x['step_boats']}"
            how.append(f"Leg {leg} last tenth: {lead.had(found)}")
        else:
            text=f"leg {leg}: can't call it, last tenth not measured"
            how.append(f"Leg {leg} last tenth needs a time at both ends and GPS with no gap")
        if measured:
            i,x=near; evidence.append(ref("topcone","approaches",i))
            found=lead.middle("topcone","approaches",lambda y:y.get("seconds") if y.get("status")=="measured" else None,
                              lambda y:y["leg"]==leg and y.get("radius_m")==300)
            evidence+=refs(found)
            text+=". Last 300 m"
            won=x.get("places_gained")
            if won is None: text+=f" {x['seconds']:.0f}s"
            else: text+=" "+(f"{'gained' if won>0 else 'lost'} {abs(won)} place{'s' if abs(won)!=1 else ''}" if won else "no places changed")
            how.append(f"Leg {leg} last 300 m: us {x['seconds']:.0f}s, "+", ".join(f"{lead.name[g]} "+(f"{found[g][0]:.0f}s " if found[g][0] is not None else "")
                                                         +f"({found[g][1]} of {lead.size[g]})" for g in GROUPS))
        else:
            text+=". Last 300 m not measured"
            how.append(f"Leg {leg} last 300 m: "+((near[1].get("reason") if near else None) or "no supported approach for us"))
        parts.append(text)
    if evidence:
        put(self,"R5",sentence(parts),sentence(["The last tenth of the beat, straight upwind on the estimated wind, decides good or bad. Lengths are at our own rate through it. "
                 "The 300 m circle is a proposed distance and does not"]+how),evidence)
    else: self.missing("R5",sentence(how) or "No beat with a supported approach to the mark.")


def in_and_out(r):
    """Metres lost before and after the mark; with one mark they add up to lost_m."""
    if None in (r.get("lost_in_s"),r.get("lost_out_s"),r.get("before_mps"),r.get("after_mps")): return None
    return r["lost_in_s"]*r["before_mps"], r["lost_out_s"]*r["after_mps"]


def roundings(self, lead):
    limit=CONFIG["rounding_resolution_s"]; suffix=again(self.data.get("places",{}))
    parts=[]; how=[]; evidence=[]; skipped=[]
    for i,r in self.own("roundings","roundings"):
        name="/".join([r["marks"][0]]+[m.removeprefix("Mark ") for m in r["marks"][1:]])+suffix.get(r["controls"][0],"")
        if r.get("lost_s") is None or r.get("lost_m") is None:
            skipped.append((name,r.get("reason") or "not measured")); continue
        same=lambda x,c=r["controls"]:x["controls"]==c
        seconds=lead.middle("roundings","roundings",lambda x:x.get("lost_s"),same)
        metres=lead.middle("roundings","roundings",lambda x:x.get("lost_m"),same)
        evidence+=[ref("roundings","roundings",i)]+refs(seconds)
        if abs(r["lost_s"])<limit: text=f"{name}: loss too small to measure"
        else:
            text=f"{name}: {'lost' if r['lost_m']>0 else 'gained'} {abs(r['lost_m'])/BL:.0f} BL"
            split=in_and_out(r)
            if split:
                middle=[f"{round((r['lost_m']-sum(split))/BL)} between"] if len(r["controls"])>1 else []
                text+=" ("+", ".join([f"{round(split[0]/BL)} in"]+middle+[f"{round(split[1]/BL)} out"])+")"
        calls={}
        for g in GROUPS:
            if seconds[g][0] is None: continue
            ds,dm=r["lost_s"]-seconds[g][0],r["lost_m"]-metres[g][0]
            # Time and distance can point opposite ways when the loss falls on different sides of the mark.
            calls[g]=0 if abs(ds)<=limit or ds*dm<=0 else 1 if ds>0 else -1
        words={-1:"cleaner than",0:"no clear difference from",1:"slower than"}
        if len(calls)==2 and len(set(calls.values()))==1: text+=", no clear difference" if not calls["race"] else f", {words[calls['race']]} both leader groups"
        elif calls: text+=", "+", ".join(f"{words[s]} {g} leaders" for g,s in calls.items())+("; the groups disagree" if len(calls)==2 else "")
        else: text+=", too few leaders measured to compare"
        if calls: text+=" (theirs: "+", ".join(f"{g} {metres[g][0]/BL:.0f}" for g in calls)+")"
        parts.append(text); how.append(f"Leaders measured at {name}: {lead.had(seconds)}")
    if not parts:
        return self.missing("R6",sentence(f"{n}: {why}" for n,why in skipped) or "No mark rounding found for us.")
    parts.insert(0,"How we rounded against how the leaders rounded the same mark, not a running total")
    if skipped: parts.append("not measured: "+", ".join(n for n,_ in skipped))
    put(self,"R6",sentence(parts),sentence([f"Progress lost against our own sailing just before and after, so every boat loses some. One rounding is good to about {limit}s, "
             "so a difference is only called beyond that, with time and distance agreeing"]+how+[f"{n}: {why}" for n,why in skipped]),evidence)


def unseen_legs(self, kind):
    """Legs of this kind the fleet sailed that we have no supported track for."""
    legs={r["leg"] for _,r in rows(self.data.get("straightline",{}),"boat_legs") if r.get("kind")==kind}
    return sorted(legs-{r["leg"] for _,r in self.own("straightline","boat_legs")})


def sailing(self, id, kind, way, lead):
    found=[(i,r) for i,r in self.own("straightline","boat_legs") if r.get("kind")==kind]
    ours={}
    for side in ("port","starboard"):
        rs=[r[side] for _,r in found if r.get(side) and r[side].get("seconds")]
        total=sum(x["seconds"] for x in rs)
        if total: ours[side]=(total,*(sum(x["seconds"]*x[k] for x in rs)/total for k in ("speed_mps","angle_deg","progress_mps")))
    if not ours:
        return self.missing(id,f"No clear {way} sailing for us with GPS and an estimated wind.")
    evidence=[ref("straightline","boat_legs",i) for i,_ in found]
    matched={}
    for i,r in rows(self.data["straightline"],"comparisons",self.subject):
        if r["kind"]==kind and r["cohort"] in GROUPS and any(r.get(s) and r[s].get("blocks") for s in ours):
            matched[r["cohort"]]=r; evidence.append(ref("straightline","comparisons",i))

    def gain(sides):
        """Metres made on the group in matched minutes, and its error where more than one tack gives one."""
        error=None if any(s.get("progress_error") is None for s in sides) else hypot(*(s["progress_error"]*s["seconds"] for s in sides))
        return sum(s["progress_metres"] for s in sides),error

    def call(g, sides, name):
        m,error=gain(sides)
        if error is None: return f"{name} {signed(m/BL)} BL (rough)"
        if abs(m)<=CONFIG["progress_call_errors"]*error: return f"{name} too close to call"
        return f"{name} {signed(m/BL)} BL"

    parts=[]; how=[f"Clear sailing only. Speed over the ground, angle and progress {way} on the estimated wind"]
    sides={g:{s:r[s] for s in ours if r.get(s) and r[s].get("blocks")} for g,r in matched.items()}
    signs=set()
    if matched:
        words=[call(g,list(sides[g].values()),"against "+lead.name[g]) for g in GROUPS if g in matched]
        parts.append("too close to call against both leader groups" if len(words)==2 and all(w.endswith("too close to call") for w in words) else "; ".join(words))
        for g in matched:
            m,error=gain(list(sides[g].values()))
            if error is not None and abs(m)>CONFIG["progress_call_errors"]*error: signs.add(m>0)
        if len(signs)==2: parts.append("the groups disagree")
    else: parts.append("no leaders on the same tack in the same minutes to compare with")
    for side in ("port","starboard"):
        if side not in ours: parts.append(f"{side}: no clear sailing"); continue
        _,speed,angle,progress=ours[side]
        text=f"{side} {speed*KNOT:.1f} kn at {angle:.0f}°, {progress*KNOT:.1f} kn {way}"
        each=[call(g,[sides[g][side]],g) for g in GROUPS if g in matched and side in sides[g]]
        if len(each)==2 and all(w.endswith("too close to call") for w in each): each=["both too close to call"]
        parts.append(text+(f" ({', '.join(each)})" if each else ""))
    how.append("We timed "+", ".join(f"{ours[s][0]/60:.0f} min {s}" for s in ours))
    if matched:
        how.append("BL is progress made on the leaders in the same minutes on the same tack; too close means within its error (proposed)")
        for g in GROUPS:
            if g not in matched: how.append(f"{lead.name[g]}: no matched minutes"); continue
            boats=set().union(*(s["boats"] for s in sides[g].values()))-{self.subject}
            words=[f"{s} {signed(x['speed_mps']*KNOT,1)} kn, {signed(x['angle_deg'])}°" for s,x in sides[g].items()]
            how.append(f"{lead.name[g]}, {len(boats)} of {lead.size[g]} boats, {sum(x['seconds'] for x in sides[g].values())/60:.0f} min: we were {'; '.join(words)}")
        how.append("Plus degrees is lower" if kind=="beat" else "Plus degrees is deeper")
        if any("(rough)" in p for p in parts): how.append("Rough means one tack only, so its error is not known")
    if kind=="run":
        n=sum(r.get("turns") or 0 for _,r in found); how.append(f"Rests on {n} gybe{'s' if n!=1 else ''}, so read the two sides with care")
    if missing:=unseen_legs(self,kind): how.append("No data for us on leg "+", ".join(map(str,missing)))
    put(self,id,sentence(parts),sentence(how),evidence)


def turns(self, lead):
    turned=self.own("turncost","turns"); parts=[]; how=[]; evidence=[]
    for kind,leg_kind in (("tack","beat"),("gybe","run")):
        digits=1 if kind=="tack" else 0    # one gybe is only good to about 10 m
        mine=[(i,r) for i,r in turned if r.get("kind")==kind]
        legs=[(i,r) for i,r in self.own("straightline","boat_legs") if r.get("kind")==leg_kind]
        if not mine:
            # None is only a count when the legs were seen and hold no turn.
            if legs and all(r.get("turns")==0 for _,r in legs):
                parts.append(f"no {kind}s"); evidence+=[ref("straightline","boat_legs",i) for i,_ in legs]
            else: parts.append(f"{kind}s: not enough data"); how.append(f"No supported {leg_kind} for us to count {kind}s on")
            continue
        costs=[r["lost_m"] for _,r in mine if r.get("status","measured")=="measured" and r.get("lost_m") is not None]
        evidence+=[ref("turncost","turns",i) for i,_ in mine]
        text=f"{len(mine)} {kind}{'s' if len(mine)!=1 else ''}"
        if costs:
            found=lead.middle("turncost","turns",lambda x:x.get("lost_m"),lambda x,k=kind:x.get("kind")==k)
            evidence+=refs(found)
            usual=round(median(costs)/BL,digits)
            text+=f", usually {usual:.{digits}f} BL lost" if usual>0 else ", usually no loss we can measure"
            others=[f"{g} {found[g][0]/BL:.{digits}f}" for g in GROUPS if found[g][0] is not None]
            if others: text+=f" (leaders: {', '.join(others)})"
            how.append(f"{len(costs)} of {len(mine)} {kind}s measured. Leaders: {lead.had(found)}")
        else: text+=", cost not measured"
        reasons=sorted({r["reason"] for _,r in mine if r.get("lost_m") is None and r.get("reason")})
        if reasons: how.append(f"{kind}s left out: "+"; ".join(reasons))
        if missing:=unseen_legs(self,leg_kind): text+=f", leg {', '.join(map(str,missing))} not seen"
        parts.append(text)
    if evidence:
        put(self,"R9",sentence(parts),sentence(["Way in to way out, against our own sailing around each turn. Turns at marks are not counted"]+how),evidence)
    else: self.missing("R9","No supported beat or run for us to count tacks and gybes on.")
