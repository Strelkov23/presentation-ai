"""Public creator is compact, and original generation controls remain functional."""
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
    assert p.input_value('#quickStyle')=='auto-topic'
    assert p.input_value('#genTheme')=='auto-topic'
    assert p.locator('#makeai').is_visible() and not p.locator('#make').is_visible()
    assert p.locator('#topic').is_visible() and p.locator('#count').is_visible()
    assert p.locator('#material').is_visible() and p.locator('#docfiles').is_visible()
    for control in ['#genTask','#genTheme','#genmode','#browserModel','#loadmodels','#autoFinish','#genProof','#genIcons']:
        assert not p.locator(control).is_visible(), (control,p.locator(control).evaluate('(el)=>({html:el.outerHTML,parents:[el.closest("details")?.outerHTML.slice(0,250),el.closest("#createAdvanced")?.open],style:getComputedStyle(el).visibility})'))
    assert p.is_checked('#autoFinish') and p.is_checked('#genIcons')
    assert not p.is_checked('#genProof')
    for control in ['#autoFinish','#genProof','#genIcons','#creationImages','#genArt','#genRhythm']:
        assert p.locator(control).evaluate('(el)=>!!el.closest("#createAdvanced")'),control
    assert p.locator('#creationImageReview').evaluate('(el)=>!el.closest("#createAdvanced")')
    p.click('#createStyleDetails > summary')
    p.select_option('#quickStyle','science')
    assert p.input_value('#genTheme')=='science'
    p.select_option('#count','5')
    assert p.locator('#createSources').get_attribute('open') is not None
    p.locator('#docfiles').set_input_files({'name':'test.txt','mimeType':'text/plain','buffer':'Материал для презентации.'.encode()})
    p.wait_for_function("document.getElementById('material').value.includes('Материал для презентации.')")
    assert 'test.txt' in p.input_value('#material')
    p.locator('#createAdvanced > summary').click()
    p.select_option('#genmode','summary')
    assert p.locator('#make').is_visible() and not p.locator('#makeai').is_visible()
    p.select_option('#genmode','browser')
    p.locator('#createAdvanced > summary').click()
    p.fill('#topic','Госплан')
    p.evaluate("""()=>{PresentationBrowserAI.generate=async(r,progress)=>{
      window.lastBrowserRequest=r;progress('Генерация слайдов');
      return {slides:Array.from({length:r.count},(_,i)=>({heading:i?'Тезис '+i:r.topic,layout:i?'body':'title',body:i?'Описание '+i:''})),warning:'Тест'};
    }}""")
    p.click('#makeai')
    p.wait_for_function("project.slides[0].heading==='Госплан'")
    assert p.evaluate('project.slides.length')==5
    assert p.evaluate('project.theme.id')=='science'
    assert 'Материал для презентации.' in p.evaluate('window.lastBrowserRequest.material')
    assert p.evaluate('window.lastBrowserRequest.count')==5
    assert not errors,errors
    browser.close()
    print('PASS: simple creator, hidden expert controls, automatic file import, palette and slide count applied')
