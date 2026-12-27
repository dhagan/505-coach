"""A made-up race that is not Race 1, built end to end by the one command."""
import contextlib
import csv
import gzip
import hashlib
import io
import json
from datetime import datetime, timedelta, timezone
from html import escape
from math import cos, radians
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from coach import cohorts, pipeline, race, races, split_check
from coach.due import due as due_races
from coach.course_context import extract, first_mark
from coach.gate import nomination_for
from coach.legs import full_course
from coach.viewer import home

EVENT, NAME = "Testville Open 2030", "Race 12"
T0 = datetime(2030, 5, 4, 10, 0, tzinfo=timezone.utc)
LAT, LON = 40.0, -70.0
SPEED = 4.0
# Three legs, no "Mark 1", and a first mark with its own name.
ROUTE = [("Start", ["Committee Vessel", "PIN"]), ("Top", ["Top"]), ("Bottom", ["Bottom"]), ("Finish", ["Fin A", "Fin B"])]
FIXED = {"Committee Vessel": (0, 0), "Top": (0, 600), "Bottom": (0, 100), "Fin A": (-40, 500), "Fin B": (40, 500)}


def stamp(s):
    return (T0 + timedelta(seconds=s)).isoformat().replace("+00:00", "Z")


def place(x, y):
    return LAT + y / 111195, LON + x / (111195 * cos(radians(LAT)))


def along(points, start, speed, t):
    """Position on a straight-line path at time t, standing still before and after it."""
    left = max(0.0, (t - start) * speed)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5
        if left <= d:
            return x0 + (x1 - x0) * left / d, y0 + (y1 - y0) * left / d
        left -= d
    return points[-1]


def guard(t):
    """Passes the limit mark as the signal goes, then runs out, stops and comes back."""
    return along([(-120, -4), (200, -4), (201, -4), (0, -4)], -30, SPEED, t) if t < 50 else (
        (200, -4) if t < 140 else along([(200, -4), (0, -4)], 140, SPEED, t))


def course(event=EVENT, name=NAME, signal=0):
    ids = {m: f"mark-{m}" for m in (*FIXED, "PIN")}
    items = [dict(uuid=f"c{i}", name=n, hasTwoPoints=len(m) == 2, positionedItems=[dict(name=x) for x in m])
             for i, (n, m) in enumerate(ROUTE)]
    times = range(-120, 601, 3)

    def positions(m):
        where = guard if m == "PIN" else lambda t: FIXED[m]
        return [dict(timestamp=int((T0 + timedelta(seconds=t)).timestamp() * 1000), latitude=p[0], longitude=p[1])
                for t in times for p in [place(*where(t))]]
    return dict(captured_at_utc="x", viewer_url="x", source="made up", viewer_mark_positions=[
        dict(map_uuid="m", item_uuid=ids[m], name=m, is_static=False, positions=positions(m)) for m in ids],
        metadata=dict(eventName=event, raceName=name, raceId=f"id-{name}", status="UNOFFICIAL",
                      raceStartTime=stamp(signal), raceTrackingStartTime=stamp(-120), raceTrackingEndTime=stamp(600),
                      mapItems=items, raceDefaultRouteUUID="r",
                      routes=dict(r=dict(control_points=[f"c{i}" for i in range(len(ROUTE))]))))


def write_track(folder, sail, k, event=EVENT, name=NAME):
    path = [(20 * k, -40), (20 * k - 10, 30), (6 * k, 600), (6 * k, 100), (4 * k, 620)]
    dots = []
    for t in range(-60, 501, 3):
        lat, lon = place(*along(path, 5 * k, SPEED, t))
        dots.append(f"<Placemark><TimeStamp><when>{stamp(t)}</when></TimeStamp><Point>"
                    f"<coordinates>{lon:.7f},{lat:.7f},0</coordinates></Point></Placemark>")
    title = escape(f"Event: {event}, Race: {name}")
    xml = (f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>{title}</name><Folder>'
           f"<name>{sail} - Made Up</name>{''.join(dots)}</Folder></Document></kml>")
    (folder / f"{sail.replace(' ', '-')}.kml.gz").write_bytes(gzip.compress(xml.encode(), mtime=0))


class RaceCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.tracks = self.base / "race12-fleet"
        self.tracks.mkdir()
        for k, sail in enumerate(("USA 9252", "GER 2", "GBR 3", "AUS 4", "SWE 5"), 1):
            write_track(self.tracks, sail, k)
        (self.base / "race12-course").mkdir()
        self.course = self.base / "race12-course" / "course.json"
        self.course.write_text(json.dumps(course()))

    def root(self):
        """A copy of the program, so nothing is written into the real private folder."""
        root = self.base / "app"
        for d in ("coach", "config", "data"):
            shutil.copytree(pipeline.ROOT / d, root / d, ignore=shutil.ignore_patterns("__pycache__"))
        return root


class BuildTest(RaceCase):
    def test_whole_race_without_results_splits_or_manifest(self):
        root, said = self.root(), []
        self.assertEqual(race.find_course(self.tracks), self.course)
        record, shown = race.build(self.tracks, self.course, root, said.append)
        self.assertEqual(record["missing"], [], said)
        self.assertEqual({s["name"] for s in record["stages"] if s["status"] != "current"}, {"split_check"})
        folder = root / ".private" / "races" / "testville-open-2030-race-12"
        self.assertEqual(shown, folder / "results.html")
        read = lambda name: json.loads((folder / name).read_text())
        self.assertEqual(read("course-window.json")["first_mark_name"], "Top")
        graph = read("legs.json")
        self.assertEqual([n["name"] for n in graph["nodes"] if n["type"] == "control_point"], [n for n, _ in ROUTE])
        self.assertIsNone(graph["provenance"]["course_source"]["repo"])       # nothing vouches for this file
        made = read("cohorts.json")
        self.assertEqual([m["sail"] for m in made["race"]], ["USA 9252", "GER 2", "GBR 3", "AUS 4", "SWE 5"])
        self.assertEqual({m["race_rank"] for m in made["results"]}, {None})
        self.assertEqual(made["overall"], [])
        page = shown.read_text(encoding="utf-8")
        self.assertIn("Race 12 (result not published, order by GPS)", page)
        self.assertIn("not published (1 by GPS)", page)
        self.assertTrue(any("manifest.csv" in n for n in record["notes"]))
        self.assertGreater(record["total_s"], 0)
        self.assertIn("Race 12", home([(root, "main")]))
        self.assertIn('/0/.private/races/testville-open-2030-race-12/results.html"', home([(root, "main")]))

    def test_no_course_file_still_gives_a_replay(self):
        root = self.root()
        record, shown = race.build(self.tracks, None, root, lambda line: None)
        self.assertIsNone(record["page"])
        self.assertEqual(shown.name, "replay.html")
        self.assertTrue(any("no course file" in n for n in record["notes"]))

    def test_impossible_start_time_is_reported_not_repaired(self):
        root = self.root()
        self.course.write_text(json.dumps(course(signal=200000)))
        record, shown = race.build(self.tracks, self.course, root, lambda line: None)
        self.assertIsNone(record["page"])
        self.assertEqual(shown.name, "replay.html")
        said = []
        race.report(record, shown, said.append)
        self.assertIn("start time is outside the time the boats were tracked", "\n".join(said))
        self.assertFalse((root / ".private/races/testville-open-2030-race-12/results.html").exists())


def weather(folder, day="2030-05-04"):
    """Two made-up wind stations and two tide models for one day."""
    folder.mkdir(parents=True, exist_ok=True)
    clock = lambda step: [f"{day}T{9 + m // 60:02d}:{m % 60:02d}:00Z" for m in range(0, 180, step)]
    base = dict(schema_version="environment-observations-1", source=dict(repo="made up"))
    for name, east, speed in (("Pier", 2000, 10.0), ("Fort", 9000, 12.0)):
        lat, lon = place(east, 0)
        (folder / f"{name}.json").write_text(json.dumps(dict(
            base, kind="measured_station_wind", station=name, latitude_deg=lat, longitude_deg=lon,
            rows=[dict(row_number=i, utc=t, speed_kn=speed, direction_from_deg=2.0, null_reason=None)
                  for i, t in enumerate(clock(5), 2)])))
    for name in ("tide-a", "tide-b"):
        (folder / f"{name}.json").write_text(json.dumps(dict(
            base, kind="modeled_surface_current", source_metadata=dict(model=name, interval_minutes=15),
            rows=[dict(utc=t, latitude_deg=LAT + i * .005, longitude_deg=LON + j * .005, speed_kn=.5, direction_to_deg=0.0,
                       east_mps=0.0, north_mps=.2572, null_reason=None)
                  for i in range(-2, 4) for j in range(-3, 4) for t in clock(15)])))


