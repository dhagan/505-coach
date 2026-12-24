"""Run the same tracked-limit-passage regression on ten private course windows."""
import argparse
import json
from pathlib import Path
from .gate import course_passage,read_config,digest,SEC,build_paths,limit_passage
from .storage_benchmark import micros
from datetime import datetime


def regress(paths,config):
    rows=[];seen=set()
    for path in paths:
        course=json.loads(Path(path).read_text())
        name=course["race_name"]
        if name in seen:raise ValueError("duplicate race window")
        seen.add(name)
        result=course_passage(course,config)
        row=dict(race=name,viewer_signal_utc=course["signal_utc"],source=course["source"],
                 course_window_sha256=digest(path),**result)
        if result["status"]=="estimated_tracked_limit_passage":
            row["opening_offset_s"]=(result["utc_us"]-result["signal_utc_us"])/SEC
        rows.append(row)
    if seen!={f"Race {n}" for n in range(1,11)}:raise ValueError("expected all ten race windows")
    return sorted(rows,key=lambda r:int(r["race"].split()[-1]))


def recovery(path, original, config, search_s=900):
    """Explicit diagnostic only; never replace contradictory viewer metadata."""
    c=json.loads(Path(path).read_text())
    if c["race_name"]!=original["race"] or c["source"]!=original["source"] or original["status"]!="signal_outside_tracking_interval":
        raise ValueError("recovery must match original contradictory source")
    start=micros(datetime.fromisoformat(c["tracking_start_utc"].replace("Z","+00:00")))
    _,marks=build_paths({"tracks":[],"fixes":[],"edges":[]},c,config)
    if search_s<=0:raise ValueError("invalid recovery window")
    result=limit_passage(marks[config["guard_track_name"]],marks[config["limit_track_name"]],start,
                         {**config,"passage_search_start_s":0,"passage_search_end_s":search_s})
    return {"status":"track_only_recovery_candidate" if result["status"]=="estimated_tracked_limit_passage" else "track_only_recovery_unresolved",
            "tracking_start_utc":c["tracking_start_utc"],"search_s":search_s,
            "course_window_sha256":digest(path),"passage":result,
            "warning":"Contradictory original viewer timestamp retained; recovered time is geometric, not official."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("course_windows",nargs=10);p.add_argument("--config");p.add_argument("--recovery-window");p.add_argument("--recovery-search-s",type=int,default=900)
    args=p.parse_args()
    cfg,sha=read_config(args.config)
    rows=regress(args.course_windows,cfg)
    if args.recovery_window:
        target=next(r for r in rows if r["race"]==json.loads(Path(args.recovery_window).read_text())["race_name"])
        target["recovery"]=recovery(args.recovery_window,target,cfg,args.recovery_search_s)
    print(json.dumps(dict(schema_version="gate-regression-1",config_sha256=sha,results=rows),indent=2,allow_nan=False))

if __name__=="__main__": main()
