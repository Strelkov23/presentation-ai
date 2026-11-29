"""Opt-in persistence, thread isolation, restoration and deletion."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1000})
    ctx.route('http://127.0.0.1:8765/',lambda route:route.fulfill(content_type='text/html',body=editor_html()))
    ctx.route('**/api/models',lambda route:route.fulfill(json={'models':['local:7b']}))
    requests=[]
    def chat(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={'answer':'Ответ '+requests[-1]['question']})
    ctx.route('**/api/chat',chat)
    page=ctx.new_page()
    page.goto('http://127.0.0.1:8765/')
    key='presentation-ai-assistant-dialogs-v1'
    def open_chat(p):
        p.evaluate("document.getElementById('assistantChatOpen').click()")
        p.wait_for_function("!document.getElementById('assistantChatSend').disabled")
    def ask(p,q):
        p.fill('#assistantChatQuestion',q);p.click('#assistantChatSend')
        p.wait_for_function("(q)=>document.getElementById('assistantChatLog').textContent.includes('Ответ '+q)",arg=q)
    open_chat(page)
    ask(page,'Первый вопрос')
    assert page.evaluate('(k)=>localStorage.getItem(k)',key) is None
    page.check('#assistantChatRemember')
    first=page.locator('#assistantChatThreads').input_value()
    page.click('#assistantChatClear')
    second=page.locator('#assistantChatThreads').input_value()
    assert first!=second
    ask(page,'Второй вопрос')
    assert requests[-1]['history']==[]
    page.locator('#assistantChatThreads').select_option(first)
    ask(page,'Уточнение')
    assert requests[-1]['history']==[{'question':'Первый вопрос','answer':'Ответ Первый вопрос'}]
    page.reload();open_chat(page)
    assert page.locator('#assistantChatRemember').is_checked()
    assert page.locator('#assistantChatThreads option').count()==2
    assert 'Ответ Уточнение' in page.locator('#assistantChatLog').inner_text()
    page.locator('#assistantChatThreads').select_option(second)
    assert 'Первый вопрос' not in page.locator('#assistantChatLog').inner_text()
    page.on('dialog',lambda dialog:dialog.accept())
    page.click('#assistantChatDelete')
    assert page.locator('#assistantChatThreads option').count()==1
    page.uncheck('#assistantChatRemember')
    assert page.evaluate('(k)=>localStorage.getItem(k)',key) is None
    assert 'Ответ Уточнение' in page.locator('#assistantChatLog').inner_text()
    page.check('#assistantChatRemember')
    other=ctx.new_page();other.goto('http://127.0.0.1:8765/');open_chat(other)
    other.on('dialog',lambda dialog:dialog.accept())
    other.click('#assistantChatErase')
    page.wait_for_function("!document.getElementById('assistantChatRemember').checked")
    ask(page,'Новый вопрос')
    assert page.evaluate('(k)=>localStorage.getItem(k)',key) is None
    page.reload();open_chat(page)
    assert not page.locator('#assistantChatRemember').is_checked()
    assert page.locator('#assistantChatLog').inner_text()==''
    browser.close()
    print('PASS: opt-in persistence, independent threads, reload, deletion, cross-tab clear protection')
