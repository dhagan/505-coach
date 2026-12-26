"""The owner's Hayling v1.1 targets on made-up sailing."""
import json
from math import cos, radians
from pathlib import Path
import tempfile
import unittest

from coach import polar_curve, targets

SEC = 1_000_000


def sample(sail, side="port", angles=(44, 46, 48, 50, 52), speed=lambda a: 6.0, race="made-up-race-1", band=12, groups=("finishers",), leg=1, stretch=1):
    """One stretch: 20 steps of 3 s at each angle."""
    twa = [(a if side == "starboard" else -a) for a in angles for _ in range(20)]
    return dict(race=race, sail=sail, source_id=sail * 2, groups=list(groups), leg=leg, stretch=stretch, start_us=0, end_us=3 * SEC * len(twa),
                ordinals=[0, len(twa)], wind_kn=float(band), wind_band_kn=band, wind_from_deg=200.0, wind_basis="fleet",
                station=dict(file="w.json", row=1), twa_deg=twa, speed_kn=[speed(abs(a)) for a in twa], seconds=[3] * len(twa))


def fleet(races=("made-up-race-1",), speed=lambda a: 6 + .05 * (a - 48), **more):
    return [sample(s, side, race=r, speed=lambda a, i=i: speed(a) + .2 * i, **more) for r in races for i, s in enumerate("ABCD") for side in ("port", "starboard")]


class CurveTest(unittest.TestCase):
    def test_quantile_is_weighted_and_always_a_value(self):
        self.assertEqual(polar_curve.quantile([(1, 1), (2, 1), (3, 8)], .1), 1)
        self.assertEqual(polar_curve.quantile([(1, 9), (5, 1)], .9), 1)
        self.assertIsNone(polar_curve.quantile([(1, 0)], .9))

    def test_windows_are_fine_where_it_matters(self):
        centres = [c for c, _ in polar_curve.windows(targets.CFG)]
        self.assertEqual([c for c in centres if 40 <= c <= 60], list(range(40, 61)))
        self.assertEqual([c for c in centres if c >= 130], list(range(130, 175, 2)))

    def test_faster_boats_at_wide_angles_do_not_bend_the_curve(self):
        cells = {a: {u: (v, 1.0) for u, v in units.items()} for a, units in
                 {44: dict(slow=5), 46: dict(slow=5, fast=9), 48: dict(slow=5, fast=9), 50: dict(fast=9)}.items()}
        shape, level = polar_curve.shape(cells)
        self.assertAlmostEqual(shape[44], shape[50], places=4)
        self.assertAlmostEqual(level["fast"] - level["slow"], 4, places=4)

    def test_curve_keeps_a_polars_shape(self):
        up = polar_curve.fit([(a, 6 - .01 * (a - 51) ** 2, 1) for a in range(44, 54)], True)      # peaks inside the data
        self.assertTrue(all(up(a + 1) >= up(a) - 1e-9 for a in range(44, 53)))
        down = polar_curve.fit([(a, 9 - .01 * (a - 150) ** 2, 1) for a in range(140, 162, 2)], False)
        self.assertTrue(all(down(a + 1) <= down(a) + 1e-9 for a in range(140, 159)))
        self.assertIsNone(polar_curve.fit([(44, 6, 1), (45, 6, 1), (46, 6, 1)], True))

    def test_nothing_is_read_beyond_the_curve_or_across_a_hole(self):
        points = {44: 6.0, 46: 6.2, 56: 7.0}
        self.assertAlmostEqual(polar_curve.read(points, 45), 6.1)
        for angle in (43, 50, 57):
            self.assertIsNone(polar_curve.read(points, angle))


