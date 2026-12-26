"""S3 C: what were the wind and tide doing?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
    condition=self.data.get("conditions",{})
    if condition.get("begin") and condition.get("end"):
        a,b=(condition[x]["row"] for x in ("begin","end"))
        self.put("C1",f"{condition['station']}: {a['speed_kn']:.1f}kn near start, {b['speed_kn']:.1f}kn near finish ({b['speed_kn']-a['speed_kn']:+.1f}kn).",
                 "Measured off-course station reports, not measured on the race area.",
                 [dict(artifact="conditions.json",pointer="/begin"),dict(artifact="conditions.json",pointer="/end")])
        check=self.data.get("windcheck",{}).get("legs",[])
        disagree=[r for r in check if r.get("verdict")=="not_backed"]
        if not disagree:
            self.put("C2",f"{condition['station']}: {a['direction_from_deg']:.0f}° near start, {b['direction_from_deg']:.0f}° near finish.",
                     "Measured station direction only; fleet shift evidence is separate.",
                     [dict(artifact="conditions.json",pointer="/begin"),dict(artifact="conditions.json",pointer="/end")])
        else:
            self.missing("C2","Station observations and the fleet's shift estimate disagree; cannot establish course shift.")
    self.missing("C3","No measured wind field across the race course.")
