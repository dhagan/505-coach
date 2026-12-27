import json
import tempfile
import unittest
from math import cos, radians, sin
from pathlib import Path

from coach.gate import SEC, PathTrack
from coach.maneuvers import (PHASES, analyse, assign_senses, classify, component, explain, find_turns,
                             leg_reference, limit_scale, read_config, supported_runs)

# Synthetic course: the beat is sailed north on 315/045, the run south on 225/135.
BEAT, RUN = (3.0, (45, 315)), (6.0, (135, 225))


def track(steps, step=3, drop=(), start=(0.0, 0.0)):
    """Fixes from (course, speed, seconds) steps; edges listed in `drop` are unsupported."""
    x, y = start
    rows, t = [(0, (x, y), 0, True)], 0
    for course, speed, seconds in steps:
        for _ in range(round(seconds / step)):
            t += step
            x += speed * step * sin(radians(course))
            y += speed * step * cos(radians(course))
            rows.append((t * SEC, (x, y), len(rows) * 2, True))     # ordinals are not indices
    return PathTrack(rows, [k not in drop for k in range(len(rows) - 1)], "boat")


def voyage(beat_steps=None, run_steps=None):
    """A two-leg race with one tack, a bear-away at the top mark and one gybe."""
    beat = beat_steps or [(45, 3, 120), (0, 1, 3), (315, 2, 6), (315, 3, 114)]
    run = run_steps or [(225, 6, 90), (180, 4, 3), (135, 5, 6), (135, 6, 90)]
    corner = [(270, 4, 3)]
    top = sum(s[2] for s in beat) + 1.5
    return beat + corner + run, [0, top, top + 1.5 + sum(s[2] for s in run)]


def event_graph(paths, times, unresolved=()):
    names = ["Start", "Top", "Finish"]
    nodes = [dict(id=f"R1/course/{n}", type="control_point", index=n, name=x) for n, x in enumerate(names)]
    for sail, path in paths.items():
        key = f"R1/{sail.replace(' ', '-')}"
        nodes.append(dict(id=key, type="boat", sail=sail, source_id=path.source_id, fixes=len(path.rows)))
        for n, t in enumerate(times[sail]):
            missing = (sail, n) in unresolved
            nodes.append(dict(id=f"{key}/event/{n}", type="boundary_event",
                              utc_us=None if missing else round(t * SEC)))
        for n in (1, 2):
            bad = any((sail, k) in unresolved for k in (n - 1, n))
            nodes.append(dict(id=f"{key}/leg/{n}", type="leg", leg=n,
                              status="unresolved" if bad else "candidate"))
    return dict(schema_version="leg-event-graph-1", race="Race 1", nodes=nodes, edges=[])


