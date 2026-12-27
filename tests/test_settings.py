"""config/coach.conf: every number lands where the stages read it, and mistakes in the file stop the run."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from coach import settings


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Path(self.tmp.name)
        for f in settings.CONFIG.glob("*-defaults.json"):
            shutil.copy(f, self.config)
        self.text = settings.FILE.read_text(encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def conf(self, text):
        path = self.config / f"{len(list(self.config.iterdir()))}.conf"
        path.write_text(text, encoding="utf-8")
        return path

    def test_the_technical_files_agree_with_it(self):
        self.assertEqual(settings.apply(write=False), [])

    def test_every_setting_reaches_every_place_it_belongs(self):
        for name, places in settings.WHERE.items():
            value = settings.read()[name] + 1
            lines = [f"{name}={value}" if l.startswith(name + "=") else l for l in self.text.splitlines()]
            changed = settings.apply(self.conf("\n".join(lines)), self.config)
            self.assertEqual([c[0] for c in changed], [name] if places else [])
            for stem, key in places:
                got = json.loads((self.config / f"{stem}-defaults.json").read_text())[key]
                got = got[0] if isinstance(got, list) else got
                self.assertAlmostEqual(got, value / 100 if name in settings.PERCENT else value, msg=name)
            settings.apply(self.conf(self.text), self.config)               # put back
        for f in settings.CONFIG.glob("*-defaults.json"):
            self.assertEqual(json.loads(f.read_text()), json.loads((self.config / f.name).read_text()))

    def test_a_bad_file_says_what_is_wrong(self):
        for old, new, says in (("LATE_START=3", "LATE_START=three", "above zero"), ("LATE_START=3", "LATE_START=0", "above zero"),
                               ("LATE_START=3", "LATE=3", "don't know"), ("LATE_START=3", "", "missing LATE_START"),
                               ("LATE_START=3", "LATE_START=3\nLATE_START=4", "twice"), ("LEADERS=10", "LEADERS=9.5", "whole number"),
                               ("CHANCE=5", "CHANCE=500", "below 100")):
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, says):
                settings.read(self.conf(self.text.replace(old, new, 1)))

    def test_it_stays_short_and_explained(self):
        self.assertLess(len(self.text.splitlines()), 65)


if __name__ == "__main__":
    unittest.main()
