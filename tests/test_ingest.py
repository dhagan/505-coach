import unittest
from coach.ingest import normalize

def row(t, lat=0, lon=0):
    return dict(utc=t, lat_deg=lat, lon_deg=lon)

class IngestionTests(unittest.TestCase):
    def test_sort_duplicate_invalid_and_lineage(self):
        fixes, edges, rejected = normalize([
            row("2026-07-01T12:00:10Z", lon=.0001),
            row("2026-07-01T12:00:00Z"),
            row("2026-07-01T12:00:10Z", lon=.0001),
            row("2026-07-01T12:00:20Z", lat=91),
        ], "fixture")
        self.assertEqual([f["ordinal"] for f in fixes], [1,0])
        self.assertEqual({r["ordinal"] for r in rejected}, {2,3})
        self.assertEqual((edges[0]["from_ordinal"], edges[0]["to_ordinal"]), (1,0))
        self.assertAlmostEqual(edges[0]["speed_mps"], 1.11195, places=4)

    def test_gap(self):
        _, edges, _ = normalize([row("2026-07-01T12:00:00Z"), row("2026-07-01T12:01:00Z")], "fixture")
        self.assertTrue(edges[0]["gap"])
        self.assertIsNone(edges[0]["speed_mps"])

    def test_rejected_intermediate(self):
        _, edges, rejected = normalize([
            row("2026-07-01T12:00:00Z"),
            row("2026-07-01T12:00:05Z", lat=91),
            row("2026-07-01T12:00:10Z", lon=.0001),
        ], "fixture")
        self.assertEqual(len(rejected), 1)
        self.assertTrue(edges[0]["gap"])
        self.assertIsNone(edges[0]["speed_mps"])

    def test_conflicting_duplicate_suppresses_motion_on_both_sides(self):
        fixes, edges, rejected = normalize([
            row("2026-07-01T12:00:00Z"),
            row("2026-07-01T12:00:05Z", lon=.0001),
            row("2026-07-01T12:00:05Z", lon=.0002),
            row("2026-07-01T12:00:10Z", lon=.0003),
        ], "fixture")
        self.assertEqual([f["ordinal"] for f in fixes], [0, 1, 3])
        self.assertEqual(fixes[1]["quality"], "ambiguous_duplicate")
        self.assertEqual(rejected[0]["ordinal"], 2)
        self.assertIn("conflicting duplicate", rejected[0]["reason"])
        self.assertEqual([e["gap_reason"] for e in edges],
                         ["conflicting duplicate timestamp"] * 2)
        for edge in edges:
            self.assertIsNone(edge["speed_mps"])
            self.assertIsNone(edge["metres"])

    def test_timezone(self):
        fixes, _, rejected = normalize([row("2026-07-01T13:00:00+01:00"),row("2026-07-01T12:00:00")], "fixture")
        self.assertEqual(fixes[0]["utc"].isoformat(), "2026-07-01T12:00:00+00:00")
        self.assertEqual(len(rejected),1)

if __name__ == "__main__":
    unittest.main()
