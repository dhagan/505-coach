import unittest
from coach import targets

def sample(a,v,s,r="r1"):
    return dict(bin_deg=a,angle_deg=a,speed_kn=v,sail=s,race=r,wind_band_kn=12,kind="beat",side="port")
class TargetTest(unittest.TestCase):
    def test_fixed_effects_and_no_extrapolation(self):
        rows=[sample(a,5+i+(a-44)*.2,str(i)) for i in range(3) for a in (44,46,48)]
        c=targets.curve(rows)
        self.assertEqual(len(c),1)
        self.assertAlmostEqual(c[0][2]["speed_kn"]-c[0][0]["speed_kn"],.8)
        self.assertIsNone(targets.interpolate(c,43))
        self.assertIsNotNone(targets.interpolate(c,45))
        self.assertEqual(targets.evaluate(rows)[0]["holdout_blocks"],0)

    def test_hole_and_disconnected_groups_are_not_joined(self):
        rows=[sample(a,6,str(i)) for i in range(3) for a in (44,46,50)]
        self.assertEqual(targets.curve(rows),[])
        rows=[sample(a,6,str(i)) for i in range(3) for a in (44,46)]+[sample(48,8,str(i)) for i in range(3,6)]
        self.assertEqual(targets.curve(rows),[])

    def test_holdout_separate_races(self):
        rows=[sample(a,6+(a-44)*.1,str(i),r) for i in range(3) for a in (44,46,48) for r in ("r1","r2")]
        out=targets.evaluate(rows)[0]
        self.assertEqual(out["holdout_blocks"],18)
        self.assertAlmostEqual(out["holdout_mae_kn"],0)
        self.assertEqual(out["optimum_status"],"not_established")
        self.assertIsNone(out["tradeoffs"][0]["point"])