class CardTest(unittest.TestCase):
    def test_upwind_angle_is_the_lead_boats_and_speed_is_the_curve(self):
        row, = targets.card(fleet(), "finishers", "ground")
        t = row["upwind"]["sides"]["port"]
        self.assertEqual((t["abs_angle_deg"], t["source"]), (48, "lead-boat average"))
        self.assertAlmostEqual(t["vmg_kn"], t["speed_kn"] * cos(radians(48)))
        self.assertEqual(row["upwind"]["both"]["turn_angle_deg"], 96)
        self.assertIsNone(row["downwind"]["both"])
        self.assertEqual(row["boats"], 4)

    def test_narrower_than_the_searched_range_is_never_said_to_pay(self):
        t = targets.card(fleet(angles=(42, 43, 44, 45, 46, 47, 48)), "finishers", "ground")[0]["upwind"]["sides"]["port"]
        self.assertEqual(t["abs_angle_deg"], 45)
        self.assertTrue(all(x["outside_search"] for x in t["trade_offs"] if x["offset_deg"] < 0))
        self.assertEqual(t["pays"]["change"], "hold")
        self.assertIn("beyond_search", t["pays"])

    def test_gybe_angle_is_from_both_downwind_targets(self):
        rows = fleet(angles=tuple(range(140, 162, 2)), speed=lambda a: 9 - .002 * (a - 138) ** 2)
        both = targets.card(rows, "finishers", "ground")[0]["downwind"]["both"]
        self.assertEqual(both["turn_angle_deg"], 360 - 2 * both["abs_angle_deg"])

    def test_two_boats_are_not_enough(self):
        self.assertEqual(targets.card(fleet()[:4], "finishers", "ground"), [])

    def test_warnings_for_few_races_and_a_port_starboard_gap(self):
        two = fleet(("made-up-race-1", "made-up-race-2"))
        for r in two:
            if r["twa_deg"][0] > 0:
                r["speed_kn"] = [v + 1 for v in r["speed_kn"]]
        row, = targets.card(two, "finishers", "ground", pooled=True)
        self.assertTrue(row["provisional"])
        self.assertLessEqual({"few_races", "side_gap"}, {c["code"] for c in row["caveats"]})
        gap = lambda basis: next(c["text"] for c in targets.card(two, "finishers", basis, pooled=True)[0]["caveats"] if c["code"] == "side_gap")
        self.assertIn("= tide", gap("ground"))
        self.assertIn("after the tide was removed", gap("water"))

    def test_only_the_named_group_counts_and_samples_are_listed(self):
        rows = fleet() + fleet(groups=("race",), speed=lambda a: 20)
        row, = targets.card(rows, "finishers", "ground")
        self.assertLess(row["upwind"]["both"]["speed_kn"], 8)
        self.assertEqual(row["sample_indexes"], list(range(8)))
        self.assertEqual(row["upwind"]["sides"]["port"]["sample_indexes"], [0, 2, 4, 6])

    def test_left_out_race_and_boat_are_not_in_the_curve_they_test(self):
        rows = fleet(("made-up-race-1", "made-up-race-2"))
        for r in rows:
            if r["race"].endswith("2"):
                r["speed_kn"] = [v + 2 for v in r["speed_kn"]]
        t = targets.card(rows, "finishers", "ground", pooled=True, test=True)[0]["upwind"]["sides"]["port"]["held_out"]
        self.assertAlmostEqual(t["race"]["speed_error_kn"], 2, delta=.35)
        self.assertEqual((t["race"]["folds"], t["boat"]["folds"]), (2, 4))
        alone = targets.card(fleet(), "finishers", "ground", test=True)[0]["upwind"]["sides"]["port"]["held_out"]
        self.assertIsNone(alone["race"]["speed_error_kn"])


SAILS = ("USA 9252", *"ABCD")
MEMBERS = dict(subject="USA 9252", race=[dict(tracker_sail=s, race_rank=None, gps_finish=i + 1, overall_rank=i + 1) for i, s in enumerate(SAILS)],
               overall=[dict(tracker_sail=s, overall_rank=i + 1) for i, s in enumerate(SAILS)])
POINTS = {"sail", "source_id", "start_us", "end_us", "ordinals"}


def minute(sail, slot, side="port", progress=4.0, tack=1, angle=46.0):
    return dict(sail=sail, source_id=sail * 2, leg=1, kind="upwind", side=side, tack=tack, slot=slot, start_us=slot * 60 * SEC, end_us=(slot + 1) * 60 * SEC,
                ordinals=[slot, slot + 1], seconds=60.0, speed_kn=6.0, angle_deg=angle, vmg_kn=progress, wind_band_kn=12)


def step(k, ordinal):
    return dict(sail="A", source_id="x", leg=1, stretch=1, kind="upwind", twa_deg=45.0, speed_kn=6.0, wind_kn=12.0, seconds=3,
                start_us=3 * k * SEC, end_us=3 * (k + 1) * SEC, ordinals=[ordinal, ordinal + 1])


