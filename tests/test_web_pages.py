"""Every page's script must be readable by a browser: a broken one shows as an empty page, not as an error."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

PAGES = sorted((Path(__file__).parents[1] / "coach" / "web").glob("*.html"))
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "needs node to read the scripts")
class WebPagesTest(unittest.TestCase):
    def test_every_script_can_be_read(self):
        for page in PAGES:
            for attributes, script in re.findall(r"<script([^>]*)>(.*?)</script>", page.read_text(encoding="utf-8"), re.S):
                if "json" in attributes or not script.strip():
                    continue
                with self.subTest(page=page.name), tempfile.TemporaryDirectory() as folder:
                    copy = Path(folder, "script.js")
                    copy.write_text(re.sub(r"__\w+__", "0", script), encoding="utf-8")
                    done = subprocess.run([NODE, "--check", str(copy)], capture_output=True, text=True)
                    self.assertEqual(done.returncode, 0, done.stderr[:400])


if __name__ == "__main__":
    unittest.main()
