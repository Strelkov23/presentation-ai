"""A removed selected source never silently changes scope to all documents."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    html=editor_html()
    a,b='a'*64,'b'*64
    docs=[{'id':i,'name':name,'characters':50,'truncated':False,'warnings':[]} for i,name in [(a,'А.txt'),(b,'Б.txt')]]
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=html))
    page.route('**/api/knowledge/list',lambda route:route.fulfill(json={'documents':docs}))
    requests=[]
    def search(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={'results':[]})
    page.route('**/api/knowledge/search',search)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("document.getElementById('kbList').click()")
    page.wait_for_function("document.getElementById('kbScope').options.length===3")
    page.locator('#kbScope').select_option([b],force=True)
    docs.pop()
    page.evaluate("document.getElementById('kbList').click()")
    page.wait_for_function("document.getElementById('kbScope').textContent.includes('Недоступный документ')")
    page.evaluate("document.getElementById('kbQuery').value='Тезис';document.getElementById('kbSearch').click()")
    page.wait_for_function("document.getElementById('kbStatus').textContent.includes('Совпадений нет')")
    assert requests[-1]['doc_ids']==[b]
    page.locator('#kbScope').select_option([''],force=True)
    page.evaluate("document.getElementById('kbSearch').click()")
    page.wait_for_function("document.getElementById('kbStatus').textContent.includes('Совпадений нет')")
    assert 'doc_ids' not in requests[-1]
    browser.close()
    print('PASS: deleted document scope remains explicit until user changes it')
