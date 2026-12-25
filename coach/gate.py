"""Independent Race 1 moving-guard geometry. All crossing times are hypotheses."""
import argparse
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from math import cos, radians, hypot, sqrt, isfinite
from pathlib import Path
from statistics import median

from .storage_benchmark import load_observations, micros

SEC = 1_000_000
DEFAULTS = Path(__file__).resolve().parents[1] / "config" / "gate-defaults.json"
RULE_SOURCE = "https://int505.org/about-the-505/resources-for-organisers/standard-sailing-instructions/"
NOTICE_SOURCE = "https://sailevent.net/noticeboard/1bb"


def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def sub(a,b): return a[0]-b[0],a[1]-b[1]
def add(a,b): return a[0]+b[0],a[1]+b[1]
def mul(a,q): return a[0]*q,a[1]*q
def norm(a): return hypot(*a)
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def lerp(a,b,q): return add(a,mul(sub(b,a),q))
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_config(path=None):
    p=Path(path) if path else DEFAULTS
    raw=p.read_bytes()
    cfg=json.loads(raw)
    base=json.loads(DEFAULTS.read_text())
    if set(cfg)!=set(base) or cfg["schema_version"]!="gate-config-1":
        raise ValueError("invalid gate configuration schema")
    names={"guard_track_name","first_mark_name","committee_track_name","limit_track_name"}
    for key,val in cfg.items():
        if key in names:
            if not isinstance(val,str) or not val.strip(): raise ValueError("invalid mark name")
        elif key=="primary_opening_mode":
            if val not in ("tracked_limit_passage","viewer_offset"):raise ValueError("invalid opening mode")
        elif key not in ("opening_sensitivity_offsets_s","schema_version"):
            if type(val) not in (int,float) or not isfinite(val):
                raise ValueError("invalid numeric setting")
            if key not in ("analysis_opening_offset_s","passage_search_start_s") and val<=0:
                raise ValueError("thresholds must be positive")
    offsets=cfg["opening_sensitivity_offsets_s"]
    if not isinstance(offsets,list) or not offsets or any(type(x) not in (int,float) or not isfinite(x) for x in offsets):
        raise ValueError("invalid sensitivity offsets")
    if len(set(offsets))!=len(offsets) or cfg["analysis_opening_offset_s"] not in offsets:
        raise ValueError("sensitivity offsets must be unique and include primary offset")
    if not all(0<cfg[k]<=1 for k in ("guard_match_min_fraction","guard_match_min_coverage")):
        raise ValueError("fraction out of range")
    if cfg["guard_track_name"]==cfg["limit_track_name"]:raise ValueError("guard and limit tracks must be distinct")
    if cfg["passage_search_start_s"]>=cfg["passage_search_end_s"]:raise ValueError("invalid passage window")
    if type(cfg["guard_match_sample_s"]) is not int or type(cfg["guard_match_window_s"]) is not int:
        raise ValueError("match windows require integer seconds")
    return cfg,hashlib.sha256(raw).hexdigest()


def prior_race_nomination(race_number,finishers, *, already_used=(),unavailable=(),rank=10,official_nominee=None):
    """Class-standard nomination candidate only; first-race appointment is external."""
    if type(race_number) is not int or race_number<1 or type(rank) is not int or rank<1:
        raise ValueError("invalid race number or nomination rank")
    if race_number==1:
        return {"status":"provided_nomination" if official_nominee else "appointment_unknown",
                "candidate":official_nominee,"basis":"first race committee appointment (class template)"}
    if official_nominee:
        return {"status":"provided_nomination","candidate":official_nominee,"basis":"supplied committee nomination"}
    excluded=set(already_used)|set(unavailable)
    ordered=sorted((x for x in finishers if type(x["rank"]) is int and x["rank"]>=rank),key=lambda x:x["rank"])
    if len({x["rank"] for x in ordered})!=len(ordered): raise ValueError("ambiguous finish rank")
    candidate=next((x["sail"] for x in ordered if x["sail"] not in excluded),None)
    return {"status":"class_rule_candidate" if candidate else "unavailable","candidate":candidate,
            "basis":"class template; event sailing instructions and eligibility must be checked"}


