"""S5 H: what do we keep getting wrong?"""
from statistics import median

from ..debrief import BL, GROUPS, KNOT, bl, fmt, ref, rows


def answer(self):
    sub, own, ev = self.subject, self.own, self.evidence
    self.missing("H1","Requires an across-race comparison with inverted races excluded.")
    for id in ("H2","H3","H4","H5"): self.missing(id,"Requires supported across-race comparison and inverted-race filtering.")
