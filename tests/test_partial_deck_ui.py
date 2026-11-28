"""Recover a partial deck explicitly, retain the previous deck on failure, and support undo."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.on('dialog',lambda d:d.accept())
    p.set_content(editor_html())
    p.evaluate('simplifyPublicStudio()')
    p.click('#generate')
    p.fill('#topic','Госплан')
    p.select_option('#count','5')
    p.evaluate("""()=>{window.previousProject=JSON.stringify(project);PresentationBrowserAI.generate=async()=>{
      const error=Error('Ответ модели неполный');error.partialDeck={requestedCount:5,warning:'Неполный черновик: 3 из 5',slides:[
        {heading:'Госплан',layout:'title',body:'Экономическое планирование'},
        {heading:'Назначение',layout:'body',body:'Координация производственных планов'},
        {heading:'Методы',layout:'body',body:'Сопоставление ресурсов и потребностей'}
      ]};throw error;
    }}""")
    p.click('#makeai')
    p.wait_for_function("!document.getElementById('openPartialDeck').hidden")
    assert p.evaluate('JSON.stringify(project)===previousProject')
    assert '3 из 5' in p.locator('#openPartialDeck').inner_text()
    p.click('#openPartialDeck')
    p.wait_for_function("project.slides[0].heading==='Госплан'")
    assert p.evaluate('project.slides.length')==3
    assert p.locator('#gen').is_hidden()
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===previousProject')
    browser.close()
    print('PASS: explicit partial recovery, previous deck preserved until approval, undo')