def nomination_for(race_name):
    number=race_name.split()[-1]
    if not number.isdecimal() or int(number)<1:
        return {"status":"appointment_unknown","candidate":None,"basis":"race name has no number"}
    return prior_race_nomination(int(number),[])


class PathTrack:
    """Projected, ordered observations and source-backed interpolation edges.

    Times are integer UTC microseconds. Floating time used only within analytic segments.
    """
    def __init__(self, rows, support, source_id):
        self.rows=rows
        self.times=[r[0] for r in rows]
        if any(b<=a for a,b in zip(self.times,self.times[1:])):
            raise ValueError("path times not strictly increasing")
        if len(support)!=max(0,len(rows)-1): raise ValueError("support length mismatch")
        self.support=support
        self.source_id=source_id

    def at(self,t):
        i=bisect_left(self.times,t)
        if i<len(self.rows) and self.times[i]==t:
            r=self.rows[i]
            return (r[1], [r[2]]) if r[3] else None
        if i==0 or i==len(self.rows) or not self.support[i-1]: return None
        a,b=self.rows[i-1:i+1]
        if not a[3] or not b[3]: return None
        return lerp(a[1],b[1],(t-a[0])/(b[0]-a[0])),[a[2],b[2]]

    def covers(self,a,b):
        if b<=a: return False
        m=(a+b)/2
        i=bisect_left(self.times,m)
        return (0<i<len(self.rows) and self.support[i-1] and
                self.times[i-1]<=a and b<=self.times[i] and
                self.rows[i-1][3] and self.rows[i][3])

    def knots(self,a,b):
        return [x for x in self.times[bisect_left(self.times,a):bisect_left(self.times,b)] if a<x<b]


def partition(paths,a,b):
    return sorted({a,b,*(t for p in paths for t in p.knots(a,b))})


def build_paths(obs,course,cfg):
    marks={}
    for m in course["marks"]:
        name=m["name"]
        if name in marks and marks[name]!=m: raise ValueError("ambiguous duplicate named mark")
        marks[name]=m
    guard=marks[cfg["guard_track_name"]]
    if not guard["samples"]:raise ValueError("guard track lacks observations in signal window")
    origin=guard["samples"][0][1:3]
    scale=111195*cos(radians(origin[0]))
    def project(lat,lon):
        return ((lon-origin[1]+540)%360-180)*scale,(lat-origin[0])*111195
    mark_paths={}
    for name,m in marks.items():
        rows=[(u,project(la,lo),ordinal,True) for u,la,lo,ordinal in m["samples"]]
        mark_paths[name]=PathTrack(rows,[(b[0]-a[0])<=cfg["max_mark_gap_s"]*SEC for a,b in zip(rows,rows[1:])],
                            course["source"]["git_blob_sha1"]+":"+m["item_uuid"])
    fs,es=defaultdict(list),defaultdict(list)
    for f in obs["fixes"]:fs[f["sail"]].append(f)
    for e in obs["edges"]:es[e["sail"]].append(e)
    tracks={}
    for t in obs["tracks"]:
        s=t["sail"]; f=sorted(fs[s],key=lambda r:r["utc_us"]); e=sorted(es[s],key=lambda r:r["start_us"])
        if len(e)!=max(0,len(f)-1): raise ValueError("boat edge length mismatch")
        for a,b,edge in zip(f,f[1:],e):
            if (a["ordinal"],b["ordinal"],a["utc_us"],b["utc_us"])!=(edge["from_ordinal"],edge["to_ordinal"],edge["start_us"],edge["end_us"]):
                raise ValueError("boat edge lineage mismatch")
        rows=[(r["utc_us"],project(r["lat_deg"],r["lon_deg"]),r["ordinal"],r["quality"]=="valid") for r in f]
        tracks[s]=PathTrack(rows,[not r["gap"] and r["seconds"]<=cfg["max_boat_gap_s"] for r in e],t["source_id"])
    return tracks,mark_paths


