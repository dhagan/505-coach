from math import cos, radians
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

    def test_boundary_maximum_and_flat_curve_name_no_best_angle(self):
        # VMG only grows towards the narrow edge of what was sailed.
        flat=[sample(a,6,str(i),r) for i in range(4) for a in range(42,60,2) for r in ("r1","r2")]
        o=targets.evaluate(flat)[0]["optimum"]
        self.assertEqual(o["status"],"not_established")
        self.assertIn("edge",o["reason"])

    def test_best_angle_named_only_inside_the_data_and_when_races_agree(self):
        def speed(a): return (4.5-.012*(a-50)**2)/cos(radians(a))
        rows=[sample(a,speed(a)+i*.3,str(i),r) for i in range(4) for a in range(42,60,2) for r in ("r1","r2","r3")]
        o=targets.evaluate(rows)[0]["optimum"]
        self.assertEqual(o["status"],"provisional")
        self.assertAlmostEqual(o["peak"]["angle_deg"],50,delta=1)
        one=targets.evaluate([r for r in rows if r["race"]=="r1"])[0]["optimum"]
        self.assertIn("two races",one["reason"])

    def test_faster_boats_at_wide_angles_do_not_bend_the_curve(self):
        slow=[sample(a,5,str(i)) for i in range(3) for a in (44,46,48)]
        fast=[sample(a,9,str(i)) for i in range(3,6) for a in (46,48,50)]
        c=targets.curve(slow+fast)[0]
        self.assertAlmostEqual(c[0]["speed_kn"],c[-1]["speed_kn"])

    def test_heldout_boat_and_race_are_not_in_training(self):
        rows=[sample(a,6+i*.1,str(i),r) for i in range(4) for a in (44,46,48) for r in ("r1","r2")]
        rows+=[sample(a,20,"odd",r) for a in (44,46,48) for r in ("r1","r2")]
        boat={f["left_out"]:f for f in targets.holdout(rows,"boat")["folds"]}
        # Predicted from the other four only, so the odd boat is missed by the whole gap.
        self.assertAlmostEqual(boat["odd"]["mae_kn"],20-6.15)
        both={f["left_out"]:f for f in targets.holdout(rows,"race_and_boat")["folds"]}
        self.assertAlmostEqual(both["r1 / odd"]["mae_kn"],20-6.15)

    def test_thin_band_is_labelled(self):
        rows=[sample(a,6,str(i),r) for i in range(3) for a in (44,46,48) for r in ("r1","r2")]
        b=targets.evaluate(rows)[0]
        self.assertEqual((b["target_status"],b["reason"]),("thin","only 2 races"))
        self.assertEqual(targets.evaluate(rows[:3])[0]["target_status"],"unsupported")


MIN=60_000_000

def block(sail,slot,side="port",angle=46.0,speed=3.0,progress=2.0,leg=1,tack=1):
    return dict(sail=sail,leg=leg,tack=tack,side=side,slot=slot,start_us=slot*MIN,end_us=(slot+1)*MIN,ordinals=[slot,slot+1],
                seconds=60.0,metres=speed*60,speed_mps=speed,angle_deg=angle,progress_mps=progress)

def report(slot,speed,station="Made-up"):
    return dict(utc_us=slot*MIN,speed_kn=speed,direction_from_deg=200.0,file="w.json",row=slot,station=station)

def race(blocks,gps=False,boats="ABCD"):
    sails=["USA 9252",*boats]
    legs=[dict(sail=s,leg=1,kind="beat") for s in sails]
    members=[dict(tracker_sail=s,is_subject=s=="USA 9252",race_rank=None if gps else n+1,overall_rank=n+1,
                  gps_finish=n+1 if gps else None) for n,s in enumerate(sails)]
    return dict(schema_version="straightline-1",boat_legs=legs,blocks=blocks),dict(subject="USA 9252",race=members,overall=members)


