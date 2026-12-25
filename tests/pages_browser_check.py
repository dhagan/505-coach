"""Build every page from made-up data, serve it with the viewer and check it in a browser.

Needs Playwright, so it is not part of the unit suite. Uses no private files.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from playwright.sync_api import sync_playwright

import test_dashboard
import test_habits
import test_replay
import test_results
from coach import dashboard, habits, replay, results, tutorial
from coach.viewer import make_server


def build(site):
    """Write a small checkout look-alike: generated pages plus the real documents."""
    site = Path(site).resolve()
    private = site / ".private"
    (private / "pipeline").mkdir(parents=True)
    for folder in ("plan", "docs"):
        shutil.copytree(ROOT / folder, site / folder)
    shutil.copy(ROOT / "README.md", site)
    made = test_results.fixture()
    payload = results.build_payload(*made, tacks=test_results.tacks_fixture(made[2]),
                                    straightline=test_results.straightline_fixture(made[2], made[1]),
                                    laylines=test_results.laylines_fixture(made[2], made[1]),
                                    topcone=test_results.topcone_fixture(made[2], made[1]),
                                    turncost=test_results.turncost_fixture(made[2], made[1]),
                                    start=test_results.start_fixture(made[2], made[1]),
                                    courseside=test_results.courseside_fixture(made[2], made[1]),
                                    places=test_results.places_fixture(made[2], made[1]),
                                    shifts=test_results.shifts_fixture(made[2], made[1]),
                                    timesplit=test_results.timesplit_fixture(made[2], made[1]),
                                    windcheck=test_results.windcheck_fixture(),
                                    **test_results.extra_fixtures(made[2], made[1]))
    results.write_private(private / "results.html", results.render_html(payload))
    observations, cohorts = test_replay.fixture()
    page = replay.render_html(replay.build_payload(observations, cohorts, ["GER 2", "GBR 4"]))
    (private / "replay.html").write_text(page, encoding="utf-8")
    # Toy stages, one of them made stale, run by the real runner.
    toy = test_dashboard.DashboardTest()
    toy.setUp()
    try:
        assert toy.run_all(), toy.said
        (toy.root / "in.txt").write_text("changed")
        made = dashboard.write(toy.out, private / "pipeline" / "dashboard.html", test_dashboard.STAGES, toy.root)
        assert made["counts"]["stale"] == 3, made["counts"]
    finally:
        toy.doCleanups()
    # The real Race 1 stage list must also draw, with nothing run.
    dashboard.write(private / "none", private / "pipeline" / "race1.html")
    (private / "races").mkdir()
    across = habits.analyse([test_habits.made_race(f"Race {i}") for i in range(1, 10)], "USA 1", habits.read_config()[0])
    (private / "races" / "habits.html").write_text(habits.render(across), encoding="utf-8")
    tutorial.teach(private / "tutorial.html", say=lambda line: None)
    return site


def fits(page):
    return page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def check(site, channel=None):
    server = make_server([(site, "made-up data")], 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    done, errors = {}, []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=channel)
            page = browser.new_page()
            page.on("pageerror", lambda e: errors.append(f"{page.url}: {e}"))
            page.on("console", lambda m: errors.append(f"{page.url}: {m.text}") if m.type == "error" else None)

            def go(path):
                response = page.goto(base + path)  # None when only the part after # changed
                assert response is None or response.status == 200, (path, response.status)

            go("/")
            links = page.eval_on_selector_all("a[href^='/0/']", "all => all.map(a => a.getAttribute('href'))")
            for name in ("results", "replay", "pipeline/dashboard", "tutorial", "races/habits"):
                assert f"/0/.private/{name}.html" in links, (name, links)
            for link in dict.fromkeys(links):
                go(link)
                assert page.locator("h1").count(), f"no heading on {link}"
            done["pages_opened"] = len(set(links))

            for width in (1280, 390):
                page.set_viewport_size({"width": width, "height": 844})
                go("/")
                assert fits(page), f"home overflows at {width}"
                go("/0/.private/results.html")
                views = page.locator("nav a")
                assert views.count() == len(results.VIEWS)
                for i in range(views.count()):
                    views.nth(i).click()
                    assert page.locator("nav a[aria-current=page]").count() == 1
                    assert page.locator(".view:visible").count() == 1, f"view {i} at {width}"
                    assert fits(page), f"results view {i} overflows at {width}"
                boats = page.locator("#boat option")
                assert boats.count() == 5
                for i in range(boats.count()):  # includes boats with no track
                    page.locator("#boat").select_option(index=i)
                    assert page.locator("#summary").inner_text().strip()
                go("/0/.private/results.html")
                assert page.locator("#questions [data-question]").count() == 25
                page.locator("#boat").select_option("USA 1")
                assert "1 of 5 nearby wind stations" in page.locator("#questions").inner_text()
                assert "one slow drift of about 8 degrees to the left" in page.locator("#questions").inner_text()
                go("/0/.private/results.html#legs")
                page.reload()
                page.locator("#boat").select_option("USA 1")
                assert "+30 s" in page.locator("#legs [data-timesplit]").inner_text()
                assert [page.locator(f"#legs [data-{n}] tbody tr").count() for n in ("steady", "runs", "gates")] == [1, 2, 2]
                assert page.locator("#legs [data-places] tbody tr").count() == 2
                assert page.locator("#legs [data-place-chart] .placemark").count() == 2
                assert "Lost 1" in page.locator("#legs [data-places]").inner_text()
                assert fits(page), f"places overflow at {width}"
                go("/0/.private/results.html#maneuvers")
                page.reload()
                page.locator("#boat").select_option("USA 1")
                assert page.locator("#maneuvers [data-turns=tack] tbody tr").count() == 2
                assert "14.0 s" in page.locator("#maneuvers [data-roundings]").inner_text()
                assert page.locator("#maneuvers [data-overlay=tack] path").count()
                assert fits(page), f"turn cost overflows at {width}"
                go("/0/.private/results.html#tacks")
                page.reload()  # an address that differs only after the # does not reload by itself
                page.locator("#boat").select_option("USA 1")
                page.locator("#part").select_option("leg:1")
                assert page.locator("#tacks [data-straight] tbody tr").count() == 8
                assert page.locator("#tacks [data-overstands] tbody tr").count() == 1
                assert page.locator("#tacks [data-cone]").count() == 1
                assert page.locator("#tacks [data-side] tbody tr").count() == 4
                assert page.locator("#start [data-start] tbody tr").count() == 7
                assert "Not known" in page.locator("#tacks [data-straight-legs]").inner_text()
                assert page.locator("#tacks .s-header").count() and page.locator("#tacks .wind").count() == 7
                assert "We think you were on a header" in page.locator("#tacks").inner_text()
                page.locator("#tacks [data-tack='1:2']").click()
                assert page.locator("#tacks [data-tack='1:2']").get_attribute("aria-pressed") == "true"
                assert fits(page), f"tacks view overflows at {width}"
                page.locator("#part").select_option("leg:2")
                assert "not estimated downwind" in page.locator("#tacks").inner_text()
                go("/0/.private/races/habits.html")
                assert page.locator("tr[data-measure]").count() == len(habits.MEASURES)
                assert page.locator("tr.repeats").count() and "6 of 6" not in page.locator("#answer").inner_text()
                assert fits(page), f"habits overflow at {width}"
                go("/0/.private/tutorial.html")
                assert page.locator("section[data-step]").count() == 8
                assert page.locator("td.stale").count() == 3
                assert fits(page), f"tutorial overflows at {width}"
                go("/0/.private/pipeline/race1.html")
                assert page.locator("#diagram g.node").count() == len(dashboard.RACE1)
                go("/0/.private/pipeline/dashboard.html")
                assert "3 stale" in page.locator("#verdict").inner_text()
                assert fits(page), f"dashboard overflows at {width}"
            page.locator("#diagram g.node").first.click()
            assert page.locator("#stages details[open]").count() == 1
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    assert not errors, errors
    return {**done, "widths": [1280, 390], "page_errors": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", help="new directory to keep the built site in")
    parser.add_argument("--channel", help="installed browser to use, such as msedge")
    a = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(check(build(a.keep or Path(folder) / "site"), a.channel), sort_keys=True))
