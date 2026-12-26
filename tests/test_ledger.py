import json
import tempfile
import unittest
from pathlib import Path

from coach import debrief, ledger
from coach.debrief_rules import costs

SEC, ME = 1_000_000, "USA 9252"
PEERS = [f"R {i}" for i in range(5)]


def turn(sail, start, lost, leg=1, kind="tack", status="measured"):
    known = status == "measured"
    return dict(sail=sail, leg=leg, kind=kind, status=status, reason=None if known else "GPS is missing near the turn",
                start_us=start * SEC, end_us=(start + 6) * SEC, window_us=[(start - 9) * SEC, (start + 27) * SEC] if known else None,
                lost_s=lost if known else None, lost_m=3 * lost if known else None, before_mps=3.0, after_mps=3.0)


def rounding(sail, into, away):
    return dict(sail=sail, controls=[1], marks=["Mark 1"], status="measured", reason=None, window_us=[980 * SEC, 1030 * SEC],
                lost_in_s=into, lost_between_s=None, lost_out_s=away, lost_s=into + away, lost_m=3 * into + 5 * away,
                before_mps=3.0, after_mps=5.0)


def layline(sail, start=None, end=None, metres=0.0, seconds=0.0):
    tacks = [dict(tack=2, status="overstood", layline_us=start * SEC, end_us=end * SEC, extra_m=metres)] if start else []
    return dict(sail=sail, leg=1, judged=2, extra_m=metres, extra_s=seconds, tacks=tacks)


