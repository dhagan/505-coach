"""S6 P: how fast should we sail, at what angle?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
    for id in ("P1","P2","P3","P4"): self.missing(id,"Empirical target card requires wind-speed alignment, independent holdout and PDF parity evaluation.")
    target=self.data.get("targets",{})
    if target.get("schema_version")=="empirical-targets-1":
        for group in GROUPS:
            bands=target.get("groups",{}).get(group,{}).get("bands",[])
            for i,b in enumerate(bands):
                evidence=dict(artifact="targets.json",pointer=f"/groups/{group}/bands/{i}")
                for q in ("P1","P2","P4"):
                    row=self.result[q]
                    if q=="P1":
                        if not b["reference"]: continue
                        pt=b["reference"]
                        sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: {pt['angle_deg']}° / {pt['speed_kn']:.1f}kn / VMG {pt['vmg_kn']:.1f}kn (observed leader angle)."
                    elif q=="P2":
                        if not b["reference"]: continue
                        sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: "+", ".join(f"{t['delta_deg']:+}°: "+(f"{t['point']['speed_kn']:.1f}kn / VMG {t['point']['vmg_kn']:.1f}" if t['point'] else "unsupported") for t in b['tradeoffs'])+"."
                    else:
                        sentence=f"{group} {b['wind_band_kn']}kn {b['kind']} {b['side']}: {b['boats']} boats, {b['boat_races']} boat-races, {b['blocks']} blocks; "+(f"holdout MAE {b['holdout_mae_kn']:.2f}kn" if b['holdout_mae_kn'] is not None else "no independent holdout")+"."
                    prior=row["answer"] if row["evidence"] else ""
                    self.put(q,(prior+" "+sentence).strip(),"Provisional ground polar; angle estimated, named off-course wind-speed station; no validated optimum. Full block and station provenance in target artifact.",row["evidence"]+[evidence])
            comparisons=target.get("groups",{}).get(group,{}).get("comparisons",[])
            for kind in ("beat","run"):
                for side in ("port","starboard"):
                    selected=[(i,x) for i,x in enumerate(comparisons) if x["sample"]["kind"]==kind and x["sample"]["side"]==side]
                    if not selected: continue
                    sec=sum(x["sample"]["seconds"] for _,x in selected)
                    delta=sum(x["vmg_delta_kn"]*x["sample"]["seconds"] for _,x in selected)/sec
                    speed=sum(x["speed_delta_kn"]*x["sample"]["seconds"] for _,x in selected)/sec
                    row=self.result["P3"]
                    prior=row["answer"] if row["evidence"] else ""
                    self.put("P3",(prior+f" {group} {kind} {side}: speed {speed:+.2f}kn, VMG {delta:+.2f}kn across {len(selected)} matched blocks.").strip(),
                             "Own clear blocks compared at the same supported estimated angle and station band; subject excluded from fit. Contemporaneous leg matching is not implemented; not a causal time loss.",
                             row["evidence"]+[dict(artifact="targets.json",pointer=f"/groups/{group}/comparisons/{i}") for i,_ in selected])
