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


def extract(raw, *, repo,commit,path,expected_blob,before_s=180,after_s=420,names=DEFAULT_MARKS):
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
    if blob!=expected_blob: raise ValueError("original course Git blob mismatch")
    c=json.loads(raw);meta=c["metadata"]
    if meta["raceName"]!="Race 1":raise ValueError("unexpected course race")
    t=micros(datetime.fromisoformat(meta["raceStartTime"].replace("Z","+00:00")))
    lo,hi=t-before_s*1000000,t+after_s*1000000
    marks=[]
    for m in c["viewer_mark_positions"]:
        name=m["name"].strip()
        if name in names:
            marks.append(dict(map_uuid=m["map_uuid"],item_uuid=m["item_uuid"],name=name,is_static=m["is_static"],
                              samples=[[p["timestamp"]*1000,p["latitude"],p["longitude"],i] for i,p in enumerate(m["positions"])
                                       if lo<=p["timestamp"]*1000<=hi]))
    if sorted(m["name"] for m in marks)!=sorted(names):raise ValueError("missing or duplicate named course mark")
    return dict(schema_version="race1-course-window-2",source=dict(repo=repo,commit=commit,path=path,
                   git_blob_sha1=blob,capture=c["captured_at_utc"],viewer_url=c["viewer_url"],meaning=c["source"]),
                race_id=meta["raceId"],race_name=meta["raceName"],signal_utc=meta["raceStartTime"],
                viewer_status=meta["status"],route_id=meta["raceDefaultRouteUUID"],extraction_start_us=lo,
                extraction_end_us=hi,marks=marks)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("course_json");p.add_argument("output")
    p.add_argument("--before",type=int,default=180);p.add_argument("--after",type=int,default=420)
    a=p.parse_args()
    if a.before<0 or a.after<0:raise ValueError("invalid context window")
    result=extract(Path(a.course_json).read_bytes(),repo=SOURCE_REPO,commit=SOURCE_COMMIT,
                   path=SOURCE_PATH,expected_blob=SOURCE_BLOB,before_s=a.before,after_s=a.after)
    out=Path(a.output).resolve()
    if "docs" in out.parts:raise ValueError("private output required")
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        json.dump(result,f,indent=2);f.write("\n")

if __name__=="__main__":main()