class ManeuversTest(unittest.TestCase):
    def setUp(self):
        self.cfg = read_config()[0]

    def race(self, steps=None, times=None, drop=(), unresolved=()):
        """Analyse a fleet of ordinary boats plus USA 1 sailing `steps`."""
        plain, plain_times = voyage()
        paths = {f"GBR {n}": track(plain) for n in range(1, 7)}
        paths["USA 1"] = track(steps or plain, drop=drop)
        when = {s: plain_times for s in paths}
        when["USA 1"] = times or plain_times
        self.paths = paths
        self.result = analyse(event_graph(paths, when, unresolved), paths, self.cfg)
        return [m for m in self.result["maneuvers"] if m["sail"] == "USA 1"]

    def check_phases(self, m, path):
        fixes = {r[2]: r[0] for r in path.rows}
        order = [r[2] for r in path.rows]
        edges = []
        for name in PHASES:
            p = m["phases"][name]
            self.assertLess(p["start_us"], p["end_us"])
            self.assertEqual((fixes[p["ordinals"][0]], fixes[p["ordinals"][-1]]), (p["start_us"], p["end_us"]))
            k = order.index(p["ordinals"][0])
            self.assertEqual(p["ordinals"], order[k:k + len(p["ordinals"])])
            edges += [p["start_us"], p["end_us"]]
            for a, b in zip(p["ordinals"], p["ordinals"][1:]):
                self.assertTrue(path.covers(fixes[a], fixes[b]))
        self.assertEqual(edges[1:-1:2], edges[2::2])

    def test_known_tack_rounding_and_gybe(self):
        found = self.race()
        self.assertEqual([(m["type"], m["leg"], m["status"]) for m in found],
                         [("tack", 1, "candidate"), ("mark_rounding", 1, "candidate"), ("gybe", 2, "candidate")])
        for m in found:
            self.check_phases(m, self.paths["USA 1"])
        for a, b in zip(found, found[1:]):
            self.assertLessEqual(a["end_us"], b["start_us"])
        tack, mark, gybe = found
        self.assertEqual(tack["phases"]["execution"]["start_us"], 120 * SEC)
        self.assertEqual(tack["phases"]["execution"]["end_us"], 123 * SEC)
        self.assertEqual(tack["phases"]["recovery"]["ended_by"], "speed regained")
        self.assertEqual(tack["phases"]["recovery"]["seconds"], 6)
        self.assertAlmostEqual(tack["course_change_deg"], -90, places=3)
        self.assertEqual((mark["controls"], mark["composite"], mark["boundary_event_ids"]),
                         ([1], False, ["R1/USA-1/event/1"]))
        self.assertAlmostEqual(gybe["course_change_deg"], -90, places=3)
        self.assertEqual(gybe["leg_id"], "R1/USA-1/leg/2")
        self.assertIn("tack: 45 -> 315 deg", explain(self.result, "USA 1"))
        with self.assertRaises(ValueError):
            explain(self.result, "USA 2")

    def test_rounding_with_a_gybe_is_composite(self):
        # Bears away at the mark and gybes at once, so one rounding holds both.
        steps = [(45, 3, 120), (0, 1, 3), (315, 3, 120), (270, 4, 3), (225, 5, 3), (180, 4, 3), (135, 6, 180)]
        found = self.race(steps, [0, 244, 432])
        mark = found[-1]
        self.assertEqual((mark["type"], mark["composite"]), ("mark_rounding", True))
        self.assertEqual([p["contains"] for p in mark["components"]], ["gybe"])
        self.assertNotIn("gybe", [m["type"] for m in found])
        self.check_phases(mark, self.paths["USA 1"])

    def test_swinging_wide_is_not_part_of_the_rounding(self):
        # A small bend against the turn on the way in, then the turn itself.
        steps = [(45, 3, 120), (0, 1, 3), (315, 3, 102), (340, 3, 12), (270, 4, 3), (225, 6, 180)]
        mark = self.race(steps, [0, 238, 420])[-1]
        self.assertEqual((mark["type"], len(mark["components"])), ("mark_rounding", 1))
        self.assertEqual(mark["phases"]["execution"]["start_us"], 237 * SEC)
        self.assertAlmostEqual(mark["course_change_deg"], -115, places=3)

    def test_gap_inside_tack_is_never_bridged(self):
        for drop in ((40,), (39, 40, 41), (38, 39, 40, 41, 42, 43)):
            found = self.race(drop=drop)
            first = found[0]
            self.assertEqual((first["type"], first["status"], first["phases"]),
                             ("unresolved_turn", "unresolved", None))
            self.assertIn("unsupported data", first["reason"])
            self.assertNotIn("tack", [m["type"] for m in found])

    def test_gap_in_recovery_ends_the_phase(self):
        beat = [(45, 3, 120), (0, 1, 3), (315, 2, 30), (315, 3, 90)]
        steps, times = voyage(beat)
        tack = self.race(steps, times, drop=(46,))[0]
        self.assertEqual((tack["type"], tack["phases"]["recovery"]["ended_by"]), ("tack", "unsupported data"))
        self.assertEqual(tack["phases"]["recovery"]["end_us"], 46 * 3 * SEC)
        self.check_phases(tack, self.paths["USA 1"])

    def test_gap_at_mark_leaves_rounding_unresolved(self):
        mark = [m for m in self.race(drop=(81,)) if m["controls"]]
        self.assertEqual([(m["status"], m["phases"]) for m in mark], [("unresolved", None)])

    def test_slow_bear_away_is_not_a_maneuver(self):
        # 60 degrees at one degree a second, on one side of the beat.
        arc = [(45 + 3 * k, 3, 3) for k in range(1, 21)]
        steps, times = voyage([(45, 3, 90)] + arc + [(105, 3, 90)])
        self.assertEqual([m["type"] for m in self.race(steps, times) if m["leg"] == 1 and not m["controls"]], [])

    def test_brief_wiggle_is_not_a_maneuver(self):
        steps, times = voyage([(45, 3, 90), (100, 3, 3), (45, 3, 147)])
        self.assertEqual([m["type"] for m in self.race(steps, times) if m["leg"] == 1 and not m["controls"]], [])

    def test_fast_turn_on_one_side_is_unclassified(self):
        steps, times = voyage([(45, 3, 120), (100, 3, 120)])
        turn = self.race(steps, times)[0]
        self.assertEqual((turn["type"], turn["reason"]), ("unclassified_turn", "stayed on one side of the leg axis"))

    def test_quick_double_tack_shares_time_without_overlap(self):
        beat = [(45, 3, 90), (0, 1, 3), (315, 3, 12), (0, 1, 3), (45, 3, 90), (0, 1, 3), (315, 3, 60)]
        steps, times = voyage(beat)
        found = [m for m in self.race(steps, times) if m["type"] == "tack"]
        self.assertEqual(len(found), 3)
        self.assertEqual(found[1]["entry_limited_by"], "previous maneuver")
        for a, b in zip(found, found[1:]):
            self.check_phases(a, self.paths["USA 1"])
            self.assertLessEqual(a["end_us"], b["start_us"])

    def test_stalled_tack_keeps_its_fixes_but_long_stop_does_not(self):
        steps, times = voyage([(45, 3, 120), (180, .1, 3), (315, 3, 120)])
        self.assertEqual(self.race(steps, times)[0]["type"], "tack")
        steps, times = voyage([(45, 3, 120), (180, .1, 30), (315, 3, 120)])
        first = self.race(steps, times)[0]
        self.assertEqual((first["type"], first["phases"]), ("unresolved_turn", None))
        self.assertIn("too slow", first["reason"])

    def test_unresolved_boundary_skips_its_legs(self):
        self.assertEqual(self.race(unresolved={("USA 1", 1)}), [])
        cover = next(c for c in self.result["coverage"] if c["sail"] == "USA 1")
        self.assertEqual((cover["legs_analysed"], cover["legs_skipped"]), ([], [1, 2]))
        self.assertIn("skipped", explain(self.result, "USA 1"))

    def reference(self, speed, sides, n=6, axis=None):
        edges = [(c, 3.0, speed) for c in sides for _ in range(20)]
        way = sum(sin(radians(c)) for c in sides), sum(cos(radians(c)) for c in sides)
        return leg_reference([(edges, (0, 0), axis or way)] * n, self.cfg)

    def test_labels_need_two_opposed_legs_of_different_speed(self):
        label = lambda refs: [r["turn_label"] for r in assign_senses(refs, self.cfg).values()]
        pair = lambda a, b: {1: self.reference(*a), 2: self.reference(*b)}
        self.assertEqual(label(pair(BEAT, RUN)), ["tack", "gybe"])
        self.assertEqual(label(pair((6.0, BEAT[1]), (3.0, RUN[1]))), [None, None])   # starts on the fast leg
        self.assertEqual(label({1: self.reference(*BEAT)}), [None])          # nothing opposed
        basis = lambda refs: [r["label_basis"] for r in assign_senses(refs, self.cfg).values()]
        self.assertEqual(basis(pair(BEAT, RUN)), ["speed", "speed"])
        # Similar speeds, either way round: the leg after the gate start is the beat.
        for run in (3.2, 2.9):
            self.assertEqual(label(pair(BEAT, (run, RUN[1]))), ["tack", "gybe"])
            self.assertEqual(basis(pair(BEAT, (run, RUN[1]))), ["gate start", "gate start"])
        # Without a two-sided first leg there is nothing to say which way is up.
        for r in assign_senses({2: self.reference(*BEAT), 3: self.reference(3.2, RUN[1])}, self.cfg).values():
            self.assertIsNone(r["label_basis"])
            self.assertEqual(classify(45, -90, r, self.cfg), ("unclassified_turn", "opposed legs have similar speeds"))

    def test_contradictory_fleet_courses_give_no_reference(self):
        self.assertEqual(self.reference(3, range(0, 360, 10))["status"], "unsupported")
        self.assertEqual(self.reference(3, (45,))["reason"], "fleet sailed one main course, not two sides")
        self.assertEqual(self.reference(*BEAT, n=2)["reason"], "too few boats with this leg resolved")
        self.assertIn("not between", self.reference(*BEAT, axis=(0, -1))["reason"])
        self.assertAlmostEqual((self.reference(*BEAT)["axis_deg"] + 180) % 360, 180, places=6)

    def test_classification_limits(self):
        refs = assign_senses({1: self.reference(*BEAT), 2: self.reference(*RUN)}, self.cfg)
        reason = lambda before, sweep: classify(before, sweep, refs[1], self.cfg)[1]
        self.assertIsNone(reason(45, -90))
        self.assertIsNone(reason(315, 90))
        self.assertIn("long way", reason(45, 260))
        self.assertIn("circle", reason(45, 360))
        self.assertIn("too close", reason(45, -50))
        self.assertIn("away from the next mark", reason(45, -145))
        self.assertEqual(component(225, -180, 1, refs, self.cfg), "gybe")
        self.assertEqual(component(225, -270, 1, refs, self.cfg), "gybe+tack")
        self.assertEqual(component(315, -45, 1, refs, self.cfg), "no_axis_crossing")
        self.assertEqual(component(315, -400, 1, refs, self.cfg), "full_circle")

    def light(self, steps, half=26):
        """USA 1's maneuvers on a light-wind run whose two courses are `half` degrees either side of south."""
        beat = [(45, 3, 120), (0, 1, 3), (315, 2, 6), (315, 3, 114), (270, 4, 3)]
        run = lambda own: beat + [(180 + c, 2.5, seconds) for c, seconds in own]
        plain = run([(half, 120), (0, 6), (-half, 114)])
        times = lambda steps: [0, 244.5, sum(s[2] for s in steps)]
        paths = {f"GBR {n}": track(plain) for n in range(1, 13)}
        paths["USA 1"] = track(run(steps))
        when = {s: times(plain) for s in paths}
        when["USA 1"] = times(run(steps))
        self.paths, self.result = paths, analyse(event_graph(paths, when), paths, self.cfg)
        return [m for m in self.result["maneuvers"] if m["sail"] == "USA 1" and m["leg"] == 2]

    def test_light_wind_gybe_counts_when_it_crosses_and_is_held(self):
        # 34 degrees, then a slow one that starts almost dead downwind: both under the usual limits.
        for steps in ([(20, 90), (3, 3), (-14, 90)], [(26, 60), (7, 45), (-3, 6), (-14, 6), (-25, 90)]):
            gybe, = self.light(steps)
            self.assertEqual((gybe["type"], gybe["reason"], gybe["basis"]), ("gybe", None, "sides_held"))
            self.check_phases(gybe, self.paths["USA 1"])
        # The same small turn where the fleet's courses are far apart is still not a gybe.
        self.assertEqual(self.light([(20, 90), (3, 3), (-14, 90)], half=45), [])

    def test_light_wind_wobbles_are_not_gybes(self):
        for steps in ([(26, 90), (-9, 12), (26, 90)],                     # across, but back at once
                      [(40, 90), (22, 3), (6, 90)],                       # never crosses
                      [(16, 90), (2, 6), (-6, 90)],                       # crosses, but turns too little
                      [(26, 90), (6, 3), (-14, 15)],                      # too near the end of the run to say
                      [(20, 90), *[(-14, 3), (16, 3)] * 8, (20, 60)]):    # swings about without holding a side
            self.assertEqual([m for m in self.light(steps) if m["type"] == "gybe"], [], steps)

    def beat(self, *middle):
        """USA 1's turns on a beat that begins on 45 deg, after checking their phases and that sides alternate."""
        steps, times = voyage([(45, 3, 120), *middle])
        found = [m for m in self.race(steps, times) if m["leg"] == 1 and m["type"] != "mark_rounding"]
        for m in found:
            self.check_phases(m, self.paths["USA 1"])
        for a, b in zip(found, found[1:]):
            self.assertLessEqual(a["end_us"], b["start_us"])
            if a["type"] == b["type"] == "tack":
                self.assertLess(a["course_change_deg"] * b["course_change_deg"], 0)
        return found

    def test_slow_or_shallow_gybe_counts_when_both_sides_are_held(self):
        gentle = [(225 - 6 * k, 6, 3) for k in range(1, 15)]                   # 2 deg/s, under the usual rate
        for run, basis in (([(225, 6, 90), *gentle, (135, 6, 90)], None),
                           ([(225, 6, 90), (200, 5, 3), (172, 5, 60), (135, 6, 60)], "sides_held")):   # out of it almost dead downwind
            found = self.race(*voyage(run_steps=run))
            gybe, = [m for m in found if m["leg"] == 2 and m["type"] == "gybe"]
            self.assertEqual((gybe["reason"], gybe.get("basis")), (None, basis))
            self.check_phases(gybe, self.paths["USA 1"])

    def test_slow_gybe_across_a_break_stays_unresolved(self):
        gentle = [(225 - 7.8 * k, 6, 3) for k in range(1, 12)]
        steps, times = voyage(run_steps=[(225, 6, 90), *gentle, (135, 6, 90)])
        found = [m for m in self.race(steps, times, drop=(82 + 30 + 5,)) if m["leg"] == 2]
        self.assertEqual([(m["type"], m["phases"]) for m in found], [("unresolved_turn", None)])

    def test_slow_bends_without_two_held_sides_are_not_gybes(self):
        out, back = [(225 - 6 * k, 6, 3) for k in range(1, 10)], [(171 + 6 * k, 6, 3) for k in range(1, 10)]
        for run in ([(225, 6, 90), *out[:7], (183, 6, 90)],                     # never crosses
                    [(225, 6, 90), *out, *back, (225, 6, 90)]):                 # crosses and comes straight back
            self.assertNotIn("gybe", [m["type"] for m in self.race(*voyage(run_steps=run))])

    def test_untidy_tack_counts_once(self):
        for middle in ([(0, 1, 3), (260, 1, 9)],                                # falls off too far before it gets going
                       [(330, 1, 3), (240, 1, 3), (270, 1.5, 3), (300, 2, 3)]):  # and comes back up in one go
            tacks = [m for m in self.beat(*middle, (315, 3, 114)) if m["type"] == "tack"]
            self.assertEqual([m["basis"] for m in tacks], ["sides_held"])

    def test_tack_straight_after_a_full_circle(self):
        circle = [(45 - 90 * k, 1.5, 3) for k in range(1, 5)]
        found = self.beat(*circle, (45, 2.8, 18), (0, 1, 3), (315, 3, 114))
        self.assertEqual([m["type"] for m in found], ["unclassified_turn", "tack"])
        self.assertAlmostEqual(found[-1]["course_change_deg"], -90, places=3)
        self.assertNotIn("tack", [m["type"] for m in self.beat(*circle, (45, 3, 120))])     # the circle alone

    def test_tack_and_back_again_are_two(self):
        found = self.beat((0, 1, 3), (321, 2.5, 3), (314, 3, 3), (327, 3, 3), (318, 3, 3), (323, 3, 3), (0, 1, 3), (45, 3, 90))
        self.assertEqual([m["type"] for m in found], ["tack", "tack"])

    def test_limits_shrink_only_between_close_courses(self):
        scale = lambda a, b: limit_scale(dict(modes_deg=[a, b]), self.cfg)
        self.assertEqual([scale(350, 65), scale(100, 200), limit_scale(dict(modes_deg=None), self.cfg)], [1, 1, 1])
        self.assertAlmostEqual(scale(330, 20), 50 / 75)

    def test_turns_accumulate_through_north(self):
        run = supported_runs(track([(20, 3, 60), (340, 3, 3), (300, 3, 60)]), 0, 200 * SEC, self.cfg)[0][0]
        turn, = find_turns(run, self.cfg, self.cfg["turn_rate_deg_s"])
        self.assertAlmostEqual(turn["after"] - turn["before"], -80, places=6)

    def test_result_is_repeatable_and_checks_its_inputs(self):
        self.race()
        first = json.dumps(self.result)
        self.race()
        self.assertEqual(first, json.dumps(self.result))
        steps, times = voyage()
        g = event_graph(self.paths, {s: times for s in self.paths})
        with self.assertRaises(ValueError):
            analyse(g, {**self.paths, "USA 1": track(steps[:-1])}, self.cfg)
        with self.assertRaises(ValueError):
            analyse({**g, "schema_version": "other"}, self.paths, self.cfg)

    def test_config_rejects_bad_values(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            for change in ({"turn_rate_deg_s": 0}, {"turn_rate_deg_s": True}, {"turn_rate_edges": 2.5},
                           {"execution_margin_fraction": .5}, {"narrow_held_share": .5},
                           {"narrow_weaker_side_deg": 20}, {"full_limits_separation_deg": 200}, {"extra": 1}, {"schema_version": "x"}):
                p.write_text(json.dumps({**self.cfg, **change}))
                with self.assertRaises(ValueError):
                    read_config(p)


if __name__ == "__main__":
    unittest.main()
