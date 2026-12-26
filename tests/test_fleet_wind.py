import unittest

from coach.fleet_wind import FleetWind, bisect_tacks, relative, tack_of
from coach.tide import Tide, newest, through_water

SEC = 1_000_000


def fleet(wind, start_s, boats=6, steps=6, half=45, speed=5.0):
    """Half the boats on each tack, one step every 10 s, over the ground."""
    return [dict(sail=f"B{b + boats * (side < 0)}", start_us=(start_s + 10 * k) * SEC, end_us=(start_s + 10 * k + 10) * SEC,
                 course_deg=(wind + side * half) % 360, speed_kn=speed) for side in (1, -1) for b in range(boats) for k in range(steps)]


def reports(direction, *times):
    return [dict(utc_us=t * SEC, direction_from_deg=direction, speed_kn=12.0) for t in times]


class FleetWindTest(unittest.TestCase):
    def test_wind_is_halfway_between_the_tacks_even_when_the_station_is_off(self):
        for wind in (10.0, 200.0, 355.0):
            w = FleetWind(fleet(wind, 0), reports((wind + 12) % 360, 0), 0)
            direction, basis = w.at(30 * SEC)
            self.assertAlmostEqual(relative(direction, wind), 0)
            self.assertEqual(basis, "fleet")
            self.assertAlmostEqual(w.offset_deg, -12)
            self.assertAlmostEqual(w.windows[0]["tacking_angle_deg"], 90)

    def test_thin_window_uses_the_shifted_station(self):
        w = FleetWind(fleet(200, 0) + fleet(200, 120, boats=4), reports(210, 0, 240), 0)
        self.assertIn("too few", w.windows[1]["reason"])
        self.assertEqual(w.at(150 * SEC), (200.0, "station+offset"))
        self.assertEqual(w.at(150 * SEC, 220), (210.0, "station+offset"))

    def test_nothing_without_a_recent_report(self):
        w = FleetWind(fleet(200, 0), reports(210, -400), 0)
        self.assertIsNone(w.windows[0]["wind_from_deg"])
        self.assertEqual(w.at(30 * SEC), (None, None))
        self.assertEqual(FleetWind([], reports(210, 0), 0).windows, [])

    def test_slow_steps_and_steps_across_a_window_are_left_out(self):
        self.assertEqual(FleetWind(fleet(200, 0, speed=1.5), reports(200, 0), 0).known, [])
        crossing = [dict(s, end_us=s["end_us"] + 120 * SEC) for s in fleet(200, 0)]
        self.assertEqual(FleetWind(crossing, reports(200, 0), 0).known, [])

    def test_only_upwind_courses_have_a_tack(self):
        self.assertEqual((tack_of(245, 200), tack_of(155, 200), tack_of(205, 200), tack_of(20, 200)), ("port", "starboard", None, None))
        self.assertIsNone(bisect_tacks([("A", 245)] * 40, 200)["wind_from_deg"])


def model(fetched="2020-01-02", cells=((0.0, 0.0),), speed=1.0, to=90.0, times=("2020-01-01T00:00:00Z", "2020-01-01T01:00:00Z")):
    return dict(kind="modeled_surface_current", source_metadata=dict(fetched_at_utc=fetched),
                rows=[dict(utc=t, latitude_deg=a, longitude_deg=b, speed_kn=speed * k, direction_to_deg=to, null_reason=None)
                      for a, b in cells for k, t in enumerate(times, 1)])


class Named:
    def __init__(self, name):
        self.name = name


class TideTest(unittest.TestCase):
    T0 = 1577836800 * SEC

    def test_subtracts_the_flow_and_reads_between_times(self):
        course, speed = through_water(90, 5, 1, 0)
        self.assertAlmostEqual(course, 90)
        self.assertAlmostEqual(speed, 4)
        east, north = Tide(model()).at(self.T0 + 1800 * SEC, 0.1, 0.1)
        self.assertAlmostEqual(east, 1.5)
        self.assertAlmostEqual(north, 0)

    def test_never_reads_outside_the_model_times(self):
        t = Tide(model())
        self.assertIsNone(t.at(self.T0 - 1, 0, 0))
        self.assertIsNone(t.at(self.T0 + 3601 * SEC, 0, 0))

    def test_nearer_cells_count_more(self):
        d = model()
        d["rows"] += model(cells=((0.0, 1.0),), speed=3.0)["rows"]
        east, _ = Tide(d).at(self.T0, 0.0, 0.25)
        self.assertAlmostEqual(east, (1 / .25 ** 2 + 3 / .75 ** 2) / (1 / .25 ** 2 + 1 / .75 ** 2))

    def test_newest_model_that_covers_the_race(self):
        files = [(Named("old"), model("2020-01-02")), (Named("new"), model("2020-01-03")),
                 (Named("short"), model("2020-01-04", times=("2020-01-01T00:00:00Z",)))]
        self.assertEqual(newest(files, self.T0, self.T0 + 3600 * SEC).name, "new")
        self.assertIsNone(newest(files, self.T0 - 1, self.T0))


if __name__ == "__main__":
    unittest.main()
