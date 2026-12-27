"""Extract time-bounded mark observations from an authorized viewer course JSON."""
import argparse
from datetime import datetime
import hashlib
import json
from math import cos, hypot, radians
from pathlib import Path
import os

from .races import source_of, start_time
from .observations import micros

DEFAULT_MARKS=("Committee Vessel","PIN","Mark 1")


def course_route(raw):
    """Ordered control points of the viewer's default route."""
    meta = json.loads(raw)["metadata"]
    items = {i["uuid"]: i for i in meta["mapItems"]}
    route = meta["routes"][meta["raceDefaultRouteUUID"]]
    controls = []
    for n, uid in enumerate(route["control_points"]):
        item = items[uid]
        marks = [p["name"].strip() for p in item["positionedItems"]]
        if len(marks) != (2 if item["hasTwoPoints"] else 1):
            raise ValueError("control point does not match its mark count")
        controls.append(dict(index=n, name=item["name"].strip(), marks=marks,
                             kind="line" if item["hasTwoPoints"] else "mark"))
    if len(controls) < 2 or controls[0]["kind"] != "line" or controls[-1]["kind"] != "line":
        raise ValueError("route must run from a start line to a finish line")
    return controls


def name_start_marks(raw, gate_boat=None):
    """The course with its start marks called what the gate step looks for. TracTrac calls them something else at some regattas.

    `gate_boat` is the file's own name for the mark that opened the gate. Without it, other names stop the build.
    """
    data = json.loads(raw)
    marks = course_route(raw)[0]["marks"]
    if gate_boat is None and {"PIN", "Committee Vessel"} == set(marks):
        return raw
    if gate_boat not in marks:
        start = start_time(data["metadata"])[0]
        signal = datetime.fromisoformat(start.replace("Z", "+00:00")).timestamp() * 1000
        def sailed(name):
            seen = [p for m in data["viewer_mark_positions"] if m["name"].strip() == name for p in m["positions"] if 0 <= p["timestamp"] - signal <= 120000]
            return hypot(*(111195 * (seen[-1][k] - seen[0][k]) * w for k, w in (("latitude", 1), ("longitude", cos(radians(seen[0]["latitude"])))))) if seen else 0
        raise ValueError("the start marks are called " + " and ".join(f'"{m}" (it moved {sailed(m):.0f} m in the two minutes after the signal)' for m in marks)
                         + ". Set GATE_BOAT in the regatta's settings to the one that opened the gate")
    called = {m: "PIN" if m == gate_boat else "Committee Vessel" for m in marks}
    for item in [p for i in data["metadata"]["mapItems"] for p in i["positionedItems"]] + data["viewer_mark_positions"]:
        item["name"] = called.get(item["name"].strip(), item["name"])
    return json.dumps(data, ensure_ascii=False).encode()


def extract(raw, *, repo,commit,path,expected_blob,before_s=180,after_s=420,names=DEFAULT_MARKS,expected_race=None,anchor="signal",optional_marks=()):
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=expected_blob: raise ValueError("original course Git blob mismatch")
    c=json.loads(raw);meta=c["metadata"]
    if expected_race is not None and meta["raceName"]!=f"Race {expected_race}":raise ValueError("unexpected course race")
    if anchor not in ("signal","tracking_start"):raise ValueError("invalid context anchor")
    begins,estimated=start_time(meta)
    t=micros(datetime.fromisoformat((begins if anchor=="signal" else meta["raceTrackingStartTime"]).replace("Z","+00:00")))
    lo,hi=t-before_s*1000000,t+after_s*1000000
    marks=[];seen={}
    for m in c["viewer_mark_positions"]:
        name=m["name"].strip()
        if name in names:
            item=dict(map_uuid=m["map_uuid"],item_uuid=m["item_uuid"],name=name,is_static=m["is_static"],
                              samples=[[p["timestamp"]*1000,p["latitude"],p["longitude"],i] for i,p in enumerate(m["positions"])
                                       if lo<=p["timestamp"]*1000<=hi])
            if name in seen and seen[name]!=item:raise ValueError("ambiguous duplicate named course mark")
            if name not in seen:marks.append(item);seen[name]=item
    if set(names)-set(optional_marks)-set(seen):raise ValueError("missing required named course mark")
    result=dict(schema_version="race1-course-window-2",source=dict(repo=repo,commit=commit,path=path,
                   git_blob_sha1=blob,capture=c["captured_at_utc"],viewer_url=c["viewer_url"],meaning=c["source"]),
                race_id=meta["raceId"],race_name=meta["raceName"],signal_utc=begins,
                tracking_start_utc=meta.get("raceTrackingStartTime"),tracking_end_utc=meta.get("raceTrackingEndTime"),
                viewer_status=meta["status"],route_id=meta["raceDefaultRouteUUID"],extraction_start_us=lo,
                extraction_end_us=hi,marks=marks)
    # The gate stage needs to know which way the first leg goes. Said only when it is not
    # the usual first mark, so windows made before this was recorded stay byte-identical.
    if estimated:result["signal_basis"]="our estimate from the gate boat's track; the course file's time is wrong"
    first=first_mark(raw) if "routes" in meta else DEFAULT_MARKS[2]
    if first!=DEFAULT_MARKS[2]:result["first_mark_name"]=first
    return result


def first_mark(raw):
    return course_route(raw)[1]["marks"][0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("course_json");p.add_argument("output")
    p.add_argument("--before",type=int,default=180);p.add_argument("--after",type=int,default=420)
    p.add_argument("--race",type=int,help="stop unless the file is for this race number")
    p.add_argument("--blob",help="stop unless the file has this Git blob SHA-1")
    p.add_argument("--anchor",choices=["signal","tracking_start"],default="signal")
    p.add_argument("--mark",action="append",help="Explicit named track; repeat for multiple marks")
    a=p.parse_args()
    if a.before<0 or a.after<0:raise ValueError("invalid context window")
    raw=Path(a.course_json).read_bytes()
    source=source_of(raw)
    if a.blob:source["expected_blob"]=a.blob
    names=tuple(a.mark) if a.mark else (*course_route(raw)[0]["marks"],first_mark(raw))
    result=extract(raw,**source,before_s=a.before,after_s=a.after,expected_race=a.race,anchor=a.anchor,names=names)
    out=Path(a.output).resolve()
    if "docs" in out.parts:raise ValueError("private output required")
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(result,f,indent=2);f.write("\n")

if __name__=="__main__":main()