class DebriefWiringTest(RaceCase):
    """What a normal build hands to the debrief."""

    def test_wind_tide_targets_and_habits_reach_the_debrief_and_stale_ones_never_do(self):
        root = self.root()
        folder = root / ".private" / "races" / "testville-open-2030-race-12"
        read = lambda name: json.loads((folder / name).read_text())
        rows = lambda: {r["id"]: r for r in read("debrief.json")["rows"]}
        weather(root / race.WEATHER)
        with mock.patch.dict(race.debrief.FILES, timesplit="timesplit.json"):       # any current stage gets through
            record, _ = race.build(self.tracks, self.course, root, lambda line: None)
        self.assertIn("timesplit", record["debrief_inputs"])
        self.assertEqual((folder / "habits.json").read_bytes(), (folder.parent / "habits.json").read_bytes())
        self.assertEqual(record["missing"], [])
        self.assertLessEqual(set(race.EXTRAS), set(record["debrief_inputs"]))
        self.assertLessEqual(set(race.EXTRAS), set(read("debrief.json")["artifact_hashes"]))
        self.assertEqual(read("conditions.json")["station"], "Pier")
        self.assertTrue(rows()["C1"]["answer"].startswith("Held steady: 10.0 kn"))
        for row in rows().values():
            for e in row["evidence"]:
                value = read(e["artifact"])
                for key in e["pointer"].strip("/").split("/"):
                    value = value[int(key)] if isinstance(value, list) else value[key]

        # Due again only when its files are not the ones it was built from.
        due = lambda: due_races([(folder, self.tracks)], root / race.WEATHER)
        self.assertEqual(due(), [])
        weather(root / race.WEATHER, "2030-05-05")
        self.assertEqual(due(), [f"{folder.name}: its wind or tide files are new"])
        weather(root / race.WEATHER)
        self.assertEqual(due(), [])
        write_track(self.tracks, "ITA 6", 6)
        self.assertEqual(due(), [f"{folder.name}: its tracks have changed"])
        (self.tracks / "ITA-6.kml.gz").unlink()

        # Same race again with the files gone: the old answers must go too.
        shutil.rmtree(root / race.WEATHER)
        self.assertEqual(due(), [f"{folder.name}: its wind or tide files are new"])
        record, _ = race.build(self.tracks, self.course, root, lambda line: None)
        self.assertEqual(record["page"], "results.html")
        self.assertEqual(record["missing"], [])
        self.assertTrue(any("no wind or tide files" in n for n in record["notes"]))
        self.assertEqual({"conditions", "windcheck", "targets"} & set(record["debrief_inputs"]), set())
        self.assertFalse((folder / "conditions.json").exists())
        self.assertEqual(rows()["C1"]["how_sure"], "Not enough data")
        self.assertEqual(due(), [])                             # built without wind, and there still is none

        # No comparison across races this time: neither the copy here nor the one above may be used.
        with mock.patch.object(race, "compare_races", return_value=(None, "Across your races: broken")):
            record, _ = race.build(self.tracks, self.course, root, lambda line: None)
        self.assertTrue((folder.parent / "habits.json").exists())
        self.assertFalse((folder / "habits.json").exists())
        self.assertNotIn("habits", record["debrief_inputs"])

        # Another day's files, then a damaged one, from a folder given by hand.
        elsewhere = self.base / "weather"
        weather(elsewhere, "2030-05-05")
        (elsewhere / "bad.json").write_text("{")
        record, _ = race.build(self.tracks, self.course, root, lambda line: None, environment=elsewhere)
        self.assertEqual(record["page"], "results.html")
        self.assertTrue(any("cover this race" in n for n in record["notes"]))
        self.assertTrue(any("bad.json" in n for n in record["notes"]))
        self.assertFalse((folder / "targets.json").exists())

    def test_a_failure_in_one_part_is_named_and_the_rest_is_kept(self):
        folder = self.base / "race"
        folder.mkdir()
        for name in ("conditions", "targets"):
            (folder / f"{name}.json").write_text("old")
        made, notes, problems = race.debrief_extras(dict(folder=folder, id="r"), set(), self.base / "none", self.base / "gone.json")
        self.assertEqual(made, set())
        self.assertIn("Habits in the debrief", problems[0])
        self.assertEqual(list(folder.iterdir()), [])


