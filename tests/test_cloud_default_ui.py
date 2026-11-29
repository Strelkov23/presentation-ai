"""Cloud-first UX and persistent review report, with mocked HTTPS API."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
import json
ORIGIN='https://presentation-ai-pilot.example.workers.dev'
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    html=editor_html().replace('Object.freeze({enabled:false})','Object.freeze({enabled:true})')
    assert 'Object.freeze({enabled:true})' in html
    calls=[]
    def route(r):
        path=r.request.url[len(ORIGIN):]
        if path=='/':
            r.fulfill(content_type='text/html',body=html)
        elif path=='/api/public/status':
            calls.append('status');r.fulfill(json={'ready':True})
        elif path=='/api/public/generate':
            calls.append('generate')
            data=r.request.post_data_json
            assert data['topic']=='Экономика'
            assert 'model' not in data
            slides=[{'layout':'title' if i==0 else 'body','heading':'Экономика' if i==0 else 'Тема '+str(i),'body':'' if i==0 else ('Межотраслевой баланс согласует ресурсы.' if i==1 else 'Самостоятельный тезис '+str(i)), 'notes':'','source':'','kicker':''} for i in range(5)]
            r.fulfill(json={'slides':slides,'report':{'term_coverage':{'visible':['межотраслевой баланс'],'notes_only':[],'absent':[]},'review_status':'improved'}})
        else:r.abort()
    page.route(ORIGIN+'/**',route)
    page.goto(ORIGIN+'/')
    assert page.input_value('#genmode')=='hosted'
    assert page.locator('#genmode option[value=ai]').count()==0
    assert page.locator('#genmode option[value=browser]').count()==1
    page.evaluate("""()=>{
      document.getElementById('generate').click();
      document.getElementById('topic').value='Экономика';
      document.getElementById('count').value='5';
      document.getElementById('genTerms').value='межотраслевой баланс';
      document.getElementById('autoFinish').checked=false;
      document.getElementById('genProof').checked=false;
      if(document.getElementById('creationImages'))document.getElementById('creationImages').value='none';
    }""")
    assert page.locator('#loadmodels').is_hidden()
    page.once('dialog',lambda d:d.dismiss())
    page.click('#makeai')
    assert calls==[]
    page.on('dialog',lambda d:d.accept())
    page.click('#makeai')
    page.wait_for_function("document.getElementById('lastAiReportOpen').disabled===false")
    assert calls==['status','generate']
    page.click('#lastAiReportOpen')
    assert 'Содержание уточнено' in page.locator('#lastAiReportBody').inner_text()
    assert 'межотраслевой баланс' in page.locator('#lastAiCurrentTerms').inner_text()
    page.click('#lastAiReportClose')
    page.evaluate("document.getElementById('generate').click()")
    page.select_option('#genmode','browser')
    assert page.locator('#loadmodels').is_visible()
    browser.close()
    print('PASS: cloud default, explicit consent, no model downloads, retained report and explicit fallback')
