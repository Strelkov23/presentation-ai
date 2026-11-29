"""Browser chat: explicit visible context, follow-up, plain text, no mutation."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=editor_html()))
    page.route('**/api/models',lambda route:route.fulfill(json={'models':['local:7b']}))
    requests=[]
    def chat(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={'answer':'<b>Ответ</b>'})
    page.route('**/api/chat',chat)
    page.goto('http://127.0.0.1:8765/')
    page.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),heading:'Экономика',body:'Выпуск 120 тонн.',notes:'Скрытые заметки'}]});selected=0;changed();window.before=JSON.stringify(project);
      document.getElementById('assistantChatOpen').click();
    }""")
    page.wait_for_function("!document.getElementById('assistantChatSend').disabled")
    page.fill('#assistantChatQuestion','Что такое выпуск?')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('<b>Ответ</b>')")
    assert requests[0]['context']=='' and requests[0]['history']==[]
    assert page.locator('#assistantChatLog b').count()==0
    page.check('#assistantChatContext')
    page.fill('#assistantChatQuestion','Уточни')
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Уточни')")
    assert 'Выпуск 120 тонн.' in requests[1]['context'] and 'Скрытые заметки' not in requests[1]['context']
    assert requests[1]['history']==[{'question':'Что такое выпуск?','answer':'<b>Ответ</b>'}]
    assert page.evaluate('JSON.stringify(project)===before')
    page.click('#assistantChatClear')
    assert page.locator('#assistantChatLog').inner_text()==''
    assert page.locator('#assistantChatThreads option').count()==2
    browser.close()
    print('PASS: assistant dialogue, follow-up, explicit slide context, no project mutation')