def made(gaps=(100.0, 20.0), mine=(4.0, 4.0, 4.0), theirs=(4.0,), my_round=(5.0, 5.0), over=None, groups=("race", "overall")):
    peers = [dict(tracker_sail=s) for s in PEERS]
    turns = [turn(ME, 100 + 100 * i, v) for i, v in enumerate(mine)]
    turns += [turn(s, 100 + 100 * i, v) for s in PEERS for i, v in enumerate(theirs)]
    return dict(
        cohorts=dict(race=peers, overall=peers), tacks=dict(legs=[dict(leg=1, kind="beat"), dict(leg=2, kind="run")]),
        legs=dict(nodes=[dict(id="R1/USA-9252", type="boat", sail=ME)] +
                  [dict(id=f"R1/USA-9252/event/{k}", type="boundary_event", control=k, utc_us=t * SEC) for k, t in ((0, 0), (1, 1000), (2, 2000))]),
        timesplit=dict(boat_legs=[dict(sail=ME, leg=leg, group=g, boats=PEERS, gap_s=gap)
                                  for g in groups for leg, gap in zip((1, 2), gaps)]),
        turncost=dict(turns=turns, noise=dict(tack=dict(spread_m=.3), gybe=dict(spread_m=.3))),
        roundings=dict(roundings=[rounding(ME, *my_round)] + [rounding(s, 5.0, 5.0) for s in PEERS],
                       marks=[dict(controls=[1], noise_s=.5)], noise=dict(beat=dict(spread_s=.4), run=dict(spread_s=.4))),
        laylines=dict(boat_legs=[layline(ME, *(over or ()))] + [layline(s) for s in PEERS]))


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.cfg = ledger.read_config()[0]

    def group(self, data, name="race"):
        return ledger.analyse(data, ME, self.cfg)["groups"][name]

    def kind(self, group, name):
        return next((r for r in group["ranked"] if r["kind"] == name), None)

    def assertAddsUp(self, group):
        for leg in group["legs"]:
            pieces = sum(p["seconds"] for e in group["events"] for p in e["pieces"] if p["leg"] == leg["leg"])
            self.assertAlmostEqual(pieces + leg["unexplained_s"], leg["gap_s"])
        self.assertAlmostEqual(sum(r["seconds"] for r in group["ranked"]) + group["unexplained_s"], group["gap_s"])

    def assertDisjoint(self, group):
        owned = sorted(tuple(w) for e in group["events"] for p in e["pieces"] for w in p["owned_us"])
        for a, b in zip(owned, owned[1:]):
            self.assertLessEqual(a[1], b[0])

    def test_windows_are_never_shared(self):
        got = ledger.allocate([dict(window_us=[10, 20]), dict(window_us=[15, 25]), dict(window_us=[5, 30]), dict(window_us=[12, 18])])
        self.assertEqual([c["owned_us"] for c in got], [[[10, 20]], [[20, 25]], [[5, 10], [25, 30]], []])
        self.assertEqual([c["share"] for c in got], [1, .5, .4, 0])
        with self.assertRaises(ValueError):
            ledger.allocate([dict(window_us=[5, 5])])

    def test_every_leg_adds_up_and_the_rest_is_shown(self):
        g = self.group(made(my_round=(9.0, 15.0)))
        self.assertAddsUp(g)
        self.assertDisjoint(g)
        self.assertAlmostEqual(self.kind(g, "extra_tacks")["seconds"], 8)          # two more tacks at their usual 4 s
        self.assertAlmostEqual(self.kind(g, "slow_tacks")["seconds"], 0)
        self.assertEqual([round(r["explained_s"], 6) for r in g["legs"]], [12, 10])  # the rounding is cut at the mark
        self.assertAlmostEqual(self.kind(g, "roundings")["metres"], 3 * 4 + 5 * 10)
        self.assertAlmostEqual(g["unexplained_s"], 120 - 22)
        self.assertEqual([r["kind"] for r in ledger.mistakes(g)], ["roundings"])

    def test_a_tack_at_the_end_of_an_overstand_is_not_counted_twice(self):
        # Past the layline from 270 s to 300 s. The third tack owns everything from 291 s.
        found = ledger.analyse(made(over=(270, 300, 60.0, 20.0)), ME, self.cfg)
        g = found["groups"]["race"]
        self.assertAlmostEqual(self.kind(g, "overstood")["seconds"], 20 * 21 / 30)
        self.assertAlmostEqual(found["clipped"][0]["seconds"], 20 * 9 / 30)
        self.assertDisjoint(g)
        self.assertAddsUp(g)

    def test_an_overlap_between_a_rounding_and_a_tack(self):
        data = made()
        data["turncost"]["turns"].append(turn(ME, 970, 12.0))      # 961 to 997 s; the rounding owns 980 onwards
        g = self.group(data)
        self.assertDisjoint(g)
        self.assertAddsUp(g)
        self.assertAlmostEqual(self.kind(g, "slow_tacks")["seconds"], (12 - 4) * 19 / 36)
        self.assertAlmostEqual(self.kind(g, "extra_tacks")["seconds"], (3 + 19 / 36 - 1) * 4)

    def test_nothing_lost_and_time_gained(self):
        level = self.group(made(gaps=(0.0, 0.0), mine=(4.0,)))
        self.assertAddsUp(level)
        self.assertEqual((level["gap_s"], ledger.mistakes(level)), (0, []))
        ahead = self.group(made(gaps=(-50.0, -10.0), mine=(1.0,), my_round=(1.0, 1.0)))
        self.assertAddsUp(ahead)
        self.assertAlmostEqual(self.kind(ahead, "slow_tacks")["seconds"], -3)
        self.assertAlmostEqual(ahead["unexplained_s"], -60 + 3 + 8)
        self.assertEqual(ledger.mistakes(ahead), [])

    def test_a_loss_inside_the_noise_is_not_named(self):
        data = made(mine=(4.0,), my_round=(5.5, 5.0))               # 0.5 s, where one rounding is good to 0.5 s
        self.assertGreater(self.kind(self.group(data), "roundings")["seconds"], 0)
        self.assertEqual(ledger.mistakes(self.group(data)), [])

    def test_level_costs_are_both_named(self):
        # Level in lengths, not in seconds: 24 m each.
        g = self.group(made(my_round=(13.0, 5.0)))
        self.assertEqual([r["kind"] for r in ledger.mistakes(g)], ["roundings", "extra_tacks"])

    def test_too_few_leaders_measured_stays_unexplained(self):
        data = made(my_round=(50.0, 50.0))
        data["roundings"]["roundings"].pop()
        g = self.group(data)
        self.assertIsNone(self.kind(g, "roundings"))
        self.assertIn("roundings", [x["kind"] for x in g["not_compared"]])
        self.assertAddsUp(g)

    def test_a_turn_that_could_not_be_measured(self):
        data = made(mine=(4.0,))
        data["turncost"]["turns"].append(turn(ME, 400, None, status="unknown"))
        g = self.group(data)
        self.assertAlmostEqual(self.kind(g, "extra_tacks")["seconds"], 4)       # it was still a tack more than theirs
        self.assertEqual(self.kind(g, "slow_tacks")["events"], 1)
        self.assertAddsUp(g)

    def test_a_leg_with_no_total_is_named_and_left_out(self):
        data = made(my_round=(5.0, 50.0))
        data["timesplit"]["boat_legs"] = [r for r in data["timesplit"]["boat_legs"] if r["leg"] == 1]
        g = self.group(data)
        self.assertEqual(g["legs_without_total"], [2])
        self.assertAlmostEqual(self.kind(g, "roundings")["seconds"], 0)
        self.assertAddsUp(g)

    def test_settings_are_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            for bad in (dict(minimum_group=1), dict(clear_errors=0), dict(clear_errors=True)):
                path = Path(folder) / "c.json"
                path.write_text(json.dumps(dict(self.cfg, **bad)))
                with self.assertRaises(ValueError):
                    ledger.read_config(path)