def limit_passage(guard,limit,signal,cfg):
    """Closest observed guard/limit approach followed by outward movement.

    Analytic minimum of squared separation between two piecewise-linear tracks.
    Does not assert the tracked limit identity or legal crossing of a hull.
    """
    lo=signal+round(cfg["passage_search_start_s"]*SEC)
    hi=signal+round(cfg["passage_search_end_s"]*SEC)
    knots=partition([guard,limit],lo,hi)
    candidates=[];supported=0
    for a,b in zip(knots,knots[1:]):
        if not (guard.covers(a,b) and limit.covers(a,b)):continue
        supported+=b-a
        ga,gb,la,lb=guard.at(a),guard.at(b),limit.at(a),limit.at(b)
        r0,r1=sub(ga[0],la[0]),sub(gb[0],lb[0]);v=sub(r1,r0)
        q=max(0,min(1,-dot(r0,v)/dot(v,v))) if dot(v,v)>0 else 0
        t=round(a+q*(b-a));dist=norm(lerp(r0,r1,q))
        if dist>cfg["passage_max_distance_m"] or t in (lo,hi):continue
        # Do not convert an arbitrary supported sample on an outward leg into
        # a passage: require an actual local distance minimum with both sides.
        neighbors=[]
        for u in (t-250000,t+250000):
            g,l=guard.at(u),limit.at(u)
            if u<lo or u>hi or not g or not l:break
            neighbors.append(norm(sub(g[0],l[0])))
        if len(neighbors)!=2 or any(d<dist-0.001 for d in neighbors):continue
        later=t+round(cfg["passage_departure_window_s"]*SEC)
        future=partition([guard,limit],t,later)
        if not all(guard.covers(x,y) and limit.covers(x,y) for x,y in zip(future,future[1:])):continue
        g2,l2=guard.at(later),limit.at(later)
        if not g2 or not l2:continue
        depart=norm(sub(g2[0],l2[0]))
        if depart-dist<cfg["passage_min_departure_m"]:continue
        candidates.append(dict(utc_us=t,separation_m=dist,departure_distance_m=depart,
                               bracket_us=[a,b],guard_source_id=guard.source_id,
                               limit_source_id=limit.source_id,
                               guard_ordinals=list(dict.fromkeys(ga[1]+gb[1])),
                               limit_ordinals=list(dict.fromkeys(la[1]+lb[1]))))
    if not candidates:
        return {"status":"no_supported_passage","supported_fraction":supported/(hi-lo)}
    best=min(candidates,key=lambda r:(r["separation_m"],r["utc_us"]))
    # Minima in adjacent interpolation brackets are a single passage. Preserve
    # separate near-equal candidates rather than selecting an unrelated approach.
    alternatives=[x for x in candidates if abs(x["utc_us"]-best["utc_us"])>10*SEC and
                  x["separation_m"]<=best["separation_m"]+2]
    if alternatives:
        return {"status":"ambiguous_passage","best":best,"alternative_count":len(alternatives),
                "supported_fraction":supported/(hi-lo)}
    return {"status":"estimated_tracked_limit_passage",**best,"supported_fraction":supported/(hi-lo)}


def course_passage(course,cfg):
    """Run identical mark-only gate-opening regression on any race."""
    signal=micros(datetime.fromisoformat(course["signal_utc"].replace("Z","+00:00")))
    if course.get("tracking_start_utc") and course.get("tracking_end_utc"):
        lo=micros(datetime.fromisoformat(course["tracking_start_utc"].replace("Z","+00:00")))
        hi=micros(datetime.fromisoformat(course["tracking_end_utc"].replace("Z","+00:00")))
        if not lo<=signal<=hi:
            return {"status":"signal_outside_tracking_interval","signal_utc_us":signal}
    try:
        _,marks=build_paths({"tracks":[],"fixes":[],"edges":[]},course,cfg)
        if cfg["limit_track_name"] not in marks:raise ValueError("limit track missing")
        result=limit_passage(marks[cfg["guard_track_name"]],marks[cfg["limit_track_name"]],signal,cfg)
        return {"signal_utc_us":signal,**result}
    except (KeyError,ValueError,IndexError) as exc:
        return {"signal_utc_us":signal,"status":"unavailable","reason":str(exc)}