class OursTest(unittest.TestCase):
    def test_same_minute_leg_and_tack_in_boat_lengths(self):
        rows = [minute("USA 9252", 1, progress=4 + targets.KNOT * .101)] + [minute(s, 1) for s in "ABC"]
        rows += [minute("USA 9252", 2)] + [minute(s, 2, side="starboard") for s in "ABC"]
        found, own = targets.matches(rows, MEMBERS, "r", "race")
        self.assertEqual([m["slot"] for m in found], [1])
        self.assertAlmostEqual(found[0]["gained_bl"], .101 * 60 / 5.05)
        self.assertEqual(own, 120)
        self.assertLessEqual(POINTS, set(found[0]))
        self.assertTrue(all(POINTS == set(x) for x in found[0]["leaders"]))

    def test_our_time_counts_once_and_two_leaders_are_too_few(self):
        rows = [minute("USA 9252", 1), minute("USA 9252", 1, tack=2)] + [minute(s, 1) for s in "ABC"]
        self.assertEqual(len(targets.matches(rows, MEMBERS, "r", "race")[0]), 1)
        self.assertEqual(targets.matches(rows[:4], MEMBERS, "r", "race")[0], [])

    def test_off_angle_minutes_are_summed_apart(self):
        found, _ = targets.matches([minute("USA 9252", 1, angle=82.0, progress=1.0)] + [minute(s, 1) for s in "ABC"], MEMBERS, "r", "race")
        self.assertEqual(targets.match_summary(found), [])
        self.assertLess(targets.off_angle(found)["gained_bl"], 0)

    def test_two_tacks_are_never_clear(self):
        rows = [m for n in range(6) for m in [minute("USA 9252", n, progress=1 + n * .001, tack=n % 2), *(minute(s, n) for s in "ABC")]]
        self.assertFalse(targets.match_summary(targets.matches(rows, MEMBERS, "r", "race")[0])[0]["clear"])

    def test_minutes_do_not_cross_a_gap(self):
        whole = targets.minutes_of([step(k, k) for k in range(20)], targets.CFG)
        self.assertEqual([(m["seconds"], m["ordinals"]) for m in whole], [(60, [0, 20])])
        self.assertEqual(targets.minutes_of([step(k, k if k < 9 else k + 5) for k in range(18)], targets.CFG), [])

    def test_fifteen_leaders_and_gps_order_is_said(self):
        members = dict(MEMBERS, race=[dict(tracker_sail=f"S{i}", race_rank=None, gps_finish=i) for i in range(1, 19)])
        who = targets.groups_of(members, targets.CFG)
        self.assertEqual(sum("finishers" in g for g in who.values()), 15)
        self.assertEqual(who["USA 9252"], ["own"])
        self.assertTrue(targets.membership(members, "race")["provisional"])
        self.assertFalse(targets.membership(members, "overall")["provisional"])


def part(race, basis="ground", missing=False):
    """A read race, as read_race gives it."""
    rows = fleet((race,)) + [sample("USA 9252", s, race=race, speed=lambda a: 5.5, groups=("own",)) for s in ("port", "starboard")]
    minutes = [m for n in range(6) for m in [minute("USA 9252", n, progress=3 - n * .01, tack=n), *(minute(s, n) for s in "ABC")]]
    compared = {}
    for g in targets.GROUPS:
        found, own = targets.matches(minutes, MEMBERS, race, g)
        compared[g] = dict(membership=targets.membership(MEMBERS, g), own_seconds=own, matches=found, summary=targets.match_summary(found), off_angle=targets.off_angle(found))
    wind = dict(station="Made-up", windows=10, windows_with_fleet_wind=8, offset_deg=-3.0, tacking_angle_deg=92.0, low_kn=11.0, high_kn=13.0, median_kn=12.0,
                bands=dict(upwind=[dict(wind_band_kn=12, minutes=10.0)], downwind=[]), other_stations=[dict(station="Other", share_in_another_band=.5)],
                steps={"fleet": 90, "station+offset": 10})
    return dict(race=race, basis=basis, tide="t.json" if basis == "water" else None, tide_file_missing=missing, samples=rows, wind=wind, compared=compared,
                provenance=dict(legs_sha256=race, straightline_sha256="s", cohorts_sha256="c", environment_sha256={"t.json": "x"}))


