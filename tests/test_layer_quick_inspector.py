"""Focused layer inspector: direct flags, atomic groups and selection safety."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'free',elements:validElements([
          {kind:'text',text:'Заголовок',x:10,y:15,w:25,h:15,font:24},
          {kind:'rect',x:50,y:45,w:20,h:15,group:'test'},
          {kind:'ellipse',x:72,y:45,w:15,h:15,group:'test'}
        ])},
        {...blank(),heading:'Обычный слайд'}
      ]});selected=0;changed();
      window.originalDeck=JSON.stringify(project);
      simplifyPublicStudio();
    }""")
    assert p.locator('#layerQuickOpen').is_visible()
    p.click('#layerQuickOpen')
    assert p.locator('#layerList').is_visible()
    assert p.locator('#freePanel').is_hidden()
    assert p.locator('#layerQuickOpen').get_attribute('aria-expanded')=='true'
    assert p.locator('#toggleProps').get_attribute('aria-expanded')=='false'
    p.click('[data-layer-index="1"]')
    assert p.evaluate('window.studioLayerSelection()')==[1,2]
    p.click('[data-layer-index="0"]',modifiers=['Shift'])
    assert p.evaluate('window.studioLayerSelection()')==[0,1,2]
    p.click('[data-layer-action="locked"][data-layer-target="1"]')
    assert p.evaluate('slide().elements.map(o=>o.locked)')==[False,True,True]
    assert p.locator('#layerDelete').is_disabled()
    p.click('[data-layer-action="locked"][data-layer-target="2"]')
    assert p.evaluate('slide().elements.every(o=>!o.locked)')
    p.click('[data-layer-action="hidden"][data-layer-target="1"]')
    assert p.evaluate('slide().elements.map(o=>o.hidden)')==[False,True,True]
    assert p.locator('#stage [data-element="1"]').count()==0
    p.click('#undo')
    assert p.evaluate('slide().elements.every(o=>!o.hidden)')
    p.click('[data-layer-index="0"]')
    p.click('#layerPropertiesOpen')
    assert p.locator('#freePanel').is_visible()
    p.evaluate("""()=>{
      const old=slide().elements[0];
      slide().elements[0]={...old,font:32};changed();
    }""")
    p.click('#layerQuickOpen')
    p.click('[data-layer-action="locked"][data-layer-target="0"]')
    assert p.evaluate('slide().elements[0].locked')
    p.click('[data-layer-action="locked"][data-layer-target="0"]')
    assert p.evaluate('!slide().elements[0].locked && slide().elements[0].font===32')
    p.locator('#thumbs .thumb').nth(1).click()
    assert p.locator('#layerQuickOpen').is_hidden()
    assert p.evaluate("!document.querySelector('.workspace').classList.contains('layers-only')")
    assert not errors,errors
    browser.close()
    print('PASS: focused layers, grouped flags, undo, selection and updated object references')
