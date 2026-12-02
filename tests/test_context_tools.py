"""Contextual toolbar updates native editable objects and preserves selection safety."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    assert p.locator('#contextTools').is_hidden()
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[
        {kind:'text',text:'Исходный текст',x:10,y:15,w:40,h:15,font:24,color:'#182b48'},
        {kind:'rect',x:55,y:15,w:30,h:30,color:'#285c89'}
      ]}]});selected=0;changed();
    }""")
    p.select_option('#elementSelect','0')
    assert p.locator('#contextTextTools').is_visible()
    assert p.locator('#contextEditText').is_visible()
    p.click('#contextEditText')
    assert p.evaluate("document.activeElement.isContentEditable")
    p.keyboard.press('Escape')
    assert p.evaluate("slide().elements[0].text==='Исходный текст'")
    p.click('#contextBold')
    assert p.evaluate('slide().elements[0].bold') is True
    assert p.locator('#contextBold').get_attribute('aria-pressed')=='true'
    p.fill('#contextSize','36')
    p.locator('#contextSize').press('Tab')
    assert p.evaluate('slide().elements[0].font')==36
    assert p.evaluate('slide().elements[0].text')=='Исходный текст'
    p.select_option('#contextAlign','center')
    assert p.evaluate('slide().elements[0].align')=='center'
    p.click('#undo')
    assert p.evaluate('slide().elements[0].align')=='left'
    p.select_option('#elementSelect','1')
    assert p.locator('#contextTools').is_visible()
    assert p.locator('#contextTextTools').is_hidden()
    assert p.locator('#contextEditText').is_hidden()
    p.fill('#contextOpacity','75')
    p.locator('#contextOpacity').press('Tab')
    assert p.evaluate('slide().elements[1].opacity')==75
    p.evaluate('slide().elements[1].locked=true;changed()')
    assert p.locator('#contextTools').is_hidden()
    p.select_option('#elementSelect','0')
    p.evaluate('slide().elements[0].group="group";slide().elements[1].group="group";changed()')
    assert p.locator('#contextTools').is_hidden()
    browser.close()
    print('PASS: contextual text and shape formatting, undo, preserved content, locked/grouped selection')