class PrepareTest(RaceCase):
    def stop(self, *args):
        with self.assertRaises(race.Stop) as caught:
            race.prepare(*args, self.base / "out")
        return str(caught.exception)

    def test_plain_messages_for_missing_or_wrong_files(self):
        self.assertIn("no folder", self.stop(self.base / "nowhere", None))
        (self.base / "empty").mkdir()
        self.assertIn("USA-9252.kml.gz", self.stop(self.base / "empty", None))
        self.assertIn("no course file", self.stop(self.tracks, self.base / "gone.json"))
        self.course.write_text("{}")
        self.assertIn("not a course file", self.stop(self.tracks, self.course))
        self.course.write_text(json.dumps(course(name="Race 13")))
        self.assertIn("different races", self.stop(self.tracks, self.course))
        write_track(self.tracks, "ITA 6", 6, name="Race 13")
        self.assertIn("mixes tracks", self.stop(self.tracks, None))

    def test_manifest_is_kept_and_absent_boats_are_named(self):
        rows, skipped = race.make_manifest(self.tracks)
        self.assertEqual((len(rows), skipped), (5, []))
        with (self.tracks / "manifest.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        original = (self.tracks / "manifest.csv").read_bytes()
        made = race.prepare(self.tracks, None, self.base / "out")
        copy = made["folder"] / "inputs" / "manifest.csv"
        self.assertEqual(copy.read_bytes(), original.replace(b"\r\n", b"\n"))
        (self.tracks / "SWE-5.kml.gz").unlink()
        write_track(self.tracks, "ITA 6", 6)
        made = race.prepare(self.tracks, None, self.base / "out")
        self.assertEqual(made["boats"], 4)
        self.assertIn("SWE-5", " ".join(made["notes"]))
        self.assertIn("ITA-6", " ".join(made["notes"]))

    def test_a_damaged_track_is_named_and_the_folder_can_be_chosen(self):
        rows, _ = race.make_manifest(self.tracks)
        with (self.tracks / "manifest.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        self.assertEqual(race.prepare(self.tracks, None, self.base / "out", folder=self.base / "my-race-12")["folder"].name, "my-race-12")
        good = (self.tracks / "GER-2.kml.gz").read_bytes()
        other = gzip.compress(gzip.decompress((self.tracks / "GBR-3.kml.gz").read_bytes()).replace(b"Race 12", b"Race 13"))
        for name, raw in (("cut off", good[:len(good) // 2]), ("not a track", b"broken"), ("empty", b""), ("another race's", other)):
            with self.subTest(name):
                (self.tracks / "GER-2.kml.gz").write_bytes(raw)
                made = race.prepare(self.tracks, None, self.base / "out")
                self.assertEqual((made["boats"], made["left_out"]), (4, ["GER 2"]))
                self.assertIn("Left out, damaged or not the file that was downloaded: GER-2.kml.gz", made["notes"])
                self.assertNotIn("GER", (made["folder"] / "inputs" / "manifest.csv").read_text())
        (self.tracks / "GER-2.kml.gz").write_bytes(good)
        self.assertEqual(race.prepare(self.tracks, None, self.base / "out")["left_out"], [])

    def test_the_race_stops_without_our_boat_the_gate_boat_or_enough_others(self):
        with self.assertRaisesRegex(race.Stop, "our own boat, USA 9252, is damaged"):
            (self.tracks / "USA-9252.kml.gz").write_bytes(b"broken")
            race.prepare(self.tracks, None, self.base / "out")
        self.assertEqual(race.prepare(self.tracks, None, self.base / "out", boat="GER 2")["left_out"], ["USA 9252"])
        with self.assertRaisesRegex(race.Stop, "the gate boat, USA 9252, is damaged"):
            race.prepare(self.tracks, None, self.base / "out", boat="GER 2", gate_boat="USA 9252")
        (self.tracks / "GBR-3.kml.gz").write_bytes(b"broken")
        with self.assertRaisesRegex(race.Stop, "Too many tracks are damaged for a fair comparison: 2 of 5 .GBR 3, USA 9252."):
            race.prepare(self.tracks, None, self.base / "out", boat="GER 2")

    def test_how_many_may_be_damaged(self):
        bad = [f"GER {n}" for n in range(1, 9)]
        race.check_damaged(bad[:7], 80, {})                      # ten leaders, and three of them needed
        with self.assertRaisesRegex(race.Stop, "8 of 88"):
            race.check_damaged(bad, 80, {})
        race.check_damaged(bad[:1], 4, {})                       # a small fleet needs us and three others
        with self.assertRaisesRegex(race.Stop, "1 of 4"):
            race.check_damaged(bad[:1], 3, {})

    def test_unreadable_track_is_named_when_there_is_no_manifest(self):
        (self.tracks / "GBR-7.kml.gz").write_bytes(b"broken")
        (self.tracks / "notes.kml.gz").write_bytes(gzip.compress(b"<a/>"))
        made = race.prepare(self.tracks, None, self.base / "out")
        self.assertEqual(made["boats"], 5)
        self.assertIn("GBR-7.kml.gz, notes.kml.gz", " ".join(made["notes"]))

    def test_says_what_could_not_be_told(self):
        leg = lambda n, kind, status="unsupported": dict(leg=n, kind=kind, shift=dict(status=status))
        self.assertIn("No leg could be told apart", race.unanswered(dict(legs=[leg(1, None)]))[0])
        self.assertIn("not known on leg 1:", race.unanswered(dict(legs=[leg(1, "beat"), leg(2, "run"), leg(3, "beat", "supported")]))[0])
        self.assertEqual(len(race.unanswered(dict(legs=[leg(1, "run")]))), 1)
        self.assertEqual(race.unanswered(dict(legs=[leg(1, "beat", "supported")])), [])

    def test_says_when_the_first_leg_was_taken_as_upwind(self):
        legs = lambda *basis: dict(leg_references=[dict(label_basis=b) for b in basis])
        self.assertEqual(race.assumed_beat(legs("speed", None)), [])
        self.assertIn("leg 1 as upwind", race.assumed_beat(legs("gate start", None))[0])

    def test_warns_when_a_mark_time_is_far_from_the_viewers(self):
        row = lambda name, worst: dict(name=name, max_absolute_s=worst)
        self.assertEqual(race.disagreements(dict(controls=[row("Mark 1", 9), row("Finish", None)])), [])
        self.assertIn("at: Gate 3.", race.disagreements(dict(controls=[row("Mark 1", 9), row("Gate 3", 3890)]))[0])

    def test_command_stops_without_a_traceback(self):
        with mock.patch("sys.argv", ["race", str(self.base / "nowhere")]), \
                mock.patch("sys.stdout", mock.Mock()), self.assertRaises(SystemExit) as caught:
            race.main()
        self.assertIn("no folder", str(caught.exception))


class ConfigurationTest(unittest.TestCase):
    def test_known_course_must_match_its_pinned_file(self):
        raw = json.dumps(course(), indent=1).encode()
        known = [dict(course_repository="r", course_commit="c", races=[
            dict(id="x", race=NAME, race_id=f"id-{NAME}", course_path="p", course_blob=races.blob(raw))])]
        self.assertEqual(races.source_of(raw, known)["path"], "p")
        self.assertEqual(races.canonical(raw.replace(b"\n", b"\r\n"), known), raw)
        with self.assertRaises(ValueError):
            races.canonical(raw + b" ", known)
        changed = races.source_of(raw + b" ", known)
        with self.assertRaises(ValueError):
            extract(raw + b" ", **changed, names=("PIN",))
        self.assertEqual(races.source_of(raw, [])["repo"], None)

    def test_registry_covers_ten_races_and_race1_is_unchanged(self):
        event, = races.read_registry()
        self.assertEqual([r["race"] for r in event["races"]], [f"Race {n}" for n in range(1, 11)])
        by_name = {s.name: s for s in pipeline.RACE1}
        self.assertEqual(by_name["fleet_inventory"].args[-1],
                         "Event: 505 WORLD CHAMPIONSHIPS HAYLING ISLAND 2026, Race: Race 1")
        self.assertEqual(by_name["cohorts"].args[-2:], ("--results-status", "provisional"))
        self.assertEqual(by_name["cohorts"].upstream, ("fleet_inventory",))
        self.assertEqual(by_name["legs"].inputs["course"].path, "course-r1-original.json")
        self.assertIn("config/races.json", by_name["places"].configs)

    def test_stage_list_follows_what_is_published(self):
        results = dict(file="a.csv", aliases=None, source="s", as_of="t", status="final")
        pick = lambda *a: next(s for s in pipeline.race_stages("t", *a) if s.name == "cohorts")
        self.assertIn("r3_score", pick(results, "r3_score").args)
        self.assertEqual(pick(results).upstream, ("fleet_inventory", "legs"))
        self.assertEqual((pick().args[0], pick().inputs), ("-", {}))
        self.assertNotIn("--finish-order", pick(None, None, False).args)
        for s in pipeline.race_stages("t"):
            self.assertEqual(s.docs, ())

    def test_first_mark_and_route_come_from_the_course(self):
        raw = json.dumps(course()).encode()
        window, controls = full_course(raw)
        self.assertEqual((window["first_mark_name"], first_mark(raw), len(controls)), ("Top", "Top", 4))
        self.assertEqual(nomination_for("Practice")["status"], "appointment_unknown")
        self.assertEqual(nomination_for("Race 4")["status"], "unavailable")

    def test_split_tables_must_be_for_this_course(self):
        graph = dict(nodes=[dict(type="control_point", name=n) for n, _ in ROUTE])
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for i, (n, _) in enumerate(ROUTE):
                paths.append(Path(d) / f"0{i}.csv")
                paths[-1].write_text(f"MapItem: {n}  ({i}/3)\n505\n")
            self.assertEqual(split_check.course_tables(graph, paths), paths[1:])
            with self.assertRaises(ValueError):
                split_check.course_tables(graph, [paths[0], paths[2]])
            paths[3].write_text("MapItem: Finish  (3/4)\n505\n")
            with self.assertRaises(ValueError):
                split_check.course_tables(graph, paths)


class LeftOutTest(unittest.TestCase):
    def test_the_line_names_the_boat_as_published_and_its_place(self):
        results = [dict(sail="SUI 2", race_rank=3), dict(sail="USA 1", race_rank=1)]
        rows = cohorts.left_out_rows(["CHE 2", "GBR 3"], results, {"SUI 2": "CHE 2"})
        self.assertEqual(cohorts.left_out_line(dict(left_out=rows)),
                         "Left out, no good track: SUI 2 (place 3), GBR 3. Not in any comparison or GPS place.")
        self.assertEqual(cohorts.left_out_line({}), "")


class UnpublishedTest(unittest.TestCase):
    def test_gps_order_never_becomes_a_published_rank(self):
        tracks = [dict(sail=s, state="verified_nonempty", quality=dict(supported_edges=5))
                  for s in ("USA 1", "CHE 2", "GBR 3")]
        listed = [dict(sail=s, overall_rank=i) for i, s in enumerate(("SUI 2", "USA 1", "FRA 9"), 1)]
        made = cohorts.unpublished(listed, dict(tracks=tracks), {"SUI 2": "CHE 2", "FRA 9": "FRA 8"},
                                   ["GBR 3", "CHE 2"], subject="USA 1", race_size=15, overall_size=2)
        self.assertEqual([m["sail"] for m in made["race"]], ["GBR 3", "SUI 2"])
        self.assertEqual([m["sail"] for m in made["overall"]], ["SUI 2", "USA 1"])
        by = {m["sail"]: m for m in made["results"]}
        self.assertEqual({m["race_rank"] for m in made["results"]}, {None})
        self.assertEqual(by["USA 1"]["score_raw"], "not published")
        self.assertEqual((by["FRA 9"]["track_state"], by["GBR 3"]["overall_rank"]), ("no_matching_track", None))
        self.assertIn("first 2 boats", made["notes"][0])
        with self.assertRaises(ValueError):
            cohorts.unpublished([], dict(tracks=tracks), {}, None, subject="USA 7", race_size=15, overall_size=15)

    def test_lone_finish_crossing_is_not_a_finish(self):
        nodes = [dict(type="control_point", index=i) for i in range(3)]
        for sail, at, status in (("A 1", 9, "candidate"), ("B 2", 5, "candidate"), ("C 3", 1, "isolated"), ("D 4", None, "unresolved")):
            nodes += [dict(type="boat", id=f"R/{sail}", sail=sail),
                      dict(type="boundary_event", id=f"R/{sail}/event/2", control=2, status=status, utc_us=at)]
        self.assertEqual(cohorts.finish_order(dict(nodes=nodes)), ["B 2", "A 1"])

    def test_boat_missed_at_two_marks_did_not_finish(self):
        nodes = [dict(type="control_point", index=i) for i in range(5)]
        for sail, seen in (("A 1", "uccuc"), ("B 2", "cuucc"), ("C 3", "cuicc")):
            nodes.append(dict(type="boat", id=f"R/{sail}", sail=sail))
            nodes += [dict(type="boundary_event", id=f"R/{sail}/event/{i}", control=i, utc_us=i,
                           status=dict(u="unresolved", c="candidate", i="isolated")[s]) for i, s in enumerate(seen)]
        self.assertEqual(cohorts.finish_order(dict(nodes=nodes)), ["A 1"])


if __name__ == "__main__":
    unittest.main()
