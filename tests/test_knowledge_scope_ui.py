"""Browser: explicit document scope reaches search and resets stale results."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    html=editor_html()
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=html))
    a,b='a'*64,'b'*64
    docs=[{'id':i,'name':name,'characters':50,'truncated':False,'warnings':[]} for i,name in [(a,'А.txt'),(b,'Б.txt')]]
    page.route('**/api/knowledge/list',lambda route:route.fulfill(json={'documents':docs}))
    requests=[]
    def search(route):
        payload=route.request.post_data_json;requests.append(payload)
        ids=payload.get('doc_ids',[a,b])
        route.fulfill(json={'results':[{'doc_id':i,'name':next(d['name'] for d in docs if d['id']==i),'body':'Тезис','position':1,'location':'','matched_terms':1,'total_terms':1} for i in ids]})
    page.route('**/api/knowledge/search',search)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("document.getElementById('kbList').click()")
    page.wait_for_function("document.getElementById('kbScope').options.length===3")
    page.locator('#kbScope').select_option([b],force=True)
    page.evaluate("document.getElementById('kbQuery').value='Тезис';document.getElementById('kbSearch').click()")
    page.wait_for_function("document.querySelectorAll('#kbResults input').length===1")
    assert requests[-1]['doc_ids']==[b]
    assert 'Б.txt' in page.locator('#kbResults').text_content()
    page.locator('#kbScope').select_option([a,b],force=True)
    assert page.locator('#kbResults input').count()==0
    page.evaluate("document.getElementById('kbSearch').click()")
    page.wait_for_function("document.querySelectorAll('#kbResults input').length===2")
    assert requests[-1]['doc_ids']==[a,b]
    browser.close()
    print('PASS: document scope in search payload and stale-result reset')
