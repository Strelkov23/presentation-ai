"""Browser selection, verified quote display, history restoration and no mutation."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=editor_html()))
    page.route('**/api/models',lambda route:route.fulfill(json={'models':['local:7b']}))
    a,b='a'*64,'b'*64
    page.route('**/api/knowledge/list',lambda route:route.fulfill(json={'documents':[{'id':a,'name':'А.txt'},{'id':b,'name':'Б.txt'}]}))
    requests=[]
    def chat(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={'answer':'Выпуск 120 тонн [K1].','sources':[{'id':'K1','name':'А.txt','location':'[Страница 2]','position':1,'quote':'Выпуск составил 120 тонн.'}]})
    page.route('**/api/chat-knowledge',chat)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("window.before=JSON.stringify(project);document.getElementById('assistantChatOpen').click()")
    page.wait_for_function("!document.getElementById('assistantChatSend').disabled")
    page.check('#assistantChatRemember')
    page.locator('#assistantChatKnowledgePanel summary').click()
    page.check('#assistantChatKnowledge')
    page.wait_for_function("document.getElementById('assistantChatDocuments').options.length===2")
    assert page.locator('#assistantChatSend').is_disabled()
    page.locator('#assistantChatDocuments').select_option([a])
    page.fill('#assistantChatSearch','выпуск')
    page.fill('#assistantChatQuestion','Каков выпуск?')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Выпуск 120 тонн')")
    assert requests[0]['doc_ids']==[a] and requests[0]['query']=='выпуск'
    page.locator('#assistantChatLog details summary').click()
    assert 'Выпуск составил 120 тонн.' in page.locator('#assistantChatLog').inner_text()
    assert page.evaluate('JSON.stringify(project)===before')
    page.reload()
    page.evaluate("document.getElementById('assistantChatOpen').click()")
    page.wait_for_function("!document.getElementById('assistantChatSend').disabled")
    assert not page.locator('#assistantChatKnowledge').is_checked()
    assert 'Выпуск составил 120 тонн.' in page.locator('#assistantChatLog').text_content()
    browser.close()
    print('PASS: document-mode scope, quotes, persistence and no project mutation')