def guard_matches(tracks,guard,signal,cfg):
    times=[signal+d*SEC for d in range(0,cfg["guard_match_window_s"]+1,cfg["guard_match_sample_s"])]
    result=[]
    for sail,path in tracks.items():
        ds=[]; offsets=[]
        for t in times:
            a,b=guard.at(t),path.at(t)
            if a and b:
                delta=sub(b[0],a[0]); ds.append(norm(delta));offsets.append(delta)
        if not ds: continue
        coverage=len(ds)/len(times)
        fraction=sum(d<=cfg["guard_match_distance_m"] for d in ds)/len(ds)
        result.append({"tracker_sail":sail,"samples":len(ds),"coverage":coverage,
                       "median_separation_m":median(ds),"max_separation_m":max(ds),
                       "fraction_near_guard":fraction,
                       "median_east_offset_m":median(x[0] for x in offsets),
                       "median_north_offset_m":median(x[1] for x in offsets),
                       "qualifies":coverage>=cfg["guard_match_min_coverage"] and fraction>=cfg["guard_match_min_fraction"],
                       "source_id":path.source_id})
    return sorted(result,key=lambda r:(not r["qualifies"],-r["fraction_near_guard"],r["median_separation_m"],r["tracker_sail"]))


def sustained_motion(path,signal,window_s,threshold,after_s, *, fast=False,direction=None):
    """First time with supported future window and net speed below/above threshold."""
    if not path.times:return None
    w=round(window_s*SEC)
    for t in path.times:
        if t<signal+after_s*SEC or t+w>path.times[-1]:continue
        knots=partition([path],t,t+w)
        if not all(path.covers(a,b) for a,b in zip(knots,knots[1:])):continue
        a,b=path.at(t),path.at(t+w);v=mul(sub(b[0],a[0]),1/window_s); speed=norm(v)
        if (speed>threshold if fast else speed<threshold) and (direction is None or dot(v,direction)<0):
            return {"utc_us":t,"window_end_us":t+w,"net_speed_mps":speed,"source_id":path.source_id,
                    "ordinals":list(dict.fromkeys(a[1]+b[1]))}
    return None


def roots(a,b,c):
    if abs(a)<1e-12:
        return [] if abs(b)<1e-12 else [-c/b]
    disc=b*b-4*a*c
    if disc<0:return []
    s=sqrt(max(0,disc))
    # Stable quadratic formula avoids cancellation at nearly linear crossings.
    q=-0.5*(b+(s if b>=0 else -s))
    if q==0:return [-b/(2*a)]
    return sorted({q/a,c/q})


def moving_segment_crossings(pin,gate0,gate1,boat0,boat1,course_axis, min_length,margin):
    """Roots of signed cross product for linearly moving gate and competitor.

    Returns courseward roots on the finite segment, not line-extension crossings.
    A crossing exactly at a segment's end is handled by its incoming segment only.
    """
    g0,g1=sub(gate0,pin),sub(gate1,pin); b0,b1=sub(boat0,pin),sub(boat1,pin)
    gd,bd=sub(g1,g0),sub(b1,b0)
    A=cross(gd,bd); B=cross(gd,b0)+cross(g0,bd); C=cross(g0,b0)
    out=[]
    for q in roots(A,B,C):
        if not 0<q<=1+1e-9:continue
        q=min(1,q); g=lerp(g0,g1,q); b=lerp(b0,b1,q); L=norm(g)
        if L<min_length:continue
        orientation=cross(g,course_axis)
        if abs(orientation)<1e-7:continue
        sign=1 if orientation>0 else -1
        if sign*(2*A*q+B)<=1e-8:continue
        along=dot(b,g)/L
        if not margin<=along<=L-margin:continue
        out.append({"fraction":q,"distance_along_gate_m":along,"gate_length_m":L})
    return out


