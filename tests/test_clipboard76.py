from pathlib import Path
import re, io, base64
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),layout:'free',heading:'Исходный',elements:[{kind:'rect',x:10,y:15,w:40,h:30,color:'#dddddd',group:'g-original'},{kind:'text',x:12,y:18,w:36,h:22,text:'Скопированный тезис',font:24,bold:true,color:'#223344',group:'g-original'}]},{...blank(),layout:'free',heading:'Получатель',elements:[{kind:'rect',x:5,y:5,w:5,h:5,color:'#333333'}]}]});selected=0;changed();window.original=JSON.stringify(project.slides[0])}""")
    p.locator('#copyObjectSelection').evaluate('b=>b.click()')
    p.evaluate('selected=1;refresh()')
    assert not p.locator('#pasteObjectSelection').is_disabled()
    p.locator('#pasteObjectSelection').evaluate('b=>b.click()')
    r=p.evaluate('slide().elements')
    assert len(r)==3,r
    assert r[1]['group']==r[2]['group'] and r[1]['group']!='g-original'
    assert r[2]['text']=='Скопированный тезис' and r[2]['bold'] and r[2]['font']==24
    assert p.evaluate('JSON.stringify(project.slides[0])===window.original')
    p.click('#undo')
    assert p.evaluate('selected===1&&slide().elements.length===1')
    p.click('#redo')
    assert p.evaluate('selected===1&&slide().elements.length===3')
    p.locator('#pasteObjectSelection').evaluate('b=>b.click()')
    assert p.evaluate('slide().elements[3].group!==slide().elements[1].group')
    ppt=Presentation(io.BytesIO(base64.b64decode(p.evaluate('async()=>await makePptx().write({outputType:"base64"})'))))
    assert sum(getattr(sh,'text','')=='Скопированный тезис' for sh in ppt.slides[1].shapes)==2
    # Cut a complete group and paste it at the exact original coordinates,
    # including a fractional position and the effective font of its source theme.
    p.evaluate("""()=>{
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'free',theme:{...themes[0],font:'Georgia'},elements:[
          {kind:'rect',x:10.123,y:15,w:40,h:30,group:'source-group'},
          {kind:'text',x:12.123,y:18,w:36,h:22,text:'Перенос',font:24,group:'source-group'}
        ]},
        {...blank(),layout:'free',theme:{...themes[1],font:'Arial'},elements:[]}
      ]});selected=0;changed();
      document.getElementById('selectAllObjects').click();
    }""")
    p.locator('#cutObjectSelection').evaluate('b=>b.click()')
    assert p.evaluate('slide().elements.length')==0
    p.click('#undo')
    assert p.evaluate('slide().elements.length')==2
    p.click('#redo')
    assert p.evaluate('slide().elements.length')==0
    p.evaluate('selected=1;refresh()')
    assert not p.locator('#pasteObjectInPlace').is_disabled()
    p.locator('#pasteObjectInPlace').evaluate('b=>b.click()')
    items=p.evaluate('slide().elements')
    assert len(items)==2 and items[0]['x']==10.123 and items[1]['x']==12.123
    assert items[1]['fontFace']=='Georgia' and items[1]['font']==24 and items[1]['text']=='Перенос'
    assert items[0]['group']==items[1]['group'] and items[0]['group']!='source-group'
    p.click('#undo')
    assert p.evaluate('slide().elements.length')==0
    browser.close()
    print('PASS: cross-slide clipboard, group isolation, preserved style, undo/redo, native PPTX')