class RaceTest(unittest.TestCase):
    def test_wind_band_needs_the_whole_block_near_a_report(self):
        self.assertEqual(targets.block_wind(block("A",3),[report(3,12.2)])[1],12)
        self.assertIsNone(targets.block_wind(block("A",3),[report(7,12.2)])[1])
        self.assertIsNone(targets.block_wind(block("A",3),[])[1])
        self.assertIsNone(targets.block_wind(block("A",3),[report(3,40)])[1])

    def test_gps_order_group_is_kept_and_marked_provisional(self):
        s,c=race([block(b,1) for b in "ABCD"],gps=True)
        out=targets.build([("race-2",s,c)],[report(1,12)])
        g=out["groups"]
        self.assertEqual(len(g["race"]["samples"]),4)
        self.assertTrue(g["race"]["races"]["race-2"]["membership"]["provisional"])
        self.assertFalse(g["overall"]["races"]["race-2"]["membership"]["provisional"])
        self.assertNotIn("USA 9252",{x["sail"] for x in g["race"]["samples"]})

    def test_match_same_minute_leg_and_side_in_boat_lengths(self):
        rows=[block("USA 9252",1,progress=2.101)]+[block(b,1) for b in "ABC"]
        rows+=[block("USA 9252",2)]+[block(b,2,side="starboard") for b in "ABC"]
        s,c=race(rows)
        found,_=targets.matches(s,c,[],"r","race")
        self.assertEqual([m["slot"] for m in found],[1])
        self.assertAlmostEqual(found[0]["gained_bl"],.101*60/5.05)
        self.assertEqual(found[0]["boats"],["A","B","C"])

    def test_overlapping_own_time_counts_once(self):
        rows=[block("USA 9252",1,progress=1.0),block("USA 9252",1,progress=1.0,tack=2)]+[block(b,1) for b in "ABC"]
        s,c=race(rows)
        found,info=targets.matches(s,c,[],"r","race")
        self.assertEqual((len(found),info["overlapping_left_out"]),(1,1))

    def test_two_leaders_are_not_enough(self):
        s,c=race([block("USA 9252",1),block("A",1),block("B",1)])
        self.assertEqual(targets.matches(s,c,[],"r","race")[0],[])

    def test_sailing_off_the_wind_angles_is_summed_apart(self):
        s,c=race([block("USA 9252",1,angle=82.0,progress=.5)]+[block(b,1) for b in "ABC"])
        found,_=targets.matches(s,c,[],"r","race")
        self.assertEqual(targets.match_summary(found),[])
        self.assertAlmostEqual(targets.off_angle(found)["gained_bl"],-1.5*60/5.05)

    def test_few_tacks_are_never_called_clear(self):
        rows=[]
        for n in range(6):
            rows+=[block("USA 9252",n,progress=1.0+n*.001,tack=n%2)]+[block(b,n) for b in "ABC"]
        s,c=race(rows)
        row=targets.match_summary(targets.matches(s,c,[],"r","race")[0])[0]
        self.assertFalse(row["clear"])

    def test_station_disagreement_is_reported(self):
        s,c=race([block("USA 9252",1)])
        w=targets.race_wind(s,c,[report(1,12)],{"Made-up":[report(1,12)],"Other":[report(1,18,"Other")]},None)
        self.assertEqual(w["other_stations"][0]["share_in_another_band"],1)

    def test_tide_check_takes_the_model_off_the_ground_track(self):
        s,c=race([block(b,1,angle=60.0,speed=3.0) for b in "ABC"])
        tide=[dict(utc_us=MIN,latitude_deg=0.0,longitude_deg=0.0,east_mps=0.0,north_mps=1.0)]
        out=targets.build([("r",s,c,dict(axes={1:0.0},position=[0.0,0.0]))],[report(1,12)],None,tide)
        row=out["groups"]["race"]["tide_check"][0]
        self.assertAlmostEqual(row["ground_vmg_kn"],1.5*targets.KNOT)
        self.assertAlmostEqual(row["tide_removed_vmg_kn"],.5*targets.KNOT)

    def test_race_view_keeps_only_that_race(self):
        a,b=(race([block("USA 9252",1)]+[block(x,1) for x in "ABC"]) for _ in range(2))
        out=targets.build([("race-1",*a),("race-2",*b)],[report(1,12)])
        view=targets.for_race(out,"race-2")
        for g in view["groups"].values():
            self.assertEqual(list(g["races"]),["race-2"])
            self.assertEqual({m["race"] for m in g["matches"]},{"race-2"})
            self.assertEqual(g["races"]["race-2"]["matches"],[0,1])
        with self.assertRaises(ValueError): targets.for_race(out,"race-3")


if __name__=="__main__": unittest.main()
