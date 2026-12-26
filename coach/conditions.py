"""Named off-course station observations near our start and finish."""
from datetime import datetime
from pathlib import Path
import json

def build(folder, start_us, finish_us, station, maximum_seconds=180):
    if start_us is None or finish_us is None or start_us>=finish_us:
        return {"schema_version":"debrief-conditions-1","reason":"supported start and finish times missing"}
    candidates=[]
    for p in sorted(Path(folder).glob("*.json")):
        d=json.loads(p.read_text())
        if d.get("kind")!="measured_station_wind" or d.get("station")!=station: continue
        for r in d["rows"]:
            if r.get("null_reason") is None and r.get("speed_kn") is not None and r.get("direction_from_deg") is not None:
                candidates.append(dict(file=p.name,source=d["source"],row=r,
                    time_us=round(datetime.fromisoformat(r["utc"]).timestamp()*1e6)))
    def nearest(t):
        if not candidates: return None
        v=min(candidates,key=lambda c:(abs(c["time_us"]-t),c["time_us"]))
        return v if abs(v["time_us"]-t)<=maximum_seconds*1e6 else None
    a,b=nearest(start_us),nearest(finish_us)
    return dict(schema_version="debrief-conditions-1",station=station,begin=a,end=b,
                reason=None if a and b else "station observations outside allowed time tolerance",
                limitations="Off-course station; observed wind is not measured on each side of the course.")
