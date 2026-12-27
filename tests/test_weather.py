"""The weather step, with made-up readings."""
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest

from coach import weather
from coach.environment import race_day, utc_us


def station(day="12/07/2026", speed=10, rows=24, more=""):
    lines = [f"{day},{12 + i // 12:02d}:{i % 12 * 5:02d},{speed + i % 3},{200 + i % 5},{speed + 4}," for i in range(rows)]
    return ("DATE,TIME,WSPD,WD,GST,\n" + "\n".join(lines) + "\n" + more).encode()


class WeatherTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.drop, self.out, self.own = self.root / "drop", self.root / "out", self.root / "own.json"
        self.drop.mkdir()
        first = station("11/07/2026")
        self.listing = dict(repository="made-up", commit="none", station_positions={"Chimet": dict(latitude_deg=50, longitude_deg=-1, source_url="made-up")},
                            sources=[dict(kind="wind", local_name="Chi11Jul2026.csv", path="Chi11Jul2026.csv", git_blob_sha1=weather.git_hash(first),
                                          station="Chimet", date_local="2026-07-11", offset_minutes=60)])
        (self.drop / "Chi11Jul2026.csv").write_bytes(first)

    def run_it(self):
        return weather.prepare(self.listing, self.own, self.out, [self.drop], "2026-07-12")

    def put(self, name, raw):
        (self.drop / name).write_bytes(raw)

    def test_a_new_day_is_taken_in_and_listed_with_its_hash(self):
        self.assertEqual(self.run_it()[1:], ([], []))
        self.assertFalse(self.own.exists())
        self.put("Chi12Jul2026 (1).csv", station())                   # as a browser names a second copy
        known, new, problems = self.run_it()
        self.assertEqual((new, problems), (["Chi12Jul2026.csv"], []))
        self.assertIn(("Chimet", "2026-07-12"), known)
        listed = json.loads(self.own.read_text())["sources"][0]
        self.assertEqual(listed["git_blob_sha1"], weather.git_hash(station()))
        made = json.loads((self.out / "Chi12Jul2026.csv.normalized.json").read_text())
        self.assertEqual(made["rows"][0]["utc"], "2026-07-12T11:00:00Z")          # summer time
        self.assertEqual(made["latitude_deg"], 50)
        self.assertEqual(self.run_it()[1:], ([], []))                 # nothing new the next time

    def test_readings_are_left_alone_when_nothing_changed(self):
        self.run_it()
        file = self.out / "Chi11Jul2026.csv.normalized.json"
        before = file.stat().st_mtime_ns
        self.run_it()
        self.assertEqual(file.stat().st_mtime_ns, before)

    def test_a_changed_file_is_refused_and_the_first_copy_kept(self):
        self.put("Chi12Jul2026.csv", station())
        self.run_it()
        before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        self.put("Chi12Jul2026.csv", station(speed=20))               # one we took in ourselves
        self.put("Chi11Jul2026.csv", station("11/07/2026", 20))       # one on the checked list
        _, new, problems = self.run_it()
        self.assertEqual((new, len(problems)), ([], 2))
        self.assertTrue(all("not the same as the copy already listed" in p for p in problems))
        self.assertEqual({p.name: p.read_bytes() for p in self.out.iterdir()}, before)

    def test_a_fuller_file_takes_the_place_of_the_one_saved_at_lunch(self):
        self.put("Chi12Jul2026.csv", station(rows=14))
        self.run_it()
        made = self.out / "Chi12Jul2026.csv.normalized.json"
        lunch = made.read_bytes()
        self.put("Chi12Jul2026 (1).csv", station(rows=30))            # beside the first one, as a browser saves it
        self.assertEqual(self.run_it()[1:], (["Chi12Jul2026.csv (fuller than before)"], []))
        self.assertEqual([s["git_blob_sha1"] for s in json.loads(self.own.read_text())["sources"]], [weather.git_hash(station(rows=30))])
        self.assertEqual(len(json.loads(made.read_text())["rows"]), 30)
        self.assertNotEqual(made.read_bytes(), lunch)                 # so the races of that day are due
        fuller = made.read_bytes()
        self.assertEqual(self.run_it()[1:], ([], []))                 # the first one is still there, and no trouble
        (self.drop / "Chi12Jul2026 (1).csv").unlink()
        self.assertEqual(self.run_it()[1:], ([], []))
        self.assertEqual(made.read_bytes(), fuller)

    def test_a_fuller_file_with_another_reading_is_refused(self):
        self.put("Chi12Jul2026.csv", station(rows=14))
        self.run_it()
        made = self.out / "Chi12Jul2026.csv.normalized.json"
        lunch, listed = made.read_bytes(), self.own.read_bytes()
        changed = station(rows=30).replace(b"12:05,11,", b"12:05,12,")
        late = station(rows=30).replace(b"12/07/2026,12:05,11,201,14,\n", b"")
        for name, raw in (("a changed reading", changed), ("a reading gone", late), ("no longer", station(rows=14) + b"\n")):
            with self.subTest(name):
                self.assertNotEqual(raw, station(rows=30))
                self.put("Chi12Jul2026.csv", raw)
                _, new, problems = self.run_it()
                self.assertEqual((new, len(problems)), ([], 1))
                self.assertIn("not the same as the copy already listed", problems[0])
                self.assertEqual((made.read_bytes(), self.own.read_bytes()), (lunch, listed))
        self.put("Chi12Jul2026.csv", station(rows=14))
        self.put("Chi11Jul2026.csv", station("11/07/2026", rows=40))  # the checked list is the owner's: not even a fuller one
        self.assertEqual(len(self.run_it()[2]), 1)

    def test_what_is_refused(self):
        good = station()
        for name, raw, why in (
                ("Xyz12Jul2026.csv", good, "no known station"),
                ("Chi13Jul2026.csv", good, "date mismatch"),
                ("Chi12Jan2026.csv", station("12/01/2026"), "Summer Time"),
                ("Chi12Jul2026.csv", b"<html>not found</html>", "missing station columns"),
                ("Chi12Jul2026.csv", station(rows=3), "3 usable readings"),
                ("Chi12Jul2026.csv", station(speed=500), "over 120 kn"),
                ("Chi12Jul2026.csv", "\n".join(["DATE,TIME,WSPD,WD,GST"] + [f"12/07/2026,12:{i:02d},5,200,6" for i in range(30)]).encode(), "stuck"),
                ("Chi12Jul2026.csv", station(more="12/07/2026,12:00,5,200,6,\n"), "duplicate")):
            with self.subTest(why):
                self.put(name, raw)
                known, new, problems = self.run_it()
                self.assertEqual((new, len(known), len(problems)), ([], 1, 1))
                self.assertIn(why, problems[0])
                (self.drop / name).unlink()
        self.assertFalse(self.own.exists())

    def test_the_same_readings_under_another_station_are_refused(self):
        self.listing["station_positions"]["Cambermet"] = self.listing["station_positions"]["Chimet"]
        self.put("Cam11Jul2026.csv", station("11/07/2026"))
        self.assertIn("another name", self.run_it()[2][0])

    def test_a_listed_file_that_is_gone(self):
        self.run_it()
        (self.drop / "Chi11Jul2026.csv").unlink()
        self.assertEqual(self.run_it()[2], [])                        # its readings are still here
        (self.out / "Chi11Jul2026.csv.normalized.json").unlink()
        (self.out / "Cam11Jul2026.csv.normalized.json").write_text("{}")        # nothing on the list stands behind this
        known, _, problems = self.run_it()
        self.assertEqual(known, {})
        self.assertIn("1 listed files not found: Chi11Jul2026.csv", problems[0])
        self.assertEqual(list(self.out.iterdir()), [])

    def test_readings_from_another_time_of_day_are_not_used(self):
        self.put("Chi12Jul2026.csv", station())
        self.run_it()
        at = lambda t: utc_us(f"2026-07-12T{t}:00Z")
        self.assertEqual(len(race_day(self.out, at("11:10"), at("12:00"), 600 * 10 ** 6)[0]), 1)
        self.assertEqual(race_day(self.out, at("15:10"), at("16:00"), 600 * 10 ** 6)[0], [])

    def test_race_days_and_download(self):
        course = self.root / "course.json"
        course.write_text(json.dumps(dict(metadata=dict(raceId="made-up", raceStartTime="2026-07-12T12:00:00.000Z"))))
        days = weather.race_days([course, self.root / "none.json"])
        self.assertEqual(days, [date(2026, 7, 12)])
        asked = []

        def site(address, timeout):
            asked.append(address)
            if "cambermet" in address:
                raise OSError("not there")
            return io.BytesIO(station() if "chimet" in address else b"<html>sorry</html>")
        problems = weather.download(["Chimet", "Cambermet", "Sotonmet"], [date(2026, 7, 11), *days], {("Chimet", "2026-07-11")}, self.drop, site)
        self.assertIn("https://www.chimet.co.uk/archive/2026/July/CSV/Chi12Jul2026.csv", asked)
        self.assertNotIn("https://www.chimet.co.uk/archive/2026/July/CSV/Chi11Jul2026.csv", asked)
        self.assertEqual(len(problems), 4)
        self.assertEqual(sorted(p.name for p in self.drop.iterdir()), ["Chi11Jul2026.csv", "Chi12Jul2026.csv"])
        self.assertEqual(self.run_it()[1:], (["Chi12Jul2026.csv"], []))


if __name__ == "__main__":
    unittest.main()
