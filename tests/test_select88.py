from pathlib import Path
import re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),layout:'free',elements:[{kind:'rect',x:10,y:10,w:20,h:20},{kind:'text',text:'Данные',x:35,y:10,w:25,h:20},{kind:'rect',x:10,y:40,w:20,h:20,locked:true,group:'guard'},{kind:'rect',x:35,y:40,w:20,h:20,group:'guard'},{kind:'rect',x:60,y:40,w:20,h:20,hidden:true}]}]});selected=0;changed()}""")
    p.locator('#selectAllObjects').evaluate('e=>e.click()')
    assert p.evaluate('studioLayerSelection()')==[0,1]
    assert not p.locator('#duplicateObjects').is_disabled()
    p.evaluate("stage.focus()")
    p.keyboard.press('Control+a')
    assert p.evaluate('studioLayerSelection()')==[0,1]
    p.evaluate("""()=>{const e=document.createElement('div');e.contentEditable='plaintext-only';e.textContent='Редактирование';stage.append(e);e.focus()}""")
    before=p.evaluate('JSON.stringify(project)')
    p.keyboard.press('Control+d')
    assert p.evaluate('JSON.stringify(project)')==before
    p.evaluate("slide().elements.forEach(o=>o.locked=true);changed()")
    assert p.locator('#selectAllObjects').is_disabled()
    b.close()
    print('PASS: protected groups excluded, button and keyboard consistent, text editing safe')
