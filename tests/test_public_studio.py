"""Public simplified creator: all existing controls remain wired."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda e: errors.append(str(e)))
    p.on('dialog',lambda d:d.accept())
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#generate')
    assert p.input_value('#genmode')=='browser'
    assert p.input_value('#genTheme')=='auto-topic'
    assert p.locator('#makeai').is_visible() and not p.locator('#make').is_visible()
    assert p.locator('#topic').is_visible()
    assert not p.locator('#material').is_visible()
    p.locator('summary').filter(has_text='Добавить текст или загрузить').click()
    assert p.locator('#material').is_visible()
    p.locator('summary').filter(has_text='Способ создания').click()
    p.select_option('#genmode','summary')
    assert p.locator('#make').is_visible() and not p.locator('#makeai').is_visible()
    p.select_option('#genmode','browser')
    p.fill('#topic','Госплан')
    p.evaluate("""()=>{PresentationBrowserAI.generate=async(r)=>({slides:Array.from({length:r.count},(_,i)=>({heading:i?'Тезис '+i:r.topic,layout:i?'body':'title',body:i?'Описание '+i:''})),warning:'Тест'})}""")
    p.click('#makeai')
    p.wait_for_function("project.slides[0].heading==='Госплан'")
    assert not errors,errors
    browser.close()
    print('PASS: public creator defaults, simplified controls, explicit fallback, browser AI UI')
