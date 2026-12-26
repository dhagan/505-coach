"""First empirical polar data slice; no calibrated optimum claimed.

The Hayling v1.1 work used within-boat/race variation to avoid mixing faster boats
into wider-angle bins. Here we retain source blocks and estimate that variation
only on connected supported bins. Wind speed is a named off-course station proxy.
"""
import argparse
from collections import defaultdict
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import median, mean
from .results import write_private

KNOT=1.94384449
BANDS=(6,9,12,15,18,21,24)
ANGLE_STEP=2
MIN_BOATS=3
MAX_WIND_DT=150

def wind_reports(folder, station):
    out=[]
    for p in sorted(Path(folder).glob("*.json")):
        d=json.loads(p.read_text())
        if d.get("kind")!="measured_station_wind" or d.get("station")!=station: continue
        for row in d["rows"]:
            if row.get("null_reason") is None and row.get("speed_kn") is not None:
                out.append(dict(utc_us=round(datetime.fromisoformat(row["utc"]).timestamp()*1e6),
                                speed_kn=row["speed_kn"], file=p.name,
                                row=row["row_number"], station=station, source=d["source"]))
    return sorted(out,key=lambda r:r["utc_us"])

def samples(straightline, cohorts, reports, race, group, subject_only=False):
    if straightline.get("schema_version")!="straightline-1": raise ValueError("unsupported straightline schema")
    # Do not treat unofficial GPS order as a published race target.
    if not subject_only and group=="race" and any(m.get("gps_finish") is not None for m in cohorts.get(group,[])):
        return []
    sails={m["tracker_sail"] for m in cohorts.get(group,[]) if m.get("tracker_sail") and not m.get("is_subject")}
    if subject_only: sails={cohorts.get("subject","USA 9252")}
    kinds={(r["sail"],r["leg"]):r["kind"] for r in straightline["boat_legs"]}
    out=[]
    for i,b in enumerate(straightline["blocks"]):
        if b["sail"] not in sails or not b.get("ordinals") or b.get("seconds",0)<=0: continue
        kind=kinds.get((b["sail"],b["leg"]))
        if kind not in ("beat","run") or b.get("side") not in ("port","starboard"): continue
        if not reports: continue
        t=(b["start_us"]+b["end_us"])//2
        w=min(reports,key=lambda r:(abs(r["utc_us"]-t),r["utc_us"]))
        # Entire block must be close to the same report, not just its midpoint.
        if max(abs(w["utc_us"]-b["start_us"]),abs(w["utc_us"]-b["end_us"]))>MAX_WIND_DT*1e6: continue
        band=min(BANDS,key=lambda n:(abs(n-w["speed_kn"]),n))
        if abs(band-w["speed_kn"])>1.5: continue
        angle=b["angle_deg"]
        if not math.isfinite(angle) or not math.isfinite(b["speed_mps"]) or b["speed_mps"]<=0: continue
        if not ((40<=angle<=75) if kind=="beat" else (110<=angle<=175)): continue
        out.append(dict(race=race,sail=b["sail"],leg=b["leg"],side=b["side"],kind=kind,
                        wind_band_kn=band,angle_deg=angle,bin_deg=round(angle/ANGLE_STEP)*ANGLE_STEP,
                        speed_kn=b["speed_mps"]*KNOT,seconds=b["seconds"],block=i,
                        ordinals=b["ordinals"],wind=w))
    return out

def connected_bins(cells):
    """Adjacent bins linked by at least one same boat-race; no fit across holes."""
    keys=sorted(cells)
    if not keys: return []
    group=[keys[0]]; result=[]
    for a,b in zip(keys,keys[1:]):
        if b-a==ANGLE_STEP and set(cells[a]) & set(cells[b]):
            group.append(b)
        else:
            result.append(group);group=[b]
    return result+[group]

def cells_of(samples):
    raw=defaultdict(list)
    for s in samples: raw[s["bin_deg"],(s["race"],s["sail"])].append(s)
    cells=defaultdict(dict)
    for (angle,unit),v in sorted(raw.items()):
        # Each unit has equal weight in each bin; repeated blocks do not multiply a boat.
        cells[angle][unit]=mean(x["speed_kn"] for x in v)
    return {a:v for a,v in cells.items() if len({u[1] for u in v})>=MIN_BOATS}

def shape(cells):
    """Two-way fixed effects: per-boat/race level and angle shape (equal cell weights)."""
    units=defaultdict(list)
    for angle, by in sorted(cells.items()):
        for u,v in sorted(by.items()): units[u].append((angle,v))
    level={u:mean(v for _,v in vals) for u,vals in units.items()}
    for _ in range(500):
        offset={a:mean(v-level[u] for u,v in by.items()) for a,by in cells.items()}
        new={u:mean(v-offset[a] for a,v in vals) for u,vals in units.items()}
        if max(abs(new[u]-level[u]) for u in level)<1e-7:
            level=new;break
        level=new
    base=mean(level.values())
    return {a:base+offset[a] for a in cells}

