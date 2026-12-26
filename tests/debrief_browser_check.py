"""Draw the debrief from made-up data and check it on a phone, a desktop and paper.

Needs Playwright, so it is not part of the unit suite. Uses no private files.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from playwright.sync_api import sync_playwright

from coach import debrief
from test_debrief import made_up

SCREENS = (("phone", 390), ("small-phone", 320), ("desktop", 1280))


def report():
    """The made-up race, with one very long answer, one unbroken word and a target card."""
    out = debrief.build(made_up())
    by = {r["id"]: r for r in out["rows"]}
    row = lambda i: dict(artifact="start.json", pointer=f"/starts/{i}")
    by["R3"].update(answer="Made-up long answer. " * 60, how_sure="Low", evidence=[row(i) for i in range(300)])
    by["R4"].update(answer="x" * 400, how_sure="Low", evidence=[row(0)])
    point = dict(angle_deg=140.5, speed_kn=13.45, vmg_kn=10.32)
    band = dict(kind="run", side="starboard", boats=14, boat_races=14, blocks=59)
    out["target_card"]["race"] = [dict(band, wind_band_kn=18, reference=point), dict(band, wind_band_kn=15, reference=None)]
    return out


def readable(page):
    """Smallest contrast between any drawn text and the page behind it."""
    return page.evaluate("""() => {
      const canvas = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
      const light = color => { canvas.fillStyle = color; canvas.fillRect(0, 0, 1, 1);
        const v = [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3).map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
      const behind = e => { for (; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (c !== 'rgba(0, 0, 0, 0)') return c; } return 'white'; };
      return Math.min(...[...document.querySelectorAll('h1,h2,small,p,a,li,th,td,summary,.id')].filter(e => e.checkVisibility()).map(e => {
        const [a, b] = [light(getComputedStyle(e).color), light(behind(e))].sort((x, y) => y - x);
        return (a + .05) / (b + .05); }));
    }""")


def check(folder, channel=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    made = report()
    (folder / "debrief.html").write_text(debrief.render(made), encoding="utf-8")
    ids, errors, contrast = [r["id"] for r in made["rows"]], [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel)
        for name, width in SCREENS:
            for scheme in ("light", "dark"):
                page = browser.new_page(viewport=dict(width=width, height=844), color_scheme=scheme)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                page.goto((folder / "debrief.html").as_uri())
                where = f"{name} {scheme}"
                fits = lambda: page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert fits(), f"{where} scrolls sideways"
                rows = page.locator("tr[data-id]")
                assert rows.evaluate_all("all => all.map(r => r.dataset.id)") == ids, where
                assert rows.evaluate_all("all => all.every(r => r.children.length === 4 && r.getBoundingClientRect().height > 0)"), where
                assert page.get_by_role("columnheader", name="How we know").count() == len(debrief.TITLES), f"{where} lost its table meaning"
                assert page.locator("details[open]").count() == 0, f"{where} shows evidence at once"
                stacked = page.locator("tr[data-id=R1]").evaluate(
                    "r => r.children[1].getBoundingClientRect().top >= r.children[0].getBoundingClientRect().bottom - 1")
                assert stacked == (width < 700), f"{where} has the wrong layout"
                if stacked:
                    label = page.locator("tr[data-id=R1] .sure").evaluate("e => getComputedStyle(e, '::before').content")
                    assert "How sure" in label, f"{where} does not name its columns"
                tap = page.locator("nav a").evaluate_all("all => Math.min(...all.map(a => a.getBoundingClientRect().height))")
                assert tap >= 36, f"{where} has links too small to tap: {tap}"
                assert page.locator(".card").evaluate("t => t.getBoundingClientRect().right <= innerWidth"), f"{where} cuts the target card"
                contrast.append(readable(page))
                assert contrast[-1] >= 4.5, f"{where} contrast {contrast[-1]:.2f}"
                page.screenshot(path=folder / f"{name}-{scheme}.png")
                page.locator("tr[data-id=R3] summary").click()
                assert page.locator("tr[data-id=R3] details ul").is_visible() and fits(), f"{where} breaks with evidence open"
                page.locator("nav a", has_text="Errors").click()
                assert page.locator("#E").is_visible()
                page.close()
        # Paper, asked for from a dark screen.
        page = browser.new_page(viewport=dict(width=794, height=1123), color_scheme="dark")
        page.goto((folder / "debrief.html").as_uri())
        page.emulate_media(media="print")
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") in ("rgb(255, 255, 255)", "color(srgb 1 1 1)"), "prints dark"
        assert not page.locator("nav").is_visible() and not page.locator("tr[data-id=R3] details").is_visible()
        assert page.locator("tr[data-id=R1] > *").evaluate_all("all => new Set(all.map(c => Math.round(c.getBoundingClientRect().top))).size") == 1
        page.pdf(path=folder / "debrief.pdf", format="A4")
        browser.close()
    assert not errors, errors
    return dict(rows=len(ids), screens=len(SCREENS) * 2, lowest_contrast=round(min(contrast), 2), page_errors=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", help="directory to keep the page and screenshots in")
    parser.add_argument("--channel", help="installed browser to use, such as msedge")
    a = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(check(a.keep or folder, a.channel), sort_keys=True))
