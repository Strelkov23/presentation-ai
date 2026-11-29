"""Public static search without an AI model; consent, links and history."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    page.route('https://slides.example.org/',lambda route:route.fulfill(content_type='text/html',body=editor_html()))
    requests=[]
    excerpt='Планирование производства связывает потребности предприятий с доступными производственными ресурсами.'
    def search(route):
        requests.append(route.request.url)
        route.fulfill(json={'query':{'pages':[{'pageid':123,'ns':0,'index':1,'title':'Планирование','extract':excerpt}]}},
                      headers={'Access-Control-Allow-Origin':'*'})
    page.route('https://ru.wikipedia.org/w/api.php?**',search)
    page.goto('https://slides.example.org/')
    page.evaluate("window.before=JSON.stringify(project);document.getElementById('assistantChatOpen').click()")
    assert page.locator('#assistantChatSend').is_disabled()
    page.check('#assistantChatRemember')
    page.locator('#assistantChatWebPanel summary').click()
    page.check('#assistantChatWeb')
    page.fill('#assistantChatWebQuery','планирование')
    page.fill('#assistantChatQuestion','Личная информация, не передавать')
    page.once('dialog',lambda dialog:dialog.dismiss())
    page.click('#assistantChatSend')
    assert not requests
    page.once('dialog',lambda dialog:dialog.accept())
    page.click('#assistantChatSend')
    page.wait_for_function("document.getElementById('assistantChatLog').textContent.includes('Найденные выдержки')")
    assert len(requests)==1 and 'gsrsearch=' in requests[0]
    assert 'Личная' not in requests[0]
    assert page.locator('#assistantChatLog a').get_attribute('href')=='https://ru.wikipedia.org/?curid=123'
    assert page.evaluate('JSON.stringify(project)===before')
    page.reload()
    page.evaluate("document.getElementById('assistantChatOpen').click()")
    assert page.locator('#assistantChatLog a').get_attribute('href')=='https://ru.wikipedia.org/?curid=123'
    assert not page.locator('#assistantChatWeb').is_checked()
    browser.close()
    print('PASS: opt-in Wikipedia lookup on static site, source link and history')