def curve(samples):
    cells=cells_of(samples);out=[]
    for angles in connected_bins(cells):
        if len(angles)<3: continue
        part={a:cells[a] for a in angles}
        # One observed unit must not determine the slope; require cross-bin overlaps.
        if any(len(set(part[a])&set(part[b]))<MIN_BOATS for a,b in zip(angles,angles[1:])): continue
        fitted=shape(part)
        out.append([dict(angle_deg=a,speed_kn=fitted[a],
                         vmg_kn=abs(fitted[a]*math.cos(math.radians(a))),
                         boat_races=len(part[a]),boats=len({u[1] for u in part[a]})) for a in angles])
    return out

def interpolate(curves,angle):
    for part in curves:
        for a,b in zip(part,part[1:]):
            if a["angle_deg"]<=angle<=b["angle_deg"]:
                x=(angle-a["angle_deg"])/(b["angle_deg"]-a["angle_deg"])
                v=a["speed_kn"]+x*(b["speed_kn"]-a["speed_kn"])
                return dict(angle_deg=angle,speed_kn=v,vmg_kn=abs(v*math.cos(math.radians(angle))))
    return None

def evaluate(samples):
    bins=defaultdict(list)
    for s in samples: bins[s["wind_band_kn"],s["kind"],s["side"]].append(s)
    out=[]
    for (band,kind,side),ss in sorted(bins.items()):
        cs=curve(ss)
        units=defaultdict(list)
        for s in ss: units[s["race"],s["sail"]].append(s["angle_deg"])
        angle=round(median(median(v) for v in units.values()),1)
        lead=interpolate(cs,angle)
        # Evaluate on excluded races only. The target remains an observation, not an optimum.
        errors=[]
        for race in sorted({s["race"] for s in ss}):
            train=curve([s for s in ss if s["race"]!=race])
            for s in ss:
                if s["race"]==race and (p:=interpolate(train,s["angle_deg"])):
                    errors.append(abs(p["speed_kn"]-s["speed_kn"]))
        out.append(dict(wind_band_kn=band,kind=kind,side=side,curves=cs,
            observed_leader_angle_deg=angle,reference=lead,
            tradeoffs=[dict(delta_deg=d,point=interpolate(cs,angle+d)) for d in (-3,-2,-1,1,2,3)] if lead else [],
            boats=len({s["sail"] for s in ss}),boat_races=len(units),races=len({s["race"] for s in ss}),
            blocks=len(ss),holdout_blocks=len(errors),holdout_mae_kn=mean(errors) if errors else None,
            target_status="provisional" if lead else "unsupported",optimum_status="not_established"))
    return out

def build(events,reports):
    out={}
    for group in ("race","overall"):
        data=[s for race,straight,cohorts in events for s in samples(straight,cohorts,reports,race,group)]
        bands=evaluate(data)
        indexed={(b["wind_band_kn"],b["kind"],b["side"]):b for b in bands}
        own=[s for race,straight,cohorts in events for s in samples(straight,cohorts,reports,race,group,True)]
        comparisons=[]
        for s in own:
            key=(s["wind_band_kn"],s["kind"],s["side"])
            band=indexed.get(key)
            if band and (target:=interpolate(band["curves"],s["angle_deg"])):
                actual_vmg=abs(s["speed_kn"]*math.cos(math.radians(s["angle_deg"])))
                comparisons.append(dict(sample=s,target=target,speed_delta_kn=s["speed_kn"]-target["speed_kn"],
                    vmg_delta_kn=actual_vmg-target["vmg_kn"]))
        out[group]=dict(samples=data,bands=bands,comparisons=comparisons)
    return dict(schema_version="empirical-targets-1",method="within-boat-race-connected-bins-1",groups=out,
                limitations=["Speed over ground; wind angle from existing estimated leg axis, not measured true wind.",
                 "Wind-speed bands use off-course station reports; no interpolation or current correction.",
                 "Provisional leader angle is observed, not an optimum. No extrapolation or unsupported gap fill.",
                 "Leave-one-race-out error requires multiple races. PDF/card parity and owner review not yet established."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("environment");p.add_argument("output");p.add_argument("race_folders",nargs="+")
    p.add_argument("--station",required=True)
    a=p.parse_args()
    events=[]
    for f in map(Path,a.race_folders):
        events.append((f.name,json.loads((f/"straightline.json").read_text()),json.loads((f/"cohorts.json").read_text())))
    result=build(events,wind_reports(a.environment,a.station))
    write_private(a.output,json.dumps(result,indent=2,allow_nan=False)+"\n")

if __name__=="__main__": main()
