import json
import tempfile
import unittest
from pathlib import Path

from coach.config import DEFAULT_CONFIG, resolve


class ConfigTests(unittest.TestCase):
    def test_default_settings(self):
        config, provenance = resolve()
        self.assertEqual(config["subject_sail"], "USA 9252")
        self.assertEqual(config["overall_cohort_size"], 15)
        self.assertEqual(config["race_cohort_size"], 15)
        self.assertIsNone(config["individual_reference_sail"])
        self.assertEqual(provenance["race_size_status"], "approved_default")

    def test_independent_overrides_and_provenance(self):
        baseline, baseline_p = resolve()
        config, p = resolve(overall_size=20, race_size=10, subject="USA 9262", individual="GER 9251")
        self.assertEqual((config["overall_cohort_size"], config["race_cohort_size"]), (20,10))
        self.assertEqual(config["individual_reference_sail"], "GER 9251")
        self.assertEqual(p["race_size_status"], "configured")
        self.assertEqual(p["overall_size_status"], "configured")
        self.assertEqual(p["config_file_sha256"], baseline_p["config_file_sha256"])
        self.assertNotEqual(p["effective_config_sha256"], baseline_p["effective_config_sha256"])

    def test_config_file_and_invalid_values(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "custom.json"
            value = json.loads(DEFAULT_CONFIG.read_text())
            value.update(overall_cohort_size=8, race_cohort_size=12)
            path.write_text(json.dumps(value))
            c, p = resolve(path)
            self.assertEqual((c["overall_cohort_size"], c["race_cohort_size"]), (8,12))
            self.assertEqual(p["config_source"], "custom")
            self.assertEqual(p["race_size_status"], "configured")
            value["race_cohort_size"] = True
            path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                resolve(path)
        for opts in ({"race_size":0}, {"overall_size":-1}, {"subject":"9252"},
                     {"individual":"USA 9252"}, {"race_size":True}):
            with self.assertRaises(ValueError):
                resolve(**opts)
