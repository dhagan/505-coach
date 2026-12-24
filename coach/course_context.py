"""Extract time-bounded mark observations from an authorized viewer course JSON."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import os

from .storage_benchmark import micros

DEFAULT_MARKS=("Committee Vessel","PIN","Mark 1")
SOURCE_REPO="dhagan/hayling-vpp"
SOURCE_COMMIT="dd70f52e3bc7a1ba9e2ed90172dd7fdf267b859c"
SOURCE_PATH="tractrac/data/WC-Hayling-2026/race1-course-with-splits/course.json"
SOURCE_BLOB="7a5b48a3126236da836046b7e14336fbe5d653b4"


def extract(raw, *, repo,commit,path,expected_blob,before_s=180,after_s=420,names=DEFAULT_MARKS,expected_race=1,anchor="signal",optional_marks=()):
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=expected_blob: raise ValueError("original course Git blob mismatch")
    c=json.loads(raw);meta=c["metadata"]
    if meta["raceName"]!=f"Race {expected_race}":raise ValueError("unexpected course race")
    if anchor not in ("signal","tracking_start"):raise ValueError("invalid context anchor")
    anchor_key="raceStartTime" if anchor=="signal" else "raceTrackingStartTime"
    t=micros(datetime.fromisoformat(meta[anchor_key].replace("Z","+00:00")))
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
    return dict(schema_version="race1-course-window-2",source=dict(repo=repo,commit=commit,path=path,
                   git_blob_sha1=blob,capture=c["captured_at_utc"],viewer_url=c["viewer_url"],meaning=c["source"]),
                race_id=meta["raceId"],race_name=meta["raceName"],signal_utc=meta["raceStartTime"],
                tracking_start_utc=meta.get("raceTrackingStartTime"),tracking_end_utc=meta.get("raceTrackingEndTime"),
                viewer_status=meta["status"],route_id=meta["raceDefaultRouteUUID"],extraction_start_us=lo,
                extraction_end_us=hi,marks=marks)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("course_json");p.add_argument("output")
    p.add_argument("--before",type=int,default=180);p.add_argument("--after",type=int,default=420)
    p.add_argument("--race",type=int,default=1);p.add_argument("--blob");p.add_argument("--anchor",choices=["signal","tracking_start"],default="signal")
    p.add_argument("--mark",action="append",help="Explicit named track; repeat for multiple marks")
    a=p.parse_args()
    if a.before<0 or a.after<0 or not 1<=a.race<=10:raise ValueError("invalid context window or race")
    if a.race!=1 and not a.blob:raise ValueError("source Git blob required for races 2–10")
    path=SOURCE_PATH if a.race==1 else f"tractrac/data/WC-Hayling-2026/race{a.race}-course/course.json"
    result=extract(Path(a.course_json).read_bytes(),repo=SOURCE_REPO,commit=SOURCE_COMMIT,
                   path=path,expected_blob=a.blob or SOURCE_BLOB,before_s=a.before,after_s=a.after,expected_race=a.race,anchor=a.anchor,
                   names=tuple(a.mark) if a.mark else DEFAULT_MARKS,optional_marks=() if a.mark else ("Mark 1",))
    out=Path(a.output).resolve()
    if "docs" in out.parts:raise ValueError("private output required")
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(result,f,indent=2);f.write("\n")

if __name__=="__main__":main()
