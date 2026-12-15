"""Real-browser smoke check against the local aggregate API."""
import json,subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright

def main():
    p=subprocess.Popen([sys.executable,'-m','uvicorn','dashboard.api:app','--host','127.0.0.1','--port','8765'])
    base='http://127.0.0.1:8765'
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(base+'/health',timeout=1) as r:
                    if r.status==200:break
            except OSError:time.sleep(.25)
        else:raise RuntimeError('Local API did not start')
        with urllib.request.urlopen(base+'/api/v1/evidence') as r:d=json.load(r)
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page(viewport={'width':1280,'height':900})
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(base)
            page.locator('#content').wait_for(state='visible')
            assert '65,648' in page.locator('#kpis').inner_text()
            assert page.locator('#years tr').count()==len([x for x in d['cohort']['years'] if x['year']>=2013])
            page.select_option('#year-filter','1968')
            assert page.locator('#years tr').count()==len(d['cohort']['years'])
            page.select_option('#year-metric','prevalence')
            assert page.locator('#year-chart svg').count()==1
            assert '85.45%' in page.locator('#year-detail').inner_text()
            page.select_option('#model-metric','brier')
            assert 'Not applicable' in page.locator('#model-chart').inner_text()
            assert page.locator('nav a[href="#calibration-title"]').count()==1
            page.locator('nav a[href="#calibration-title"]').click()
            assert page.url.endswith('#calibration-title')
            with page.expect_download() as download:
                page.locator('nav a[href="/api/v1/export/markdown"]').click()
            assert download.value.suggested_filename=='safetylens-research-report.md'
            page.select_option('#cal-model','balanced_logistic_sigmoid')
            page.select_option('#target','0.99')
            model=next(x for x in d['calibration']['models'] if x['id']=='balanced_logistic_sigmoid')
            assert f"{100*model['operating']['0.99']['recall']:.2f}%" in page.locator('#operating').inner_text()
            assert page.locator('#reliability svg').count()==1
            assert page.locator('#bins tr').count()==len(model['bins'])
            assert not errors,errors
            page.set_viewport_size({'width':390,'height':844})
            assert page.locator('#content').is_visible()
            browser.close()
        print('Chromium dashboard smoke check passed')
    finally:
        p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait()
if __name__=='__main__':main()