class HurtMostTest(unittest.TestCase):
    def row(self, data):
        return next(r for r in debrief.build(data, subject=ME)["rows"] if r["id"] == "E16")

    def ask(self, data):
        report = debrief.Report(data, ME)
        costs.answer(report)
        return report.result["E16"]

    def test_names_the_dearest_in_lengths_with_evidence(self):
        data = made(my_round=(15.0, 15.0))
        row = self.ask(data)
        self.assertTrue(row["answer"].startswith("Mark roundings, 15.8 BL, at Mark 1, against the race top 5. 15.8 BL against the overall top 5."))
        self.assertIn("+120 s on the legs = +28 s handling and overstanding, +92 s not explained", row["how_we_know"])
        self.assertIn(row["how_sure"], ("Low", "Medium", "High"))
        for e in row["evidence"]:
            _, key, i = e["pointer"].split("/")
            self.assertIn(data[e["artifact"][:-5]][key][int(i)]["sail"], [ME, *PEERS])
        self.assertEqual(row, self.ask(data))

    def test_the_whole_sum_is_in_lengths_when_the_leg_has_a_rate(self):
        data = made(my_round=(15.0, 15.0))
        legs = sorted({r["leg"] for r in data["timesplit"]["boat_legs"]})
        data["places"] = dict(legs=[dict(leg=n, length_m=2020.0) for n in legs],
                              boat_legs=[dict(sail=ME, leg=n, ladder_us=[0, 1_000_000_000]) for n in legs])   # 0.4 BL a second
        row = self.ask(data)
        self.assertTrue(row["answer"].startswith("Mark roundings, 8.0 BL, at Mark 1, against the race top 5."), row["answer"])
        self.assertIn("+48 BL on the legs = +11 BL handling and overstanding, +37 BL not explained", row["how_we_know"])

    def test_says_so_when_it_cannot_name_one(self):
        row = self.ask(made(mine=(4.0,)))
        self.assertIn("Can't name one against the race top 5.", row["answer"])
        self.assertTrue(row["evidence"])

    def test_groups_that_differ_are_not_merged(self):
        data = made(my_round=(15.0, 15.0))
        slow = [f"S {i}" for i in range(5)]
        data["cohorts"] = dict(data["cohorts"], overall=[dict(tracker_sail=s) for s in slow])
        for r in data["timesplit"]["boat_legs"]:
            r["boats"] = slow if r["group"] == "overall" else r["boats"]
        data["roundings"]["roundings"] += [rounding(s, 15.0, 15.0) for s in slow]
        data["turncost"]["turns"] += [turn(s, 100, 4.0) for s in slow]
        self.assertIn("The two groups disagree.", self.ask(data)["answer"])

    def test_missing_input_is_named(self):
        data = made()
        del data["timesplit"]
        row = self.ask(data)
        self.assertEqual(row["how_sure"], "Not enough data")
        self.assertIn("timesplit.json", row["how_we_know"])
        self.assertIn("full GPS cover", self.ask(dict(made(), timesplit=dict(boat_legs=[])))["how_we_know"])

    def test_one_group_without_data_is_said(self):
        self.assertIn("Not enough of the overall top group", self.ask(made(groups=("race",)))["how_we_know"])


if __name__ == "__main__":
    unittest.main()
