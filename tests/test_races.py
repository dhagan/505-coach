import unittest

from coach import races


class StartTimeTest(unittest.TestCase):
    META = dict(raceId="made-up", raceStartTime="2026-07-10T12:00:00.000Z")

    def events(self, **more):
        return [dict(races=[dict(id="r", race_id="made-up", **more)])]

    def test_the_file_is_believed_unless_we_hold_an_estimate(self):
        self.assertEqual(races.start_time(self.META, []), ("2026-07-10T12:00:00.000Z", False))
        self.assertEqual(races.start_time(self.META, self.events()), ("2026-07-10T12:00:00.000Z", False))
        self.assertEqual(races.start_time(self.META, self.events(estimated_start_utc="2026-07-08T12:00:00.000Z")),
                         ("2026-07-08T12:00:00.000Z", True))

    def test_only_race_6_uses_an_estimate(self):
        found = [r["race"] for e in races.read_registry() for r in e["races"] if "estimated_start_utc" in r]
        self.assertEqual(found, ["Race 6"])


if __name__ == "__main__":
    unittest.main()