def crossings(track,guard,pin,axis,start,end,cfg):
    found=[];unsupported=0;total=0
    right=(axis[1],-axis[0])
    limit=pin if isinstance(pin,PathTrack) else None
    paths=[track,guard]+([limit] if limit else [])
    ks=partition(paths,start,end)
    for a,b in zip(ks,ks[1:]):
        total+=b-a
        if not all(p.covers(a,b) for p in paths):
            unsupported+=b-a;continue
        ta,tb=track.at(a),track.at(b);ga,gb=guard.at(a),guard.at(b)
        dt=(b-a)/SEC; v=mul(sub(tb[0],ta[0]),1/dt)
        pa,pb=(limit.at(a),limit.at(b)) if limit else ((pin,[]),(pin,[]))
        for candidate in moving_segment_crossings((0,0),sub(ga[0],pa[0]),sub(gb[0],pb[0]),sub(ta[0],pa[0]),sub(tb[0],pb[0]),axis,
                         cfg["minimum_gate_length_m"],cfg["endpoint_margin_m"]):
            # Course-side crossing plus starboard-side ground-course proxy, not actual tack.
            if dot(v,axis)<=0 or dot(v,right)>=0 or norm(v)<cfg["minimum_crossing_speed_mps"]:continue
            q=candidate.pop("fraction")
            crossing_time=round(a+q*(b-a))
            before,after=crossing_time-50000,crossing_time+50000
            if before<start or after>end:continue
            sides=[]
            for u in (before,after):
                g,p=guard.at(u),track.at(u)
                l=limit.at(u) if limit else (pin,[])
                if not g or not p or not l:break
                gv=sub(g[0],l[0]);orientation=cross(gv,axis)
                if abs(orientation)<1e-7:break
                sides.append(cross(gv,sub(p[0],l[0]))*(1 if orientation>0 else -1))
            if len(sides)!=2 or not sides[0]<0<sides[1]:continue
            found.append(dict(**candidate,utc_us=crossing_time,bracket_us=[a,b],
                              boat_source_id=track.source_id,boat_ordinals=list(dict.fromkeys(ta[1]+tb[1])),
                              guard_source_id=guard.source_id,guard_ordinals=list(dict.fromkeys(ga[1]+gb[1])),
                              limit_source_id=limit.source_id if limit else None,limit_ordinals=list(dict.fromkeys(pa[1]+pb[1])),
                              ground_speed_mps=norm(v),status="estimated_guard_proxy_crossing"))
    return {"candidates":found,"unsupported_seconds":unsupported/SEC,"searched_seconds":total/SEC,
            "status":"candidate" if len(found)==1 else "ambiguous_multiple" if found else "no_supported_candidate"}


