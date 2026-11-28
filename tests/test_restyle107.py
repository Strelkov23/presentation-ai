from pathlib import Path
import re,io,base64
from playwright.sync_api import sync_playwright
from pptx import Presentation
ROOT=Path(__file__).resolve().parents[1]
html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/m[1]).read_text().replace('</script','<\\/script')+'</script>',(ROOT/'index.html').read_text())
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=b.new_page(viewport={'width':1440,'height':1000})
    p.set_content(html)
    p.evaluate("""()=>{project=validate({theme:themes[0],slides:[{...blank(),heading:'Ключевая идея',body:'Первый тезис\\nВторой тезис',notes:'Текст доклада',source:'Документ',kicker:'Раздел'}]});selected=0;changed();window.before=JSON.stringify(project)}""")
    p.click('#studioTemplateOpen')
    p.locator('#studioRestyle summary').click()
    p.wait_for_function("document.querySelectorAll('[data-restyle-variant]').length>=2")
    p.locator('[data-restyle-variant]').first.click()
    out=p.evaluate('slide()')
    assert out['layout']=='free' and out['body']=='Первый тезис\nВторой тезис' and out['notes']=='Текст доклада' and out['source']=='Документ'
    assert p.evaluate('project.slides.length')==1
    assert p.locator('[data-restyle-variant]').count()==0
    raw=p.evaluate("async()=>await makePptx().write({outputType:'base64'})")
    deck=Presentation(io.BytesIO(base64.b64decode(raw)))
    assert any('Первый тезис' in getattr(s,'text','') for s in deck.slides[0].shapes)
    p.click('#undo')
    assert p.evaluate('JSON.stringify(project)===before')
    assert p.locator('[data-restyle-variant]').count()>=2
    b.close()
    print('PASS: existing slide restyle, visible content, native PPTX and undo')
