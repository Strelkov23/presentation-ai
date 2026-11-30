"""Public contextual commands must reuse the editor's guarded mutations."""
from playwright.sync_api import sync_playwright
from browser_harness import editor_html

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.set_content(editor_html())
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:validElements([
        {kind:'text',text:'Исходный текст',x:10,y:15,w:25,h:15,font:24},
        {kind:'rect',x:50,y:45,w:20,h:15}
      ])}]});selected=0;changed();
      simplifyPublicStudio();
      document.getElementById('elementSelect').value='0';
      document.getElementById('elementSelect').dispatchEvent(new Event('change'));
    }""")
    assert p.locator('.right').is_hidden()
    assert p.locator('#contextTools').is_visible()
    assert p.locator('#contextDuplicate').is_visible()
    assert p.locator('#contextGroup').is_hidden()
    p.click('#contextDuplicate')
    assert p.evaluate('slide().elements.length')==3
    assert p.evaluate("slide().elements[2].text==='Исходный текст'")
    p.click('#undo')
    assert p.evaluate('slide().elements.length')==2
    p.evaluate("document.getElementById('selectAllObjects').click()")
    assert p.locator('#contextTextTools').is_hidden()
    assert p.locator('#contextGroup').is_visible()
    p.click('#contextGroup')
    assert p.evaluate("slide().elements.every(o=>o.group&&o.group===slide().elements[0].group)")
    assert p.locator('#contextUngroup').is_visible()
    p.click('#contextUngroup')
    assert p.evaluate("slide().elements.every(o=>!o.group)")
    p.click('#contextDelete')
    assert p.evaluate('slide().elements.length')==0
    p.click('#undo')
    assert p.evaluate('slide().elements.length')==2
    p.evaluate("""()=>{
      document.getElementById('selectAllObjects').click();
      window.studioLayerFlag('locked');
    }""")
    assert p.evaluate("slide().elements.every(o=>o.locked)")
    p.evaluate("""()=>{
      document.getElementById('elementSelect').value='0';
      document.getElementById('elementSelect').dispatchEvent(new Event('change'));
    }""")
    assert p.locator('#contextCommands').is_hidden()
    assert p.locator('#contextTextTools').is_hidden()
    p.evaluate("document.getElementById('contextDelete').click()")
    assert p.evaluate('slide().elements.length')==2
    assert not errors,errors
    browser.close()
    print('PASS: public context actions, groups, undo and locked object safety')