def analyze(obs,course,cfg):
    if course["schema_version"]!="race1-course-window-2" or not course["race_name"] or not course["viewer_status"]:
        raise ValueError("expected a named viewer race with a status")
    signal=micros(datetime.fromisoformat(course["signal_utc"].replace("Z","+00:00")))
    # The first leg can go to a mark other than the configured one.
    first_name=course.get("first_mark_name",cfg["first_mark_name"])
    needed={cfg["guard_track_name"],cfg["limit_track_name"],cfg["committee_track_name"],first_name}
    absent=needed-{m["name"] for m in course["marks"]}
    if absent:raise ValueError("course file has no track named "+", ".join(sorted(absent)))
    boats,marks=build_paths(obs,course,cfg)
    guard=marks[cfg["guard_track_name"]]; first=marks[first_name]
    committee=marks[cfg["committee_track_name"]];limit=marks[cfg["limit_track_name"]]
    passage=limit_passage(guard,limit,signal,cfg)
    g0,f0=guard.at(signal),first.at(signal)
    if not g0 or not f0:raise ValueError("no supported launch/mark position at viewer signal")
    delta=sub(f0[0],g0[0])
    if norm(delta)==0:raise ValueError("coincident guard and first mark")
    axis=mul(delta,1/norm(delta))
    direction=guard.at(signal+60*SEC)
    if not direction:raise ValueError("no supported guard trajectory")
    direction=sub(direction[0],g0[0])
    matches=guard_matches(boats,guard,signal,cfg)
    qualifying=[m for m in matches if m["qualifies"]]
    slow=sustained_motion(guard,signal,cfg["slow_window_s"],cfg["slow_speed_mps"],cfg["slow_search_after_s"])
    ret=sustained_motion(guard,signal,cfg["return_window_s"],cfg["return_speed_mps"],
                         (slow["utc_us"]-signal)/SEC if slow else 60,fast=True,direction=direction)
    # Guard return marks end of useful proxy geometry, NOT the official gate closure.
    if not slow or not ret:
        return {"schema_version":"gate-analysis-1","signal_utc_us":signal,"matches":matches,
                "slow_phase":slow,"return_phase":ret,"scenarios":[],"status":"guard phase unresolved"}
    scenarios=[]
    offsets=[(u,False) for u in cfg["opening_sensitivity_offsets_s"]]
    if cfg["primary_opening_mode"]=="tracked_limit_passage" and passage["status"]=="estimated_tracked_limit_passage":
        offsets.insert(0,((passage["utc_us"]-signal)/SEC,True))
    for offset,tracked in offsets:
        opening=signal+round(offset*SEC);anchor=limit.at(opening)
        is_primary=tracked or (cfg["primary_opening_mode"]=="viewer_offset" and offset==cfg["analysis_opening_offset_s"])
        if not anchor or opening>=ret["utc_us"]:
            scenarios.append({"offset_s":offset,"status":"no supported anchor","boats":[]});continue
        entries=[]
        for sail,path in boats.items():
            if qualifying and sail==qualifying[0]["tracker_sail"] and len(qualifying)==1:
                entries.append({"tracker_sail":sail,"status":"pathfinder_candidate_excluded","candidates":[]});continue
            entries.append({"tracker_sail":sail,**crossings(path,guard,limit,axis,opening,ret["utc_us"],cfg)})
        scenarios.append({"offset_s":offset,"status":"estimated","opening_proxy_utc_us":opening,
                          "anchor_assumption":"tracked Start/Committee Vessel endpoint used as provisional limit mark; no surveyed identity",
                          "primary":is_primary,"opening_mode":"tracked_limit_passage" if tracked else "viewer_offset_sensitivity",
                          "anchor_ordinals":anchor[1],"boats":entries})
    committee_pos=committee.at(signal); committee_later=committee.at(signal+180*SEC)
    return {"schema_version":"gate-analysis-1","signal_utc_us":signal,
            "status":"unreviewed guard-track proxy crossings", "viewer_status":course["viewer_status"],
            "primary_opening_mode":cfg["primary_opening_mode"],"limit_passage":passage,
            "primary_opening_offset_s":next((s["offset_s"] for s in scenarios if s.get("primary")),None),
            "rule":{"source":RULE_SOURCE,"notice_board":NOTICE_SOURCE,"event_instructions_status":"not retrieved",
                    "nomination":nomination_for(course["race_name"])},
            "guard_interpretation":"owner identifies viewer PIN track as guard boat; legal gate-vessel stern and tracked limit-mark identity unverified",
            "guard_source_id":guard.source_id,"matches":matches,
            "pathfinder_hypothesis":qualifying[0]["tracker_sail"] if len(qualifying)==1 else None,
            "slow_phase":slow,"return_phase":ret,"first_mark_source_id":first.source_id,
            "committee_displacement_180s_m":norm(sub(committee_later[0],committee_pos[0])) if committee_pos and committee_later else None,
            "scenarios":scenarios,"config":cfg}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory");p.add_argument("source_dir");p.add_argument("course_window")
    p.add_argument("output");p.add_argument("--config")
    a=p.parse_args()
    cfg,cfg_hash=read_config(a.config)
    course=json.loads(Path(a.course_window).read_text())
    result=analyze(load_observations(a.inventory,a.source_dir),course,cfg)
    result["provenance"]={"inventory_sha256":digest(a.inventory),"course_window_sha256":digest(a.course_window),
                          "course_source":course["source"],"config_sha256":cfg_hash}
    out=Path(a.output).resolve()
    if "docs" in out.parts or not out.parent.is_dir():raise ValueError("private output required")
    import os
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps({"status":result["status"],"pathfinder_hypothesis":result.get("pathfinder_hypothesis"),
                      "scenarios":len(result["scenarios"])},sort_keys=True))

if __name__=="__main__":main()
