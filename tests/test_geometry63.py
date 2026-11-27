"""Verify fine geometry survives validation, rendering, editor input and PPTX."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from pptx import Presentation
import base64, io, re
root=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(root/m[1]).read_text().replace('</script','<\\/script')+'</script>',(root/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=b.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html)
    result=page.evaluate("""()=>{const t=themes[0];project=validate({theme:t,slides:[{...blank(),layout:'free',elements:[{kind:'rect',x:10,y:15,w:60,h:0.3,color:t.ac},{kind:'rect',x:98,y:20,w:0.4,h:50,color:t.ac},{kind:'text',x:10,y:30,w:10,h:0.1,text:'Текст',color:t.fg}]}]});selected=0;changed();return project.slides[0].elements.map(o=>[o.w,o.h,o.x])}""")
    assert result==[[60,0.3,10],[0.4,50,98],[10,5,10]],result
    page.select_option('#elementSelect','0')
    assert page.locator('#elementH').get_attribute('min')=='0.2'
    page.fill('#elementH','0.6')
    page.locator('#elementH').press('Tab')
    assert page.evaluate('project.slides[0].elements[0].h')==0.6
    page.select_option('#elementSelect','2')
    assert page.locator('#elementH').get_attribute('min')=='5'
    raw=base64.b64decode(page.evaluate('async()=>await makePptx().write({outputType:"base64"})'))
    deck=Presentation(io.BytesIO(raw))
    assert abs(deck.slides[0].shapes[0].height/deck.slide_height-0.006)<0.0001
    assert abs(deck.slides[0].shapes[1].width/deck.slide_width-0.004)<0.0001
    # Cover accent rule must retain the intended geometry.
    r=page.evaluate("""()=>finishNewDeck({theme:validTheme({...themes[0],art:'editorial'}),slides:[{...blank(),layout:'title',heading:'Экономический доклад'}]},1,true).deck.slides[0]""")
    assert r['layout']=='free'
    assert any(o['kind']=='rect' and abs(o['h']-1.3)<0.001 for o in r['elements']),r
    assert not errors,errors
    b.close()
    print('PASS: precise dimensions, editor constraints, native PPTX geometry, thin cover rules')
