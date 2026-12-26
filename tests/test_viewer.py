import http.client
import os
import tempfile
import threading
import unittest
from pathlib import Path

from coach.viewer import allowed, already_running, home, make_server, markdown, respond


class ViewerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name).resolve()
        self.roots = [(base / "main", "main"), (base / "other", "feature")]
        for (root, _), text in zip(self.roots, ("old", "new")):
            for d in (".private/pipeline", "plan/validation", "coach"):
                (root / d).mkdir(parents=True)
            (root / ".private/results.html").write_text(text)
            (root / "plan/tasks.md").write_text("# Tasks " + text)
            (root / "coach/secret.md").write_text("no")
        os.utime(self.roots[0][0] / ".private/results.html", (1, 1))
        (self.roots[1][0] / "plan/validation/extra.md").write_text("only here")
        (base / "outside.md").write_text("no")

    def test_only_permitted_files(self):
        root = self.roots[0][0]
        self.assertIsNotNone(allowed(root, "plan/tasks.md"))
        for bad in ("coach/secret.md", "../outside.md", "plan/../coach/secret.md", "plan/../../outside.md",
                    "", "plan", ".git/config", str(root.parent / "outside.md")):
            self.assertIsNone(allowed(root, bad), bad)
        for bad in ("/0/plan/%2e%2e/coach/secret.md", "/9/plan/tasks.md", "/x", "/0/..%5Coutside.md"):
            self.assertEqual(respond(self.roots, bad)[0], 404, bad)

    def test_home_uses_newest_page_and_labels_unmerged(self):
        page = home(self.roots)
        self.assertIn('href="/1/.private/results.html"', page)
        self.assertIn('href="/0/plan/tasks.md"', page)
        self.assertNotIn('href="/1/plan/tasks.md"', page)
        self.assertRegex(page, r"validation/extra</a> <small>\(not merged yet, from feature\)")
        self.assertEqual(page.count("Not built on this computer"), 6)

    def test_markdown_subset(self):
        page = markdown("# A `b`\n\n- [x] done\n- [ ] open\n  more\n\n| x | y |\n|---|--:|\n| **1** | [z](a.md) |\n\n```\n<i>\n```")
        for part in ("<h1>A <code>b</code></h1>", "<li>☑ done</li>", "<li>☐ open more</li>",
                     "<td><strong>1</strong></td>", '<a href="a.md">z</a>', "<pre>&lt;i&gt;</pre>"):
            self.assertIn(part, page)

    def test_markdown_is_inert(self):
        page = markdown('<script>x</script> [a](javascript:alert) [b](x"onclick=1)')
        self.assertNotIn("<script>", page)
        self.assertNotIn("javascript:", page)
        self.assertNotIn('"onclick', page)

    def test_server_is_local_only(self):
        server = make_server(self.roots, 0)
        self.addCleanup(server.server_close)
        self.assertEqual(server.server_address[0], "127.0.0.1")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)

        def get(host):
            c = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
            c.request("GET", "/", headers={"Host": host})
            r = c.getresponse()
            r.read()
            c.close()
            return r.status
        self.assertTrue(already_running(f"http://127.0.0.1:{server.server_address[1]}/"))
        self.assertEqual((get("localhost:1"), get("evil.example")), (200, 403))


if __name__ == "__main__":
    unittest.main()
