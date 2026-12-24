"""Optional headless integration check. No private files needed for the CI fixture."""
import argparse
import json
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright

from test_replay import fixture
from coach.replay import build_payload, render_html


def validate(path):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width":1366,"height":900}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(Path(path).resolve().as_uri())
        page.wait_for_function('typeof replay !== "undefined"')
        result = page.evaluate("""() => {
          const d=JSON.parse(document.getElementById('payload').textContent);
          let gapChecks=0, endpointChecks=0, interpolationChecks=0;
          for(const t of d.tracks){
            for(const e of t.edges){
              const a=Math.round((e.start_us+e.end_us)/2),s=ReplayModel.sample(t,a);
              if(e.gap&&a>e.start_us&&a<e.end_us){
                if(s.position!==null||s.speed_mps!==null)throw Error('gap bridged');gapChecks++;
              }else if(!e.gap&&a>e.start_us&&a<e.end_us){
                if(s.position_status!=='estimated between fixes'||s.speed_mps!==e.speed_mps)throw Error('bad interpolation');interpolationChecks++;
              }
            }
            for(const f of t.fixes){
              const s=ReplayModel.sample(t,f.utc_us);
              if(f.quality==='valid'&&(!s.position||s.position.lat_deg!==f.lat_deg||s.position.lon_deg!==f.lon_deg))throw Error('bad exact fix');
              if(f.quality!=='valid'&&s.position!==null)throw Error('ambiguous fix exposed');
              endpointChecks++;
            }
          }
          const span=d.end_us-d.start_us,a=d.start_us+Math.round(span*.1),b=d.start_us+Math.round(span*.8);
          replay.selectInterval(a,b);replay.setCursor(a+Math.round((b-a)*.1));
          const s=replay.state();
          if(s.start!==a||s.end!==b||s.cursor!==a+Math.round((b-a)*.1))throw Error('bad interval state');
          if(Number(document.getElementById('cursor').value)!==s.cursor)throw Error('slider not linked');
          return {gapChecks,endpointChecks,interpolationChecks,tracks:d.tracks.length,interval:true};
        }""")
        assert page.locator("#evidence tr").count()==result["tracks"]
        # Seek on plot, then verify all views share the same cursor via evidence state.
        page.locator("#speed").click(position={"x":220,"y":100})
        assert page.evaluate("Number(document.getElementById('cursor').value) === replay.state().cursor")
        if result["tracks"] > 1:
            page.locator("#boats input").nth(1).uncheck()
            assert page.locator("#evidence tr").count()==result["tracks"]-1
            page.locator("#boats input").nth(1).check()
        page.locator("#rate").select_option("1")
        page.evaluate("replay.setCursor(replay.state().start)")
        page.locator("#play").click()
        before=page.evaluate("replay.state().cursor")
        page.wait_for_timeout(250)
        page.locator("#play").click()
        assert page.evaluate("replay.state().cursor")>before
        page.locator("#start").fill("500")
        page.locator("#end").fill("400")
        page.locator("#apply").click()
        assert page.locator("#error").inner_text()
        page.locator("#reset").click()
        assert not page.locator("#error").inner_text()
        page.set_viewport_size({"width":390,"height":844})
        page.wait_for_timeout(150)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors, errors
        browser.close()
        return {**result,"interactive_controls":"passed","mobile_width":"passed","page_errors":len(errors)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-html")
    args=parser.parse_args()
    if args.private_html:
        print(json.dumps(validate(args.private_html),sort_keys=True))
    else:
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"fixture.html"
            obs,cohorts=fixture()
            path.write_text(render_html(build_payload(obs,cohorts,["GER 2","GBR 4"])))
            print(json.dumps(validate(path),sort_keys=True))
