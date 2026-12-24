import json
from pathlib import Path
import re
import tempfile
import unittest

from coach import dashboard, pipeline
from coach.pipeline import CURRENT, FAILED, NOT_RUN, RACE1, ROOT, STALE, Input, Stage

# A tiny real package, so the runner executes real subprocesses: a -> b -> c, and d alone.
UPPER = """import json, sys
from .shared import shout
from pathlib import Path
src, out = sys.argv[1:]
Path(out).write_text(json.dumps(dict(schema_version="toy-1", value=shout(Path(src).read_text()))))
print("secret </script><b>&")
"""
STDOUT = """import json, sys
from pathlib import Path
print(json.dumps(dict(schema_version="toy-2", size=len(Path(sys.argv[1]).read_text()))))
"""
STAGES = (
    Stage("a", "A", "T1", "coach.upper", ("@src", "@out"), "a.json", {"src": Input("inputs", "in.txt")},
          docs=("notes.md", "gone.md")),
    Stage("b", "B", "T2", "coach.count", ("@a",), "b.json", {}, ("a",), ("config/b.json",)),
    Stage("c", "C", "T3", "coach.count", ("@b",), "c.json", {}, ("b",)),
    Stage("d", "D", "T4", "coach.count", ("@src",), "d.json", {"src": Input("inputs", "other.txt")}),
)


class DashboardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name, body in {"coach/upper.py": UPPER, "coach/count.py": STDOUT,
                           "coach/shared.py": "def shout(s): return s.upper()\n", "coach/unused.py": "",
                           "config/b.json": '{"schema_version": "b-config-1", "limit": 1}',
                           "in.txt": "hello", "other.txt": "x", "notes.md": "n"}.items():
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(body)
        self.out = self.root / "private"

    def run_all(self, **kw):
        self.said = []
        return pipeline.run(self.out, dict(repo=self.root, inputs=self.root), STAGES, self.root,
                            say=self.said.append, **kw)

    def state(self):
        return pipeline.inspect(self.out, STAGES, self.root)

    def statuses(self):
        return {k: v["status"] for k, v in self.state().items()}

    def reasons(self, name):
        return [r["text"] for r in self.state()[name]["reasons"]]

    def test_not_run_until_a_manifest_exists(self):
        self.assertEqual(set(self.statuses().values()), {NOT_RUN})
        self.assertEqual(pipeline.inspect_tests(self.out, self.root)["status"], NOT_RUN)
        # An output without a manifest proves nothing.
        self.out.mkdir()
        (self.out / "a.json").write_text("{}")
        self.assertEqual(self.statuses()["a"], NOT_RUN)

    def test_fresh_run_records_provenance(self):
        self.assertTrue(self.run_all())
        self.assertEqual(set(self.statuses().values()), {CURRENT})
        m = self.state()["b"]["manifest"]
        self.assertEqual(m["upstream"], {"a": pipeline.file_hash(self.out / "a.json")})
        self.assertEqual(m["outputs"]["b.json"]["schema_versions"], ["toy-2"])
        self.assertEqual(m["config"]["config/b.json"]["schema_version"], "b-config-1")
        self.assertGreater(m["duration_s"], 0)
        self.assertIsNone(m["revision"]["commit"])  # the temporary root is not a repository
        self.assertIsNone(m["revision"]["dirty"])
        self.assertEqual(set(self.state()["a"]["manifest"]["code"]), {"coach/upper.py", "coach/shared.py"})
        self.run_all()
        self.assertTrue(all(s.endswith("current, not rerun") for s in self.said))

    def test_input_change_is_stale_with_everything_downstream(self):
        self.run_all()
        (self.root / "in.txt").write_text("changed")
        self.assertEqual(self.statuses(), dict(a=STALE, b=STALE, c=STALE, d=CURRENT))
        self.assertEqual(self.reasons("a"), ["input src changed"])
        self.assertEqual(self.reasons("c"), ["upstream b is stale"])
        self.assertTrue(self.run_all())
        self.assertEqual(set(self.statuses().values()), {CURRENT})

    def test_config_change_spares_upstream(self):
        self.run_all()
        (self.root / "config/b.json").write_text('{"schema_version": "b-config-1", "limit": 2}')
        self.assertEqual(self.statuses(), dict(a=CURRENT, b=STALE, c=STALE, d=CURRENT))
        self.assertEqual(self.reasons("b"), ["config config/b.json changed"])

    def test_imported_code_counts_but_unrelated_code_does_not(self):
        self.run_all()
        (self.root / "coach/unused.py").write_text("x = 1")
        self.assertEqual(set(self.statuses().values()), {CURRENT})
        (self.root / "coach/shared.py").write_text("def shout(s): return s\n")
        self.assertEqual(self.statuses(), dict(a=STALE, b=STALE, c=STALE, d=CURRENT))

    def test_altered_or_missing_output_and_changed_command_are_stale(self):
        self.run_all()
        (self.out / "b.json").write_text("{}")
        self.assertEqual(self.statuses(), dict(a=CURRENT, b=STALE, c=STALE, d=CURRENT))
        (self.out / "b.json").unlink()
        self.assertIn("output b.json is missing", self.reasons("b"))
        changed = (*STAGES[:3], STAGES[3]._replace(args=("@src", "--more")))
        self.assertEqual(pipeline.inspect(self.out, changed, self.root)["d"]["status"], STALE)

    def test_failure_keeps_no_output_and_blocks_downstream(self):
        self.run_all()
        (self.root / "coach/upper.py").write_text("raise SystemExit('boom')")
        self.assertFalse(self.run_all())
        self.assertEqual(self.statuses(), dict(a=FAILED, b=STALE, c=STALE, d=CURRENT))
        m = self.state()["a"]["manifest"]
        self.assertEqual((m["exit_code"], m["outputs"], m["log"]), (1, {}, "boom"))
        self.assertIn("b: skipped, upstream not current: a", self.said)
        # Restoring the code does not turn a recorded failure into a success.
        (self.root / "coach/upper.py").write_text(UPPER)
        self.assertEqual(self.statuses()["a"], FAILED)

    def test_exit_zero_without_output_is_a_failure(self):
        (self.root / "coach/upper.py").write_text("")
        self.run_all(only=["a"])
        self.assertEqual(self.statuses()["a"], FAILED)
        self.assertIn("no output written", self.reasons("a"))

    def test_input_changed_during_run_is_a_failure(self):
        (self.root / "coach/upper.py").write_text(UPPER + "Path(src).write_text('moved')\n")
        self.run_all(only=["a"])
        self.assertEqual(self.statuses()["a"], FAILED)

    def test_missing_input_never_starts(self):
        (self.root / "in.txt").unlink()
        self.assertFalse(self.run_all())
        self.assertEqual(self.statuses(), dict(a=NOT_RUN, b=NOT_RUN, c=NOT_RUN, d=CURRENT))
        self.assertIn("a: skipped, missing input: src", self.said)

    def test_corrupt_manifest_is_not_trusted(self):
        self.run_all()
        path = pipeline.manifest_path(self.out, "a")
        path.write_text(path.read_text().replace("stage-manifest-1", "stage-manifest-0"))
        self.assertEqual(self.statuses(), dict(a=FAILED, b=STALE, c=STALE, d=CURRENT))
        self.assertEqual(pipeline.read_manifest(self.out, "a")[0], None)

    def write_suite(self, body):
        (self.root / "tests").mkdir(exist_ok=True)
        (self.root / "tests/test_x.py").write_text("import unittest\nclass X(unittest.TestCase):\n" + body)
        pipeline.run_tests(self.out, self.root)
        return pipeline.inspect_tests(self.out, self.root)

    def test_suite_results_come_from_a_run(self):
        ok = "    def test_a(self): pass\n    @unittest.skip('no tool')\n    def test_b(self): pass\n"
        s = self.write_suite(ok)
        r = s["manifest"]["results"]
        self.assertEqual((s["status"], r["ran"], r["passed"], r["skipped"], r["skips"]),
                         (CURRENT, 2, 1, 1, ["no tool"]))
        (self.root / "coach/unused.py").write_text("x = 2")
        self.assertEqual(pipeline.inspect_tests(self.out, self.root)["status"], STALE)
        s = self.write_suite(ok + "    def test_c(self): self.fail()\n    def test_d(self): 1/0\n")
        r = s["manifest"]["results"]
        self.assertEqual((s["status"], r["failures"], r["errors"], r["passed"]), (FAILED, 1, 1, None))
        self.assertEqual(len(r["problems"]), 2)
        self.assertEqual(self.write_suite("    pass\n")["status"], FAILED)  # nothing ran

    def test_page_embeds_derived_status_and_escapes_logs(self):
        self.run_all(only=["a", "b"])
        (self.root / "config/b.json").write_text("{}")
        page = self.out / "page.html"
        dashboard.write(self.out, page, STAGES, self.root)
        html = page.read_text(encoding="utf-8")
        self.assertNotIn("secret </script>", html)
        self.assertNotRegex(html, r"""(?:src|href)=["']https?:""")
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)[1])
        self.assertEqual(data["counts"], dict(current=1, stale=1, failed=0, not_run=2))
        a = data["stages"][0]
        self.assertEqual(a["downstream"], ["b", "c"])
        self.assertEqual(a["manifest"]["log"], "secret </script><b>&")
        self.assertEqual([(d["name"], d["href"]) for d in a["docs"]], [("notes.md", "../notes.md"), ("gone.md", None)])
        self.assertEqual(a["evidence"][0]["href"], "a.json")

    def test_output_stays_out_of_docs(self):
        (self.root / "docs").mkdir()
        with self.assertRaises(ValueError):
            dashboard.write(self.out, self.root / "docs/page.html", STAGES, self.root)
        with self.assertRaises(ValueError):
            pipeline.run_stage(STAGES[0], STAGES, dict(inputs=self.root), self.root / "docs", self.root)

    def test_stage_graph_validation(self):
        with self.assertRaises(ValueError):
            pipeline.ordered((STAGES[1]._replace(upstream=("c",)), STAGES[2]))
        with self.assertRaises(ValueError):
            pipeline.ordered(STAGES[1:2])
        with self.assertRaises(ValueError):
            self.run_all(only=["nope"])

    def test_race1_declarations_match_the_repository(self):
        """Every declared file exists and every module default configuration is tracked."""
        for s in pipeline.ordered(RACE1):
            code = pipeline.code_files(ROOT, s.module, s.assets)
            self.assertIn(s.module.replace(".", "/") + ".py", code)
            for name in (*s.assets, *s.configs, *s.docs):
                self.assertTrue((ROOT / name).is_file(), name)
            for a in s.args:
                if a.startswith("@") and a != "@out":
                    self.assertIn(a[1:].rstrip("*"), {*s.inputs, *s.upstream})
        legs = pipeline.code_files(ROOT, "coach.legs")
        self.assertLessEqual({"coach/gate.py", "coach/storage_benchmark.py", "coach/kml.py"}, set(legs))


if __name__ == "__main__":
    unittest.main()