class DocumentTest(unittest.TestCase):
    def test_same_input_gives_identical_bytes(self):
        names = ["made-up-race-10", "made-up-race-2", "made-up-race-1"]
        a = targets.text(targets.assemble([part(n) for n in names]))
        self.assertEqual(a, targets.text(targets.assemble([part(n) for n in reversed(names)])))
        self.assertEqual(json.loads(a)["races"], ["made-up-race-1", "made-up-race-2", "made-up-race-10"])

    def test_race_view_has_its_own_files_and_every_sample(self):
        d = targets.assemble([part("made-up-race-1"), part("made-up-race-2")], "made-up-race-2")
        self.assertEqual(d["provenance"]["legs_sha256"], "made-up-race-2")
        self.assertEqual(set(d["provenance"]["races"]), {"made-up-race-1", "made-up-race-2"})
        self.assertEqual(list(d["race_parts"]), ["made-up-race-2"])
        self.assertEqual({d["samples"][i]["race"] for i in d["bands"][0]["sample_indexes"]}, {"made-up-race-1", "made-up-race-2"})
        self.assertEqual({d["samples"][i]["race"] for i in d["race_parts"]["made-up-race-2"]["bands"][0]["sample_indexes"]}, {"made-up-race-2"})
        with self.assertRaises(ValueError):
            targets.assemble([part("made-up-race-1")], "made-up-race-9")

    def test_tide_is_off_unless_asked_for(self):
        d = targets.assemble([part("made-up-race-1")])
        self.assertEqual((d["tide"], d["basis"], d["basis_text"]), (False, "ground", "over the ground, tide included"))
        self.assertEqual(targets.NAME[False], "targets.json")

    def test_water_and_ground_are_never_pooled(self):
        races = [part("made-up-race-1", "water"), part("made-up-race-2", missing=True)]
        event = targets.assemble(races, tide=True)
        self.assertEqual((event["basis"], event["races"], event["left_out"]), ("water", ["made-up-race-1"], ["made-up-race-2"]))
        self.assertEqual({event["samples"][i]["race"] for i in event["bands"][0]["sample_indexes"]}, {"made-up-race-1"})
        ground = targets.assemble(races, "made-up-race-2", tide=True)
        self.assertEqual((ground["basis"], ground["races"]), ("ground", ["made-up-race-2"]))

    def test_a_race_is_reused_only_while_its_files_are_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "made-up-race-1"
            folder.mkdir()
            for n in targets.NEEDED:
                (folder / f"{n}.json").write_text("{}")
            read = part(folder.name)
            read["provenance"] = {f"{n}_sha256": targets.digest(folder / f"{n}.json") for n in targets.NEEDED}
            (folder / "targets.json").write_text(targets.text(targets.assemble([read], folder.name)))
            self.assertEqual(targets.kept_race(folder)["samples"], json.loads(targets.text(read["samples"])))
            again = targets.make([folder], tmp, {}, folder.name)
            self.assertEqual(targets.text(again["bands"]), targets.text(targets.assemble([read], folder.name)["bands"]))
            (folder / "targets-water.json").write_bytes((folder / "targets.json").read_bytes())
            self.assertIsNone(targets.kept_race(folder, tide=True))        # an over-ground file never stands in for a tide-corrected one
            (folder / "legs.json").write_text('{"changed":1}')
            self.assertIsNone(targets.kept_race(folder))
            with self.assertRaises(ValueError):
                targets.make([folder], tmp, {})


class StepsTest(unittest.TestCase):
    def test_leg_one_starts_after_the_first_turn_and_turns_are_left_out(self):
        node = lambda id, type="x", **more: dict(id=id, type=type, **more)
        graph = dict(signal_utc_us=0, nodes=[
            node("R/A", "boat", sail="A"), node("R/A/event/0", utc_us=None), node("R/A/event/1", utc_us=300 * SEC), node("R/A/event/2", utc_us=330 * SEC),
            node("R/A/leg/1", name="Start -> Mark 1"), node("R/A/leg/2", name="Mark 1 -> Mark 1A")])
        turns = dict(maneuvers=[dict(sail="A", start_us=100 * SEC, end_us=120 * SEC)])
        legs = targets.legs_of(graph, turns, dict(legs=[dict(leg=1, kind="beat"), dict(leg=2, kind=None)]))
        self.assertEqual([(n, k) for n, k, *_ in legs["A"]], [(1, "upwind")])
        steps = [dict(sail="A", start_us=t * SEC, end_us=(t + 10) * SEC, seconds=10) for t in range(0, 340, 10)]
        out = targets.sailing(steps, legs, targets.CFG)
        self.assertEqual([s["start_us"] // SEC for s in out if not s["opening"]], list(range(120, 300, 10)))
        self.assertTrue(all(s["opening"] for s in out if s["start_us"] < 100 * SEC))

    def test_one_report_must_hold_for_the_whole_step(self):
        reports = [dict(utc_us=t * SEC, speed_kn=12.0, direction_from_deg=200.0) for t in (0, 300, 900)]
        find = lambda a, b: targets.step_report(reports, [r["utc_us"] for r in reports], dict(start_us=a * SEC, end_us=b * SEC), targets.CFG)
        self.assertIsNotNone(find(10, 13))
        for a, b in ((299, 302), (650, 653), (901, 904), (-5, -2)):
            self.assertIsNone(find(a, b))

    def test_bands_are_half_open_and_strong_wind_has_none(self):
        self.assertEqual([targets.band_of(w, targets.CFG) for w in (7.4, 7.5, 13.5, 19.5)], [6, 9, 15, None])


if __name__ == "__main__":
    unittest.main()
