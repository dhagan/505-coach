import tempfile
import unittest
from pathlib import Path

from coach.environment_batch import run


class EnvironmentBatchTest(unittest.TestCase):
    def test_makes_the_private_folder_in_a_fresh_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / ".private" / "environment"
            run({"sources": [], "station_positions": {}, "repository": "made-up", "commit": "none"}, folder, out)
            self.assertTrue(out.is_dir())


if __name__ == "__main__":
    unittest.main()
