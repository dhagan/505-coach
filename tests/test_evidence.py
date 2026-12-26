"""Evidence pointers followed to made-up tracks."""
import contextlib
import copy
import gzip
import hashlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from coach import debrief, evidence

T0 = datetime(2020, 1, 1, tzinfo=timezone.utc)
SEC = 1_000_000


def us(s):
    return round((T0.timestamp() + s) * SEC)


def write_track(path, seconds):
    points = "".join(
        f"<Placemark><TimeStamp><when>{(T0 + timedelta(seconds=s)).isoformat().replace('+00:00', 'Z')}</when></TimeStamp>"
        f"<Point><coordinates>{s * 1e-5:.6f},0</coordinates></Point></Placemark>" for s in seconds)
    raw = gzip.compress(f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document>{points}</Document></kml>'.encode(), mtime=0)
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


class EvidenceTest(unittest.TestCase):
    """USA 1 sails 0-100 s, silent 40-80 s; GER 2 is complete. One point each 10 s."""
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder, self.tracks = Path(tmp.name) / "race", Path(tmp.name) / "tracks"
        self.folder.mkdir()
        self.tracks.mkdir()
        self.seconds = [0, 10, 20, 30, 40, 80, 90, 100]
        self.ours = write_track(self.tracks / "USA-1.kml.gz", self.seconds)
        self.other = write_track(self.tracks / "GER-2.kml.gz", range(0, 101, 10))
        self.inventory = dict(tracks=[dict(sail="USA 1", source_file="USA-1.kml.gz", file_sha256=self.ours),
                                      dict(sail="GER 2", source_file="GER-2.kml.gz", file_sha256=self.other)])
        self.made = dict(inventory_sha256=self.digest(self.inventory))

    @staticmethod
    def digest(value):
        return hashlib.sha256(json.dumps(value).encode()).hexdigest()

    def tracer(self, **data):
        data = {k: dict(dict(provenance=self.made), **v) for k, v in data.items()}
        return evidence.Tracer(data, {k: self.digest(v) for k, v in data.items()}, self.inventory,
                               self.digest(self.inventory), self.tracks)

    def turn(self, change=None, **fields):
        """The state and reason for one turn row of ours."""
        row = dict(sail="USA 1", source_id=self.ours, status="measured", start_us=us(10), end_us=us(30), ordinals=[1, 3])
        row.update(fields)
        for k in change or ():
            del row[k]
        return self.follow("turncost", "/turns/0", turncost=dict(turns=[row]))

    def follow(self, name, pointer, **data):
        out = self.tracer(**data).trace(dict(artifact=name + ".json", pointer=pointer))
        return out["state"], out.get("reason"), out

    def test_a_supported_interval_is_traced_to_its_points(self):
        state, _, out = self.turn(lost_m=4.0)
        self.assertEqual(state, "traced")
        self.assertEqual((out["source_id"], out["ordinals"], out["interval_us"], out["coverage"]),
                         (self.ours, [1, 3], [us(10), us(30)], 1.0))
        self.assertIn("metres", out["units"])

    def test_missing_rows_and_bad_pointers_are_broken(self):
        for pointer in ("/turns/7", "/turns/-1", "/turns/00", "/other/0", "turns/0", "", None):
            self.assertEqual(self.follow("turncost", pointer, turncost=dict(turns=[{}]))[0], "broken", pointer)
        self.assertEqual(self.follow("start", "/starts/0", turncost=dict(turns=[]))[:2], ("broken", "artifact does not exist"))

    def test_the_track_hash_must_be_that_boats(self):
        for wrong in (self.other, "0" * 64):
            self.assertIn("source_id is not", self.turn(source_id=wrong)[1])
        self.assertIn("not in the track inventory", self.turn(sail="FRA 9")[1])
        write_track(self.tracks / "USA-1.kml.gz", [0, 10, 20, 30])
        self.assertIn("changed since", self.turn()[1])
        (self.tracks / "USA-1.kml.gz").unlink()
        self.assertIn("file is missing", self.turn()[1])

    def test_points_and_times_must_exist_in_the_track(self):
        self.assertIn("ordinal is not", self.turn(ordinals=[1, 99])[1])
        self.assertIn("outside the original track", self.turn(end_us=us(101))[1])
        self.assertIn("do not match", self.turn(ordinals=[6, 7])[1])
        self.assertIn("ends before", self.turn(change=["ordinals"], start_us=us(30), end_us=us(10))[1])

    def test_a_measured_row_may_not_cross_a_gap(self):
        across = dict(start_us=us(30), end_us=us(90), ordinals=[3, 6])
        self.assertIn("across a GPS gap", self.turn(**across)[1])
        self.assertIn("across a GPS gap", self.turn(window_us=[us(10), us(90)])[1])
        # Up to the gap's edge is fine, and so is a row that says why it was not measured.
        self.assertEqual(self.turn(start_us=us(30), end_us=us(40), ordinals=[3, 4])[0], "traced")
        self.assertEqual(self.turn(status="unknown", reason="GPS gap", **across)[0], "traced")
        self.assertEqual(self.turn(supported_fraction=1 / 3, **across)[2].get("gaps_left_out"), 1)
        self.assertIn("wrong share", self.turn(supported_fraction=.9, **across)[1])

    def test_single_times_inside_a_gap_are_broken(self):
        places = lambda t: self.follow("places", "/mark_places/0", places=dict(
            mark_places=[dict(sail="USA 1", source_id=self.ours, utc_us=t)]))
        self.assertEqual(places(us(25))[0], "traced")
        self.assertEqual(places(us(80))[0], "traced")
        self.assertIn("inside a GPS gap", places(us(60))[1])
        ladder = dict(boat_legs=[dict(sail="USA 1", source_id=self.ours, ladder_us=[None, us(5), us(60)])])
        self.assertIn("inside a GPS gap", self.follow("places", "/boat_legs/0", places=ladder)[1])

    def test_incomplete_rows_name_every_missing_field(self):
        self.assertEqual(self.turn(change=["source_id"])[:2], ("incomplete", "source_id"))
        self.assertEqual(self.turn(change=["source_id", "ordinals", "start_us", "end_us"])[:2],
                         ("incomplete", "source_id, point ordinals or times"))
        self.assertEqual(self.follow("turncost", "/turns/0", turncost=dict(provenance={}, turns=[{}]))[1],
                         "artifact source hashes, sail, source_id, point ordinals or times")

    def test_a_row_inside_a_row_keeps_its_boat(self):
        start = dict(starts=[dict(sail="USA 1", source_id=self.ours, start_us=us(12), ordinals=[1, 2], after=[dict(seconds=60)])])
        self.assertEqual(self.follow("start", "/starts/0/after/0", start=start)[0], "traced")

    def test_artifacts_made_from_other_files_are_broken(self):
        self.made["inventory_sha256"] = "0" * 64
        self.assertIn("made from a different file: inventory_sha256", self.turn()[1])

    def test_a_target_is_followed_through_its_samples(self):
        row = dict(race="r1", sail="USA 1", source_id=self.ours, start_us=us(10), end_us=us(30), ordinals=[1, 3])
        far = dict(row, race="r2", sail="FRA 3")
        races = self.folder.parent
        (races / "r2").mkdir()
        (races / "r2" / "legs.json").write_text("{}")
        legs = dict(provenance=self.made, nodes=[])
        made = dict(races=dict(r1=dict(legs_sha256=self.digest(legs)), r2=dict(legs_sha256=hashlib.sha256(b"{}").hexdigest())))

        def follow(indexes, samples=(row, far), habits=races / "habits.json"):
            data = dict(legs=legs, targets=dict(provenance=dict(made, **self.made), samples=list(samples), bands=[dict(sample_indexes=indexes)]))
            tracer = evidence.Tracer(data, {k: self.digest(v) for k, v in data.items()}, self.inventory, self.digest(self.inventory), self.tracks, habits)
            out = tracer.trace(dict(artifact="targets.json", pointer="/bands/0"))
            return out["state"], out.get("reason")
        self.assertEqual(follow([0]), ("traced", None))
        self.assertEqual(follow([0, 1]), ("across", None))
        self.assertEqual(follow([]), ("incomplete", "any sailing behind it"))
        self.assertEqual(follow([7])[0], "broken")
        self.assertEqual(follow([1], habits=None)[0], "incomplete")
        self.assertIn("across a GPS gap", follow([0], [dict(row, start_us=us(30), end_us=us(90), ordinals=[3, 6])])[1])
        (races / "r2" / "legs.json").write_text("[]")
        self.assertIn("changed since", follow([0, 1])[1])

    def test_a_model_figure_names_a_file_the_artifact_was_made_from(self):
        def state(file):
            made = dict(provenance=dict(files_sha256={"tide.json": "x"}), beats=[dict(tide=dict(models=[dict(file=file, speed_kn=1)]))])
            return self.follow("conditions", "/beats/0/tide/models/0", conditions=made)[0]
        self.assertEqual(state("tide.json"), "station")
        self.assertNotEqual(state("other.json"), "station")

    def graph(self, support):
        event = lambda n, s, o: dict(id=f"R/USA-1/event/{n}", type="boundary_event", utc_us=us(s), boat_ordinals=o)
        return dict(nodes=[dict(id="R/course/0", type="control_point", index=0), dict(id="R/course/1", type="control_point", index=1),
                           dict(id="R/USA-1", type="boat", sail="USA 1", source_id=self.ours), event(0, 0, [0]), event(1, 100, [7]),
                           dict(id="R/USA-1/leg/1", type="leg", leg=1, supported_fraction=support)])

    def test_whole_leg_rows_rest_on_boundaries_and_state_gaps(self):
        tacks = dict(boat_legs=[dict(sail="USA 1", source_id=self.ours, leg=1, leg_id="R/USA-1/leg/1")])
        state, _, out = self.follow("tacks", "/boat_legs/0", tacks=tacks, legs=self.graph(.6))
        self.assertEqual((state, out["ordinals"], out["coverage"], out["gaps_left_out"]), ("traced", [0, 7], .6, 1))
        self.assertIn("does not state", self.follow("tacks", "/boat_legs/0", tacks=tacks, legs=self.graph(1.0))[1])
        self.assertIn("leg_id is not", self.follow("tacks", "/boat_legs/0", tacks=tacks)[1])

    def test_fleet_rows_rest_on_their_files_and_a_real_leg(self):
        made = lambda leg: dict(legs=[dict(leg=leg, paid={})])
        self.assertEqual(self.follow("courseside", "/legs/0", courseside=made(1), legs=self.graph(.6))[0], "fleet")
        self.assertIn("not in the event graph", self.follow("courseside", "/legs/0", courseside=made(9), legs=self.graph(.6))[1])
        self.assertEqual(self.follow("courseside", "/legs/0", courseside=dict(made(1), provenance={}), legs=self.graph(.6))[0], "incomplete")

    def test_a_beat_in_the_conditions_rests_on_its_files(self):
        beats = dict(beats=[dict(leg=1, turned_deg=5)])
        self.assertEqual(self.follow("conditions", "/beats/0", conditions=beats, legs=self.graph(.6))[0], "fleet")

    def test_a_beat_in_the_conditions_rests_on_its_files(self):
        beats = dict(beats=[dict(leg=1, turned_deg=5)])
        self.assertEqual(self.follow("conditions", "/beats/0", conditions=beats, legs=self.graph(.6))[0], "fleet")

    def test_comparisons_are_followed_block_by_block(self):
        block = dict(sail="USA 1", source_id=self.ours, start_us=us(0), end_us=us(30), ordinals=[0, 3])
        ask = lambda rows, use: self.follow("straightline", "/comparisons/0", straightline=dict(
            blocks=rows, comparisons=[dict(sail="USA 1", source_id=self.ours, blocks=use)]))
        self.assertEqual(ask([block], [0])[0], "traced")
        self.assertIn("not this boat's", ask([dict(block, sail="GER 2")], [0])[1])
        self.assertIn("gap", ask([dict(block, end_us=us(90), ordinals=[0, 6])], [0])[1])
        self.assertEqual(ask([block], [])[0], "incomplete")

    def test_results_lines_are_published_or_a_gps_finish(self):
        made = dict(self.made, results_source="site", results_sha256="a" * 64)
        line = lambda provenance=made, **m: self.follow("cohorts", "/results/0", legs=self.graph(.6), cohorts=dict(
            provenance=provenance, results=[dict(dict(sail="USA 1", tracker_sail="USA 1", race_rank=None), **m)]))
        self.assertEqual(line(race_rank=1)[0], "published")
        self.assertEqual(line(gps_finish=1)[2]["interval_us"], [us(100)] * 2)
        self.assertIn("not in the event graph", line(gps_finish=1, tracker_sail="FRA 9")[1])
        self.assertEqual(line(self.made, race_rank=1)[:2], ("incomplete", "results_source, results_sha256"))

    def test_station_rows_are_kept_apart_from_tracks(self):
        row = dict(file="wind.json", source=dict(path="x"), row=dict(row_number=3))
        self.assertEqual(self.follow("conditions", "/begin", conditions=dict(provenance={}, begin=row))[0], "station")

    def test_habits_rows_rest_on_unchanged_race_files(self):
        legs = json.dumps(self.graph(.6))
        (self.folder / "legs.json").write_text(legs)
        digest = hashlib.sha256(legs.encode()).hexdigest()
        path = self.folder.parent / "habits.json"

        def look(races, pointer="/measures/0", hashes=None):
            data = dict(habits=dict(measures=[{}], provenance=dict(races=races)))
            tracer = evidence.Tracer(data, hashes or dict(legs=digest), self.inventory, "", self.tracks, path)
            out = tracer.trace(dict(artifact="habits.json", pointer=pointer))
            return out["state"], out.get("reason"), out.get("races")

        self.assertEqual(look({"Race 1": dict(legs=digest)}), ("across", None, ["Race 1"]))
        self.assertIn("does not exist", look({"Race 1": dict(legs=digest)}, "/measures/1")[1])
        self.assertIn("Race 1 start has changed", look({"Race 1": dict(legs=digest, start="0")})[1])
        self.assertIn("Race 2 is not beside it", look({"Race 1": dict(legs=digest), "Race 2": dict(legs="0")})[1])
        self.assertIn("this race is not", look({"Race 1": dict(legs=digest)}, hashes=dict(legs="0"))[1])
        self.assertEqual(look({})[0], "incomplete")

    def test_check_lists_faults_and_questions(self):
        tracer = self.tracer(turncost=dict(turns=[dict(sail="USA 1")]))
        row = lambda i, sure, found: dict(id=i, how_sure=sure, how_we_know="x", evidence=found)
        pointer = dict(artifact="turncost.json", pointer="/turns/0")
        out = evidence.check(dict(artifact_hashes=dict(turncost="0"), rows=[
            row("R1", "Low", []), row("R9", "Low", [pointer]), row("E15", "Low", [pointer]),
            dict(row("E2", "Not enough data", []), how_we_know=" ")]), tracer)
        self.assertFalse(out["passed"])
        self.assertEqual(len(out["faults"]), 3)
        self.assertEqual([(p["rows"], p["count"], p["questions"]) for p in out["problems"]], [("/turns/*", 1, ["R9", "E15"])])

    def test_command_line_passes_rejects_and_saves_privately(self):
        (self.folder / "fleet_inventory.json").write_text(json.dumps(self.inventory))
        start = dict(provenance=self.made, starts=[dict(sail="USA 9252", source_id=self.ours, start_us=us(12), ordinals=[1, 2],
                                                        after_opening_s=4, order=1, boats_started=2)])
        self.inventory["tracks"][0]["sail"] = "USA 9252"

        def run(*extra):
            (self.folder / "fleet_inventory.json").write_text(json.dumps(self.inventory))
            start["provenance"] = dict(inventory_sha256=self.digest(self.inventory))
            (self.folder / "start.json").write_text(json.dumps(start))
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                code = evidence.main([str(self.folder), str(self.tracks), *extra])
            return code, said.getvalue()

        out = self.folder / "followed.json"
        self.assertEqual(run("--json", str(out)), (0, "1 pointers: 1 traced\nPASS\n"))
        self.assertIn("after_opening_s", json.loads(out.read_text())["fields"]["start"]["rows"]["starts"])
        del start["starts"][0]["source_id"]
        code, said = run()
        self.assertEqual(code, 1)
        self.assertIn("INCOMPLETE start.json#/starts/* is missing source_id (1 rows, first /starts/0; used by R2)", said)


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.documents = [(debrief.ROOT / "plan" / f).read_text(encoding="utf-8") for f in ("requirements.md", "specification.md")]

    def test_every_documented_question_is_there_once(self):
        self.assertEqual(evidence.registry_problems(debrief.questions(), *self.documents), [])

    def test_changes_are_caught(self):
        real = debrief.questions()
        worded = copy.deepcopy(real)
        worded[3]["question"] = "Something else"
        for changed, said in ((real[1:], "R1 is in the requirements but not"), (real + real[:1], "R1 appears 2 times"),
                              (real[::-1], "not in the order"), (worded, "R4 is worded differently in the requirements"),
                              (real + [dict(id="X1", question="?")], "X1 is in the registry but not")):
            self.assertIn(said, "\n".join(evidence.registry_problems(changed, *self.documents)))
        self.assertIn("C1 has 0 rows in the specification", evidence.registry_problems(
            real, self.documents[0], self.documents[1].replace("| C1 |", "| C9 |")))


if __name__ == "__main__":
    unittest.main()
