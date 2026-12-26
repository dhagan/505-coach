import json
import tempfile
import unittest
from pathlib import Path

from coach import inversion


def event(finishes):
    """`finishes` is {sail: [place in each race, or None]}."""
    count = len(next(iter(finishes.values())))
    return [(f"Race {i + 1}", dict(overall=[dict(sail=s, tracker_sail=s, race_rank=None, gps_finish=v[i])
                                            for s, v in finishes.items()], results=[{}] * 90)) for i in range(count)]


class InversionTest(unittest.TestCase):
    def setUp(self):
        self.cfg = inversion.read_config()[0]

    def status(self, finishes, race=-1):
        return inversion.classify(event(finishes), self.cfg)["races"][race]

    def leaders(self, down, up, last_down=21, missing=0):
        # Two races, 1 then `last_down`: the average is halfway, so 21 is exactly ten below and 23 is eleven.
        out = {f"D {i}": [1, last_down] for i in range(down)}
        out.update({f"U {i}": [3, 3] for i in range(up)})
        return dict(out, **{f"M {i}": [3, None] for i in range(missing)})

    def test_five_more_than_ten_below(self):
        row = self.status(self.leaders(5, 10, 23))
        self.assertEqual((row["status"], row["below_count"]), ("inverted", 5))
        self.assertEqual(self.status(self.leaders(5, 10, 23), 0)["status"], "not_inverted")

    def test_exactly_ten_does_not_count(self):
        self.assertEqual(self.status(self.leaders(5, 10, 21))["below_count"], 0)
        thirds = {f"D {i}": [1, 1, 16] for i in range(5)}      # average 6, exactly ten below, with a division in it
        self.assertEqual(self.status(thirds)["status"], "not_inverted")
        self.assertEqual(self.status({k: [1, 1, 17] for k in thirds})["status"], "inverted")

    def test_four_is_not_enough(self):
        row = self.status(self.leaders(4, 11, 23))
        self.assertEqual((row["status"], row["short_by"]), ("not_inverted", 1))

    def test_a_missing_finish_can_leave_it_unresolved(self):
        row = self.status(self.leaders(4, 10, 23, missing=1))
        self.assertEqual((row["status"], row["missing"], row["with_finish"]), ("unresolved", ["M 0"], 14))
        self.assertEqual(self.status(self.leaders(3, 11, 23, missing=1))["status"], "not_inverted")
        self.assertEqual(self.status(self.leaders(5, 9, 23, missing=1))["status"], "inverted")
        self.assertEqual(self.status({f"M {i}": [1, None] for i in range(5)})["status"], "unresolved")

    def test_says_when_the_call_rests_on_a_finish_missing_elsewhere(self):
        boats = {f"D {i}": [1, 1, 23] for i in range(4)}
        row = self.status(dict(boats, E=[1, None, 23]))
        self.assertEqual((row["status"], row["rests_on_missing_finishes_of"]), ("inverted", ["E"]))
        self.assertEqual(self.status(dict(boats, E=[1, 1, 23]))["rests_on_missing_finishes_of"], [])

    def test_published_place_comes_first(self):
        self.assertEqual(inversion.finish(dict(race_rank=4, gps_finish=6)), (4, "published"))
        self.assertEqual(inversion.finish(dict(race_rank=None, gps_finish=6)), (6, "gps"))
        self.assertEqual(inversion.finish({}), (None, None))

    def test_settings_are_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            path.write_text(json.dumps(dict(self.cfg, leaders_needed=0)))
            with self.assertRaises(ValueError):
                inversion.read_config(path)


if __name__ == "__main__":
    unittest.main()
